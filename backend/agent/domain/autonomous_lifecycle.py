from __future__ import annotations

from dataclasses import dataclass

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
    RecoveryManager,
    RecoveryPolicy,
)
from agent.domain.recovery_integration import (
    RecoveryIntegrationBoundary,
    RecoveryIntegrationDecision,
)
from agent.domain.verification import (
    VerificationEngine,
    VerificationInput,
    VerificationResult,
)


MAX_LIFECYCLE_REQUEST_ID_LENGTH = 128
MAX_LIFECYCLE_REASON_LENGTH = 256


def _text(value: str, field_name: str, max_length: int | None = None) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if max_length is not None and len(value) > max_length:
        raise ValueError(f"{field_name} exceeds maximum length")
    return value


@dataclass(frozen=True, slots=True)
class AutonomousLifecycleInput:
    """Bounded input for one Execute → Verify → Diagnose → Recover evaluation."""

    request_id: str
    task: Task
    execution_status: DiagnosisExecutionStatus
    execution_reason: str
    verification: VerificationInput | None = None
    recovery_budget: RecoveryBudgetConsumption = RecoveryBudgetConsumption()
    recovery_policy: RecoveryPolicy = RecoveryPolicy()
    next_attempt_index: int | None = None
    replan_attempt: int | None = None

    def __post_init__(self) -> None:
        _text(self.request_id, "lifecycle.request_id", MAX_LIFECYCLE_REQUEST_ID_LENGTH)
        if not isinstance(self.task, Task):
            raise ValueError("lifecycle.task must be a Task")
        if not isinstance(self.execution_status, DiagnosisExecutionStatus):
            raise ValueError(
                "lifecycle.execution_status must be a DiagnosisExecutionStatus"
            )
        _text(
            self.execution_reason,
            "lifecycle.execution_reason",
            MAX_LIFECYCLE_REASON_LENGTH,
        )
        if self.verification is not None and not isinstance(
            self.verification, VerificationInput
        ):
            raise ValueError("lifecycle.verification must be VerificationInput or None")
        if not isinstance(self.recovery_budget, RecoveryBudgetConsumption):
            raise ValueError(
                "lifecycle.recovery_budget must be RecoveryBudgetConsumption"
            )
        if not isinstance(self.recovery_policy, RecoveryPolicy):
            raise ValueError("lifecycle.recovery_policy must be RecoveryPolicy")

        for field_name, value in (
            ("lifecycle.next_attempt_index", self.next_attempt_index),
            ("lifecycle.replan_attempt", self.replan_attempt),
        ):
            if value is not None and (
                not isinstance(value, int) or isinstance(value, bool)
            ):
                raise ValueError(f"{field_name} must be an integer or None")

        if self.execution_status is DiagnosisExecutionStatus.COMPLETED:
            if self.verification is None:
                raise ValueError(
                    "lifecycle.verification is required for completed execution"
                )
        elif self.verification is not None:
            raise ValueError(
                "lifecycle.verification is only valid for completed execution"
            )


