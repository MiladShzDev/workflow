"""Bounded request-owned transient video assets for local Chat generation."""

from __future__ import annotations

import hashlib
import json
import math
import secrets
import threading
import time
from typing import Any


class ChatVideoAssetError(RuntimeError):
    """Safe video asset lifecycle failure."""


def _is_finite_number(value: object) -> bool:
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


class ChatVideoAssetManager:
    """In-memory AVI/MP4 assets with strict request/conversation ownership."""

    MAX_ENTRIES = 8
    MAX_BYTES = 512 * 1024 * 1024
    MAX_ASSET_BYTES = 256 * 1024 * 1024
    TTL_SECONDS = 60 * 60
    MAX_DIMENSION = 16_384
    MAX_FPS = 240
    MAX_FRAME_COUNT = 1_000_000
    MAX_DURATION_SECONDS = 6 * 60 * 60

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._entries: dict[str, dict[str, Any]] = {}
        self._total_bytes = 0

    @staticmethod
    def _validate_video(data: bytes, media_type: str) -> None:
        if (
            not isinstance(data, bytes)
            or not 16 <= len(data) <= ChatVideoAssetManager.MAX_ASSET_BYTES
            or not isinstance(media_type, str)
            or media_type not in {"video/x-msvideo", "video/mp4"}
            or (
                media_type == "video/x-msvideo"
                and (data[:4] != b"RIFF" or data[8:12] != b"AVI ")
            )
            or (media_type == "video/mp4" and data[4:8] != b"ftyp")
        ):
            raise ChatVideoAssetError("video_asset_invalid")

    def _purge_locked(self, now: float) -> None:
        expired = [
            key
            for key, entry in self._entries.items()
            if entry["expires_at_monotonic"] <= now
        ]
        for key in expired:
            entry = self._entries.pop(key)
            self._total_bytes -= len(entry["bytes"])

    def create_transient(
        self,
        data: bytes,
        media_type: str,
        *,
        request_id: str,
        conversation_id: str,
        model_id: str,
        duration_seconds: float,
        width: int,
        height: int,
        fps: float,
        frame_count: int,
        generation_profile: dict[str, Any] | None = None,
        generation_diagnostics: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self._validate_video(data, media_type)
        if any(
            not isinstance(value, str) or not value.strip() or len(value) > 128
            for value in (request_id, conversation_id, model_id)
        ):
            raise ChatVideoAssetError("video_asset_ownership_invalid")
        if (
            type(width) is not int
            or not 1 <= width <= ChatVideoAssetManager.MAX_DIMENSION
            or type(height) is not int
            or not 1 <= height <= ChatVideoAssetManager.MAX_DIMENSION
            or type(fps) not in (int, float)
            or not _is_finite_number(fps)
            or not 0 < fps <= ChatVideoAssetManager.MAX_FPS
            or type(frame_count) is not int
            or not 1 <= frame_count <= ChatVideoAssetManager.MAX_FRAME_COUNT
            or type(duration_seconds) not in (int, float)
            or not _is_finite_number(duration_seconds)
            or not 0 < duration_seconds <= ChatVideoAssetManager.MAX_DURATION_SECONDS
            or not math.isclose(
                float(duration_seconds),
                frame_count / float(fps),
                rel_tol=0.0,
                abs_tol=1e-9,
            )
        ):
            raise ChatVideoAssetError("video_asset_metadata_invalid")
        if generation_profile is not None and (
            not isinstance(generation_profile, dict)
            or type(generation_profile.get("schema_version")) is not int
            or generation_profile.get("schema_version") != 1
            or type(generation_profile.get("native_width")) is not int
            or generation_profile.get("native_width") != width
            or type(generation_profile.get("native_height")) is not int
            or generation_profile.get("native_height") != height
            or type(generation_profile.get("fps")) not in (int, float)
            or not _is_finite_number(generation_profile.get("fps"))
            or not math.isclose(
                float(generation_profile.get("fps")),
                float(fps),
                rel_tol=0.0,
                abs_tol=1e-9,
            )
            or type(generation_profile.get("frame_count")) is not int
            or generation_profile.get("frame_count") != frame_count
            or not _is_finite_number(generation_profile.get("duration_seconds"))
            or not math.isclose(
                float(generation_profile["duration_seconds"]),
                float(duration_seconds),
                rel_tol=0.0,
                abs_tol=1e-9,
            )
        ):
            raise ChatVideoAssetError("video_asset_profile_metadata_mismatch")
        if generation_diagnostics is not None:
            if not isinstance(generation_diagnostics, dict):
                raise ChatVideoAssetError("video_asset_diagnostics_invalid")
            try:
                diagnostics_json = json.dumps(
                    generation_diagnostics,
                    allow_nan=False,
                    separators=(",", ":"),
                )
            except (TypeError, ValueError) as exc:
                raise ChatVideoAssetError("video_asset_diagnostics_invalid") from exc
            if len(diagnostics_json.encode("utf-8")) > 32 * 1024:
                raise ChatVideoAssetError("video_asset_diagnostics_too_large")
            safe_diagnostics = json.loads(diagnostics_json)
        else:
            safe_diagnostics = {}

        now = time.monotonic()
        with self._lock:
            self._purge_locked(now)
            if len(self._entries) >= self.MAX_ENTRIES:
                raise ChatVideoAssetError("video_asset_entry_quota_exceeded")
            if self._total_bytes + len(data) > self.MAX_BYTES:
                raise ChatVideoAssetError("video_asset_byte_quota_exceeded")
            asset_id = "vid_" + secrets.token_hex(16)
            expires = now + self.TTL_SECONDS
            metadata = {
                "asset_id": asset_id,
                "purpose": "generated",
                "media_type": media_type,
                "extension": ".avi" if media_type == "video/x-msvideo" else ".mp4",
                "size_bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "saved": False,
                "request_id": request_id,
                "conversation_id": conversation_id,
                "model_id": model_id,
                "duration_seconds": float(duration_seconds),
                "width": width,
                "height": height,
                "fps": fps,
                "frame_count": frame_count,
                "generation_profile": dict(generation_profile or {}),
                "generation_diagnostics": safe_diagnostics,
            }
            self._entries[asset_id] = {
                "bytes": bytes(data),
                "metadata": metadata,
                "expires_at_monotonic": expires,
            }
            self._total_bytes += len(data)
            return dict(metadata)

    def get_metadata(
        self, asset_id: str, *, request_id: str, conversation_id: str
    ) -> dict[str, Any]:
        with self._lock:
            self._purge_locked(time.monotonic())
            entry = self._entries.get(asset_id)
            if entry is None:
                raise ChatVideoAssetError("video_asset_not_found")
            metadata = entry["metadata"]
            if (
                metadata["request_id"] != request_id
                or metadata["conversation_id"] != conversation_id
            ):
                raise ChatVideoAssetError("video_asset_not_found")
            return dict(metadata)

    def get_bytes(
        self, asset_id: str, *, request_id: str, conversation_id: str
    ) -> tuple[bytes, str]:
        with self._lock:
            self._purge_locked(time.monotonic())
            entry = self._entries.get(asset_id)
            if entry is None:
                raise ChatVideoAssetError("video_asset_not_found")
            metadata = entry["metadata"]
            if (
                metadata["request_id"] != request_id
                or metadata["conversation_id"] != conversation_id
            ):
                raise ChatVideoAssetError("video_asset_not_found")
            data = bytes(entry["bytes"])
            if hashlib.sha256(data).hexdigest() != metadata["sha256"]:
                raise ChatVideoAssetError("video_asset_integrity_failed")
            self._validate_video(data, metadata["media_type"])
            return data, metadata["media_type"]

    def delete_transient(
        self, asset_id: str, *, request_id: str, conversation_id: str
    ) -> bool:
        """Release one transient video only when its owner matches."""
        with self._lock:
            self._purge_locked(time.monotonic())
            entry = self._entries.get(asset_id)
            if entry is None:
                return False
            metadata = entry["metadata"]
            if (
                metadata["request_id"] != request_id
                or metadata["conversation_id"] != conversation_id
            ):
                raise ChatVideoAssetError("video_asset_not_found")
            self._entries.pop(asset_id)
            self._total_bytes -= len(entry["bytes"])
            return True

    def release_request(self, request_id: str, conversation_id: str) -> int:
        with self._lock:
            selected = [
                key
                for key, entry in self._entries.items()
                if entry["metadata"]["request_id"] == request_id
                and entry["metadata"]["conversation_id"] == conversation_id
            ]
            for key in selected:
                entry = self._entries.pop(key)
                self._total_bytes -= len(entry["bytes"])
            return len(selected)

    def close(self) -> None:
        with self._lock:
            self._entries.clear()
            self._total_bytes = 0
