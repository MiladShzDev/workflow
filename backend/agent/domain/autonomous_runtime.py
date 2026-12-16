"""Phase 14 execution outcome to Phase 15 autonomous lifecycle boundary."""

from __future__ import annotations

from dataclasses import dataclass

from agent.domain.autonomous_lifecycle import (
    AutonomousExecutionLifecycle,
    AutonomousLifecycleInput,
    AutonomousLifecycleResult,
)
from agent.domain.diagnosis import DiagnosisExecutionStatus
from agent.domain.models import Task
from agent.domain.recovery import RecoveryBudgetConsumption, RecoveryPolicy
from agent.domain.verification import VerificationEvidence, VerificationInput
from agent.providers.orchestration import (
    ProviderOrchestrationResult,
    ProviderOrchestrationStatus,
)


@dataclass(frozen=True, slots=True)
class AutonomousRuntimeIntegrationResult:
    """Immutable composition of one Phase 14 outcome and Phase 15 result."""

    execution: ProviderOrchestrationResult
    lifecycle: AutonomousLifecycleResult

    def __post_init__(self) -> None:
        if not isinstance(self.execution, ProviderOrchestrationResult):
            raise ValueError("integration.execution must be ProviderOrchestrationResult")
        if not isinstance(self.lifecycle, AutonomousLifecycleResult):
            raise ValueError("integration.lifecycle must be AutonomousLifecycleResult")
        if (
            self.execution.request_id != self.lifecycle.request_id
            or self.execution.task_id != self.lifecycle.task_id
        ):
            raise ValueError("execution and lifecycle identity mismatch")


class AutonomousRuntimeIntegration:
    """Translate a real Phase 14 orchestration result into Phase 15.

    This boundary does not execute providers, select providers, retry, replan,
    mutate TaskGraph/ProjectPlan/Workspace, schedule work, or persist state.
    """

    _STATUS_MAP = {
        ProviderOrchestrationStatus.COMPLETED: DiagnosisExecutionStatus.COMPLETED,
        ProviderOrchestrationStatus.FAILED: DiagnosisExecutionStatus.FAILED,
        ProviderOrchestrationStatus.BLOCKED: DiagnosisExecutionStatus.BLOCKED,
        ProviderOrchestrationStatus.CANCELLED: DiagnosisExecutionStatus.CANCELLED,
    }

    def __init__(
        self,
        *,
        lifecycle: AutonomousExecutionLifecycle | None = None,
    ) -> None:
        self._lifecycle = lifecycle or AutonomousExecutionLifecycle()

    def evaluate(
        self,
        *,
        task: Task,
        execution: ProviderOrchestrationResult,
        verification_evidence: tuple[VerificationEvidence, ...] | None = None,
        recovery_budget: RecoveryBudgetConsumption = RecoveryBudgetConsumption(),
        recovery_policy: RecoveryPolicy = RecoveryPolicy(),
        next_attempt_index: int | None = None,
        replan_attempt: int | None = None,
    ) -> AutonomousRuntimeIntegrationResult:
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(execution, ProviderOrchestrationResult):
            raise ValueError("execution must be a ProviderOrchestrationResult")
        if execution.task_id != task.id:
            raise ValueError("execution.task_id must match task.id")

        try:
            execution_status = self._STATUS_MAP[execution.status]
        except KeyError as exc:
            raise ValueError("unsupported provider orchestration status") from exc

        if execution_status is DiagnosisExecutionStatus.COMPLETED:
            if verification_evidence is None:
                raise ValueError(
                    "verification_evidence is required for completed execution"
                )
            verification = VerificationInput.from_task(
                task,
                tuple(verification_evidence),
            )
        else:
            if verification_evidence is not None:
                raise ValueError(
                    "verification_evidence is only valid for completed execution"
                )
            verification = None

        lifecycle_result = self._lifecycle.evaluate(
            AutonomousLifecycleInput(
                request_id=execution.request_id,
                task=task,
                execution_status=execution_status,
                execution_reason=execution.terminal_reason,
                verification=verification,
                recovery_budget=recovery_budget,
                recovery_policy=recovery_policy,
                next_attempt_index=next_attempt_index,
                replan_attempt=replan_attempt,
            )
        )
        return AutonomousRuntimeIntegrationResult(
            execution=execution,
            lifecycle=lifecycle_result,
        )
