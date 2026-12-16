from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from agent.domain.recovery import (
    MAX_REQUEST_ID_LENGTH,
    RecoveryDecision,
    RecoveryStrategy,
)


MAX_INTEGRATION_ATTEMPT_INDEX = 16


def _text(value: str, field_name: str, max_length: int | None = None) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if max_length is not None and len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


class RecoveryIntegrationStrategy(StrEnum):
    NONE = "none"
    RETRY = "retry"
    REPLAN = "replan"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class ProviderRetryRequest:
    """Provider-neutral retry intent consumed by the Phase 14 boundary."""

    request_id: str
    mission_id: str
    project_id: str
    task_id: str
    next_attempt_index: int
    reason: str

    def __post_init__(self) -> None:
        _text(self.request_id, "retry.request_id", MAX_REQUEST_ID_LENGTH)
        _text(self.mission_id, "retry.mission_id")
        _text(self.project_id, "retry.project_id")
        _text(self.task_id, "retry.task_id")
        if not isinstance(self.next_attempt_index, int) or isinstance(
            self.next_attempt_index, bool
        ):
            raise ValueError("retry.next_attempt_index must be an integer")
        if not 0 <= self.next_attempt_index < MAX_INTEGRATION_ATTEMPT_INDEX:
            raise ValueError("retry.next_attempt_index is outside the integration bound")
        _text(self.reason, "retry.reason")


@dataclass(frozen=True, slots=True)
class TaskReplanRequest:
    """Bounded replan intent consumed by the Phase 13 planner boundary."""

    request_id: str
    mission_id: str
    project_id: str
    task_id: str
    replan_attempt: int
    reason: str

    def __post_init__(self) -> None:
        _text(self.request_id, "replan.request_id", MAX_REQUEST_ID_LENGTH)
        _text(self.mission_id, "replan.mission_id")
        _text(self.project_id, "replan.project_id")
        _text(self.task_id, "replan.task_id")
        if not isinstance(self.replan_attempt, int) or isinstance(
            self.replan_attempt, bool
        ):
            raise ValueError("replan.replan_attempt must be an integer")
        if not 1 <= self.replan_attempt <= MAX_INTEGRATION_ATTEMPT_INDEX:
            raise ValueError("replan.replan_attempt is outside the integration bound")
        _text(self.reason, "replan.reason")


@dataclass(frozen=True, slots=True)
class RecoveryIntegrationDecision:
    strategy: RecoveryIntegrationStrategy
    request_id: str
    mission_id: str
    project_id: str
    task_id: str
    recovery: RecoveryDecision
    retry: ProviderRetryRequest | None = None
    replan: TaskReplanRequest | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.strategy, RecoveryIntegrationStrategy):
            raise ValueError("integration.strategy must be a RecoveryIntegrationStrategy")
        _text(self.request_id, "integration.request_id", MAX_REQUEST_ID_LENGTH)
        _text(self.mission_id, "integration.mission_id")
        _text(self.project_id, "integration.project_id")
        _text(self.task_id, "integration.task_id")
        if not isinstance(self.recovery, RecoveryDecision):
            raise ValueError("integration.recovery must be a RecoveryDecision")
        if (
            self.request_id != self.recovery.request_id
            or self.mission_id != self.recovery.mission_id
            or self.project_id != self.recovery.project_id
            or self.task_id != self.recovery.task_id
        ):
            raise ValueError("integration identity must match recovery decision")
        if self.strategy is RecoveryIntegrationStrategy.RETRY and (
            self.retry is None or self.replan is not None
        ):
            raise ValueError("retry integration requires only a retry request")
        if self.strategy is RecoveryIntegrationStrategy.REPLAN and (
            self.replan is None or self.retry is not None
        ):
            raise ValueError("replan integration requires only a replan request")
        if self.strategy in {
            RecoveryIntegrationStrategy.NONE,
            RecoveryIntegrationStrategy.BLOCKED,
        } and (self.retry is not None or self.replan is not None):
            raise ValueError("terminal integration cannot carry dispatch requests")


class RecoveryIntegrationBoundary:
    """Translate recovery intent into Phase 14/13 requests without executing them."""

    def integrate(
        self,
        decision: RecoveryDecision,
        *,
        next_attempt_index: int | None = None,
        replan_attempt: int | None = None,
    ) -> RecoveryIntegrationDecision:
        if not isinstance(decision, RecoveryDecision):
            raise ValueError("decision must be a RecoveryDecision")

        if decision.strategy is RecoveryStrategy.RETRY:
            if next_attempt_index is None:
                raise ValueError("next_attempt_index is required for retry integration")
            retry = ProviderRetryRequest(
                request_id=decision.request_id,
                mission_id=decision.mission_id,
                project_id=decision.project_id,
                task_id=decision.task_id,
                next_attempt_index=next_attempt_index,
                reason=decision.reason,
            )
            return RecoveryIntegrationDecision(
                strategy=RecoveryIntegrationStrategy.RETRY,
                request_id=decision.request_id,
                mission_id=decision.mission_id,
                project_id=decision.project_id,
                task_id=decision.task_id,
                recovery=decision,
                retry=retry,
            )

        if decision.strategy is RecoveryStrategy.REPLAN:
            if replan_attempt is None:
                raise ValueError("replan_attempt is required for replan integration")
            replan = TaskReplanRequest(
                request_id=decision.request_id,
                mission_id=decision.mission_id,
                project_id=decision.project_id,
                task_id=decision.task_id,
                replan_attempt=replan_attempt,
                reason=decision.reason,
            )
            return RecoveryIntegrationDecision(
                strategy=RecoveryIntegrationStrategy.REPLAN,
                request_id=decision.request_id,
                mission_id=decision.mission_id,
                project_id=decision.project_id,
                task_id=decision.task_id,
                recovery=decision,
                replan=replan,
            )

        strategy = (
            RecoveryIntegrationStrategy.NONE
            if decision.strategy is RecoveryStrategy.NONE
            else RecoveryIntegrationStrategy.BLOCKED
        )
        return RecoveryIntegrationDecision(
            strategy=strategy,
            request_id=decision.request_id,
            mission_id=decision.mission_id,
            project_id=decision.project_id,
            task_id=decision.task_id,
            recovery=decision,
        )
