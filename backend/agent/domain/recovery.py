from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from agent.domain.diagnosis import DiagnosisCategory, DiagnosisResult


MAX_RECOVERY_ATTEMPTS = 16
MAX_RETRY_ATTEMPTS = 8
MAX_REPLAN_ATTEMPTS = 8
MAX_MISSION_RECOVERY_ATTEMPTS = 32
MAX_RECOVERY_REASON_LENGTH = 256
MAX_REQUEST_ID_LENGTH = 128


def _text(value: str, field_name: str, max_length: int | None = None) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if max_length is not None and len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


class RecoveryStrategy(StrEnum):
    NONE = "none"
    RETRY = "retry"
    REPLAN = "replan"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class RecoveryPolicy:
    max_recovery_attempts: int = 3
    max_retry_attempts: int = 2
    max_replan_attempts: int = 1
    max_mission_recovery_attempts: int = 4
    allow_retry: bool = True
    allow_replan: bool = True

    def __post_init__(self) -> None:
        for field_name, value, maximum in (
            ("max_recovery_attempts", self.max_recovery_attempts, MAX_RECOVERY_ATTEMPTS),
            ("max_retry_attempts", self.max_retry_attempts, MAX_RETRY_ATTEMPTS),
            ("max_replan_attempts", self.max_replan_attempts, MAX_REPLAN_ATTEMPTS),
            (
                "max_mission_recovery_attempts",
                self.max_mission_recovery_attempts,
                MAX_MISSION_RECOVERY_ATTEMPTS,
            ),
        ):
            if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= maximum:
                raise ValueError(f"{field_name} is outside its bounded range")
        if self.max_retry_attempts > self.max_recovery_attempts:
            raise ValueError("max_retry_attempts cannot exceed max_recovery_attempts")
        if self.max_replan_attempts > self.max_recovery_attempts:
            raise ValueError("max_replan_attempts cannot exceed max_recovery_attempts")
        if self.max_mission_recovery_attempts < self.max_recovery_attempts:
            raise ValueError(
                "max_mission_recovery_attempts cannot be lower than max_recovery_attempts"
            )
        if not isinstance(self.allow_retry, bool) or not isinstance(self.allow_replan, bool):
            raise ValueError("allow_retry and allow_replan must be bool")


@dataclass(frozen=True, slots=True)
class RecoveryBudgetConsumption:
    recovery_attempts: int = 0
    retry_attempts: int = 0
    replan_attempts: int = 0
    mission_recovery_attempts: int = 0

    def __post_init__(self) -> None:
        for field_name, value in (
            ("recovery_attempts", self.recovery_attempts),
            ("retry_attempts", self.retry_attempts),
            ("replan_attempts", self.replan_attempts),
            ("mission_recovery_attempts", self.mission_recovery_attempts),
        ):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(f"{field_name} must be non-negative")
        if self.retry_attempts > self.recovery_attempts:
            raise ValueError("retry_attempts cannot exceed recovery_attempts")
        if self.replan_attempts > self.recovery_attempts:
            raise ValueError("replan_attempts cannot exceed recovery_attempts")


@dataclass(frozen=True, slots=True)
class RecoveryInput:
    diagnosis: DiagnosisResult
    budget_consumption: RecoveryBudgetConsumption = RecoveryBudgetConsumption()

    def __post_init__(self) -> None:
        if not isinstance(self.diagnosis, DiagnosisResult):
            raise ValueError("recovery.diagnosis must be a DiagnosisResult")
        if not isinstance(self.budget_consumption, RecoveryBudgetConsumption):
            raise ValueError("recovery.budget_consumption must be RecoveryBudgetConsumption")


