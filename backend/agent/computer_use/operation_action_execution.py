"""Trusted executor for admitted Computer Use Operation Actions.

The use case consumes only a durable admitted ledger entry, re-derives its
Backend-owned descriptor, dispatches through ActionProtocol/ActionExecutor,
independently verifies the postcondition, and then records the terminal ledger
outcome before releasing the exact request fence.
"""
from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any

from agent.actions.models import ActionRequest, ActionResult
from agent.computer_use.action_descriptor_builder import (
    DEFAULT_ACTION_INTENT_GUARDS,
    ActionDescriptorBuildError,
    ActionIntentGuardRegistry,
    build_trusted_operation_action_descriptor,
)
from agent.computer_use.action_descriptor_catalogue import (
    DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    DEFAULT_TARGET_BINDING_STRATEGIES,
    ActionDescriptorCatalogue,
    TargetBindingStrategyRegistry,
    resolve_action_descriptor_spec,
)
from agent.computer_use.approval_store import (
    ApprovalConflict,
    ApprovalNotFound,
    ComputerUseApprovalStore,
)
from agent.computer_use.execution_coordinator import ComputerUseExecutionCoordinator
from agent.computer_use.models import ComputerUseAction
from agent.computer_use.operation_action_context import OperationActionTrustedContext
from agent.computer_use.operation_action_runtime import OperationActionRuntimeRegistry
from agent.computer_use.operation_evidence_store import (
    OperationEvidenceConflict,
    OperationEvidenceStore,
)
from agent.computer_use.outcome_verification import (
    ActionOutcomeAttestation,
    ActionOutcomeVerificationRequest,
    ActionOutcomeVerificationService,
    ActionOutcomeVerificationStatus,
    semantic_target_verification_id,
)


class OperationActionExecutionStatus(str, Enum):
    DISABLED = "disabled"
    BUSY = "busy"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class OperationActionExecutionRequest:
    operation_id: str
    action_id: str
    approval_id: str
    expected_operation_digest: str
    request_id: str
    conversation_id: str


@dataclass(frozen=True, slots=True)
class OperationActionExecutionResult:
    operation_id: str
    action_id: str
    status: OperationActionExecutionStatus
    result_code: str


