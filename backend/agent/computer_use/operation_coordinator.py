"""Request-fenced Operation proposal coordinator for ADR-080 CU-D.

This boundary canonicalizes untrusted proposals and creates only pending
user-approval records. It never approves, claims, dispatches or executes Actions.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Callable, Mapping

from agent.computer_use.approval_store import (
    ApprovalConflict,
    ComputerUseApprovalStore,
)
from agent.computer_use.action_descriptor_catalogue import DEFAULT_ACTION_DESCRIPTOR_CATALOGUE
from agent.computer_use.operation_terminal_verification import (
    OPERATION_TERMINAL_CONDITION_PROPERTIES,
)
from agent.computer_use.operation_models import (
    ComputerUseOperation,
    OperationValidationError,
)
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.core.request_state import RequestStateManager


class OperationCoordinatorError(ValueError):
    """An Operation proposal cannot be committed to the owning Session."""


class OperationCoordinator:
    """Canonicalize, persist and bind one Operation to the exact Session."""

    def __init__(
        self,
        *,
        request_state_manager: RequestStateManager,
        session_store: ComputerUseSessionStore,
        approval_store: ComputerUseApprovalStore,
        policy_version_resolver: Callable[[Mapping[str, Any]], str],
        allowed_action_types_resolver: Callable[[Mapping[str, Any]], set[str] | frozenset[str]],
        workspace_root_id_resolver: Callable[[Mapping[str, Any]], str],
        proposal_stager: Any,
    ) -> None:
        if not isinstance(request_state_manager, RequestStateManager):
            raise TypeError("request_state_manager must be a RequestStateManager")
        if not isinstance(session_store, ComputerUseSessionStore):
            raise TypeError("session_store must be a ComputerUseSessionStore")
        if not isinstance(approval_store, ComputerUseApprovalStore):
            raise TypeError("approval_store must be a ComputerUseApprovalStore")
        if not callable(policy_version_resolver):
            raise TypeError("policy_version_resolver must be trusted and callable")
        if not callable(allowed_action_types_resolver):
            raise TypeError("allowed_action_types_resolver must be trusted and callable")
        if not callable(workspace_root_id_resolver):
            raise TypeError("workspace_root_id_resolver must be trusted and callable")
        if not callable(getattr(proposal_stager, "prepare", None)):
            raise TypeError("proposal_stager must expose trusted prepare(proposal, request_id=...)")
        self._requests = request_state_manager
        self._sessions = session_store
        self._approvals = approval_store
        self._policy_version = policy_version_resolver
        self._allowed_action_types = allowed_action_types_resolver
        self._workspace_root_id = workspace_root_id_resolver
        self._proposal_stager = proposal_stager

    def propose(
        self,
        *,
        call: ProviderToolCall,
        proposal: Mapping[str, Any],
    ) -> dict[str, Any]:
        if not isinstance(call, ProviderToolCall) or call.tool_name != "propose_operation":
            raise TypeError("propose requires a validated propose_operation Tool Call")
        session = self._sessions.get(call.session_id)
        binding = self._binding(session, call, require_tool_slot=True)
        if session.get("active_operation_id") is not None:
            raise OperationCoordinatorError("Session already owns an active Operation")
        workspace_id = self._workspace_root_id(session)
        if not isinstance(workspace_id, str) or not workspace_id.strip():
            raise OperationCoordinatorError("Trusted Workspace identity is unavailable")
        # Confirm Request eligibility before the stager writes any request-owned payload.
        try:
            self._requests.run_computer_use_session_transition(
                binding["request_id"], session_binding=binding,
                transition=lambda _request: None,
            )
        except (RuntimeError, ValueError) as exc:
            raise OperationCoordinatorError("Operation proposal Request is no longer active") from exc
        idempotency_key = "operation-tool:" + hashlib.sha256(
            json.dumps(
                [call.session_id, call.iteration_id, call.provider_interaction_id,
                 call.tool_call_id],
                separators=(",", ":"), ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest()
        policy_version = self._policy_version(session)
        record = self._approvals.get_operation_by_idempotency_key(
            binding["request_id"], idempotency_key,
        )
        if record is not None:
            if (
                record.get("request_id") != binding["request_id"]
                or record.get("conversation_id") != binding["conversation_id"]
                or record.get("provider_id") != binding["provider_id"]
                or record.get("model_id") != binding["model_id"]
                or record.get("policy_version") != policy_version
                or record.get("status") != "awaiting_user_approval"
            ):
                raise OperationCoordinatorError("Idempotent Operation retry has a changed or terminal binding")
            envelope = record.get("envelope")
            scope = envelope.get("scope") if isinstance(envelope, Mapping) else None
            requested_action_types = set(scope.get("allowed_action_types", [])) if isinstance(scope, Mapping) else set()
        else:
            try:
                staged_proposal = self._proposal_stager.prepare(
                    proposal, request_id=binding["request_id"],
                )
                operation = ComputerUseOperation.from_proposal(
                    staged_proposal,
                    request_id=binding["request_id"],
                    conversation_id=binding["conversation_id"],
                    provider_id=binding["provider_id"],
                    model_id=binding["model_id"],
                    workspace_root_id=workspace_id,
                    policy_version=policy_version,
                )
            except (OperationValidationError, TypeError, ValueError) as exc:
                raise OperationCoordinatorError("Operation proposal failed canonical validation") from exc
            envelope = operation.to_dict()
            requested_action_types = set(envelope["scope"]["allowed_action_types"])
        self._validate_terminal_success_conditions(envelope)
        allowed_action_types = self._allowed_action_types(session)
        if (
            not isinstance(allowed_action_types, (set, frozenset))
            or not requested_action_types
            or not requested_action_types.issubset(allowed_action_types)
        ):
            raise OperationCoordinatorError("Operation Action scope exceeds the trusted effective policy")
        if record is None:
            try:
                record = self._approvals.create_operation(
                    operation, idempotency_key=idempotency_key,
                )
            except (ApprovalConflict, OSError, TypeError, ValueError) as exc:
                raise OperationCoordinatorError("Operation could not be durably proposed") from exc

        persisted_operation_id = record.get("operation_id")
        if not isinstance(persisted_operation_id, str) or len(persisted_operation_id) != 32:
            raise OperationCoordinatorError("Durable Operation identity is malformed")
        if not self._requests.bind_proposed_computer_use_operation(
            binding["request_id"],
            persisted_operation_id,
            conversation_id=binding["conversation_id"],
            provider_id=binding["provider_id"],
            model_id=binding["model_id"],
        ):
            self._approvals.cancel_unconsumed_operations_for_request(binding["request_id"])
            raise OperationCoordinatorError("Owning Request rejected the Operation proposal binding")

        def transition(_request: dict[str, Any]) -> dict[str, Any]:
            current = self._sessions.get(call.session_id)
            self._binding(current, call, require_tool_slot=True)
            self._sessions.record_event(
                call.session_id,
                expected_revision=current["revision"],
                event_type="ToolCallCompleted",
                payload={
                    "iteration_id": call.iteration_id,
                    "provider_interaction_id": call.provider_interaction_id,
                    "tool_call_id": call.tool_call_id,
                },
                idempotency_key=f"tool-call-completed:{call.tool_call_id}",
            )
            current = self._sessions.get(call.session_id)
            if current.get("active_operation_id") not in {None, persisted_operation_id}:
                raise OperationCoordinatorError("Session already owns another Operation")
            if current.get("active_operation_id") is None:
                self._sessions.record_event(
                    call.session_id,
                    expected_revision=current["revision"],
                    event_type="OperationProposed",
                    payload={"operation_id": persisted_operation_id},
                    idempotency_key=f"operation-proposed:{persisted_operation_id}",
                )
            return self._sessions.get(call.session_id)

        try:
            self._requests.run_computer_use_session_transition(
                binding["request_id"], session_binding=binding, transition=transition,
            )
        except (RuntimeError, ValueError, OSError) as exc:
            # A store read may fail after both Session events were committed.
            # Preserve the Request binding only when the durable Session proves
            # this Operation owns the pending-approval slot.
            try:
                latest = self._sessions.get(call.session_id)
            except Exception:
                latest = None
            if latest is None:
                raise OperationCoordinatorError(
                    "Operation proposal Session outcome is unavailable; reconciliation is required"
                ) from exc
            if (
                latest.get("active_operation_id") == persisted_operation_id
                and latest.get("status") == "waiting_approval"
            ):
                return {
                    "operation_id": record["operation_id"],
                    "approval_id": record["approval_id"],
                    "operation_digest": record["operation_digest"],
                    "status": record["status"],
                }
            try:
                self._approvals.cancel_unconsumed_operations_for_request(binding["request_id"])
            except Exception as cleanup_error:
                raise OperationCoordinatorError(
                    "Operation proposal fence failed and pending proposal cleanup is incomplete"
                ) from cleanup_error
            self._requests.rollback_proposed_computer_use_operation(
                binding["request_id"], persisted_operation_id,
            )
            raise OperationCoordinatorError("Operation proposal lost the Request/Session fence") from exc
        return {
            "operation_id": record["operation_id"],
            "approval_id": record["approval_id"],
            "operation_digest": record["operation_digest"],
            "status": record["status"],
        }

    @staticmethod
    def _validate_terminal_success_conditions(envelope: Any) -> None:
        """Reject success criteria not exactly covered by the trusted Action and terminal verifier catalogues."""
        intent = envelope.get("intent") if isinstance(envelope, Mapping) else None
        scope = envelope.get("scope") if isinstance(envelope, Mapping) else None
        conditions = intent.get("success_conditions") if isinstance(intent, Mapping) else None
        action_types = scope.get("allowed_action_types") if isinstance(scope, Mapping) else None
        if (
            not isinstance(conditions, list)
            or not conditions
            or not isinstance(action_types, list)
            or not action_types
            or any(not isinstance(item, str) for item in conditions)
            or len(set(conditions)) != len(conditions)
            or any(not isinstance(item, str) for item in action_types)
            or len(set(action_types)) != len(action_types)
        ):
            raise OperationCoordinatorError("Operation terminal success conditions are malformed")

        expected = []
        for action_type in action_types:
            descriptor = DEFAULT_ACTION_DESCRIPTOR_CATALOGUE.get(action_type)
            if (
                descriptor is None
                or descriptor.postcondition_id not in OPERATION_TERMINAL_CONDITION_PROPERTIES
            ):
                raise OperationCoordinatorError(
                    "Operation Action has no supported terminal-verifier postcondition"
                )
            expected.append(descriptor.postcondition_id)
        if (
            len(set(expected)) != len(expected)
            or len(conditions) != len(expected)
            or set(conditions) != set(expected)
        ):
            raise OperationCoordinatorError(
                "Operation success conditions do not exactly match trusted Action postconditions"
            )

    @staticmethod
    def _binding(
        session: Any, call: ProviderToolCall, *, require_tool_slot: bool,
    ) -> dict[str, str]:
        if (
            not isinstance(session, dict)
            or session.get("session_id") != call.session_id
            or session.get("status") != "active"
            or session.get("cancellation_state") != "not_cancelled"
            or session.get("active_iteration_id") != call.iteration_id
            or session.get("active_provider_interaction_id") != call.provider_interaction_id
            or (require_tool_slot and session.get("active_tool_call_id") != call.tool_call_id)
        ):
            raise OperationCoordinatorError("Operation proposal is not bound to the active Tool Call")
        binding = {
            "request_id": session.get("request_id"),
            "conversation_id": session.get("conversation_id"),
            "provider_id": session.get("provider_id"),
            "model_id": session.get("model_id"),
            "provider_fingerprint": session.get("provider_fingerprint"),
        }
        if any(not isinstance(value, str) or not value.strip() for value in binding.values()):
            raise OperationCoordinatorError("Session identity binding is incomplete")
        return binding
