from __future__ import annotations

from dataclasses import dataclass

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
)
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_diagnosis import SoftwareFactoryDiagnosisResult


@dataclass(frozen=True, slots=True)
class SoftwareFactoryRecoveryResult:
    """Immutable recovery composition result for one diagnosed factory run."""

    run: SoftwareFactoryRun
    task: Task
    diagnosis: SoftwareFactoryDiagnosisResult
    recovery: RecoveryDecision
    integration: RecoveryIntegrationDecision

    def __init__(
        self,
        *,
        run: SoftwareFactoryRun,
        task: Task,
        diagnosis: SoftwareFactoryDiagnosisResult,
        recovery: RecoveryDecision,
        integration: RecoveryIntegrationDecision,
    ) -> None:
        if not isinstance(run, SoftwareFactoryRun):
            raise ValueError("run must be a SoftwareFactoryRun")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(diagnosis, SoftwareFactoryDiagnosisResult):
            raise ValueError("diagnosis must be a SoftwareFactoryDiagnosisResult")
        if not isinstance(recovery, RecoveryDecision):
            raise ValueError("recovery must be a RecoveryDecision")
        if not isinstance(integration, RecoveryIntegrationDecision):
            raise ValueError("integration must be a RecoveryIntegrationDecision")
        if diagnosis.task.id != task.id:
            raise ValueError("diagnosis task does not match task")
        if diagnosis.run.stages != run.stages[:-1]:
            raise ValueError("recovery run must extend diagnosis run")
        if run.stages[-1].stage is not SoftwareFactoryStage.RECOVERY:
            raise ValueError("recovery run must end with RECOVERY")
        if (
            recovery.mission_id != task.mission_id
            or recovery.project_id != task.project_id
            or recovery.task_id != task.id
        ):
            raise ValueError("recovery identity does not match task")
        if (
            integration.request_id != recovery.request_id
            or integration.mission_id != recovery.mission_id
            or integration.project_id != recovery.project_id
            or integration.task_id != recovery.task_id
        ):
            raise ValueError("integration identity does not match recovery")
        object.__setattr__(self, "run", run)
        object.__setattr__(self, "task", task)
        object.__setattr__(self, "diagnosis", diagnosis)
        object.__setattr__(self, "recovery", recovery)
        object.__setattr__(self, "integration", integration)


class SoftwareFactoryRecoveryBoundary:
    """Compose diagnosis into bounded recovery intent without executing recovery."""

    def __init__(
        self,
        recovery_manager: RecoveryManager,
        integration_boundary: RecoveryIntegrationBoundary,
    ) -> None:
        if not isinstance(recovery_manager, RecoveryManager):
            raise ValueError("recovery_manager must be a RecoveryManager")
        if not isinstance(integration_boundary, RecoveryIntegrationBoundary):
            raise ValueError(
                "integration_boundary must be a RecoveryIntegrationBoundary"
            )
        self._manager = recovery_manager
        self._integration = integration_boundary

    def recover_task(
        self,
        *,
        diagnosis: SoftwareFactoryDiagnosisResult,
        task: Task,
        budget_consumption: RecoveryBudgetConsumption | None = None,
        policy: RecoveryPolicy | None = None,
        next_attempt_index: int | None = None,
        replan_attempt: int | None = None,
    ) -> SoftwareFactoryRecoveryResult:
        if not isinstance(diagnosis, SoftwareFactoryDiagnosisResult):
            raise ValueError("diagnosis must be a SoftwareFactoryDiagnosisResult")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if diagnosis.task.id != task.id:
            raise ValueError("diagnosis task does not match task")

        run = diagnosis.run
        if run.terminal_status is not None:
            raise ValueError("recovery cannot follow a terminal software factory run")
        if not run.stages or run.stages[-1].stage is not SoftwareFactoryStage.VERIFICATION:
            raise ValueError("recovery requires a VERIFICATION stage")
        verification_stage = run.stages[-1]
        if verification_stage.success or not verification_stage.recoverable:
            raise ValueError(
                "recovery requires a recoverable failed VERIFICATION stage"
            )
        if (
            diagnosis.diagnosis.mission_id != task.mission_id
            or diagnosis.diagnosis.project_id != task.project_id
            or diagnosis.diagnosis.task_id != task.id
        ):
            raise ValueError("diagnosis identity does not match task")

        budget_consumption = (
            RecoveryBudgetConsumption()
            if budget_consumption is None
            else budget_consumption
        )
        if not isinstance(budget_consumption, RecoveryBudgetConsumption):
            raise ValueError(
                "budget_consumption must be a RecoveryBudgetConsumption"
            )

        recovery = self._manager.decide(
            RecoveryInput(
                diagnosis=diagnosis.diagnosis,
                budget_consumption=budget_consumption,
            ),
            policy=policy,
        )
        integration = self._integration.integrate(
            recovery,
            next_attempt_index=next_attempt_index,
            replan_attempt=replan_attempt,
        )

        if recovery.strategy is RecoveryStrategy.BLOCKED:
            success = False
            terminal_status = SoftwareFactoryTerminalStatus.BLOCKED
        else:
            success = True
            terminal_status = None

        stage = SoftwareFactoryStageResult(
            stage=SoftwareFactoryStage.RECOVERY,
            mission_id=run.mission.id,
            project_id=run.project.id,
            task_id=task.id,
            success=success,
            terminal_status=terminal_status,
            reason=recovery.reason,
        )
        return SoftwareFactoryRecoveryResult(
            run=run.append_stage(stage),
            task=task,
            diagnosis=diagnosis,
            recovery=recovery,
            integration=integration,
        )
