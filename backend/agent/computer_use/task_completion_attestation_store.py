"""Durable immutable storage for independently verified Task completion attestations.

Only verifier-produced candidates with a valid canonical digest are admitted.
The store does not verify observations or mutate Session lifecycle state.
"""
from __future__ import annotations

import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import threading
from typing import Any


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_OPAQUE_ID = re.compile(r"^[0-9a-f]{32}$")


class TaskCompletionAttestationConflict(ValueError):
    """A Task completion attestation conflicts with durable identity."""


class TaskCompletionAttestationNotFound(LookupError):
    """No Task completion attestation exists for the Session."""


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


class TaskCompletionAttestationStore:
    """Single-Backend, one-attestation-per-Session immutable ledger."""

    SCHEMA_VERSION = 1
    MAX_RECORD_BYTES = 64 * 1024
    MAX_RECORDS = 10_000

    def __init__(self, storage_path: str | Path):
        if not isinstance(storage_path, (str, Path)) or not str(storage_path).strip():
            raise ValueError("storage_path must be a non-empty path")
        self.base_path = Path(storage_path)
        self.base_path.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.base_path.is_symlink() or not self.base_path.is_dir():
            raise ValueError("Task attestation storage root must be a real directory")
        self.records_path = self.base_path / "records"
        self.records_path.mkdir(mode=0o700, exist_ok=True)
        if self.records_path.is_symlink() or not self.records_path.is_dir():
            raise ValueError("Task attestation records path must be a real directory")
        self.lock_path = self.base_path / ".task-attestation.lock"
        self._thread_lock = threading.RLock()

    @staticmethod
    def _open_regular_file(path: Path, *, flags: int, mode: int = 0o600, label: str) -> int:
        nofollow = getattr(os, "O_NOFOLLOW", None)
        if nofollow is None:
            raise RuntimeError("Task attestation storage requires O_NOFOLLOW support")
        try:
            descriptor = os.open(
                path,
                flags | nofollow | getattr(os, "O_NONBLOCK", 0),
                mode,
            )
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                raise ValueError(f"{label} must not be a symlink") from exc
            raise
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise ValueError(f"{label} is not a regular file")
            return descriptor
        except BaseException:
            os.close(descriptor)
            raise

    def _locked(self):
        class _Lock:
            def __init__(inner, store):
                inner.store = store
                inner.fd = None

            def __enter__(inner):
                inner.store._thread_lock.acquire()
                try:
                    inner.fd = inner.store._open_regular_file(
                        inner.store.lock_path,
                        flags=os.O_CREAT | os.O_RDWR,
                        label="Task attestation lock file",
                    )
                    fcntl.flock(inner.fd, fcntl.LOCK_EX)
                except Exception:
                    if inner.fd is not None:
                        os.close(inner.fd)
                        inner.fd = None
                    inner.store._thread_lock.release()
                    raise
                return None

            def __exit__(inner, exc_type, exc, tb):
                try:
                    if inner.fd is not None:
                        fcntl.flock(inner.fd, fcntl.LOCK_UN)
                        os.close(inner.fd)
                finally:
                    inner.store._thread_lock.release()
        return _Lock(self)

    @staticmethod
    def _validate_digest(value: Any, field: str) -> None:
        if not isinstance(value, str) or not _SHA256.fullmatch(value):
            raise ValueError(f"{field} must be a lowercase SHA-256 digest")

    @staticmethod
    def _validate_text(value: Any, field: str, maximum: int = 256) -> None:
        if (
            not isinstance(value, str) or not value or value != value.strip()
            or len(value) > maximum
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
        ):
            raise ValueError(f"{field} must be normalized bounded text")
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError(f"{field} must contain valid Unicode scalar values") from exc

    @classmethod
    def _validate_candidate(cls, candidate: Any) -> dict[str, Any]:
        required = {
            "schema_version", "request_id", "session_id", "session_revision", "conversation_id",
            "task_sha256", "manifest_sha256", "verifier_id", "evidence_source",
            "verified_at", "postconditions", "attestation_sha256",
        }
        if not isinstance(candidate, dict) or set(candidate) != required:
            raise ValueError("Task completion attestation fields are invalid")
        if type(candidate["schema_version"]) is not int or candidate["schema_version"] != cls.SCHEMA_VERSION:
            raise ValueError("Unsupported Task completion attestation schema")
        cls._validate_text(candidate["request_id"], "request_id")
        if not isinstance(candidate["session_id"], str) or not _OPAQUE_ID.fullmatch(candidate["session_id"]):
            raise ValueError("session_id must be a 32-character lowercase hexadecimal ID")
        if type(candidate["session_revision"]) is not int or candidate["session_revision"] < 1:
            raise ValueError("session_revision must be a positive integer")
        cls._validate_text(candidate["conversation_id"], "conversation_id")
        for field in ("task_sha256", "manifest_sha256", "attestation_sha256"):
            cls._validate_digest(candidate[field], field)
        if candidate["verifier_id"] != "macos.operation_state.v1":
            raise ValueError("Unsupported Task completion verifier")
        if candidate["evidence_source"] != "macos.accessibility":
            raise ValueError("Unsupported Task completion evidence source")
        cls._validate_text(candidate["verified_at"], "verified_at", 64)
        from datetime import datetime
        try:
            timestamp = datetime.fromisoformat(candidate["verified_at"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("verified_at must be timezone-aware ISO-8601") from exc
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("verified_at must include a timezone")
        postconditions = candidate["postconditions"]
        if not isinstance(postconditions, list) or not 1 <= len(postconditions) <= 8:
            raise ValueError("Task completion attestation must cover 1 to 8 postconditions")
        seen: set[tuple[str, str]] = set()
        for item in postconditions:
            if not isinstance(item, dict) or set(item) != {
                "condition", "application_id", "evidence_id", "content_sha256", "observed_at",
            }:
                raise ValueError("Task completion attestation postcondition is invalid")
            if not isinstance(item["condition"], str) or item["condition"] not in {
                "application_running", "application_focused",
            }:
                raise ValueError("Unsupported Task completion postcondition")
            cls._validate_text(item["application_id"], "application_id")
            if not isinstance(item["evidence_id"], str) or not _OPAQUE_ID.fullmatch(item["evidence_id"]):
                raise ValueError("evidence_id must be a 32-character lowercase hexadecimal ID")
            cls._validate_digest(item["content_sha256"], "content_sha256")
            cls._validate_text(item["observed_at"], "observed_at", 64)
            try:
                observed_at = datetime.fromisoformat(item["observed_at"].replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError("observed_at must be timezone-aware ISO-8601") from exc
            if observed_at.tzinfo is None or observed_at.utcoffset() is None:
                raise ValueError("observed_at must include a timezone")
            identity = (item["condition"], item["application_id"])
            if identity in seen:
                raise ValueError("Duplicate Task completion postcondition")
            seen.add(identity)
        body = {key: value for key, value in candidate.items() if key != "attestation_sha256"}
        expected = hashlib.sha256(_canonical(body)).hexdigest()
        if candidate["attestation_sha256"] != expected:
            raise ValueError("Task completion attestation digest mismatch")
        return dict(candidate)

    def persist(self, candidate: dict[str, Any]) -> dict[str, Any]:
        candidate = self._validate_candidate(candidate)
        session_id = candidate["session_id"]
        record = {
            "schema_version": self.SCHEMA_VERSION,
            "attestation_id": candidate["attestation_sha256"],
            "attestation": candidate,
        }
        encoded = _canonical(record)
        if len(encoded) > self.MAX_RECORD_BYTES:
            raise ValueError("Task completion attestation exceeds its storage bound")
        target = self.records_path / f"{session_id}.json"
        with self._locked():
            if target.exists() or target.is_symlink():
                existing = self._read_path(target)
                if existing != record:
                    raise TaskCompletionAttestationConflict(
                        "Session already has a different immutable completion attestation"
                    )
                return existing
            if len(list(self.records_path.glob("*.json"))) >= self.MAX_RECORDS:
                raise ValueError("Task completion attestation store capacity has been reached")
            fd, temporary = tempfile.mkstemp(
                prefix=".task-attestation-", suffix=".tmp", dir=self.records_path,
            )
            try:
                with os.fdopen(fd, "wb") as stream:
                    os.fchmod(stream.fileno(), 0o600)
                    stream.write(encoded)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, target)
                directory_fd = os.open(self.records_path, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        return record

    def read_for_session(
        self,
        *,
        session_id: str,
        request_id: str,
        conversation_id: str,
        task_sha256: str,
        manifest_sha256: str,
    ) -> dict[str, Any]:
        if not isinstance(session_id, str) or not _OPAQUE_ID.fullmatch(session_id):
            raise ValueError("Invalid Session id")
        path = self.records_path / f"{session_id}.json"
        if path.is_symlink():
            raise TaskCompletionAttestationConflict("Task attestation record cannot be a symlink")
        if not path.exists():
            raise TaskCompletionAttestationNotFound(session_id)
        record = self._read_path(path)
        candidate = record["attestation"]
        expected = (request_id, session_id, conversation_id, task_sha256, manifest_sha256)
        actual = (
            candidate["request_id"], candidate["session_id"], candidate["conversation_id"],
            candidate["task_sha256"], candidate["manifest_sha256"],
        )
        if actual != expected:
            raise TaskCompletionAttestationConflict(
                "Task completion attestation does not match the Session binding"
            )
        return record

    def _read_path(self, path: Path) -> dict[str, Any]:
        descriptor = None
        try:
            descriptor = self._open_regular_file(
                path,
                flags=os.O_RDONLY,
                label="Task attestation record",
            )
            if os.fstat(descriptor).st_size > self.MAX_RECORD_BYTES:
                raise ValueError("Task attestation record exceeds its storage bound")
            chunks: list[bytes] = []
            remaining = self.MAX_RECORD_BYTES + 1
            while remaining:
                chunk = os.read(descriptor, min(1024 * 1024, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            raw = b"".join(chunks)
            if len(raw) > self.MAX_RECORD_BYTES:
                raise ValueError("Task attestation record exceeds its storage bound")
            record = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_json_keys)
            if not isinstance(record, dict) or set(record) != {
                "schema_version", "attestation_id", "attestation",
            }:
                raise ValueError("record fields mismatch")
            candidate = self._validate_candidate(record["attestation"])
            if (
                type(record["schema_version"]) is not int
                or record["schema_version"] != self.SCHEMA_VERSION
                or path.stem != candidate["session_id"]
                or record["attestation_id"] != candidate["attestation_sha256"]
            ):
                raise ValueError("record identity mismatch")
            return record
        except (OSError, UnicodeError, ValueError, TypeError, KeyError, json.JSONDecodeError, RecursionError) as exc:
            raise TaskCompletionAttestationConflict("Stored Task attestation is corrupt") from exc
        finally:
            if descriptor is not None:
                os.close(descriptor)
