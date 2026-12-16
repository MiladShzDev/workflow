"""Bounded, request-owned, memory-only visual evidence for ADR-076 Batch 2."""
from __future__ import annotations

import hashlib
import math
import secrets
import struct
import threading
import zlib
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any


class VisualEvidenceValidationError(ValueError):
    """Visual evidence is malformed, oversized, or outside its ownership boundary."""


class VisualEvidenceStore:
    MAX_IMAGE_BYTES = 4 * 1024 * 1024
    MAX_PIXELS = 4_194_304
    MAX_ENTRIES = 64
    MAX_TOTAL_BYTES = 16 * 1024 * 1024
    MAX_TTL_SECONDS = 30

    def __init__(self) -> None:
        self._entries: dict[str, dict[str, Any]] = {}
        self._capture_attempts: dict[str, dict[str, Any]] = {}
        self._total_bytes = 0
        self._lock = threading.RLock()

    @staticmethod
    def _now() -> datetime:
        return datetime.now(UTC)

    @staticmethod
    def _validate_png(image: bytes) -> tuple[int, int]:
        if len(image) < 45 or image[:8] != b"\x89PNG\r\n\x1a\n":
            raise VisualEvidenceValidationError("visual evidence must be a complete PNG image")
        offset = 8
        width = height = 0
        saw_header = saw_data = saw_end = False
        while offset + 12 <= len(image):
            length = struct.unpack(">I", image[offset:offset + 4])[0]
            chunk_type = image[offset + 4:offset + 8]
            end = offset + 12 + length
            if length > VisualEvidenceStore.MAX_IMAGE_BYTES or end > len(image):
                raise VisualEvidenceValidationError("visual PNG chunk is truncated or oversized")
            payload = image[offset + 8:offset + 8 + length]
            if chunk_type in {b"acTL", b"fcTL", b"fdAT"}:
                raise VisualEvidenceValidationError("animated PNG evidence is not allowed")
            expected_crc = struct.unpack(">I", image[offset + 8 + length:end])[0]
            if zlib.crc32(chunk_type + payload) & 0xffffffff != expected_crc:
                raise VisualEvidenceValidationError("visual PNG chunk checksum is invalid")
            if not saw_header:
                if chunk_type != b"IHDR" or length != 13:
                    raise VisualEvidenceValidationError("visual PNG header is invalid")
                width, height = struct.unpack(">II", payload[:8])
                bit_depth, color_type, compression, filtering, interlace = payload[8:]
                legal_depths = {
                    0: {1, 2, 4, 8, 16}, 2: {8, 16}, 3: {1, 2, 4, 8},
                    4: {8, 16}, 6: {8, 16},
                }
                if (
                    color_type not in legal_depths or bit_depth not in legal_depths[color_type]
                    or compression != 0 or filtering != 0 or interlace not in {0, 1}
                ):
                    raise VisualEvidenceValidationError("visual PNG encoding is unsupported")
                saw_header = True
            elif chunk_type == b"IDAT":
                saw_data = True
            elif chunk_type == b"IEND":
                if length != 0 or end != len(image):
                    raise VisualEvidenceValidationError("visual PNG end marker is invalid")
                saw_end = True
                break
            offset = end
        if not (saw_header and saw_data and saw_end):
            raise VisualEvidenceValidationError("visual PNG is incomplete")
        return width, height

    def claim_capture_attempt(
        self,
        *,
        operation_id: str,
        approval_id: str,
        request_id: str,
        conversation_id: str,
        operation_digest: str,
        application_id: str,
        retention_seconds: int,
    ) -> bool:
        """Atomically consume the Operation's one-shot visual capture attempt.

        The claim is recorded for successful and unsuccessful native captures.
        It is memory-only, owner-bound, bounded and expires no later than the
        Operation's remaining lifetime. A duplicate or mismatched claim fails.
        """
        identities = (operation_id, approval_id, request_id, conversation_id, application_id)
        if any(not isinstance(value, str) or not value.strip() or len(value) > 256 for value in identities):
            raise VisualEvidenceValidationError("visual capture attempt identity is invalid")
        if not isinstance(operation_digest, str) or len(operation_digest) != 64 or any(
            char not in "0123456789abcdef" for char in operation_digest
        ):
            raise VisualEvidenceValidationError("visual capture attempt digest is invalid")
        if type(retention_seconds) is not int or not 1 <= retention_seconds <= 900:
            raise VisualEvidenceValidationError("visual capture attempt retention is invalid")

        now = self._now()
        with self._lock:
            self._purge_expired(now)
            if operation_id in self._capture_attempts:
                return False
            if len(self._capture_attempts) >= self.MAX_ENTRIES:
                return False
            expires = now + timedelta(seconds=retention_seconds)
            timer = threading.Timer(
                retention_seconds, self._expire_capture_attempt, args=(operation_id,)
            )
            timer.daemon = True
            self._capture_attempts[operation_id] = {
                "operation_id": operation_id,
                "approval_id": approval_id,
                "request_id": request_id,
                "conversation_id": conversation_id,
                "operation_digest": operation_digest,
                "application_id": application_id,
                "upload_started": False,
                "expires_at_epoch": expires.timestamp(),
                "timer": timer,
            }
            timer.start()
            return True

    def _expire_capture_attempt(self, operation_id: str) -> None:
        with self._lock:
            attempt = self._capture_attempts.pop(operation_id, None)
            if attempt is not None:
                timer = attempt.get("timer")
                if isinstance(timer, threading.Timer):
                    timer.cancel()

    def put(
        self,
        image: bytes,
        *,
        operation_id: str,
        approval_id: str,
        request_id: str,
        conversation_id: str,
        operation_digest: str,
        application_id: str,
        window_id: int,
        window_frame: Mapping[str, Any],
        retention_seconds: int,
    ) -> dict[str, Any]:
        if not isinstance(image, bytes) or not 33 <= len(image) <= self.MAX_IMAGE_BYTES:
            raise VisualEvidenceValidationError("visual image byte length is outside the allowed bound")
        width, height = VisualEvidenceStore._validate_png(image)
        if (
            not 1 <= width <= 4096 or not 1 <= height <= 4096
            or width * height > self.MAX_PIXELS
        ):
            raise VisualEvidenceValidationError("visual image dimensions exceed the pixel budget")
        identities = (operation_id, approval_id, request_id, conversation_id, application_id)
        if any(not isinstance(value, str) or not value.strip() or len(value) > 256 for value in identities):
            raise VisualEvidenceValidationError("visual evidence ownership identity is invalid")
        if not isinstance(operation_digest, str) or len(operation_digest) != 64 or any(
            char not in "0123456789abcdef" for char in operation_digest
        ):
            raise VisualEvidenceValidationError("visual evidence Operation digest is invalid")
        if type(window_id) is not int or not 0 <= window_id <= 0xffffffff:
            raise VisualEvidenceValidationError("visual evidence window identity is invalid")
        if (
            not isinstance(window_frame, Mapping)
            or set(window_frame) != {"x", "y", "width", "height"}
            or any(
                isinstance(window_frame[key], bool)
                or not isinstance(window_frame[key], (int, float))
                or not math.isfinite(float(window_frame[key]))
                for key in ("x", "y", "width", "height")
            )
            or abs(float(window_frame["x"])) > 100_000
            or abs(float(window_frame["y"])) > 100_000
            or not 0 < float(window_frame["width"]) <= 100_000
            or not 0 < float(window_frame["height"]) <= 100_000
        ):
            raise VisualEvidenceValidationError("visual evidence capture-time window frame is invalid")
        normalized_frame = {key: float(window_frame[key]) for key in ("x", "y", "width", "height")}
        if type(retention_seconds) is not int or not 1 <= retention_seconds <= self.MAX_TTL_SECONDS:
            raise VisualEvidenceValidationError("visual evidence retention is outside the allowed bound")

        now = self._now()
        digest = hashlib.sha256(image).hexdigest()
        with self._lock:
            self._purge_expired(now)
            attempt = self._capture_attempts.get(operation_id)
            if attempt is None or any(attempt.get(key) != value for key, value in {
                "operation_id": operation_id,
                "approval_id": approval_id,
                "request_id": request_id,
                "conversation_id": conversation_id,
                "operation_digest": operation_digest,
                "application_id": application_id,
            }.items()):
                raise VisualEvidenceValidationError(
                    "visual evidence upload has no matching one-shot capture attempt"
                )
            if attempt.get("upload_started") is True:
                raise VisualEvidenceValidationError(
                    "visual evidence upload already consumed this capture attempt"
                )
            attempt["upload_started"] = True
            if any(item["operation_id"] == operation_id for item in self._entries.values()):
                raise VisualEvidenceValidationError("one-shot visual evidence already exists for this Operation")
            if len(self._entries) >= self.MAX_ENTRIES or self._total_bytes + len(image) > self.MAX_TOTAL_BYTES:
                raise VisualEvidenceValidationError("visual evidence memory budget is exhausted")
            reference = secrets.token_urlsafe(32)
            while reference in self._entries:
                reference = secrets.token_urlsafe(32)
            expires = now + timedelta(seconds=retention_seconds)
            self._entries[reference] = {
                "image": bytes(image),
                "operation_id": operation_id,
                "approval_id": approval_id,
                "request_id": request_id,
                "conversation_id": conversation_id,
                "operation_digest": operation_digest,
                "application_id": application_id,
                "window_id": window_id,
                "window_frame": normalized_frame,
                "local_ocr_attempted": False,
                "width": width,
                "height": height,
                "sha256": digest,
                "observed_at": now.isoformat(),
                "expires_at": expires.isoformat(),
                "expires_at_epoch": now.timestamp() + retention_seconds,
            }
            timer = threading.Timer(retention_seconds, self._expire_reference, args=(reference,))
            timer.daemon = True
            self._entries[reference]["timer"] = timer
            self._total_bytes += len(image)
            timer.start()
            return {
                "reference": reference,
                "sha256": digest,
                "observed_at": now.isoformat(),
                "expires_at": expires.isoformat(),
                "window_id": window_id,
                "window_frame": dict(normalized_frame),
                "width": width,
                "height": height,
            }

    def get_metadata(
        self,
        reference: str,
        *,
        operation_id: str,
        approval_id: str,
        request_id: str,
        conversation_id: str,
        operation_digest: str,
    ) -> dict[str, Any] | None:
        """Return bounded, non-image metadata for the exact owning Operation."""
        if not isinstance(reference, str) or not reference or len(reference) > 128:
            return None
        now = self._now()
        with self._lock:
            self._purge_expired(now)
            entry = self._entries.get(reference)
            if entry is None or any(entry.get(key) != value for key, value in {
                "operation_id": operation_id,
                "approval_id": approval_id,
                "request_id": request_id,
                "conversation_id": conversation_id,
                "operation_digest": operation_digest,
            }.items()):
                return None
            return {
                "reference": reference,
                "operation_id": entry["operation_id"],
                "approval_id": entry["approval_id"],
                "request_id": entry["request_id"],
                "conversation_id": entry["conversation_id"],
                "operation_digest": entry["operation_digest"],
                "application_id": entry["application_id"],
                "window_id": entry["window_id"],
                "window_frame": dict(entry["window_frame"]),
                "width": entry["width"],
                "height": entry["height"],
                "sha256": entry["sha256"],
                "observed_at": entry["observed_at"],
                "expires_at": entry["expires_at"],
            }

    def get(
        self,
        reference: str,
        *,
        operation_id: str,
        approval_id: str,
        request_id: str,
        conversation_id: str,
        operation_digest: str,
    ) -> bytes | None:
        now = self._now()
        with self._lock:
            self._purge_expired(now)
            entry = self._entries.get(reference)
            if entry is None or any(entry.get(key) != value for key, value in {
                "operation_id": operation_id,
                "approval_id": approval_id,
                "request_id": request_id,
                "conversation_id": conversation_id,
                "operation_digest": operation_digest,
            }.items()):
                return None
            return bytes(entry["image"])

    def claim_local_ocr_attempt(
        self,
        reference: str,
        *,
        operation_id: str,
        approval_id: str,
        request_id: str,
        conversation_id: str,
        operation_digest: str,
        application_id: str,
    ) -> bool:
        """Atomically consume the single OCR attempt for exact owned evidence.

        The claim lives on the canonical evidence entry, so it inherits the
        evidence TTL and request/operation cleanup. Failed OCR attempts remain
        consumed; retries must not repeatedly spawn the local Vision process.
        """
        identities = (
            operation_id,
            approval_id,
            request_id,
            conversation_id,
            application_id,
        )
        if (
            not isinstance(reference, str)
            or not reference
            or len(reference) > 128
            or any(
                not isinstance(value, str) or not value.strip() or len(value) > 256
                for value in identities
            )
            or not isinstance(operation_digest, str)
            or len(operation_digest) != 64
            or any(char not in "0123456789abcdef" for char in operation_digest)
        ):
            return False

        with self._lock:
            self._purge_expired(self._now())
            entry = self._entries.get(reference)
            if entry is None or any(
                entry.get(key) != value
                for key, value in {
                    "operation_id": operation_id,
                    "approval_id": approval_id,
                    "request_id": request_id,
                    "conversation_id": conversation_id,
                    "operation_digest": operation_digest,
                    "application_id": application_id,
                }.items()
            ):
                return False
            if entry.get("local_ocr_attempted") is True:
                return False
            entry["local_ocr_attempted"] = True
            return True

    def clear_request(self, request_id: str) -> int:
        with self._lock:
            refs = [ref for ref, item in self._entries.items() if item["request_id"] == request_id]
            attempts = [
                operation_id for operation_id, item in self._capture_attempts.items()
                if item["request_id"] == request_id
            ]
            for operation_id in attempts:
                attempt = self._capture_attempts.pop(operation_id)
                timer = attempt.get("timer")
                if isinstance(timer, threading.Timer):
                    timer.cancel()
            for ref in refs:
                entry = self._entries.pop(ref)
                timer = entry.get("timer")
                if isinstance(timer, threading.Timer):
                    timer.cancel()
                self._total_bytes -= len(entry["image"])
            return len(refs)

    def clear_operation(self, operation_id: str) -> int:
        with self._lock:
            refs = [ref for ref, item in self._entries.items() if item["operation_id"] == operation_id]
            attempt = self._capture_attempts.pop(operation_id, None)
            if attempt is not None:
                timer = attempt.get("timer")
                if isinstance(timer, threading.Timer):
                    timer.cancel()
            for ref in refs:
                entry = self._entries.pop(ref)
                timer = entry.get("timer")
                if isinstance(timer, threading.Timer):
                    timer.cancel()
                self._total_bytes -= len(entry["image"])
            return len(refs)

    def _expire_reference(self, reference: str) -> None:
        with self._lock:
            entry = self._entries.pop(reference, None)
            if entry is not None:
                timer = entry.get("timer")
                if isinstance(timer, threading.Timer):
                    timer.cancel()
                self._total_bytes -= len(entry["image"])

    def _purge_expired(self, now: datetime) -> None:
        timestamp = now.timestamp()
        expired_attempts = [
            operation_id for operation_id, item in self._capture_attempts.items()
            if item["expires_at_epoch"] <= timestamp
        ]
        for operation_id in expired_attempts:
            attempt = self._capture_attempts.pop(operation_id)
            timer = attempt.get("timer")
            if isinstance(timer, threading.Timer):
                timer.cancel()
        expired = [ref for ref, item in self._entries.items() if item["expires_at_epoch"] <= timestamp]
        for ref in expired:
            entry = self._entries.pop(ref)
            timer = entry.get("timer")
            if isinstance(timer, threading.Timer):
                timer.cancel()
            self._total_bytes -= len(entry["image"])
