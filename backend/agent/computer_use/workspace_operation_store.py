"""Separate immutable approval ledger for ADR-080 CU-F Workspace mutations and tests."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import secrets
import stat
import tempfile
import threading
import uuid
from collections.abc import Mapping
from contextlib import contextmanager
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from typing import Any

from agent.actions.protocol import ActionProtocol


_LOGGER = logging.getLogger(__name__)


class WorkspaceOperationError(ValueError):
    """A Workspace Operation cannot be safely canonicalized or admitted."""


class WorkspaceOperationStore:
    SCHEMA_VERSION = 1
    POLICY_VERSION = "adr080-workspace-actions-v1"
    TEST_POLICY_VERSION = "adr080-workspace-tests-v1"
    MAX_TTL_SECONDS = 900
    MAX_ACTIONS = 8
    MAX_ENVELOPE_BYTES = 128 * 1024
    ALLOWED_ACTIONS = frozenset({
        "create_file", "write_file", "delete_file", "move_file", "create_directory",
    })
    _SHA256 = re.compile(r"^[0-9a-f]{64}$")
    _ID = re.compile(r"^[0-9a-f]{32}$")
    MAX_EXECUTION_LEASE_SECONDS = 300

    def __init__(self, storage_path: str | Path, *, ttl_seconds: int = 300) -> None:
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= self.MAX_TTL_SECONDS:
            raise ValueError("Workspace Operation TTL must be between 1 and 900 seconds")
        self.base_path = Path(storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.ttl_seconds = ttl_seconds
        self._lock = threading.RLock()
        self._lock_path = self.base_path / ".workspace-operation-store.lock"

    @contextmanager
    def _exclusive_lock(self):
        """Serialize ledger transactions across threads and OS processes.

        The persistent lock file is deliberately separate from atomic JSON
        records. Unsupported platforms fail closed rather than silently
        reverting to process-local synchronization.
        """
        with self._lock:
            flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
            descriptor = os.open(self._lock_path, flags, 0o600)
            try:
                if not stat.S_ISREG(os.fstat(descriptor).st_mode) or self._lock_path.is_symlink():
                    raise WorkspaceOperationError("workspace_operation_lock_file_invalid")
                if os.name == "nt":
                    import msvcrt

                    if os.fstat(descriptor).st_size == 0:
                        os.write(descriptor, b"0")
                        os.fsync(descriptor)
                    os.lseek(descriptor, 0, os.SEEK_SET)
                    msvcrt.locking(descriptor, msvcrt.LK_LOCK, 1)
                    try:
                        yield
                    finally:
                        os.lseek(descriptor, 0, os.SEEK_SET)
                        msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
                elif os.name == "posix":
                    import fcntl

                    fcntl.flock(descriptor, fcntl.LOCK_EX)
                    try:
                        yield
                    finally:
                        fcntl.flock(descriptor, fcntl.LOCK_UN)
                else:
                    raise WorkspaceOperationError("workspace_operation_process_lock_unsupported")
            finally:
                os.close(descriptor)

    @staticmethod
    def _canonical(value: Any) -> bytes:
        try:
            return json.dumps(value, ensure_ascii=False, sort_keys=True,
                              separators=(",", ":"), allow_nan=False).encode("utf-8")
        except (TypeError, ValueError, UnicodeError) as exc:
            raise WorkspaceOperationError("workspace_operation_not_canonical_json") from exc

    @classmethod
    def _path(cls, value: Any) -> str:
        if (type(value) is not str or not value or value != value.strip()
            or len(value) > 512 or "\\" in value
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in value)):
            raise WorkspaceOperationError("workspace_operation_path_invalid")
        path = PurePosixPath(value)
        if path.is_absolute() or str(path) != value or any(p in {"", ".", ".."} for p in value.split("/")):
            raise WorkspaceOperationError("workspace_operation_path_not_contained")
        return value

    @classmethod
    def _actions(cls, value: Any) -> tuple[list[dict[str, Any]], list[str]]:
        if type(value) is not list or not 1 <= len(value) <= cls.MAX_ACTIONS:
            raise WorkspaceOperationError("workspace_operation_action_count_invalid")
        try:
            normalized = ActionProtocol.normalize_many_strict(value)
        except (TypeError, ValueError) as exc:
            raise WorkspaceOperationError("workspace_operation_action_protocol_rejected") from exc
        if len(normalized) != len(value):
            raise WorkspaceOperationError("workspace_operation_action_cardinality_changed")
        actions, paths = [], []
        parameter_contracts = {
            "create_file": (frozenset({"path", "content"}), frozenset({"path", "content"})),
            "write_file": (frozenset({"path", "content"}), frozenset({"path", "content", "expected_prior_sha256"})),
            "delete_file": (frozenset({"path"}), frozenset({"path"})),
            "move_file": (frozenset({"source", "destination"}), frozenset({"source", "destination"})),
            "create_directory": (frozenset({"path"}), frozenset({"path"})),
        }
        for action in normalized:
            if action.name not in cls.ALLOWED_ACTIONS:
                raise WorkspaceOperationError("workspace_operation_action_not_allowed")
            parameters = deepcopy(action.parameters)
            required, allowed = parameter_contracts[action.name]
            keys = set(parameters)
            if not required.issubset(keys) or not keys.issubset(allowed):
                raise WorkspaceOperationError("workspace_operation_action_parameters_invalid")
            if "content" in parameters and (
                type(parameters["content"]) is not str or len(parameters["content"]) > 65536
            ):
                raise WorkspaceOperationError("workspace_operation_action_content_invalid")
            if "expected_prior_sha256" in parameters and (
                type(parameters["expected_prior_sha256"]) is not str
                or not cls._SHA256.fullmatch(parameters["expected_prior_sha256"])
            ):
                raise WorkspaceOperationError("workspace_operation_prior_digest_invalid")
            candidates = ([parameters["source"], parameters["destination"]]
                          if action.name == "move_file" else [parameters["path"]])
            paths.extend(cls._path(candidate) for candidate in candidates)
            actions.append({"name": action.name, "parameters": parameters})
        if len(set(paths)) > 16:
            raise WorkspaceOperationError("workspace_operation_path_count_invalid")
        if len(cls._canonical(actions)) > cls.MAX_ENVELOPE_BYTES:
            raise WorkspaceOperationError("workspace_operation_payload_too_large")
        return actions, sorted(set(paths))

    @classmethod
    def build_envelope(
        cls, *, proposal: Mapping[str, Any], request_id: str, session_id: str,
        conversation_id: str, provider_id: str, model_id: str, workspace_id: str,
        policy_fingerprint: str,
    ) -> tuple[dict[str, Any], str]:
        if type(proposal) is not dict or set(proposal) != {"intent", "actions", "deadline_seconds"}:
            raise WorkspaceOperationError("workspace_operation_proposal_fields_invalid")
        identities = {
            "request_id": request_id, "session_id": session_id,
            "conversation_id": conversation_id, "provider_id": provider_id,
            "model_id": model_id, "workspace_id": workspace_id,
        }
        if any(type(v) is not str or not v.strip() or len(v) > 256 for v in identities.values()):
            raise WorkspaceOperationError("workspace_operation_identity_invalid")
        if not cls._ID.fullmatch(workspace_id):
            raise WorkspaceOperationError("workspace_operation_workspace_id_invalid")
        if type(policy_fingerprint) is not str or not cls._SHA256.fullmatch(policy_fingerprint):
            raise WorkspaceOperationError("workspace_operation_policy_fingerprint_invalid")
        intent, deadline = proposal["intent"], proposal["deadline_seconds"]
        if (type(intent) is not str or not intent.strip() or len(intent) > 1024
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in intent)):
            raise WorkspaceOperationError("workspace_operation_intent_invalid")
        if type(deadline) is not int or not 1 <= deadline <= 300:
            raise WorkspaceOperationError("workspace_operation_deadline_invalid")
        actions, paths = cls._actions(proposal["actions"])
        envelope = {
            "schema_version": cls.SCHEMA_VERSION, "operation_id": uuid.uuid4().hex,
            **identities, "policy_version": cls.POLICY_VERSION,
            "policy_fingerprint": policy_fingerprint, "intent": intent.strip(),
            "actions": actions, "allowed_paths": paths, "deadline_seconds": deadline,
        }
        if len(cls._canonical(envelope)) > cls.MAX_ENVELOPE_BYTES:
            raise WorkspaceOperationError("workspace_operation_payload_too_large")
        return envelope, cls._digest(envelope)

    @classmethod
    def build_test_envelope(
        cls, *, target: str, target_sha256: str, deadline_seconds: int,
        request_id: str, session_id: str, conversation_id: str,
        provider_id: str, model_id: str, workspace_id: str,
        policy_fingerprint: str,
    ) -> tuple[dict[str, Any], str]:
        """Build a separately approved, fixed-profile Python test Operation."""
        identities = {
            "request_id": request_id, "session_id": session_id,
            "conversation_id": conversation_id, "provider_id": provider_id,
            "model_id": model_id, "workspace_id": workspace_id,
        }
        if any(type(value) is not str or not value.strip() or len(value) > 256
               for value in identities.values()):
            raise WorkspaceOperationError("workspace_test_identity_invalid")
        if not cls._ID.fullmatch(workspace_id):
            raise WorkspaceOperationError("workspace_test_workspace_id_invalid")
        if type(policy_fingerprint) is not str or not cls._SHA256.fullmatch(policy_fingerprint):
            raise WorkspaceOperationError("workspace_test_policy_fingerprint_invalid")
        target = cls._path(target)
        target_parts = target.split("/")
        name = target_parts[-1]
        if (
            any(part.startswith("-") for part in target_parts)
            or not name.startswith("test_")
            or not name.endswith(".py")
        ):
            raise WorkspaceOperationError("workspace_test_target_not_allowed")
        if type(target_sha256) is not str or not cls._SHA256.fullmatch(target_sha256):
            raise WorkspaceOperationError("workspace_test_target_digest_invalid")
        if type(deadline_seconds) is not int or not 1 <= deadline_seconds <= 300:
            raise WorkspaceOperationError("workspace_test_deadline_invalid")
        envelope = {
            "schema_version": cls.SCHEMA_VERSION,
            "operation_id": uuid.uuid4().hex,
            **identities,
            "policy_version": cls.TEST_POLICY_VERSION,
            "policy_fingerprint": policy_fingerprint,
            "operation_kind": "workspace_tests",
            "intent": f"Run the approved Python pytest target {target}",
            "actions": [],
            "allowed_paths": [target],
            "test_plan": {
                "profile": "python_pytest",
                "target": target,
                "target_sha256": target_sha256,
            },
            "deadline_seconds": deadline_seconds,
        }
        if len(cls._canonical(envelope)) > cls.MAX_ENVELOPE_BYTES:
            raise WorkspaceOperationError("workspace_test_operation_too_large")
        return envelope, cls._digest(envelope)

    @classmethod
    def _digest(cls, envelope: Mapping[str, Any]) -> str:
        return hashlib.sha256(cls._canonical({
            "schema_version": cls.SCHEMA_VERSION,
            "policy_version": envelope.get("policy_version", cls.POLICY_VERSION),
            "policy_fingerprint": envelope["policy_fingerprint"],
            "envelope": dict(envelope),
        })).hexdigest()

    @classmethod
    def verify_digest(cls, envelope: Mapping[str, Any], digest: str) -> bool:
        if type(envelope) is not dict or type(digest) is not str:
            return False
        try:
            return cls._SHA256.fullmatch(digest) is not None and cls._digest(envelope) == digest
        except (KeyError, TypeError, ValueError, WorkspaceOperationError):
            return False

    def create(self, *, envelope: dict[str, Any], digest: str, idempotency_key: str) -> dict[str, Any]:
        if not self.verify_digest(envelope, digest):
            raise WorkspaceOperationError("workspace_operation_digest_invalid")
        if type(idempotency_key) is not str or not idempotency_key or len(idempotency_key) > 256:
            raise WorkspaceOperationError("workspace_operation_idempotency_invalid")
        operation_id = envelope.get("operation_id")
        if type(operation_id) is not str or not self._ID.fullmatch(operation_id):
            raise WorkspaceOperationError("workspace_operation_id_invalid")
        now = datetime.now(UTC)
        with self._exclusive_lock():
            for path in sorted(self.base_path.glob("*.json")):
                old = self._read_path(path)
                if old["request_id"] != envelope["request_id"] or old["idempotency_key"] != idempotency_key:
                    continue
                candidate = deepcopy(envelope)
                candidate["operation_id"] = old["operation_id"]
                if candidate != old["envelope"] or self._digest(candidate) != old["operation_digest"]:
                    raise WorkspaceOperationError("workspace_operation_idempotency_conflict")
                return self._public(old)
            record = {
                "schema_version": self.SCHEMA_VERSION, "operation_id": operation_id,
                "approval_id": uuid.uuid4().hex, "request_id": envelope["request_id"],
                "session_id": envelope["session_id"], "conversation_id": envelope["conversation_id"],
                "provider_id": envelope["provider_id"], "model_id": envelope["model_id"],
                "workspace_id": envelope["workspace_id"], "operation_digest": digest,
                "envelope": deepcopy(envelope), "status": "awaiting_user_approval",
                "idempotency_key": idempotency_key, "created_at": now.isoformat(),
                "expires_at": (
                    now + timedelta(seconds=min(
                        self.ttl_seconds, envelope["deadline_seconds"],
                    ))
                ).isoformat(),
                "decision_at": None,
                "execution_claimed_at": None,
                "execution_finished_at": None,
                "execution_result_code": None,
                "execution_lease_id": None,
                "execution_lease_expires_at": None,
            }
            self._write(record)
            return self._public(record)

    def get(self, operation_id: str) -> dict[str, Any] | None:
        if type(operation_id) is not str or not self._ID.fullmatch(operation_id):
            raise ValueError("invalid Workspace Operation id")
        with self._exclusive_lock():
            path = self.base_path / f"{operation_id}.json"
            if not path.exists():
                return None
            record = self._read_path(path)
            if self._expire(record):
                self._write(record)
            return self._public(record)

    def list_for_conversation(self, conversation_id: str) -> list[dict[str, Any]]:
        if type(conversation_id) is not str or not conversation_id.strip():
            raise ValueError("conversation_id is required")
        with self._exclusive_lock():
            result = []
            for path in sorted(self.base_path.glob("*.json")):
                record = self._read_path(path)
                if self._expire(record):
                    self._write(record)
                if record["conversation_id"] == conversation_id:
                    result.append(self._public(record))
            return result

    def decide(self, operation_id: str, *, approval_id: str, expected_digest: str,
               request_id: str, conversation_id: str, decision: str) -> dict[str, Any]:
        if decision not in {"approved", "rejected"}:
            raise ValueError("invalid Workspace Operation decision")
        if type(operation_id) is not str or not self._ID.fullmatch(operation_id):
            raise ValueError("invalid Workspace Operation id")
        with self._exclusive_lock():
            path = self.base_path / f"{operation_id}.json"
            if not path.exists():
                raise KeyError("workspace_operation_not_found")
            record = self._read_path(path)
            if (record["approval_id"] != approval_id or record["operation_digest"] != expected_digest
                or record["request_id"] != request_id or record["conversation_id"] != conversation_id):
                raise WorkspaceOperationError("workspace_operation_decision_binding_mismatch")
            if self._expire(record):
                self._write(record)
                raise WorkspaceOperationError("workspace_operation_expired")
            if record["status"] in {"approved", "rejected"}:
                if record["status"] == decision:
                    return self._public(record)
                raise WorkspaceOperationError("workspace_operation_conflicting_decision")
            if record["status"] != "awaiting_user_approval":
                raise WorkspaceOperationError("workspace_operation_not_pending")
            record["status"] = decision
            record["decision_at"] = datetime.now(UTC).isoformat()
            self._write(record)
            return self._public(record)


    def claim_for_execution(
        self, operation_id: str, *, expected_digest: str, request_id: str,
        session_id: str, conversation_id: str, workspace_id: str,
        policy_fingerprint: str,
    ) -> dict[str, Any]:
        """Durably consume one approved Operation before any Action side effect.

        An executing record is never claimable again. Startup recovery must turn
        abandoned executing records into outcome_unknown, not replay them.
        """
        expected = {
            "operation_digest": expected_digest,
            "request_id": request_id,
            "session_id": session_id,
            "conversation_id": conversation_id,
            "workspace_id": workspace_id,
        }
        if (
            type(operation_id) is not str or not self._ID.fullmatch(operation_id)
            or any(type(value) is not str or not value for value in expected.values())
            or type(policy_fingerprint) is not str
            or not self._SHA256.fullmatch(policy_fingerprint)
        ):
            raise WorkspaceOperationError("workspace_operation_claim_identity_invalid")
        with self._exclusive_lock():
            path = self.base_path / f"{operation_id}.json"
            if not path.exists():
                raise KeyError("workspace_operation_not_found")
            record = self._read_path(path)
            if any(record.get(key) != value for key, value in expected.items()):
                raise WorkspaceOperationError("workspace_operation_claim_binding_mismatch")
            envelope = record["envelope"]
            if (
                envelope.get("policy_fingerprint") != policy_fingerprint
                or not self.verify_digest(envelope, expected_digest)
            ):
                raise WorkspaceOperationError("workspace_operation_claim_policy_or_digest_stale")
            if record["status"] != "approved":
                raise WorkspaceOperationError("workspace_operation_not_approved_or_already_consumed")
            try:
                expires_at = datetime.fromisoformat(record["expires_at"])
                if expires_at.tzinfo is None or expires_at.utcoffset() is None:
                    raise ValueError("naive expiry")
            except (TypeError, ValueError) as exc:
                raise WorkspaceOperationError("workspace_operation_expiry_invalid") from exc
            if expires_at.astimezone(UTC) <= datetime.now(UTC):
                record["status"] = "expired"
                record["decision_at"] = datetime.now(UTC).isoformat()
                self._write(record)
                raise WorkspaceOperationError("workspace_operation_expired")
            claimed_at = datetime.now(UTC)
            try:
                operation_expiry = datetime.fromisoformat(record["expires_at"])
                if operation_expiry.tzinfo is None or operation_expiry.utcoffset() is None:
                    raise ValueError("naive operation expiry")
            except (TypeError, ValueError) as exc:
                raise WorkspaceOperationError("workspace_operation_expiry_invalid") from exc
            lease_deadline = min(
                claimed_at + timedelta(seconds=min(
                    envelope["deadline_seconds"], self.MAX_EXECUTION_LEASE_SECONDS,
                )),
                operation_expiry.astimezone(UTC),
            )
            if lease_deadline <= claimed_at:
                raise WorkspaceOperationError("workspace_operation_execution_deadline_elapsed")
            record["status"] = "executing"
            record["execution_claimed_at"] = claimed_at.isoformat()
            record["execution_lease_id"] = secrets.token_hex(32)
            record["execution_lease_expires_at"] = lease_deadline.isoformat()
            self._write(record)
            # The lease token is returned only to the trusted execution caller;
            # ordinary get/list projections must never disclose it to Desktop/API.
            return self._public(record, include_execution_lease=True)

    def finish_execution(
        self, operation_id: str, *, expected_digest: str, execution_lease_id: str,
        result_code: str,
    ) -> dict[str, Any]:
        """Persist a known terminal result; never retries an executing Operation."""
        allowed_codes = {
            "workspace_action_succeeded", "workspace_action_rejected",
            "workspace_action_failed_before_effect", "workspace_tests_succeeded",
            "workspace_tests_failed", "workspace_tests_failed_before_start",
        }
        if (
            type(operation_id) is not str or not self._ID.fullmatch(operation_id)
            or type(expected_digest) is not str or not self._SHA256.fullmatch(expected_digest)
            or type(execution_lease_id) is not str
            or not self._SHA256.fullmatch(execution_lease_id)
            or type(result_code) is not str or result_code not in allowed_codes
        ):
            raise WorkspaceOperationError("workspace_operation_result_invalid")
        with self._exclusive_lock():
            path = self.base_path / f"{operation_id}.json"
            if not path.exists():
                raise KeyError("workspace_operation_not_found")
            record = self._read_path(path)
            is_test_operation = record["envelope"].get("operation_kind") == "workspace_tests"
            is_test_result = result_code.startswith("workspace_tests_")
            if is_test_operation != is_test_result:
                raise WorkspaceOperationError("workspace_operation_result_kind_mismatch")
            if record["operation_digest"] != expected_digest:
                raise WorkspaceOperationError("workspace_operation_result_digest_mismatch")
            if record["status"] != "executing":
                raise WorkspaceOperationError("workspace_operation_not_executing")
            if record["execution_lease_id"] != execution_lease_id:
                raise WorkspaceOperationError("workspace_operation_execution_lease_mismatch")
            if self._lease_expired(record):
                raise WorkspaceOperationError("workspace_operation_execution_lease_expired")
            record["status"] = (
                "succeeded" if result_code in {
                    "workspace_action_succeeded", "workspace_tests_succeeded",
                } else "failed"
            )
            record["execution_result_code"] = result_code
            record["execution_finished_at"] = datetime.now(UTC).isoformat()
            record["execution_lease_id"] = None
            record["execution_lease_expires_at"] = None
            self._write(record)
            return self._public(record)

    def mark_execution_outcome_unknown(
        self, operation_id: str, *, expected_digest: str, execution_lease_id: str,
        result_code: str = "workspace_action_outcome_unknown",
    ) -> dict[str, Any]:
        """Fence an ambiguous side effect permanently; it is never replayed."""
        if (
            type(operation_id) is not str or not self._ID.fullmatch(operation_id)
            or type(expected_digest) is not str or not self._SHA256.fullmatch(expected_digest)
            or type(execution_lease_id) is not str
            or not self._SHA256.fullmatch(execution_lease_id)
            or type(result_code) is not str
            or result_code not in {
                "workspace_action_outcome_unknown", "workspace_tests_outcome_unknown",
            }
        ):
            raise WorkspaceOperationError("workspace_operation_unknown_identity_invalid")
        with self._exclusive_lock():
            path = self.base_path / f"{operation_id}.json"
            if not path.exists():
                raise KeyError("workspace_operation_not_found")
            record = self._read_path(path)
            is_test_operation = record["envelope"].get("operation_kind") == "workspace_tests"
            if is_test_operation != (result_code == "workspace_tests_outcome_unknown"):
                raise WorkspaceOperationError("workspace_operation_unknown_kind_mismatch")
            if record["operation_digest"] != expected_digest:
                raise WorkspaceOperationError("workspace_operation_unknown_digest_mismatch")
            if record["status"] != "executing":
                raise WorkspaceOperationError("workspace_operation_not_executing")
            if record["execution_lease_id"] != execution_lease_id:
                raise WorkspaceOperationError("workspace_operation_execution_lease_mismatch")
            if self._lease_expired(record):
                raise WorkspaceOperationError("workspace_operation_execution_lease_expired")
            record["status"] = "outcome_unknown"
            record["execution_result_code"] = result_code
            record["execution_finished_at"] = datetime.now(UTC).isoformat()
            record["execution_lease_id"] = None
            record["execution_lease_expires_at"] = None
            self._write(record)
            return self._public(record)

    def recover_interrupted_executions(self) -> int:
        """Recover expired claims independently; never replay an uncertain candidate."""
        with self._exclusive_lock():
            paths = sorted(self.base_path.glob("*.json"))
            recovered = 0
            for path in paths:
                try:
                    record = self._read_path(path)
                    if record["status"] != "executing" or not self._lease_expired(record):
                        continue
                    record["status"] = "outcome_unknown"
                    record["execution_result_code"] = (
                        "workspace_tests_outcome_unknown"
                        if record["envelope"].get("operation_kind") == "workspace_tests"
                        else "workspace_action_outcome_unknown"
                    )
                    record["execution_finished_at"] = datetime.now(UTC).isoformat()
                    record["execution_lease_id"] = None
                    record["execution_lease_expires_at"] = None
                    self._write(record)
                    recovered += 1
                except (OSError, TypeError, ValueError, KeyError, WorkspaceOperationError) as exc:
                    # A corrupt/unreadable candidate must not block independent
                    # records. Do not repair it or infer a terminal outcome.
                    candidate_id = path.stem if self._ID.fullmatch(path.stem) else "unavailable"
                    _LOGGER.warning(
                        "workspace_operation_recovery_candidate_skipped operation_id=%s exception_type=%s",
                        candidate_id,
                        type(exc).__name__,
                    )
            return recovered

    def cancel_unconsumed_for_request(self, request_id: str) -> int:
        if type(request_id) is not str or not request_id.strip():
            raise ValueError("request_id is required")
        with self._exclusive_lock():
            records = [self._read_path(p) for p in sorted(self.base_path.glob("*.json"))]
            changed = 0
            for record in records:
                if record["request_id"] == request_id and record["status"] in {"awaiting_user_approval", "approved"}:
                    record["status"] = "cancelled"
                    record["decision_at"] = datetime.now(UTC).isoformat()
                    self._write(record)
                    changed += 1
            return changed

    def _read_path(self, path: Path) -> dict[str, Any]:
        if path.is_symlink() or not path.is_file():
            raise WorkspaceOperationError("workspace_operation_record_not_regular")
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            if type(record) is dict:
                legacy_fields = {
                    "schema_version", "operation_id", "approval_id", "request_id", "session_id",
                    "conversation_id", "provider_id", "model_id", "workspace_id", "operation_digest",
                    "envelope", "status", "idempotency_key", "created_at", "expires_at", "decision_at",
                }
                if set(record) == legacy_fields:
                    # Existing proposal/approval records predate execution metadata.
                    # Preserve their digest and approval state while defaulting the
                    # newly introduced, non-envelope execution fields.
                    record.update({
                        "execution_claimed_at": None,
                        "execution_finished_at": None,
                        "execution_result_code": None,
                        "execution_lease_id": None,
                        "execution_lease_expires_at": None,
                    })
                elif type(record) is dict and set(record) == {
                    "schema_version", "operation_id", "approval_id", "request_id", "session_id",
                    "conversation_id", "provider_id", "model_id", "workspace_id", "operation_digest",
                    "envelope", "status", "idempotency_key", "created_at", "expires_at", "decision_at",
                    "execution_claimed_at", "execution_finished_at", "execution_result_code",
                }:
                    # Executions created before lease ownership cannot be completed
                    # by a worker after this schema upgrade; recovery fences them.
                    record["execution_lease_id"] = None
                    record["execution_lease_expires_at"] = None
            self._validate_record(record, path.stem)
            return record
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, KeyError) as exc:
            raise WorkspaceOperationError("workspace_operation_record_unreadable") from exc

    @staticmethod
    def _lease_expired(record: Mapping[str, Any]) -> bool:
        value = record.get("execution_lease_expires_at")
        if value is None:
            # Legacy executing records have no provable owner and are recoverable.
            return True
        try:
            deadline = datetime.fromisoformat(value)
            if deadline.tzinfo is None or deadline.utcoffset() is None:
                return True
            return deadline.astimezone(UTC) <= datetime.now(UTC)
        except (TypeError, ValueError):
            return True

    def _write(self, record: dict[str, Any]) -> None:
        self._validate_record(record, record["operation_id"])
        fd, temporary = tempfile.mkstemp(prefix=".workspace-operation-", suffix=".tmp", dir=self.base_path)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(record, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.base_path / f"{record['operation_id']}.json")
            directory_fd = os.open(self.base_path, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def _expire(self, record: dict[str, Any]) -> bool:
        if record["status"] != "awaiting_user_approval":
            return False
        try:
            expired = datetime.fromisoformat(record["expires_at"]) <= datetime.now(UTC)
        except (TypeError, ValueError):
            expired = True
        if expired:
            record["status"] = "expired"
            record["decision_at"] = datetime.now(UTC).isoformat()
            return True
        return False

    @classmethod
    def _validate_record(cls, record: Any, expected_id: str) -> None:
        fields = {
            "schema_version", "operation_id", "approval_id", "request_id", "session_id",
            "conversation_id", "provider_id", "model_id", "workspace_id", "operation_digest",
            "envelope", "status", "idempotency_key", "created_at", "expires_at", "decision_at",
            "execution_claimed_at", "execution_finished_at", "execution_result_code",
            "execution_lease_id", "execution_lease_expires_at",
        }
        if type(record) is not dict or set(record) != fields:
            raise WorkspaceOperationError("workspace_operation_record_fields_invalid")
        envelope = record["envelope"]
        if (
            type(record["schema_version"]) is not int
            or record["schema_version"] != cls.SCHEMA_VERSION
            or type(expected_id) is not str
            or type(record["operation_id"]) is not str
            or record["operation_id"] != expected_id
            or not cls._ID.fullmatch(expected_id)
            or type(record["approval_id"]) is not str
            or not cls._ID.fullmatch(record["approval_id"])
            or type(record["status"]) is not str
            or record["status"] not in {
                "awaiting_user_approval", "approved", "rejected", "expired",
                "cancelled", "executing", "succeeded", "failed", "outcome_unknown",
            }
            or type(envelope) is not dict
            or type(envelope.get("schema_version")) is not int
            or envelope["schema_version"] != cls.SCHEMA_VERSION
            or not cls.verify_digest(envelope, record["operation_digest"])
        ):
            raise WorkspaceOperationError("workspace_operation_record_integrity_invalid")
        for key in ("request_id", "session_id", "conversation_id", "provider_id", "model_id", "workspace_id"):
            if type(record[key]) is not str or not record[key].strip() or envelope.get(key) != record[key]:
                raise WorkspaceOperationError("workspace_operation_record_binding_invalid")
        for key in ("idempotency_key", "created_at", "expires_at"):
            if type(record[key]) is not str or not record[key].strip():
                raise WorkspaceOperationError("workspace_operation_record_metadata_invalid")
        for key in ("execution_claimed_at", "execution_finished_at"):
            if record[key] is not None and (type(record[key]) is not str or not record[key].strip()):
                raise WorkspaceOperationError("workspace_operation_execution_metadata_invalid")
        lease_id = record["execution_lease_id"]
        lease_expires_at = record["execution_lease_expires_at"]
        if lease_id is not None and (
            type(lease_id) is not str or not cls._SHA256.fullmatch(lease_id)
        ):
            raise WorkspaceOperationError("workspace_operation_execution_lease_invalid")
        if lease_expires_at is not None:
            if type(lease_expires_at) is not str or not lease_expires_at.strip():
                raise WorkspaceOperationError("workspace_operation_execution_lease_expiry_invalid")
            try:
                parsed_lease_expiry = datetime.fromisoformat(lease_expires_at)
                if parsed_lease_expiry.tzinfo is None or parsed_lease_expiry.utcoffset() is None:
                    raise ValueError("naive lease expiry")
            except ValueError as exc:
                raise WorkspaceOperationError("workspace_operation_execution_lease_expiry_invalid") from exc
        if (lease_id is None) != (lease_expires_at is None):
            raise WorkspaceOperationError("workspace_operation_execution_lease_incomplete")
        result_code = record["execution_result_code"]
        if result_code is not None and (type(result_code) is not str or result_code not in {
            "workspace_action_succeeded", "workspace_action_rejected",
            "workspace_action_failed_before_effect", "workspace_action_outcome_unknown",
            "workspace_tests_succeeded", "workspace_tests_failed",
            "workspace_tests_failed_before_start", "workspace_tests_outcome_unknown",
        }):
            raise WorkspaceOperationError("workspace_operation_execution_result_invalid")
        status = record["status"]
        is_test_operation = envelope.get("operation_kind") == "workspace_tests"
        if result_code is not None and (
            result_code.startswith("workspace_tests_") != is_test_operation
        ):
            raise WorkspaceOperationError("workspace_operation_result_kind_invalid")
        claimed_at = record["execution_claimed_at"]
        finished_at = record["execution_finished_at"]
        if status in {"executing", "succeeded", "failed", "outcome_unknown"} and claimed_at is None:
            raise WorkspaceOperationError("workspace_operation_execution_claim_missing")
        if status in {"succeeded", "failed", "outcome_unknown"} and (
            finished_at is None or result_code is None
        ):
            raise WorkspaceOperationError("workspace_operation_execution_finish_missing")
        if status == "executing" and (finished_at is not None or result_code is not None):
            raise WorkspaceOperationError("workspace_operation_executing_state_invalid")
        if status == "executing" and claimed_at is not None and lease_id is None:
            # Lease-less executing records are accepted only as legacy state and
            # become immediately recoverable to outcome_unknown.
            pass
        if status != "executing" and lease_id is not None:
            raise WorkspaceOperationError("workspace_operation_terminal_lease_not_cleared")
        if status in {"awaiting_user_approval", "approved", "rejected", "expired", "cancelled"} and (
            claimed_at is not None or finished_at is not None or result_code is not None
        ):
            raise WorkspaceOperationError("workspace_operation_unclaimed_state_invalid")
        if (
            (status == "succeeded" and result_code not in {
                "workspace_action_succeeded", "workspace_tests_succeeded",
            })
            or (status == "failed" and result_code not in {
                "workspace_action_rejected", "workspace_action_failed_before_effect",
                "workspace_tests_failed", "workspace_tests_failed_before_start",
            })
            or (status == "outcome_unknown" and result_code not in {
                "workspace_action_outcome_unknown", "workspace_tests_outcome_unknown",
            })
        ):
            raise WorkspaceOperationError("workspace_operation_terminal_state_invalid")

    @staticmethod
    def _public(
        record: dict[str, Any], *, include_execution_lease: bool = False,
    ) -> dict[str, Any]:
        hidden = {"idempotency_key"}
        if not include_execution_lease:
            hidden.add("execution_lease_id")
        return {
            key: deepcopy(value)
            for key, value in record.items()
            if key not in hidden
        }
