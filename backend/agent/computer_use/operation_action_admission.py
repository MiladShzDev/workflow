"""Atomic Operation Action admission coordinator.

This is an internal Backend seam. It validates and durably claims one Action
under the RequestStateManager cancellation fence, but never dispatches it.
The caller must retain the fence until a trusted terminal outcome is recorded.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.computer_use.action_descriptor_builder import (
    ActionDescriptorBuildError,
    build_trusted_operation_action_descriptor,
)
from agent.computer_use.action_descriptor_catalogue import (
    DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    ActionDescriptorCatalogue,
)
from agent.computer_use.approval_store import (
    ApprovalConflict,
    ApprovalNotFound,
    ComputerUseApprovalStore,
)
from agent.computer_use.models import ComputerUseAction


@dataclass(frozen=True, slots=True)
class OperationActionAdmissionResult:
    success: bool
    status: str
    action: dict[str, Any] | None = None
    reason: str | None = None


def admit_operation_action(
    action: ActionRequest | dict[str, Any],
    *,
    operation_id: str,
    approval_id: str,
    expected_digest: str,
    request_id: str,
    conversation_id: str,
    idempotency_key: str,
    request_manager: Any,
    approval_store: ComputerUseApprovalStore,
    conversation_id_for_request: Callable[[str], str | None],
    engine: Any,
    native_input: Any | None = None,
    catalogue: ActionDescriptorCatalogue = DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
) -> OperationActionAdmissionResult:
    """Validate, persist and fence one Operation Action admission atomically.

    The manager lock serializes this complete callback with request cancellation.
    A durable ledger claim whose request-fence persistence fails is immediately
    transitioned to unknown; it is never returned as executable work.
    """
    if not isinstance(catalogue, ActionDescriptorCatalogue):
        raise TypeError("catalogue must be a trusted ActionDescriptorCatalogue")
    try:
        canonical = ActionProtocol.normalize_many_strict([action])
        if len(canonical) != 1 or canonical[0].name != "computer_use":
            return OperationActionAdmissionResult(False, "rejected", reason="unsupported_action")
    except (TypeError, ValueError):
        return OperationActionAdmissionResult(False, "rejected", reason="action_protocol_rejected")

    def claim() -> dict[str, Any]:
        state = request_manager.get(request_id)
        if not isinstance(state, dict):
            raise TypeError("request_state_unavailable")
        if conversation_id_for_request(request_id) != conversation_id:
            raise ValueError("request_conversation_mismatch")

        record = approval_store.get_operation(operation_id)
        if record is None:
            raise ApprovalNotFound(operation_id)
        if (
            record.get("approval_id") != approval_id
            or record.get("request_id") != request_id
            or record.get("conversation_id") != conversation_id
        ):
            raise ApprovalConflict("operation_approval_identity_mismatch")
        try:
            action_type = ComputerUseAction(
                canonical[0].parameters["action"]
            ).name
        except (KeyError, TypeError, ValueError):
            return {"admission_rejected": "unsupported_computer_use_action"}
        envelope = record.get("envelope")
        scope = envelope.get("scope") if isinstance(envelope, dict) else None
        planned_types = scope.get("allowed_action_types") if isinstance(scope, dict) else None
        ledger = record.get("action_ledger")
        if not isinstance(planned_types, list) or not isinstance(ledger, list):
            raise ApprovalConflict("operation_action_plan_invalid")
        replay = next(
            (
                item for item in ledger
                if isinstance(item, dict) and item.get("idempotency_key") == idempotency_key
            ),
            None,
        )
        if replay is not None:
            if replay.get("action_type") != action_type:
                raise ApprovalConflict("operation_action_idempotency_key_reused")
            sequence = replay.get("sequence")
        elif len(ledger) >= len(planned_types) or planned_types[len(ledger)] != action_type:
            raise ApprovalConflict("operation_action_order_mismatch")
        else:
            sequence = len(ledger) + 1

        descriptor = build_trusted_operation_action_descriptor(
            canonical[0],
            operation_record=record,
            request_state=state,
            conversation_id=conversation_id,
            engine=engine,
            native_input=native_input,
            catalogue=catalogue,
            action_sequence=sequence,
        )
        spec = catalogue.get(descriptor.action_type)
        if spec is None:
            raise ActionDescriptorBuildError("action_descriptor_spec_unavailable")
        entry = approval_store.admit_operation_action(
            operation_id,
            approval_id=approval_id,
            expected_digest=expected_digest,
            request_id=request_id,
            conversation_id=conversation_id,
            action=descriptor.to_store_dict(),
            idempotency_key=idempotency_key,
            required_prior_action_types=spec.required_prior_action_types,
        )
        if entry.get("status") == "admitted":
            return {"action_id": entry["action_id"], "entry": entry}
        # A terminal idempotent replay must not reacquire a live execution fence.
        return {"idempotent_replay": True, "entry": entry}

    try:
        admitted, value = request_manager.run_if_operation_action_active(
            request_id, operation_id, claim
        )
    except ApprovalNotFound:
        return OperationActionAdmissionResult(False, "not_found", reason="operation_not_found")
    except ApprovalConflict as exc:
        return OperationActionAdmissionResult(False, "conflict", reason=str(exc))
    except ActionDescriptorBuildError as exc:
        return OperationActionAdmissionResult(False, "rejected", reason=str(exc))
    except (TypeError, ValueError, OSError) as exc:
        return OperationActionAdmissionResult(False, "rejected", reason=str(exc))

    if admitted:
        if isinstance(value, dict) and value.get("idempotent_replay") is True:
            return OperationActionAdmissionResult(
                True, "idempotent_replay", action=value.get("entry")
            )
        if isinstance(value, dict) and isinstance(value.get("entry"), dict):
            return OperationActionAdmissionResult(
                True, "admitted", action=value["entry"]
            )
        return OperationActionAdmissionResult(
            False, "rejected", reason="admission_result_invalid"
        )

    if isinstance(value, dict) and value.get("admission_persistence_failed") is True:
        claim_record = value.get("claim")
        if isinstance(claim_record, dict):
            # RequestStateManager returns the claim callback result. The
            # admission callback wraps the durable ledger entry under "entry";
            # unwrap it before transitioning the already-persisted claim.
            nested_entry = claim_record.get("entry")
            if isinstance(nested_entry, dict):
                claim_record = nested_entry
            action_id = claim_record.get("action_id")
            action_digest = claim_record.get("action_digest")
            if isinstance(action_id, str) and isinstance(action_digest, str):
                try:
                    approval_store.record_operation_action_outcome(
                        operation_id,
                        action_id=action_id,
                        expected_action_digest=action_digest,
                        outcome="unknown",
                        verified=False,
                    )
                except (ApprovalConflict, ApprovalNotFound, KeyError, TypeError, ValueError, OSError):
                    # The durable claim remains non-executable and startup recovery
                    # will conservatively mark any still-admitted entry unknown.
                    pass
        return OperationActionAdmissionResult(
            False, "unknown", reason="request_admission_fence_persistence_failed"
        )

    reason = value.get("admission_rejected") if isinstance(value, dict) else None
    return OperationActionAdmissionResult(
        False, "rejected", reason=reason or "request_admission_rejected"
    )
