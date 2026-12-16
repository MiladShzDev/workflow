"""Canonical domain model and state machine for durable Computer Use Sessions."""
from __future__ import annotations

import hashlib
import ipaddress
import json
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any
from urllib.parse import urlsplit

from agent.computer_use.operation_feedback import (
    validate_approval_rejection_feedback,
    validate_operation_feedback,
)

SESSION_SCHEMA_VERSION = 1
SESSION_MAX_LIFETIME_SECONDS = 900
SESSION_RESOURCE_BUDGET = {
    "max_iterations": 20,
    "max_tool_calls": 100,
    "max_operations": 20,
}
SESSION_POLICY_VERSION = "adr-080-session-domain-v1"
TASK_POSTCONDITION_MANIFEST_VERSION = 2
LEGACY_TASK_POSTCONDITION_MANIFEST_VERSION = 1
TASK_POSTCONDITION_VERIFIER_ID = "macos.operation_state.v1"
TASK_POSTCONDITION_EVIDENCE_SOURCE = "macos.accessibility"
SUPPORTED_TASK_POSTCONDITIONS = frozenset({"application_running", "application_focused"})


class SessionStatus(StrEnum):
    CREATED = "created"
    ACTIVE = "active"
    WAITING_APPROVAL = "waiting_approval"
    EXECUTING = "executing"
    FEEDBACK = "feedback"
    RECONCILIATION_REQUIRED = "reconciliation_required"
    COMPLETED = "completed"
    REJECTED = "rejected"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


TERMINAL_SESSION_STATUSES = frozenset({
    SessionStatus.COMPLETED.value,
    SessionStatus.REJECTED.value,
    SessionStatus.FAILED.value,
    SessionStatus.CANCELLED.value,
    SessionStatus.EXPIRED.value,
})

ALLOWED_SESSION_TRANSITIONS: dict[str, frozenset[str]] = {
    SessionStatus.CREATED.value: frozenset({
        SessionStatus.ACTIVE.value,
        SessionStatus.FAILED.value,
        SessionStatus.CANCELLED.value,
        SessionStatus.REJECTED.value,
        SessionStatus.EXPIRED.value,
    }),
    SessionStatus.ACTIVE.value: frozenset({
        SessionStatus.WAITING_APPROVAL.value,
        SessionStatus.EXECUTING.value,
        SessionStatus.FEEDBACK.value,
        SessionStatus.COMPLETED.value,
        SessionStatus.FAILED.value,
        SessionStatus.CANCELLED.value,
        SessionStatus.REJECTED.value,
        SessionStatus.EXPIRED.value,
    }),
    SessionStatus.WAITING_APPROVAL.value: frozenset({
        SessionStatus.ACTIVE.value,
        SessionStatus.FAILED.value,
        SessionStatus.CANCELLED.value,
        SessionStatus.REJECTED.value,
        SessionStatus.EXPIRED.value,
    }),
    SessionStatus.EXECUTING.value: frozenset({
        SessionStatus.FEEDBACK.value,
        SessionStatus.RECONCILIATION_REQUIRED.value,
        SessionStatus.FAILED.value,
        SessionStatus.CANCELLED.value,
        SessionStatus.REJECTED.value,
        SessionStatus.EXPIRED.value,
    }),
    SessionStatus.FEEDBACK.value: frozenset({
        SessionStatus.ACTIVE.value,
        SessionStatus.RECONCILIATION_REQUIRED.value,
        SessionStatus.COMPLETED.value,
        SessionStatus.FAILED.value,
        SessionStatus.CANCELLED.value,
        SessionStatus.REJECTED.value,
        SessionStatus.EXPIRED.value,
    }),
    SessionStatus.RECONCILIATION_REQUIRED.value: frozenset({
        SessionStatus.FEEDBACK.value,
        SessionStatus.FAILED.value,
        SessionStatus.CANCELLED.value,
        SessionStatus.REJECTED.value,
        SessionStatus.EXPIRED.value,
    }),
    SessionStatus.COMPLETED.value: frozenset(),
    SessionStatus.REJECTED.value: frozenset(),
    SessionStatus.FAILED.value: frozenset(),
    SessionStatus.CANCELLED.value: frozenset(),
    SessionStatus.EXPIRED.value: frozenset(),
}

SESSION_EVENT_TYPES = frozenset({
    "SessionCreated",
    "SessionActivated",
    "IterationStarted",
    "IterationCompleted",
    "ProviderInteractionStarted",
    "ProviderInteractionCompleted",
    "MediatorInvocationStarted",
    "PrimaryToolResultContinuationStarted",
    "ToolCallAdmitted",
    "ToolCallCompleted",
    "ToolCallRejected",
    "OperationProposed",
    "ApprovalDecided",
    "OperationExecuting",
    "OperationVerified",
    "EvidenceAttached",
    "ReconciliationRequired",
    "Reconciled",
    "SessionCancellationRequested",
    "SessionCancelled",
    "SessionFailed",
    "SessionRejected",
    "SessionCompleted",
    "SessionExpired",
})