@dataclass(frozen=True, slots=True)
class RecoveryDecision:
    strategy: RecoveryStrategy
    request_id: str
    mission_id: str
    project_id: str
    task_id: str
    reason: str
    budget_consumption: RecoveryBudgetConsumption
    provider_id: None = None

    def __post_init__(self) -> None:
        if not isinstance(self.strategy, RecoveryStrategy):
            raise ValueError("recovery.strategy must be a RecoveryStrategy")
        _text(self.request_id, "recovery.request_id", MAX_REQUEST_ID_LENGTH)
        _text(self.mission_id, "recovery.mission_id")
        _text(self.project_id, "recovery.project_id")
        _text(self.task_id, "recovery.task_id")
        _text(self.reason, "recovery.reason", MAX_RECOVERY_REASON_LENGTH)
        if not isinstance(self.budget_consumption, RecoveryBudgetConsumption):
            raise ValueError("recovery.budget_consumption must be RecoveryBudgetConsumption")
        if self.provider_id is not None:
            raise ValueError("RecoveryDecision cannot select a provider")


class RecoveryManager:
    """Pure bounded recovery decision boundary; never selects providers or mutates state."""

    def decide(self, recovery: RecoveryInput, *, policy: RecoveryPolicy | None = None) -> RecoveryDecision:
        if not isinstance(recovery, RecoveryInput):
            raise ValueError("recovery must be a RecoveryInput")
        policy = policy or RecoveryPolicy()
        if not isinstance(policy, RecoveryPolicy):
            raise ValueError("policy must be a RecoveryPolicy")

        diagnosis = recovery.diagnosis
        consumed = recovery.budget_consumption
        if consumed.recovery_attempts >= policy.max_recovery_attempts:
            return self._blocked(recovery, "recovery_attempt_budget_exhausted")
        if consumed.mission_recovery_attempts >= policy.max_mission_recovery_attempts:
            return self._blocked(recovery, "mission_recovery_attempt_budget_exhausted")

        if diagnosis.category is DiagnosisCategory.NONE:
            return self._decision(recovery, RecoveryStrategy.NONE, "no_recovery_required")

        if diagnosis.category in {
            DiagnosisCategory.CANCELLED,
            DiagnosisCategory.EXECUTION_BLOCKED,
            DiagnosisCategory.VERIFICATION_BLOCKED,
            DiagnosisCategory.DIAGNOSIS_BLOCKED,
        }:
            return self._blocked(recovery, "recovery_not_safe_for_terminal_block")

        if policy.allow_retry and consumed.retry_attempts < policy.max_retry_attempts:
            return self._decision(
                recovery,
                RecoveryStrategy.RETRY,
                "retry_budget_available",
                recovery_attempts=consumed.recovery_attempts + 1,
                retry_attempts=consumed.retry_attempts + 1,
                mission_recovery_attempts=consumed.mission_recovery_attempts + 1,
            )

        if policy.allow_replan and consumed.replan_attempts < policy.max_replan_attempts:
            return self._decision(
                recovery,
                RecoveryStrategy.REPLAN,
                "replan_budget_available",
                recovery_attempts=consumed.recovery_attempts + 1,
                replan_attempts=consumed.replan_attempts + 1,
                mission_recovery_attempts=consumed.mission_recovery_attempts + 1,
            )

        return self._blocked(recovery, "recovery_strategy_budget_exhausted")

    @staticmethod
    def _decision(
        recovery,
        strategy,
        reason,
        *,
        recovery_attempts=None,
        retry_attempts=None,
        replan_attempts=None,
        mission_recovery_attempts=None,
    ):
        current = recovery.budget_consumption
        consumed = RecoveryBudgetConsumption(
            recovery_attempts=current.recovery_attempts if recovery_attempts is None else recovery_attempts,
            retry_attempts=current.retry_attempts if retry_attempts is None else retry_attempts,
            replan_attempts=current.replan_attempts if replan_attempts is None else replan_attempts,
            mission_recovery_attempts=current.mission_recovery_attempts if mission_recovery_attempts is None else mission_recovery_attempts,
        )
        diagnosis = recovery.diagnosis
        return RecoveryDecision(
            strategy=strategy,
            request_id=diagnosis.request_id,
            mission_id=diagnosis.mission_id,
            project_id=diagnosis.project_id,
            task_id=diagnosis.task_id,
            reason=reason,
            budget_consumption=consumed,
        )

    @staticmethod
    def _blocked(recovery, reason):
        return RecoveryManager._decision(recovery, RecoveryStrategy.BLOCKED, reason)
