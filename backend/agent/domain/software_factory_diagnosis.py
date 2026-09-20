from __future__ import annotations

from dataclasses import dataclass

from agent.domain.diagnosis import (
    DiagnosisEngine,
    DiagnosisExecutionStatus,
    DiagnosisInput,
    DiagnosisResult,
)
from agent.domain.models import Task
from agent.domain.software_factory import SoftwareFactoryRun, SoftwareFactoryStage
from agent.domain.software_factory_verification import SoftwareFactoryVerificationResult


@dataclass(frozen=True, slots=True)
class SoftwareFactoryDiagnosisResult:
    """Immutable diagnosis composition result for one verified factory run."""

    run: SoftwareFactoryRun
    task: Task
    verification: SoftwareFactoryVerificationResult
    diagnosis: DiagnosisResult

    def __init__(
        self,
        *,
        run: SoftwareFactoryRun,
        task: Task,
        verification: SoftwareFactoryVerificationResult,
        diagnosis: DiagnosisResult,
    ) -> None:
        if not isinstance(run, SoftwareFactoryRun):
            raise ValueError("run must be a SoftwareFactoryRun")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(verification, SoftwareFactoryVerificationResult):
            raise ValueError(
                "verification must be a SoftwareFactoryVerificationResult"
            )
        if not isinstance(diagnosis, DiagnosisResult):
            raise ValueError("diagnosis must be a DiagnosisResult")
        if verification.task.id != task.id:
            raise ValueError("verification task does not match task")
        if verification.run != run:
            raise ValueError("diagnosis run must match verification run")
        if (
            diagnosis.mission_id != task.mission_id
            or diagnosis.project_id != task.project_id
            or diagnosis.task_id != task.id
        ):
            raise ValueError("diagnosis identity does not match task")
        if diagnosis.request_id != verification.lifecycle.operation.operation_id:
            raise ValueError("diagnosis request_id must match lifecycle operation_id")
        object.__setattr__(self, "run", run)
        object.__setattr__(self, "task", task)
        object.__setattr__(self, "verification", verification)
        object.__setattr__(self, "diagnosis", diagnosis)


class SoftwareFactoryDiagnosisBoundary:
    """Compose verification evidence into the existing deterministic DiagnosisEngine."""

    def __init__(self, diagnosis_engine: DiagnosisEngine) -> None:
        if not isinstance(diagnosis_engine, DiagnosisEngine):
            raise ValueError("diagnosis_engine must be a DiagnosisEngine")
        self._engine = diagnosis_engine

    def diagnose_task(
        self,
        *,
        verification: SoftwareFactoryVerificationResult,
        task: Task,
    ) -> SoftwareFactoryDiagnosisResult:
        if not isinstance(verification, SoftwareFactoryVerificationResult):
            raise ValueError(
                "verification must be a SoftwareFactoryVerificationResult"
            )
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if verification.task.id != task.id:
            raise ValueError("verification task does not match task")

        run = verification.run
        if not run.stages or run.stages[-1].stage is not SoftwareFactoryStage.VERIFICATION:
            raise ValueError("diagnosis requires a VERIFICATION stage")

        lifecycle = verification.lifecycle
        if lifecycle.task.id != task.id:
            raise ValueError("lifecycle task does not match task")
        if lifecycle.operation.state.identity.project_id != task.project_id:
            raise ValueError("lifecycle project does not match task")
        if lifecycle.operation.state.identity.workspace_id != run.project.workspace_id:
            raise ValueError("lifecycle workspace does not match project")

        diagnosis_input = DiagnosisInput(
            request_id=lifecycle.operation.operation_id,
            mission_id=task.mission_id,
            project_id=task.project_id,
            task_id=task.id,
            execution_status=(
                DiagnosisExecutionStatus.COMPLETED
                if lifecycle.operation.action_result.success
                else DiagnosisExecutionStatus.FAILED
            ),
            execution_reason=lifecycle.operation.action_result.message
            or "project_lifecycle_operation_completed",
            verification=verification.verification,
        )
        diagnosis = self._engine.diagnose(diagnosis_input)

        return SoftwareFactoryDiagnosisResult(
            run=run,
            task=task,
            verification=verification,
            diagnosis=diagnosis,
        )