_EVENT_STATUS = {
    "SessionCancelled": SessionStatus.CANCELLED.value,
    "SessionFailed": SessionStatus.FAILED.value,
    "SessionRejected": SessionStatus.REJECTED.value,
    "SessionCompleted": SessionStatus.COMPLETED.value,
    "SessionExpired": SessionStatus.EXPIRED.value,
    "ReconciliationRequired": SessionStatus.RECONCILIATION_REQUIRED.value,
    "SessionActivated": SessionStatus.ACTIVE.value,
    "OperationProposed": SessionStatus.WAITING_APPROVAL.value,
    "ApprovalDecided": SessionStatus.ACTIVE.value,
    "OperationExecuting": SessionStatus.EXECUTING.value,
    "OperationVerified": SessionStatus.FEEDBACK.value,
    "Reconciled": SessionStatus.FEEDBACK.value,
}


class SessionConflict(ValueError):
    """A Session identity, revision, transition or idempotency conflict."""


def utc_now() -> datetime:
    return datetime.now(UTC)


def utc_stamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")
    return value.astimezone(UTC).isoformat()


def parse_utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError as exc:
        raise ValueError(f"{field} must be a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(UTC)


def canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("value is not canonical JSON data") from exc


def sha256_fingerprint(value: Any) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def _validate_public_configuration(value: Any, path: str = "configuration") -> None:
    secret_names = {
        "password", "token", "secret", "cookie", "api_key", "authorization",
        "credential", "access_key", "private_key", "client_secret",
    }
    if isinstance(value, Mapping):
        for key, nested in value.items():
            if not isinstance(key, str) or not key.strip():
                raise ValueError("Provider configuration keys must be non-empty strings")
            if key.casefold() in secret_names:
                raise ValueError(f"Provider configuration contains secret material at {path}.{key}")
            _validate_public_configuration(nested, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, nested in enumerate(value):
            _validate_public_configuration(nested, f"{path}[{index}]")
    elif value is not None and not isinstance(value, (str, int, float, bool)):
        raise ValueError("Provider configuration contains unsupported values")


def build_provider_fingerprint(provider: Any, model_id: str) -> str:
    """Fingerprint trusted, non-secret Provider configuration plus exact model."""
    provider_id = getattr(provider, "id", None)
    provider_type = getattr(getattr(provider, "provider_type", None), "value", None)
    endpoint = getattr(provider, "endpoint", None)
    capabilities = getattr(provider, "capabilities", ())
    configuration = getattr(provider, "configuration", {})
    enabled = getattr(provider, "enabled", None)

    if (
        not isinstance(provider_id, str) or not provider_id.strip()
        or provider_type not in {"api", "local"}
        or not isinstance(model_id, str) or not model_id.strip()
        or enabled is not True
        or not isinstance(configuration, Mapping)
        or not isinstance(capabilities, (tuple, list))
        or any(not isinstance(item, str) or not item.strip() for item in capabilities)
    ):
        raise ValueError("Provider is not eligible for a Computer Use Session")

    _validate_public_configuration(configuration)
    if provider_type == "api":
        if not isinstance(endpoint, str):
            raise ValueError("API Provider endpoint is required")
        parsed = urlsplit(endpoint)
        if (
            parsed.scheme.lower() != "https" or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment
        ):
            raise ValueError("API Provider endpoint must be a credential-free HTTPS URL")
        protocol = configuration.get("vision_protocol") or configuration.get("protocol")
        if not isinstance(protocol, str) or not protocol.strip():
            raise ValueError("API Provider protocol identity is required")
    else:
        protocol = configuration.get("vision_protocol") or configuration.get("protocol")
        if endpoint is not None:
            if not isinstance(endpoint, str):
                raise ValueError("Local Provider endpoint is invalid")
            parsed = urlsplit(endpoint)
            if (
                parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username is not None or parsed.password is not None
                or parsed.query or parsed.fragment
            ):
                raise ValueError("Local Provider endpoint must be a credential-free loopback URL")
            try:
                loopback = ipaddress.ip_address(parsed.hostname).is_loopback
            except ValueError:
                loopback = parsed.hostname.lower() == "localhost"
            if not loopback:
                raise ValueError("Local Provider endpoint must resolve to loopback")
        if protocol is not None and (not isinstance(protocol, str) or not protocol.strip()):
            raise ValueError("Local Provider protocol configuration is invalid")

    binding = {
        "schema_version": SESSION_SCHEMA_VERSION,
        "provider_id": provider_id,
        "provider_type": provider_type,
        "model_id": model_id,
        "endpoint": endpoint,
        "protocol": protocol,
        "capabilities": sorted(capabilities),
        "configuration": dict(configuration),
    }
    return sha256_fingerprint(binding)


def build_policy_fingerprint() -> str:
    """Fingerprint the Session admission policy, not the Operation Engine policy."""
    return sha256_fingerprint({
        "policy_version": SESSION_POLICY_VERSION,
        "max_lifetime_seconds": SESSION_MAX_LIFETIME_SECONDS,
        "resource_budget": SESSION_RESOURCE_BUDGET,
        "eligible_provider_types": ["api", "local"],
        "api_requires_https": True,
        "local_endpoint_requires_loopback": True,
        "webview_provider_tools": False,
        "operation_approval_scope": "per_operation",
    })


def build_task_postcondition_manifest(
    task: str,
    postconditions: list[dict[str, Any]] | None = None,
    observation_targets: list[str] | None = None,
) -> dict[str, Any]:
    """Canonicalize user-declared Task postconditions at Backend admission.

    Declarations may be supplied explicitly or derived by the closed Backend
    application-intent parser. They express the requested end state, never proof
    that it was reached. Verifier and evidence-source identities are fixed by
    Backend policy.
    """
    if not isinstance(task, str) or not task.strip() or len(task) > 100_000:
        raise ValueError("Task text for the postcondition manifest is invalid")
    if postconditions is not None and (
        not isinstance(postconditions, list) or not postconditions or len(postconditions) > 8
    ):
        raise ValueError("computer_use_postconditions must be a non-empty bounded list")
    if observation_targets is not None and (
        not isinstance(observation_targets, list)
        or not observation_targets
        or len(observation_targets) > 8
    ):
        raise ValueError("computer_use_observation_targets must be a non-empty bounded list")
    canonical_observation_targets: list[str] = []
    seen_observation_targets: set[str] = set()
    for application_id in observation_targets or []:
        if (
            not isinstance(application_id, str)
            or not application_id.strip()
            or application_id != application_id.strip()
            or len(application_id) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in application_id)
            or application_id in seen_observation_targets
        ):
            raise ValueError("Task observation target is invalid or duplicated")
        seen_observation_targets.add(application_id)
        canonical_observation_targets.append(application_id)
    canonical_observation_targets.sort()

    canonical_conditions: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in postconditions or []:
        if (
            not isinstance(item, dict)
            or not {"condition", "application_id"}.issubset(item)
            or set(item) - {"condition", "application_id", "required_tool"}
        ):
            raise ValueError("Task postcondition fields are invalid")
        condition = item.get("condition")
        application_id = item.get("application_id")
        required_tool = item.get("required_tool")
        if required_tool is not None and (
            required_tool != "observe_application"
            or condition != "application_focused"
        ):
            raise ValueError("Task postcondition required Tool is unsupported")
        if condition not in SUPPORTED_TASK_POSTCONDITIONS:
            raise ValueError("Task postcondition is not supported by an independent verifier")
        if (
            not isinstance(application_id, str) or not application_id.strip()
            or len(application_id) > 256
            or any(ord(char) < 32 for char in application_id)
        ):
            raise ValueError("Task postcondition application_id is invalid")
        identity = (condition, application_id)
        if identity in seen:
            raise ValueError("Task postconditions must be unique")
        seen.add(identity)
        canonical_item = {
            "condition": condition,
            "application_id": application_id,
            "verifier_id": TASK_POSTCONDITION_VERIFIER_ID,
            "evidence_source": TASK_POSTCONDITION_EVIDENCE_SOURCE,
        }
        if required_tool is not None:
            canonical_item["required_tool"] = required_tool
        canonical_conditions.append(canonical_item)
    canonical_conditions.sort(key=lambda item: (item["application_id"], item["condition"]))
    # A required AX observation Tool is also an explicit read-only observation
    # scope in manifest v2. Keep completion and observation authorization
    # separate while preserving existing declarations.
    for item in canonical_conditions:
        if (
            item.get("required_tool") == "observe_application"
            and item["application_id"] not in seen_observation_targets
        ):
            seen_observation_targets.add(item["application_id"])
            canonical_observation_targets.append(item["application_id"])
    canonical_observation_targets.sort()
    manifest = {
        "schema_version": TASK_POSTCONDITION_MANIFEST_VERSION,
        "source": "user_declaration_at_backend_task_admission",
        "task_sha256": hashlib.sha256(task.strip().encode("utf-8")).hexdigest(),
        "postconditions": canonical_conditions,
        "observation_targets": canonical_observation_targets,
        "verification_status": "ready" if canonical_conditions else "unverifiable",
    }
    manifest["manifest_sha256"] = sha256_fingerprint(manifest)
    return manifest


def validate_task_postcondition_manifest(manifest: Any, task_sha256: str) -> None:
    if not isinstance(task_sha256, str) or len(task_sha256) != 64 or any(
        char not in "0123456789abcdef" for char in task_sha256
    ):
        raise ValueError("Task digest for postcondition manifest is invalid")
    if not isinstance(manifest, dict):
        raise TypeError("Task postcondition manifest must be a dictionary")
    schema_version = manifest.get("schema_version")
    if type(schema_version) is not int or schema_version not in {
        LEGACY_TASK_POSTCONDITION_MANIFEST_VERSION,
        TASK_POSTCONDITION_MANIFEST_VERSION,
    }:
        raise ValueError("Task postcondition manifest version is unsupported")
    expected_fields = {
        "schema_version", "source", "task_sha256", "postconditions",
        "verification_status", "manifest_sha256",
    }
    if schema_version == TASK_POSTCONDITION_MANIFEST_VERSION:
        expected_fields.add("observation_targets")
    if set(manifest) != expected_fields:
        raise ValueError("Task postcondition manifest fields are invalid")
    conditions = manifest.get("postconditions")
    if not isinstance(conditions, list) or len(conditions) > 8:
        raise ValueError("Task postcondition manifest conditions are invalid")
    canonical: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in conditions:
        if (
            not isinstance(item, dict)
            or not {"condition", "application_id", "verifier_id", "evidence_source"}.issubset(item)
            or set(item) - {
                "condition", "application_id", "verifier_id", "evidence_source",
                "required_tool",
            }
        ):
            raise ValueError("Task postcondition manifest entry is invalid")
        condition, application_id = item["condition"], item["application_id"]
        required_tool = item.get("required_tool")
        if (
            condition not in SUPPORTED_TASK_POSTCONDITIONS
            or not isinstance(application_id, str) or not application_id.strip()
            or len(application_id) > 256 or any(ord(char) < 32 for char in application_id)
            or item["verifier_id"] != TASK_POSTCONDITION_VERIFIER_ID
            or item["evidence_source"] != TASK_POSTCONDITION_EVIDENCE_SOURCE
            or (
                required_tool is not None
                and (
                    required_tool != "observe_application"
                    or condition != "application_focused"
                )
            )
        ):
            raise ValueError("Task postcondition manifest contains an unsupported condition")
        if (condition, application_id) in seen:
            raise ValueError("Task postcondition manifest contains duplicate conditions")
        seen.add((condition, application_id))
        canonical_item = {
            "condition": condition,
            "application_id": application_id,
            "verifier_id": TASK_POSTCONDITION_VERIFIER_ID,
            "evidence_source": TASK_POSTCONDITION_EVIDENCE_SOURCE,
        }
        if required_tool is not None:
            canonical_item["required_tool"] = required_tool
        canonical.append(canonical_item)
    canonical.sort(key=lambda item: (item["application_id"], item["condition"]))
    expected = {
        "schema_version": schema_version,
        "source": "user_declaration_at_backend_task_admission",
        "task_sha256": task_sha256,
        "postconditions": canonical,
        "verification_status": "ready" if canonical else "unverifiable",
    }
    if schema_version == TASK_POSTCONDITION_MANIFEST_VERSION:
        observation_targets = manifest.get("observation_targets")
        if type(observation_targets) is not list or len(observation_targets) > 8:
            raise ValueError("Task observation targets are invalid")
        canonical_targets: list[str] = []
        seen_targets: set[str] = set()
        for application_id in observation_targets:
            if (
                type(application_id) is not str
                or not application_id.strip()
                or application_id != application_id.strip()
                or len(application_id) > 256
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in application_id)
                or application_id in seen_targets
            ):
                raise ValueError("Task observation targets are invalid")
            seen_targets.add(application_id)
            canonical_targets.append(application_id)
        if canonical_targets != sorted(canonical_targets):
            raise ValueError("Task observation targets are not canonical")
        expected["observation_targets"] = canonical_targets
    expected["manifest_sha256"] = sha256_fingerprint(expected)
    if manifest != expected:
        raise ValueError("Task postcondition manifest digest or canonical form is invalid")


