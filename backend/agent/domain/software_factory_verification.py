from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Task
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_project_lifecycle import (
    SoftwareFactoryProjectLifecycleResult,
)
from agent.domain.verification import (
    VerificationEngine,
    VerificationEvidence,
    VerificationInput,
    VerificationResult,
    VerificationStatus,
)


@dataclass(frozen=True, slots=True)
class SoftwareFactoryVerificationResult:
    """Immutable composition result for one deterministic task verification."""

    run: SoftwareFactoryRun
    task: Task
    lifecycle: SoftwareFactoryProjectLifecycleResult
    verification: VerificationResult

    def __init__(
        self,
        *,
        run: SoftwareFactoryRun,
        task: Task,
        lifecycle: SoftwareFactoryProjectLifecycleResult,
        verification: VerificationResult,
    ) -> None:
        if not isinstance(run, SoftwareFactoryRun):
            raise ValueError("run must be a SoftwareFactoryRun")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(lifecycle, SoftwareFactoryProjectLifecycleResult):
            raise ValueError(
                "lifecycle must be a SoftwareFactoryProjectLifecycleResult"
            )
        if not isinstance(verification, VerificationResult):
            raise ValueError("verification must be a VerificationResult")
        if lifecycle.task.id != task.id:
            raise ValueError("lifecycle task does not match task")
        if lifecycle.run.stages != run.stages[:-1]:
            raise ValueError("verification run must extend lifecycle run")
        if run.stages[-1].stage is not SoftwareFactoryStage.VERIFICATION:
            raise ValueError("verification run must end with VERIFICATION")
        if (
            verification.mission_id != task.mission_id
            or verification.project_id != task.project_id
            or verification.task_id != task.id
        ):
            raise ValueError("verification identity does not match task")
        object.__setattr__(self, "run", run)
        object.__setattr__(self, "task", task)
        object.__setattr__(self, "lifecycle", lifecycle)
        object.__setattr__(self, "verification", verification)


class SoftwareFactoryVerificationBoundary:
    """Compose successful project lifecycle evidence into VerificationEngine."""

    def __init__(self, verification_engine: VerificationEngine) -> None:
        if not isinstance(verification_engine, VerificationEngine):
            raise ValueError("verification_engine must be a VerificationEngine")
        self._engine = verification_engine

    def verify_task(
        self,
        *,
        lifecycle: SoftwareFactoryProjectLifecycleResult,
        task: Task,
        evidence: tuple[VerificationEvidence, ...],
    ) -> SoftwareFactoryVerificationResult:
        if not isinstance(lifecycle, SoftwareFactoryProjectLifecycleResult):
            raise ValueError(
                "lifecycle must be a SoftwareFactoryProjectLifecycleResult"
            )
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if lifecycle.task.id != task.id:
            raise ValueError("lifecycle task does not match task")

        run = lifecycle.run
        if run.terminal_status is not None:
            raise ValueError(
                "verification cannot follow a terminal software factory run"
            )
        if not run.stages or run.stages[-1].stage is not SoftwareFactoryStage.PROJECT_LIFECYCLE:
            raise ValueError(
                "verification requires a PROJECT_LIFECYCLE stage"
            )
        if not run.stages[-1].success:
            raise ValueError(
                "verification cannot follow failed project lifecycle"
            )
        if lifecycle.operation.state.identity.project_id != task.project_id:
            raise ValueError("lifecycle project does not match task")
        if lifecycle.operation.state.identity.workspace_id != run.project.workspace_id:
            raise ValueError("lifecycle workspace does not match project")

        verification_input = VerificationInput.from_task(task, tuple(evidence))
        verification = self._engine.verify(task, verification_input)

        if verification.status is VerificationStatus.VERIFIED:
            success = True
            terminal_status = None
            recoverable = False
        elif verification.status is VerificationStatus.FAILED:
            success = False
            terminal_status = None
            recoverable = True
        else:
            success = False
            terminal_status = SoftwareFactoryTerminalStatus.BLOCKED
            recoverable = False

        stage = SoftwareFactoryStageResult(
            stage=SoftwareFactoryStage.VERIFICATION,
            mission_id=run.mission.id,
            project_id=run.project.id,
            task_id=task.id,
            success=success,
            terminal_status=terminal_status,
            reason=verification.terminal_reason,
            recoverable=recoverable,
        )
        return SoftwareFactoryVerificationResult(
            run=run.append_stage(stage),
            task=task,
            lifecycle=lifecycle,
            verification=verification,
        )
