"""Durable, per-action approval records for Chat Computer Use.

Approval is a review decision only. This module deliberately has no execution
capability; CU-04 must consume approved records through a separate trusted gate.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from agent.computer_use.operation_models import ComputerUseOperation


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(value: datetime) -> str:
    return value.isoformat()


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


class ApprovalConflict(ValueError):
    pass


class ApprovalNotFound(LookupError):
    pass


class ComputerUseApprovalStore:
    """Single-process, JSON-backed store with atomic replacement and digest binding."""

    SCHEMA_VERSION = 1
    MAX_TTL_SECONDS = 900
    MAX_RECORDS = 5000
    MAX_PARAMETER_BYTES = 16 * 1024
    MAX_RESULT_DATA_BYTES = 9 * 1024 * 1024

    def __init__(self, storage_path: str = "data/computer_use_approvals", *, ttl_seconds: int = 300):
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= self.MAX_TTL_SECONDS:
            raise ValueError("ttl_seconds must be between 1 and 900")
        self.base_path = Path(storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.operations_path = self.base_path / "operations"
        self.operations_path.mkdir(parents=True, exist_ok=True)
        self.ttl_seconds = ttl_seconds
        self._lock = threading.RLock()

    @staticmethod
    def digest_payload(*, request_id: str, conversation_id: str, provider_id: str,
                       model_id: str, action: str, parameters: dict[str, Any],
                       timeout_seconds: int, destructive: bool) -> str:
        payload = {
            "schema_version": ComputerUseApprovalStore.SCHEMA_VERSION,
            "request_id": request_id,
            "conversation_id": conversation_id,
            "provider_id": provider_id,
            "model_id": model_id,
            "action": action,
            "parameters": parameters,
            "timeout_seconds": timeout_seconds,
            "destructive": destructive,
        }
        return hashlib.sha256(_canonical(payload)).hexdigest()

    def create(self, *, request_id: str, conversation_id: str, provider_id: str,
               model_id: str, action: str, parameters: dict[str, Any],
               timeout_seconds: int, destructive: bool, idempotency_key: str,
               reject_active_duplicate: bool = False) -> dict[str, Any]:
        values = (request_id, conversation_id, provider_id, model_id, action, idempotency_key)
        if any(not isinstance(item, str) or not item.strip() or len(item) > 256 for item in values):
            raise ValueError("approval identity fields must be non-empty bounded strings")
        if not isinstance(parameters, dict):
            raise ValueError("parameters must be an object")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 120:
            raise ValueError("timeout_seconds must be between 1 and 120")
        if type(destructive) is not bool:
            raise ValueError("destructive must be a boolean")
        if type(reject_active_duplicate) is not bool:
            raise ValueError("reject_active_duplicate must be a boolean")
        # Reject non-JSON values and NaN/Infinity before they can enter the store.
        encoded_parameters = _canonical(parameters)
        if len(encoded_parameters) > self.MAX_PARAMETER_BYTES:
            raise ValueError("parameters exceed the 16 KiB proposal limit")
        safe_parameters = json.loads(encoded_parameters.decode("utf-8"))
        digest = self.digest_payload(
            request_id=request_id, conversation_id=conversation_id, provider_id=provider_id,
            model_id=model_id, action=action, parameters=safe_parameters,
            timeout_seconds=timeout_seconds, destructive=destructive,
        )
        with self._lock:
            records = self._load_all()
            for existing in records.values():
                if self._expire(existing):
                    self._write(existing)
            for existing in records.values():
                if existing.get("request_id") == request_id and existing.get("idempotency_key") == idempotency_key:
                    if existing.get("digest") != digest:
                        raise ApprovalConflict("idempotency key was already used for a different action")
                    return self._public(existing)
            if reject_active_duplicate:
                retryable_terminal_statuses = {"rejected", "expired", "cancelled", "failed"}
                duplicate = next((
                    existing for existing in records.values()
                    if existing.get("request_id") == request_id
                    and existing.get("action") == action
                    and existing.get("status") not in retryable_terminal_statuses
                ), None)
                if duplicate is not None:
                    raise ApprovalConflict(
                        "this action already has an active or completed proposal for the request"
                    )
            if len(records) >= self.MAX_RECORDS:
                raise ValueError("approval store capacity has been reached")
            now = _now()
            record = {
                "schema_version": self.SCHEMA_VERSION,
                "proposal_id": uuid.uuid4().hex,
                "action_id": uuid.uuid4().hex,
                "request_id": request_id,
                "conversation_id": conversation_id,
                "provider_id": provider_id,
                "model_id": model_id,
                "action": action,
                "parameters": safe_parameters,
                "timeout_seconds": timeout_seconds,
                "destructive": destructive,
                "digest": digest,
                "status": "pending_approval",
                "idempotency_key": idempotency_key,
                "created_at": _stamp(now),
                "expires_at": _stamp(now + timedelta(seconds=self.ttl_seconds)),
                "decision_at": None,
            }
            self._write(record)
            return self._public(record)

    def list_for_conversation(self, conversation_id: str) -> list[dict[str, Any]]:
        with self._lock:
            records = self._load_all()
            expired_ids = []
            for proposal_id, record in records.items():
                if self._expire(record):
                    expired_ids.append(proposal_id)
            for proposal_id in expired_ids:
                self._write(records[proposal_id])
            selected = [self._public(item) for item in records.values()
                        if item.get("conversation_id") == conversation_id]
            selected.sort(key=lambda item: item["created_at"])
            return selected

    def get(self, proposal_id: str) -> dict[str, Any] | None:
        with self._lock:
            record = self._read(proposal_id)
            if record is None:
                return None
            if self._expire(record):
                self._write(record)
            return self._public(record)

    def get_execution_status(self, proposal_id: str) -> dict[str, Any] | None:
        """Return the narrow execution-status projection, including its opaque claim ID.

        General proposal reads intentionally hide execution_id. This dedicated
        projection is for the authenticated execution-status endpoint only.
        """
        with self._lock:
            record = self._read(proposal_id)
            if record is None:
                return None
            if self._expire(record):
                self._write(record)
            return {
                "proposal_id": record["proposal_id"],
                "status": record["status"],
                "execution_id": record.get("execution_id"),
                "execution_result_code": record.get("execution_result_code"),
                "execution_result_data": record.get("execution_result_data"),
                "execution_started_at": record.get("execution_started_at"),
                "execution_finished_at": record.get("execution_finished_at"),
            }

    def cancel_unconsumed_for_request(self, request_id: str) -> int:
        """Invalidate unconsumed proposals owned by a cancelled Chat request.

        This is deliberately a state-only operation: it never invokes an OS adapter.
        Rejected and expired records remain immutable; an approval that has not been consumed is invalidated too.
        """
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            raise ValueError("request_id must be a non-empty bounded string")
        cancelled = 0
        with self._lock:
            records = self._load_all()
            for record in records.values():
                if record.get("request_id") != request_id or record.get("status") not in {"pending_approval", "approved"}:
                    continue
                if self._expire(record):
                    self._write(record)
                    continue
                record["status"] = "cancelled"
                record["decision_at"] = _stamp(_now())
                self._write(record)
                cancelled += 1
        return cancelled

    def claim_for_execution(
        self,
        proposal_id: str,
        *,
        expected_digest: str,
        request_id: str,
        conversation_id: str,
        provider_id: str,
        model_id: str,
    ) -> dict[str, Any]:
        """Atomically claim an approved proposal for one trusted execution attempt.

        This store is single-process. The lock serializes claims within the
        Backend process; atomic file replacement makes each transition durable.
        This method only changes approval state and never invokes an OS adapter.
        """
        identities = {
            "request_id": request_id,
            "conversation_id": conversation_id,
            "provider_id": provider_id,
            "model_id": model_id,
        }
        if any(
            not isinstance(value, str) or not value.strip() or len(value) > 256
            for value in identities.values()
        ):
            raise ValueError("execution identity fields must be non-empty bounded strings")
        if (
            not isinstance(expected_digest, str)
            or len(expected_digest) != 64
            or any(char not in "0123456789abcdef" for char in expected_digest)
        ):
            raise ValueError("expected_digest must be a SHA-256 digest")

        with self._lock:
            record = self._read(proposal_id)
            if record is None:
                raise ApprovalNotFound(proposal_id)
            if record.get("digest") != expected_digest:
                raise ApprovalConflict("proposal digest mismatch")
            if self._expire(record):
                self._write(record)
                raise ApprovalConflict("proposal has expired")
            if any(record.get(key) != value for key, value in identities.items()):
                raise ApprovalConflict("proposal execution identity mismatch")
            if record.get("status") != "approved":
                raise ApprovalConflict("proposal is not available for execution")

            record["status"] = "executing"
            record["execution_id"] = uuid.uuid4().hex
            record["execution_started_at"] = _stamp(_now())
            record["execution_result_code"] = None
            self._write(record)
            return {
                **self._public(record),
                "execution_id": record["execution_id"],
            }

    def finish_execution(
        self,
        proposal_id: str,
        *,
        execution_id: str,
        outcome: str,
        result_code: str | None = None,
        result_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Persist a terminal result for the exact execution claim."""
        if (
            not isinstance(execution_id, str)
            or len(execution_id) != 32
            or any(char not in "0123456789abcdef" for char in execution_id)
        ):
            raise ValueError("invalid execution_id")
        if outcome not in {"succeeded", "failed", "unknown"}:
            raise ValueError("invalid execution outcome")
        if result_code is not None and (
            not isinstance(result_code, str)
            or not result_code
            or len(result_code) > 128
            or any(ord(char) < 32 for char in result_code)
        ):
            raise ValueError("invalid execution result code")

        if result_data is None:
            safe_result_data = None
        else:
            if not isinstance(result_data, dict):
                raise ValueError("result_data must be an object")
            encoded_result_data = _canonical(result_data)
            if len(encoded_result_data) > self.MAX_RESULT_DATA_BYTES:
                raise ValueError("execution result data exceeds the 9 MiB limit")
            safe_result_data = json.loads(encoded_result_data.decode("utf-8"))

        with self._lock:
            record = self._read(proposal_id)
            if record is None:
                raise ApprovalNotFound(proposal_id)
            if record.get("execution_id") != execution_id:
                raise ApprovalConflict("execution claim mismatch")
            if record.get("status") in {"succeeded", "failed", "unknown"}:
                if (
                    record["status"] == outcome
                    and record.get("execution_result_code") == result_code
                    and record.get("execution_result_data") == safe_result_data
                ):
                    return self._public(record)
                raise ApprovalConflict("execution already has a different terminal outcome")
            if record.get("status") != "executing":
                raise ApprovalConflict("proposal is not executing")

            record["status"] = outcome
            record["execution_result_code"] = result_code
            record["execution_result_data"] = safe_result_data
            record["execution_finished_at"] = _stamp(_now())
            self._write(record)
            return self._public(record)

    def recover_interrupted_executions(self) -> int:
        """Mark in-flight executions unknown after restart; never replay them."""
        recovered = 0
        with self._lock:
            for record in self._load_all().values():
                if record.get("status") != "executing":
                    continue
                record["status"] = "unknown"
                record["execution_result_code"] = "interrupted_by_restart"
                record["execution_result_data"] = None
                record["execution_finished_at"] = _stamp(_now())
                self._write(record)
                recovered += 1
        return recovered

    # Operation records have a separate schema and directory, but share this
    # store instance's process lock and storage root with legacy proposal-v1.
    OPERATION_SCHEMA_VERSION = 1
    OPERATION_STATES = {
        "awaiting_user_approval", "approved", "rejected", "expired", "cancelled",
        "executing", "verifying", "succeeded", "failed", "unknown",
        "needs_reconciliation",
    }

    def create_operation(self, operation: ComputerUseOperation, *, idempotency_key: str) -> dict[str, Any]:
        if not isinstance(operation, ComputerUseOperation):
            raise ValueError("operation must be a canonical ComputerUseOperation")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 256:
            raise ValueError("idempotency_key must be a non-empty bounded string")
        envelope = operation.to_dict()
        if not ComputerUseOperation.verify_digest(envelope, policy_version=operation.policy_version, expected_digest=operation.operation_digest):
            raise ValueError("canonical Operation digest verification failed")
        with self._lock:
            for path in self.operations_path.glob("*.json"):
                try:
                    existing = json.loads(path.read_text(encoding="utf-8"))
                    self._validate_operation_record(existing, path.stem)
                except (OSError, ValueError, TypeError, json.JSONDecodeError):
                    continue
                if existing["request_id"] == operation.request_id and existing["idempotency_key"] == idempotency_key:
                    previous_envelope = dict(existing["envelope"])
                    candidate_envelope = dict(envelope)
                    previous_envelope.pop("operation_id", None)
                    candidate_envelope.pop("operation_id", None)
                    if (
                        existing["policy_version"] != operation.policy_version
                        or previous_envelope != candidate_envelope
                    ):
                        raise ApprovalConflict("Operation idempotency key was reused for a different envelope")
                    # Preserve the first backend-generated Operation identity/digest
                    # when a semantically identical proposal is retried.
                    return self._public_operation(existing)
            if sum(1 for _ in self.operations_path.glob("*.json")) >= self.MAX_RECORDS:
                raise ValueError("Operation store capacity has been reached")
            now = _now()
            record = {
                "schema_version": self.OPERATION_SCHEMA_VERSION,
                "approval_id": uuid.uuid4().hex,
                "operation_id": operation.operation_id,
                "request_id": operation.request_id,
                "conversation_id": operation.conversation_id,
                "provider_id": operation.provider_id,
                "model_id": operation.model_id,
                "policy_version": operation.policy_version,
                "operation_digest": operation.operation_digest,
                "envelope": envelope,
                "status": "awaiting_user_approval",
                "idempotency_key": idempotency_key,
                "created_at": _stamp(now),
                "expires_at": _stamp(now + timedelta(seconds=self.ttl_seconds)),
                "decision_at": None,
                "action_ledger": [],
            }
            self._write_operation(record)
            return self._public_operation(record)

    def cancel_unconsumed_operations_for_request(self, request_id: str) -> int:
        """Cancel pending/approved Operations without dispatching or claiming rollback."""
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            raise ValueError("request_id must be a non-empty bounded string")
        cancelled = 0
        with self._lock:
            for path in self.operations_path.glob("*.json"):
                try:
                    record = json.loads(path.read_text(encoding="utf-8"))
                    self._validate_operation_record(record, path.stem)
                except (OSError, ValueError, TypeError, json.JSONDecodeError):
                    continue
                if (
                    record.get("request_id") != request_id
                    or record.get("status") not in {"awaiting_user_approval", "approved"}
                ):
                    continue
                if self._expire_operation(record):
                    self._write_operation(record)
                    continue
                record["status"] = "cancelled"
                record["decision_at"] = _stamp(_now())
                self._write_operation(record)
                cancelled += 1
        return cancelled

    def get_operation(self, operation_id: str) -> dict[str, Any] | None:
        self._validate_opaque_id(operation_id, "operation_id")
        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                return None
            if self._expire_operation(record):
                self._write_operation(record)
            return self._public_operation(record)

    def list_operations_for_conversation(self, conversation_id: str) -> list[dict[str, Any]]:
        if not isinstance(conversation_id, str) or not conversation_id.strip() or len(conversation_id) > 256:
            raise ValueError("conversation_id must be a non-empty bounded string")
        with self._lock:
            selected = []
            for path in self.operations_path.glob("*.json"):
                try:
                    record = json.loads(path.read_text(encoding="utf-8"))
                    self._validate_operation_record(record, path.stem)
                except (OSError, ValueError, TypeError, json.JSONDecodeError):
                    continue
                if self._expire_operation(record):
                    self._write_operation(record)
                if record["conversation_id"] == conversation_id:
                    selected.append(self._public_operation(record))
            selected.sort(key=lambda item: item["created_at"])
            return selected

    def decide_operation(
        self, operation_id: str, *, approval_id: str, decision: str,
        expected_digest: str, request_id: str, conversation_id: str,
    ) -> dict[str, Any]:
        if decision not in {"approved", "rejected"}:
            raise ValueError("decision must be approved or rejected")
        for value in (approval_id, request_id, conversation_id):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError("Operation decision identity is invalid")
        if not isinstance(expected_digest, str) or len(expected_digest) != 64 or any(c not in "0123456789abcdef" for c in expected_digest):
            raise ValueError("expected_digest must be a SHA-256 digest")
        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                raise ApprovalNotFound(operation_id)
            if (
                record["approval_id"] != approval_id or record["request_id"] != request_id
                or record["conversation_id"] != conversation_id
                or record["operation_digest"] != expected_digest
            ):
                raise ApprovalConflict("Operation approval identity or digest mismatch")
            if self._expire_operation(record):
                self._write_operation(record)
                raise ApprovalConflict("Operation approval has expired")
            current = record["status"]
            if current in {"approved", "rejected"}:
                if current == decision:
                    return self._public_operation(record)
                raise ApprovalConflict("Operation already has a conflicting decision")
            if current != "awaiting_user_approval":
                raise ApprovalConflict("Operation is no longer awaiting approval")
            record["status"] = decision
            record["decision_at"] = _stamp(_now())
            self._write_operation(record)
            return self._public_operation(record)

    def recover_interrupted_operations(self) -> int:
        """Mark interrupted Operation work unknown; never replay it."""
        recovered = 0
        with self._lock:
            for path in self.operations_path.glob("*.json"):
                try:
                    record = json.loads(path.read_text(encoding="utf-8"))
                    self._validate_operation_record(record, path.stem)
                except (OSError, ValueError, TypeError, json.JSONDecodeError):
                    continue
                if record["status"] not in {"executing", "verifying"}:
                    continue
                record["status"] = "unknown"
                record["recovery_code"] = "interrupted_by_restart"
                record["recovered_at"] = _stamp(_now())
                self._write_operation(record)
                recovered += 1
        return recovered

    @staticmethod
    def _validate_opaque_id(value: str, field: str) -> None:
        if not isinstance(value, str) or len(value) != 32 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError(f"invalid {field}")

    def _read_operation(self, operation_id: str) -> dict[str, Any] | None:
        self._validate_opaque_id(operation_id, "operation_id")
        path = self.operations_path / f"{operation_id}.json"
        if not path.exists():
            return None
        record = json.loads(path.read_text(encoding="utf-8"))
        self._validate_operation_record(record, operation_id)
        return record

    def _write_operation(self, record: dict[str, Any]) -> None:
        self._validate_operation_record(record, record["operation_id"])
        target = self.operations_path / f"{record['operation_id']}.json"
        fd, temporary = tempfile.mkstemp(prefix=".operation-", suffix=".tmp", dir=self.operations_path)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(record, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
            # Make the directory-entry replacement durable where directory
            # fsync is supported; retain fail-safe portability on other hosts.
            try:
                directory_fd = os.open(self.operations_path, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            except OSError:
                pass
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def _expire_operation(self, record: dict[str, Any]) -> bool:
        if record.get("status") != "awaiting_user_approval":
            return False
        try:
            expired = datetime.fromisoformat(record["expires_at"]) <= _now()
        except (KeyError, TypeError, ValueError):
            expired = True
        if expired:
            record["status"] = "expired"
            record["decision_at"] = _stamp(_now())
            return True
        return False

    @classmethod
    def _validate_operation_record(cls, record: dict[str, Any], expected_id: str) -> None:
        required = {
            "schema_version", "approval_id", "operation_id", "request_id", "conversation_id",
            "provider_id", "model_id", "policy_version", "operation_digest", "envelope",
            "status", "idempotency_key", "created_at", "expires_at", "decision_at", "action_ledger",
        }
        optional = {"recovery_code", "recovered_at"}
        if not isinstance(record, dict) or not required.issubset(record) or set(record) - required - optional:
            raise ValueError("Operation record fields are invalid")
        if record["schema_version"] != cls.OPERATION_SCHEMA_VERSION or record["operation_id"] != expected_id:
            raise ValueError("Operation record identity/schema mismatch")
        for key in ("approval_id", "operation_id"):
            cls._validate_opaque_id(record[key], key)
        for key in ("request_id", "conversation_id", "provider_id", "model_id", "policy_version", "idempotency_key", "created_at", "expires_at"):
            if not isinstance(record.get(key), str) or not record[key].strip():
                raise ValueError("Operation identity/timestamp is invalid")
        digest = record.get("operation_digest")
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("Operation digest is invalid")
        if record.get("status") not in cls.OPERATION_STATES:
            raise ValueError("Operation state is invalid")
        envelope = record.get("envelope")
        binding = envelope.get("provider_binding") if isinstance(envelope, dict) else None
        if (
            not isinstance(envelope, dict) or envelope.get("operation_id") != expected_id
            or envelope.get("request_id") != record["request_id"]
            or envelope.get("conversation_id") != record["conversation_id"]
            or binding != {"provider_id": record["provider_id"], "model_id": record["model_id"]}
        ):
            raise ValueError("Operation envelope ownership mismatch")
        if not ComputerUseOperation.verify_digest(envelope, policy_version=record["policy_version"], expected_digest=digest):
            raise ValueError("Operation digest does not match canonical envelope")
        if not isinstance(record.get("action_ledger"), list) or len(record["action_ledger"]) > 64:
            raise ValueError("Operation Action ledger is invalid")
        if record["status"] in {"approved", "rejected"} and not isinstance(record.get("decision_at"), str):
            raise ValueError("decided Operation must have a decision timestamp")

    @staticmethod
    def _public_operation(record: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in record.items() if key != "idempotency_key"}

    def decide(self, proposal_id: str, *, decision: str, expected_digest: str) -> dict[str, Any]:
        if decision not in {"approved", "rejected"}:
            raise ValueError("decision must be approved or rejected")
        if not isinstance(expected_digest, str) or len(expected_digest) != 64:
            raise ValueError("expected_digest must be a SHA-256 digest")
        with self._lock:
            record = self._read(proposal_id)
            if record is None:
                raise ApprovalNotFound(proposal_id)
            if record.get("digest") != expected_digest:
                raise ApprovalConflict("proposal digest mismatch")
            if self._expire(record):
                self._write(record)
                raise ApprovalConflict("proposal has expired")
            current = record["status"]
            if current in {"approved", "rejected"}:
                if current == decision:
                    return self._public(record)
                raise ApprovalConflict("proposal already has a conflicting decision")
            if current != "pending_approval":
                raise ApprovalConflict("proposal is no longer pending approval")
            record["status"] = decision
            record["decision_at"] = _stamp(_now())
            self._write(record)
            return self._public(record)

    def _expire(self, record: dict[str, Any]) -> bool:
        if record.get("status") not in {"pending_approval", "approved"}:
            return False
        try:
            expired = datetime.fromisoformat(record["expires_at"]) <= _now()
        except (KeyError, TypeError, ValueError):
            expired = True
        if expired:
            record["status"] = "expired"
            record["decision_at"] = _stamp(_now())
            return True
        return False

    def _read(self, proposal_id: str) -> dict[str, Any] | None:
        if not isinstance(proposal_id, str) or len(proposal_id) != 32 or any(c not in "0123456789abcdef" for c in proposal_id):
            raise ValueError("invalid proposal_id")
        path = self.base_path / f"{proposal_id}.json"
        if not path.exists():
            return None
        record = json.loads(path.read_text(encoding="utf-8"))
        self._validate(record, proposal_id)
        return record

    def _load_all(self) -> dict[str, dict[str, Any]]:
        records = {}
        for path in self.base_path.glob("*.json"):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                self._validate(record, path.stem)
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                # Corrupt records fail closed and are not surfaced as approvable.
                continue
            records[path.stem] = record
        return records

    def _write(self, record: dict[str, Any]) -> None:
        self._validate(record, record["proposal_id"])
        target = self.base_path / f"{record['proposal_id']}.json"
        fd, temporary = tempfile.mkstemp(prefix=".approval-", suffix=".tmp", dir=self.base_path)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(record, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    @staticmethod
    def _validate(record: dict[str, Any], expected_id: str) -> None:
        if not isinstance(record, dict) or record.get("schema_version") != 1 or record.get("proposal_id") != expected_id:
            raise ValueError("approval record identity/schema mismatch")
        if record.get("status") not in {
            "pending_approval", "approved", "rejected", "expired", "cancelled",
            "denied", "executing", "succeeded", "failed", "unknown",
        }:
            raise ValueError("invalid approval status")
        if not isinstance(record.get("digest"), str) or len(record["digest"]) != 64:
            raise ValueError("invalid approval digest")
        if "execution_result_data" in record and record["execution_result_data"] is not None:
            if not isinstance(record["execution_result_data"], dict):
                raise ValueError("invalid execution result data")
            if len(_canonical(record["execution_result_data"])) > ComputerUseApprovalStore.MAX_RESULT_DATA_BYTES:
                raise ValueError("execution result data exceeds the allowed bound")
        if record.get("status") in {"executing", "succeeded", "failed", "unknown"}:
            execution_id = record.get("execution_id")
            if (
                not isinstance(execution_id, str)
                or len(execution_id) != 32
                or any(char not in "0123456789abcdef" for char in execution_id)
            ):
                raise ValueError("invalid execution claim identity")

    @staticmethod
    def _public(record: dict[str, Any]) -> dict[str, Any]:
        return {
            key: value
            for key, value in record.items()
            if key not in {"idempotency_key", "execution_id"}
        }
