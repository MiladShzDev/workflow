"""Phase 19 Batch 8 bounded verification → diagnosis → recovery/replan loop."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from agent.domain.diagnosis import (
    DiagnosisEngine,
    DiagnosisExecutionStatus,
    DiagnosisInput,
    DiagnosisResult,
)
from agent.domain.models import Task
from agent.domain.recovery import (
    RecoveryBudgetConsumption,
    RecoveryDecision,
    RecoveryInput,
    RecoveryManager,
    RecoveryPolicy,
    RecoveryStrategy,
)
from agent.domain.recovery_integration import (
    RecoveryIntegrationBoundary,
    RecoveryIntegrationDecision,
    RecoveryIntegrationStrategy,
)
from agent.domain.verification import (
    VerificationEngine,
    VerificationEvidence,
    VerificationInput,
    VerificationResult,
    VerificationStatus,
)


class VerificationRecoveryLoopStatus(StrEnum):
    COMPLETED = "completed"
    RETRY = "retry"
    REPLAN = "replan"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class VerificationRecoveryLoopResult:
    status: VerificationRecoveryLoopStatus
    task_id: str
    verification: VerificationResult | None
    diagnosis: DiagnosisResult
    recovery: RecoveryDecision
    integration: RecoveryIntegrationDecision

    def __post_init__(self) -> None:
        if not isinstance(self.status, VerificationRecoveryLoopStatus):
            raise ValueError("loop.status must be a VerificationRecoveryLoopStatus")
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ValueError("loop.task_id must not be empty")
        if self.verification is not None and not isinstance(
            self.verification, VerificationResult
        ):
            raise ValueError("loop.verification must be a VerificationResult")
        if not isinstance(self.diagnosis, DiagnosisResult):
            raise ValueError("loop.diagnosis must be a DiagnosisResult")
        if not isinstance(self.recovery, RecoveryDecision):
            raise ValueError("loop.recovery must be a RecoveryDecision")
        if not isinstance(self.integration, RecoveryIntegrationDecision):
            raise ValueError("loop.integration must be a RecoveryIntegrationDecision")
        if self.task_id != self.diagnosis.task_id:
            raise ValueError("loop task identity must match diagnosis")
        if self.recovery.task_id != self.task_id:
            raise ValueError("loop task identity must match recovery")
        if self.integration.task_id != self.task_id:
            raise ValueError("loop task identity must match integration")

        expected = {
            RecoveryIntegrationStrategy.NONE: VerificationRecoveryLoopStatus.COMPLETED,
            RecoveryIntegrationStrategy.RETRY: VerificationRecoveryLoopStatus.RETRY,
            RecoveryIntegrationStrategy.REPLAN: VerificationRecoveryLoopStatus.REPLAN,
            RecoveryIntegrationStrategy.BLOCKED: VerificationRecoveryLoopStatus.BLOCKED,
        }[self.integration.strategy]
        if self.status is not expected:
            raise ValueError("loop status does not match integration strategy")


class VerificationDiagnosisRecoveryLoop:
    """Bounded decision loop; retry/replan requests are emitted, never executed here."""

    def __init__(
        self,
        *,
        verification_engine: VerificationEngine,
        diagnosis_engine: DiagnosisEngine,
        recovery_manager: RecoveryManager,
        recovery_integration: RecoveryIntegrationBoundary,
    ) -> None:
        for name, value, expected in (
            ("verification_engine", verification_engine, VerificationEngine),
            ("diagnosis_engine", diagnosis_engine, DiagnosisEngine),
            ("recovery_manager", recovery_manager, RecoveryManager),
            ("recovery_integration", recovery_integration, RecoveryIntegrationBoundary),
        ):
            if not isinstance(value, expected):
                raise TypeError(f"{name} must be a {expected.__name__}")
        self._verification = verification_engine
        self._diagnosis = diagnosis_engine
        self._recovery = recovery_manager
        self._integration = recovery_integration

    @staticmethod
    def _bounded_reason(reason: str) -> str:
        if not isinstance(reason, str):
            raise ValueError("execution_reason must be a string")
        normalized = reason.strip()
        if not normalized:
            raise ValueError("execution_reason must not be empty")
        from agent.domain.diagnosis import MAX_DIAGNOSIS_REASON_LENGTH
        return normalized[:MAX_DIAGNOSIS_REASON_LENGTH]

    def evaluate(
        self,
        *,
        request_id: str,
        task: Task,
        execution_status: DiagnosisExecutionStatus,
        execution_reason: str,
        evidence: tuple[VerificationEvidence, ...] = (),
        verification_result: VerificationResult | None = None,
        budget_consumption: RecoveryBudgetConsumption | None = None,
        policy: RecoveryPolicy | None = None,
    ) -> VerificationRecoveryLoopResult:
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(execution_status, DiagnosisExecutionStatus):
            raise ValueError("execution_status must be a DiagnosisExecutionStatus")
        if not isinstance(evidence, tuple):
            evidence = tuple(evidence)

        verification: VerificationResult | None = None
        if verification_result is not None:
            if not isinstance(verification_result, VerificationResult):
                raise ValueError("verification_result must be a VerificationResult")
            if (
                verification_result.mission_id != task.mission_id
                or verification_result.project_id != task.project_id
                or verification_result.task_id != task.id
            ):
                raise ValueError("verification_result identity does not match task")
            verification = verification_result
        elif execution_status is DiagnosisExecutionStatus.COMPLETED:
            verification = self._verification.verify(
                task,
                VerificationInput.from_task(task, evidence),
            )

        diagnosis = self._diagnosis.diagnose(
            DiagnosisInput(
                request_id=request_id,
                mission_id=task.mission_id,
                project_id=task.project_id,
                task_id=task.id,
                execution_status=execution_status,
                execution_reason=self._bounded_reason(execution_reason),
                verification=verification,
            )
        )

        consumed = budget_consumption or RecoveryBudgetConsumption()
        recovery = self._recovery.decide(
            recovery=RecoveryInput(diagnosis=diagnosis, budget_consumption=consumed),
            policy=policy,
        )

        next_attempt_index = None
        replan_attempt = None
        if recovery.strategy is RecoveryStrategy.RETRY:
            next_attempt_index = recovery.budget_consumption.retry_attempts
        elif recovery.strategy is RecoveryStrategy.REPLAN:
            replan_attempt = recovery.budget_consumption.replan_attempts

        integration = self._integration.integrate(
            recovery,
            next_attempt_index=next_attempt_index,
            replan_attempt=replan_attempt,
        )

        status = {
            RecoveryIntegrationStrategy.NONE: VerificationRecoveryLoopStatus.COMPLETED,
            RecoveryIntegrationStrategy.RETRY: VerificationRecoveryLoopStatus.RETRY,
            RecoveryIntegrationStrategy.REPLAN: VerificationRecoveryLoopStatus.REPLAN,
            RecoveryIntegrationStrategy.BLOCKED: VerificationRecoveryLoopStatus.BLOCKED,
        }[integration.strategy]

        return VerificationRecoveryLoopResult(
            status=status,
            task_id=task.id,
            verification=verification,
            diagnosis=diagnosis,
            recovery=recovery,
            integration=integration,
        )

