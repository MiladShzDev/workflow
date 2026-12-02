"""Trusted Operation-level terminal verification and durable finalization.

Action receipts are revalidated as durable evidence, then an independent
read-only Operation verifier checks the complete canonical success-condition
set. No Provider-supplied attestation or evidence reference is accepted.
"""
from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from types import MappingProxyType
from typing import Any, Protocol

from agent.computer_use.approval_store import (
    ApprovalConflict,
    ApprovalNotFound,
    ComputerUseApprovalStore,
)
from agent.computer_use.operation_evidence_store import (
    OperationEvidenceConflict,
    OperationEvidenceNotFound,
    OperationEvidenceStore,
)
from agent.computer_use.operation_feedback import (
    build_operation_feedback,
    validate_operation_feedback,
)
from agent.computer_use.session_domain import SessionConflict, build_policy_fingerprint
from agent.computer_use.session_lifecycle import (
    _has_durable_terminal_operation_event,
    assert_request_session_binding,
    reconcile_terminal_operation_session,
)


OPERATION_TERMINAL_CONDITION_PROPERTIES = MappingProxyType({
    "application_running": "running",
    "application_focused": "frontmost",
})


class OperationTerminalVerificationStatus(str, Enum):
    DISABLED = "disabled"
    BUSY = "busy"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class OperationTerminalVerificationRequest:
    operation_id: str
    expected_operation_digest: str
    request_id: str
    conversation_id: str

    def __post_init__(self) -> None:
        for field, value in (
            ("operation_id", self.operation_id),
            ("expected_operation_digest", self.expected_operation_digest),
            ("request_id", self.request_id),
            ("conversation_id", self.conversation_id),
        ):
            if type(value) is not str or not value or value != value.strip():
                raise ValueError(f"{field} must be an exact non-empty built-in string")


@dataclass(frozen=True, slots=True)
class OperationStateVerificationRequest:
    operation_id: str
    operation_digest: str
    request_id: str
    conversation_id: str
    operation_envelope: dict[str, Any]
    success_conditions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class OperationStateVerificationAttestation:
    operation_id: str
    operation_digest: str
    request_id: str
    conversation_id: str
    verifier_id: str
    source_adapter_id: str
    capability_id: str
    capability_operation: str
    target_kind: str
    target_id: str
    evidence_ref: str
    evidence_sha256: str
    observed_at: str
    completeness: str
    trust_class: str
    success_conditions: tuple[str, ...]
    matched_conditions: tuple[str, ...]
    failed_conditions: tuple[str, ...]

    def __post_init__(self) -> None:
        for field, value, maximum in (
            ("operation_id", self.operation_id, 32),
            ("operation_digest", self.operation_digest, 64),
            ("request_id", self.request_id, 256),
            ("conversation_id", self.conversation_id, 256),
            ("verifier_id", self.verifier_id, 192),
            ("source_adapter_id", self.source_adapter_id, 64),
            ("capability_id", self.capability_id, 64),
            ("capability_operation", self.capability_operation, 64),
            ("target_kind", self.target_kind, 64),
            ("target_id", self.target_id, 256),
            ("evidence_ref", self.evidence_ref, 256),
            ("evidence_sha256", self.evidence_sha256, 64),
        ):
            if not isinstance(value, str) or not value or value != value.strip() or len(value) > maximum:
                raise ValueError(f"{field} is invalid")
        if any(c not in "0123456789abcdef" for c in self.operation_id):
            raise ValueError("operation_id is invalid")
        for value in (self.operation_digest, self.evidence_sha256):
            if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ValueError("SHA-256 digest is invalid")
        if "/" in self.evidence_ref or "\\" in self.evidence_ref:
            raise ValueError("evidence_ref must be opaque")
        if self.completeness != "complete" or self.trust_class != "local_source_untrusted_content":
            raise ValueError("Operation evidence provenance is not trusted")
        for value in (self.success_conditions, self.matched_conditions, self.failed_conditions):
            if not isinstance(value, tuple) or any(not isinstance(item, str) or not item for item in value):
                raise ValueError("Operation condition attestations must be tuples")
            if len(set(value)) != len(value):
                raise ValueError("Operation condition attestations must be unique")
        try:
            observed = datetime.fromisoformat(self.observed_at.replace("Z", "+00:00"))
        except (AttributeError, TypeError, ValueError) as exc:
            raise ValueError("observed_at must be timezone-aware ISO-8601") from exc
        if observed.tzinfo is None or observed.utcoffset() is None:
            raise ValueError("observed_at must be timezone-aware ISO-8601")


