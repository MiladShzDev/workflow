"""Request-scoped temporary payload storage for the trusted Computer Use runtime.

This store is not a Workspace API and provides no path-based access to callers.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import secrets
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from agent.computer_use.temp_artifact_root import ManagedTempArtifactRoot
from agent.computer_use.data_envelope import (
    ComputerUseDataDirection,
    ComputerUseDataEnvelope,
    ComputerUseDataSensitivity,
    validate_computer_use_text_mime_type,
)


_logger = logging.getLogger(__name__)


class PayloadNotFound(LookupError):
    pass


class PayloadAccessDenied(PermissionError):
    pass


@dataclass(frozen=True)
class _PayloadRecord:
    path: Path
    envelope: ComputerUseDataEnvelope
    expires_at: float


class ComputerUsePayloadStore:
    """Private temp-file store with opaque references, request ownership and TTL."""

    DEFAULT_MAX_PAYLOAD_BYTES = 10 * 1024 * 1024
    DEFAULT_TTL_SECONDS = 300
    DEFAULT_MAX_TOTAL_BYTES = 50 * 1024 * 1024
    DEFAULT_MAX_ITEMS = 128
    MAX_TTL_SECONDS = 900

    def __init__(self, storage_dir: str | os.PathLike[str] | None = None, *,
                 max_payload_bytes: int = DEFAULT_MAX_PAYLOAD_BYTES,
                 max_total_bytes: int = DEFAULT_MAX_TOTAL_BYTES,
                 max_items: int = DEFAULT_MAX_ITEMS,
                 ttl_seconds: int = DEFAULT_TTL_SECONDS, clock=time.monotonic):
        if type(max_payload_bytes) is not int or not 1 <= max_payload_bytes <= 100 * 1024 * 1024:
            raise ValueError("max_payload_bytes must be between 1 byte and 100 MiB")
        if type(max_total_bytes) is not int or not 1 <= max_total_bytes <= 500 * 1024 * 1024:
            raise ValueError("max_total_bytes must be between 1 byte and 500 MiB")
        if type(max_items) is not int or not 1 <= max_items <= 10000:
            raise ValueError("max_items must be between 1 and 10000")
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= self.MAX_TTL_SECONDS:
            raise ValueError("ttl_seconds must be between 1 and 900")
        self._owns_dir = storage_dir is None
        self._managed_root = None
        if storage_dir is None:
            base_dir = Path(tempfile.gettempdir()) / "myagent-cu-payloads-v1"
            self._managed_root = ManagedTempArtifactRoot(
                base_dir, ttl_seconds=ttl_seconds, allowed_suffixes={".payload"}
            )
            self._root = self._managed_root.path
        else:
            self._root = Path(storage_dir)
            self._root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self._root.is_symlink() or not self._root.is_dir():
            raise ValueError("payload storage root must be a real directory")
        try:
            self._root.chmod(0o700)
        except OSError:
            if os.name == "posix":
                raise
        self._max_payload_bytes = max_payload_bytes
        self._max_total_bytes = max_total_bytes
        self._max_items = max_items
        self._ttl_seconds = ttl_seconds
        self._clock = clock
        self._records: dict[str, _PayloadRecord] = {}
        self._lock = threading.RLock()

    def stage(self, *, data: bytes, direction: ComputerUseDataDirection,
              media_type: str, source: str, destination: str, request_id: str,
              sensitivity: ComputerUseDataSensitivity = ComputerUseDataSensitivity.CONFIDENTIAL
              ) -> ComputerUseDataEnvelope:
        if not isinstance(data, bytes):
            raise ValueError("payload data must be bytes")
        if len(data) > self._max_payload_bytes:
            raise ValueError("payload exceeds configured size limit")
        if not isinstance(media_type, str) or len(media_type) > 127:
            raise ValueError("media_type must be a normalized MIME type")
        normalized_media_type = media_type.lower()
        validate_computer_use_text_mime_type(normalized_media_type)
        if not isinstance(direction, ComputerUseDataDirection):
            raise ValueError("invalid data direction")
        self._validate_content_type(normalized_media_type, data)
        if not isinstance(sensitivity, ComputerUseDataSensitivity):
            raise ValueError("invalid data sensitivity")
        for name, value in (("source", source), ("destination", destination), ("request_id", request_id)):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError(f"{name} must be a non-empty bounded string")

        payload_ref = secrets.token_urlsafe(32)
        filename = hashlib.sha256(payload_ref.encode("ascii")).hexdigest() + ".payload"
        target = self._root / filename
        digest = hashlib.sha256(data).hexdigest()
        envelope = ComputerUseDataEnvelope(
            direction=direction, payload_ref=payload_ref, media_type=normalized_media_type,
            byte_length=len(data), sha256=digest, source=source, destination=destination,
            request_id=request_id, sensitivity=sensitivity,
        )
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        except Exception:
            try:
                target.unlink(missing_ok=True)
            finally:
                raise
        with self._lock:
            self._purge_expired_locked()
            total_bytes = sum(item.envelope.byte_length for item in self._records.values())
            if len(self._records) >= self._max_items or total_bytes + len(data) > self._max_total_bytes:
                target.unlink(missing_ok=True)
                raise ValueError("payload store capacity has been reached")
            self._records[payload_ref] = _PayloadRecord(target, envelope, self._clock() + self._ttl_seconds)
        return envelope

    def read(self, payload_ref: str, *, request_id: str) -> bytes:
        if not isinstance(payload_ref, str) or not payload_ref or len(payload_ref) > 128:
            raise PayloadNotFound("payload reference was not found")
        with self._lock:
            self._purge_expired_locked()
            record = self._records.get(payload_ref)
            if record is None or record.expires_at <= self._clock():
                raise PayloadNotFound("payload reference was not found or has expired")
            if not isinstance(request_id, str) or not secrets.compare_digest(record.envelope.request_id, request_id):
                raise PayloadAccessDenied("payload belongs to a different request")
            try:
                data = record.path.read_bytes()
            except OSError as exc:
                self._records.pop(payload_ref, None)
                raise PayloadNotFound("payload bytes are unavailable") from exc
            if len(data) != record.envelope.byte_length or not secrets.compare_digest(
                hashlib.sha256(data).hexdigest(), record.envelope.sha256
            ):
                self._records.pop(payload_ref, None)
                record.path.unlink(missing_ok=True)
                raise PayloadNotFound("payload integrity check failed")
            return data

    @staticmethod
    def provider_destination(provider_id: str, model_id: str) -> str:
        """Return an unambiguous canonical destination identity for an exact model."""
        values = (provider_id, model_id)
        if any(
            not isinstance(value, str)
            or not value.strip()
            or len(value) > 256
            or any(ord(char) < 32 for char in value)
            for value in values
        ):
            raise ValueError("Provider/model destination identity is invalid")
        return json.dumps(list(values), ensure_ascii=False, separators=(",", ":"))

    def read_for_provider(
        self,
        payload_ref: str,
        *,
        request_id: str,
        provider_id: str,
        model_id: str,
    ) -> bytes:
        """Read one ingress payload only for its exact approved Provider/model.

        The destination stored in the immutable envelope is the authority. A
        caller cannot widen access by supplying another Provider or model, and
        egress payloads are never readable through this disclosure boundary.
        """
        identities = (request_id, provider_id, model_id)
        if any(
            not isinstance(value, str)
            or not value.strip()
            or len(value) > 256
            or any(ord(char) < 32 for char in value)
            for value in identities
        ):
            raise PayloadAccessDenied("payload destination identity is invalid")
        if not isinstance(payload_ref, str) or not payload_ref or len(payload_ref) > 128:
            raise PayloadNotFound("payload reference was not found")

        try:
            expected_destination = self.provider_destination(provider_id, model_id).encode("utf-8")
        except ValueError as exc:
            raise PayloadAccessDenied("payload destination identity is invalid") from exc
        with self._lock:
            self._purge_expired_locked()
            record = self._records.get(payload_ref)
            if record is None or record.expires_at <= self._clock():
                raise PayloadNotFound("payload reference was not found or has expired")
            envelope = record.envelope
            if not secrets.compare_digest(envelope.request_id.encode("utf-8"), request_id.encode("utf-8")):
                raise PayloadAccessDenied("payload belongs to a different request")
            if (
                envelope.direction is not ComputerUseDataDirection.COMPUTER_TO_AGENT
                or not secrets.compare_digest(envelope.destination.encode("utf-8"), expected_destination)
            ):
                raise PayloadAccessDenied("payload is not authorized for this Provider/model")
            try:
                data = record.path.read_bytes()
            except OSError as exc:
                self._records.pop(payload_ref, None)
                raise PayloadNotFound("payload bytes are unavailable") from exc
            if len(data) != envelope.byte_length or not secrets.compare_digest(
                hashlib.sha256(data).hexdigest(), envelope.sha256
            ):
                self._records.pop(payload_ref, None)
                record.path.unlink(missing_ok=True)
                raise PayloadNotFound("payload integrity check failed")
            return data

    def describe(self, payload_ref: str, *, request_id: str) -> ComputerUseDataEnvelope:
        with self._lock:
            self._purge_expired_locked()
            record = self._records.get(payload_ref)
            if record is None or record.expires_at <= self._clock():
                raise PayloadNotFound("payload reference was not found or has expired")
            if not isinstance(request_id, str) or not secrets.compare_digest(record.envelope.request_id, request_id):
                raise PayloadAccessDenied("payload belongs to a different request")
            return record.envelope

    def delete(self, payload_ref: str, *, request_id: str) -> bool:
        with self._lock:
            record = self._records.get(payload_ref)
            if record is None:
                return False
            if not isinstance(request_id, str) or not secrets.compare_digest(record.envelope.request_id, request_id):
                raise PayloadAccessDenied("payload belongs to a different request")
            record.path.unlink(missing_ok=True)
            self._records.pop(payload_ref, None)
            return True

    def cleanup(self) -> int:
        with self._lock:
            return self._purge_expired_locked()

    def close(self) -> bool:
        with self._lock:
            cleanup_failed = False
            for payload_ref, record in list(self._records.items()):
                try:
                    record.path.unlink(missing_ok=True)
                except OSError:
                    cleanup_failed = True
                    _logger.warning(
                        "COMPUTER_USE_PAYLOAD_CLOSE_CLEANUP_FAILED",
                        exc_info=True,
                    )
                    continue
                self._records.pop(payload_ref, None)
            if cleanup_failed:
                return False
            if self._managed_root is not None:
                return self._managed_root.close()
            if self._owns_dir:
                try:
                    self._root.rmdir()
                except OSError:
                    return False
            return True

    @staticmethod
    def _validate_content_type(media_type: str, data: bytes) -> None:
        """Validate UTF-8 text bytes for the exact Computer Use MIME allowlist."""
        validate_computer_use_text_mime_type(media_type)
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Computer Use text payload must be valid UTF-8") from exc
        if "\x00" in text:
            raise ValueError("Computer Use text payload must not contain NUL characters")
        if media_type == "application/json":
            def reject_non_json_constant(value: str):
                raise ValueError(f"invalid JSON constant: {value}")

            try:
                json.loads(text, parse_constant=reject_non_json_constant)
            except (json.JSONDecodeError, ValueError) as exc:
                raise ValueError("application/json payload must contain valid JSON") from exc


    def cleanup_request(self, request_id: str) -> int:
        """Delete every payload owned by one completed/expired request."""
        if not isinstance(request_id, str) or not request_id.strip():
            return 0
        with self._lock:
            refs = [
                key for key, record in self._records.items()
                if secrets.compare_digest(record.envelope.request_id, request_id)
            ]
            cleanup_errors = []
            removed = 0
            for key in refs:
                record = self._records[key]
                try:
                    record.path.unlink(missing_ok=True)
                except OSError as exc:
                    cleanup_errors.append(exc)
                    continue
                self._records.pop(key, None)
                removed += 1
            if cleanup_errors:
                raise cleanup_errors[0]
            return removed

    def _purge_expired_locked(self) -> int:
        now = self._clock()
        expired = [key for key, value in self._records.items() if value.expires_at <= now]
        removed = 0
        for key in expired:
            record = self._records[key]
            try:
                record.path.unlink(missing_ok=True)
            except OSError:
                _logger.warning(
                    "COMPUTER_USE_PAYLOAD_EXPIRY_CLEANUP_FAILED",
                    exc_info=True,
                )
                continue
            self._records.pop(key, None)
            removed += 1
        return removed