@dataclass(frozen=True, slots=True)
class AutonomousLifecycleResult:
    """Immutable result of one bounded lifecycle evaluation."""

    request_id: str
    mission_id: str
    project_id: str
    task_id: str
    verification: VerificationResult | None
    diagnosis: DiagnosisResult
    recovery: RecoveryDecision
    integration: RecoveryIntegrationDecision

    def __post_init__(self) -> None:
        _text(self.request_id, "lifecycle_result.request_id", MAX_LIFECYCLE_REQUEST_ID_LENGTH)
        _text(self.mission_id, "lifecycle_result.mission_id")
        _text(self.project_id, "lifecycle_result.project_id")
        _text(self.task_id, "lifecycle_result.task_id")

        if self.verification is not None and not isinstance(
            self.verification, VerificationResult
        ):
            raise ValueError(
                "lifecycle_result.verification must be VerificationResult or None"
            )
        if not isinstance(self.diagnosis, DiagnosisResult):
            raise ValueError("lifecycle_result.diagnosis must be DiagnosisResult")
        if not isinstance(self.recovery, RecoveryDecision):
            raise ValueError("lifecycle_result.recovery must be RecoveryDecision")
        if not isinstance(self.integration, RecoveryIntegrationDecision):
            raise ValueError(
                "lifecycle_result.integration must be RecoveryIntegrationDecision"
            )

        identities = (
            (self.request_id, self.diagnosis.request_id),
            (self.mission_id, self.diagnosis.mission_id),
            (self.project_id, self.diagnosis.project_id),
            (self.task_id, self.diagnosis.task_id),
            (self.request_id, self.recovery.request_id),
            (self.mission_id, self.recovery.mission_id),
            (self.project_id, self.recovery.project_id),
            (self.task_id, self.recovery.task_id),
            (self.request_id, self.integration.request_id),
            (self.mission_id, self.integration.mission_id),
            (self.project_id, self.integration.project_id),
            (self.task_id, self.integration.task_id),
        )
        if any(left != right for left, right in identities):
            raise ValueError("lifecycle result identity mismatch")

        if self.verification is not None:
            verification_identity = (
                self.verification.mission_id,
                self.verification.project_id,
                self.verification.task_id,
            )
            if verification_identity != (
                self.mission_id,
                self.project_id,
                self.task_id,
            ):
                raise ValueError("lifecycle verification identity mismatch")


class AutonomousExecutionLifecycle:
    """Compose existing Phase 15 boundaries without owning execution or loops."""

    def __init__(
        self,
        *,
        verification_engine: VerificationEngine | None = None,
        diagnosis_engine: DiagnosisEngine | None = None,
        recovery_manager: RecoveryManager | None = None,
        integration_boundary: RecoveryIntegrationBoundary | None = None,
    ) -> None:
        self._verification_engine = verification_engine or VerificationEngine()
        self._diagnosis_engine = diagnosis_engine or DiagnosisEngine()
        self._recovery_manager = recovery_manager or RecoveryManager()
        self._integration_boundary = (
            integration_boundary or RecoveryIntegrationBoundary()
        )

    def evaluate(self, lifecycle: AutonomousLifecycleInput) -> AutonomousLifecycleResult:
        if not isinstance(lifecycle, AutonomousLifecycleInput):
            raise ValueError("lifecycle must be AutonomousLifecycleInput")

        task = lifecycle.task
        verification_result = None
        if lifecycle.execution_status is DiagnosisExecutionStatus.COMPLETED:
            verification_result = self._verification_engine.verify(
                task,
                lifecycle.verification,  # type: ignore[arg-type]
            )

        diagnosis = self._diagnosis_engine.diagnose(
            DiagnosisInput(
                request_id=lifecycle.request_id,
                mission_id=task.mission_id,
                project_id=task.project_id,
                task_id=task.id,
                execution_status=lifecycle.execution_status,
                execution_reason=lifecycle.execution_reason,
                verification=verification_result,
            )
        )

        recovery = self._recovery_manager.decide(
            recovery=__import__("agent.domain.recovery", fromlist=["RecoveryInput"]).RecoveryInput(
                diagnosis=diagnosis,
                budget_consumption=lifecycle.recovery_budget,
            ),
            policy=lifecycle.recovery_policy,
        )

        integration = self._integration_boundary.integrate(
            recovery,
            next_attempt_index=lifecycle.next_attempt_index,
            replan_attempt=lifecycle.replan_attempt,
        )

        return AutonomousLifecycleResult(
            request_id=lifecycle.request_id,
            mission_id=task.mission_id,
            project_id=task.project_id,
            task_id=task.id,
            verification=verification_result,
            diagnosis=diagnosis,
            recovery=recovery,
            integration=integration,
        )
