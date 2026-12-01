"""Authenticated local API for ordinary Chat image assets."""
from __future__ import annotations

import base64
import binascii
import threading

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from agent.inference.chat_asset_manager import (
    ChatAssetError,
    ChatAssetManager,
    get_shared_chat_asset_manager,
)
from agent.inference.image_input import MAX_IMAGE_BYTES
from agent.inference.managed_storage import ManagedInferenceStorageError
from agent.inference.provider_output_ingress import (
    PROVIDER_PROFILE_IDS,
    cancel_provider_generated_capture,
    ingest_provider_generated_media,
    is_explicit_image_generation_request,
)
from agent.providers.capabilities import has_capability
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/chat-assets",
    tags=["chat-assets"],
    dependencies=[Depends(require_local_desktop_client)],
)
_MAX_BASE64_LENGTH = ((MAX_IMAGE_BYTES + 2) // 3) * 4
_MANAGER_INIT_LOCK = threading.Lock()


def _manager(request: Request) -> ChatAssetManager:
    manager = getattr(request.app.state, "chat_asset_manager", None)
    if isinstance(manager, ChatAssetManager):
        from core.agent_container import container
        container.chat_asset_manager = manager
        return manager
    from core.agent_container import container
    with _MANAGER_INIT_LOCK:
        manager = getattr(request.app.state, "chat_asset_manager", None)
        if isinstance(manager, ChatAssetManager):
            container.chat_asset_manager = manager
            return manager
        shared_manager = getattr(container, "chat_asset_manager", None)
        if isinstance(shared_manager, ChatAssetManager):
            request.app.state.chat_asset_manager = shared_manager
            return shared_manager
        try:
            manager = get_shared_chat_asset_manager()
        except ManagedInferenceStorageError as exc:
            raise HTTPException(
                status_code=503,
                detail={"code": str(exc).upper()},
            ) from exc
        request.app.state.chat_asset_manager = manager
        return manager


def _raise_asset_error(exc: ChatAssetError) -> None:
    code = exc.code
    if code in {"asset_not_found", "source_asset_not_found", "source_asset_ownership_mismatch"}:
        status_code = 404
    elif code in {
        "transient_asset_entry_quota_exceeded",
        "transient_asset_byte_quota_exceeded",
        "saved_asset_entry_quota_exceeded",
        "saved_asset_byte_quota_exceeded",
    }:
        status_code = 413
    elif code in {"asset_storage_not_configured", "asset_storage_unavailable",
                  "unsafe_asset_storage_root", "unsafe_asset_storage_directory",
                  "unsafe_asset_storage_entry", "asset_storage_cleanup_failed",
                  "image_decoder_unavailable"}:
        status_code = 503
    elif code in {"asset_persistence_failed", "asset_read_failed",
                  "saved_asset_integrity_failed", "saved_asset_manifest_invalid"}:
        status_code = 500
    else:
        status_code = 422
    raise HTTPException(status_code=status_code, detail={"code": code.upper()}) from exc


@router.get("")
def list_saved_chat_assets(request: Request):
    """List only explicitly saved generated images; never return local paths."""
    try:
        return {"assets": _manager(request).list_saved()}
    except ChatAssetError as exc:
        if exc.code == "asset_storage_not_configured":
            return {"assets": []}
        _raise_asset_error(exc)


@router.post("/transient", status_code=status.HTTP_201_CREATED)
def create_transient_chat_input(payload: dict, request: Request):
    """Accept one bounded user image into memory without persisting its bytes."""
    if not isinstance(payload, dict) or set(payload) != {
        "image_base64", "media_type", "request_id", "conversation_id"
    }:
        raise HTTPException(status_code=422, detail={"code": "INVALID_CHAT_ASSET_REQUEST"})
    encoded = payload.get("image_base64")
    media_type = payload.get("media_type")
    if not isinstance(encoded, str) or not 1 <= len(encoded) <= _MAX_BASE64_LENGTH:
        raise HTTPException(status_code=413, detail={"code": "IMAGE_PAYLOAD_TOO_LARGE"})
    if not isinstance(media_type, str):
        raise HTTPException(status_code=422, detail={"code": "UNSUPPORTED_IMAGE_MEDIA_TYPE"})
    for key in ("request_id", "conversation_id"):
        value = payload.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > 128:
            raise HTTPException(status_code=422, detail={"code": "INVALID_ASSET_OWNERSHIP"})
    try:
        image = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE_ENCODING"}) from exc
    if not 1 <= len(image) <= MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail={"code": "IMAGE_PAYLOAD_TOO_LARGE"})
    try:
        metadata = _manager(request).create_transient(
            image, media_type, purpose="input",
            request_id=payload["request_id"],
            conversation_id=payload["conversation_id"],
        )
    except ChatAssetError as exc:
        _raise_asset_error(exc)
    return {**metadata, "saved": False, "retention_seconds": ChatAssetManager.TRANSIENT_TTL_SECONDS}


