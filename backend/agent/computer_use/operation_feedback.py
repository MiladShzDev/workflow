"""Typed, digest-bound Operation outcome handoff for ADR-080 Provider feedback.

This module projects only Backend-verified Operation metadata. It never includes
raw UI observations, screenshots, prompts, Provider output, or arbitrary evidence.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from datetime import datetime
from typing import Any


FEEDBACK_SCHEMA_VERSION = "1.0"
MAX_ACTION_OUTCOMES = 64
MAX_EVIDENCE_REFS = 65
_OPAQUE_ID = re.compile(r"^[0-9a-f]{32}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_CONDITION_ID = re.compile(r"^[a-z][a-z0-9_]{0,127}$")
_SUPPORTED_CONDITION_IDS = frozenset({"application_running", "application_focused"})
_ALLOWED_ACTION_STATUSES = frozenset({"succeeded", "failed"})


class OperationFeedbackError(ValueError):
    """A terminal Operation cannot produce a trusted bounded feedback envelope."""


def _validate_builtin_json_tree(value: Any) -> None:
    """Reject custom containers/scalars before digest-bound JSON is inspected."""
    pending = [(value, 0)]
    visited = 0
    while pending:
        current, depth = pending.pop()
        visited += 1
        if visited > 4096 or depth > 32:
            raise OperationFeedbackError("Operation feedback JSON exceeds its structural bound")

        current_type = type(current)
        if current_type is dict:
            if len(pending) + len(current) > 4096 - visited:
                raise OperationFeedbackError("Operation feedback JSON exceeds its structural bound")
            for key, item in dict.items(current):
                if type(key) is not str:
                    raise OperationFeedbackError("Operation feedback JSON object keys must be strings")
                pending.append((item, depth + 1))
        elif current_type is list:
            if len(pending) + len(current) > 4096 - visited:
                raise OperationFeedbackError("Operation feedback JSON exceeds its structural bound")
            pending.extend((item, depth + 1) for item in list.__iter__(current))
        elif current is None or current_type in (str, int, float, bool):
            continue
        else:
            raise OperationFeedbackError("Operation feedback JSON must use built-in containers and scalars")


def _validate_source_snapshot(value: Any, field: str) -> None:
    """Require a bounded built-in JSON snapshot before reading trusted fields."""
    if type(value) is not dict:
        raise OperationFeedbackError(f"{field} snapshot must be a built-in dictionary")
    _validate_builtin_json_tree(value)


def _canonical(value: Any) -> bytes:
    _validate_builtin_json_tree(value)
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
        raise OperationFeedbackError("Operation feedback is not canonical JSON") from exc


def _opaque(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _OPAQUE_ID.fullmatch(value):
        raise OperationFeedbackError(f"{field} must be a lowercase opaque ID")
    return value


def _digest(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise OperationFeedbackError(f"{field} must be a lowercase SHA-256 digest")
    return value


def _text(value: Any, field: str, maximum: int = 512) -> str:
    if (
        not isinstance(value, str) or not value or value != value.strip()
        or len(value) > maximum
        or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
    ):
        raise OperationFeedbackError(f"{field} must be normalized bounded text")
    return value


def _condition_id(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _CONDITION_ID.fullmatch(value):
        raise OperationFeedbackError(f"{field} must be a canonical condition identifier")
    if value not in _SUPPORTED_CONDITION_IDS:
        raise OperationFeedbackError(f"{field} is not supported by the trusted terminal verifier")
    return value


def _timestamp(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OperationFeedbackError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise OperationFeedbackError(f"{field} is invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise OperationFeedbackError(f"{field} must include a timezone")
    return value


def _verification_digest(
    *, operation_id: str, operation_digest: str, verification: dict[str, Any],
) -> str:
    return hashlib.sha256(_canonical({
        "contract_version": "1.0",
        "operation_id": operation_id,
        "operation_digest": operation_digest,
        "verification": verification,
    })).hexdigest()


def build_operation_feedback(
    session: Mapping[str, Any], operation: Mapping[str, Any],
) -> dict[str, Any]:
    """Build the minimal trusted feedback projection for one terminal Operation."""
    _validate_source_snapshot(session, "Session")
    _validate_source_snapshot(operation, "Operation")

    session_id = _opaque(session.get("session_id"), "session_id")
    operation_id = _opaque(operation.get("operation_id"), "operation_id")
    operation_digest = _digest(operation.get("operation_digest"), "operation_digest")
    status = operation.get("status")
    if status not in {"succeeded", "failed"}:
        raise OperationFeedbackError("Only a terminal verified Operation can produce feedback")

    for field in ("request_id", "conversation_id", "provider_id", "model_id"):
        expected = session.get(field)
        if not isinstance(expected, str) or not expected or operation.get(field) != expected:
            raise OperationFeedbackError(f"Operation {field} does not match its Session")

    envelope = operation.get("envelope")
    intent = envelope.get("intent") if isinstance(envelope, Mapping) else None
    conditions = intent.get("success_conditions") if isinstance(intent, Mapping) else None
    if (
        not isinstance(conditions, list) or not conditions or len(conditions) > 64
        or any(_condition_id(item, "success_condition") != item for item in conditions)
        or len(set(conditions)) != len(conditions)
    ):
        raise OperationFeedbackError("Operation success conditions are unavailable or invalid")

    ledger = operation.get("action_ledger")
    if not isinstance(ledger, list) or not ledger or len(ledger) > MAX_ACTION_OUTCOMES:
        raise OperationFeedbackError("Operation Action ledger is unavailable or exceeds its bound")

    action_outcomes: list[dict[str, Any]] = []
    for entry in ledger:
        if not isinstance(entry, Mapping):
            raise OperationFeedbackError("Operation Action ledger entry is invalid")
        if entry.get("outcome_verified") is not True:
            continue
        action_outcomes.append({
            "action_id": _opaque(entry.get("action_id"), "action_id"),
            "status": entry.get("status"),
            "evidence_id": _opaque(entry.get("evidence_id"), "action evidence_id"),
        })
        if action_outcomes[-1]["status"] not in _ALLOWED_ACTION_STATUSES:
            raise OperationFeedbackError("Verified Action outcome status is invalid")
    if not action_outcomes or len(action_outcomes) != len(ledger):
        raise OperationFeedbackError(
            "Terminal Operation contains an unverified or missing Action outcome"
        )

    verification_evidence_ref = None
    source_verification_digest = None
    verified_conditions: list[str] = []
    failed_conditions: list[str] = []
    failure_kind = None

    if status == "succeeded":
        verification = operation.get("terminal_verification")
        required = {
            "verifier_id", "evidence_ref", "verified_success_conditions",
            "verified_at", "verification_digest",
        }
        if not isinstance(verification, Mapping) or set(verification) != required:
            raise OperationFeedbackError("Succeeded Operation has no valid terminal verification")
        verifier_id = _text(verification.get("verifier_id"), "verifier_id", 128)
        if verifier_id != "macos.operation_state.v1":
            raise OperationFeedbackError("Terminal success verifier is not trusted")
        verification_evidence_ref = _opaque(verification.get("evidence_ref"), "verification evidence_ref")
        verified_conditions = verification.get("verified_success_conditions")
        if not isinstance(verified_conditions, list) or verified_conditions != conditions:
            raise OperationFeedbackError("Verified success conditions do not exactly cover the Operation")
        verified_at = _timestamp(verification.get("verified_at"), "verified_at")
        source_verification_digest = _digest(
            verification.get("verification_digest"), "verification_digest"
        )
        unsigned = {
            "verifier_id": verifier_id,
            "evidence_ref": verification_evidence_ref,
            "verified_success_conditions": list(verified_conditions),
            "verified_at": verified_at,
        }
        if _verification_digest(
            operation_id=operation_id, operation_digest=operation_digest,
            verification=unsigned,
        ) != source_verification_digest:
            raise OperationFeedbackError("Terminal success verification digest is invalid")
        if len(action_outcomes) != len(ledger) or any(
            item["status"] != "succeeded" for item in action_outcomes
        ):
            raise OperationFeedbackError("Succeeded Operation contains an unverified or failed Action")
    else:
        verification = operation.get("terminal_failure_verification")
        if isinstance(verification, Mapping):
            required = {"evidence_ref", "failed_conditions", "verified_at", "verification_digest"}
            if set(verification) != required:
                raise OperationFeedbackError("Terminal failure verification fields are invalid")
            verification_evidence_ref = _opaque(
                verification.get("evidence_ref"), "failure evidence_ref"
            )
            failed_conditions = verification.get("failed_conditions")
            if (
                not isinstance(failed_conditions, list) or not failed_conditions
                or len(failed_conditions) > len(conditions)
                or any(item not in conditions for item in failed_conditions)
                or len(set(failed_conditions)) != len(failed_conditions)
            ):
                raise OperationFeedbackError("Verified failed conditions are invalid")
            verified_at = _timestamp(verification.get("verified_at"), "verified_at")
            source_verification_digest = _digest(
                verification.get("verification_digest"), "verification_digest"
            )
            unsigned = {
                "evidence_ref": verification_evidence_ref,
                "failed_conditions": list(failed_conditions),
                "verified_at": verified_at,
            }
            if _verification_digest(
                operation_id=operation_id, operation_digest=operation_digest,
                verification=unsigned,
            ) != source_verification_digest:
                raise OperationFeedbackError("Terminal failure verification digest is invalid")
            failure_kind = "postcondition_mismatch"
        else:
            if not any(item["status"] == "failed" for item in action_outcomes):
                raise OperationFeedbackError("Failed Operation has no verified failure outcome")
            failed_action_times = [
                entry.get("outcome_at")
                for entry in ledger
                if isinstance(entry, Mapping)
                and entry.get("outcome_verified") is True
                and entry.get("status") == "failed"
            ]
            terminal_time = operation.get("terminal_at") or (
                failed_action_times[-1] if failed_action_times else None
            )
            verified_at = _timestamp(terminal_time, "terminal_at")
            failure_kind = "action_execution_failed"

    evidence_refs = sorted(
        {item["evidence_id"] for item in action_outcomes}
        | ({verification_evidence_ref} if verification_evidence_ref is not None else set())
    )
    if not evidence_refs or len(evidence_refs) > MAX_EVIDENCE_REFS:
        raise OperationFeedbackError("Operation feedback evidence references are invalid")

    feedback = {
        "schema_version": FEEDBACK_SCHEMA_VERSION,
        "session_id": session_id,
        "request_id": session["request_id"],
        "conversation_id": session["conversation_id"],
        "provider_id": session["provider_id"],
        "model_id": session["model_id"],
        "provider_fingerprint": session["provider_fingerprint"],
        "policy_fingerprint": session["policy_fingerprint"],
        "operation_id": operation_id,
        "operation_digest": operation_digest,
        "operation_status": status,
        "verified_at": verified_at,
        "verified_conditions": list(verified_conditions),
        "failed_conditions": list(failed_conditions),
        "failure_kind": failure_kind,
        "action_outcomes": action_outcomes,
        "verification_evidence_ref": verification_evidence_ref,
        "source_verification_digest": source_verification_digest,
        "evidence_refs": evidence_refs,
    }
    feedback["feedback_digest"] = hashlib.sha256(_canonical(feedback)).hexdigest()
    validate_operation_feedback(
        feedback, session=session, operation_id=operation_id, operation_status=status,
    )
    return feedback


def validate_operation_feedback(
    value: Any, *, session: Mapping[str, Any], operation_id: str, operation_status: str,
) -> None:
    """Validate persisted feedback when a Session event ledger is replayed."""
    _validate_builtin_json_tree(value)
    _validate_source_snapshot(session, "Session")
    if type(operation_id) is not str or type(operation_status) is not str:
        raise OperationFeedbackError("Feedback Operation identity and status must be built-in strings")
    required = {
        "schema_version", "session_id", "request_id", "conversation_id",
        "provider_id", "model_id", "provider_fingerprint", "policy_fingerprint",
        "operation_id", "operation_digest", "operation_status", "verified_at", "verified_conditions",
        "failed_conditions", "failure_kind", "action_outcomes",
        "verification_evidence_ref", "source_verification_digest",
        "evidence_refs", "feedback_digest",
    }
    if type(value) is not dict or set(value) != required:
        raise OperationFeedbackError("Persisted Operation feedback fields are invalid")
    if value.get("schema_version") != FEEDBACK_SCHEMA_VERSION:
        raise OperationFeedbackError("Persisted Operation feedback version is unsupported")
    _opaque(value.get("session_id"), "session_id")
    _opaque(value.get("operation_id"), "operation_id")
    _digest(value.get("operation_digest"), "operation_digest")
    _digest(value.get("provider_fingerprint"), "provider_fingerprint")
    _digest(value.get("policy_fingerprint"), "policy_fingerprint")
    for field in ("request_id", "conversation_id", "provider_id", "model_id"):
        _text(value.get(field), field, 256)
        if value[field] != session.get(field):
            raise OperationFeedbackError(f"Persisted feedback {field} does not match Session")
    for field in ("provider_fingerprint", "policy_fingerprint"):
        if value[field] != session.get(field):
            raise OperationFeedbackError(f"Persisted feedback {field} does not match Session")
    if (
        value["session_id"] != session.get("session_id")
        or value["operation_id"] != operation_id
        or value["operation_status"] != operation_status
        or operation_status not in {"succeeded", "failed"}
    ):
        raise OperationFeedbackError("Persisted feedback is bound to another Session or Operation")
    _timestamp(value.get("verified_at"), "verified_at")

    for field in ("verified_conditions", "failed_conditions"):
        items = value.get(field)
        if (
            not isinstance(items, list) or len(items) > 64
            or any(_condition_id(item, field) != item for item in items)
            or len(set(items)) != len(items)
        ):
            raise OperationFeedbackError(f"Persisted feedback {field} is invalid")

    failure_kind = value.get("failure_kind")
    if operation_status == "succeeded":
        if not value["verified_conditions"] or value["failed_conditions"] or failure_kind is not None:
            raise OperationFeedbackError("Persisted success feedback is inconsistent")
    elif (
        value["verified_conditions"]
        or failure_kind not in {"postcondition_mismatch", "action_execution_failed"}
        or (failure_kind == "postcondition_mismatch" and not value["failed_conditions"])
        or (failure_kind == "action_execution_failed" and value["failed_conditions"])
    ):
        raise OperationFeedbackError("Persisted failure feedback is inconsistent")

    outcomes = value.get("action_outcomes")
    if not isinstance(outcomes, list) or not outcomes or len(outcomes) > MAX_ACTION_OUTCOMES:
        raise OperationFeedbackError("Persisted feedback Action outcomes are invalid")
    outcome_evidence: set[str] = set()
    seen_actions: set[str] = set()
    failed_action = False
    for item in outcomes:
        if not isinstance(item, Mapping) or set(item) != {"action_id", "status", "evidence_id"}:
            raise OperationFeedbackError("Persisted feedback Action outcome fields are invalid")
        action_id = _opaque(item.get("action_id"), "action_id")
        evidence_id = _opaque(item.get("evidence_id"), "evidence_id")
        if action_id in seen_actions or item.get("status") not in _ALLOWED_ACTION_STATUSES:
            raise OperationFeedbackError("Persisted feedback Action outcome is invalid")
        seen_actions.add(action_id)
        outcome_evidence.add(evidence_id)
        failed_action = failed_action or item["status"] == "failed"
    if operation_status == "succeeded" and failed_action:
        raise OperationFeedbackError("Persisted success feedback contains a failed Action")
    if failure_kind == "postcondition_mismatch" and failed_action:
        raise OperationFeedbackError("Postcondition feedback contains an Action failure")
    if failure_kind == "action_execution_failed" and not failed_action:
        raise OperationFeedbackError("Persisted action-failure feedback has no failed Action")

    verification_ref = value.get("verification_evidence_ref")
    source_digest = value.get("source_verification_digest")
    if verification_ref is not None:
        _opaque(verification_ref, "verification_evidence_ref")
    if source_digest is not None:
        _digest(source_digest, "source_verification_digest")
    if (verification_ref is None) != (source_digest is None):
        raise OperationFeedbackError("Persisted feedback verification evidence binding is incomplete")
    if (
        (failure_kind == "postcondition_mismatch" or operation_status == "succeeded")
        and verification_ref is None
    ):
        raise OperationFeedbackError("Verifier feedback requires terminal verifier evidence")

    refs = value.get("evidence_refs")
    expected_refs = sorted(outcome_evidence | ({verification_ref} if verification_ref else set()))
    if not isinstance(refs, list) or refs != expected_refs or len(refs) > MAX_EVIDENCE_REFS:
        raise OperationFeedbackError("Persisted feedback evidence references are invalid")

    unsigned = dict(value)
    feedback_digest = _digest(unsigned.pop("feedback_digest"), "feedback_digest")
    if hashlib.sha256(_canonical(unsigned)).hexdigest() != feedback_digest:
        raise OperationFeedbackError("Persisted Operation feedback digest is invalid")


def build_approval_rejection_feedback(
    session: Mapping[str, Any], operation: Mapping[str, Any],
) -> dict[str, Any]:
    """Build bounded feedback for a user-rejected Operation, not an execution failure."""
    _validate_source_snapshot(session, "Session")
    _validate_source_snapshot(operation, "Operation")
    operation_id = _opaque(operation.get("operation_id"), "operation_id")
    operation_digest = _digest(operation.get("operation_digest"), "operation_digest")
    if operation.get("status") != "rejected":
        raise OperationFeedbackError("Only a durably rejected Operation can produce rejection feedback")
    for field in ("request_id", "conversation_id", "provider_id", "model_id"):
        expected = session.get(field)
        if not isinstance(expected, str) or not expected or operation.get(field) != expected:
            raise OperationFeedbackError(f"Rejected Operation {field} does not match its Session")
    decision_at = _timestamp(operation.get("decision_at"), "decision_at")
    feedback = {
        "schema_version": FEEDBACK_SCHEMA_VERSION,
        "outcome": "approval_rejected",
        "session_id": _opaque(session.get("session_id"), "session_id"),
        "request_id": session["request_id"],
        "conversation_id": session["conversation_id"],
        "provider_id": session["provider_id"],
        "model_id": session["model_id"],
        "provider_fingerprint": _digest(session.get("provider_fingerprint"), "provider_fingerprint"),
        "policy_fingerprint": _digest(session.get("policy_fingerprint"), "policy_fingerprint"),
        "operation_id": operation_id,
        "operation_digest": operation_digest,
        "decision": "rejected",
        "decision_at": decision_at,
    }
    feedback["feedback_digest"] = hashlib.sha256(_canonical(feedback)).hexdigest()
    validate_approval_rejection_feedback(
        feedback, session=session, operation_id=operation_id,
        operation_digest=operation_digest,
    )
    return feedback


def validate_approval_rejection_feedback(
    value: Any, *, session: Mapping[str, Any], operation_id: str,
    operation_digest: str,
) -> None:
    """Validate the immutable projection persisted with ApprovalDecided(rejected)."""
    _validate_builtin_json_tree(value)
    _validate_source_snapshot(session, "Session")
    if type(operation_id) is not str or type(operation_digest) is not str:
        raise OperationFeedbackError("Rejection Operation identity and digest must be built-in strings")
    required = {
        "schema_version", "outcome", "session_id", "request_id", "conversation_id",
        "provider_id", "model_id", "provider_fingerprint", "policy_fingerprint",
        "operation_id", "operation_digest", "decision", "decision_at", "feedback_digest",
    }
    if type(value) is not dict or set(value) != required:
        raise OperationFeedbackError("Approval rejection feedback fields are invalid")
    if (
        value.get("schema_version") != FEEDBACK_SCHEMA_VERSION
        or value.get("outcome") != "approval_rejected"
        or value.get("decision") != "rejected"
    ):
        raise OperationFeedbackError("Approval rejection feedback version or outcome is invalid")
    expected = {
        "session_id": session.get("session_id"),
        "request_id": session.get("request_id"),
        "conversation_id": session.get("conversation_id"),
        "provider_id": session.get("provider_id"),
        "model_id": session.get("model_id"),
        "provider_fingerprint": session.get("provider_fingerprint"),
        "policy_fingerprint": session.get("policy_fingerprint"),
        "operation_id": operation_id,
        "operation_digest": operation_digest,
    }
    for field, expected_value in expected.items():
        actual = value.get(field)
        if field in {"session_id", "operation_id"}:
            actual = _opaque(actual, field)
        elif field in {"provider_fingerprint", "policy_fingerprint", "operation_digest"}:
            actual = _digest(actual, field)
        elif not isinstance(actual, str) or not actual or len(actual) > 256:
            raise OperationFeedbackError(f"Approval rejection feedback {field} is invalid")
        if actual != expected_value:
            raise OperationFeedbackError(f"Approval rejection feedback {field} does not match Session")
    _timestamp(value.get("decision_at"), "decision_at")
    digest = _digest(value.get("feedback_digest"), "feedback_digest")
    unsigned = dict(value)
    unsigned.pop("feedback_digest")
    if hashlib.sha256(_canonical(unsigned)).hexdigest() != digest:
        raise OperationFeedbackError("Approval rejection feedback digest is invalid")