class OperationStateVerifier(Protocol):
    def verify_operation_state(
        self, request: OperationStateVerificationRequest
    ) -> OperationStateVerificationAttestation | None: ...


@dataclass(frozen=True, slots=True)
class OperationTerminalVerificationResult:
    operation_id: str
    status: OperationTerminalVerificationStatus
    result_code: str


class OperationTerminalVerificationUseCase:
    """Single-process, fail-closed Operation verifier/finalizer.

    The durable Operation record is moved to VERIFYING before the external
    read-only verifier runs. The final terminal record is atomically replaced
    by ComputerUseApprovalStore. Request scope is released only afterwards.
    """

    def __init__(
        self,
        *,
        approval_store: ComputerUseApprovalStore,
        evidence_store: OperationEvidenceStore,
        verifier: OperationStateVerifier,
        capability_registry: Any,
        request_state_getter,
        conversation_id_for_request,
        request_scope_release,
        request_scope_guard,
        request_reconciliation_guard=None,
        session_store=None,
        clock=None,
    ) -> None:
        if not isinstance(approval_store, ComputerUseApprovalStore):
            raise TypeError("approval_store must be a ComputerUseApprovalStore")
        if not isinstance(evidence_store, OperationEvidenceStore):
            raise TypeError("evidence_store must be an OperationEvidenceStore")
        if not callable(getattr(verifier, "verify_operation_state", None)):
            raise TypeError("verifier must expose verify_operation_state(request)")
        if not callable(getattr(capability_registry, "resolve", None)) or not callable(
            getattr(capability_registry, "read_evidence", None)
        ):
            raise TypeError("trusted capability registry is required")
        if not callable(request_state_getter) or not callable(conversation_id_for_request):
            raise TypeError("trusted request identity resolvers are required")
        if not callable(request_scope_release) or not callable(request_scope_guard):
            raise TypeError("request scope release and active-scope guard callbacks are required")
        if session_store is not None and not callable(request_reconciliation_guard):
            raise TypeError("Session reconciliation requires a cancellation-serialized Request guard")
        self._approval_store = approval_store
        self._evidence_store = evidence_store
        self._verifier = verifier
        self._capability_registry = capability_registry
        self._request_state_getter = request_state_getter
        self._conversation_id_for_request = conversation_id_for_request
        self._request_scope_release = request_scope_release
        if session_store is not None and not all(
            callable(getattr(session_store, name, None))
            for name in ("find_by_request", "record_event", "list_events")
        ):
            raise TypeError("session_store must expose durable Session lookup and event APIs")
        self._request_scope_guard = request_scope_guard
        self._request_reconciliation_guard = request_reconciliation_guard
        self._session_store = session_store
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._lock = threading.Lock()

    def verify_and_finalize(
        self, request: OperationTerminalVerificationRequest
    ) -> OperationTerminalVerificationResult:
        if type(request) is not OperationTerminalVerificationRequest:
            raise TypeError("request must be an exact OperationTerminalVerificationRequest")
        if not self._lock.acquire(blocking=False):
            return self._result(request, OperationTerminalVerificationStatus.BUSY, "terminal_verification_busy")
        try:
            return self._verify_and_finalize(request)
        finally:
            self._lock.release()

    def _verify_and_finalize(
        self, request: OperationTerminalVerificationRequest
    ) -> OperationTerminalVerificationResult:
        try:
            operation = self._approval_store.get_operation(request.operation_id)
        except (TypeError, ValueError, OSError):
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "operation_record_invalid")
        if operation is None:
            return self._result(request, OperationTerminalVerificationStatus.NOT_FOUND, "operation_not_found")
        if type(operation) is not dict:
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "operation_record_invalid")
        operation_digest = operation.get("operation_digest")
        operation_request_id = operation.get("request_id")
        operation_conversation_id = operation.get("conversation_id")
        operation_status = operation.get("status")
        provider_id = operation.get("provider_id")
        model_id = operation.get("model_id")
        recovery_code = operation.get("recovery_code")
        if (
            type(operation_digest) is not str
            or type(operation_request_id) is not str
            or type(operation_conversation_id) is not str
            or type(operation_status) is not str
            or type(provider_id) is not str
            or type(model_id) is not str
            or (recovery_code is not None and type(recovery_code) is not str)
        ):
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "operation_record_invalid")
        if (
            operation_digest != request.expected_operation_digest
            or operation_request_id != request.request_id
            or operation_conversation_id != request.conversation_id
        ):
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "operation_identity_mismatch")
        try:
            if self._conversation_id_for_request(request.request_id) != request.conversation_id:
                return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "request_conversation_mismatch")
        except Exception:
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "request_conversation_unavailable")

        recovery_codes = {
            "operation_terminal_verification_required",
            "terminal_verification_unknown",
        }
        recovery = (
            operation_status in {"unknown", "verifying"}
            and recovery_code in recovery_codes
        )
        terminal = {
            "succeeded": OperationTerminalVerificationStatus.SUCCEEDED,
            "failed": OperationTerminalVerificationStatus.FAILED,
            "unknown": OperationTerminalVerificationStatus.UNKNOWN,
            "cancelled": OperationTerminalVerificationStatus.CONFLICT,
            "expired": OperationTerminalVerificationStatus.CONFLICT,
            "rejected": OperationTerminalVerificationStatus.CONFLICT,
            "needs_reconciliation": OperationTerminalVerificationStatus.UNKNOWN,
        }
        if operation["status"] in terminal and not recovery:
            status = terminal[operation["status"]]
            session_reconciled = self._reconcile_session(request, operation)
            released = self._release_terminal_scope(request, operation)
            if not session_reconciled:
                code = "terminal_operation_session_reconciliation_pending"
            else:
                code = "terminal_operation_replay" if released else "terminal_operation_scope_release_failed"
            return self._result(request, status, code)

        if operation["status"] not in {"executing", "verifying"} and not recovery:
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "operation_not_ready_for_verification")
        try:
            request_state = self._request_state_getter(request.request_id)
        except Exception:
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "request_state_unavailable")
        if type(request_state) is not dict:
            return self._result(request, OperationTerminalVerificationStatus.NOT_FOUND, "request_not_found")
        state_request_id = request_state.get("request_id")
        state_status = request_state.get("status")
        state_provider = request_state.get("provider")
        state_model_id = request_state.get("computer_use_model_id")
        state_operation_id = request_state.get("computer_use_operation_id")
        if (
            type(state_request_id) is not str
            or type(state_status) is not str
            or type(state_provider) is not str
            or type(state_model_id) is not str
            or (state_operation_id is not None and type(state_operation_id) is not str)
        ):
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "request_state_invalid")
        if state_request_id != request.request_id:
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "request_state_identity_mismatch")

        if recovery:
            if self._session_store is None:
                return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "durable_session_recovery_unavailable")
            try:
                session = self._session_store.find_by_request(request.request_id)
            except Exception:
                return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "durable_session_lookup_failed")
            if type(session) is not dict:
                return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "durable_session_operation_binding_mismatch")
            session_fields = (
                session.get("request_id"),
                session.get("policy_fingerprint"),
                session.get("active_operation_id"),
                session.get("status"),
                session.get("conversation_id"),
                session.get("provider_id"),
                session.get("model_id"),
            )
            if any(type(value) is not str for value in session_fields):
                return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "durable_session_operation_binding_mismatch")
            terminal_request = state_status in {
                "completed", "failed", "cancelled", "intelligence_proposed",
                "planning_review_required", "clarify", "rejected",
            }
            try:
                assert_request_session_binding(request_state, session)
            except SessionConflict:
                return self._result(
                    request,
                    OperationTerminalVerificationStatus.CONFLICT,
                    "durable_session_operation_binding_mismatch",
                )
            if (
                request_state.get("request_id") != request.request_id
                or request_state.get("computer_use_enabled") is not True
                or request_state.get("provider") != operation.get("provider_id")
                or request_state.get("computer_use_model_id") != operation.get("model_id")
                or session.get("request_id") != request.request_id
                or session.get("policy_fingerprint") != build_policy_fingerprint()
                or session.get("active_operation_id") != request.operation_id
                or session.get("status") not in {"executing", "reconciliation_required"}
                or session.get("conversation_id") != request.conversation_id
                or session.get("provider_id") != operation.get("provider_id")
                or session.get("model_id") != operation.get("model_id")
                or request_state.get("computer_use_operation_id") not in {
                    None, request.operation_id,
                }
                or (
                    not terminal_request
                    and request_state.get("status") != "awaiting_computer_use"
                )
            ):
                return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "durable_session_operation_binding_mismatch")
        elif (
            request_state.get("status") != "awaiting_computer_use"
            or request_state.get("computer_use_enabled") is not True
            or request_state.get("computer_use_operation_id") != request.operation_id
            or request_state.get("provider") != operation.get("provider_id")
            or request_state.get("computer_use_model_id") != operation.get("model_id")
        ):
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "exact_request_operation_scope_missing")

        ledger = operation.get("action_ledger")
        if type(ledger) is not list or not ledger:
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "operation_has_no_admitted_actions")
        if any(type(entry) is not dict for entry in ledger):
            return self._mark_unknown(request, "action_outcome_or_ledger_not_verifiable")
        entry_statuses = [entry.get("status") for entry in ledger]
        if any(type(value) is not str for value in entry_statuses):
            return self._mark_unknown(request, "action_outcome_or_ledger_not_verifiable")
        if any(value == "admitted" for value in entry_statuses):
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "operation_actions_still_in_flight")
        if any(
            entry_statuses[index] != "succeeded"
            or type(ledger[index].get("outcome_verified")) is not bool
            or ledger[index].get("outcome_verified") is not True
            for index in range(len(ledger))
        ):
            return self._mark_unknown(request, "action_outcome_or_ledger_not_verifiable")

        try:
            for entry in ledger:
                evidence_id = entry.get("evidence_id")
                action_id = entry.get("action_id")
                action_digest = entry.get("action_digest")
                action_type = entry.get("action_type")
                parameters = entry.get("parameters")
                postconditions = entry.get("postconditions")
                if (
                    type(evidence_id) is not str
                    or type(action_id) is not str
                    or type(action_digest) is not str
                    or type(action_type) is not str
                    or type(parameters) is not dict
                    or type(postconditions) is not list
                    or any(type(value) is not str for value in postconditions)
                ):
                    raise OperationEvidenceConflict("verified Action proof fields are invalid")
                metadata = self._evidence_store.get_metadata(
                    operation_id=request.operation_id, evidence_id=evidence_id
                )
                application = parameters.get("application")
                expected_action = {
                    "LAUNCH_APPLICATION": "launch_application",
                    "FOCUS_APPLICATION": "focus_application",
                }.get(action_type)
                if type(application) is not str or not application:
                    raise OperationEvidenceConflict("Action application target is invalid")
                expected_target_id = application
                parameters_digest = hashlib.sha256(json.dumps(
                    parameters, ensure_ascii=False, sort_keys=True,
                    separators=(",", ":"), allow_nan=False,
                ).encode("utf-8")).hexdigest()
                if type(metadata) is not dict:
                    raise OperationEvidenceConflict("Action evidence metadata is invalid")
                metadata_string_fields = (
                    metadata.get("scope"),
                    metadata.get("operation_digest"),
                    metadata.get("request_id"),
                    metadata.get("conversation_id"),
                    metadata.get("action_id"),
                    metadata.get("action_digest"),
                    metadata.get("action"),
                    metadata.get("parameters_sha256"),
                    metadata.get("target_kind"),
                    metadata.get("target_id"),
                    metadata.get("capability_id"),
                    metadata.get("capability_operation"),
                    metadata.get("source_adapter_id"),
                    metadata.get("postcondition_id"),
                    metadata.get("completeness"),
                    metadata.get("trust_class"),
                )
                if (
                    any(type(value) is not str for value in metadata_string_fields)
                    or type(metadata.get("postcondition_matched")) is not bool
                    or metadata.get("scope") != "action"
                    or metadata.get("operation_digest") != request.expected_operation_digest
                    or metadata.get("request_id") != request.request_id
                    or metadata.get("conversation_id") != request.conversation_id
                    or metadata.get("action_id") != action_id
                    or metadata.get("action_digest") != action_digest
                    or metadata.get("action") != expected_action
                    or metadata.get("parameters_sha256") != parameters_digest
                    or metadata.get("target_kind") != "application"
                    or metadata.get("target_id") != expected_target_id
                    or metadata.get("capability_id") != "ui.accessibility"
                    or metadata.get("capability_operation") != "verify_application_state"
                    or metadata.get("source_adapter_id") != "macos.accessibility"
                    or metadata.get("postcondition_id") not in postconditions
                    or metadata.get("postcondition_matched") is not True
                    or metadata.get("completeness") != "complete"
                    or metadata.get("trust_class") != "local_source_untrusted_content"
                ):
                    raise OperationEvidenceConflict("Action evidence binding is invalid")
                content = self._evidence_store.read_action_evidence(
                    operation_id=request.operation_id,
                    evidence_id=evidence_id,
                    operation_digest=request.expected_operation_digest,
                    request_id=request.request_id,
                    conversation_id=request.conversation_id,
                    action_id=action_id,
                    action_digest=action_digest,
                )
                if not isinstance(content, bytes) or not content:
                    raise OperationEvidenceConflict("Action evidence bytes are unavailable")
        except (OperationEvidenceConflict, OperationEvidenceNotFound, OSError, ValueError, TypeError, KeyError):
            return self._mark_unknown(request, "durable_action_evidence_unavailable_or_invalid")

        try:
            if recovery:
                claimed = True
                operation = self._approval_store.begin_operation_verification(
                    request.operation_id,
                    expected_digest=request.expected_operation_digest,
                    request_id=request.request_id,
                    conversation_id=request.conversation_id,
                )
            else:
                claimed, operation = self._request_scope_guard(
                    request.request_id,
                    request.operation_id,
                    lambda: self._approval_store.begin_operation_verification(
                        request.operation_id,
                        expected_digest=request.expected_operation_digest,
                        request_id=request.request_id,
                        conversation_id=request.conversation_id,
                    ),
                )
            if not claimed:
                return self._mark_unknown(request, "operation_scope_cancelled_before_terminal_verification")
        except (ApprovalConflict, ApprovalNotFound, OSError, TypeError, ValueError):
            latest = self._approval_store.get_operation(request.operation_id)
            if type(latest) is dict:
                latest_status = latest.get("status")
                if type(latest_status) is str and latest_status in {"failed", "unknown", "expired", "cancelled"}:
                    status = terminal.get(latest_status, OperationTerminalVerificationStatus.CONFLICT)
                    released = self._release_terminal_scope(request, latest)
                    return self._result(request, status, "operation_terminal_during_verification" if released else "operation_scope_release_failed")
            return self._result(request, OperationTerminalVerificationStatus.CONFLICT, "operation_verification_claim_rejected")

        if type(operation) is not dict:
            return self._mark_unknown(request, "operation_verification_claim_result_invalid")
        envelope = operation.get("envelope")
        if type(envelope) is not dict:
            return self._mark_unknown(request, "operation_verification_claim_result_invalid")
        intent = envelope.get("intent")
        if type(intent) is not dict:
            return self._mark_unknown(request, "operation_verification_claim_result_invalid")
        success_conditions = intent.get("success_conditions")
        if (
            type(success_conditions) is not list
            or not success_conditions
            or any(type(value) is not str or not value for value in success_conditions)
        ):
            return self._mark_unknown(request, "operation_verification_claim_result_invalid")
        conditions = tuple(success_conditions)
        verification_request = OperationStateVerificationRequest(
            operation_id=request.operation_id,
            operation_digest=request.expected_operation_digest,
            request_id=request.request_id,
            conversation_id=request.conversation_id,
            operation_envelope=envelope,
            success_conditions=conditions,
        )
        try:
            attestation = self._verifier.verify_operation_state(verification_request)
        except Exception:
            attestation = None
        if not isinstance(attestation, OperationStateVerificationAttestation):
            return self._mark_unknown(request, "operation_verifier_unavailable_or_invalid")

        try:
            self._validate_attestation(request, operation, conditions, attestation)
            registration = self._capability_registry.resolve(
                attestation.capability_id,
                operation=attestation.capability_operation,
                target_kind=attestation.target_kind,
                read_only=True,
            )
            if registration is None or registration.adapter_id != attestation.source_adapter_id:
                raise ValueError("Operation verifier capability is not trusted")
            evidence_content = self._capability_registry.read_evidence(
                request_id=request.request_id,
                content_ref=attestation.evidence_ref,
            )
            if (
                not isinstance(evidence_content, bytes)
                or not evidence_content
                or hashlib.sha256(evidence_content).hexdigest() != attestation.evidence_sha256
            ):
                raise ValueError("Operation verifier evidence is unavailable or changed")
            observed_at = datetime.fromisoformat(attestation.observed_at.replace("Z", "+00:00"))
            now = self._clock()
            if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
                raise ValueError("verification clock must be timezone-aware")
            if observed_at > now + timedelta(seconds=2) or now - observed_at > timedelta(seconds=30):
                raise ValueError("Operation evidence is stale or from the future")
            durable = self._evidence_store.store_operation_evidence(
                operation_id=request.operation_id,
                operation_digest=request.expected_operation_digest,
                request_id=request.request_id,
                conversation_id=request.conversation_id,
                verifier_id=attestation.verifier_id,
                source_adapter_id=attestation.source_adapter_id,
                capability_id=attestation.capability_id,
                capability_operation=attestation.capability_operation,
                target_kind=attestation.target_kind,
                target_id=attestation.target_id,
                source_evidence_ref=attestation.evidence_ref,
                observed_at=attestation.observed_at,
                completeness=attestation.completeness,
                trust_class=attestation.trust_class,
                content_type="application/json",
                success_conditions=list(conditions),
                content=evidence_content,
            )
        except Exception:
            return self._mark_unknown(request, "operation_evidence_invalid_or_persistence_failed")

        if attestation.failed_conditions:
            try:
                if recovery:
                    guarded = True
                    self._approval_store.finish_operation_verification(
                        request.operation_id,
                        expected_digest=request.expected_operation_digest,
                        request_id=request.request_id,
                        conversation_id=request.conversation_id,
                        outcome="failed",
                        evidence_ref=durable["evidence_id"],
                        failed_conditions=list(attestation.failed_conditions),
                    )
                else:
                    guarded, _ = self._request_scope_guard(
                        request.request_id,
                        request.operation_id,
                        lambda: self._approval_store.finish_operation_verification(
                            request.operation_id,
                            expected_digest=request.expected_operation_digest,
                            request_id=request.request_id,
                            conversation_id=request.conversation_id,
                            outcome="failed",
                            evidence_ref=durable["evidence_id"],
                            failed_conditions=list(attestation.failed_conditions),
                        ),
                    )
                if not guarded:
                    return self._mark_unknown(request, "request_cancelled_before_operation_failure_commit")
            except (ApprovalConflict, ApprovalNotFound, OSError, TypeError, ValueError):
                return self._result(request, OperationTerminalVerificationStatus.UNKNOWN, "operation_failure_persistence_uncertain")
            finalized = self._approval_store.get_operation(request.operation_id)
            session_reconciled = self._reconcile_session(request, finalized)
            released = self._release_terminal_scope(request, finalized)
            code = "operation_success_condition_not_met" if released else "operation_scope_release_failed"
            if not session_reconciled:
                code = "operation_terminal_session_reconciliation_pending"
            return self._result(
                request,
                OperationTerminalVerificationStatus.FAILED,
                code,
            )

        try:
            if recovery:
                guarded = True
                self._approval_store.finalize_operation_success(
                    request.operation_id,
                    expected_digest=request.expected_operation_digest,
                    request_id=request.request_id,
                    conversation_id=request.conversation_id,
                    verifier_id=attestation.verifier_id,
                    evidence_ref=durable["evidence_id"],
                    verified_success_conditions=list(attestation.matched_conditions),
                )
            else:
                guarded, _ = self._request_scope_guard(
                    request.request_id,
                    request.operation_id,
                    lambda: self._approval_store.finalize_operation_success(
                        request.operation_id,
                        expected_digest=request.expected_operation_digest,
                        request_id=request.request_id,
                        conversation_id=request.conversation_id,
                        verifier_id=attestation.verifier_id,
                        evidence_ref=durable["evidence_id"],
                        verified_success_conditions=list(attestation.matched_conditions),
                    ),
                )
            if not guarded:
                return self._mark_unknown(request, "request_cancelled_before_operation_success_commit")
        except (ApprovalConflict, ApprovalNotFound, OSError, TypeError, ValueError):
            return self._result(request, OperationTerminalVerificationStatus.UNKNOWN, "operation_finalization_persistence_uncertain")
        finalized = self._approval_store.get_operation(request.operation_id)
        session_reconciled = self._reconcile_session(request, finalized)
        released = self._release_terminal_scope(request, finalized)
        code = "operation_terminal_verified" if released else "operation_scope_release_failed"
        if not session_reconciled:
            code = "operation_terminal_session_reconciliation_pending"
        return self._result(
            request,
            OperationTerminalVerificationStatus.SUCCEEDED,
            code,
        )

    def _reconcile_session(self, request, operation) -> bool:
        if self._session_store is None:
            return True
        if type(operation) is not dict:
            return False
        operation_status = operation.get("status")
        if type(operation_status) is not str:
            return False
        if operation_status not in {"succeeded", "failed"}:
            return True
        try:
            guarded, _ = self._request_reconciliation_guard(
                request.request_id,
                request.operation_id,
                lambda current_state: reconcile_terminal_operation_session(
                    self._session_store,
                    current_state,
                    operation,
                ),
            )
            return guarded is True
        except Exception:
            # Operation terminal state is already durable. Startup/API replay
            # retries this cross-store Session event without rerunning effects.
            return False

    @staticmethod
    def _validate_attestation(
        request: OperationTerminalVerificationRequest,
        operation: dict[str, Any],
        expected: tuple[str, ...],
        attestation: OperationStateVerificationAttestation,
    ) -> None:
        application_targets = operation["envelope"]["scope"]["application_targets"]
        if (
            type(application_targets) is not list
            or len(application_targets) != 1
            or type(application_targets[0]) is not str
            or not application_targets[0]
        ):
            raise ValueError("Operation verifier supports exactly one approved application target")
        expected_target_id = "application-state:v1:" + hashlib.sha256(
            application_targets[0].encode("utf-8")
        ).hexdigest()
        if (
            attestation.operation_id != request.operation_id
            or attestation.operation_digest != request.expected_operation_digest
            or attestation.request_id != request.request_id
            or attestation.conversation_id != request.conversation_id
            or attestation.target_kind != "application"
            or attestation.target_id != expected_target_id
            or attestation.verifier_id != "macos.operation_state.v1"
            or attestation.source_adapter_id != "macos.accessibility"
            or attestation.capability_id != "ui.accessibility"
            or attestation.capability_operation != "verify_application_state"
            or attestation.success_conditions != expected
        ):
            raise ValueError("Operation verifier attestation binding mismatch")
        if any(item not in OPERATION_TERMINAL_CONDITION_PROPERTIES for item in expected):
            raise ValueError("Operation contains an unsupported terminal success condition")
        combined = attestation.matched_conditions + attestation.failed_conditions
        if len(combined) != len(expected) or set(combined) != set(expected):
            raise ValueError("Operation verifier did not evaluate the exact condition set")
        if tuple(item for item in expected if item in attestation.matched_conditions) != attestation.matched_conditions:
            raise ValueError("matched Operation conditions are not canonical")
        if tuple(item for item in expected if item in attestation.failed_conditions) != attestation.failed_conditions:
            raise ValueError("failed Operation conditions are not canonical")
        if bool(attestation.failed_conditions) == (attestation.matched_conditions == expected):
            raise ValueError("Operation verifier outcome is inconsistent")

    def _mark_unknown(
        self, request: OperationTerminalVerificationRequest, reason: str
    ) -> OperationTerminalVerificationResult:
        try:
            self._approval_store.finish_operation_verification(
                request.operation_id,
                expected_digest=request.expected_operation_digest,
                request_id=request.request_id,
                conversation_id=request.conversation_id,
                outcome="unknown",
            )
        except (ApprovalConflict, ApprovalNotFound, OSError, TypeError, ValueError):
            return self._result(request, OperationTerminalVerificationStatus.UNKNOWN, "operation_unknown_persistence_uncertain")
        released = self._release_terminal_scope(request)
        return self._result(
            request,
            OperationTerminalVerificationStatus.UNKNOWN,
            reason if released else "operation_scope_release_failed",
        )

    def _release_terminal_scope(
        self,
        request: OperationTerminalVerificationRequest,
        operation: dict[str, Any] | None = None,
    ) -> bool:
        try:
            state = self._request_state_getter(request.request_id)
        except Exception:
            return False
        if type(state) is not dict:
            return False
        state_request_id = state.get("request_id")
        state_status = state.get("status")
        state_enabled = state.get("computer_use_enabled")
        bound = state.get("computer_use_operation_id")
        if (
            type(state_request_id) is not str
            or state_request_id != request.request_id
            or type(state_status) is not str
            or (bound is not None and type(bound) is not str)
        ):
            return False
        if bound is None:
            return True
        if bound != request.operation_id:
            return False
        if state_status == "awaiting_computer_use" and state_enabled is not True:
            return False

        # A live Task-level Request must retain its exact Operation scope until
        # TaskRunner can atomically release that scope with the feedback claim.
        # The Session terminal event is already durable at this point; releasing
        # here would create a crash window between two independent Request writes.
        if (
            self._session_store is not None
            and state_status == "awaiting_computer_use"
            and state_enabled is True
        ):
            try:
                session = self._session_store.find_by_request(request.request_id)
                if type(session) is not dict:
                    return False
                assert_request_session_binding(state, session)
                session_status = session.get("status")
                cancellation_state = session.get("cancellation_state")
                session_id = session.get("session_id")
                active_fields = (
                    session.get("active_operation_id"),
                    session.get("active_iteration_id"),
                    session.get("active_provider_interaction_id"),
                    session.get("active_tool_call_id"),
                )
                if (
                    type(session_status) is not str
                    or type(cancellation_state) is not str
                    or type(session_id) is not str
                    or any(value is not None and type(value) is not str for value in active_fields)
                ):
                    return False
                if (
                    session_status != "feedback"
                    or cancellation_state != "not_cancelled"
                    or any(value is not None for value in active_fields)
                ):
                    return False
                if type(operation) is not dict:
                    return False
                operation_status = operation.get("status")
                if (
                    type(operation_status) is not str
                    or operation_status not in {"succeeded", "failed"}
                    or type(operation.get("operation_id")) is not str
                    or operation.get("operation_id") != request.operation_id
                    or type(operation.get("request_id")) is not str
                    or operation.get("request_id") != request.request_id
                    or type(operation.get("conversation_id")) is not str
                    or operation.get("conversation_id") != request.conversation_id
                ):
                    return False
                events = self._session_store.list_events(session_id)
                if type(events) is not list or any(
                    type(event) is not dict
                    or type(event.get("event_type")) is not str
                    or type(event.get("payload")) is not dict
                    for event in events
                ):
                    return False
                if not _has_durable_terminal_operation_event(
                    events,
                    request.operation_id,
                    operation_status,
                ):
                    return False
                expected_feedback = build_operation_feedback(session, operation)
                matching_feedback = [
                    event["payload"].get("feedback")
                    for event in events
                    if event["event_type"] in {"OperationVerified", "Reconciled"}
                    and event["payload"].get("operation_id") == request.operation_id
                    and event["payload"].get("operation_status") == operation_status
                ]
                if not matching_feedback:
                    return False
                for persisted_feedback in matching_feedback:
                    if type(persisted_feedback) is not dict:
                        return False
                    validate_operation_feedback(
                        persisted_feedback,
                        session=session,
                        operation_id=request.operation_id,
                        operation_status=operation_status,
                    )
                    if persisted_feedback != expected_feedback:
                        return False
                return True
            except Exception:
                # Do not release a live Request scope when the durable feedback
                # handoff cannot be inspected. Recovery can retry this boundary.
                return False
        try:
            return self._request_scope_release(request.request_id, request.operation_id) is True
        except Exception:
            return False

    @staticmethod
    def _result(
        request: OperationTerminalVerificationRequest,
        status: OperationTerminalVerificationStatus,
        code: str,
    ) -> OperationTerminalVerificationResult:
        return OperationTerminalVerificationResult(request.operation_id, status, code)