@router.post("/provider-output", status_code=status.HTTP_201_CREATED)
def create_provider_generated_output(payload: dict, request: Request):
    """Ingest bytes from the authenticated Desktop WebView bridge for one active Chat turn."""
    if not isinstance(payload, dict) or set(payload) != {
        "provider_id", "request_id", "capture_generation", "generated_media"
    }:
        raise HTTPException(status_code=422, detail={"code": "INVALID_PROVIDER_OUTPUT_REQUEST"})
    provider_id = payload.get("provider_id")
    request_id = payload.get("request_id")
    generation = payload.get("capture_generation")
    media = payload.get("generated_media")
    if (
        not isinstance(provider_id, str)
        or not provider_id.strip()
        or len(provider_id) > 128
        or not isinstance(request_id, str)
        or not request_id.strip()
        or len(request_id) > 128
        or isinstance(generation, bool)
        or not isinstance(generation, int)
        or generation < 1
        or not isinstance(media, list)
        or not 1 <= len(media) <= 4
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_PROVIDER_OUTPUT_METADATA"})

    from core.agent_container import container

    raw_result = {
        "success": True,
        "provider": provider_id,
        "request_id": request_id,
        "capture_generation": generation,
        "generated_media": media,
    }
    try:
        result = ingest_provider_generated_media(
            provider_id=provider_id,
            request_id=request_id,
            raw_result=raw_result,
            request_manager=container.request_manager,
            asset_manager=_manager(request),
        )
    except (AttributeError, RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "PROVIDER_OUTPUT_INGRESS_UNAVAILABLE"},
        ) from exc
    asset_ids = result.get("asset_ids")
    if not isinstance(asset_ids, list) or not asset_ids:
        reason = result.get("reason")
        code = reason.upper() if isinstance(reason, str) else "PROVIDER_OUTPUT_REJECTED"
        raise HTTPException(status_code=422, detail={"code": code})
    return {
        "provider_id": provider_id,
        "request_id": request_id,
        "capture_generation": generation,
        "asset_ids": asset_ids,
    }


@router.post("/provider-output/cleanup")
def cleanup_provider_generated_output(payload: dict, request: Request):
    """Discard one failed Desktop capture generation without touching saved assets."""
    if not isinstance(payload, dict) or set(payload) != {
        "provider_id", "request_id", "capture_generation"
    }:
        raise HTTPException(status_code=422, detail={"code": "INVALID_PROVIDER_OUTPUT_CLEANUP"})
    provider_id = payload.get("provider_id")
    request_id = payload.get("request_id")
    generation = payload.get("capture_generation")
    profile_id = PROVIDER_PROFILE_IDS.get(provider_id) if isinstance(provider_id, str) else None
    if (
        profile_id is None
        or not has_capability(profile_id, "image_generation")
        or not isinstance(request_id, str)
        or not request_id.strip()
        or len(request_id) > 128
        or isinstance(generation, bool)
        or not isinstance(generation, int)
        or generation < 1
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_PROVIDER_OUTPUT_CLEANUP_METADATA"})

    from core.agent_container import container
    from api.conversations import store as conversation_store

    state = container.request_manager.get(request_id)
    if (
        not isinstance(state, dict)
        or state.get("request_id") != request_id
        or state.get("provider") != provider_id
        or state.get("status") not in {"running", "completed", "failed", "cancelled"}
        or state.get("computer_use_enabled") is True
        or not isinstance(state.get("conversation_id"), str)
        or not state["conversation_id"].strip()
        or len(state["conversation_id"]) > 128
        or not is_explicit_image_generation_request(state.get("prompt"))
    ):
        raise HTTPException(status_code=404, detail={"code": "PROVIDER_OUTPUT_REQUEST_NOT_FOUND"})

    conversation_id = state["conversation_id"]
    transcript = conversation_store.get_transcript(conversation_id)
    if isinstance(transcript, dict) and any(
        message.get("request_id") == request_id
        and message.get("role") == "assistant"
        and isinstance(message.get("content"), str)
        and "[MYAGENT_IMAGE_ASSET:" in message["content"]
        for message in transcript.get("messages", [])
        if isinstance(message, dict)
    ):
        return {"success": True, "cleared_count": 0, "published": True}

    manager = _manager(request)
    cleared = cancel_provider_generated_capture(
        request_id=request_id,
        conversation_id=conversation_id,
        capture_generation=generation,
        asset_manager=manager,
    )
    return {"success": True, "cleared_count": cleared, "published": False}


@router.get("/{asset_id}")
def get_chat_asset_metadata(
    asset_id: str, request: Request,
    request_id: str | None = None, conversation_id: str | None = None,
):
    try:
        return _manager(request).get_metadata(
            asset_id, request_id=request_id, conversation_id=conversation_id
        )
    except ChatAssetError as exc:
        _raise_asset_error(exc)


@router.get("/{asset_id}/content")
def get_chat_asset_content(
    asset_id: str, request: Request,
    request_id: str | None = None, conversation_id: str | None = None,
):
    try:
        image, media_type = _manager(request).get_bytes(
            asset_id, request_id=request_id, conversation_id=conversation_id
        )
    except ChatAssetError as exc:
        _raise_asset_error(exc)
    return Response(
        content=image,
        media_type=media_type,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/{asset_id}/save")
def save_generated_chat_asset(asset_id: str, payload: dict, request: Request):
    """Make a generated result durable only after an explicit Desktop action."""
    if not isinstance(payload, dict) or set(payload) != {"request_id", "conversation_id"}:
        raise HTTPException(status_code=422, detail={"code": "INVALID_CHAT_ASSET_SAVE_REQUEST"})
    try:
        return _manager(request).save_generated(
            asset_id, request_id=payload["request_id"],
            conversation_id=payload["conversation_id"],
        )
    except ChatAssetError as exc:
        _raise_asset_error(exc)


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat_asset(
    asset_id: str, request: Request,
    request_id: str | None = None, conversation_id: str | None = None,
):
    try:
        _manager(request).delete(
            asset_id, request_id=request_id, conversation_id=conversation_id
        )
    except ChatAssetError as exc:
        _raise_asset_error(exc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