class OperationActionExecutionUseCase:
    """Consume exactly one admitted Action; no Provider or HTTP payload is trusted."""

    def __init__(
        self,
        *,
        approval_store: ComputerUseApprovalStore,
        action_executor: Any,
        engine: Any,
        coordinator: ComputerUseExecutionCoordinator,
        request_state_getter: Callable[[str], dict | None],
        conversation_id_for_request: Callable[[str], str | None],
        request_fence_release: Callable[[str, str, str], bool],
        request_scope_release: Callable[[str, str], bool],
        outcome_verification_service: ActionOutcomeVerificationService,
        operation_evidence_store: OperationEvidenceStore,
        evidence_reader: Callable[..., bytes | None],
        runtime_registry: OperationActionRuntimeRegistry | None = None,
        catalogue: ActionDescriptorCatalogue = DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
        target_strategies: TargetBindingStrategyRegistry = DEFAULT_TARGET_BINDING_STRATEGIES,
        intent_guards: ActionIntentGuardRegistry = DEFAULT_ACTION_INTENT_GUARDS,
        approved_text_resolver: Callable[..., str] | None = None,
        native_input: Any | None = None,
        action_timeout_seconds: int = 30,
    ) -> None:
        if not isinstance(catalogue, ActionDescriptorCatalogue):
            raise TypeError("catalogue must be a trusted ActionDescriptorCatalogue")
        if not isinstance(target_strategies, TargetBindingStrategyRegistry):
            raise TypeError("target_strategies must be trusted")
        if not isinstance(intent_guards, ActionIntentGuardRegistry):
            raise TypeError("intent_guards must be trusted")
        if runtime_registry is not None and not isinstance(runtime_registry, OperationActionRuntimeRegistry):
            raise TypeError("runtime_registry must be trusted")
        if runtime_registry is None and not callable(getattr(action_executor, "execute", None)):
            raise TypeError("action_executor must expose execute(request) without a runtime registry")
        if not callable(request_state_getter) or not callable(conversation_id_for_request):
            raise TypeError("trusted request identity resolvers are required")
        if not callable(request_fence_release) or not callable(request_scope_release):
            raise TypeError("request fence release callbacks are required")
        if runtime_registry is None and not isinstance(outcome_verification_service, ActionOutcomeVerificationService):
            raise TypeError("outcome_verification_service must be trusted when no runtime registry is supplied")
        if runtime_registry is not None and outcome_verification_service is not None and not isinstance(
            outcome_verification_service, ActionOutcomeVerificationService
        ):
            raise TypeError("outcome_verification_service must be trusted and typed")
        if not isinstance(operation_evidence_store, OperationEvidenceStore):
            raise TypeError("operation_evidence_store must be a durable OperationEvidenceStore")
        if not callable(evidence_reader):
            raise TypeError("evidence_reader must be a trusted callable")
        if approved_text_resolver is not None and not callable(approved_text_resolver):
            raise TypeError("approved_text_resolver must be a trusted callable")
        if type(action_timeout_seconds) is not int or not 1 <= action_timeout_seconds <= 120:
            raise ValueError("action_timeout_seconds must be between 1 and 120")
        self._approval_store = approval_store
        self._action_executor = action_executor
        self._engine = engine
        self._coordinator = coordinator
        self._request_state_getter = request_state_getter
        self._conversation_id_for_request = conversation_id_for_request
        self._request_fence_release = request_fence_release
        self._request_scope_release = request_scope_release
        self._outcome_verification_service = outcome_verification_service
        self._operation_evidence_store = operation_evidence_store
        self._evidence_reader = evidence_reader
        self._action_timeout_seconds = action_timeout_seconds
        self._catalogue = catalogue
        self._target_strategies = target_strategies
        self._intent_guards = intent_guards
        self._approved_text_resolver = approved_text_resolver
        self._native_input = native_input
        self._runtime_registry = runtime_registry or OperationActionRuntimeRegistry.from_trusted_dependencies(
            action_executor=action_executor,
            engine=engine,
            verifier=outcome_verification_service,
            native_input=native_input,
            catalogue=catalogue,
        )

    def execute(
        self, request: OperationActionExecutionRequest
    ) -> OperationActionExecutionResult:
        if not isinstance(request, OperationActionExecutionRequest):
            raise TypeError("request must be OperationActionExecutionRequest")
        lease = self._coordinator.reserve()
        if lease is None:
            return self._result(request, OperationActionExecutionStatus.BUSY, "execution_capacity_exhausted")

        with lease:
            try:
                operation = self._approval_store.get_operation(request.operation_id)
            except (TypeError, ValueError, OSError):
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "operation_record_invalid")
            if operation is None:
                return self._result(request, OperationActionExecutionStatus.NOT_FOUND, "operation_not_found")
            if (
                operation.get("approval_id") != request.approval_id
                or operation.get("operation_digest") != request.expected_operation_digest
                or operation.get("request_id") != request.request_id
                or operation.get("conversation_id") != request.conversation_id
            ):
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "operation_identity_mismatch")
            try:
                if self._conversation_id_for_request(request.request_id) != request.conversation_id:
                    return self._result(request, OperationActionExecutionStatus.CONFLICT, "request_conversation_mismatch")
            except Exception:  # noqa: BLE001 — injected request-identity callback may fail; convert to a closed conflict result.
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "request_conversation_unavailable")

            ledger = operation.get("action_ledger")
            if not isinstance(ledger, list):
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "operation_action_ledger_invalid")
            entry = next(
                (item for item in ledger if isinstance(item, dict) and item.get("action_id") == request.action_id),
                None,
            )
            if entry is None:
                return self._result(request, OperationActionExecutionStatus.NOT_FOUND, "operation_action_not_found")
            if entry.get("status") == "admitted" and isinstance(entry.get("dispatch_started_at"), str):
                return self._result(request, OperationActionExecutionStatus.UNKNOWN, "action_dispatch_already_started_requires_reconciliation")
            if entry.get("status") in {"succeeded", "failed", "unknown"}:
                status = {
                    "succeeded": OperationActionExecutionStatus.SUCCEEDED,
                    "failed": OperationActionExecutionStatus.FAILED,
                    "unknown": OperationActionExecutionStatus.UNKNOWN,
                }[entry["status"]]
                return self._result(request, status, "terminal_action_replay")
            if entry.get("status") != "admitted":
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "operation_action_not_admitted")
            if operation.get("status") != "executing":
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "operation_not_executing")

            try:
                request_state = self._request_state_getter(request.request_id)
            except Exception:  # noqa: BLE001 — injected request-state reader may fail; admission must fail closed.
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "request_state_unavailable")
            if not isinstance(request_state, dict):
                return self._result(request, OperationActionExecutionStatus.NOT_FOUND, "request_not_found")
            if (
                request_state.get("status") != "awaiting_computer_use"
                or request_state.get("computer_use_enabled") is not True
                or request_state.get("computer_use_operation_id") != request.operation_id
                or request_state.get("computer_use_operation_action_id") != request.action_id
                or request_state.get("computer_use_execution_admitted") is not True
            ):
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "exact_request_action_fence_missing")

            try:
                operation_deadline = self._operation_deadline(operation)
            except (KeyError, TypeError, ValueError):
                return self._finish_unknown(request, entry, "operation_deadline_metadata_invalid")
            remaining_seconds = int((operation_deadline - datetime.now(UTC)).total_seconds())
            if remaining_seconds < 1:
                return self._expire_before_dispatch(request, entry)

            try:
                action_type = ComputerUseAction[entry["action_type"]]
                spec = resolve_action_descriptor_spec(
                    action_type.name,
                    entry.get("parameters", {}),
                    catalogue=self._catalogue,
                    strategies=self._target_strategies,
                )
                if spec is None:
                    raise ValueError("unsupported_action_type")
                runtime = self._runtime_registry.resolve(spec)
                if runtime is None:
                    raise ValueError("trusted_action_runtime_unavailable")
                action_request = ActionRequest(
                    name="computer_use",
                    request_id=request.request_id,
                    parameters={
                        "action": action_type.value,
                        "parameters": dict(entry["parameters"]),
                        "timeout_seconds": min(
                            self._action_timeout_seconds,
                            spec.max_timeout_seconds,
                            runtime.max_timeout_seconds,
                            remaining_seconds,
                        ),
                        "destructive": spec.risk_class in {"high", "critical"},
                        "confirmation_required": spec.risk_class in {"high", "critical"},
                    },
                )
                descriptor = build_trusted_operation_action_descriptor(
                    action_request,
                    operation_record=operation,
                    request_state=request_state,
                    conversation_id=request.conversation_id,
                    engine=self._engine,
                    native_input=self._native_input,
                    catalogue=self._catalogue,
                    target_strategies=self._target_strategies,
                    intent_guards=self._intent_guards,
                    action_sequence=entry.get("sequence"),
                )
                expected_descriptor = descriptor.to_store_dict()
                stored_descriptor = {
                    key: entry.get(key)
                    for key in (
                        "action_type", "effect", "target_binding_ref",
                        "content_binding_ref", "parameters", "preconditions",
                        "postconditions",
                    )
                }
                if stored_descriptor != expected_descriptor:
                    raise ActionDescriptorBuildError("durable_action_descriptor_mismatch")
            except (KeyError, TypeError, ValueError, ActionDescriptorBuildError):
                return self._finish_unknown(request, entry, "trusted_action_revalidation_failed")

            target_value = (
                entry["parameters"]
                if spec.target_parameter == "$self"
                else entry["parameters"].get(spec.target_parameter)
            )
            target_id = self._target_strategies.scope_identity(
                spec.target_binding_strategy, target_value
            )
            postcondition_id = spec.postcondition_id
            if (
                not isinstance(target_id, str)
                or not target_id
                or entry.get("postconditions") != [postcondition_id]
            ):
                return self._finish_unknown(request, entry, "action_outcome_binding_invalid")

            # Re-read the durable Operation and request immediately before the
            # side-effect boundary. Re-derive the descriptor from that live context.
            try:
                latest_operation = self._approval_store.get_operation(request.operation_id)
                latest_state = self._request_state_getter(request.request_id)
                latest_conversation = self._conversation_id_for_request(request.request_id)
            except Exception:  # noqa: BLE001 — live revalidation callbacks may fail; never dispatch without fresh trusted context.
                return self._finish_unknown(request, entry, "operation_target_revalidation_context_unavailable")
            if (
                not isinstance(latest_operation, dict)
                or latest_operation.get("status") != "executing"
                or latest_operation.get("approval_id") != request.approval_id
                or latest_operation.get("operation_digest") != request.expected_operation_digest
                or latest_operation.get("request_id") != request.request_id
                or latest_operation.get("conversation_id") != request.conversation_id
                or latest_conversation != request.conversation_id
                or not isinstance(latest_state, dict)
                or latest_state.get("request_id") != request.request_id
                or latest_state.get("status") != "awaiting_computer_use"
                or latest_state.get("computer_use_enabled") is not True
                or latest_state.get("computer_use_operation_id") != request.operation_id
                or latest_state.get("computer_use_operation_action_id") != request.action_id
                or latest_state.get("computer_use_execution_admitted") is not True
                or latest_state.get("provider") != latest_operation.get("provider_id")
                or latest_state.get("computer_use_model_id") != latest_operation.get("model_id")
            ):
                return self._finish_unknown(request, entry, "operation_target_revalidation_context_changed")
            latest_ledger = latest_operation.get("action_ledger")
            latest_entry = next(
                (item for item in latest_ledger if isinstance(item, dict) and item.get("action_id") == request.action_id),
                None,
            ) if isinstance(latest_ledger, list) else None
            if (
                latest_entry is None
                or latest_entry.get("status") != "admitted"
                or latest_entry.get("action_digest") != entry.get("action_digest")
            ):
                return self._finish_unknown(request, entry, "operation_action_ledger_changed_before_dispatch")
            try:
                latest_descriptor = build_trusted_operation_action_descriptor(
                    action_request,
                    operation_record=latest_operation,
                    request_state=latest_state,
                    conversation_id=request.conversation_id,
                    engine=self._engine,
                    native_input=self._native_input,
                    catalogue=self._catalogue,
                    target_strategies=self._target_strategies,
                    intent_guards=self._intent_guards,
                    action_sequence=entry.get("sequence"),
                ).to_store_dict()
                if latest_descriptor != expected_descriptor:
                    return self._finish_unknown(request, entry, "operation_action_descriptor_changed_before_dispatch")
                if runtime.authorize(spec, latest_operation, latest_state, latest_descriptor) is not True:
                    return self._finish_unknown(request, entry, "effective_action_policy_or_capability_denied")
                operation_deadline = self._operation_deadline(latest_operation)
            except Exception:  # noqa: BLE001 — injected policy/runtime callbacks may fail; keep the operation fenced as unknown.
                return self._finish_unknown(request, entry, "operation_runtime_preflight_failed")
            remaining_seconds = int((operation_deadline - datetime.now(UTC)).total_seconds())
            if remaining_seconds < 1:
                return self._expire_before_dispatch(request, entry)
            action_request.parameters["timeout_seconds"] = min(
                action_request.parameters["timeout_seconds"], remaining_seconds
            )
            try:
                if runtime.revalidate_target(spec, latest_operation, latest_state, latest_descriptor) is not True:
                    return self._finish_unknown(request, entry, "operation_target_revalidation_failed")
            except Exception:  # noqa: BLE001 — native target revalidation may fail; do not dispatch on an uncertain target.
                return self._finish_unknown(request, entry, "operation_target_revalidation_failed")

            if action_type.name in {"CLICK", "PRESS_KEY"}:
                action_request.trusted_context = self._build_operation_action_context(
                    request=request, operation=latest_operation, request_state=latest_state,
                )
            elif action_type.name == "TYPE_TEXT":
                try:
                    action_request.trusted_context = self._build_approved_text_context(
                        request=request, operation=latest_operation, request_state=latest_state,
                    )
                except Exception:  # noqa: BLE001 — approved-text resolver is a trust boundary; preserve fail-closed behavior.
                    return self._finish_unknown(
                        request, entry, "approved_operation_text_context_unavailable"
                    )

            # Re-read the durable Operation and Request after target revalidation
            # and trusted-context construction. ProcessManager and the native
            # helper repeat cancellation/deadline admission at their own boundary.
            try:
                final_operation = self._approval_store.get_operation(request.operation_id)
                final_state = self._request_state_getter(request.request_id)
                final_conversation = self._conversation_id_for_request(request.request_id)
            except Exception:  # noqa: BLE001 — final identity readers may fail; retain the fence when dispatch context is uncertain.
                return self._finish_unknown(
                    request, entry, "operation_final_dispatch_context_unavailable",
                    release_fence=False,
                )
            final_ledger = final_operation.get("action_ledger") if isinstance(final_operation, dict) else None
            final_entry = next(
                (
                    item for item in final_ledger
                    if isinstance(item, dict) and item.get("action_id") == request.action_id
                ),
                None,
            ) if isinstance(final_ledger, list) else None
            if (
                not isinstance(final_operation, dict)
                or final_operation.get("status") != "executing"
                or final_operation.get("approval_id") != request.approval_id
                or final_operation.get("operation_digest") != request.expected_operation_digest
                or final_operation.get("request_id") != request.request_id
                or final_operation.get("conversation_id") != request.conversation_id
                or final_conversation != request.conversation_id
                or not isinstance(final_state, dict)
                or final_state.get("request_id") != request.request_id
                or final_state.get("status") != "awaiting_computer_use"
                or final_state.get("computer_use_enabled") is not True
                or final_state.get("computer_use_operation_id") != request.operation_id
                or final_state.get("computer_use_operation_action_id") != request.action_id
                or final_state.get("computer_use_execution_admitted") is not True
                or final_state.get("provider") != final_operation.get("provider_id")
                or final_state.get("computer_use_model_id") != final_operation.get("model_id")
                or final_entry is None
                or final_entry.get("status") != "admitted"
                or final_entry.get("action_digest") != entry.get("action_digest")
            ):
                return self._finish_unknown(
                    request, entry, "operation_final_dispatch_context_changed",
                    release_fence=False,
                )
            try:
                final_deadline = self._operation_deadline(final_operation)
            except (KeyError, TypeError, ValueError):
                return self._finish_unknown(
                    request, entry, "operation_final_dispatch_deadline_invalid",
                    release_fence=False,
                )
            final_remaining_seconds = int(
                (final_deadline - datetime.now(UTC)).total_seconds()
            )
            if final_remaining_seconds < 1:
                return self._expire_before_dispatch(request, entry)

            trusted_context = action_request.trusted_context
            if isinstance(trusted_context, OperationActionTrustedContext):
                action_request.trusted_context = OperationActionTrustedContext(
                    operation_id=trusted_context.operation_id,
                    action_id=trusted_context.action_id,
                    request_id=trusted_context.request_id,
                    conversation_id=trusted_context.conversation_id,
                    operation_record=copy.deepcopy(final_operation),
                    request_state=copy.deepcopy(final_state),
                    approved_text=trusted_context.approved_text,
                )
            action_request.parameters["timeout_seconds"] = min(
                action_request.parameters["timeout_seconds"],
                final_remaining_seconds,
            )
            try:
                dispatch_entry = self._approval_store.mark_operation_action_dispatch_started(
                    request.operation_id,
                    action_id=request.action_id,
                    expected_action_digest=entry["action_digest"],
                    expected_operation_digest=request.expected_operation_digest,
                    request_id=request.request_id,
                    conversation_id=request.conversation_id,
                )
                dispatched_at = dispatch_entry["dispatch_started_at"]
            except (ApprovalConflict, ApprovalNotFound, KeyError, TypeError, ValueError, OSError):
                return self._finish_unknown(
                    request, entry, "action_dispatch_marker_persistence_failed",
                    release_fence=False,
                )
            try:
                action_result = runtime.dispatch(action_request)
            except Exception:  # noqa: BLE001 — executor exceptions leave native side-effect status uncertain; retain the fence.
                # An unexpected executor unwind does not prove the OS helper stopped.
                # Persist UNKNOWN but retain the cancellation fence for recovery.
                return self._finish_unknown(
                    request,
                    entry,
                    "action_executor_exception_outcome_unknown",
                    release_fence=False,
                )
            if not isinstance(action_result, ActionResult):
                return self._finish_unknown(
                    request, entry, "action_executor_result_invalid",
                    release_fence=action_type not in {
                        ComputerUseAction.CLICK, ComputerUseAction.PRESS_KEY, ComputerUseAction.TYPE_TEXT,
                    },
                )
            native_action = action_type in {
                ComputerUseAction.CLICK, ComputerUseAction.PRESS_KEY, ComputerUseAction.TYPE_TEXT,
            }
            if native_action and action_result.success is not True:
                if action_result.data == {"native_dispatch_state": "not_dispatched"}:
                    return self._finish_unknown(
                        request, entry, "native_input_rejected_before_dispatch"
                    )
                return self._finish_unknown(
                    request, entry, "native_input_dispatch_outcome_unknown",
                    release_fence=False,
                )

            try:
                parameters_sha256 = hashlib.sha256(
                    json.dumps(
                        entry["parameters"],
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                        allow_nan=False,
                    ).encode("utf-8")
                ).hexdigest()
                verification_fields = {}
                if action_type is ComputerUseAction.TYPE_TEXT:
                    trusted_context = action_request.trusted_context
                    verification_target = action_result.data.get("verification_target")
                    if (
                        not isinstance(trusted_context, OperationActionTrustedContext)
                        or not isinstance(verification_target, Mapping)
                        or spec.target_kind != "semantic_element"
                    ):
                        raise ValueError("independent_text_verification_binding_missing")
                    approved_bytes = trusted_context.approved_text.encode("utf-8", errors="strict")
                    verification_fields = {
                        "target_locator": dict(verification_target),
                        "expected_value_sha256": hashlib.sha256(approved_bytes).hexdigest(),
                        "expected_value_byte_length": len(approved_bytes),
                    }
                    target_id = semantic_target_verification_id(verification_target)
                elif action_type in {ComputerUseAction.CLICK, ComputerUseAction.PRESS_KEY}:
                    verification_target = action_result.data.get("verification_target")
                    if (
                        not isinstance(verification_target, Mapping)
                        or spec.target_kind != "semantic_element"
                    ):
                        raise ValueError("independent_semantic_input_verification_binding_missing")
                    verification_fields = {
                        "target_locator": dict(verification_target),
                    }
                    target_id = semantic_target_verification_id(verification_target)
                verification_request = ActionOutcomeVerificationRequest(
                    request_id=request.request_id,
                    execution_id=request.action_id,
                    action=action_type.value,
                    target_kind=spec.target_kind,
                    target_id=target_id,
                    postcondition_id=postcondition_id,
                    dispatched_at=dispatched_at,
                    parameters_sha256=parameters_sha256,
                    **verification_fields,
                )
                verification = runtime.verify(verification_request)
            except Exception:  # noqa: BLE001 — independent verifier exceptions cannot establish a postcondition.
                verification = None

            if verification is None or verification.status is ActionOutcomeVerificationStatus.UNVERIFIED:
                return self._finish_unknown(
                    request,
                    entry,
                    verification.result_code if verification is not None else "action_outcome_verification_unavailable",
                    release_fence=not native_action,
                )
            if verification.status is ActionOutcomeVerificationStatus.VERIFIED:
                outcome = "succeeded"
                status = OperationActionExecutionStatus.SUCCEEDED
            elif verification.status is ActionOutcomeVerificationStatus.FAILED:
                outcome = "failed"
                status = OperationActionExecutionStatus.FAILED
            else:
                return self._finish_unknown(
                    request, entry, "action_outcome_verification_status_invalid",
                    release_fence=not native_action,
                )

            attestation = getattr(verification, "attestation", None)
            if not isinstance(attestation, ActionOutcomeAttestation):
                return self._finish_unknown(
                    request, entry, "action_outcome_attestation_missing",
                    release_fence=not native_action,
                )
            try:
                evidence_content = self._evidence_reader(
                    request_id=request.request_id,
                    content_ref=attestation.evidence_ref,
                )
                if (
                    not isinstance(evidence_content, bytes)
                    or not evidence_content
                    or hashlib.sha256(evidence_content).hexdigest() != attestation.evidence_sha256
                ):
                    raise ValueError("verified evidence bytes are unavailable or changed")
                durable_evidence = self._operation_evidence_store.store_action_evidence(
                    operation_id=request.operation_id,
                    operation_digest=request.expected_operation_digest,
                    request_id=request.request_id,
                    conversation_id=request.conversation_id,
                    action_id=request.action_id,
                    action_digest=entry["action_digest"],
                    attestation=attestation,
                    dispatched_at=dispatched_at,
                    content=evidence_content,
                )
            except Exception:  # noqa: BLE001 — evidence persistence failures must not be interpreted as verified completion.
                return self._finish_unknown(
                    request, entry, "action_evidence_persistence_failed",
                    release_fence=not native_action,
                )

            try:
                self._approval_store.record_operation_action_outcome(
                    request.operation_id,
                    action_id=request.action_id,
                    expected_action_digest=entry["action_digest"],
                    outcome=outcome,
                    verified=True,
                    evidence_id=durable_evidence["evidence_id"],
                )
            except (ApprovalConflict, ApprovalNotFound, KeyError, TypeError, ValueError, OSError):
                return self._result(request, OperationActionExecutionStatus.UNKNOWN, "action_outcome_persistence_uncertain")

            if not self._release_fence(request):
                return self._result(request, OperationActionExecutionStatus.UNKNOWN, "request_action_fence_release_failed")
            if outcome == "failed":
                self._release_terminal_scope(request)
            return self._result(request, status, verification.result_code)

    def reconcile_unknown_action(
        self, request: OperationActionExecutionRequest
    ) -> OperationActionExecutionResult:
        """Resolve an unknown Launch/Focus Action using fresh read-only evidence only.

        This method never dispatches an Action. Other Action types require durable
        target-locator capture at dispatch and intentionally remain fenced.
        """
        if not isinstance(request, OperationActionExecutionRequest):
            raise TypeError("request must be OperationActionExecutionRequest")
        lease = self._coordinator.reserve()
        if lease is None:
            return self._result(request, OperationActionExecutionStatus.BUSY, "reconciliation_capacity_exhausted")
        with lease:
            try:
                operation = self._approval_store.get_operation(request.operation_id)
            except (TypeError, ValueError, OSError):
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "operation_record_invalid")
            if operation is None:
                return self._result(request, OperationActionExecutionStatus.NOT_FOUND, "operation_not_found")
            if (
                operation.get("approval_id") != request.approval_id
                or operation.get("operation_digest") != request.expected_operation_digest
                or operation.get("request_id") != request.request_id
                or operation.get("conversation_id") != request.conversation_id
            ):
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "operation_identity_mismatch")
            ledger = operation.get("action_ledger")
            entry = next(
                (item for item in ledger if isinstance(item, dict) and item.get("action_id") == request.action_id),
                None,
            ) if isinstance(ledger, list) else None
            if entry is None:
                return self._result(request, OperationActionExecutionStatus.NOT_FOUND, "operation_action_not_found")
            if (
                entry.get("status") in {"succeeded", "failed"}
                and entry.get("outcome_verified") is True
                and isinstance(entry.get("evidence_id"), str)
            ):
                replay_status = (
                    OperationActionExecutionStatus.SUCCEEDED
                    if entry["status"] == "succeeded"
                    else OperationActionExecutionStatus.FAILED
                )
                return self._result(request, replay_status, "reconciled_action_replay")
            if (
                operation.get("status") != "unknown"
                or entry.get("status") != "unknown"
                or entry.get("outcome_verified") is not False
                or not isinstance(entry.get("dispatch_started_at"), str)
            ):
                return self._result(request, OperationActionExecutionStatus.CONFLICT, "action_not_eligible_for_reconciliation")
            action_type = entry.get("action_type")
            if action_type not in {"LAUNCH_APPLICATION", "FOCUS_APPLICATION"}:
                return self._result(request, OperationActionExecutionStatus.UNKNOWN, "action_reconciliation_not_supported_without_durable_target_receipt")
            try:
                spec = resolve_action_descriptor_spec(
                    action_type, entry.get("parameters", {}), catalogue=self._catalogue,
                    strategies=self._target_strategies,
                )
                runtime = self._runtime_registry.resolve(spec) if spec is not None else None
                target_value = entry["parameters"].get(spec.target_parameter) if spec is not None else None
                target_id = self._target_strategies.scope_identity(
                    spec.target_binding_strategy, target_value
                ) if spec is not None else None
                parameters_sha256 = hashlib.sha256(
                    json.dumps(
                        entry["parameters"], ensure_ascii=False, sort_keys=True,
                        separators=(",", ":"), allow_nan=False,
                    ).encode("utf-8")
                ).hexdigest()
                if (
                    spec is None or runtime is None or spec.target_kind != "application"
                    or not isinstance(target_id, str) or not target_id
                    or entry.get("postconditions") != [spec.postcondition_id]
                ):
                    raise ValueError("trusted action reconciliation binding is invalid")
                verification_request = ActionOutcomeVerificationRequest(
                    request_id=request.request_id,
                    execution_id=request.action_id,
                    action=ComputerUseAction[action_type].value,
                    target_kind=spec.target_kind,
                    target_id=target_id,
                    postcondition_id=spec.postcondition_id,
                    dispatched_at=entry["dispatch_started_at"],
                    parameters_sha256=parameters_sha256,
                )
                verification = runtime.verify(verification_request)
            except Exception:  # noqa: BLE001 — reconciliation verifier exceptions leave the durable outcome unknown.
                verification = None
            if (
                verification is None
                or verification.status is ActionOutcomeVerificationStatus.UNVERIFIED
            ):
                return self._result(
                    request, OperationActionExecutionStatus.UNKNOWN,
                    getattr(verification, "result_code", "action_reconciliation_unavailable"),
                )
            if verification.status is ActionOutcomeVerificationStatus.VERIFIED:
                outcome = "succeeded"
                status = OperationActionExecutionStatus.SUCCEEDED
            elif verification.status is ActionOutcomeVerificationStatus.FAILED:
                outcome = "failed"
                status = OperationActionExecutionStatus.FAILED
            else:
                return self._result(request, OperationActionExecutionStatus.UNKNOWN, "action_reconciliation_status_invalid")
            attestation = getattr(verification, "attestation", None)
            if (
                not isinstance(attestation, ActionOutcomeAttestation)
                or attestation.request_id != request.request_id
                or attestation.execution_id != request.action_id
                or attestation.action != ComputerUseAction[action_type].value
                or attestation.target_kind != spec.target_kind
                or attestation.target_id != target_id
                or attestation.parameters_sha256 != parameters_sha256
                or attestation.postcondition_id != spec.postcondition_id
                or attestation.postcondition_matched is not (outcome == "succeeded")
            ):
                return self._result(request, OperationActionExecutionStatus.UNKNOWN, "action_reconciliation_attestation_mismatch")
            try:
                evidence_content = self._evidence_reader(
                    request_id=request.request_id, content_ref=attestation.evidence_ref,
                )
                if (
                    not isinstance(evidence_content, bytes) or not evidence_content
                    or hashlib.sha256(evidence_content).hexdigest() != attestation.evidence_sha256
                ):
                    raise ValueError("reconciliation evidence is unavailable or changed")
                durable_evidence = self._operation_evidence_store.store_action_evidence(
                    operation_id=request.operation_id,
                    operation_digest=request.expected_operation_digest,
                    request_id=request.request_id,
                    conversation_id=request.conversation_id,
                    action_id=request.action_id,
                    action_digest=entry["action_digest"],
                    attestation=attestation,
                    dispatched_at=entry["dispatch_started_at"],
                    content=evidence_content,
                )
                self._approval_store.reconcile_operation_action_outcome(
                    request.operation_id,
                    action_id=request.action_id,
                    expected_action_digest=entry["action_digest"],
                    expected_operation_digest=request.expected_operation_digest,
                    request_id=request.request_id,
                    conversation_id=request.conversation_id,
                    outcome=outcome,
                    evidence_id=durable_evidence["evidence_id"],
                )
            except (ApprovalConflict, ApprovalNotFound, OperationEvidenceConflict, KeyError, TypeError, ValueError, OSError):
                return self._result(request, OperationActionExecutionStatus.UNKNOWN, "action_reconciliation_persistence_failed")
            fence_released = self._release_fence(request)
            if outcome == "failed":
                self._release_terminal_scope(request)
            result_code = (
                "action_outcome_reconciled_operation_still_requires_terminal_verification"
                if outcome == "succeeded" else "action_outcome_reconciled_failed"
            )
            if not fence_released:
                # The original unknown path may already have released this fence.
                # A failed cleanup retry is restrictive; it cannot undo the durable outcome.
                result_code += "_request_fence_cleanup_pending"
            return self._result(request, status, result_code)

    @staticmethod
    def _build_operation_action_context(
        *,
        request: OperationActionExecutionRequest,
        operation: Mapping[str, Any],
        request_state: Mapping[str, Any],
    ) -> OperationActionTrustedContext:
        """Carry Backend-owned Operation state to a native adapter without Provider authority."""
        return OperationActionTrustedContext(
            operation_id=request.operation_id, action_id=request.action_id,
            request_id=request.request_id, conversation_id=request.conversation_id,
            operation_record=copy.deepcopy(dict(operation)),
            request_state=copy.deepcopy(dict(request_state)),
        )

    def _build_approved_text_context(
        self,
        *,
        request: OperationActionExecutionRequest,
        operation: Mapping[str, Any],
        request_state: Mapping[str, Any],
    ) -> OperationActionTrustedContext:
        """Resolve exact approved text only after durable admission and live revalidation."""
        if not callable(self._approved_text_resolver):
            raise ValueError("approved_operation_text_resolver_unavailable")  # noqa: TRY004 — missing trusted resolver is a configuration failure, not invalid caller input.
        text = self._approved_text_resolver(
            operation_record=operation,
            request_state=request_state,
            conversation_id=request.conversation_id,
            request_id=request.request_id,
        )
        if not isinstance(text, str) or not text or len(text) > 20:
            raise ValueError("approved_operation_text_invalid")
        context = self._build_operation_action_context(
            request=request, operation=operation, request_state=request_state,
        )
        return OperationActionTrustedContext(
            operation_id=context.operation_id, action_id=context.action_id,
            request_id=context.request_id, conversation_id=context.conversation_id,
            operation_record=context.operation_record, request_state=context.request_state,
            approved_text=text,
        )

    @staticmethod
    def _operation_deadline(operation: dict[str, Any]) -> datetime:
        envelope = operation.get("envelope")
        scope = envelope.get("scope") if isinstance(envelope, dict) else None
        created_at = datetime.fromisoformat(operation["created_at"])
        deadline_seconds = scope.get("deadline_seconds") if isinstance(scope, dict) else None
        if (
            created_at.tzinfo is None or created_at.utcoffset() is None
            or type(deadline_seconds) is not int or not 1 <= deadline_seconds <= 900
        ):
            raise ValueError("Operation deadline metadata is invalid")
        return created_at + timedelta(seconds=deadline_seconds)

    def _expire_before_dispatch(
        self,
        request: OperationActionExecutionRequest,
        entry: dict[str, Any],
    ) -> OperationActionExecutionResult:
        try:
            expired = self._approval_store.expire_operation_action_before_dispatch(
                request.operation_id,
                action_id=request.action_id,
                expected_action_digest=entry["action_digest"],
                expected_operation_digest=request.expected_operation_digest,
                request_id=request.request_id,
                conversation_id=request.conversation_id,
            )
        except (ApprovalConflict, ApprovalNotFound, KeyError, TypeError, ValueError, OSError):
            # No dispatch has happened. If the durable transition is uncertain,
            # retain the request fence so this Action cannot be retried.
            return self._result(
                request, OperationActionExecutionStatus.UNKNOWN,
                "operation_deadline_expiry_persistence_uncertain",
            )
        if expired is None:
            return self._finish_unknown(
                request, entry, "operation_deadline_boundary_uncertain"
            )
        if not self._release_fence(request):
            return self._result(
                request, OperationActionExecutionStatus.UNKNOWN,
                "request_action_fence_release_failed",
            )
        self._release_terminal_scope(request)
        return self._result(
            request, OperationActionExecutionStatus.FAILED,
            "operation_deadline_expired_before_dispatch",
        )

    def _finish_unknown(
        self,
        request: OperationActionExecutionRequest,
        entry: dict[str, Any],
        reason: str,
        *,
        release_fence: bool = True,
    ) -> OperationActionExecutionResult:
        try:
            self._approval_store.record_operation_action_outcome(
                request.operation_id,
                action_id=request.action_id,
                expected_action_digest=entry["action_digest"],
                outcome="unknown",
                verified=False,
                recovery_code=reason,
            )
        except (ApprovalConflict, ApprovalNotFound, KeyError, TypeError, ValueError, OSError):
            return self._result(request, OperationActionExecutionStatus.UNKNOWN, "unknown_outcome_persistence_uncertain")
        if not release_fence:
            return self._result(request, OperationActionExecutionStatus.UNKNOWN, reason)
        if not self._release_fence(request):
            return self._result(request, OperationActionExecutionStatus.UNKNOWN, "request_action_fence_release_failed")
        self._release_terminal_scope(request)
        return self._result(request, OperationActionExecutionStatus.UNKNOWN, reason)

    def _release_fence(self, request: OperationActionExecutionRequest) -> bool:
        try:
            return self._request_fence_release(
                request.request_id, request.operation_id, request.action_id
            ) is True
        except Exception:  # noqa: BLE001 — fence-release callback failures must preserve a restrictive failure result.
            return False

    def _release_terminal_scope(self, request: OperationActionExecutionRequest) -> None:
        try:
            self._request_scope_release(request.request_id, request.operation_id)
        except Exception:  # noqa: BLE001, S110 — scope-release callback is best-effort after terminal persistence; stale scope is restrictive.
            # The operation is already durably terminal. A stale request binding
            # is restrictive and can be cleaned up by the request lifecycle.
            pass

    @staticmethod
    def _result(
        request: OperationActionExecutionRequest,
        status: OperationActionExecutionStatus,
        result_code: str,
    ) -> OperationActionExecutionResult:
        return OperationActionExecutionResult(
            operation_id=request.operation_id,
            action_id=request.action_id,
            status=status,
            result_code=result_code,
        )
