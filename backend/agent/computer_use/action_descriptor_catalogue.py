"""Versioned, fail-closed catalogue for Operation Action descriptor semantics.

This catalogue is deliberately metadata-only. Resolving an entry does not admit,
authorize, bind, or execute an Action; callers must still perform trusted intent,
policy, freshness, envelope-scope and request-admission checks.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping


ACTION_DESCRIPTOR_CATALOGUE_VERSION = "myagent.computer-use-action-descriptor.v1"


@dataclass(frozen=True, slots=True)
class ActionDescriptorSpec:
    """Backend-owned semantic metadata for one narrowly supported Action."""

    action_type: str
    effect: str
    parameter_keys: frozenset[str]
    target_kind: str
    target_parameter: str
    intent_guard: str
    postcondition_id: str
    verifier_source: str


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
    ),
})

_DENIED_ACTIONS = frozenset({
    "RUN_PROCESS",
    "CLOSE_APPLICATION",
    "READ_SCREEN",
})


def resolve_action_descriptor_spec(
    action_type: str,
    parameters: Mapping[str, object],
) -> ActionDescriptorSpec | None:
    """Return canonical metadata only for exact, bounded catalogue inputs.

    Unknown, denied, malformed, or not-yet-reviewed actions return None. This
    function intentionally does not accept Provider-authored effect, target,
    precondition, postcondition, verifier, or binding claims.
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
    if (
        not isinstance(target, str)
        or not target
        or target != target.strip()
        or len(target) > 256
        or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in target)
    ):
        return None
    return spec


def catalogue_action_types() -> frozenset[str]:
    """Return the closed set of currently catalogued Action type names."""
    return frozenset(_CATALOGUE)
