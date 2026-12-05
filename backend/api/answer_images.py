"""Authenticated local API for images shown in WebView Provider answers."""
from __future__ import annotations

import base64
import binascii

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from agent.inference.answer_image_store import (
    MAX_IMAGES_PER_REQUEST,
    AnswerImageStore,
    ChatAssetError,
    get_shared_answer_image_store,
)
from agent.inference.image_input import MAX_IMAGE_BYTES
from agent.inference.managed_storage import ManagedInferenceStorageError
from agent.inference.provider_output_ingress import PROVIDER_PROFILE_IDS
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/answer-images",
    tags=["answer-images"],
    dependencies=[Depends(require_local_desktop_client)],
)
_MAX_BASE64_LENGTH = ((MAX_IMAGE_BYTES + 2) // 3) * 4
_ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _store(request: Request) -> AnswerImageStore:
    store = getattr(request.app.state, "answer_image_store", None)
    if isinstance(store, AnswerImageStore):
        return store
    try:
        store = get_shared_answer_image_store()
    except ManagedInferenceStorageError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc).upper()}) from exc
    request.app.state.answer_image_store = store
    return store


def _raise(exc: ChatAssetError) -> None:
    code = exc.code
    if code == "asset_not_found":
        status_code = 404
    elif code.endswith("quota_exceeded"):
        status_code = 413
    elif code in {"asset_storage_not_configured", "asset_storage_unavailable",
                  "unsafe_asset_storage_directory", "unsafe_asset_storage_entry",
                  "image_decoder_unavailable"}:
        status_code = 503
    elif code in {"asset_persistence_failed", "asset_read_failed",
                  "saved_asset_integrity_failed"}:
        status_code = 500
    else:
        status_code = 422
    raise HTTPException(status_code=status_code, detail={"code": code.upper()}) from exc


@router.post("", status_code=status.HTTP_201_CREATED)
def create_answer_images(payload: dict, request: Request):
    """Store images downloaded by the Desktop bridge for one running chat Request."""
    if not isinstance(payload, dict) or set(payload) != {"provider_id", "request_id", "images"}:
        raise HTTPException(status_code=422, detail={"code": "INVALID_ANSWER_IMAGE_REQUEST"})
    provider_id = payload.get("provider_id")
    request_id = payload.get("request_id")
    images = payload.get("images")
    if (
        not isinstance(provider_id, str)
        or provider_id not in PROVIDER_PROFILE_IDS
        or not isinstance(request_id, str)
        or not request_id.strip()
        or len(request_id) > 128
        or not isinstance(images, list)
        or not 1 <= len(images) <= MAX_IMAGES_PER_REQUEST
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_ANSWER_IMAGE_METADATA"})

    from core.agent_container import container

    state = container.request_manager.get(request_id)
    if (
        not isinstance(state, dict)
        or state.get("request_id") != request_id
        or state.get("provider") != provider_id
        or state.get("status") != "running"
        or state.get("computer_use_enabled") is True
        or not isinstance(state.get("conversation_id"), str)
        or not state["conversation_id"].strip()
        or len(state["conversation_id"]) > 128
    ):
        raise HTTPException(status_code=404, detail={"code": "ANSWER_IMAGE_REQUEST_NOT_FOUND"})
    conversation_id = state["conversation_id"]

    decoded: list[tuple[bytes, str]] = []
    for item in images:
        if not isinstance(item, dict) or set(item) != {"media_type", "image_base64"}:
            raise HTTPException(status_code=422, detail={"code": "INVALID_ANSWER_IMAGE_ENTRY"})
        media_type = item.get("media_type")
        encoded = item.get("image_base64")
        if media_type not in _ALLOWED_TYPES:
            raise HTTPException(status_code=422, detail={"code": "UNSUPPORTED_IMAGE_MEDIA_TYPE"})
        if not isinstance(encoded, str) or not 1 <= len(encoded) <= _MAX_BASE64_LENGTH:
            raise HTTPException(status_code=413, detail={"code": "IMAGE_PAYLOAD_TOO_LARGE"})
        try:
            decoded.append((base64.b64decode(encoded, validate=True), media_type))
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(
                status_code=422, detail={"code": "INVALID_IMAGE_ENCODING"}
            ) from exc

    store = _store(request)
    asset_ids: list[str] = []
    dimensions: list[dict[str, int]] = []
    try:
        for image, media_type in decoded:
            metadata = store.create(
                image, media_type, conversation_id=conversation_id, request_id=request_id
            )
            asset_ids.append(metadata["asset_id"])
            dimensions.append({"width": metadata["width"], "height": metadata["height"]})
    except ChatAssetError as exc:
        _raise(exc)
    return {
        "provider_id": provider_id,
        "request_id": request_id,
        "asset_ids": asset_ids,
        "dimensions": dimensions,
    }


@router.get("/{asset_id}/content")
def get_answer_image_content(asset_id: str, conversation_id: str, request: Request):
    try:
        image, media_type, _ = _store(request).get_bytes(
            asset_id, conversation_id=conversation_id
        )
    except ChatAssetError as exc:
        _raise(exc)
    return Response(
        content=image,
        media_type=media_type,
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )
