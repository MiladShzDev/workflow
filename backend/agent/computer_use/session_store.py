"""Durable snapshot and append-only event ledger for Computer Use Sessions."""
from __future__ import annotations

import errno
import fcntl
import json
import logging
import os
import stat
import threading
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from agent.computer_use.session_domain import (
    SESSION_EVENT_TYPES,
    TERMINAL_SESSION_STATUSES,
    SessionConflict,
    apply_session_event,
    canonical_json,
    parse_utc,
    utc_now,
    utc_stamp,
    validate_session_snapshot,
)
from agent.computer_use.session_lifecycle import assert_request_session_binding


class SessionNotFound(LookupError):
    """The requested Session does not exist."""


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _validate_json_nesting_depth(raw: bytes, *, max_depth: int) -> None:
    """Reject excessive JSON container nesting before invoking the JSON decoder."""
    depth = 0
    in_string = False
    escaped = False
    for byte in raw:
        if in_string:
            if escaped:
                escaped = False
            elif byte == 0x5C:
                escaped = True
            elif byte == 0x22:
                in_string = False
            continue
        if byte == 0x22:
            in_string = True
        elif byte in (0x7B, 0x5B):
            depth += 1
            if depth > max_depth:
                raise ValueError("JSON nesting exceeds its limit")
        elif byte in (0x7D, 0x5D):
            depth = max(0, depth - 1)


logger = logging.getLogger(__name__)


