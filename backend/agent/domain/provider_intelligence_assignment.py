"""Provider assignment and structured Intelligence result boundaries for Phase 19 Batch 6."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping

from agent.providers.routing import RoutingDecision

MAX_ASSIGNMENT_ID_LENGTH = 256
MAX_RESULT_TEXT_LENGTH = 32_000
MAX_RESULT_REASON_LENGTH = 1_000


def _text(value: Any, field: str, maximum: int = MAX_ASSIGNMENT_ID_LENGTH) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    if len(value) > maximum:
        raise ValueError(f"{field} exceeds maximum length")
    return value


@dataclass(frozen=True, slots=True)
class IntelligenceAssignment:
    """Immutable binding of a Task/Intelligence request to an already-selected provider."""

    task_id: str
    request_id: str
    provider_id: str
    routing_decision: RoutingDecision

    def __post_init__(self) -> None:
        _text(self.task_id, "assignment.task_id")
        _text(self.request_id, "assignment.request_id")
        _text(self.provider_id, "assignment.provider_id")
        if not isinstance(self.routing_decision, RoutingDecision):
            raise ValueError("assignment.routing_decision must be a RoutingDecision")
        if self.routing_decision.task_id != self.task_id:
            raise ValueError("routing decision task_id must match assignment")
        if self.routing_decision.selected_provider_id != self.provider_id:
            raise ValueError("assignment provider must match routing decision")


class IntelligenceAssignmentBoundary:
    """Fail-closed admission; provider selection remains owned by TaskRouter."""

    @staticmethod
    def assign(
        *,
        task_id: str,
        request_id: str,
        routing_decision: RoutingDecision,
    ) -> IntelligenceAssignment:
        if not isinstance(routing_decision, RoutingDecision):
            raise ValueError("routing_decision must be a RoutingDecision")
        if routing_decision.selected_provider_id is None:
            raise ValueError("cannot assign an unroutable task")
        return IntelligenceAssignment(
            task_id=task_id,
            request_id=request_id,
            provider_id=routing_decision.selected_provider_id,
            routing_decision=routing_decision,
        )


@dataclass(frozen=True, slots=True)
class StructuredIntelligenceResult:
    """Canonical, non-executable result envelope returned from assigned intelligence."""

    task_id: str
    request_id: str
    provider_id: str
    success: bool
    result: str
    actions: tuple[Mapping[str, Any], ...] = ()
    semantic: Mapping[str, Any] | None = None
    metadata: Mapping[str, Any] | None = None
    reason: str = ""

    def __post_init__(self) -> None:
        _text(self.task_id, "result.task_id")
        _text(self.request_id, "result.request_id")
        _text(self.provider_id, "result.provider_id")
        if type(self.success) is not bool:
            raise ValueError("result.success must be a boolean")
        if not isinstance(self.result, str):
            raise ValueError("result.result must be a string")
        if len(self.result) > MAX_RESULT_TEXT_LENGTH:
            raise ValueError("result.result exceeds maximum length")
        if not isinstance(self.reason, str) or len(self.reason) > MAX_RESULT_REASON_LENGTH:
            raise ValueError("result.reason exceeds maximum length")
        if self.success and self.reason:
            raise ValueError("successful result must not carry a reason")
        if not self.success and not self.reason.strip():
            raise ValueError("failed result requires a reason")

        normalized_actions: list[Mapping[str, Any]] = []
        for action in tuple(self.actions):
            if not isinstance(action, Mapping):
                raise ValueError("result.actions must contain mappings")
            normalized_actions.append(MappingProxyType(dict(action)))
        object.__setattr__(self, "actions", tuple(normalized_actions))

        for field_name in ("semantic", "metadata"):
            value = getattr(self, field_name)
            if value is not None:
                if not isinstance(value, Mapping):
                    raise ValueError(f"result.{field_name} must be a mapping")
                object.__setattr__(self, field_name, MappingProxyType(dict(value)))


class StructuredIntelligenceResultBoundary:
    """Fail-closed canonicalization of untrusted provider/runtime envelopes."""

    @staticmethod
    def from_mapping(
        *,
        assignment: IntelligenceAssignment,
        raw_result: Mapping[str, Any],
    ) -> StructuredIntelligenceResult:
        if not isinstance(assignment, IntelligenceAssignment):
            raise ValueError("assignment must be an IntelligenceAssignment")
        if not isinstance(raw_result, Mapping):
            raise ValueError("raw_result must be a mapping")

        for key in ("provider", "request_id", "success", "result", "actions"):
            if key not in raw_result:
                raise ValueError(f"raw_result.{key} is required")
        if raw_result["provider"] != assignment.provider_id:
            raise ValueError("raw_result.provider does not match assignment")
        if raw_result["request_id"] != assignment.request_id:
            raise ValueError("raw_result.request_id does not match assignment")

        return StructuredIntelligenceResult(
            task_id=assignment.task_id,
            request_id=assignment.request_id,
            provider_id=assignment.provider_id,
            success=raw_result["success"],
            result=raw_result["result"],
            actions=tuple(raw_result["actions"]),
            semantic=raw_result.get("semantic"),
            metadata=raw_result.get("metadata"),
            reason=raw_result.get("reason", ""),
        )
