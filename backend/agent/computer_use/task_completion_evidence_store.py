"""Durable, immutable evidence records for ADR-080 Task postconditions.

This store preserves Backend-captured local observations and their complete
Task/Session/Manifest binding. It does not decide whether a postcondition is
satisfied; that decision belongs to the independent Task verifier.
"""
from __future__ import annotations

import base64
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
_IDEMPOTENCY_KEY = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")


class TaskEvidenceConflict(ValueError):
    """Task evidence identity, digest, or idempotency conflict."""


class TaskEvidenceNotFound(LookupError):
    """No Task evidence record exists for the requested identity."""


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


class TaskCompletionEvidenceStore:
    """Single-Backend durable evidence store with atomic immutable JSON records."""

    SCHEMA_VERSION = 1
    MAX_RECORDS = 10_000
    MAX_RECORD_BYTES = 1_500_000
    MAX_CONTENT_BYTES = 1_048_576
    MAX_BATCH_SIZE = 32

    def __init__(self, storage_path: str | Path):
        if not isinstance(storage_path, (str, Path)) or not str(storage_path).strip():
            raise ValueError("storage_path must be a non-empty path")
        self.base_path = Path(storage_path)
        self.base_path.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.base_path.is_symlink() or not self.base_path.is_dir():
            raise ValueError("Task evidence storage root must be a real directory")
        self.records_path = self.base_path / "records"
        self.records_path.mkdir(mode=0o700, exist_ok=True)
        if self.records_path.is_symlink() or not self.records_path.is_dir():
            raise ValueError("Task evidence records path must be a real directory")
        self.lock_path = self.base_path / ".task-evidence.lock"
        self._thread_lock = threading.RLock()
        self._recover_incomplete_batches()

    @staticmethod
    def _open_regular_file(path: Path, *, flags: int, mode: int = 0o600, label: str) -> int:
        nofollow = getattr(os, "O_NOFOLLOW", None)
        if nofollow is None:
            raise RuntimeError("Task evidence storage requires O_NOFOLLOW support")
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
                        label="Task evidence lock file",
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

    def _fsync_records_directory(self) -> None:
        directory_fd = os.open(self.records_path, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)

    @staticmethod
    def _read_bounded_regular_file(path: Path, *, max_bytes: int, label: str) -> bytes | None:
        descriptor = None
        try:
            descriptor = TaskCompletionEvidenceStore._open_regular_file(
                path,
                flags=os.O_RDONLY,
                label=label,
            )
        except FileNotFoundError:
            return None
        try:
            if os.fstat(descriptor).st_size > max_bytes:
                raise ValueError(f"{label} exceeds its storage bound")
            chunks: list[bytes] = []
            remaining = max_bytes + 1
            while remaining:
                chunk = os.read(descriptor, min(4096, remaining))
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

    def _recover_incomplete_batches(self) -> None:
        """Roll back batches whose durable transaction marker survived a crash."""
        with self._locked():
            changed = False
            for journal in sorted(self.records_path.glob(".task-evidence-batch-*.txn")):
                try:
                    raw = self._read_bounded_regular_file(
                        journal,
                        max_bytes=8192,
                        label="Task evidence batch journal",
                    )
                    if raw is None:
                        raise ValueError("journal disappeared during recovery")
                    payload = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_json_keys)
                    if (
                        not isinstance(payload, dict)
                        or set(payload) != {"schema_version", "evidence_ids"}
                        or type(payload["schema_version"]) is not int
                        or payload["schema_version"] != 1
                        or not isinstance(payload["evidence_ids"], list)
                        or not payload["evidence_ids"]
                        or len(payload["evidence_ids"]) > self.MAX_BATCH_SIZE
                    ):
                        raise ValueError("journal schema mismatch")
                    evidence_ids = payload["evidence_ids"]
                    if (
                        any(
                            not isinstance(item, str) or not _OPAQUE_ID.fullmatch(item)
                            for item in evidence_ids
                        )
                        or len(set(evidence_ids)) != len(evidence_ids)
                    ):
                        raise ValueError("journal evidence identity mismatch")
                except (OSError, ValueError, TypeError, json.JSONDecodeError, RecursionError) as exc:
                    raise TaskEvidenceConflict(
                        "Incomplete Task evidence batch journal is corrupt"
                    ) from exc

                for evidence_id in evidence_ids:
                    target = self.records_path / f"{evidence_id}.json"
                    if target.is_symlink():
                        raise TaskEvidenceConflict(
                            "Task evidence recovery target cannot be a symlink"
                        )
                    if target.exists():
                        target.unlink()
                        changed = True
                journal.unlink()
                changed = True

            for temporary in self.records_path.glob(".task-evidence-*.tmp"):
                if temporary.is_symlink():
                    raise TaskEvidenceConflict("Task evidence staging file cannot be a symlink")
                temporary.unlink()
                changed = True

            if changed:
                self._fsync_records_directory()

    @staticmethod
    def _validate_text(value: Any, field: str, maximum: int) -> None:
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

    @staticmethod
    def _validate_digest(value: Any, field: str) -> None:
        if not isinstance(value, str) or not _SHA256.fullmatch(value):
            raise ValueError(f"{field} must be a lowercase SHA-256 digest")

    @staticmethod
    def _validate_opaque_id(value: Any, field: str) -> None:
        if not isinstance(value, str) or not _OPAQUE_ID.fullmatch(value):
            raise ValueError(f"{field} must be a 32-character lowercase hexadecimal ID")

    def _build_record(self, **values: Any) -> dict[str, Any]:
        """Validate and build one immutable record without performing I/O."""
        expected_fields = {
            "request_id", "session_id", "conversation_id", "task_sha256",
            "manifest_sha256", "application_id", "condition", "verifier_id",
            "evidence_source", "source_evidence_ref", "observed_at", "content",
            "idempotency_key",
        }
        if set(values) != expected_fields:
            raise ValueError("Task evidence record fields must match the exact schema")
        request_id = values.get("request_id")
        session_id = values.get("session_id")
        conversation_id = values.get("conversation_id")
        task_sha256 = values.get("task_sha256")
        manifest_sha256 = values.get("manifest_sha256")
        application_id = values.get("application_id")
        condition = values.get("condition")
        verifier_id = values.get("verifier_id")
        evidence_source = values.get("evidence_source")
        source_evidence_ref = values.get("source_evidence_ref")
        observed_at = values.get("observed_at")
        content = values.get("content")
        idempotency_key = values.get("idempotency_key")

        self._validate_text(request_id, "request_id", 256)
        self._validate_opaque_id(session_id, "session_id")
        self._validate_text(conversation_id, "conversation_id", 256)
        self._validate_digest(task_sha256, "task_sha256")
        self._validate_digest(manifest_sha256, "manifest_sha256")
        self._validate_text(application_id, "application_id", 256)
        if condition not in {"application_running", "application_focused"}:
            raise ValueError("unsupported Task postcondition")
        if verifier_id != "macos.operation_state.v1":
            raise ValueError("unsupported Task postcondition verifier")
        if evidence_source != "macos.accessibility":
            raise ValueError("unsupported Task postcondition evidence source")
        self._validate_text(source_evidence_ref, "source_evidence_ref", 256)
        self._validate_text(observed_at, "observed_at", 64)
        try:
            from datetime import datetime
            parsed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("observed_at must be timezone-aware ISO-8601") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("observed_at must include a timezone")
        if not isinstance(content, bytes) or not content or len(content) > self.MAX_CONTENT_BYTES:
            raise ValueError("Task evidence content must be non-empty and at most 1 MiB")
        if not isinstance(idempotency_key, str) or not _IDEMPOTENCY_KEY.fullmatch(idempotency_key):
            raise ValueError("Task evidence idempotency_key is invalid")

        content_sha256 = hashlib.sha256(content).hexdigest()
        evidence_id = hashlib.sha256(
            _canonical({
                "request_id": request_id,
                "session_id": session_id,
                "idempotency_key": idempotency_key,
            })
        ).hexdigest()[:32]
        record = {
            "schema_version": self.SCHEMA_VERSION,
            "evidence_id": evidence_id,
            "idempotency_key": idempotency_key,
            "request_id": request_id,
            "session_id": session_id,
            "conversation_id": conversation_id,
            "task_sha256": task_sha256,
            "manifest_sha256": manifest_sha256,
            "application_id": application_id,
            "condition": condition,
            "verifier_id": verifier_id,
            "evidence_source": evidence_source,
            "source_evidence_ref": source_evidence_ref,
            "observed_at": observed_at,
            "content_sha256": content_sha256,
            "content_base64": base64.b64encode(content).decode("ascii"),
        }
        if len(_canonical(record)) > self.MAX_RECORD_BYTES:
            raise ValueError("Task evidence record exceeds its storage bound")
        return record

    def store_observation(self, **values: Any) -> dict[str, Any]:
        """Persist one complete local observation without asserting its truth."""
        return self.store_observations([values])[0]

    def store_observations(
        self,
        observations: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Persist one bounded postcondition capture as an all-or-nothing batch.

        Every record is validated and staged before any target becomes visible.
        If a rename or directory sync fails, newly published records are removed
        before the error escapes. Existing idempotent records are never removed.
        """
        if (
            not isinstance(observations, list)
            or not observations
            or len(observations) > self.MAX_BATCH_SIZE
        ):
            raise ValueError("Task evidence batch must contain 1 to 32 observations")

        records = [self._build_record(**item) for item in observations]
        evidence_ids = [record["evidence_id"] for record in records]
        if len(set(evidence_ids)) != len(evidence_ids):
            raise ValueError("Task evidence batch contains duplicate idempotency identities")

        encoded_records = [(record, _canonical(record)) for record in records]
        targets = [
            (record, encoded, self.records_path / f"{record['evidence_id']}.json")
            for record, encoded in encoded_records
        ]
        with self._locked():
            existing_ids: set[str] = set()
            for record, _, target in targets:
                if target.is_symlink():
                    raise TaskEvidenceConflict("Task evidence records cannot be symlinks")
                if target.exists():
                    existing = self._read_path(target)
                    if existing != record:
                        raise TaskEvidenceConflict(
                            "Task evidence idempotency identity was reused"
                        )
                    existing_ids.add(record["evidence_id"])

            disk_records = list(self.records_path.glob("*.json"))
            if any(path.is_symlink() for path in disk_records):
                raise TaskEvidenceConflict("Task evidence records cannot be symlinks")
            new_count = len(records) - len(existing_ids)
            if len(disk_records) + new_count > self.MAX_RECORDS:
                raise ValueError("Task evidence record capacity has been reached")

            staged: list[tuple[str, Path]] = []
            published: list[Path] = []
            journal_path: Path | None = None
            try:
                for record, encoded, target in targets:
                    if record["evidence_id"] in existing_ids:
                        continue
                    fd, temporary = tempfile.mkstemp(
                        prefix=".task-evidence-",
                        suffix=".tmp",
                        dir=self.records_path,
                    )
                    staged.append((temporary, target))
                    with os.fdopen(fd, "wb") as stream:
                        os.fchmod(stream.fileno(), 0o600)
                        stream.write(encoded)
                        stream.flush()
                        os.fsync(stream.fileno())

                if staged:
                    journal_payload = _canonical({
                        "schema_version": 1,
                        "evidence_ids": [
                            record["evidence_id"]
                            for record, _, _ in targets
                            if record["evidence_id"] not in existing_ids
                        ],
                    })
                    journal_fd, journal_name = tempfile.mkstemp(
                        prefix=".task-evidence-batch-",
                        suffix=".txn",
                        dir=self.records_path,
                    )
                    journal_path = Path(journal_name)
                    with os.fdopen(journal_fd, "wb") as stream:
                        os.fchmod(stream.fileno(), 0o600)
                        stream.write(journal_payload)
                        stream.flush()
                        os.fsync(stream.fileno())
                    self._fsync_records_directory()

                for temporary, target in staged:
                    os.replace(temporary, target)
                    published.append(target)

                self._fsync_records_directory()
                if journal_path is not None:
                    journal_path.unlink()
                    self._fsync_records_directory()
            except Exception:
                rollback_complete = True
                for target in published:
                    try:
                        target.unlink(missing_ok=True)
                    except OSError:
                        rollback_complete = False
                # Keep the durable marker whenever rollback is incomplete.
                # A later Store initialization can retry cleanup rather than
                # silently accepting a partially published batch.
                if journal_path is not None and rollback_complete:
                    try:
                        journal_path.unlink(missing_ok=True)
                    except OSError:
                        rollback_complete = False
                try:
                    self._fsync_records_directory()
                except OSError:
                    # If the marker remains, startup recovery will reconcile
                    # the directory state before accepting further writes.
                    pass
                raise
            finally:
                for temporary, _ in staged:
                    try:
                        os.unlink(temporary)
                    except FileNotFoundError:
                        pass

        return [self._public(record) for record in records]

    def read_observation(
        self,
        *,
        evidence_id: str,
        request_id: str,
        session_id: str,
        conversation_id: str,
        task_sha256: str,
        manifest_sha256: str,
        application_id: str,
        condition: str,
    ) -> tuple[dict[str, Any], bytes]:
        self._validate_opaque_id(evidence_id, "evidence_id")
        # Readers share the Store lock with batch publication and startup
        # recovery, so no caller can observe an intermediate batch state.
        with self._locked():
            path = self.records_path / f"{evidence_id}.json"
            if path.is_symlink():
                raise TaskEvidenceConflict("Task evidence record cannot be a symlink")
            if not path.exists():
                raise TaskEvidenceNotFound(evidence_id)
            record = self._read_path(path)
            expected = (
                request_id, session_id, conversation_id, task_sha256,
                manifest_sha256, application_id, condition,
            )
            actual = (
                record["request_id"], record["session_id"], record["conversation_id"],
                record["task_sha256"], record["manifest_sha256"],
                record["application_id"], record["condition"],
            )
            if actual != expected:
                raise TaskEvidenceConflict("Task evidence does not match the requested Task/Session binding")
            try:
                content = base64.b64decode(record["content_base64"], validate=True)
            except (ValueError, TypeError) as exc:
                raise TaskEvidenceConflict("Task evidence content encoding is corrupt") from exc
            if (
                not content or len(content) > self.MAX_CONTENT_BYTES
                or hashlib.sha256(content).hexdigest() != record["content_sha256"]
            ):
                raise TaskEvidenceConflict("Task evidence content digest mismatch")
            return self._public(record), content

    def _read_path(self, path: Path) -> dict[str, Any]:
        descriptor = None
        try:
            descriptor = self._open_regular_file(
                path,
                flags=os.O_RDONLY,
                label="Task evidence record",
            )
            if os.fstat(descriptor).st_size > self.MAX_RECORD_BYTES:
                raise ValueError("Task evidence record exceeds its storage bound")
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
                raise ValueError("Task evidence record exceeds its storage bound")
            record = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_json_keys)
            required = {
                "schema_version", "evidence_id", "idempotency_key", "request_id",
                "session_id", "conversation_id", "task_sha256", "manifest_sha256",
                "application_id", "condition", "verifier_id", "evidence_source",
                "source_evidence_ref", "observed_at", "content_sha256", "content_base64",
            }
            if not isinstance(record, dict) or set(record) != required:
                raise ValueError("record fields mismatch")
            if (
                type(record["schema_version"]) is not int
                or record["schema_version"] != self.SCHEMA_VERSION
                or path.stem != record["evidence_id"]
            ):
                raise ValueError("record identity mismatch")
            self._validate_opaque_id(record["evidence_id"], "evidence_id")
            self._validate_opaque_id(record["session_id"], "session_id")
            # Validate every string before canonicalization: invalid surrogate
            # code points must become a typed corruption error, not escape as
            # UnicodeEncodeError from the digest calculation.
            for field, maximum in (
                ("request_id", 256), ("conversation_id", 256), ("application_id", 256),
                ("verifier_id", 192), ("evidence_source", 128),
                ("source_evidence_ref", 256), ("observed_at", 64),
                ("idempotency_key", 128),
            ):
                self._validate_text(record[field], field, maximum)
            expected_id = hashlib.sha256(_canonical({
                "request_id": record["request_id"],
                "session_id": record["session_id"],
                "idempotency_key": record["idempotency_key"],
            })).hexdigest()[:32]
            if record["evidence_id"] != expected_id:
                raise ValueError("evidence idempotency identity mismatch")
            self._validate_digest(record["task_sha256"], "task_sha256")
            self._validate_digest(record["manifest_sha256"], "manifest_sha256")
            self._validate_digest(record["content_sha256"], "content_sha256")
            if record["condition"] not in {"application_running", "application_focused"}:
                raise ValueError("condition mismatch")
            if record["verifier_id"] != "macos.operation_state.v1" or record["evidence_source"] != "macos.accessibility":
                raise ValueError("verifier/source mismatch")
            encoded = record["content_base64"]
            if not isinstance(encoded, str) or len(encoded) > ((self.MAX_CONTENT_BYTES + 2) // 3) * 4:
                raise ValueError("content encoding is oversized")
            content = base64.b64decode(encoded, validate=True)
            if not content or hashlib.sha256(content).hexdigest() != record["content_sha256"]:
                raise ValueError("content digest mismatch")
            return record

        except (OSError, UnicodeError, ValueError, TypeError, KeyError, json.JSONDecodeError, RecursionError) as exc:
            raise TaskEvidenceConflict("stored Task evidence record is corrupt") from exc
        finally:
            if descriptor is not None:
                os.close(descriptor)

    @staticmethod
    def _public(record: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in record.items() if key != "content_base64"}
