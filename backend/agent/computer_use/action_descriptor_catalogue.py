"""Versioned, fail-closed catalogue for durable Operation Action semantics.

The catalogue is backend-owned metadata, not an execution registry supplied by
the Provider. Each entry declares the target binding strategy, scope dimension,
adapter operation, required capabilities, risk, cancellation and independent
postcondition contract. Admission and execution still revalidate all of them.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from types import MappingProxyType

ACTION_DESCRIPTOR_CATALOGUE_VERSION = "myagent.computer-use-action-descriptor.v3"
_CONDITION_ID = re.compile(r"^[a-z][a-z0-9_]{0,127}$")
_RISK_CLASSES = frozenset({"low", "medium", "high", "critical"})


@dataclass(frozen=True, slots=True)
class ActionDescriptorSpec:
    """Immutable backend contract for one durable Operation Action."""

    action_type: str
    effect: str
    parameter_keys: frozenset[str]
    target_kind: str
    target_parameter: str
    intent_guard: str
    postcondition_id: str
    verifier_source: str
    target_binding_strategy: str = "application_target_v1"
    target_scope_field: str = "application_targets"
    scope_identity_field: str = "application"
    adapter_operation: str = ""
    required_capabilities: tuple[str, ...] = ("ui.application.control",)
    risk_class: str = "low"
    cancellation_required: bool = True
    max_timeout_seconds: int = 30
    precondition_ids: tuple[str, ...] = (
        "request_active",
        "effective_policy_allows_action",
        "target_revalidated_before_dispatch",
    )
    required_prior_action_types: tuple[str, ...] = ()
    fixed_parameter_values: tuple[tuple[str, str], ...] = ()


_CATALOGUE = MappingProxyType({
    "LAUNCH_APPLICATION": ActionDescriptorSpec(
        action_type="LAUNCH_APPLICATION",
        effect="application.launch",
        parameter_keys=frozenset({"application"}),
        target_kind="application",
        target_parameter="application",
        intent_guard="proposal_matches_launch_intent",
        postcondition_id="application_running",
        verifier_source="trusted_macos_application_state_receipt",
        adapter_operation="launch_application",
        required_capabilities=("ui.application.control",),
        risk_class="low",
        max_timeout_seconds=30,
        precondition_ids=("request_active", "effective_policy_allows_action"),
        required_prior_action_types=(),
    ),
    "FOCUS_APPLICATION": ActionDescriptorSpec(
        action_type="FOCUS_APPLICATION",
        effect="application.focus",
        parameter_keys=frozenset({"application"}),
        target_kind="application",
        target_parameter="application",
        intent_guard="proposal_matches_focus_intent",
        postcondition_id="application_focused",
        verifier_source="trusted_macos_application_state_receipt",
        adapter_operation="focus_application",
        required_capabilities=("ui.application.control",),
        risk_class="low",
        max_timeout_seconds=30,
        precondition_ids=("request_active", "effective_policy_allows_action"),
        required_prior_action_types=("LAUNCH_APPLICATION",),
    ),
})

_DENIED_ACTIONS = frozenset({
    "RUN_PROCESS",
    "CLOSE_APPLICATION",
    "READ_SCREEN",
})


def _valid_fixed_parameter_values(value: object, parameter_keys: frozenset[str]) -> bool:
    if not isinstance(value, tuple):
        return False
    seen: set[str] = set()
    for item in value:
        if not isinstance(item, tuple) or len(item) != 2:
            return False
        key, expected = item
        if (
            not _valid_normalized_text(key, maximum=64)
            or key not in parameter_keys
            or key in seen
            or not _valid_normalized_text(expected, maximum=128)
        ):
            return False
        seen.add(key)
    return True


def _valid_normalized_text(value: object, *, maximum: int = 256) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and value == value.strip()
        and len(value) <= maximum
        and not any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
    )


def _valid_operation_binding(value: object) -> bool:
    if not isinstance(value, Mapping) or set(value) != {
        "binding_ref", "application_id", "target_kind"
    }:
        return False
    binding_ref = value.get("binding_ref")
    if not _valid_normalized_text(binding_ref, maximum=128):
        return False
    match = re.fullmatch(
        r"(semantic-target|visual-target):v1:[0-9a-f]{64}",
        binding_ref,
    )
    expected_target_kind = (
        "semantic_element"
        if match is not None and match.group(1) == "semantic-target"
        else "visual_point"
    )
    return (
        match is not None
        and _valid_normalized_text(value.get("application_id"), maximum=255)
        and re.fullmatch(r"[A-Za-z0-9.-]{1,255}", value["application_id"]) is not None
        and value.get("target_kind") == expected_target_kind
    )


def _valid_semantic_action_target(value: object) -> bool:
    """Validate the minimal request-owned locator needed to re-resolve a semantic AX target."""
    if not isinstance(value, Mapping) or set(value) != {
        "observation_ref", "application_id", "window_id", "element_id"
    }:
        return False
    application_id = value.get("application_id")
    return (
        _valid_normalized_text(value.get("observation_ref"), maximum=256)
        and _valid_normalized_text(application_id, maximum=255)
        and re.fullmatch(r"[A-Za-z0-9.-]{1,255}", application_id) is not None
        and _valid_normalized_text(value.get("window_id"), maximum=256)
        and _valid_normalized_text(value.get("element_id"), maximum=256)
    )


def _valid_visual_semantic_action_target(value: object) -> bool:
    required = {
        "evidence_ref", "observation_ref", "application_id", "window_id",
        "ax_window_id", "image_width", "image_height", "window_frame",
        "x_pixel", "y_pixel",
    }
    if not isinstance(value, Mapping) or set(value) != required:
        return False
    application_id = value.get("application_id")
    frame = value.get("window_frame")
    return (
        _valid_normalized_text(value.get("evidence_ref"), maximum=128)
        and _valid_normalized_text(value.get("observation_ref"), maximum=128)
        and _valid_normalized_text(application_id, maximum=255)
        and re.fullmatch(r"[A-Za-z0-9.-]{1,255}", application_id) is not None
        and type(value.get("window_id")) is int and 1 <= value["window_id"] <= 0xffffffff
        and _valid_normalized_text(value.get("ax_window_id"), maximum=256)
        and type(value.get("image_width")) is int and 1 <= value["image_width"] <= 4096
        and type(value.get("image_height")) is int and 1 <= value["image_height"] <= 4096
        and value["image_width"] * value["image_height"] <= 4_194_304
        and type(value.get("x_pixel")) is int and 0 <= value["x_pixel"] < value["image_width"]
        and type(value.get("y_pixel")) is int and 0 <= value["y_pixel"] < value["image_height"]
        and isinstance(frame, Mapping)
        and set(frame) == {"x", "y", "width", "height"}
        and all(
            type(frame.get(key)) in {int, float}
            and abs(float(frame[key])) <= 100_000
            for key in ("x", "y")
        )
        and all(
            type(frame.get(key)) in {int, float}
            and 0 < float(frame[key]) <= 100_000
            for key in ("width", "height")
        )
    )


def _valid_workspace_path(value: object) -> bool:
    if not _valid_normalized_text(value, maximum=512):
        return False
    path = PurePosixPath(value)
    return (
        not path.is_absolute()
        and value != "."
        and "\\" not in value
        and all(part not in {"", ".", ".."} for part in value.split("/"))
        and str(path) == value
    )


@dataclass(frozen=True, slots=True)
class TargetBindingStrategy:
    """Trusted validator and scope projection for one target strategy."""
    validator: object
    scope_identity: object

    def __post_init__(self):
        if not callable(self.validator) or not callable(self.scope_identity):
            raise TypeError("target strategy callbacks must be callable")


class TargetBindingStrategyRegistry:
    """Immutable Backend-owned extension point for target strategies."""
    def __init__(self, strategies: Mapping[str, TargetBindingStrategy]):
        if not isinstance(strategies, Mapping) or not strategies:
            raise ValueError("target strategies must be a non-empty mapping")
        normalized = {}
        for name, strategy in strategies.items():
            if not _valid_normalized_text(name, maximum=64) or not isinstance(strategy, TargetBindingStrategy):
                raise ValueError("target strategy registration is invalid")
            normalized[name] = strategy
        self._strategies = MappingProxyType(normalized)

    def validate(self, name: str, target: object) -> bool:
        strategy = self._strategies.get(name)
        if strategy is None:
            return False
        try:
            return strategy.validator(target) is True
        except Exception:  # noqa: BLE001 - untrusted strategy callbacks must fail closed
            return False

    def scope_identity(self, name: str, target: object):
        strategy = self._strategies.get(name)
        if strategy is None:
            return None
        try:
            return strategy.scope_identity(target)
        except Exception:  # noqa: BLE001 - untrusted strategy callbacks must fail closed
            return None


DEFAULT_TARGET_BINDING_STRATEGIES = TargetBindingStrategyRegistry({
    "application_target_v1": TargetBindingStrategy(_valid_normalized_text, lambda target: target),
    "operation_binding_v1": TargetBindingStrategy(
        _valid_operation_binding,
        lambda target: target.get("application_id") if isinstance(target, Mapping) else None,
    ),
    "semantic_action_target_v1": TargetBindingStrategy(
        _valid_semantic_action_target,
        lambda target: target.get("application_id") if isinstance(target, Mapping) else None,
    ),
    "visual_semantic_action_target_v1": TargetBindingStrategy(
        _valid_visual_semantic_action_target,
        lambda target: target.get("application_id") if isinstance(target, Mapping) else None,
    ),
    "workspace_path_v1": TargetBindingStrategy(_valid_workspace_path, lambda target: target),
})


class ActionDescriptorCatalogue:
    """Immutable injectable catalogue; extension requires trusted Backend code."""
    def __init__(self, specs: Mapping[str, ActionDescriptorSpec]):
        if not isinstance(specs, Mapping) or not specs:
            raise ValueError("Action catalogue must be a non-empty mapping")
        normalized = {}
        for name, spec in specs.items():
            if (
                not _valid_normalized_text(name, maximum=64)
                or not isinstance(spec, ActionDescriptorSpec)
                or spec.action_type != name
                or not isinstance(spec.parameter_keys, frozenset)
                or any(not _valid_normalized_text(key, maximum=64) for key in spec.parameter_keys)
                or not _valid_normalized_text(spec.effect, maximum=128)
                or not _valid_normalized_text(spec.target_kind, maximum=64)
                or not _valid_normalized_text(spec.target_parameter, maximum=64)
                or not _valid_normalized_text(spec.intent_guard, maximum=128)
                or not isinstance(spec.postcondition_id, str)
                or not _CONDITION_ID.fullmatch(spec.postcondition_id)
                or not _valid_normalized_text(spec.target_binding_strategy, maximum=64)
                or not _valid_normalized_text(spec.target_scope_field, maximum=64)
                or not _valid_normalized_text(spec.scope_identity_field, maximum=64)
                or type(spec.cancellation_required) is not bool
                or not spec.parameter_keys
                or (
                    spec.target_parameter != "$self"
                    and spec.target_parameter not in spec.parameter_keys
                )
                or not isinstance(spec.precondition_ids, tuple)
                or not spec.precondition_ids
                or any(not _valid_normalized_text(item, maximum=128) for item in spec.precondition_ids)
                or len(set(spec.precondition_ids)) != len(spec.precondition_ids)
                or not isinstance(spec.required_prior_action_types, tuple)
                or any(
                    not _valid_normalized_text(item, maximum=64) or item == name
                    for item in spec.required_prior_action_types
                )
                or len(set(spec.required_prior_action_types)) != len(spec.required_prior_action_types)
                or not _valid_fixed_parameter_values(spec.fixed_parameter_values, spec.parameter_keys)
                or not _valid_normalized_text(spec.adapter_operation, maximum=64)
                or not _valid_normalized_text(spec.verifier_source, maximum=128)
                or not isinstance(spec.required_capabilities, tuple)
                or not spec.required_capabilities
                or any(not _valid_normalized_text(item, maximum=128) for item in spec.required_capabilities)
                or len(set(spec.required_capabilities)) != len(spec.required_capabilities)
                or not _valid_normalized_text(spec.risk_class, maximum=64)
                or spec.risk_class not in _RISK_CLASSES
                or type(spec.max_timeout_seconds) is not int
                or not 1 <= spec.max_timeout_seconds <= 120
            ):
                raise ValueError("Action descriptor spec registration is invalid")
            normalized[name] = spec

        for name, spec in normalized.items():
            if any(dependency not in normalized for dependency in spec.required_prior_action_types):
                raise ValueError("Action descriptor prerequisite references an unknown Action")

        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(name: str) -> None:
            if name in visiting:
                raise ValueError("Action descriptor prerequisites contain a cycle")
            if name in visited:
                return
            visiting.add(name)
            for dependency in normalized[name].required_prior_action_types:
                visit(dependency)
            visiting.remove(name)
            visited.add(name)

        for name in normalized:
            visit(name)
        self._specs = MappingProxyType(normalized)

    def action_types(self) -> frozenset[str]:
        return frozenset(self._specs)

    def get(self, action_type: str) -> ActionDescriptorSpec | None:
        return self._specs.get(action_type)

    def resolve(self, action_type: str, parameters: Mapping[str, object], *, strategies=DEFAULT_TARGET_BINDING_STRATEGIES):
        if not isinstance(action_type, str) or action_type != action_type.strip() or action_type in _DENIED_ACTIONS or not isinstance(parameters, Mapping):
            return None
        spec = self._specs.get(action_type)
        if spec is None or set(parameters) != spec.parameter_keys:
            return None
        if any(parameters.get(key) != expected for key, expected in spec.fixed_parameter_values):
            return None
        target = parameters if spec.target_parameter == "$self" else parameters.get(spec.target_parameter)
        return spec if strategies.validate(spec.target_binding_strategy, target) else None


DEFAULT_ACTION_DESCRIPTOR_CATALOGUE = ActionDescriptorCatalogue(_CATALOGUE)

# Candidate descriptors are used by tests and the local acceptance harness only.
BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE = ActionDescriptorCatalogue({
    **_CATALOGUE,
    "CLICK": ActionDescriptorSpec(
        action_type="CLICK", effect="ui.checkbox.toggle",
        parameter_keys=frozenset({"target"}), target_kind="semantic_element",
        target_parameter="target", intent_guard="proposal_matches_semantic_click_intent",
        postcondition_id="checkbox_state_toggled",
        verifier_source="trusted_macos_semantic_ui_postcondition",
        target_binding_strategy="semantic_action_target_v1",
        target_scope_field="application_targets", scope_identity_field="application",
        adapter_operation="semantic_click",
        required_capabilities=("ui.application.control", "ui.native.input"),
        risk_class="medium", max_timeout_seconds=15,
        precondition_ids=("request_active", "effective_policy_allows_action", "target_revalidated_before_dispatch"),
    ),
    "PRESS_KEY": ActionDescriptorSpec(
        action_type="PRESS_KEY", effect="ui.press_key.tab",
        parameter_keys=frozenset({"target", "key"}), target_kind="semantic_element",
        target_parameter="target", intent_guard="proposal_matches_semantic_tab_intent",
        postcondition_id="focus_moved_to_other_control",
        verifier_source="trusted_macos_semantic_ui_postcondition",
        target_binding_strategy="semantic_action_target_v1",
        target_scope_field="application_targets", scope_identity_field="application",
        adapter_operation="semantic_tab",
        required_capabilities=("ui.application.control", "ui.native.input"),
        risk_class="medium", max_timeout_seconds=15,
        precondition_ids=("request_active", "effective_policy_allows_action", "target_revalidated_before_dispatch"),
        fixed_parameter_values=(("key", "tab"),),
    ),
    "TYPE_TEXT": ActionDescriptorSpec(
        action_type="TYPE_TEXT", effect="ui.type_text",
        parameter_keys=frozenset({"observation_ref", "application_id", "window_id", "element_id"}),
        target_kind="semantic_element", target_parameter="$self",
        intent_guard="proposal_matches_semantic_type_text_intent",
        postcondition_id="target_contains_approved_text",
        verifier_source="trusted_macos_approved_text_readback",
        target_binding_strategy="semantic_action_target_v1",
        target_scope_field="application_targets", scope_identity_field="application",
        adapter_operation="semantic_type_text",
        required_capabilities=("ui.application.control", "ui.native.input"),
        risk_class="medium", max_timeout_seconds=15,
        precondition_ids=("request_active", "effective_policy_allows_action", "target_revalidated_before_dispatch"),
    ),
})

# Visual CLICK remains a candidate-only contract. Its point is mapped by the
# trusted native helper to one unique AX checkbox and verified through the
# existing independent AX postcondition verifier. It is not in production.
BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE = ActionDescriptorCatalogue({
    **_CATALOGUE,
    "CLICK": ActionDescriptorSpec(
        action_type="CLICK", effect="ui.checkbox.toggle",
        parameter_keys=frozenset({"target"}), target_kind="semantic_element",
        target_parameter="target", intent_guard="proposal_matches_semantic_click_intent",
        postcondition_id="checkbox_state_toggled",
        verifier_source="trusted_macos_semantic_ui_postcondition",
        target_binding_strategy="visual_semantic_action_target_v1",
        target_scope_field="application_targets", scope_identity_field="application",
        adapter_operation="visual_click",
        required_capabilities=("ui.application.control", "ui.native.input"),
        risk_class="medium", max_timeout_seconds=15,
        precondition_ids=("request_active", "effective_policy_allows_action", "target_revalidated_before_dispatch"),
    ),
})

DEFAULT_ACTION_DESCRIPTOR_CATALOGUE = ActionDescriptorCatalogue(_CATALOGUE)


def resolve_action_descriptor_spec(
    action_type: str,
    parameters: Mapping[str, object],
    *,
    catalogue: ActionDescriptorCatalogue = DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    strategies: TargetBindingStrategyRegistry = DEFAULT_TARGET_BINDING_STRATEGIES,
) -> ActionDescriptorSpec | None:
    """Resolve trusted metadata and validate its declared target strategy."""
    return catalogue.resolve(action_type, parameters, strategies=strategies)


def catalogue_action_types(catalogue: ActionDescriptorCatalogue = DEFAULT_ACTION_DESCRIPTOR_CATALOGUE) -> frozenset[str]:
    return catalogue.action_types()


def catalogue_action_specs(catalogue: ActionDescriptorCatalogue = DEFAULT_ACTION_DESCRIPTOR_CATALOGUE) -> tuple[ActionDescriptorSpec, ...]:
    return tuple(catalogue.get(name) for name in sorted(catalogue.action_types()))
