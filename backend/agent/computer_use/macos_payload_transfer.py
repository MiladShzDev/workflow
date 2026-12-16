"""Bounded, approval-bound macOS file/image handoff for Computer Use.

This helper is deliberately not an approval system. Its caller must invoke it
only after the canonical per-Action approval has been claimed. It never accepts
provider-authored paths or shell commands and does not claim UI-effect
verification from the `open` helper result.
"""
from __future__ import annotations

import hashlib
import logging
import os
import platform
import secrets
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from agent.computer_use.data_envelope import ComputerUseDataDirection
from agent.computer_use.temp_artifact_root import ManagedTempArtifactRoot
from agent.computer_use.payload_store import (
    ComputerUsePayloadStore,
    PayloadAccessDenied,
    PayloadNotFound,
)
from agent.process_manager import ProcessManager


_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MacOSPayloadTransferResult:
    success: bool
    message: str
    transfer_ref: str | None = None
    status: str = "failed"


@dataclass(frozen=True)
class _StagedTransfer:
    path: Path
    request_id: str
    expires_at: float


class MacOSPayloadTransfer:
    """Open one approved, request-owned payload in one explicit macOS app.

    Staged files are private (0700 directory / 0600 file), named from a digest,
    and retained until TTL cleanup because generic applications may read files
    asynchronously after `open` returns. The opaque transfer_ref is the only
    cleanup handle exposed to callers.
    """

    _MIME_EXTENSIONS = {
        "text/plain": ".txt",
        "text/markdown": ".md",
        "application/json": ".json",
        "text/csv": ".csv",
    }

    def __init__(
        self,
        payload_store: ComputerUsePayloadStore,
        process_manager: ProcessManager,
        *,
        staging_dir: str | os.PathLike[str] | None = None,
        ttl_seconds: int = 300,
        clock=time.monotonic,
    ) -> None:
        if not isinstance(payload_store, ComputerUsePayloadStore):
            raise TypeError("a trusted ComputerUsePayloadStore is required")
        if not callable(getattr(process_manager, "run", None)):
            raise TypeError("a managed ProcessManager is required")
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 900:
            raise ValueError("ttl_seconds must be between 1 and 900")
        self._store = payload_store
        self._process_manager = process_manager
        self._ttl_seconds = ttl_seconds
        self._clock = clock
        self._lock = threading.RLock()
        self._records: dict[str, _StagedTransfer] = {}
        self._owns_dir = staging_dir is None
        self._managed_root = None
        if staging_dir is None:
            base_dir = Path(tempfile.gettempdir()) / "myagent-cu-transfers-v1"
            self._managed_root = ManagedTempArtifactRoot(
                base_dir,
                ttl_seconds=ttl_seconds,
                allowed_suffixes=set(self._MIME_EXTENSIONS.values()),
            )
            self._root = self._managed_root.path
        else:
            self._root = Path(staging_dir)
            self._root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self._root.is_symlink() or not self._root.is_dir():
            raise ValueError("transfer staging root must be a real directory")
        self._root.chmod(0o700)

    def open_approved_payload(
        self,
        *,
        payload_ref: str,
        request_id: str,
        expected_sha256: str,
        expected_media_type: str,
        target_application: str,
        timeout_seconds: int,
        expected_source: str | None = None,
    ) -> MacOSPayloadTransferResult:
        """Stage and dispatch an already-approved payload; never verifies UI state."""
        if platform.system() != "Darwin":
            return MacOSPayloadTransferResult(False, "Payload import is available only on macOS")
        if not isinstance(target_application, str) or (
            not target_application or target_application != target_application.strip()
            or target_application.startswith("-") or len(target_application) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in target_application)
        ):
            return MacOSPayloadTransferResult(False, "A valid explicit target application is required")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 120:
            return MacOSPayloadTransferResult(False, "Transfer timeout is outside the allowed range")
        if not isinstance(expected_sha256, str) or len(expected_sha256) != 64:
            return MacOSPayloadTransferResult(False, "An approved SHA-256 digest is required")
        if not isinstance(expected_media_type, str):
            return MacOSPayloadTransferResult(False, "An approved MIME type is required")
        if expected_source is not None and (
            not isinstance(expected_source, str) or not expected_source.strip()
            or len(expected_source) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in expected_source)
        ):
            return MacOSPayloadTransferResult(False, "An approved payload source identity is required")

        try:
            envelope = self._store.describe(payload_ref, request_id=request_id)
            if envelope.direction is not ComputerUseDataDirection.AGENT_TO_COMPUTER:
                return MacOSPayloadTransferResult(False, "Payload direction is not approved for computer egress")
            if envelope.destination != target_application:
                return MacOSPayloadTransferResult(False, "Payload destination does not match the approved application")
            if expected_source is not None and envelope.source != expected_source:
                return MacOSPayloadTransferResult(False, "Payload source does not match the approved source identity")
            if envelope.media_type != expected_media_type.lower():
                return MacOSPayloadTransferResult(False, "Payload MIME type does not match the approved MIME type")
            if not secrets.compare_digest(envelope.sha256, expected_sha256):
                return MacOSPayloadTransferResult(False, "Payload digest does not match the approved digest")
            extension = self._MIME_EXTENSIONS.get(envelope.media_type)
            if extension is None:
                return MacOSPayloadTransferResult(False, "Payload MIME type has no supported macOS import strategy")
            data = self._store.read(payload_ref, request_id=request_id)
        except (PayloadNotFound, PayloadAccessDenied, ValueError) as exc:
            return MacOSPayloadTransferResult(False, str(exc) or "Approved payload is unavailable")

        if len(data) != envelope.byte_length or not secrets.compare_digest(
            hashlib.sha256(data).hexdigest(), expected_sha256
        ):
            return MacOSPayloadTransferResult(False, "Payload integrity verification failed")

        self.cleanup_expired()
        transfer_ref = secrets.token_urlsafe(32)
        target = self._root / (hashlib.sha256(transfer_ref.encode("ascii")).hexdigest() + extension)
        try:
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        except OSError:
            target.unlink(missing_ok=True)
            return MacOSPayloadTransferResult(False, "Could not stage the approved payload securely")

        with self._lock:
            self._records[transfer_ref] = _StagedTransfer(
                path=target, request_id=request_id, expires_at=self._clock() + self._ttl_seconds
            )

        try:
            result = self._process_manager.run(
                "open", ["-a", target_application, str(target)], Path.cwd(), timeout_seconds
            )
        except (OSError, RuntimeError, ValueError) as exc:
            return MacOSPayloadTransferResult(
                False, str(exc) or "macOS import dispatch failed", transfer_ref, "unknown"
            )
        if result.cancelled or result.timed_out:
            return MacOSPayloadTransferResult(
                False, "macOS import dispatch ended without a definitive outcome",
                transfer_ref, "unknown"
            )
        if not result.success:
            return MacOSPayloadTransferResult(
                False, result.message or "macOS import dispatch failed",
                transfer_ref, "unknown"
            )
        return MacOSPayloadTransferResult(
            True,
            "Payload handed to the selected application; content acceptance was not independently verified",
            transfer_ref,
            "dispatched_unverified",
        )

    def cleanup(self, transfer_ref: str, *, request_id: str) -> bool:
        if not isinstance(transfer_ref, str) or not transfer_ref:
            return False
        with self._lock:
            record = self._records.get(transfer_ref)
            if record is None:
                return False
            if not secrets.compare_digest(record.request_id, request_id):
                raise PayloadAccessDenied("staged transfer belongs to a different request")
            record.path.unlink(missing_ok=True)
            self._records.pop(transfer_ref, None)
            return True

    def cleanup_expired(self) -> int:
        now = self._clock()
        with self._lock:
            expired = [
                ref for ref, record in self._records.items() if record.expires_at <= now
            ]
            removed = 0
            for ref in expired:
                record = self._records[ref]
                try:
                    record.path.unlink(missing_ok=True)
                except OSError:
                    _logger.warning(
                        "COMPUTER_USE_STAGED_TRANSFER_EXPIRY_CLEANUP_FAILED",
                        exc_info=True,
                    )
                    continue
                self._records.pop(ref, None)
                removed += 1
            return removed


    def cleanup_request(self, request_id: str) -> int:
        """Remove every staged transfer owned by one completed/expired request."""
        if not isinstance(request_id, str) or not request_id.strip():
            return 0
        with self._lock:
            refs = [
                ref for ref, record in self._records.items()
                if secrets.compare_digest(record.request_id, request_id)
            ]
            cleanup_errors = []
            removed = 0
            for ref in refs:
                record = self._records[ref]
                try:
                    record.path.unlink(missing_ok=True)
                except OSError as exc:
                    cleanup_errors.append(exc)
                    continue
                self._records.pop(ref, None)
                removed += 1
            if cleanup_errors:
                raise cleanup_errors[0]
            return removed

    def close(self) -> bool:
        with self._lock:
            cleanup_failed = False
            for transfer_ref, record in list(self._records.items()):
                try:
                    record.path.unlink(missing_ok=True)
                except OSError:
                    cleanup_failed = True
                    _logger.warning(
                        "COMPUTER_USE_STAGED_TRANSFER_CLOSE_CLEANUP_FAILED",
                        exc_info=True,
                    )
                    continue
                self._records.pop(transfer_ref, None)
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
