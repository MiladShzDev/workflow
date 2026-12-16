"""Backend-owned builder for trusted durable Operation Action descriptors.

The default catalogue currently enables only reviewed application Actions.
Injected catalogues, target strategies and intent guards provide the extension
surface without making Provider metadata authoritative.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.computer_use.action_descriptor_catalogue import (
    DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    DEFAULT_TARGET_BINDING_STRATEGIES,
    ActionDescriptorCatalogue,
    TargetBindingStrategyRegistry,
    resolve_action_descriptor_spec,
)
from agent.computer_use.application_intent import (
    proposal_matches_focus_intent,
    proposal_matches_launch_intent,
    proposal_matches_semantic_click_intent,
    proposal_matches_semantic_tab_intent,
    proposal_matches_semantic_type_text_intent,
)
from agent.computer_use.models import ComputerUseAction, ComputerUseRequest
from agent.computer_use.operation_models import ComputerUseOperation


class ActionDescriptorBuildError(ValueError):
    """An Action cannot be represented by a trusted Operation descriptor."""


@dataclass(frozen=True, slots=True)
class TrustedOperationActionDescriptor:
    """Immutable, Backend-derived descriptor accepted by the Operation ledger."""

    action_type: str
    effect: str
    target_binding_ref: str
    content_binding_ref: str | None
    parameters_json: str
    preconditions: tuple[str, ...]
    postconditions: tuple[str, ...]

    @property
    def parameters(self) -> dict[str, Any]:
        return json.loads(self.parameters_json)

    def to_store_dict(self) -> dict[str, Any]:
        """Return a defensive, JSON-compatible projection for the durable store."""
        return {
            "action_type": self.action_type,
            "effect": self.effect,
            "target_binding_ref": self.target_binding_ref,
            "content_binding_ref": self.content_binding_ref,
            "parameters": self.parameters,
            "preconditions": list(self.preconditions),
            "postconditions": list(self.postconditions),
        }


def _reject(reason: str) -> None:
    raise ActionDescriptorBuildError(reason)


def _approved_visual_click_target(
    envelope: Mapping[str, Any],
    *,
    sequence: int,
    action_type: str,
    target: Any,
) -> Mapping[str, Any] | None:
    plan = envelope.get("action_plan")
    if (
        action_type != "CLICK"
        or type(sequence) is not int
        or sequence < 1
        or not isinstance(plan, list)
        or sequence > len(plan)
    ):
        return None
    entry = plan[sequence - 1]
    planned = entry.get("target") if isinstance(entry, Mapping) else None
    if (
        not isinstance(entry, Mapping)
        or entry.get("action_type") != action_type
        or not isinstance(planned, Mapping)
        or planned.get("kind") != "visual_point"
        or not isinstance(target, Mapping)
        or any(
            target.get(key) != planned.get(key)
            for key in (
                "application_id", "window_id", "ax_window_id",
                "image_width", "image_height", "window_frame",
                "x_pixel", "y_pixel",
            )
        )
    ):
        return None
    return planned


def _target_binding_ref(
    operation_id: str,
    action_type: str,
    strategy: str,
    target: Any,
) -> str:
    """Derive a deterministic, Operation-owned locator for a declared target kind."""
    if strategy == "application_target_v1":
        # Preserve the v1 durable descriptor digest for already-admitted
        # launch/focus Actions during a rolling deployment.
        payload = {
            "version": "myagent.computer-use-application-target.v1",
            "operation_id": operation_id,
            "action_type": action_type,
            "application": target,
        }
        canonical = json.dumps(
            payload, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
        return "application-target:v1:" + hashlib.sha256(canonical).hexdigest()
    if (
        not isinstance(strategy, str)
        or not strategy
        or strategy != strategy.strip()
        or len(strategy) > 64
    ):
        _reject("target_binding_strategy_unavailable")
    payload = {
        "version": "myagent.computer-use-target-binding.v1",
        "operation_id": operation_id,
        "action_type": action_type,
        "strategy": strategy,
        "target": target,
    }
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return "operation-target:v1:" + hashlib.sha256(canonical).hexdigest()


class ActionIntentGuardRegistry:
    """Immutable Backend-owned registry of semantic intent guards."""
    def __init__(self, guards: Mapping[str, Any]):
        if not isinstance(guards, Mapping) or not guards:
            raise ValueError("intent guards must be a non-empty mapping")
        normalized = {}
        for name, guard in guards.items():
            if not isinstance(name, str) or not name or name != name.strip() or not callable(guard):
                raise ValueError("intent guard registration is invalid")
            normalized[name] = guard
        self._guards = MappingProxyType(normalized)

    def matches(self, name: str, prompt: str, target: Any) -> bool:
        guard = self._guards.get(name)
        if guard is None:
            return False
        try:
            return guard(prompt, target) is True
        except Exception:  # noqa: BLE001 — injected intent guards must fail closed.
            return False


DEFAULT_ACTION_INTENT_GUARDS = ActionIntentGuardRegistry({
    "proposal_matches_launch_intent": proposal_matches_launch_intent,
    "proposal_matches_focus_intent": proposal_matches_focus_intent,
    "proposal_matches_semantic_click_intent": proposal_matches_semantic_click_intent,
    "proposal_matches_semantic_tab_intent": proposal_matches_semantic_tab_intent,
    "proposal_matches_semantic_type_text_intent": proposal_matches_semantic_type_text_intent,
})


def build_trusted_operation_action_descriptor(
    action: ActionRequest,
    *,
    operation_record: Mapping[str, Any],
    request_state: Mapping[str, Any],
    conversation_id: str,
    engine: Any,
    catalogue: ActionDescriptorCatalogue = DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    native_input: Any | None = None,
    target_strategies: TargetBindingStrategyRegistry = DEFAULT_TARGET_BINDING_STRATEGIES,
    intent_guards: ActionIntentGuardRegistry = DEFAULT_ACTION_INTENT_GUARDS,
    action_sequence: int | None = None,
) -> TrustedOperationActionDescriptor:
    """Build a descriptor from canonical ActionProtocol output and trusted state.

    Only Action types present in the injected trusted catalogue can be built.
    User approval of the digest-bound Operation replaces natural-language
    intent matching as the authorization check for its admitted Actions.
    """
    if not isinstance(action, ActionRequest):
        _reject("canonical_action_required")
    try:
        canonical = ActionProtocol.normalize_many_strict([action])
    except (TypeError, ValueError) as exc:
        raise ActionDescriptorBuildError("action_protocol_rejected") from exc
    if len(canonical) != 1 or canonical[0].name != "computer_use":
        _reject("unsupported_action_protocol_type")

    outer = canonical[0].parameters
    required_outer = {
        "action", "parameters", "timeout_seconds", "destructive",
        "confirmation_required",
    }
    if set(outer) != required_outer:
        _reject("computer_use_action_fields_invalid")
    try:
        action_type = ComputerUseAction(outer["action"])
    except (TypeError, ValueError):
        _reject("unsupported_computer_use_action")
    if action_type.name not in catalogue.action_types():
        _reject("action_not_catalogued")

    if (
        type(outer["timeout_seconds"]) is not int
        or not 1 <= outer["timeout_seconds"] <= 120
        or type(outer["destructive"]) is not bool
        or type(outer["confirmation_required"]) is not bool
        or not isinstance(outer["parameters"], dict)
    ):
        _reject("computer_use_action_envelope_invalid")

    parameters = deepcopy(outer["parameters"])
    spec = resolve_action_descriptor_spec(
        action_type.name, parameters, catalogue=catalogue, strategies=target_strategies
    )
    if spec is None:
        _reject("action_descriptor_spec_unavailable")
    if outer["timeout_seconds"] > spec.max_timeout_seconds:
        _reject("computer_use_action_timeout_exceeds_descriptor")
    requires_confirmation = spec.risk_class in {"high", "critical"}
    if (
        outer["destructive"] is not requires_confirmation
        or outer["confirmation_required"] is not requires_confirmation
    ):
        _reject("action_risk_confirmation_contract_mismatch")

    if not isinstance(operation_record, Mapping) or not isinstance(request_state, Mapping):
        _reject("trusted_context_missing")
    if operation_record.get("status") not in {"approved", "executing"}:
        _reject("operation_not_active_for_action_admission")

    envelope = operation_record.get("envelope")
    if not isinstance(envelope, Mapping):
        _reject("operation_envelope_invalid")
    operation_id = operation_record.get("operation_id")
    operation_digest = operation_record.get("operation_digest")
    policy_version = operation_record.get("policy_version")
    if (
        not isinstance(operation_id, str)
        or len(operation_id) != 32
        or any(char not in "0123456789abcdef" for char in operation_id)
        or not isinstance(operation_digest, str)
        or len(operation_digest) != 64
        or not isinstance(policy_version, str)
    ):
        _reject("operation_identity_invalid")
    if not ComputerUseOperation.verify_digest(
        envelope, policy_version=policy_version, expected_digest=operation_digest
    ):
        _reject("operation_digest_invalid")
    if getattr(engine, "policy_version", None) != policy_version:
        _reject("effective_policy_drift")

    request_id = operation_record.get("request_id")
    record_conversation_id = operation_record.get("conversation_id")
    provider_id = operation_record.get("provider_id")
    model_id = operation_record.get("model_id")
    if (
        not isinstance(request_id, str)
        or not isinstance(record_conversation_id, str)
        or conversation_id != record_conversation_id
        or not isinstance(provider_id, str)
        or not isinstance(model_id, str)
        or request_state.get("request_id") != request_id
        or request_state.get("status") != "awaiting_computer_use"
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("provider") != provider_id
        or request_state.get("computer_use_model_id") != model_id
    ):
        _reject("request_operation_identity_mismatch")

    if action_type.name not in getattr(engine, "allowed_operation_action_types", frozenset()):
        _reject("action_not_supported_by_effective_policy_and_adapter")
    capabilities = frozenset(getattr(engine, "operation_capabilities", ()))
    risk_classes = frozenset(getattr(engine, "operation_risk_classes", ()))
    if native_input is not None:
        native_methods = (
            "click_for_operation", "press_key_for_operation", "type_text_for_operation",
        )
        if not all(callable(getattr(native_input, name, None)) for name in native_methods):
            _reject("trusted_native_input_adapter_incomplete")
        native_capabilities = getattr(native_input, "operation_capabilities", ())
        native_risk_classes = getattr(native_input, "operation_risk_classes", ())
        if (
            not isinstance(native_capabilities, (tuple, list))
            or not native_capabilities
            or any(
                not isinstance(value, str) or not value or value != value.strip()
                or len(value) > 128
                for value in native_capabilities
            )
            or not isinstance(native_risk_classes, (tuple, list))
            or not native_risk_classes
            or any(value not in {"low", "medium", "high", "critical"} for value in native_risk_classes)
        ):
            _reject("trusted_native_input_declaration_invalid")
        capabilities = capabilities.union(native_capabilities)
        risk_classes = risk_classes.union(native_risk_classes)
    if (
        spec.adapter_operation == "visual_click"
        and not callable(getattr(native_input, "click_visual_for_operation", None))
    ):
        _reject("trusted_visual_click_adapter_unavailable")
    if action_sequence is None:
        ledger = operation_record.get("action_ledger")
        action_sequence = len(ledger) + 1 if isinstance(ledger, list) else 1
    if type(action_sequence) is not int or action_sequence < 1:
        _reject("action_sequence_invalid")
    if spec.adapter_operation == "visual_click":
        visual_policy = envelope.get("visual_observation")
        if (
            not isinstance(visual_policy, Mapping)
            or visual_policy.get("local_capture_allowed") is not True
            or visual_policy.get("remote_provider_disclosure_allowed") is not False
            or _approved_visual_click_target(
                envelope,
                sequence=action_sequence,
                action_type=action_type.name,
                target=parameters.get(spec.target_parameter),
            ) is None
        ):
            _reject("visual_click_target_not_bound_to_approved_action_plan")
    if (
        not set(spec.required_capabilities).issubset(capabilities)
        or spec.risk_class not in risk_classes
        or (spec.cancellation_required and getattr(engine, "supports_cancellation", False) is not True)
    ):
        _reject("action_runtime_capability_or_cancellation_unavailable")

    try:
        request = ComputerUseRequest(
            action=action_type,
            parameters=parameters,
            timeout_seconds=outer["timeout_seconds"],
            destructive=False,
            confirmation_required=False,
        )
        validator = getattr(engine, "validate_proposal_request", None)
        if not callable(validator) or validator(request) is not None:
            _reject("computer_use_engine_validation_failed")
    except (TypeError, ValueError) as exc:
        if isinstance(exc, ActionDescriptorBuildError):
            raise
        raise ActionDescriptorBuildError("computer_use_engine_validation_failed") from exc

    target = parameters if spec.target_parameter == "$self" else parameters.get(spec.target_parameter)
    approval_id = operation_record.get("approval_id")
    if (
        not isinstance(approval_id, str)
        or len(approval_id) != 32
        or any(char not in "0123456789abcdef" for char in approval_id)
    ):
        _reject("operation_approval_binding_missing")

    scope = envelope.get("scope")
    intent = envelope.get("intent")
    if not isinstance(scope, Mapping) or not isinstance(intent, Mapping):
        _reject("operation_scope_or_intent_invalid")
    if action_type is ComputerUseAction.TYPE_TEXT:
        bindings = envelope.get("content_bindings")
        allowed_types = scope.get("allowed_action_types")
        allowed_effects = scope.get("allowed_effects")
        success_conditions = intent.get("success_conditions")
        if (
            not isinstance(allowed_types, list)
            or "TYPE_TEXT" not in allowed_types
            or not isinstance(allowed_effects, list)
            or "ui.type_text" not in allowed_effects
            or type(scope.get("max_action_count")) is not int
            or scope["max_action_count"] < len(allowed_types)
            or not isinstance(success_conditions, list)
            or "target_contains_approved_text" not in success_conditions
            or not isinstance(bindings, list)
            or len(bindings) != 1
        ):
            _reject("type_text_requires_approved_exact_content_binding")
        binding = bindings[0]
        if (
            not isinstance(binding, Mapping)
            or set(binding) != {"content_id", "media_type", "encoding", "byte_length", "sha256", "binding_mode"}
            or not isinstance(binding.get("content_id"), str)
            or not binding.get("content_id")
            or binding.get("media_type") != "text/plain"
            or binding.get("encoding") != "utf-8"
            or binding.get("binding_mode") != "exact"
            or type(binding.get("byte_length")) is not int
            or not 1 <= binding["byte_length"] <= 40
            or not isinstance(binding.get("sha256"), str)
            or len(binding["sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in binding["sha256"])
        ):
            _reject("type_text_exact_content_binding_invalid")
    scope_identity = target_strategies.scope_identity(spec.target_binding_strategy, target)
    scope_values = scope.get(spec.target_scope_field)
    if spec.target_kind == "semantic_element" and (
        not isinstance(scope_values, list) or len(scope_values) != 1
        or scope.get("allowed_paths") != []
    ):
        _reject("semantic_action_requires_one_application_and_no_workspace_paths")
    if (
        action_type.name not in scope.get("allowed_action_types", [])
        or spec.effect not in scope.get("allowed_effects", [])
        or not isinstance(scope_values, list)
        or scope_identity not in scope_values
        or spec.postcondition_id not in intent.get("success_conditions", [])
    ):
        _reject("action_outside_approved_operation_envelope")

    return TrustedOperationActionDescriptor(
        action_type=action_type.name,
        effect=spec.effect,
        target_binding_ref=_target_binding_ref(
            operation_id, action_type.name, spec.target_binding_strategy, target
        ),
        content_binding_ref=None,
        parameters_json=json.dumps(
            parameters, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ),
        preconditions=tuple(spec.precondition_ids) + (
            "operation_approval_bound_to_digest",
        ),
        postconditions=(spec.postcondition_id,),
    )
