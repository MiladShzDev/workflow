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
