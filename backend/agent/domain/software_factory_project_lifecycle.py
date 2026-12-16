from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Task
from agent.domain.project_lifecycle import (
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_action_execution import SoftwareFactoryActionExecutionResult
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer, ProjectOperationResult


@dataclass(frozen=True, slots=True)
class SoftwareFactoryProjectLifecycleResult:
    """Immutable composition result for one project lifecycle operation."""

    run: SoftwareFactoryRun
    task: Task
    action_execution: SoftwareFactoryActionExecutionResult
    operation: ProjectOperationResult

    def __init__(
        self,
        *,
        run: SoftwareFactoryRun,
        task: Task,
        action_execution: SoftwareFactoryActionExecutionResult,
        operation: ProjectOperationResult,
    ) -> None:
        if not isinstance(run, SoftwareFactoryRun):
            raise ValueError("run must be a SoftwareFactoryRun")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(action_execution, SoftwareFactoryActionExecutionResult):
            raise ValueError("action_execution must be a SoftwareFactoryActionExecutionResult")
        if not isinstance(operation, ProjectOperationResult):
            raise ValueError("operation must be a ProjectOperationResult")
        if action_execution.task.id != task.id:
            raise ValueError("action execution task does not match task")
        if run.stages[:-1] != action_execution.run.stages:
            raise ValueError("project lifecycle run must extend action execution")
        if run.stages[-1].stage is not SoftwareFactoryStage.PROJECT_LIFECYCLE:
            raise ValueError("project lifecycle run must end with PROJECT_LIFECYCLE")
        if operation.state.identity.project_id != task.project_id:
            raise ValueError("project lifecycle operation project does not match task")
        object.__setattr__(self, "run", run)
        object.__setattr__(self, "task", task)
        object.__setattr__(self, "action_execution", action_execution)
        object.__setattr__(self, "operation", operation)


class SoftwareFactoryProjectLifecycleBoundary:
    """Compose Action execution into one bounded project lifecycle operation."""

    def __init__(self, composer: ProjectLifecycleComposer) -> None:
        if not isinstance(composer, ProjectLifecycleComposer):
            raise ValueError("composer must be a ProjectLifecycleComposer")
        self._composer = composer

    def execute_operation(
        self,
        *,
        action_execution: SoftwareFactoryActionExecutionResult,
        task: Task,
        lifecycle_state: ProjectLifecycleState,
        operation: ProjectLifecycleOperation,
        operation_id: str,
        timeout: int = 120,
    ) -> SoftwareFactoryProjectLifecycleResult:
        if not isinstance(action_execution, SoftwareFactoryActionExecutionResult):
            raise ValueError("action_execution must be a SoftwareFactoryActionExecutionResult")
        if not isinstance(task, Task):
            raise ValueError("task must be a Task")
        if not isinstance(lifecycle_state, ProjectLifecycleState):
            raise ValueError("lifecycle_state must be a ProjectLifecycleState")
        if not isinstance(operation, ProjectLifecycleOperation):
            raise ValueError("operation must be a ProjectLifecycleOperation")
        if action_execution.task.id != task.id:
            raise ValueError("action execution task does not match task")

        run = action_execution.run
        if run.terminal_status is not None:
            raise ValueError("project lifecycle cannot follow a terminal software factory run")
        if not run.stages or run.stages[-1].stage is not SoftwareFactoryStage.ACTION_EXECUTION:
            raise ValueError("project lifecycle requires an ACTION_EXECUTION stage")
        if not run.stages[-1].success:
            raise ValueError("project lifecycle cannot follow failed Action execution")
        if lifecycle_state.identity.project_id != task.project_id:
            raise ValueError("lifecycle state project_id does not match task")
        if lifecycle_state.identity.workspace_id != run.project.workspace_id:
            raise ValueError("lifecycle state workspace does not match project")
        if lifecycle_state.stage is not ProjectLifecycleStage.READY:
            raise ValueError("project lifecycle operation requires READY state")

        operation_result = self._composer.execute(
            lifecycle_state,
            operation,
            operation_id,
            timeout=timeout,
        )
        success = operation_result.action_result.success
        stage = SoftwareFactoryStageResult(
            stage=SoftwareFactoryStage.PROJECT_LIFECYCLE,
            mission_id=run.mission.id,
            project_id=run.project.id,
            task_id=task.id,
            success=success,
            terminal_status=None if success else SoftwareFactoryTerminalStatus.FAILED,
            reason=operation_result.action_result.message or f"{operation.value}_completed",
        )
        return SoftwareFactoryProjectLifecycleResult(
            run=run.append_stage(stage),
            task=task,
            action_execution=action_execution,
            operation=operation_result,
        )
