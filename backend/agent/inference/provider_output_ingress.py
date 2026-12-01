"""Request-bound ingestion of user-requested cloud WebView image outputs.

This is a narrow inward-only exception for the five bundled WebView Providers.
Provider URLs and raw media never enter the conversation transcript.
"""
from __future__ import annotations

import base64
import binascii
import re
import threading
import time
from typing import Any

from agent.inference.chat_asset_manager import (
    ChatAssetError,
    ChatAssetManager,
    get_shared_chat_asset_manager,
)
from agent.inference.image_input import MAX_IMAGE_BYTES
from agent.providers.capabilities import has_capability

PROVIDER_PROFILE_IDS = {
    "chatgpt": "chatgpt_web",
    "claude": "claude_web",
    "gemini": "gemini_web",
    "copilot": "copilot_web",
    "perplexity": "perplexity_web",
    "chatgpt_web": "chatgpt_web",
    "gemini_web": "gemini_web",
    "copilot_web": "copilot_web",
    "perplexity_web": "perplexity_web",
    "claude_web": "claude_web",
}
MAX_PROVIDER_IMAGES = 4
_CAPTURE_CANCELLATION_TTL_SECONDS = 15 * 60
_CAPTURE_CANCELLATION_MAX_ENTRIES = 4096
_CAPTURE_CANCELLATIONS: dict[tuple[str, int], float] = {}
_CAPTURE_CANCELLATION_LOCK = threading.RLock()


def _purge_capture_cancellations_locked(now: float) -> None:
    expired = [
        key for key, expires_at in _CAPTURE_CANCELLATIONS.items()
        if expires_at <= now
    ]
    for key in expired:
        _CAPTURE_CANCELLATIONS.pop(key, None)


def cancel_provider_generated_capture(
    *,
    request_id: str,
    conversation_id: str,
    capture_generation: int,
    asset_manager: ChatAssetManager | None = None,
) -> int:
    """Tombstone one capture generation and remove any bytes already ingested."""
    if (
        not isinstance(request_id, str)
        or not request_id.strip()
        or not isinstance(conversation_id, str)
        or not conversation_id.strip()
        or isinstance(capture_generation, bool)
        or not isinstance(capture_generation, int)
        or capture_generation < 1
    ):
        raise ChatAssetError("invalid_capture_cleanup_identity")
    manager = asset_manager or _asset_manager()
    key = (request_id, capture_generation)
    now = time.monotonic()
    with _CAPTURE_CANCELLATION_LOCK:
        _purge_capture_cancellations_locked(now)
        if (
            key not in _CAPTURE_CANCELLATIONS
            and len(_CAPTURE_CANCELLATIONS) >= _CAPTURE_CANCELLATION_MAX_ENTRIES
        ):
            oldest = min(
                _CAPTURE_CANCELLATIONS,
                key=_CAPTURE_CANCELLATIONS.get,
            )
            _CAPTURE_CANCELLATIONS.pop(oldest, None)
        _CAPTURE_CANCELLATIONS[key] = now + _CAPTURE_CANCELLATION_TTL_SECONDS
        return manager.clear_request(
            request_id,
            conversation_id,
            purpose="generated",
            capture_generation=capture_generation,
        )


