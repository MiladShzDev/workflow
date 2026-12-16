from __future__ import annotations

from agent.domain.models import Task, TaskStatus
from agent.domain.project_executable_operation import ProjectExecutableOperation
from agent.domain.project_execution_loop import ProjectTaskExecutionResult
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.project.project_execution_restart_resume import (
    ProjectExecutionRestartResumeComposer,
)
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
)
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor


class ProjectLifecycleResumeTaskExecutor:
    """Non-authoritative adapter from lifecycle resume to the canonical task executor contract."""

    def __init__(
        self,
        *,
        composer: ProjectExecutionRestartResumeComposer,
        lifecycle_executor: ProjectLifecycleExecutor,
        expected_identity: ProjectLifecycleIdentity,
        model: ProjectExecutionModel,
        task_id: str,
        operation: ProjectLifecycleOperation,
        operation_id: str,
        resume_token: str,
        timeout: int = 120,
    ) -> None:
        if not isinstance(composer, ProjectExecutionRestartResumeComposer):
            raise TypeError("composer must be ProjectExecutionRestartResumeComposer")
        if not isinstance(lifecycle_executor, ProjectLifecycleExecutor):
            raise TypeError("lifecycle_executor must be ProjectLifecycleExecutor")
        if not isinstance(expected_identity, ProjectLifecycleIdentity):
            raise TypeError("expected_identity must be ProjectLifecycleIdentity")
        if not isinstance(model, ProjectExecutionModel):
            raise TypeError("model must be ProjectExecutionModel")
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id must be a non-empty string")
        if not isinstance(operation, ProjectLifecycleOperation):
            raise TypeError("operation must be ProjectLifecycleOperation")
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise ValueError("operation_id must be a non-empty string")
        if not isinstance(resume_token, str) or not resume_token.strip():
            raise ValueError("resume_token must be a non-empty string")
        if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0:
            raise ValueError("timeout must be a positive integer")

        self._composer = composer
        self._lifecycle_executor = lifecycle_executor
        self._expected_identity = expected_identity
        self._model = model
        self._task_id = task_id
        self._operation = operation
        self._operation_id = operation_id
        self._resume_token = resume_token
        self._timeout = timeout

    async def execute(
        self,
        *,
        task: Task,
        operation: ProjectExecutableOperation,
        routing,
    ) -> ProjectTaskExecutionResult:
        if task.id != self._task_id:
            raise ValueError("resume adapter received a task different from its explicit binding")
        if operation.task_id != self._task_id:
            raise ValueError("resume adapter received an operation different from its explicit task binding")
        if operation.project_id != self._model.project_id:
            raise ValueError("resume adapter operation project does not match model")
        if operation.workspace_id != self._expected_identity.workspace_id:
            raise ValueError("resume adapter operation workspace does not match identity")

        lifecycle_result = self._composer.resume(
            expected_identity=self._expected_identity,
            model=self._model,
            operation_id=self._operation_id,
            task_id=self._task_id,
            executor=self._lifecycle_executor,
            timeout=self._timeout,
            expected_operation=self._operation,
            resume_token=self._resume_token,
        )
        if lifecycle_result.operation is not self._operation:
            raise ValueError("resumed lifecycle operation does not match explicit binding")

        if lifecycle_result.state.stage is ProjectLifecycleStage.PAUSED:
            return ProjectTaskExecutionResult(TaskStatus.CANCELLED, "lifecycle operation paused")
        if lifecycle_result.state.stage is ProjectLifecycleStage.FAILED:
            return ProjectTaskExecutionResult(
                TaskStatus.FAILED,
                lifecycle_result.action_result.message or "lifecycle operation failed",
            )
        if lifecycle_result.state.stage is not ProjectLifecycleStage.READY:
            raise ValueError("resumed lifecycle operation did not reach a terminal task-execution stage")
        if not lifecycle_result.action_result.success:
            return ProjectTaskExecutionResult(
                TaskStatus.FAILED,
                lifecycle_result.action_result.message or "lifecycle operation failed",
            )
        return ProjectTaskExecutionResult(TaskStatus.COMPLETED)
