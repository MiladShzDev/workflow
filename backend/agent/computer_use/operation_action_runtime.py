"""Trusted, extensible runtime bindings for durable Computer Use Actions.

The catalogue describes an Action. This registry supplies the separately
trusted policy, capability, target revalidation, adapter and verifier bindings.
Provider data can never register or mutate these bindings.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Callable, Mapping

from agent.actions.models import ActionRequest, ActionResult
from agent.computer_use.operation_action_context import OperationActionTrustedContext
from agent.computer_use.action_descriptor_catalogue import (
    ActionDescriptorCatalogue,
    DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    ActionDescriptorSpec,
    catalogue_action_specs,
)
from agent.computer_use.models import ComputerUseAction, ComputerUseRequest


@dataclass(frozen=True, slots=True)
class OperationActionRuntimeBinding:
    adapter_operation: str
    verifier_source: str
    adapter_id: str
    capabilities: frozenset[str]
    risk_classes: frozenset[str]
    max_timeout_seconds: int
    supports_cancellation: bool
    authorize: Callable[[ActionDescriptorSpec, Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]], bool]
    revalidate_target: Callable[[ActionDescriptorSpec, Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]], bool]
    dispatch: Callable[[ActionRequest], ActionResult]
    verify: Callable[[Any], Any]

    def __post_init__(self) -> None:
        for name in ("adapter_operation", "verifier_source", "adapter_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or value != value.strip() or len(value) > 128:
                raise ValueError(f"{name} must be normalized bounded text")
        if (
            not isinstance(self.capabilities, frozenset) or not self.capabilities
            or any(not isinstance(value, str) or not value or value != value.strip() or len(value) > 128 for value in self.capabilities)
        ):
            raise ValueError("runtime capabilities must be a normalized non-empty immutable set")
        if (
            not isinstance(self.risk_classes, frozenset) or not self.risk_classes
            or any(value not in {"low", "medium", "high", "critical"} for value in self.risk_classes)
        ):
            raise ValueError("runtime risk classes must be a supported immutable set")
        if type(self.max_timeout_seconds) is not int or not 1 <= self.max_timeout_seconds <= 120:
            raise ValueError("runtime timeout ceiling is invalid")
        if type(self.supports_cancellation) is not bool:
            raise ValueError("runtime cancellation declaration must be boolean")
        for callback in (self.authorize, self.revalidate_target, self.dispatch, self.verify):
            if not callable(callback):
                raise TypeError("runtime callbacks must be callable")


class OperationActionRuntimeRegistry:
    """Immutable registry keyed by the spec's adapter operation."""

    def __init__(self, bindings: tuple[OperationActionRuntimeBinding, ...]):
        if not isinstance(bindings, tuple) or not bindings:
            raise ValueError("runtime bindings must be a non-empty immutable tuple")
        by_operation = {}
        for binding in bindings:
            if not isinstance(binding, OperationActionRuntimeBinding):
                raise TypeError("runtime binding has an invalid type")
            key = (binding.adapter_operation, binding.verifier_source)
            if key in by_operation:
                raise ValueError("adapter/verifier runtime pair is already registered")
            by_operation[key] = binding
        self._bindings = MappingProxyType(by_operation)

    def resolve(self, spec: ActionDescriptorSpec) -> OperationActionRuntimeBinding | None:
        if not isinstance(spec, ActionDescriptorSpec):
            return None
        binding = self._bindings.get((spec.adapter_operation, spec.verifier_source))
        if binding is None:
            return None
        if not set(spec.required_capabilities).issubset(binding.capabilities):
            return None
        if spec.risk_class not in binding.risk_classes:
            return None
        if spec.cancellation_required and not binding.supports_cancellation:
            return None
        if spec.max_timeout_seconds > binding.max_timeout_seconds:
            return None
        return binding

    @classmethod
    def from_trusted_dependencies(
        cls,
        *,
        action_executor: Any,
        engine: Any,
        verifier: Any,
        native_input: Any | None = None,
        catalogue: ActionDescriptorCatalogue = DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    ) -> "OperationActionRuntimeRegistry":
        """Compose spec-driven bindings from trusted Backend dependencies."""
        dispatch = getattr(action_executor, "execute", None)
        def dispatch_admitted_action(request: ActionRequest):
            """Keep TYPE_TEXT on the canonical executor but require its Backend context."""
            parameters = getattr(request, "parameters", None)
            action_name = parameters.get("action") if isinstance(parameters, Mapping) else None
            if action_name == ComputerUseAction.TYPE_TEXT.value:
                if not isinstance(getattr(request, "trusted_context", None), OperationActionTrustedContext):
                    return ActionResult(False, "Trusted Operation text context is required")
            return dispatch(request)

        if not callable(dispatch):
            raise TypeError("trusted ActionExecutor must expose execute(request)")
        if not callable(getattr(engine, "validate_request", None)) or not callable(
            getattr(engine, "validate_proposal_request", None)
        ):
            raise TypeError("ComputerUseEngine validation API is unavailable")
        if not callable(getattr(verifier, "verify", None)):
            raise TypeError("independent verifier must expose verify(request)")
        capabilities = frozenset(getattr(engine, "operation_capabilities", ()))
        risk_classes = frozenset(getattr(engine, "operation_risk_classes", ()))
        if native_input is not None:
            # Native dispatch capability is sourced from the separately trusted
            # input adapter, never inferred from the read-only AX verifier.
            native_methods = (
                "click_for_operation", "press_key_for_operation",
                "type_text_for_operation",
            )
            if not all(callable(getattr(native_input, name, None)) for name in native_methods):
                raise TypeError("trusted native-input adapter is incomplete")
            capabilities = capabilities.union(getattr(native_input, "operation_capabilities", ()))
            risk_classes = risk_classes.union(getattr(native_input, "operation_risk_classes", ()))
        cancellation = getattr(engine, "supports_cancellation", False) is True
        adapter_id = getattr(engine, "adapter_id", None)
        if not capabilities or not risk_classes or not isinstance(adapter_id, str):
            raise ValueError("trusted adapter has no durable Action execution capability declaration")

        bindings = []
        registered_pairs = set()
        for spec in catalogue_action_specs(catalogue):
            if spec.adapter_operation == "visual_click" and not callable(
                getattr(native_input, "click_visual_for_operation", None)
            ):
                continue
            runtime_pair = (spec.adapter_operation, spec.verifier_source)
            if runtime_pair in registered_pairs:
                continue
            registered_pairs.add(runtime_pair)

            def build_request(current_spec: ActionDescriptorSpec, descriptor: Mapping[str, Any]):
                action = ComputerUseAction[current_spec.action_type]
                parameters = descriptor.get("parameters")
                if not isinstance(parameters, Mapping):
                    raise ValueError("trusted descriptor parameters are invalid")
                requires_confirmation = current_spec.risk_class in {"high", "critical"}
                return ComputerUseRequest(
                    action=action,
                    parameters=dict(parameters),
                    timeout_seconds=current_spec.max_timeout_seconds,
                    destructive=requires_confirmation,
                    confirmation_required=requires_confirmation,
                )

            def authorize(current_spec, operation, request_state, descriptor, _build=build_request):
                try:
                    return engine.validate_request(_build(current_spec, descriptor)) is None
                except Exception:
                    return False

            def revalidate(current_spec, operation, request_state, descriptor, _build=build_request):
                try:
                    return engine.validate_proposal_request(_build(current_spec, descriptor)) is None
                except Exception:
                    return False

            # Resolve the verifier method at invocation time. Capturing a bound
            # method here would freeze the service entry point and bypass trusted
            # runtime instrumentation/replacement performed after composition.
            def verify_outcome(request, _verifier=verifier):
                return _verifier.verify(request)

            bindings.append(OperationActionRuntimeBinding(
                adapter_operation=spec.adapter_operation,
                verifier_source=spec.verifier_source,
                adapter_id=adapter_id,
                capabilities=capabilities,
                risk_classes=risk_classes,
                max_timeout_seconds=120,
                supports_cancellation=cancellation,
                authorize=authorize,
                revalidate_target=revalidate,
                dispatch=dispatch_admitted_action,
                verify=verify_outcome,
            ))
        return cls(tuple(bindings))