class ComputerUseSessionStore:
    """Single-backend durable Session store with CAS and append-only events.

    The event is fsynced before its snapshot. If the process stops between
    those writes, the event ledger is authoritative and repairs the snapshot
    on the next read. An uncertain or malformed ledger fails closed.
    """

    MAX_SESSIONS = 5000
    MAX_EVENTS_PER_SESSION = 10000
    MAX_EVENT_BYTES = 64 * 1024
    MAX_JSON_NESTING_DEPTH = 64
    SCHEMA_VERSION = 1

    def __init__(self, storage_path: str | Path = "data/computer_use_sessions") -> None:
        self.base_path = Path(storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        if self.base_path.is_symlink() or not self.base_path.is_dir():
            raise ValueError("Session storage root must be a real directory")
        self.sessions_path = self.base_path / "sessions"
        self.events_path = self.base_path / "events"
        self.sessions_path.mkdir(mode=0o700, exist_ok=True)
        self.events_path.mkdir(mode=0o700, exist_ok=True)
        self.lock_path = self.base_path / ".session-store.lock"
        self._directory_identities = {
            self.base_path: self._capture_directory_identity(
                self.base_path, label="Session storage root",
            ),
            self.sessions_path: self._capture_directory_identity(
                self.sessions_path, label="Session snapshot directory", mode=0o700,
            ),
            self.events_path: self._capture_directory_identity(
                self.events_path, label="Session event directory", mode=0o700,
            ),
        }
        self._thread_lock = threading.RLock()
        self._completion_attestation_store = None
        self._completion_request_state_getter = None
        self._completion_request_guard = None

    def bind_completion_attestation_store(
        self,
        store: Any,
        *,
        request_state_getter: Any,
        request_completion_guard: Any,
    ) -> None:
        """Bind the durable attestation ledger and authoritative parent Request lookup."""
        if not callable(getattr(store, "read_for_session", None)):
            raise TypeError("completion attestation store must support read_for_session")
        if not callable(request_state_getter) or not callable(request_completion_guard):
            raise TypeError("completion Request callbacks must be callable")
        if (
            self._completion_attestation_store is not None
            and (
                self._completion_attestation_store is not store
                or self._completion_request_state_getter is not request_state_getter
                or self._completion_request_guard is not request_completion_guard
            )
        ):
            raise SessionConflict("A different completion trust boundary is already bound")
        self._completion_attestation_store = store
        self._completion_request_state_getter = request_state_getter
        self._completion_request_guard = request_completion_guard

    @staticmethod
    def _validate_session_id(session_id: str) -> None:
        if (
            not isinstance(session_id, str) or len(session_id) != 32
            or any(char not in "0123456789abcdef" for char in session_id)
        ):
            raise ValueError("Invalid Session id")

    @staticmethod
    def _validate_idempotency_key(value: str) -> None:
        if (
            not isinstance(value, str) or not value.strip() or len(value) > 128
            or any(ord(char) < 32 for char in value)
        ):
            raise ValueError("Invalid Session event idempotency key")

    @staticmethod
    def _capture_directory_identity(
        path: Path,
        *,
        label: str,
        mode: int | None = None,
    ) -> tuple[int, int]:
        nofollow = getattr(os, "O_NOFOLLOW", None)
        directory_flag = getattr(os, "O_DIRECTORY", None)
        if nofollow is None or directory_flag is None:
            raise RuntimeError("Session storage requires O_NOFOLLOW and O_DIRECTORY support")
        try:
            descriptor = os.open(path, os.O_RDONLY | nofollow | directory_flag)
        except OSError as exc:
            if exc.errno in (errno.ELOOP, errno.ENOTDIR):
                raise ValueError(f"{label} must be a real directory, not a symlink") from exc
            raise ValueError(f"{label} is unavailable") from exc
        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISDIR(metadata.st_mode):
                raise ValueError(f"{label} must be a real directory")
            if mode is not None:
                os.fchmod(descriptor, mode)
            return metadata.st_dev, metadata.st_ino
        finally:
            os.close(descriptor)

    def _open_verified_directory(self, path: Path, *, label: str) -> int:
        expected = self._directory_identities.get(path)
        if expected is None:
            raise ValueError(f"{label} is not a registered Session directory")
        nofollow = getattr(os, "O_NOFOLLOW", None)
        directory_flag = getattr(os, "O_DIRECTORY", None)
        if nofollow is None or directory_flag is None:
            raise RuntimeError("Session storage requires O_NOFOLLOW and O_DIRECTORY support")
        try:
            descriptor = os.open(path, os.O_RDONLY | nofollow | directory_flag)
        except OSError as exc:
            if exc.errno in (errno.ELOOP, errno.ENOTDIR):
                raise ValueError(f"{label} must be a real directory, not a symlink") from exc
            raise
        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISDIR(metadata.st_mode):
                raise ValueError(f"{label} is not a directory")
            if (metadata.st_dev, metadata.st_ino) != expected:
                raise ValueError(f"{label} identity changed")
            return descriptor
        except BaseException:
            os.close(descriptor)
            raise

    def _list_session_ids(self, directory: Path, *, suffix: str) -> list[str]:
        """Enumerate Session files through the verified directory descriptor."""
        directory_fd = self._open_verified_directory(
            directory,
            label=(
                "Session snapshot directory"
                if directory == self.sessions_path
                else "Session event directory"
            ),
        )
        try:
            session_ids: list[str] = []
            for name in os.listdir(directory_fd):
                if not name.endswith(suffix):
                    continue
                session_id = name[:-len(suffix)]
                self._validate_session_id(session_id)
                try:
                    metadata = os.stat(
                        name, dir_fd=directory_fd, follow_symlinks=False,
                    )
                except FileNotFoundError:
                    continue
                if not stat.S_ISREG(metadata.st_mode):
                    raise ValueError("Session directory entry must be a regular file")
                session_ids.append(session_id)
            return sorted(session_ids)
        finally:
            os.close(directory_fd)

    def _session_file_exists(
        self,
        directory: Path,
        session_id: str,
        *,
        suffix: str,
    ) -> bool:
        self._validate_session_id(session_id)
        directory_fd = self._open_verified_directory(
            directory,
            label=(
                "Session snapshot directory"
                if directory == self.sessions_path
                else "Session event directory"
            ),
        )
        try:
            try:
                metadata = os.stat(
                    f"{session_id}{suffix}",
                    dir_fd=directory_fd,
                    follow_symlinks=False,
                )
            except FileNotFoundError:
                return False
            if not stat.S_ISREG(metadata.st_mode):
                raise ValueError("Session directory entry must be a regular file")
            return True
        finally:
            os.close(directory_fd)

    @staticmethod
    def _open_regular_file_at(
        directory_fd: int,
        name: str,
        *,
        flags: int,
        mode: int = 0o600,
        label: str,
    ) -> int:
        nofollow = getattr(os, "O_NOFOLLOW", None)
        if nofollow is None:
            raise RuntimeError("Session storage requires O_NOFOLLOW support")
        try:
            descriptor = os.open(
                name,
                flags | nofollow | getattr(os, "O_NONBLOCK", 0),
                mode,
                dir_fd=directory_fd,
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

    @staticmethod
    def _open_regular_file(
        path: Path,
        *,
        flags: int,
        mode: int = 0o600,
        label: str,
    ) -> int:
        nofollow = getattr(os, "O_NOFOLLOW", None)
        if nofollow is None:
            raise RuntimeError("Session storage requires O_NOFOLLOW support")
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

    @contextmanager
    def _locked(self) -> Iterator[None]:
        with self._thread_lock:
            directory_fd = self._open_verified_directory(
                self.base_path, label="Session storage root",
            )
            try:
                descriptor = self._open_regular_file_at(
                    directory_fd,
                    self.lock_path.name,
                    flags=os.O_CREAT | os.O_RDWR,
                    label="Session lock file",
                )
            finally:
                os.close(directory_fd)
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX)
                yield
            finally:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
                os.close(descriptor)

    def _snapshot_path(self, session_id: str) -> Path:
        self._validate_session_id(session_id)
        return self.sessions_path / f"{session_id}.json"

    def _events_path(self, session_id: str) -> Path:
        self._validate_session_id(session_id)
        return self.events_path / f"{session_id}.jsonl"

    def _write_snapshot(self, snapshot: dict[str, Any]) -> None:
        validate_session_snapshot(snapshot)
        target = self._snapshot_path(snapshot["session_id"])
        directory_fd = self._open_verified_directory(
            self.sessions_path, label="Session snapshot directory",
        )
        temporary: str | None = None
        try:
            temporary = f".session-{uuid.uuid4().hex}.tmp"
            descriptor = self._open_regular_file_at(
                directory_fd,
                temporary,
                flags=os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                label="Session snapshot temporary file",
            )
            try:
                view = memoryview(canonical_json(snapshot) + b"\n")
                while view:
                    written = os.write(descriptor, view)
                    if written <= 0:
                        raise OSError("Could not write the complete Session snapshot")
                    view = view[written:]
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
            os.replace(
                temporary, target.name,
                src_dir_fd=directory_fd, dst_dir_fd=directory_fd,
            )
            temporary = None
            os.fsync(directory_fd)
        finally:
            if temporary is not None:
                try:
                    os.unlink(temporary, dir_fd=directory_fd)
                except FileNotFoundError:
                    pass
            os.close(directory_fd)

    def _append_event(self, event: dict[str, Any]) -> None:
        session_id = event["session_id"]
        path = self._events_path(session_id)
        encoded = canonical_json(event) + b"\n"
        if len(encoded) > self.MAX_EVENT_BYTES:
            raise ValueError("Session event exceeds the maximum encoded size")
        directory_fd = self._open_verified_directory(
            self.events_path, label="Session event directory",
        )
        try:
            descriptor = self._open_regular_file_at(
                directory_fd, path.name,
                flags=os.O_CREAT | os.O_APPEND | os.O_RDWR,
                label="Session event ledger",
            )
            try:
                current_size = os.fstat(descriptor).st_size
                maximum_size = self.MAX_EVENTS_PER_SESSION * self.MAX_EVENT_BYTES
                if current_size + len(encoded) > maximum_size:
                    raise ValueError("Session event ledger exceeds its storage bound")
                view = memoryview(encoded)
                while view:
                    written = os.write(descriptor, view)
                    if written <= 0:
                        raise OSError("Could not append the complete Session event")
                    view = view[written:]
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)

    @staticmethod
    def _read_bounded_regular_file(
        path: Path,
        *,
        max_bytes: int,
        label: str,
        directory_fd: int | None = None,
    ) -> bytes | None:
        """Read one bounded regular file without following a symlink.

        The open/fstat/read sequence avoids the check-then-open symlink race
        that Path.is_file()/read_bytes() would leave at this trust boundary.
        """
        if type(max_bytes) is not int or max_bytes < 0:
            raise ValueError("max_bytes must be a non-negative integer")
        try:
            if directory_fd is None:
                descriptor = ComputerUseSessionStore._open_regular_file(
                    path, flags=os.O_RDONLY, label=label,
                )
            else:
                descriptor = ComputerUseSessionStore._open_regular_file_at(
                    directory_fd, path.name, flags=os.O_RDONLY, label=label,
                )
        except FileNotFoundError:
            return None
        try:
            metadata = os.fstat(descriptor)
            if metadata.st_size > max_bytes:
                raise ValueError(f"{label} exceeds its storage bound")
            chunks: list[bytes] = []
            remaining = max_bytes + 1
            while remaining:
                chunk = os.read(descriptor, min(1024 * 1024, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            raw = b"".join(chunks)
            if len(raw) > max_bytes:
                raise ValueError(f"{label} exceeds its storage bound")
            return raw
        finally:
            os.close(descriptor)

    def _read_events(self, session_id: str) -> list[dict[str, Any]]:
        path = self._events_path(session_id)
        directory_fd = self._open_verified_directory(
            self.events_path, label="Session event directory",
        )
        try:
            raw = self._read_bounded_regular_file(
                path,
                max_bytes=self.MAX_EVENTS_PER_SESSION * self.MAX_EVENT_BYTES,
                label="Session event ledger",
                directory_fd=directory_fd,
            )
        finally:
            os.close(directory_fd)
        if raw is None:
            return []
        if raw and not raw.endswith(b"\n"):
            raise ValueError("Session event ledger has an incomplete trailing record")
        lines = raw[:-1].split(b"\n") if raw else []
        events: list[dict[str, Any]] = []
        previous_snapshot = None
        seen_event_ids: set[str] = set()
        seen_idempotency_keys: set[str] = set()
        for expected_sequence, line in enumerate(lines, start=1):
            if not line or b"\r" in line or len(line) > self.MAX_EVENT_BYTES:
                raise ValueError("Session event ledger contains an invalid record size or separator")
            try:
                _validate_json_nesting_depth(
                    line, max_depth=self.MAX_JSON_NESTING_DEPTH,
                )
                event = json.loads(line, object_pairs_hook=_reject_duplicate_json_keys)
            except (UnicodeDecodeError, ValueError, RecursionError) as exc:
                raise ValueError("Session event ledger contains invalid JSON") from exc
            required = {
                "schema_version", "event_id", "session_id", "sequence",
                "revision", "event_type", "idempotency_key", "occurred_at",
                "payload", "snapshot",
            }
            if not isinstance(event, dict) or set(event) != required:
                raise ValueError("Session event fields are invalid")
            if (
                type(event["schema_version"]) is not int
                or event["schema_version"] != self.SCHEMA_VERSION
                or event["session_id"] != session_id
                or type(event["sequence"]) is not int
                or event["sequence"] != expected_sequence
                or type(event["revision"]) is not int
                or event["revision"] != expected_sequence
                or not isinstance(event["event_id"], str)
                or len(event["event_id"]) != 32
                or any(char not in "0123456789abcdef" for char in event["event_id"])
                or not isinstance(event["event_type"], str)
                or event["event_type"] not in SESSION_EVENT_TYPES
                or not isinstance(event["idempotency_key"], str)
                or not event["idempotency_key"].strip()
                or len(event["idempotency_key"]) > 128
                or any(ord(char) < 32 for char in event["idempotency_key"])
                or event["event_id"] in seen_event_ids
                or event["idempotency_key"] in seen_idempotency_keys
                or not isinstance(event["payload"], dict)
            ):
                raise ValueError("Session event identity or sequence is invalid")
            parse_utc(event["occurred_at"], "event.occurred_at")
            validate_session_snapshot(event["snapshot"])
            if (
                event["snapshot"]["session_id"] != session_id
                or event["snapshot"]["revision"] != expected_sequence
            ):
                raise ValueError("Session event snapshot binding is invalid")
            if previous_snapshot is not None:
                immutable = (
                    "session_id", "request_id", "conversation_id", "provider_id",
                    "model_id", "provider_fingerprint", "workspace_id", "task_postcondition_manifest",
                    "policy_fingerprint", "created_at", "deadline_at",
                )
                if any(
                    (key in event["snapshot"]) != (key in previous_snapshot)
                    or (
                        key in event["snapshot"]
                        and event["snapshot"][key] != previous_snapshot[key]
                    )
                    for key in immutable
                ):
                    raise ValueError("Session event changed immutable identity")
                if event["snapshot"]["revision"] != previous_snapshot["revision"] + 1:
                    raise ValueError("Session event revision is not monotonic")
            if previous_snapshot is None:
                if event["event_type"] != "SessionCreated":
                    raise ValueError("Session event ledger must begin with SessionCreated")
                base_snapshot = dict(event["snapshot"])
                base_snapshot["revision"] = 0
                base_snapshot["status"] = "created"
                base_snapshot["updated_at"] = base_snapshot["created_at"]
                base_snapshot["iteration_number"] = 0
                base_snapshot["active_iteration_id"] = None
                base_snapshot["active_tool_call_id"] = None
                base_snapshot["active_operation_id"] = None
                base_snapshot["tool_calls_used"] = 0
                base_snapshot["operations_used"] = 0
                base_snapshot["cancellation_state"] = "not_cancelled"
            else:
                base_snapshot = previous_snapshot
            completion_attestation = None
            if event["event_type"] == "SessionCompleted":
                store = self._completion_attestation_store
                manifest = base_snapshot.get("task_postcondition_manifest")
                if store is None or not isinstance(manifest, dict):
                    raise ValueError(
                        "Completed Session cannot be replayed without its Backend attestation store"
                    )
                try:
                    attestation_record = store.read_for_session(
                        session_id=session_id,
                        request_id=base_snapshot["request_id"],
                        conversation_id=base_snapshot["conversation_id"],
                        task_sha256=manifest["task_sha256"],
                        manifest_sha256=manifest["manifest_sha256"],
                    )
                except (LookupError, ValueError, OSError) as exc:
                    raise ValueError(
                        "Completed Session durable Task attestation is unavailable or invalid"
                    ) from exc
                candidate = attestation_record["attestation"]
                expected_payload = {
                    "attestation_id": attestation_record["attestation_id"],
                    "attestation_sha256": candidate["attestation_sha256"],
                    "manifest_sha256": manifest["manifest_sha256"],
                    "evidence_ids": [
                        item["evidence_id"] for item in candidate["postconditions"]
                    ],
                }
                if (
                    event["payload"] != expected_payload
                    or event["idempotency_key"] != f"task-completed:{candidate['attestation_sha256']}"
                ):
                    raise ValueError("SessionCompleted event does not match its durable attestation")
                completion_attestation = candidate
            expected_snapshot = apply_session_event(
                base_snapshot,
                event_type=event["event_type"],
                payload=event["payload"],
                occurred_at=parse_utc(event["occurred_at"], "event.occurred_at"),
                completion_attestation=completion_attestation,
            )
            if expected_snapshot != event["snapshot"]:
                raise ValueError("Session event does not reproduce its durable snapshot")
            previous_snapshot = event["snapshot"]
            seen_event_ids.add(event["event_id"])
            seen_idempotency_keys.add(event["idempotency_key"])
            events.append(event)
        if len(events) > self.MAX_EVENTS_PER_SESSION:
            raise ValueError("Session event count exceeds its bound")
        return events

    def _load_locked(self, session_id: str) -> dict[str, Any] | None:
        events = self._read_events(session_id)
        snapshot_path = self._snapshot_path(session_id)
        directory_fd = self._open_verified_directory(
            self.sessions_path, label="Session snapshot directory",
        )
        try:
            snapshot_raw = self._read_bounded_regular_file(
                snapshot_path,
                max_bytes=self.MAX_EVENT_BYTES,
                label="Session snapshot",
                directory_fd=directory_fd,
            )
        finally:
            os.close(directory_fd)
        if not events:
            if snapshot_raw is not None:
                raise ValueError("Session snapshot exists without an event ledger")
            return None
        latest = events[-1]["snapshot"]
        if snapshot_raw is not None:
            try:
                _validate_json_nesting_depth(
                    snapshot_raw, max_depth=self.MAX_JSON_NESTING_DEPTH,
                )
                snapshot = json.loads(
                    snapshot_raw.decode("utf-8"),
                    object_pairs_hook=_reject_duplicate_json_keys,
                )
                validate_session_snapshot(snapshot)
            except (UnicodeDecodeError, ValueError, RecursionError):
                snapshot = None
            if snapshot is not None and snapshot["revision"] > latest["revision"]:
                raise ValueError("Session snapshot is ahead of its event ledger")
            if snapshot == latest:
                return dict(snapshot)
        self._write_snapshot(latest)
        return dict(latest)

    def create(
        self,
        snapshot: dict[str, Any],
        *,
        idempotency_key: str,
    ) -> dict[str, Any]:
        validate_session_snapshot(snapshot)
        self._validate_idempotency_key(idempotency_key)
        session_id = snapshot.get("session_id")
        self._validate_session_id(session_id)
        if snapshot.get("revision") != 0:
            raise ValueError("New Session snapshot must start at revision zero")
        with self._locked():
            existing = self._find_by_request_locked(snapshot["request_id"])
            if existing is not None:
                immutable = (
                    "request_id", "conversation_id", "provider_id", "model_id",
                    "provider_fingerprint", "workspace_id", "task_postcondition_manifest", "policy_fingerprint",
                    "created_at", "deadline_at",
                )
                if any(existing.get(key) != snapshot.get(key) for key in immutable):
                    raise SessionConflict("Request already owns a different Computer Use Session")
                return existing
            known_ids = set(self._list_session_ids(self.sessions_path, suffix=".json"))
            known_ids.update(self._list_session_ids(self.events_path, suffix=".jsonl"))
            if len(known_ids) >= self.MAX_SESSIONS:
                raise ValueError("Computer Use Session store capacity has been reached")
            if (
                self._session_file_exists(self.sessions_path, session_id, suffix=".json")
                or self._session_file_exists(self.events_path, session_id, suffix=".jsonl")
            ):
                raise SessionConflict("Generated Session id already exists")
            occurred_at = parse_utc(snapshot["created_at"], "created_at")
            created = apply_session_event(
                snapshot,
                event_type="SessionCreated",
                payload={"request_id": snapshot["request_id"]},
                occurred_at=occurred_at,
            )
            event = {
                "schema_version": self.SCHEMA_VERSION,
                "event_id": uuid.uuid4().hex,
                "session_id": session_id,
                "sequence": 1,
                "revision": 1,
                "event_type": "SessionCreated",
                "idempotency_key": idempotency_key,
                "occurred_at": utc_stamp(occurred_at),
                "payload": {"request_id": snapshot["request_id"]},
                "snapshot": created,
            }
            self._append_event(event)
            self._write_snapshot(created)
            return dict(created)

    def _find_by_request_locked(self, request_id: str) -> dict[str, Any] | None:
        for session_id in self._list_session_ids(self.sessions_path, suffix=".json"):
            snapshot = self._load_locked(session_id)
            if snapshot is not None and snapshot["request_id"] == request_id:
                return snapshot
        # An event can be durable even if the first snapshot write was interrupted.
        for session_id in self._list_session_ids(self.events_path, suffix=".jsonl"):
            if self._session_file_exists(self.sessions_path, session_id, suffix=".json"):
                continue
            snapshot = self._load_locked(session_id)
            if snapshot is not None and snapshot["request_id"] == request_id:
                return snapshot
        return None

    def get(self, session_id: str) -> dict[str, Any] | None:
        with self._locked():
            snapshot = self._load_locked(session_id)
            return dict(snapshot) if snapshot is not None else None

    def find_by_request(self, request_id: str) -> dict[str, Any] | None:
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            raise ValueError("Invalid Request id")
        with self._locked():
            snapshot = self._find_by_request_locked(request_id)
            return dict(snapshot) if snapshot is not None else None

    def list_events(self, session_id: str) -> list[dict[str, Any]]:
        with self._locked():
            events = self._read_events(session_id)
            return [
                {key: value for key, value in event.items() if key != "snapshot"}
                for event in events
            ]

    def record_event(
        self,
        session_id: str,
        *,
        expected_revision: int,
        event_type: str,
        payload: dict[str, Any],
        idempotency_key: str,
        increment_iteration: bool = False,
    ) -> dict[str, Any]:
        self._validate_session_id(session_id)
        self._validate_idempotency_key(idempotency_key)
        if type(expected_revision) is not int or expected_revision < 1:
            raise ValueError("expected_revision must be a positive integer")
        if not isinstance(event_type, str) or event_type not in SESSION_EVENT_TYPES or event_type == "SessionCreated" or not isinstance(payload, dict):
            raise ValueError("Invalid Session event")
        if event_type == "SessionCompleted":
            raise SessionConflict(
                "Use record_completed_event with a persisted Backend Task attestation"
            )
        if len(canonical_json(payload)) > self.MAX_EVENT_BYTES // 2:
            raise ValueError("Session event payload exceeds its bound")
        with self._locked():
            events = self._read_events(session_id)
            for event in events:
                if event["idempotency_key"] == idempotency_key:
                    if event["event_type"] != event_type or event["payload"] != payload:
                        raise SessionConflict("Session event idempotency key was reused")
                    current = self._load_locked(session_id)
                    return {"session": current, "event": {key: value for key, value in event.items() if key != "snapshot"}}
            current = self._load_locked(session_id)
            if current is None:
                raise SessionNotFound(session_id)
            if current["revision"] != expected_revision:
                raise SessionConflict("Session revision conflict")
            now = utc_now()
            deadline = parse_utc(current["deadline_at"], "deadline_at")
            if now >= deadline and event_type not in {
                "SessionExpired", "ReconciliationRequired", "Reconciled",
                "SessionCancellationRequested",
            }:
                raise SessionConflict("Session deadline has expired")
            if current["cancellation_state"] != "not_cancelled" and event_type not in {
                "SessionCancelled", "SessionExpired", "ReconciliationRequired", "Reconciled",
            }:
                raise SessionConflict("Session cancellation prevents further events")
            if current["status"] in TERMINAL_SESSION_STATUSES:
                raise SessionConflict("Terminal Session cannot accept events")
            if len(events) >= self.MAX_EVENTS_PER_SESSION:
                raise ValueError("Session event ledger capacity has been reached")
            updated = apply_session_event(
                current,
                event_type=event_type,
                payload=payload,
                occurred_at=now,
                increment_iteration=increment_iteration,
            )
            event = {
                "schema_version": self.SCHEMA_VERSION,
                "event_id": uuid.uuid4().hex,
                "session_id": session_id,
                "sequence": updated["revision"],
                "revision": updated["revision"],
                "event_type": event_type,
                "idempotency_key": idempotency_key,
                "occurred_at": utc_stamp(now),
                "payload": payload,
                "snapshot": updated,
            }
            self._append_event(event)
            self._write_snapshot(updated)
            return {
                "session": dict(updated),
                "event": {key: value for key, value in event.items() if key != "snapshot"},
            }

    def record_completed_event(
        self,
        session_id: str,
        *,
        expected_revision: int,
        attestation_sha256: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        """Serialize trusted completion against parent Request cancellation/terminalization."""
        self._validate_session_id(session_id)
        guard = self._completion_request_guard
        if not callable(guard):
            raise SessionConflict("Backend Task completion Request guard is unavailable")
        session = self.get(session_id)
        if session is None:
            raise SessionNotFound(session_id)
        accepted, result = guard(
            session["request_id"],
            lambda: self._record_completed_event_under_request_lock(
                session_id,
                expected_revision=expected_revision,
                attestation_sha256=attestation_sha256,
                idempotency_key=idempotency_key,
            ),
        )
        if accepted is not True:
            raise SessionConflict("Parent Request is not active for Task completion")
        return result

    def _record_completed_event_under_request_lock(
        self,
        session_id: str,
        *,
        expected_revision: int,
        attestation_sha256: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        self._validate_session_id(session_id)
        self._validate_idempotency_key(idempotency_key)
        if type(expected_revision) is not int or expected_revision < 1:
            raise ValueError("expected_revision must be a positive integer")
        if (
            not isinstance(attestation_sha256, str) or len(attestation_sha256) != 64
            or any(char not in "0123456789abcdef" for char in attestation_sha256)
        ):
            raise ValueError("attestation_sha256 must be a lowercase SHA-256 digest")
        if idempotency_key != f"task-completed:{attestation_sha256}":
            raise ValueError("Session completion idempotency key must bind the attestation digest")
        store = self._completion_attestation_store
        if store is None:
            raise SessionConflict("Backend Task completion attestation store is unavailable")

        with self._locked():
            events = self._read_events(session_id)
            current = self._load_locked(session_id)
            if current is None:
                raise SessionNotFound(session_id)
            request_state_getter = self._completion_request_state_getter
            request_state = (
                request_state_getter(current["request_id"])
                if callable(request_state_getter) else None
            )
            if (
                not isinstance(request_state, dict)
                or request_state.get("request_id") != current["request_id"]
                or request_state.get("computer_use_enabled") is not True
                or request_state.get("status") not in {"running", "awaiting_computer_use"}
            ):
                raise SessionConflict("Parent Request is not active for Task completion")
            try:
                assert_request_session_binding(request_state, current)
            except SessionConflict as exc:
                raise SessionConflict(
                    "Parent Request and Session identity do not match for Task completion"
                ) from exc
            manifest = current.get("task_postcondition_manifest")
            if not isinstance(manifest, dict):
                raise SessionConflict("Session has no verifiable Task postcondition manifest")
            try:
                record = store.read_for_session(
                    session_id=session_id,
                    request_id=current["request_id"],
                    conversation_id=current["conversation_id"],
                    task_sha256=manifest["task_sha256"],
                    manifest_sha256=manifest["manifest_sha256"],
                )
            except (LookupError, ValueError, OSError) as exc:
                raise SessionConflict("Persisted Task completion attestation is unavailable or invalid") from exc
            attestation = record["attestation"]
            if attestation["attestation_sha256"] != attestation_sha256:
                raise SessionConflict("Task completion attestation digest does not match")
            payload = {
                "attestation_id": record["attestation_id"],
                "attestation_sha256": attestation_sha256,
                "manifest_sha256": manifest["manifest_sha256"],
                "evidence_ids": [
                    item["evidence_id"] for item in attestation["postconditions"]
                ],
            }
            for event in events:
                if event["idempotency_key"] == idempotency_key:
                    if event["event_type"] != "SessionCompleted" or event["payload"] != payload:
                        raise SessionConflict("Session completion idempotency key was reused")
                    return {
                        "session": self._load_locked(session_id),
                        "event": {key: value for key, value in event.items() if key != "snapshot"},
                    }
            if current["revision"] != expected_revision:
                raise SessionConflict("Session revision conflict")
            now = utc_now()
            if now >= parse_utc(current["deadline_at"], "deadline_at"):
                raise SessionConflict("Session deadline has expired")
            if current["cancellation_state"] != "not_cancelled":
                raise SessionConflict("Session cancellation prevents completion")
            if current["status"] in TERMINAL_SESSION_STATUSES:
                raise SessionConflict("Terminal Session cannot accept events")
            if len(events) >= self.MAX_EVENTS_PER_SESSION:
                raise ValueError("Session event ledger capacity has been reached")
            updated = apply_session_event(
                current,
                event_type="SessionCompleted",
                payload=payload,
                occurred_at=now,
                completion_attestation=attestation,
            )
            event = {
                "schema_version": self.SCHEMA_VERSION,
                "event_id": uuid.uuid4().hex,
                "session_id": session_id,
                "sequence": updated["revision"],
                "revision": updated["revision"],
                "event_type": "SessionCompleted",
                "idempotency_key": idempotency_key,
                "occurred_at": utc_stamp(now),
                "payload": payload,
                "snapshot": updated,
            }
            self._append_event(event)
            self._write_snapshot(updated)
            return {
                "session": dict(updated),
                "event": {key: value for key, value in event.items() if key != "snapshot"},
            }

    def expire_due_sessions(self) -> int:
        """Durably expire bounded Sessions whose deadline elapsed while running."""
        with self._locked():
            session_ids = self._list_session_ids(self.events_path, suffix=".jsonl")
        expired = 0
        now = utc_now()
        for session_id in session_ids:
            snapshot = self.get(session_id)
            if snapshot is None or snapshot["status"] in TERMINAL_SESSION_STATUSES:
                continue
            if now < parse_utc(snapshot["deadline_at"], "deadline_at"):
                continue
            if snapshot["status"] == "reconciliation_required":
                # An unknown side effect remains non-replayable until independent
                # reconciliation establishes its outcome, even after the deadline.
                continue
            event_type = (
                "ReconciliationRequired"
                if snapshot["status"] == "executing"
                else "SessionExpired"
            )
            payload = (
                {
                    "operation_id": snapshot["active_operation_id"],
                    "reason": "deadline_elapsed_during_execution",
                }
                if event_type == "ReconciliationRequired"
                else {"reason": "session_deadline_elapsed"}
            )
            try:
                self.record_event(
                    session_id,
                    expected_revision=snapshot["revision"],
                    event_type=event_type,
                    payload=payload,
                    idempotency_key=f"deadline-{event_type.lower()}-{snapshot['revision']}",
                )
            except SessionConflict:
                # A concurrent transition won the revision race; the next sweep
                # will inspect the newly committed state.
                continue
            if event_type == "SessionExpired":
                expired += 1
        return expired

    def recover_interrupted(self) -> dict[str, int]:
        recovered = {
            "reconciliation_required": 0,
            "expired": 0,
            "cancelled": 0,
            "failed": 0,
            "deferred_provider_interactions": 0,
            "rejected": 0,
        }
        with self._locked():
            session_ids = self._list_session_ids(self.events_path, suffix=".jsonl")
        for session_id in session_ids:
            try:
            """Fence interrupted work; never replay a Tool Call or Operation."""
            recovered = {
                "reconciliation_required": 0,
                "expired": 0,
                "cancelled": 0,
                "failed": 0,
                "deferred_provider_interactions": 0,
            }
            with self._locked():
                session_ids = self._list_session_ids(self.events_path, suffix=".jsonl")
            for session_id in session_ids:
                snapshot = self.get(session_id)
                if snapshot is None or snapshot["status"] in TERMINAL_SESSION_STATUSES:
                    continue
                now = utc_now()
                if snapshot["status"] == "executing":
                    operation_id = snapshot["active_operation_id"]
                    if operation_id is None:
                        raise ValueError("Executing Session has no bound Operation to reconcile")
                    self.record_event(
                        session_id,
                        expected_revision=snapshot["revision"],
                        event_type="ReconciliationRequired",
                        payload={
                            "operation_id": operation_id,
                            "reason": "backend_restart_during_execution",
                        },
                        idempotency_key=f"recovery-unknown-{snapshot['revision']}",
                    )
                    recovered["reconciliation_required"] += 1
                elif snapshot["status"] == "reconciliation_required":
                    # Keep unknown side effects fenced for the independent reconciler.
                    continue
                elif now >= parse_utc(snapshot["deadline_at"], "deadline_at"):
                    self.record_event(
                        session_id,
                        expected_revision=snapshot["revision"],
                        event_type="SessionExpired",
                        payload={"reason": "deadline_elapsed_during_recovery"},
                        idempotency_key=f"recovery-expired-{snapshot['revision']}",
                    )
                    recovered["expired"] += 1
                elif snapshot["cancellation_state"] == "cancel_requested":
                    self.record_event(
                        session_id,
                        expected_revision=snapshot["revision"],
                        event_type="SessionCancelled",
                        payload={"reason": "cancellation_completed_during_recovery"},
                        idempotency_key=f"recovery-cancelled-{snapshot['revision']}",
                    )
                    recovered["cancelled"] += 1
                elif snapshot["active_iteration_id"] is not None and (
                    snapshot["status"] in {"active", "waiting_approval"}
                    and snapshot["active_operation_id"] is not None
                    and snapshot["active_tool_call_id"] is None
                ):
                    # An Operation proposal can be durable before its enclosing
                    # Provider interaction has completed. IterationCompleted rejects
                    # that state; do not fabricate Provider completion or fail startup.
                    if snapshot.get("active_provider_interaction_id") is not None:
                        recovered["deferred_provider_interactions"] += 1
                        continue
                    self.record_event(
                        session_id,
                        expected_revision=snapshot["revision"],
                        event_type="IterationCompleted",
                        payload={
                            "iteration_id": snapshot["active_iteration_id"],
                            "reason": "backend_restart_after_operation_proposal",
                        },
                        idempotency_key=f"recovery-iteration-completed-{snapshot['revision']}",
                    )
                elif (
                    snapshot["active_iteration_id"] is not None
                    or snapshot["active_tool_call_id"] is not None
                ):
                    self.record_event(
                        session_id,
                        expected_revision=snapshot["revision"],
                        event_type="SessionFailed",
                        payload={"reason": "backend_restart_during_iteration"},
                        idempotency_key=f"recovery-interrupted-{snapshot['revision']}",
                    )
                    recovered["failed"] += 1
            except Exception as exc:  # noqa: BLE001 - isolate corrupt/rejected recovery candidates.
                logger.error(
                    "COMPUTER_USE_SESSION_RECOVERY_CANDIDATE_FAILED session_id=%s error_type=%s",
                    session_id,
                    type(exc).__name__,
                )
                recovered["rejected"] += 1
                continue
        return recovered
