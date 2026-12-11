"""Trusted, bounded consumer for admitted ADR-080 Provider Tool Calls.

Provider output is never an executable handler. A call must have a durable
admission receipt, resolve in the immutable Backend registry, and map to an
explicitly injected trusted handler. Side-effecting handlers must durably fence
ambiguous outcomes and return them as non-retryable reconciliation results.
"""
from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from agent.computer_use.action_descriptor_catalogue import (
    DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
)
from agent.computer_use.operation_coordinator import OperationCoordinator
from agent.computer_use.provider_tool_admission import ProviderToolAdmission
from agent.computer_use.provider_tool_contract import (
    PROVIDER_TOOL_SCHEMA_VERSION,
    ProviderToolCall,
    ProviderToolResult,
)
from agent.computer_use.provider_tool_definitions import (
    validate_reviewed_operation_proposal,
)
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry
from agent.computer_use.session_domain import canonical_json
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.core.request_state import RequestStateManager


class TrustedToolConsumerError(ValueError):
    """A Tool Call cannot cross the trusted consumer boundary."""


TRUSTED_TOOL_HANDLER_ERROR_CODES = frozenset({
    "unsupported_observation_tool",
    "session_binding_invalid",
    "observation_arguments_invalid",
    "observation_target_invalid",
    "observation_target_not_authorized",
    "request_identity_invalid",
    "request_authorization_state_unavailable",
    "request_not_active_for_observation",
    "task_target_manifest_unavailable",
    "task_target_manifest_invalid",
    "task_target_manifest_not_authorizing",
    "task_target_manifest_empty",
    "request_state_unavailable",
    "request_deadline_unavailable",
    "request_deadline_invalid",
    "fresh_ax_observation_unavailable",
    "observation_result_invalid",
})


class TrustedToolHandlerError(ValueError):
    """A trusted handler failure with a bounded, non-sensitive error code."""

    def __init__(self, error_code: str) -> None:
        if error_code not in TRUSTED_TOOL_HANDLER_ERROR_CODES:
            raise ValueError("Unrecognized trusted Tool handler error code")
        self.error_code = error_code
        super().__init__(error_code)


@dataclass(frozen=True, slots=True)
class TrustedToolHandlerResult:
    result: Mapping[str, Any]
    evidence_refs: tuple[str, ...] = ()
    operation_id: str | None = None
    status: str = "succeeded"
    retryable: bool = False
    requires_reconciliation: bool = False


ToolHandler = Callable[[ProviderToolCall, Mapping[str, Any]], TrustedToolHandlerResult]