MAX_PROVIDER_IMAGE_BYTES = 16 * 1024 * 1024
_MAX_BASE64_LENGTH = ((MAX_IMAGE_BYTES + 2) // 3) * 4
_IMAGE_REQUEST = re.compile(
    r"(?:\b(?:generate|create|draw|make|design|paint|illustrate)\b"
    r"[\s\S]{0,120}\b(?:image|picture|illustration|artwork|graphic|wallpaper)\b)"
    r"|(?:\b(?:image|picture|illustration|artwork|graphic|wallpaper)\b"
    r"[\s\S]{0,80}\b(?:generate|create|draw|make|design|paint|illustrate)\b)"
    r"|(?:(?:بساز|ایجاد\s*کن|تولید\s*کن|طراحی\s*کن|بکش)"
    r"[\s\S]{0,100}(?:تصویر|عکس|نقاشی|طرح))"
    r"|(?:(?:تصویر|عکس|نقاشی|طرح)[\s\S]{0,100}"
    r"(?:بساز|ایجاد\s*کن|تولید\s*کن|طراحی\s*کن|بکش))",
    re.IGNORECASE,
)


def is_explicit_image_generation_request(prompt: Any) -> bool:
    return isinstance(prompt, str) and bool(_IMAGE_REQUEST.search(prompt.strip()))


_TEXT_COMPANION_REQUEST = re.compile(
    r"\b(?:also|and)\s+(?:include|provide|write|add|give|explain|describe)\b"
    r"|\bwith\s+(?:a\s+)?(?:caption|description|explanation)\b"
    r"|\band\s+(?:a\s+)?(?:caption|description|explanation)\b"
    r"|(?:همراه\s+(?:با\s+)?(?:توضیح|توضیحات|شرح|کپشن))"
    r"|(?:همراهش\s+(?:توضیح|شرح|کپشن))",
    re.IGNORECASE,
)


def is_image_generation_provider(provider_id: str) -> bool:
    profile_id = (
        PROVIDER_PROFILE_IDS.get(provider_id.strip().lower())
        if isinstance(provider_id, str)
        else None
    )
    return profile_id is not None and has_capability(profile_id, "image_generation")


def is_image_only_artifact_request(prompt: Any, provider_id: str) -> bool:
    return (
        is_image_generation_provider(provider_id)
        and is_explicit_image_generation_request(prompt)
        and not _TEXT_COMPANION_REQUEST.search(prompt)
    )


def _asset_manager() -> ChatAssetManager:
    """Return the same process-owned manager used by the authenticated Chat API."""
    return get_shared_chat_asset_manager()


def ingest_provider_generated_media(
    *,
    provider_id: str,
    request_id: str,
    raw_result: Any,
    request_manager: Any,
    asset_manager: ChatAssetManager | None = None,
) -> dict[str, Any]:
    """Validate and publish generated media as transient assets for one live Request.

    Return shape: attempted, asset_ids, reason. Reasons are bounded internal codes.
    """
    if not isinstance(raw_result, dict) or "generated_media" not in raw_result:
        return {"attempted": False, "asset_ids": []}

    media = raw_result.get("generated_media")
    state = request_manager.get(request_id) if request_manager is not None else None
    expected_profile = PROVIDER_PROFILE_IDS.get(provider_id)
    if (
        expected_profile is None
        or raw_result.get("provider") != provider_id
        or raw_result.get("request_id") != request_id
        or raw_result.get("success") is not True
        or not has_capability(expected_profile, "image_generation")
        or not isinstance(state, dict)
        or state.get("request_id") != request_id
        or state.get("provider") != provider_id
        or state.get("status") != "running"
        or state.get("computer_use_enabled") is True
        or not isinstance(state.get("conversation_id"), str)
        or not state["conversation_id"].strip()
        or not is_explicit_image_generation_request(state.get("prompt"))
    ):
        return {"attempted": True, "asset_ids": [], "reason": "request_binding_rejected"}

    generation = raw_result.get("capture_generation")
    if (
        isinstance(generation, bool)
        or not isinstance(generation, int)
        or generation < 1
        or not isinstance(media, list)
        or not 1 <= len(media) <= MAX_PROVIDER_IMAGES
    ):
        return {"attempted": True, "asset_ids": [], "reason": "capture_envelope_invalid"}

    decoded_images: list[tuple[bytes, str]] = []
    aggregate_bytes = 0
    try:
        for item in media:
            if not isinstance(item, dict) or set(item) != {"media_type", "image_base64"}:
                raise ValueError("invalid_media_entry")
            media_type = item.get("media_type")
            encoded = item.get("image_base64")
            if (
                media_type not in {"image/jpeg", "image/png", "image/webp"}
                or not isinstance(encoded, str)
                or not 1 <= len(encoded) <= _MAX_BASE64_LENGTH
            ):
                raise ValueError("invalid_media_metadata")
            image = base64.b64decode(encoded, validate=True)
            if not 1 <= len(image) <= MAX_IMAGE_BYTES:
                raise ValueError("image_size_out_of_bounds")
            aggregate_bytes += len(image)
            if aggregate_bytes > MAX_PROVIDER_IMAGE_BYTES:
                raise ValueError("aggregate_image_size_out_of_bounds")
            decoded_images.append((image, media_type))
    except (binascii.Error, ValueError, TypeError):
        return {"attempted": True, "asset_ids": [], "reason": "media_validation_rejected"}

    manager = asset_manager
    created_ids: list[str] = []
    conversation_id = state["conversation_id"]
    try:
        manager = manager or _asset_manager()
        for image, media_type in decoded_images:
            with _CAPTURE_CANCELLATION_LOCK:
                now = time.monotonic()
                _purge_capture_cancellations_locked(now)
                if (request_id, generation) in _CAPTURE_CANCELLATIONS:
                    raise ChatAssetError("provider_capture_cancelled")
                metadata = manager.create_transient(
                    image,
                    media_type,
                    purpose="generated",
                    request_id=request_id,
                    conversation_id=conversation_id,
                    capture_generation=generation,
                )
            created_ids.append(metadata["asset_id"])
    except ChatAssetError as exc:
        if manager is not None and created_ids:
            manager.clear_request(
                request_id,
                conversation_id,
                purpose="generated",
            )
        return {"attempted": True, "asset_ids": [], "reason": exc.code}
    except (OSError, RuntimeError, ValueError):
        if manager is not None and created_ids:
            manager.clear_request(
                request_id,
                conversation_id,
                purpose="generated",
            )
        return {"attempted": True, "asset_ids": [], "reason": "asset_ingress_rejected"}

    return {
        "attempted": True,
        "asset_ids": created_ids,
        "capture_generation": generation,
    }

def verify_provider_generated_assets(
    *,
    provider_id: str,
    request_id: str,
    raw_result: Any,
    request_manager: Any,
    asset_manager: ChatAssetManager | None = None,
) -> dict[str, Any]:
    """Verify opaque IDs returned by the authenticated Desktop output ingress."""
    if not isinstance(raw_result, dict) or "generated_asset_ids" not in raw_result:
        return {"attempted": False, "asset_ids": []}

    state = request_manager.get(request_id) if request_manager is not None else None
    generation = raw_result.get("capture_generation")
    asset_ids = raw_result.get("generated_asset_ids")
    expected_profile = PROVIDER_PROFILE_IDS.get(provider_id)
    if (
        expected_profile is None
        or raw_result.get("provider") != provider_id
        or raw_result.get("request_id") != request_id
        or raw_result.get("success") is not True
        or not has_capability(expected_profile, "image_generation")
        or not isinstance(state, dict)
        or state.get("request_id") != request_id
        or state.get("provider") != provider_id
        or state.get("status") != "running"
        or state.get("computer_use_enabled") is True
        or not isinstance(state.get("conversation_id"), str)
        or not state["conversation_id"].strip()
        or not is_explicit_image_generation_request(state.get("prompt"))
    ):
        return {"attempted": True, "asset_ids": [], "reason": "asset_reference_binding_rejected"}

    conversation_id = state["conversation_id"]
    manager = asset_manager
    try:
        manager = manager or _asset_manager()
        if (
            isinstance(generation, bool)
            or not isinstance(generation, int)
            or generation < 1
            or not isinstance(asset_ids, list)
            or not 1 <= len(asset_ids) <= MAX_PROVIDER_IMAGES
            or any(
                not isinstance(asset_id, str)
                or re.fullmatch(r"ast_[A-Za-z0-9_-]{32}", asset_id) is None
                for asset_id in asset_ids
            )
            or len(set(asset_ids)) != len(asset_ids)
        ):
            manager.clear_request(request_id, conversation_id, purpose="generated")
            return {"attempted": True, "asset_ids": [], "reason": "asset_reference_shape_rejected"}

        for asset_id in asset_ids:
            metadata = manager.get_metadata(
                asset_id,
                request_id=request_id,
                conversation_id=conversation_id,
            )
            if (
                metadata.get("purpose") != "generated"
                or metadata.get("saved") is not False
                or metadata.get("capture_generation") != generation
                or metadata.get("media_type") not in {"image/jpeg", "image/png", "image/webp"}
            ):
                raise ChatAssetError("provider_asset_reference_mismatch")
    except (ChatAssetError, OSError, RuntimeError, ValueError):
        if manager is not None:
            manager.clear_request(
                request_id,
                conversation_id,
                purpose="generated",
            )
        return {"attempted": True, "asset_ids": [], "reason": "asset_reference_verification_failed"}

    return {
        "attempted": True,
        "asset_ids": list(asset_ids),
        "capture_generation": generation,
    }
