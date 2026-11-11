"""Versioned, fail-closed catalogue for durable Operation Action semantics.

The catalogue is backend-owned metadata, not an execution registry supplied by
the Provider. Each entry declares the target binding strategy, scope dimension,
adapter operation, required capabilities, risk, cancellation and independent
postcondition contract. Admission and execution still revalidate all of them.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
from types import MappingProxyType
from typing import Mapping


ACTION_DESCRIPTOR_CATALOGUE_VERSION = "myagent.computer-use-action-descriptor.v1"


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
    required_capabilities: tuple[str, ...] = ("ui.accessibility",)
    risk_class: str = "low"
    cancellation_required: bool = True
    max_timeout_seconds: int = 30
    precondition_ids: tuple[str, ...] = (
        "request_active",
        "effective_policy_allows_action",
        "target_revalidated_before_dispatch",
    )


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
        required_capabilities=("ui.accessibility",),
        risk_class="low",
        max_timeout_seconds=30,
        precondition_ids=("request_active", "effective_policy_allows_action"),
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
        required_capabilities=("ui.accessibility",),
        risk_class="low",
        max_timeout_seconds=30,
        precondition_ids=("request_active", "effective_policy_allows_action"),
    ),
})

_DENIED_ACTIONS = frozenset({
    "RUN_PROCESS",
    "CLOSE_APPLICATION",
    "READ_SCREEN",
})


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
    return (
        _valid_normalized_text(value.get("binding_ref"), maximum=256)
        and str(value.get("binding_ref")).startswith(
            ("semantic-target:v1:", "visual-target:v1:")
        )
        and _valid_normalized_text(value.get("application_id"), maximum=256)
        and value.get("target_kind") in {"semantic_element", "visual_point"}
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


def resolve_action_descriptor_spec(
    action_type: str,
    parameters: Mapping[str, object],
) -> ActionDescriptorSpec | None:
    """Resolve exact backend metadata and validate the declared target shape.

    Provider-supplied effect, scope, target binding, policy, verifier and
    precondition metadata are never accepted. Structured target references are
    opaque Backend-issued Operation bindings, not Provider-authored selectors.
    """
    if (
        not isinstance(action_type, str)
        or action_type != action_type.strip()
        or action_type in _DENIED_ACTIONS
        or not isinstance(parameters, Mapping)
    ):
        return None
    spec = _CATALOGUE.get(action_type)
    if spec is None or set(parameters) != spec.parameter_keys:
        return None
    target = parameters.get(spec.target_parameter)
    if spec.target_binding_strategy == "application_target_v1":
        valid_target = _valid_normalized_text(target)
    elif spec.target_binding_strategy == "operation_binding_v1":
        valid_target = _valid_operation_binding(target)
    elif spec.target_binding_strategy == "workspace_path_v1":
        valid_target = _valid_workspace_path(target)
    else:
        return None
    return spec if valid_target else None


def catalogue_action_types() -> frozenset[str]:
    """Return the closed set of currently catalogued Action type names."""
    return frozenset(_CATALOGUE)