def create_session_snapshot(
    *,
    session_id: str,
    request_id: str,
    conversation_id: str,
    provider_id: str,
    model_id: str,
    provider_fingerprint: str,
    policy_fingerprint: str,
    created_at: datetime,
    deadline_at: datetime,
    workspace_id: str | None = None,
    task_postcondition_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not isinstance(session_id, str) or len(session_id) != 32 or any(c not in "0123456789abcdef" for c in session_id):
        raise ValueError("session_id must be a 32-character lowercase opaque id")
    for field, value, maximum in (
        ("request_id", request_id, 256),
        ("conversation_id", conversation_id, 128),
        ("provider_id", provider_id, 256),
        ("model_id", model_id, 256),
    ):
        if (
            not isinstance(value, str) or not value.strip() or len(value) > maximum
            or any(ord(char) < 32 for char in value)
        ):
            raise ValueError(f"{field} is invalid")
    for field, value in (
        ("provider_fingerprint", provider_fingerprint),
        ("policy_fingerprint", policy_fingerprint),
    ):
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError(f"{field} must be a lowercase SHA-256 fingerprint")
    if workspace_id is not None and (
        not isinstance(workspace_id, str)
        or not workspace_id.strip()
        or len(workspace_id) > 256
        or any(ord(char) < 32 for char in workspace_id)
    ):
        raise ValueError("workspace_id is invalid")

    if task_postcondition_manifest is None:
        task_postcondition_manifest = build_task_postcondition_manifest("unprovided task")
    validate_task_postcondition_manifest(
        task_postcondition_manifest,
        task_postcondition_manifest.get("task_sha256")
        if isinstance(task_postcondition_manifest, dict) else None,
    )

    created = parse_utc(utc_stamp(created_at), "created_at")
    deadline = parse_utc(utc_stamp(deadline_at), "deadline_at")
    if deadline <= created or deadline - created > timedelta(seconds=SESSION_MAX_LIFETIME_SECONDS):
        raise ValueError("Session deadline is outside the bounded lifetime")

    return {
        "schema_version": SESSION_SCHEMA_VERSION,
        "session_id": session_id,
        "request_id": request_id,
        "conversation_id": conversation_id,
        "provider_id": provider_id,
        "model_id": model_id,
        "provider_fingerprint": provider_fingerprint,
        "workspace_id": workspace_id,
        "task_postcondition_manifest": task_postcondition_manifest,
        "policy_fingerprint": policy_fingerprint,
        "created_at": utc_stamp(created),
        "deadline_at": utc_stamp(deadline),
        "revision": 0,
        "iteration_number": 0,
        "active_iteration_id": None,
        "active_provider_interaction_id": None,
        "active_tool_call_id": None,
        "active_operation_id": None,
        "tool_calls_used": 0,
        "operations_used": 0,
        "resource_budget": dict(SESSION_RESOURCE_BUDGET),
        "status": SessionStatus.CREATED.value,
        "cancellation_state": "not_cancelled",
        "updated_at": utc_stamp(created),
    }


def validate_session_snapshot(record: Any) -> None:
    required = {
        "schema_version", "session_id", "request_id", "conversation_id",
        "provider_id", "model_id", "provider_fingerprint", "workspace_id",
        "policy_fingerprint", "created_at", "deadline_at", "revision",
        "iteration_number", "active_iteration_id", "active_tool_call_id",
        "active_operation_id", "tool_calls_used", "operations_used",
        "resource_budget", "status", "cancellation_state", "updated_at",
    }
    if (
        not isinstance(record, dict)
        or not required.issubset(record)
        or not (set(record) - required).issubset({
            "task_postcondition_manifest", "active_provider_interaction_id",
        })
    ):
        raise ValueError("Session snapshot fields are invalid")
    if type(record.get("schema_version")) is not int or record.get("schema_version") != SESSION_SCHEMA_VERSION:
        raise ValueError("Unsupported Session schema version")
    expected = create_session_snapshot(
        session_id=record["session_id"],
        request_id=record["request_id"],
        conversation_id=record["conversation_id"],
        provider_id=record["provider_id"],
        model_id=record["model_id"],
        provider_fingerprint=record["provider_fingerprint"],
        policy_fingerprint=record["policy_fingerprint"],
        created_at=parse_utc(record["created_at"], "created_at"),
        deadline_at=parse_utc(record["deadline_at"], "deadline_at"),
        workspace_id=record["workspace_id"],
        task_postcondition_manifest=record.get("task_postcondition_manifest"),
    )
    if "task_postcondition_manifest" in record:
        validate_task_postcondition_manifest(
            record["task_postcondition_manifest"],
            record["task_postcondition_manifest"].get("task_sha256")
            if isinstance(record["task_postcondition_manifest"], dict) else None,
        )
    for key in ("revision", "iteration_number", "tool_calls_used", "operations_used"):
        if type(record.get(key)) is not int or record[key] < 0:
            raise ValueError(f"Session {key} is invalid")
    if record["revision"] < 0:
        raise ValueError("Session revision cannot be negative")
    for key in (
        "active_iteration_id", "active_tool_call_id", "active_operation_id",
        "active_provider_interaction_id",
    ):
        value = record.get(key)
        if value is not None and (
            not isinstance(value, str) or len(value) != 32
            or any(char not in "0123456789abcdef" for char in value)
        ):
            raise ValueError(f"Session {key} is invalid")
    if record["active_tool_call_id"] is not None and record["active_iteration_id"] is None:
        raise ValueError("An active Tool Call requires an active iteration")
    if (
        record.get("active_provider_interaction_id") is not None
        and record["active_iteration_id"] is None
    ):
        raise ValueError("An active Provider interaction requires an active iteration")
    if (
        "active_provider_interaction_id" in record
        and record["active_tool_call_id"] is not None
        and record.get("active_provider_interaction_id") is None
    ):
        raise ValueError("A current-schema Tool Call requires an active Provider interaction")
    if record["status"] in {"waiting_approval", "executing", "reconciliation_required"} and record["active_operation_id"] is None:
        raise ValueError("Session state requires an active Operation")
    if record["status"] in {"executing", "reconciliation_required"} and record["active_operation_id"] is None:
        raise ValueError("Executing or reconciling Session requires an active Operation")
    if record["status"] == "waiting_approval" and record["active_tool_call_id"] is not None:
        raise ValueError("Session cannot await approval with an active Tool Call")
    if record["active_iteration_id"] is not None and record["status"] not in {"active", "waiting_approval"}:
        raise ValueError("Active iteration is inconsistent with Session status")
    if record["status"] in TERMINAL_SESSION_STATUSES and any(
        record.get(key) is not None
        for key in (
            "active_iteration_id", "active_provider_interaction_id",
            "active_tool_call_id", "active_operation_id",
        )
    ):
        raise ValueError("Terminal Session cannot retain active work")
    if record["active_operation_id"] is not None and record["status"] not in {
        "active", "waiting_approval", "executing", "reconciliation_required",
    }:
        raise ValueError("Active Operation is inconsistent with Session status")
    if record.get("resource_budget") != SESSION_RESOURCE_BUDGET:
        raise ValueError("Session resource budget does not match its policy")
    if record["iteration_number"] > SESSION_RESOURCE_BUDGET["max_iterations"]:
        raise ValueError("Session iteration budget is exceeded")
    if record["tool_calls_used"] > SESSION_RESOURCE_BUDGET["max_tool_calls"]:
        raise ValueError("Session Tool Call budget is exceeded")
    if record["operations_used"] > SESSION_RESOURCE_BUDGET["max_operations"]:
        raise ValueError("Session Operation budget is exceeded")
    if record.get("status") not in {status.value for status in SessionStatus}:
        raise ValueError("Session status is invalid")
    if record.get("cancellation_state") not in {"not_cancelled", "cancel_requested", "cancelled"}:
        raise ValueError("Session cancellation state is invalid")
    parse_utc(record["updated_at"], "updated_at")
    for key in (
        "session_id", "request_id", "conversation_id", "provider_id", "model_id",
        "provider_fingerprint", "policy_fingerprint", "created_at", "deadline_at",
    ):
        if record.get(key) != expected[key]:
            raise ValueError(f"Session immutable field {key} is invalid")


def apply_session_event(
    snapshot: dict[str, Any],
    *,
    event_type: str,
    payload: dict[str, Any],
    occurred_at: datetime,
    increment_iteration: bool = False,
    next_status: str | None = None,
    completion_attestation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    validate_session_snapshot(snapshot)
    if not isinstance(event_type, str) or event_type not in SESSION_EVENT_TYPES:
        raise ValueError("Unsupported Session event type")
    if not isinstance(payload, dict):
        raise TypeError("Session event payload must be an object")
    canonical_json(payload)
    current = snapshot["status"]
    event_source_statuses = {
        "SessionActivated": {"created", "feedback"},
        "IterationStarted": {"active"},
        "IterationCompleted": {"active", "waiting_approval"},
        "ProviderInteractionStarted": {"active"},
        "ProviderInteractionCompleted": {"active", "waiting_approval"},
        "MediatorInvocationStarted": {"active"},
        "PrimaryToolResultContinuationStarted": {"active"},
        "ToolCallAdmitted": {"active"},
        "ToolCallCompleted": {"active"},
        "ToolCallRejected": {"active"},
        "OperationProposed": {"active"},
        "ApprovalDecided": {"waiting_approval"},
        "OperationExecuting": {"active"},
        "OperationVerified": {"executing"},
        "EvidenceAttached": {"active", "feedback"},
        "ReconciliationRequired": {"executing", "feedback"},
        "Reconciled": {"reconciliation_required"},
        "SessionCancellationRequested": {
            "created", "active", "waiting_approval", "executing", "feedback",
            "reconciliation_required",
        },
    }
    allowed_sources = event_source_statuses.get(event_type)
    if allowed_sources is not None and current not in allowed_sources:
        raise SessionConflict(f"Event {event_type} is not valid while Session is {current}")
    def require_opaque_payload_id(field: str) -> str:
        value = payload.get(field)
        if (
            not isinstance(value, str) or len(value) != 32
            or any(char not in "0123456789abcdef" for char in value)
        ):
            raise ValueError(f"{event_type} requires a valid {field}")
        return value

    if event_type == "IterationStarted":
        if snapshot["active_iteration_id"] is not None:
            raise SessionConflict("A Session iteration is already active")
        require_opaque_payload_id("iteration_id")
    elif event_type == "IterationCompleted":
        if snapshot["active_iteration_id"] != require_opaque_payload_id("iteration_id"):
            raise SessionConflict("Iteration completion does not match the active iteration")
    elif event_type == "ProviderInteractionStarted":
        if snapshot["active_iteration_id"] != require_opaque_payload_id("iteration_id"):
            raise SessionConflict("Provider interaction does not match the active iteration")
        if snapshot.get("active_provider_interaction_id") is not None:
            raise SessionConflict("A Provider interaction is already active")
        if snapshot["active_tool_call_id"] is not None:
            raise SessionConflict("Provider interaction cannot start while a Tool Call is active")
        require_opaque_payload_id("provider_interaction_id")
    elif event_type == "ProviderInteractionCompleted":
        if snapshot["active_iteration_id"] != require_opaque_payload_id("iteration_id"):
            raise SessionConflict("Provider interaction completion does not match the active iteration")
        if snapshot.get("active_provider_interaction_id") != require_opaque_payload_id("provider_interaction_id"):
            raise SessionConflict("Provider interaction completion does not match the active interaction")
        if snapshot["active_tool_call_id"] is not None:
            raise SessionConflict("Provider interaction cannot complete while a Tool Call is active")
    elif event_type == "MediatorInvocationStarted":
        if set(payload) != {
            "iteration_id", "provider_interaction_id", "mediator_provider_id",
            "mediator_model_id", "mediator_provider_fingerprint",
            "mediator_config_revision", "task_projection_sha256",
        }:
            raise ValueError("Mediator invocation event fields are invalid")
        if (
            snapshot["active_iteration_id"] != require_opaque_payload_id("iteration_id")
            or snapshot.get("active_provider_interaction_id")
            != require_opaque_payload_id("provider_interaction_id")
            or snapshot.get("active_tool_call_id") is not None
        ):
            raise SessionConflict("Mediator invocation does not match the active Provider interaction")
        for field in ("mediator_provider_id", "mediator_model_id", "mediator_config_revision"):
            value = payload.get(field)
            if (
                not isinstance(value, str) or not value or value != value.strip()
                or len(value) > 256 or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
            ):
                raise ValueError(f"Mediator invocation requires a valid {field}")
        for field in ("mediator_provider_fingerprint", "task_projection_sha256"):
            value = payload.get(field)
            if (
                not isinstance(value, str) or len(value) != 64
                or any(char not in "0123456789abcdef" for char in value)
            ):
                raise ValueError(f"Mediator invocation requires a valid {field}")
        if (
            payload["mediator_provider_id"] == snapshot["provider_id"]
            or (
                payload["mediator_model_id"] == snapshot["model_id"]
                and payload["mediator_provider_fingerprint"] == snapshot["provider_fingerprint"]
            )
        ):
            raise ValueError("Mediator invocation identity must be separate from the primary Session")
    elif event_type == "PrimaryToolResultContinuationStarted":
        expected_fields = {
            "request_id", "session_id", "iteration_id",
            "provider_interaction_id", "tool_call_id", "tool_result_sha256",
            "primary_provider_id", "primary_model_id",
            "primary_provider_fingerprint",
        }
        if set(payload) != expected_fields:
            raise ValueError("Primary Tool Result continuation event fields are invalid")
        if (
            payload.get("request_id") != snapshot["request_id"]
            or payload.get("session_id") != snapshot["session_id"]
            or snapshot["active_iteration_id"] != require_opaque_payload_id("iteration_id")
            or snapshot.get("active_provider_interaction_id")
            != require_opaque_payload_id("provider_interaction_id")
            or snapshot.get("active_tool_call_id") is not None
            or snapshot.get("status") != "active"
            or snapshot.get("cancellation_state") != "not_cancelled"
        ):
            raise SessionConflict(
                "Primary Tool Result continuation is not bound to the active Session interaction"
            )
        require_opaque_payload_id("tool_call_id")
        for field, session_field in (
            ("primary_provider_id", "provider_id"),
            ("primary_model_id", "model_id"),
            ("primary_provider_fingerprint", "provider_fingerprint"),
        ):
            if payload.get(field) != snapshot.get(session_field):
                raise ValueError("Primary Tool Result continuation identity does not match Session")
        for field in ("primary_provider_id", "primary_model_id"):
            value = payload.get(field)
            if (
                not isinstance(value, str) or not value or value != value.strip()
                or len(value) > 256
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
            ):
                raise ValueError(f"Primary Tool Result continuation requires a valid {field}")
        for field in ("tool_result_sha256", "primary_provider_fingerprint"):
            value = payload.get(field)
            if (
                not isinstance(value, str) or len(value) != 64
                or any(char not in "0123456789abcdef" for char in value)
            ):
                raise ValueError(f"Primary Tool Result continuation requires a valid {field}")
    elif event_type == "ToolCallAdmitted":
        if snapshot["active_tool_call_id"] is not None:
            raise SessionConflict("A Tool Call requires an empty Tool Call slot")
        if "active_provider_interaction_id" in snapshot:
            if snapshot["active_iteration_id"] != require_opaque_payload_id("iteration_id"):
                raise SessionConflict("Tool Call does not match the active iteration")
            if snapshot.get("active_provider_interaction_id") != require_opaque_payload_id("provider_interaction_id"):
                raise SessionConflict("Tool Call does not match the active Provider interaction")
        require_opaque_payload_id("tool_call_id")
    elif event_type in {"ToolCallCompleted", "ToolCallRejected"}:
        if snapshot["active_tool_call_id"] != require_opaque_payload_id("tool_call_id"):
            raise SessionConflict("Tool Call result does not match the active Tool Call")
        if "active_provider_interaction_id" in snapshot:
            if snapshot["active_iteration_id"] != require_opaque_payload_id("iteration_id"):
                raise SessionConflict("Tool Call result does not match the active iteration")
            if snapshot.get("active_provider_interaction_id") != require_opaque_payload_id("provider_interaction_id"):
                raise SessionConflict("Tool Call result does not match the active Provider interaction")
    elif event_type == "OperationProposed":
        if snapshot["active_iteration_id"] is None or snapshot["active_operation_id"] is not None:
            raise SessionConflict("Operation proposal requires an active iteration and an empty Operation slot")
        require_opaque_payload_id("operation_id")
    elif event_type in {
        "ApprovalDecided",
        "OperationExecuting",
        "OperationVerified",
        "Reconciled",
        "ReconciliationRequired",
    } and snapshot["active_operation_id"] != require_opaque_payload_id("operation_id"):
        raise SessionConflict("Operation event does not match the active Operation")
    if (
        event_type == "ApprovalDecided"
        and payload.get("decision") == "rejected"
        and "feedback" in payload
    ):
        try:
            validate_approval_rejection_feedback(
                payload["feedback"],
                session=snapshot,
                operation_id=require_opaque_payload_id("operation_id"),
                operation_digest=payload.get("operation_digest"),
            )
        except (TypeError, ValueError) as exc:
            raise SessionConflict("Approval rejection feedback payload is invalid") from exc
    if event_type in {"OperationVerified", "Reconciled"} and "feedback" in payload:
        try:
            validate_operation_feedback(
                payload["feedback"],
                session=snapshot,
                operation_id=require_opaque_payload_id("operation_id"),
                operation_status=payload.get("operation_status"),
            )
        except ValueError as exc:
            raise SessionConflict("Operation feedback payload is invalid") from exc
    if event_type == "SessionCompleted" and any(
        snapshot.get(key) is not None
        for key in (
            "active_iteration_id", "active_provider_interaction_id",
            "active_tool_call_id", "active_operation_id",
        )
    ):
        raise SessionConflict("Session cannot complete while work remains active")
    if (
        event_type in {"SessionCancelled", "SessionFailed", "SessionRejected", "SessionExpired"}
        and snapshot["active_operation_id"] is not None
        and current in {"executing", "reconciliation_required"}
    ):
        raise SessionConflict("Active Operation outcome must be reconciled before Session termination")
    target = next_status if next_status is not None else _EVENT_STATUS.get(event_type)
    if target is not None and target not in {status.value for status in SessionStatus}:
        raise ValueError("Unknown target Session status")
    if target is not None and target != current and target not in ALLOWED_SESSION_TRANSITIONS[current]:
        raise SessionConflict(f"Invalid Session transition: {current} -> {target}")
    if target is None and event_type == "IterationStarted":
        if current != SessionStatus.ACTIVE.value:
            raise SessionConflict("Iterations can start only while Session is active")
        if snapshot["iteration_number"] >= snapshot["resource_budget"]["max_iterations"]:
            raise SessionConflict("Session iteration budget is exhausted")
    elif increment_iteration:
        raise SessionConflict("Only IterationStarted can increment the iteration number")
    if event_type == "ApprovalDecided" and payload.get("decision") not in {"approved", "rejected"}:
        raise ValueError("ApprovalDecided requires an approved or rejected decision")
    if event_type == "SessionCancellationRequested" and current in TERMINAL_SESSION_STATUSES:
        raise SessionConflict("Terminal Session cannot request cancellation")
    if event_type == "SessionCompleted":
        manifest = snapshot.get("task_postcondition_manifest")
        if not isinstance(manifest, dict) or not isinstance(completion_attestation, dict):
            raise SessionConflict(
                "SessionCompleted requires a persisted Backend Task completion attestation"
            )
        expected_binding = (
            snapshot["request_id"], snapshot["session_id"], snapshot["conversation_id"],
            manifest.get("task_sha256"), manifest.get("manifest_sha256"),
        )
        actual_binding = (
            completion_attestation.get("request_id"),
            completion_attestation.get("session_id"),
            completion_attestation.get("conversation_id"),
            completion_attestation.get("task_sha256"),
            completion_attestation.get("manifest_sha256"),
        )
        expected_conditions = {
            (item["condition"], item["application_id"])
            for item in manifest.get("postconditions", [])
        }
        attested_conditions = {
            (item.get("condition"), item.get("application_id"))
            for item in completion_attestation.get("postconditions", [])
            if isinstance(item, dict)
        }
        if (
            actual_binding != expected_binding
            or completion_attestation.get("session_revision") != snapshot["revision"]
            or completion_attestation.get("verifier_id") != "macos.operation_state.v1"
            or completion_attestation.get("evidence_source") != "macos.accessibility"
            or completion_attestation.get("attestation_sha256") != payload.get("attestation_sha256")
            or payload.get("attestation_id") != payload.get("attestation_sha256")
            or payload.get("manifest_sha256") != manifest.get("manifest_sha256")
            or not expected_conditions
            or attested_conditions != expected_conditions
            or len(attested_conditions) != len(completion_attestation.get("postconditions", []))
        ):
            raise SessionConflict("Task completion attestation binding or Manifest coverage is invalid")

    updated = dict(snapshot)
    updated["resource_budget"] = dict(snapshot["resource_budget"])
    updated["revision"] = snapshot["revision"] + 1
    updated["updated_at"] = utc_stamp(occurred_at)
    if target is not None:
        updated["status"] = target
    if event_type == "IterationStarted":
        updated["active_iteration_id"] = payload["iteration_id"]
    if event_type == "ProviderInteractionStarted":
        updated["active_provider_interaction_id"] = payload["provider_interaction_id"]
    if event_type == "ProviderInteractionCompleted":
        updated["active_provider_interaction_id"] = None
    if event_type == "IterationCompleted":
        if snapshot.get("active_provider_interaction_id") is not None or snapshot["active_tool_call_id"] is not None:
            raise SessionConflict("Iteration cannot complete while Provider interaction or Tool Call remains active")
        updated["active_iteration_id"] = None
    if event_type == "ToolCallAdmitted":
        updated["active_tool_call_id"] = payload["tool_call_id"]
    if event_type in {"ToolCallCompleted", "ToolCallRejected"}:
        updated["active_tool_call_id"] = None
    if event_type == "OperationProposed":
        updated["active_operation_id"] = payload["operation_id"]
    if event_type == "ApprovalDecided" and payload["decision"] == "rejected":
        updated["active_operation_id"] = None
    if event_type in {"OperationVerified", "Reconciled"}:
        updated["active_operation_id"] = None
    if event_type in {"SessionCancelled", "SessionFailed", "SessionRejected", "SessionExpired"}:
        updated["active_iteration_id"] = None
        if "active_provider_interaction_id" in updated:
            updated["active_provider_interaction_id"] = None
        updated["active_tool_call_id"] = None
        updated["active_operation_id"] = None
    if event_type == "SessionCancellationRequested":
        updated["cancellation_state"] = "cancel_requested"
    if event_type == "SessionCancelled":
        updated["cancellation_state"] = "cancelled"
    if increment_iteration or event_type == "IterationStarted":
        updated["iteration_number"] += 1
    if event_type == "ToolCallAdmitted":
        if snapshot["tool_calls_used"] >= snapshot["resource_budget"]["max_tool_calls"]:
            raise SessionConflict("Session Tool Call budget is exhausted")
        updated["tool_calls_used"] += 1
    if event_type == "OperationProposed":
        if snapshot["operations_used"] >= snapshot["resource_budget"]["max_operations"]:
            raise SessionConflict("Session Operation budget is exhausted")
        updated["operations_used"] += 1
    validate_session_snapshot(updated)
    return updated


def new_session_id() -> str:
    return uuid.uuid4().hex
