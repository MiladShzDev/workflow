"""Bounded, request-owned, memory-only visual evidence for ADR-076 Batch 2."""
from __future__ import annotations

import hashlib
import secrets
import threading
from datetime import datetime, timedelta, timezone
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
        self._total_bytes = 0
        self._lock = threading.RLock()

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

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
        retention_seconds: int,
    ) -> dict[str, str]:
        if not isinstance(image, bytes) or not 33 <= len(image) <= self.MAX_IMAGE_BYTES:
            raise VisualEvidenceValidationError("visual image byte length is outside the allowed bound")
        if image[:8] != b"\x89PNG\r\n\x1a\n" or image[12:16] != b"IHDR":
            raise VisualEvidenceValidationError("visual evidence must be a PNG image")
        width = int.from_bytes(image[16:20], "big")
        height = int.from_bytes(image[20:24], "big")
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
        if type(retention_seconds) is not int or not 1 <= retention_seconds <= self.MAX_TTL_SECONDS:
            raise VisualEvidenceValidationError("visual evidence retention is outside the allowed bound")

        now = self._now()
        digest = hashlib.sha256(image).hexdigest()
        with self._lock:
            self._purge_expired(now)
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
                "sha256": digest,
                "observed_at": now.isoformat(),
                "expires_at": expires.isoformat(),
                "expires_monotonic": now.timestamp() + retention_seconds,
            }
            self._total_bytes += len(image)
            return {
                "reference": reference,
                "sha256": digest,
                "observed_at": now.isoformat(),
                "expires_at": expires.isoformat(),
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

    def clear_request(self, request_id: str) -> int:
        with self._lock:
            refs = [ref for ref, item in self._entries.items() if item["request_id"] == request_id]
            for ref in refs:
                self._total_bytes -= len(self._entries[ref]["image"])
                del self._entries[ref]
            return len(refs)

    def clear_operation(self, operation_id: str) -> int:
        with self._lock:
            refs = [ref for ref, item in self._entries.items() if item["operation_id"] == operation_id]
            for ref in refs:
                self._total_bytes -= len(self._entries[ref]["image"])
                del self._entries[ref]
            return len(refs)

    def _purge_expired(self, now: datetime) -> None:
        timestamp = now.timestamp()
        expired = [ref for ref, item in self._entries.items() if item["expires_monotonic"] <= timestamp]
        for ref in expired:
            self._total_bytes -= len(self._entries[ref]["image"])
            del self._entries[ref]