class TrustedProviderToolConsumer:
    """Dispatch only explicitly registered trusted handlers for admitted calls."""

    def __init__(
        self,
        *,
        request_state_manager: RequestStateManager,
        session_store: ComputerUseSessionStore,
        schema_registry: ProviderToolSchemaRegistry,
        handlers: Mapping[str, ToolHandler] | None = None,
        operation_coordinator: OperationCoordinator | None = None,
    ) -> None:
        if not isinstance(request_state_manager, RequestStateManager):
            raise TypeError("request_state_manager must be a RequestStateManager")
        if not isinstance(session_store, ComputerUseSessionStore):
            raise TypeError("session_store must be a ComputerUseSessionStore")
        if not isinstance(schema_registry, ProviderToolSchemaRegistry):
            raise TypeError("schema_registry must be a ProviderToolSchemaRegistry")
        supplied = dict(handlers or {})
        if "propose_operation" in supplied:
            raise ValueError("propose_operation is reserved for the trusted OperationCoordinator")
        if any(
            not isinstance(name, str)
            or not callable(handler)
            or name not in {item["name"] for item in schema_registry.advertised_tools()}
            for name, handler in supplied.items()
        ):
            raise ValueError("Every trusted handler must match a registered Tool schema")
        self._requests = request_state_manager
        self._sessions = session_store
        self._registry = schema_registry
        if operation_coordinator is not None and not isinstance(operation_coordinator, OperationCoordinator):
            raise TypeError("operation_coordinator must be an OperationCoordinator")
        self._handlers = dict(supplied)
        self._operations = operation_coordinator

    def consume(
        self,
        *,
        call: ProviderToolCall,
        admission: ProviderToolAdmission,
    ) -> ProviderToolResult:
        if not isinstance(call, ProviderToolCall) or not isinstance(admission, ProviderToolAdmission):
            raise TypeError("A validated call and durable admission receipt are required")
        if (
            admission.session_id != call.session_id
            or admission.tool_call_id != call.tool_call_id
            or admission.call_sha256 != hashlib.sha256(canonical_json(call.to_dict())).hexdigest()
        ):
            raise TrustedToolConsumerError("Tool Call and durable admission receipt mismatch")
        try:
            self._registry.validate_call(call)
            session = self._sessions.get(call.session_id)
            binding = self._binding(session, call)
            request_state = self._requests.get(binding["request_id"])
            if (
                not isinstance(request_state, dict)
                or request_state.get("computer_use_enabled") is not True
                or request_state.get("status") not in {"running", "awaiting_computer_use"}
            ):
                raise TrustedToolConsumerError("Owning Request is not active")
            if call.tool_name == "propose_operation":
                if self._operations is None:
                    raise TrustedToolConsumerError("Operation Coordinator is not configured")
                arguments = call.to_dict()["arguments"]
                if set(arguments) != {"proposal"} or not isinstance(arguments["proposal"], Mapping):
                    raise TrustedToolConsumerError("Operation proposal arguments are invalid")
                try:
                    validate_reviewed_operation_proposal(arguments["proposal"])
                except ValueError as exc:
                    raise TrustedToolConsumerError("Operation proposal exceeds the reviewed Action/effect pairing") from exc
                # Success conditions are fixed Backend identifiers, never model prose.
                proposal = dict(arguments["proposal"])
                proposal["intent"] = {
                    **proposal["intent"],
                    "success_conditions": [
                        DEFAULT_ACTION_DESCRIPTOR_CATALOGUE.get(action_type).postcondition_id
                        for action_type in proposal["scope"]["allowed_action_types"]
                    ],
                }
                operation = self._operations.propose(call=call, proposal=proposal)
                outcome = TrustedToolHandlerResult(result={"operation": operation}, operation_id=operation["operation_id"])
                operation_already_completed = True
            else:
                handler = self._handlers.get(call.tool_name)
                if handler is None:
                    raise TrustedToolConsumerError("No trusted handler is registered for this Tool")
                outcome = handler(call, session)
                operation_already_completed = False
            if not isinstance(outcome, TrustedToolHandlerResult):
                raise TrustedToolConsumerError("Trusted handler returned an invalid result")
            result_payload = {
                "schema_version": PROVIDER_TOOL_SCHEMA_VERSION,
                "session_id": call.session_id,
                "iteration_id": call.iteration_id,
                "provider_interaction_id": call.provider_interaction_id,
                "tool_call_id": call.tool_call_id,
                "status": outcome.status,
                "result": dict(outcome.result),
                "evidence_refs": list(outcome.evidence_refs),
                "operation_id": outcome.operation_id,
                "retryable": outcome.retryable,
                "requires_reconciliation": outcome.requires_reconciliation,
            }
            # Validate the complete result before the durable ToolCallCompleted event.
            result = ProviderToolResult.from_untrusted(result_payload)
            if not operation_already_completed:
                terminal_event = (
                    "ToolCallCompleted"
                    if result.status == "succeeded"
                    else "ToolCallRejected"
                )
                self._record_terminal_event(
                    call,
                    binding,
                    terminal_event,
                    f"tool-call-terminal:{call.tool_call_id}",
                    result_status=result.status,
                    evidence_refs=tuple(result.to_dict()["evidence_refs"]),
                )
            return result
        except TrustedToolHandlerError as exc:
            self._reject_if_still_active(call)
            return self._result(
                call, "rejected", {"error_code": exc.error_code},
            )
        except TrustedToolConsumerError:
            self._reject_if_still_active(call)
            return self._result(call, "rejected", {"error_code": "trusted_tool_unavailable"})
        except (TypeError, ValueError, RuntimeError) as exc:
            logging.getLogger(__name__).warning(
                "COMPUTER_USE_TOOL_CALL_REJECTED tool=%s error=%s: %s cause=%r",
                call.tool_name, type(exc).__name__, exc, exc.__cause__,
            )
            self._reject_if_still_active(call)
            return self._result(call, "rejected", {"error_code": "tool_call_rejected"})
        except Exception:  # noqa: BLE001
            # A handler that may have started a side effect must catch its own
            # failure, durably fence UNKNOWN under its Worker Lease, and return an
            # explicit reconciliation result. This fallback is for pre-dispatch
            # rejection only; it never claims that a side effect succeeded.
            self._reject_if_still_active(call)
            return self._result(call, "rejected", {"error_code": "tool_handler_failed"})

    def _reject_if_still_active(self, call: ProviderToolCall) -> None:
        try:
            session = self._sessions.get(call.session_id)
            binding = self._binding(session, call)
            self._record_terminal_event(
                call, binding, "ToolCallRejected",
                f"tool-call-rejected:{call.tool_call_id}",
            )
        except (TypeError, ValueError, RuntimeError):
            return

    def _record_terminal_event(
        self,
        call: ProviderToolCall,
        binding: dict[str, str],
        event_type: str,
        idempotency_key: str,
        *,
        result_status: str = "rejected",
        evidence_refs: tuple[str, ...] = (),
    ) -> None:
        def transition(_request: dict[str, Any]) -> dict[str, Any]:
            current = self._sessions.get(call.session_id)
            self._binding(current, call)
            self._sessions.record_event(
                call.session_id,
                expected_revision=current["revision"],
                event_type=event_type,
                payload={
                    "iteration_id": call.iteration_id,
                    "provider_interaction_id": call.provider_interaction_id,
                    "tool_call_id": call.tool_call_id,
                    "tool_name": call.tool_name,
                    "result_status": result_status,
                    "evidence_refs": list(evidence_refs),
                    **(
                        {"application_id": call.to_dict()["arguments"].get("application_id")}
                        if call.tool_name == "observe_application"
                        else {}
                    ),
                },
                idempotency_key=idempotency_key,
            )
            return self._sessions.get(call.session_id)
        self._requests.run_computer_use_session_transition(
            binding["request_id"], session_binding=binding, transition=transition,
        )

    @staticmethod
    def _binding(session: Any, call: ProviderToolCall) -> dict[str, str]:
        if (
            not isinstance(session, dict)
            or session.get("session_id") != call.session_id
            or session.get("status") != "active"
            or session.get("cancellation_state") != "not_cancelled"
            or session.get("active_iteration_id") != call.iteration_id
            or session.get("active_provider_interaction_id") != call.provider_interaction_id
            or session.get("active_tool_call_id") != call.tool_call_id
        ):
            raise TrustedToolConsumerError("Tool Call no longer owns the active Session slot")
        binding = {
            "request_id": session.get("request_id"),
            "conversation_id": session.get("conversation_id"),
            "provider_id": session.get("provider_id"),
            "model_id": session.get("model_id"),
            "provider_fingerprint": session.get("provider_fingerprint"),
        }
        if any(not isinstance(value, str) or not value.strip() for value in binding.values()):
            raise TrustedToolConsumerError("Session identity binding is incomplete")
        return binding

    @staticmethod
    def _result(
        call: ProviderToolCall, status: str, result: dict[str, Any],
        *, retryable: bool = False, reconciliation: bool = False,
    ) -> ProviderToolResult:
        return ProviderToolResult.from_untrusted({
            "schema_version": PROVIDER_TOOL_SCHEMA_VERSION,
            "session_id": call.session_id,
            "iteration_id": call.iteration_id,
            "provider_interaction_id": call.provider_interaction_id,
            "tool_call_id": call.tool_call_id,
            "status": status,
            "result": result,
            "evidence_refs": [],
            "operation_id": None,
            "retryable": retryable,
            "requires_reconciliation": reconciliation,
        })
