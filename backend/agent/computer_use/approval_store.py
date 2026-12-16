"""Durable, per-action approval records for Chat Computer Use.

Approval is a review decision only. This module deliberately has no execution
capability; CU-04 must consume approved records through a separate trusted gate.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import threading
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, ClassVar

from agent.computer_use.operation_models import ComputerUseOperation


def _now() -> datetime:
    return datetime.now(UTC)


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
            raise TypeError("parameters must be an object")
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
            # Terminal cleanup must inventory the entire durable namespace.
            # The general-purpose loader intentionally hides corrupt records
            # from UI reads; that behavior is unsafe here because an unreadable
            # record may still represent an unconsumed approval for this Request.
            records: list[dict[str, Any]] = []
            for path in sorted(self.base_path.glob("*.json")):
                if path.is_symlink() or not path.is_file():
                    raise ApprovalConflict(
                        "approval store contains a non-regular record; terminal cancellation deferred"
                    )
                try:
                    record = json.loads(path.read_text(encoding="utf-8"))
                    self._validate(record, path.stem)
                except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
                    raise ApprovalConflict(
                        "approval store contains an unreadable record; terminal cancellation deferred"
                    ) from exc
                records.append(record)

            # Validate the complete inventory before changing any record. A
            # malformed unrelated record must not let us claim cleanup success.
            for record in records:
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
    OPERATION_STATES: ClassVar[set[str]] = {
        "awaiting_user_approval", "approved", "rejected", "expired", "cancelled",
        "executing", "verifying", "succeeded", "failed", "unknown",
        "needs_reconciliation",
    }

    def create_operation(self, operation: ComputerUseOperation, *, idempotency_key: str) -> dict[str, Any]:
        if not isinstance(operation, ComputerUseOperation):
            raise TypeError("operation must be a canonical ComputerUseOperation")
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

    def admit_operation_action(
        self, operation_id: str, *, approval_id: str, expected_digest: str,
        request_id: str, conversation_id: str, action: dict[str, Any],
        idempotency_key: str, required_prior_action_types: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        """Persist admission for one prevalidated Action; never dispatch side effects."""
        self._validate_opaque_id(operation_id, "operation_id")
        if any(not isinstance(v, str) or not v.strip() or len(v) > 256 for v in (approval_id, request_id, conversation_id)):
            raise ValueError("Operation Action identity is invalid")
        if not isinstance(expected_digest, str) or len(expected_digest) != 64 or any(c not in "0123456789abcdef" for c in expected_digest):
            raise ValueError("Operation digest is invalid")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 128:
            raise ValueError("Action idempotency key is invalid")
        if (
            not isinstance(required_prior_action_types, tuple)
            or any(
                not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > 64
                for value in required_prior_action_types
            )
            or len(set(required_prior_action_types)) != len(required_prior_action_types)
        ):
            raise ValueError("Action prerequisite metadata is invalid")
        fields = {"action_type", "effect", "target_binding_ref", "content_binding_ref", "parameters", "preconditions", "postconditions"}
        if not isinstance(action, dict) or set(action) != fields:
            raise ValueError("Action descriptor fields are invalid")
        at, effect, target, content = (action[k] for k in ("action_type", "effect", "target_binding_ref", "content_binding_ref"))
        if not all(isinstance(v, str) and v.strip() for v in (at, effect, target)) or len(at) > 64 or len(effect) > 128 or len(target) > 256:
            raise ValueError("Action scope binding is invalid")
        if content is not None and (not isinstance(content, str) or not content.strip() or len(content) > 128):
            raise ValueError("Action content binding is invalid")
        if not isinstance(action["parameters"], dict) or len(_canonical(action["parameters"])) > self.MAX_PARAMETER_BYTES:
            raise ValueError("Action parameters are invalid or oversized")
        for key in ("preconditions", "postconditions"):
            values = action[key]
            if not isinstance(values, list) or not values or len(values) > 32 or any(not isinstance(v, str) or not v.strip() or len(v) > 256 for v in values) or len(set(values)) != len(values):
                raise ValueError(f"Action {key} are invalid")
        canonical_action = {k: action[k] for k in fields}
        action_digest = hashlib.sha256(_canonical({"contract_version": "1.0", "operation_id": operation_id, "operation_digest": expected_digest, "action": canonical_action})).hexdigest()
        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                raise ApprovalNotFound(operation_id)
            if (record["approval_id"], record["operation_digest"], record["request_id"], record["conversation_id"]) != (approval_id, expected_digest, request_id, conversation_id):
                raise ApprovalConflict("Operation Action identity or digest mismatch")
            if self._expire_operation(record):
                self._write_operation(record)
                raise ApprovalConflict("Operation approval has expired")
            scope = record["envelope"]["scope"]
            if at not in scope["allowed_action_types"] or effect not in scope["allowed_effects"]:
                raise ApprovalConflict("Action type or effect is outside the approved Operation scope")
            path = action["parameters"].get("path")
            if path is not None and path not in scope["allowed_paths"]:
                raise ApprovalConflict("Action path is outside the approved Operation scope")
            app = action["parameters"].get("application_id")
            if app is not None and scope["application_targets"] and app not in scope["application_targets"]:
                raise ApprovalConflict("Action application is outside the approved Operation scope")
            if content is not None and content not in {item["content_id"] for item in record["envelope"]["content_bindings"]}:
                raise ApprovalConflict("Action content binding is outside the approved Operation")
            ledger = record["action_ledger"]
            for prior in ledger:
                if prior["idempotency_key"] == idempotency_key:
                    if prior["action_digest"] != action_digest:
                        raise ApprovalConflict("Action idempotency key was reused for a different Action")
                    return dict(prior)
            if record["status"] not in {"approved", "executing"}:
                raise ApprovalConflict("Operation is not active for Action admission")
            for dependency in required_prior_action_types:
                if dependency not in scope["allowed_action_types"]:
                    continue
                prerequisite = next(
                    (item for item in ledger if item.get("action_type") == dependency),
                    None,
                )
                if (
                    prerequisite is None
                    or prerequisite.get("status") != "succeeded"
                    or prerequisite.get("outcome_verified") is not True
                    or not isinstance(prerequisite.get("evidence_id"), str)
                    or len(prerequisite["evidence_id"]) != 32
                    or any(char not in "0123456789abcdef" for char in prerequisite["evidence_id"])
                ):
                    raise ApprovalConflict("Action prerequisite is not independently verified")
            if len(ledger) >= scope["max_action_count"]:
                raise ApprovalConflict("Operation Action count limit has been reached")
            if ledger and ledger[-1]["status"] != "succeeded":
                raise ApprovalConflict("Previous Action is not verified; dependent admission is blocked")
            if _now() >= datetime.fromisoformat(record["created_at"]) + timedelta(seconds=scope["deadline_seconds"]):
                record["status"] = "expired"
                self._write_operation(record)
                raise ApprovalConflict("Operation deadline has expired")
            entry = {"action_id": uuid.uuid4().hex, "sequence": len(ledger) + 1, **canonical_action, "action_digest": action_digest, "idempotency_key": idempotency_key, "status": "admitted", "created_at": _stamp(_now())}
            ledger.append(entry)
            record["status"] = "executing"
            self._write_operation(record)
            return dict(entry)

    def mark_operation_action_dispatch_started(
        self, operation_id: str, *, action_id: str, expected_action_digest: str,
        expected_operation_digest: str, request_id: str, conversation_id: str,
    ) -> dict[str, Any]:
        """Durably fence the non-replayable dispatch boundary before native work starts."""
        self._validate_opaque_id(operation_id, "operation_id")
        self._validate_opaque_id(action_id, "action_id")
        for value, field in (
            (expected_action_digest, "expected_action_digest"),
            (expected_operation_digest, "expected_operation_digest"),
        ):
            if not isinstance(value, str) or len(value) != 64 or any(
                char not in "0123456789abcdef" for char in value
            ):
                raise ValueError(f"{field} is invalid")
        for value, field in ((request_id, "request_id"), (conversation_id, "conversation_id")):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError(f"{field} is invalid")
        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                raise ApprovalNotFound(operation_id)
            if (
                record["status"] != "executing"
                or record["operation_digest"] != expected_operation_digest
                or record["request_id"] != request_id
                or record["conversation_id"] != conversation_id
            ):
                raise ApprovalConflict("Operation dispatch identity or state mismatch")
            entry = next(
                (item for item in record["action_ledger"] if item["action_id"] == action_id),
                None,
            )
            if entry is None:
                raise ApprovalNotFound(action_id)
            if (
                entry["action_digest"] != expected_action_digest
                or entry["status"] != "admitted"
                or not record["action_ledger"]
                or record["action_ledger"][-1]["action_id"] != action_id
                or any(item["status"] != "succeeded" for item in record["action_ledger"][:-1])
            ):
                raise ApprovalConflict("Action dispatch binding, sequence or state mismatch")
            if "dispatch_started_at" in entry:
                raise ApprovalConflict("Action dispatch was already started; replay is forbidden")
            created_at = datetime.fromisoformat(record["created_at"])
            deadline = created_at + timedelta(
                seconds=record["envelope"]["scope"]["deadline_seconds"]
            )
            now = _now()
            if now >= deadline:
                raise ApprovalConflict("Operation deadline expired before dispatch marker")
            entry["dispatch_started_at"] = _stamp(now)
            self._write_operation(record)
            return dict(entry)

    def reconcile_operation_action_outcome(
        self, operation_id: str, *, action_id: str, expected_action_digest: str,
        expected_operation_digest: str, request_id: str, conversation_id: str,
        outcome: str, evidence_id: str,
    ) -> dict[str, Any]:
        """CAS an unknown dispatched Action to a read-only independently verified outcome."""
        self._validate_opaque_id(operation_id, "operation_id")
        self._validate_opaque_id(action_id, "action_id")
        self._validate_opaque_id(evidence_id, "evidence_id")
        if outcome not in {"succeeded", "failed"}:
            raise ValueError("reconciled Action outcome must be succeeded or failed")
        for value, field in (
            (expected_action_digest, "expected_action_digest"),
            (expected_operation_digest, "expected_operation_digest"),
        ):
            if not isinstance(value, str) or len(value) != 64 or any(
                char not in "0123456789abcdef" for char in value
            ):
                raise ValueError(f"{field} is invalid")
        for value, field in ((request_id, "request_id"), (conversation_id, "conversation_id")):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError(f"{field} is invalid")
        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                raise ApprovalNotFound(operation_id)
            if (
                record["operation_digest"] != expected_operation_digest
                or record["request_id"] != request_id
                or record["conversation_id"] != conversation_id
            ):
                raise ApprovalConflict("Action reconciliation identity or digest mismatch")
            entry = next(
                (item for item in record["action_ledger"] if item["action_id"] == action_id),
                None,
            )
            if entry is None:
                raise ApprovalNotFound(action_id)
            if entry["action_digest"] != expected_action_digest or not isinstance(
                entry.get("dispatch_started_at"), str
            ):
                raise ApprovalConflict("Action has no matching durable dispatch marker")
            if (
                not record["action_ledger"]
                or record["action_ledger"][-1]["action_id"] != action_id
                or any(item["status"] != "succeeded" for item in record["action_ledger"][:-1])
            ):
                raise ApprovalConflict("Action reconciliation sequence is invalid")
            if entry["status"] in {"succeeded", "failed"}:
                if (
                    entry["status"] == outcome
                    and entry.get("outcome_verified") is True
                    and entry.get("evidence_id") == evidence_id
                ):
                    return dict(entry)
                raise ApprovalConflict("Action already has a conflicting reconciled outcome")
            if record["status"] != "unknown" or entry["status"] != "unknown":
                raise ApprovalConflict("Only an unknown Operation Action can be reconciled")
            entry.update({
                "status": outcome,
                "outcome_verified": True,
                "outcome_at": _stamp(_now()),
                "evidence_id": evidence_id,
            })
            if outcome == "failed":
                record["status"] = "failed"
                record.pop("recovery_code", None)
            else:
                # Keep the Operation unknown until its complete goal is independently verified.
                record["recovery_code"] = "operation_terminal_verification_required"
            self._write_operation(record)
            return dict(entry)

    def record_operation_action_outcome(
        self, operation_id: str, *, action_id: str, expected_action_digest: str,
        outcome: str, verified: bool, evidence_id: str | None = None,
        recovery_code: str | None = None,
    ) -> dict[str, Any]:
        """Record trusted local verifier output; deliberately not Provider-facing."""
        self._validate_opaque_id(operation_id, "operation_id")
        self._validate_opaque_id(action_id, "action_id")
        if outcome not in {"succeeded", "failed", "unknown"} or type(verified) is not bool:
            raise ValueError("Action outcome is invalid")
        if not isinstance(expected_action_digest, str) or len(expected_action_digest) != 64:
            raise ValueError("Action digest is invalid")
        if outcome in {"succeeded", "failed"} and verified is not True:
            raise ValueError("Determinate outcome requires independent verification")
        if recovery_code is not None and (
            outcome != "unknown"
            or not isinstance(recovery_code, str)
            or re.fullmatch(r"[a-z0-9_]{1,96}", recovery_code) is None
        ):
            raise ValueError("Action recovery code is invalid")
        if evidence_id is not None:
            self._validate_opaque_id(evidence_id, "evidence_id")
            if verified is not True:
                raise ValueError("Unverified outcomes cannot reference trusted evidence")
        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                raise ApprovalNotFound(operation_id)
            entry = next((item for item in record["action_ledger"] if item["action_id"] == action_id), None)
            if entry is None:
                raise ApprovalNotFound(action_id)
            if entry["action_digest"] != expected_action_digest or entry["status"] != "admitted":
                raise ApprovalConflict("Action outcome binding or state mismatch")
            entry.update({"status": outcome, "outcome_verified": verified, "outcome_at": _stamp(_now())})
            if evidence_id is not None:
                entry["evidence_id"] = evidence_id
            if outcome in {"failed", "unknown"}:
                record["status"] = outcome
                if outcome == "unknown":
                    record["recovery_code"] = recovery_code or "action_outcome_unknown"
            self._write_operation(record)
            return dict(entry)

    def expire_operation_action_before_dispatch(
        self, operation_id: str, *, action_id: str, expected_action_digest: str,
        expected_operation_digest: str, request_id: str, conversation_id: str,
    ) -> dict[str, Any] | None:
        """Expire an admitted Action when its Operation deadline elapsed before dispatch."""
        self._validate_opaque_id(operation_id, "operation_id")
        self._validate_opaque_id(action_id, "action_id")
        for value, field in (
            (expected_action_digest, "expected_action_digest"),
            (expected_operation_digest, "expected_operation_digest"),
        ):
            if not isinstance(value, str) or len(value) != 64 or any(
                char not in "0123456789abcdef" for char in value
            ):
                raise ValueError(f"{field} is invalid")
        for value, field in ((request_id, "request_id"), (conversation_id, "conversation_id")):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError(f"{field} is invalid")

        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                raise ApprovalNotFound(operation_id)
            if (
                record["operation_digest"] != expected_operation_digest
                or record["request_id"] != request_id
                or record["conversation_id"] != conversation_id
            ):
                raise ApprovalConflict("Operation deadline identity or digest mismatch")
            if record["status"] != "executing":
                raise ApprovalConflict("Operation is not executing")
            entry = next(
                (item for item in record["action_ledger"] if item["action_id"] == action_id),
                None,
            )
            if entry is None:
                raise ApprovalNotFound(action_id)
            if entry["action_digest"] != expected_action_digest or entry["status"] != "admitted":
                raise ApprovalConflict("Action deadline binding or state mismatch")

            try:
                created_at = datetime.fromisoformat(record["created_at"])
                deadline_seconds = record["envelope"]["scope"]["deadline_seconds"]
                if (
                    created_at.tzinfo is None or created_at.utcoffset() is None
                    or type(deadline_seconds) is not int or not 1 <= deadline_seconds <= 900
                ):
                    raise ValueError("Operation deadline metadata is invalid")
                deadline = created_at + timedelta(seconds=deadline_seconds)
            except (KeyError, TypeError, ValueError) as exc:
                raise ApprovalConflict("Operation deadline metadata is invalid") from exc
            # Integer-second dispatch timeouts cannot safely represent a shorter
            # remaining interval. Expire when less than one full second remains.
            if int((deadline - _now()).total_seconds()) > 0:
                return None

            entry.update({
                "status": "failed",
                "outcome_verified": False,
                "outcome_at": _stamp(_now()),
            })
            record["status"] = "expired"
            record["recovery_code"] = "operation_deadline_expired_before_dispatch"
            self._write_operation(record)
            return dict(entry)

    def begin_operation_verification(
        self, operation_id: str, *, expected_digest: str, request_id: str,
        conversation_id: str,
    ) -> dict[str, Any]:
        """Atomically close Action admission and claim terminal verification."""
        self._validate_opaque_id(operation_id, "operation_id")
        if not isinstance(expected_digest, str) or len(expected_digest) != 64 or any(c not in "0123456789abcdef" for c in expected_digest):
            raise ValueError("expected_digest is invalid")
        for value in (request_id, conversation_id):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError("Operation verification identity is invalid")
        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                raise ApprovalNotFound(operation_id)
            if (record["operation_digest"], record["request_id"], record["conversation_id"]) != (expected_digest, request_id, conversation_id):
                raise ApprovalConflict("Operation verification identity or digest mismatch")
            if record["status"] == "verifying":
                return self._public_operation(record)
            recovery = (
                record["status"] == "unknown"
                and record.get("recovery_code") in {
                    "operation_terminal_verification_required",
                    "terminal_verification_unknown",
                }
            )
            if record["status"] != "executing" and not recovery:
                raise ApprovalConflict("Operation is not eligible for terminal verification")
            ledger = record["action_ledger"]
            if not ledger or any(
                entry["status"] != "succeeded"
                or entry.get("outcome_verified") is not True
                or not isinstance(entry.get("evidence_id"), str)
                for entry in ledger
            ):
                raise ApprovalConflict("Every admitted Action must have durable verified success before terminal verification")
            deadline = datetime.fromisoformat(record["created_at"]) + timedelta(
                seconds=record["envelope"]["scope"]["deadline_seconds"]
            )
            # Reconciliation is read-only and may be required after a native
            # dispatch has already crossed the non-replayable boundary. The
            # deadline blocks new Actions, not safety-critical outcome discovery.
            if not recovery and _now() >= deadline:
                record["status"] = "expired"
                self._write_operation(record)
                raise ApprovalConflict("Operation deadline has expired")
            record["status"] = "verifying"
            record["verification_started_at"] = _stamp(_now())
            self._write_operation(record)
            return self._public_operation(record)

    def finish_operation_verification(
        self, operation_id: str, *, expected_digest: str, request_id: str,
        conversation_id: str, outcome: str, evidence_ref: str | None = None,
        failed_conditions: list[str] | None = None,
    ) -> dict[str, Any]:
        """Persist a terminal failed/unknown result after verification cannot succeed."""
        self._validate_opaque_id(operation_id, "operation_id")
        if outcome not in {"failed", "unknown"}:
            raise ValueError("terminal verification outcome must be failed or unknown")
        if evidence_ref is not None:
            self._validate_opaque_id(evidence_ref, "evidence_ref")
        if failed_conditions is not None and (
            not isinstance(failed_conditions, list)
            or not failed_conditions
            or any(not isinstance(value, str) or not value.strip() or len(value) > 512 for value in failed_conditions)
            or len(set(failed_conditions)) != len(failed_conditions)
        ):
            raise ValueError("failed_conditions are invalid")
        if outcome == "failed" and ((evidence_ref is None) != (failed_conditions is None)):
            raise ValueError("failed Operation evidence reference and conditions must be supplied together")
        if outcome == "unknown" and (evidence_ref is not None or failed_conditions is not None):
            raise ValueError("unknown Operation cannot claim verified failure evidence")
        if not isinstance(expected_digest, str) or len(expected_digest) != 64 or any(c not in "0123456789abcdef" for c in expected_digest):
            raise ValueError("expected_digest is invalid")
        for value in (request_id, conversation_id):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError("Operation verification identity is invalid")
        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                raise ApprovalNotFound(operation_id)
            if (record["operation_digest"], record["request_id"], record["conversation_id"]) != (expected_digest, request_id, conversation_id):
                raise ApprovalConflict("Operation verification identity or digest mismatch")
            if record["status"] == outcome:
                if outcome == "failed" and (
                    evidence_ref is not None
                    or failed_conditions is not None
                ):
                    existing = record.get("terminal_failure_verification")
                    if not isinstance(existing, dict) or (
                        existing.get("evidence_ref") != evidence_ref
                        or existing.get("failed_conditions") != failed_conditions
                    ):
                        raise ApprovalConflict("Operation already has a different terminal failure attestation")
                return self._public_operation(record)
            if record["status"] not in {"executing", "verifying"} or (outcome == "failed" and record["status"] != "verifying"):
                raise ApprovalConflict("Operation is not eligible for this terminal verification outcome")
            record["status"] = outcome
            if outcome == "unknown":
                record["recovery_code"] = "terminal_verification_unknown"
            else:
                record.pop("recovery_code", None)
            if outcome == "failed" and evidence_ref is not None and failed_conditions is not None:
                failure = {
                    "evidence_ref": evidence_ref,
                    "failed_conditions": list(failed_conditions),
                    "verified_at": _stamp(_now()),
                }
                failure["verification_digest"] = hashlib.sha256(_canonical({
                    "contract_version": "1.0",
                    "operation_id": operation_id,
                    "operation_digest": expected_digest,
                    "verification": failure,
                })).hexdigest()
                record["terminal_failure_verification"] = failure
            self._write_operation(record)
            return self._public_operation(record)

    def finalize_operation_success(
        self, operation_id: str, *, expected_digest: str, request_id: str,
        conversation_id: str, verifier_id: str, evidence_ref: str,
        verified_success_conditions: list[str],
    ) -> dict[str, Any]:
        """Close an Operation only with a trusted attestation for every declared success condition.

        This is an internal Backend seam, not a Provider/client API. The caller must
        obtain evidence_ref from an independently trusted Operation-level verifier.
        """
        self._validate_opaque_id(operation_id, "operation_id")
        self._validate_opaque_id(evidence_ref, "evidence_ref")
        for value, field in (
            (expected_digest, "expected_digest"),
            (request_id, "request_id"),
            (conversation_id, "conversation_id"),
            (verifier_id, "verifier_id"),
        ):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError(f"{field} is invalid")
        if len(expected_digest) != 64 or any(char not in "0123456789abcdef" for char in expected_digest):
            raise ValueError("expected_digest is invalid")
        if not isinstance(verified_success_conditions, list) or any(
            not isinstance(value, str) or not value.strip() or len(value) > 512
            for value in verified_success_conditions
        ):
            raise ValueError("verified_success_conditions are invalid")
        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                raise ApprovalNotFound(operation_id)
            if (
                record["operation_digest"] != expected_digest
                or record["request_id"] != request_id
                or record["conversation_id"] != conversation_id
            ):
                raise ApprovalConflict("Operation finalization identity or digest mismatch")
            expected_conditions = record["envelope"]["intent"]["success_conditions"]
            if (
                not verified_success_conditions
                or verified_success_conditions != expected_conditions
                or len(set(verified_success_conditions)) != len(verified_success_conditions)
            ):
                raise ApprovalConflict("Every canonical Operation success condition requires verification")
            ledger = record["action_ledger"]
            if not ledger or any(
                entry["status"] != "succeeded" or entry.get("outcome_verified") is not True
                for entry in ledger
            ):
                raise ApprovalConflict("All admitted Actions must have independently verified success")
            verification = {
                "verifier_id": verifier_id,
                "evidence_ref": evidence_ref,
                "verified_success_conditions": list(verified_success_conditions),
                "verified_at": _stamp(_now()),
            }
            verification["verification_digest"] = hashlib.sha256(_canonical({
                "contract_version": "1.0",
                "operation_id": operation_id,
                "operation_digest": expected_digest,
                "verification": verification,
            })).hexdigest()
            if record["status"] == "succeeded":
                existing = record.get("terminal_verification", {})
                if any(existing.get(key) != verification[key] for key in (
                    "verifier_id", "evidence_ref", "verified_success_conditions"
                )):
                    raise ApprovalConflict("Operation already has a different terminal attestation")
                return self._public_operation(record)
            if record["status"] != "verifying":
                raise ApprovalConflict("Operation must be in verifying state before successful finalization")
            record["status"] = "succeeded"
            record.pop("recovery_code", None)
            record["terminal_at"] = _stamp(_now())
            record["terminal_verification"] = verification
            self._write_operation(record)
            return self._public_operation(record)

    def cancel_unconsumed_operations_for_request(self, request_id: str) -> int:
        """Cancel pending/approved Operations without dispatching or claiming rollback."""
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            raise ValueError("request_id must be a non-empty bounded string")
        cancelled = 0
        with self._lock:
            # A terminal Request may release its Session only after every
            # durable Operation record has been inspected successfully.
            records: list[dict[str, Any]] = []
            for path in sorted(self.operations_path.glob("*.json")):
                if path.is_symlink() or not path.is_file():
                    raise ApprovalConflict(
                        "Operation store contains a non-regular record; terminal cancellation deferred"
                    )
                try:
                    record = json.loads(path.read_text(encoding="utf-8"))
                    self._validate_operation_record(record, path.stem)
                except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
                    raise ApprovalConflict(
                        "Operation store contains an unreadable record; terminal cancellation deferred"
                    ) from exc
                records.append(record)

            # Preflight the complete namespace before publishing any
            # cancellation transition. Executing/unknown records remain intact.
            for record in records:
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

    def get_operation_by_idempotency_key(
        self, request_id: str, idempotency_key: str,
    ) -> dict[str, Any] | None:
        """Resolve one durable Request-scoped Operation retry without restaging content."""
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
            raise ValueError("request_id must be a non-empty bounded string")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 256:
            raise ValueError("idempotency_key must be a non-empty bounded string")
        with self._lock:
            for path in self.operations_path.glob("*.json"):
                try:
                    record = self._read_operation(path.stem)
                except (OSError, ValueError, TypeError, json.JSONDecodeError):
                    continue
                if (
                    record is None
                    or record.get("request_id") != request_id
                    or record.get("idempotency_key") != idempotency_key
                ):
                    continue
                if self._expire_operation(record):
                    self._write_operation(record)
                return self._public_operation(record)
        return None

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
        visual_capture_consent: bool = False,
        visual_model_processing_consent: bool = False,
        visual_api_processing_consent: bool = False,
        visual_local_ocr_consent: bool = False,
        visual_api_destination_sha256: str | None = None,
    ) -> dict[str, Any]:
        if decision not in {"approved", "rejected"}:
            raise ValueError("decision must be approved or rejected")
        if type(visual_capture_consent) is not bool:
            raise ValueError("visual_capture_consent must be a boolean")
        if type(visual_model_processing_consent) is not bool:
            raise ValueError("visual_model_processing_consent must be a boolean")
        if type(visual_api_processing_consent) is not bool:
            raise ValueError("visual_api_processing_consent must be a boolean")
        if type(visual_local_ocr_consent) is not bool:
            raise ValueError("visual_local_ocr_consent must be a boolean")
        if visual_api_processing_consent:
            if (
                not isinstance(visual_api_destination_sha256, str)
                or len(visual_api_destination_sha256) != 64
                or any(char not in "0123456789abcdef" for char in visual_api_destination_sha256)
            ):
                raise ValueError("API visual consent requires an exact destination fingerprint")
        elif visual_api_destination_sha256 is not None:
            raise ValueError("API destination fingerprint requires explicit API visual consent")
        if visual_capture_consent and decision != "approved":
            raise ApprovalConflict("Visual Capture consent cannot accompany a rejected Operation")
        if visual_model_processing_consent and (
            decision != "approved" or not visual_capture_consent
        ):
            raise ApprovalConflict(
                "Local model image processing requires approved Visual Capture consent"
            )
        if visual_api_processing_consent and (
            decision != "approved" or not visual_capture_consent
        ):
            raise ApprovalConflict(
                "API image processing requires approved Visual Capture consent"
            )
        if visual_local_ocr_consent and (
            decision != "approved" or not visual_capture_consent
        ):
            raise ApprovalConflict(
                "Local OCR requires approved Visual Capture consent"
            )
        for value in (approval_id, request_id, conversation_id):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError("Operation decision identity is invalid")
        if not isinstance(expected_digest, str) or len(expected_digest) != 64 or any(c not in "0123456789abcdef" for c in expected_digest):
            raise ValueError("expected_digest must be a SHA-256 digest")
        with self._lock:
            record = self._read_operation(operation_id)
            if record is None:
                raise ApprovalNotFound(operation_id)
            identity_matches = (
                record["approval_id"] == approval_id
                and record["request_id"] == request_id
                and record["conversation_id"] == conversation_id
            )
            digest_matches = (
                record["operation_digest"] == expected_digest
                or record.get("decision_request_digest") == expected_digest
            )
            if not identity_matches or not digest_matches:
                raise ApprovalConflict("Operation approval identity or digest mismatch")
            if self._expire_operation(record):
                self._write_operation(record)
                raise ApprovalConflict("Operation approval has expired")
            current = record["status"]
            if current in {"approved", "rejected"}:
                if current == decision:
                    visual_record = record.get("envelope", {}).get("visual_observation")
                    consent_record = (
                        visual_record.get("desktop_consent")
                        if isinstance(visual_record, dict) else None
                    )
                    granted = (
                        isinstance(consent_record, dict)
                        and consent_record.get("granted") is True
                    )
                    model_consent = (
                        visual_record.get("local_model_consent")
                        if isinstance(visual_record, dict) else None
                    )
                    api_consent = (
                        visual_record.get("api_model_consent")
                        if isinstance(visual_record, dict) else None
                    )
                    local_ocr_consent = (
                        visual_record.get("local_ocr_consent")
                        if isinstance(visual_record, dict) else None
                    )
                    model_granted = (
                        isinstance(model_consent, dict)
                        and model_consent.get("granted") is True
                    )
                    api_granted = (
                        isinstance(api_consent, dict)
                        and api_consent.get("granted") is True
                    )
                    local_ocr_granted = (
                        isinstance(local_ocr_consent, dict)
                        and local_ocr_consent.get("granted") is True
                    )
                    if (
                        granted != visual_capture_consent
                        or model_granted != visual_model_processing_consent
                        or api_granted != visual_api_processing_consent
                        or local_ocr_granted != visual_local_ocr_consent
                        or (
                            visual_api_processing_consent
                            and api_consent.get("destination_sha256")
                            != visual_api_destination_sha256
                        )
                    ):
                        raise ApprovalConflict("Operation decision retry changed Visual Capture consent")
                    return self._public_operation(record)
                raise ApprovalConflict("Operation already has a conflicting decision")
            if current != "awaiting_user_approval":
                raise ApprovalConflict("Operation is no longer awaiting approval")

            record["decision_request_digest"] = expected_digest
            if decision == "approved" and visual_capture_consent:
                envelope = record["envelope"]
                visual = envelope.get("visual_observation")
                targets = envelope.get("scope", {}).get("application_targets")
                if (
                    not isinstance(visual, dict)
                    or visual.get("local_capture_allowed") is not True
                    or visual.get("remote_provider_disclosure_allowed") is not False
                    or not isinstance(targets, list)
                    or len(targets) != 1
                    or not isinstance(targets[0], str)
                    or not targets[0].strip()
                ):
                    raise ApprovalConflict(
                        "Visual Capture consent requires an explicitly requested, single-application scope"
                    )
                consent = {
                    "schema_version": 1,
                    "granted": True,
                    "source": "authenticated_desktop_decision",
                    "operation_id": operation_id,
                    "request_id": request_id,
                    "conversation_id": conversation_id,
                    "approved_proposal_digest": expected_digest,
                    "purpose": envelope["intent"]["goal"],
                    "target_application_id": targets[0],
                    "target_scope": "unique_visible_application_window",
                    "capture_mode": "one_shot",
                    "max_frames": 1,
                    "retention_seconds": 30,
                    "granted_at": _stamp(_now()),
                }
                visual["desktop_consent"] = consent
                if visual_model_processing_consent:
                    visual["local_model_consent"] = {
                        "schema_version": 1,
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": operation_id,
                        "request_id": request_id,
                        "conversation_id": conversation_id,
                        "approved_proposal_digest": expected_digest,
                        "provider_id": record["provider_id"],
                        "model_id": record["model_id"],
                        "purpose": envelope["intent"]["goal"],
                        "destination": "original_local_model",
                        "granted_at": _stamp(_now()),
                    }
                if visual_local_ocr_consent:
                    visual["local_ocr_consent"] = {
                        "schema_version": 1,
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": operation_id,
                        "request_id": request_id,
                        "conversation_id": conversation_id,
                        "approved_proposal_digest": expected_digest,
                        "provider_id": record["provider_id"],
                        "model_id": record["model_id"],
                        "purpose": envelope["intent"]["goal"],
                        "destination": "local_ocr",
                        "granted_at": _stamp(_now()),
                    }
                if visual_api_processing_consent:
                    visual["api_model_consent"] = {
                        "schema_version": 1,
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": operation_id,
                        "request_id": request_id,
                        "conversation_id": conversation_id,
                        "approved_proposal_digest": expected_digest,
                        "provider_id": record["provider_id"],
                        "model_id": record["model_id"],
                        "purpose": envelope["intent"]["goal"],
                        "destination": "exact_api_provider_model",
                        "destination_sha256": visual_api_destination_sha256,
                        "granted_at": _stamp(_now()),
                    }
                record["operation_digest"] = hashlib.sha256(_canonical({
                    "contract_version": "1.0",
                    "policy_version": record["policy_version"],
                    "operation": envelope,
                })).hexdigest()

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
                actions_fully_verified = bool(record["action_ledger"]) and all(
                    entry.get("status") == "succeeded"
                    and entry.get("outcome_verified") is True
                    and isinstance(entry.get("evidence_id"), str)
                    for entry in record["action_ledger"]
                )
                for entry in record["action_ledger"]:
                    if entry["status"] == "admitted":
                        entry.update({"status": "unknown", "outcome_verified": False, "outcome_at": _stamp(_now())})
                record["status"] = "unknown"
                # An interrupted terminal verifier is safe to resume only when
                # every native Action already has durable independently verified
                # success. All other interrupted Operations stay fenced.
                record["recovery_code"] = (
                    "terminal_verification_unknown"
                    if actions_fully_verified
                    else "interrupted_by_restart"
                )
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
        optional = {"recovery_code", "recovered_at", "terminal_verification", "terminal_at", "verification_started_at", "terminal_failure_verification", "decision_request_digest"}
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
        decision_request_digest = record.get("decision_request_digest")
        if decision_request_digest is not None and (
            not isinstance(decision_request_digest, str)
            or len(decision_request_digest) != 64
            or any(c not in "0123456789abcdef" for c in decision_request_digest)
        ):
            raise ValueError("Operation decision request digest is invalid")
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
        visual = envelope.get("visual_observation")
        if not isinstance(visual, dict):
            raise TypeError("Operation visual observation contract must be an object")
        consent = visual.get("desktop_consent")
        if consent is not None:
            required_consent = {
                "schema_version", "granted", "source", "operation_id", "request_id",
                "conversation_id", "approved_proposal_digest", "purpose", "target_application_id",
                "target_scope", "capture_mode", "max_frames", "retention_seconds", "granted_at",
            }
            if (
                not isinstance(consent, dict) or set(consent) != required_consent
                or consent.get("schema_version") != 1 or consent.get("granted") is not True
                or consent.get("source") != "authenticated_desktop_decision"
                or consent.get("operation_id") != expected_id
                or consent.get("request_id") != record["request_id"]
                or consent.get("conversation_id") != record["conversation_id"]
                or consent.get("approved_proposal_digest") != decision_request_digest
                or consent.get("purpose") != envelope.get("intent", {}).get("goal")
                or consent.get("target_scope") != "unique_visible_application_window"
                or consent.get("capture_mode") != "one_shot"
                or consent.get("max_frames") != 1
                or consent.get("retention_seconds") != 30
                or not isinstance(consent.get("target_application_id"), str)
                or consent["target_application_id"] not in envelope.get("scope", {}).get("application_targets", [])
                or not isinstance(consent.get("granted_at"), str)
            ):
                raise ValueError("Backend Visual Capture consent record is invalid")
            try:
                granted_at = datetime.fromisoformat(consent["granted_at"])
            except ValueError as exc:
                raise ValueError("Visual Capture consent timestamp is invalid") from exc
            if granted_at.tzinfo is None or granted_at.utcoffset() is None:
                raise ValueError("Visual Capture consent timestamp must be timezone-aware")
        if consent is not None and decision_request_digest is None:
            raise ValueError("Visual Capture consent is missing its original approval digest")
        terminal_verification = record.get("terminal_verification")
        terminal_at = record.get("terminal_at")
        if record["status"] == "succeeded":
            if not isinstance(terminal_verification, dict) or set(terminal_verification) != {
                "verifier_id", "evidence_ref", "verified_success_conditions", "verified_at", "verification_digest"
            } or not isinstance(terminal_at, str) or not terminal_at.strip():
                raise ValueError("Succeeded Operation terminal attestation is missing")
            cls._validate_opaque_id(terminal_verification["evidence_ref"], "evidence_ref")
            conditions = envelope["intent"]["success_conditions"]
            if (
                not isinstance(terminal_verification["verifier_id"], str)
                or not terminal_verification["verifier_id"].strip()
                or terminal_verification["verified_success_conditions"] != conditions
                or not isinstance(terminal_verification["verified_at"], str)
                or not isinstance(terminal_verification["verification_digest"], str)
            ):
                raise ValueError("Succeeded Operation terminal attestation is invalid")
            attestation = {key: value for key, value in terminal_verification.items() if key != "verification_digest"}
            calculated = hashlib.sha256(_canonical({
                "contract_version": "1.0", "operation_id": expected_id,
                "operation_digest": digest, "verification": attestation,
            })).hexdigest()
            if calculated != terminal_verification["verification_digest"]:
                raise ValueError("Operation terminal attestation digest mismatch")
        elif terminal_verification is not None or terminal_at is not None:
            raise ValueError("Non-succeeded Operation cannot contain success attestation")
        failure_verification = record.get("terminal_failure_verification")
        if failure_verification is not None:
            if record["status"] != "failed" or not isinstance(failure_verification, dict) or set(failure_verification) != {
                "evidence_ref", "failed_conditions", "verified_at", "verification_digest"
            }:
                raise ValueError("Failed Operation terminal evidence is invalid")
            cls._validate_opaque_id(failure_verification["evidence_ref"], "evidence_ref")
            failed_conditions = failure_verification["failed_conditions"]
            if (
                not isinstance(failed_conditions, list) or not failed_conditions
                or any(not isinstance(value, str) or not value.strip() or len(value) > 512 for value in failed_conditions)
                or len(set(failed_conditions)) != len(failed_conditions)
                or any(value not in envelope["intent"]["success_conditions"] for value in failed_conditions)
                or tuple(value for value in envelope["intent"]["success_conditions"] if value in failed_conditions) != tuple(failed_conditions)
                or not isinstance(failure_verification["verified_at"], str)
                or not isinstance(failure_verification["verification_digest"], str)
            ):
                raise ValueError("Failed Operation terminal evidence fields are invalid")
            try:
                failure_verified_at = datetime.fromisoformat(failure_verification["verified_at"])
            except (TypeError, ValueError) as exc:
                raise ValueError("Failed Operation verification timestamp is invalid") from exc
            if failure_verified_at.tzinfo is None or failure_verified_at.utcoffset() is None:
                raise ValueError("Failed Operation verification timestamp must be timezone-aware")
            attestation = {key: value for key, value in failure_verification.items() if key != "verification_digest"}
            calculated = hashlib.sha256(_canonical({
                "contract_version": "1.0", "operation_id": expected_id,
                "operation_digest": digest, "verification": attestation,
            })).hexdigest()
            if calculated != failure_verification["verification_digest"]:
                raise ValueError("Failed Operation terminal evidence digest mismatch")
        ledger = record.get("action_ledger")
        if not isinstance(ledger, list) or len(ledger) > 64:
            raise ValueError("Operation Action ledger is invalid")
        required_action = {"action_id", "sequence", "action_type", "effect", "target_binding_ref", "content_binding_ref", "parameters", "preconditions", "postconditions", "action_digest", "idempotency_key", "status", "created_at"}
        previous = 0
        for entry in ledger:
            if not isinstance(entry, dict) or not required_action.issubset(entry) or set(entry) - required_action - {"outcome_verified", "outcome_at", "evidence_id", "dispatch_started_at"}:
                raise ValueError("Operation Action ledger entry fields are invalid")
            cls._validate_opaque_id(entry["action_id"], "action_id")
            if type(entry["sequence"]) is not int or entry["sequence"] != previous + 1:
                raise ValueError("Operation Action ledger sequence is invalid")
            previous = entry["sequence"]
            if entry["action_type"] not in envelope["scope"]["allowed_action_types"] or entry["effect"] not in envelope["scope"]["allowed_effects"] or not isinstance(entry["target_binding_ref"], str) or not entry["target_binding_ref"].strip() or not isinstance(entry["parameters"], dict) or len(_canonical(entry["parameters"])) > cls.MAX_PARAMETER_BYTES or entry["status"] not in {"admitted", "succeeded", "failed", "unknown"}:
                raise ValueError("Operation Action ledger entry is invalid")
            expected_action_digest = hashlib.sha256(_canonical({"contract_version": "1.0", "operation_id": expected_id, "operation_digest": digest, "action": {k: entry[k] for k in ("action_type", "effect", "target_binding_ref", "content_binding_ref", "parameters", "preconditions", "postconditions")}})).hexdigest()
            if entry["action_digest"] != expected_action_digest:
                raise ValueError("Operation Action ledger digest mismatch")
            if record["status"] == "succeeded" and (
                entry["status"] != "succeeded" or entry.get("outcome_verified") is not True
            ):
                raise ValueError("Succeeded Operation contains an unverified Action")
            if "evidence_id" in entry:
                cls._validate_opaque_id(entry["evidence_id"], "evidence_id")
                if entry.get("outcome_verified") is not True:
                    raise ValueError("Unverified Action cannot reference durable evidence")
            if "dispatch_started_at" in entry:
                try:
                    dispatch_started_at = datetime.fromisoformat(entry["dispatch_started_at"])
                except (TypeError, ValueError) as exc:
                    raise ValueError("Action dispatch timestamp is invalid") from exc
                if dispatch_started_at.tzinfo is None or dispatch_started_at.utcoffset() is None:
                    raise ValueError("Action dispatch timestamp must be timezone-aware")
            if entry["status"] == "admitted" and ("outcome_at" in entry or "outcome_verified" in entry or "evidence_id" in entry):
                raise ValueError("Admitted Action cannot contain an outcome")
            if entry["status"] != "admitted" and (not isinstance(entry.get("outcome_at"), str) or type(entry.get("outcome_verified")) is not bool):
                raise ValueError("Terminal Action outcome metadata is invalid")
        if record["status"] == "succeeded" and not ledger:
            raise ValueError("Succeeded Operation must contain at least one verified Action")
        if record["status"] == "verifying" and (
            not ledger or any(
                entry["status"] != "succeeded"
                or entry.get("outcome_verified") is not True
                or not isinstance(entry.get("evidence_id"), str)
                for entry in ledger
            )
        ):
            raise ValueError("Verifying Operation must contain only durably verified Actions")
        if record["status"] == "verifying" and not isinstance(record.get("verification_started_at"), str):
            raise ValueError("Verifying Operation start timestamp is missing")
        if "verification_started_at" in record:
            try:
                verification_started_at = datetime.fromisoformat(record["verification_started_at"])
            except (TypeError, ValueError) as exc:
                raise ValueError("Operation verification start timestamp is invalid") from exc
            if verification_started_at.tzinfo is None or verification_started_at.utcoffset() is None:
                raise ValueError("Operation verification start timestamp must be timezone-aware")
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
