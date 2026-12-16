from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import TaskStatus
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleState,
    ProjectLifecycleStage,
)
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor, ProjectOperationResult
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore


class ProjectExecutionRestartResumeError(ValueError):
    """Raised when durable restart/resume state cannot be validated safely."""


@dataclass(frozen=True, slots=True)
class ProjectExecutionRecoveryContext:
    """Validated, side-effect-free durable state required before lifecycle resume."""

    execution_state: ProjectExecutionState
    checkpoint: ProjectLifecycleCheckpoint
    lifecycle_state: ProjectLifecycleState


class ProjectExecutionRestartResumeComposer:
    """Compose durable execution state and lifecycle checkpoint without executing."""

    def __init__(
        self,
        execution_state_store: ProjectExecutionStateStore,
        checkpoint_store: ProjectLifecycleCheckpointStore,
    ) -> None:
        if not isinstance(execution_state_store, ProjectExecutionStateStore):
            raise TypeError("execution_state_store must be ProjectExecutionStateStore")
        if not isinstance(checkpoint_store, ProjectLifecycleCheckpointStore):
            raise TypeError("checkpoint_store must be ProjectLifecycleCheckpointStore")
        self._execution_state_store = execution_state_store
        self._checkpoint_store = checkpoint_store

    def recover(
        self,
        expected_identity: ProjectLifecycleIdentity,
        model: ProjectExecutionModel,
        operation_id: str,
    ) -> ProjectExecutionRecoveryContext:
        if not isinstance(expected_identity, ProjectLifecycleIdentity):
            raise ProjectExecutionRestartResumeError("expected_identity must be ProjectLifecycleIdentity")
        if not isinstance(model, ProjectExecutionModel):
            raise ProjectExecutionRestartResumeError("model must be ProjectExecutionModel")
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise ProjectExecutionRestartResumeError("operation_id must not be empty")

        try:
            execution_state = self._execution_state_store.load()
        except Exception as exc:
            raise ProjectExecutionRestartResumeError(
                "durable execution state is corrupt or unavailable"
            ) from exc

        if execution_state is None:
            raise ProjectExecutionRestartResumeError("durable execution state is missing")
        if not execution_state.matches_model(model, workspace_id=expected_identity.workspace_id):
            raise ProjectExecutionRestartResumeError(
                "durable execution state does not match expected project/workspace/plan/task coverage"
            )

        try:
            checkpoint = self._checkpoint_store.load(expected_identity)
        except Exception as exc:
            raise ProjectExecutionRestartResumeError(
                "durable lifecycle checkpoint is corrupt or unavailable"
            ) from exc

        if checkpoint is None:
            raise ProjectExecutionRestartResumeError("durable lifecycle checkpoint is missing")
        self._validate_checkpoint(checkpoint, expected_identity, operation_id)

        try:
            lifecycle_state = ProjectLifecycleState.restore_from_checkpoint(
                checkpoint,
                expected_identity,
            )
        except (TypeError, ValueError) as exc:
            raise ProjectExecutionRestartResumeError(
                "durable lifecycle checkpoint cannot be restored safely"
            ) from exc

        return ProjectExecutionRecoveryContext(
            execution_state=execution_state,
            checkpoint=checkpoint,
            lifecycle_state=lifecycle_state,
        )

    def resume(
        self,
        expected_identity: ProjectLifecycleIdentity,
        model: ProjectExecutionModel,
        operation_id: str,
        task_id: str,
        executor: ProjectLifecycleExecutor,
        *,
        timeout: int = 120,
        expected_operation: ProjectLifecycleOperation | None = None,
        resume_token: str | None = None,
        expected_project_version: str | None = None,
        expected_project_revision_id: str | None = None,
    ) -> ProjectOperationResult:
        if not isinstance(executor, ProjectLifecycleExecutor):
            raise TypeError("executor must be ProjectLifecycleExecutor")
        if not isinstance(task_id, str) or not task_id.strip():
            raise ProjectExecutionRestartResumeError("task_id must not be empty")

        recovery = self.recover(expected_identity, model, operation_id)
        execution_state = recovery.execution_state

        if expected_operation is not None and recovery.checkpoint.operation is not expected_operation:
            raise ProjectExecutionRestartResumeError(
                "durable lifecycle checkpoint operation does not match expected operation"
            )
        if resume_token is not None and recovery.checkpoint.resume_token != resume_token.strip():
            raise ProjectExecutionRestartResumeError(
                "durable lifecycle checkpoint resume token does not match expected token"
            )

        if (expected_project_version is not None and (not isinstance(expected_project_version, str) or not expected_project_version.strip())) or (expected_project_revision_id is not None and (not isinstance(expected_project_revision_id, str) or not expected_project_revision_id.strip())):
            raise ProjectExecutionRestartResumeError(
                "expected project revision binding values must be non-empty strings"
            )
        if (expected_project_version is None) != (expected_project_revision_id is None):
            raise ProjectExecutionRestartResumeError(
                "project version and project revision expectation must be supplied together"
            )
        if expected_project_version is not None:
            if execution_state.project_version != expected_project_version.strip() or execution_state.project_revision_id != expected_project_revision_id.strip():
                raise ProjectExecutionRestartResumeError(
                    "durable execution state is not bound to the expected committed project revision"
                )

        if execution_state.status is not ProjectExecutionStatus.PAUSED:
            raise ProjectExecutionRestartResumeError(
                "durable execution state must be paused before resume"
            )
        if task_id.strip() not in {task.task_id for task in execution_state.tasks}:
            raise ProjectExecutionRestartResumeError(
                "resume task_id does not belong to the durable execution state"
            )

        selected = execution_state.task_state(task_id)
        if selected.status in {TaskStatus.COMPLETED, TaskStatus.BLOCKED, TaskStatus.CANCELLED}:
            raise ProjectExecutionRestartResumeError(
                "resume task is not resumable"
            )
        if selected.status is TaskStatus.RUNNING:
            raise ProjectExecutionRestartResumeError(
                "paused execution cannot bind an already-running task"
            )

        running_state = ProjectExecutionState(
            project_id=execution_state.project_id,
            workspace_id=execution_state.workspace_id,
            plan_id=execution_state.plan_id,
            status=ProjectExecutionStatus.RUNNING,
            current_phase_id=execution_state.current_phase_id,
            current_batch_id=execution_state.current_batch_id,
            active_task_id=selected.task_id,
            tasks=tuple(
                ProjectTaskExecutionState(
                    task_id=task.task_id,
                    status=TaskStatus.RUNNING if task.task_id == selected.task_id else task.status,
                    attempt_count=task.attempt_count,
                    last_error=task.last_error,
                    verification_status=task.verification_status,
                    verification_reason=task.verification_reason,
                )
                for task in execution_state.tasks
            ),
            verification_status=execution_state.verification_status,
            verification_reason=execution_state.verification_reason,
            recovery_attempts=execution_state.recovery_attempts,
            replan_attempts=execution_state.replan_attempts,
            plan_revision_id=execution_state.plan_revision_id,
            execution_lineage_id=execution_state.execution_lineage_id,
            active_revision=execution_state.active_revision,
            project_version=execution_state.project_version,
            project_revision_id=execution_state.project_revision_id,
        )
        try:
            self._execution_state_store.save(running_state)
        except Exception as exc:
            raise ProjectExecutionRestartResumeError(
                "durable RUNNING execution state could not be persisted"
            ) from exc

        try:
            result = executor.resume(
                recovery.lifecycle_state,
                operation_id,
                timeout=timeout,
            )
        except Exception as exc:
            paused_state = self._state_after_resume(
                running_state,
                status=ProjectExecutionStatus.PAUSED,
                task_status=TaskStatus.READY,
            )
            try:
                self._execution_state_store.save(paused_state)
            except Exception as persist_exc:
                raise ProjectExecutionRestartResumeError(
                    "durable PAUSED execution state could not be persisted after interruption"
                ) from persist_exc
            raise

        if result.state.stage is ProjectLifecycleStage.PAUSED:
            final_state = self._state_after_resume(
                running_state,
                status=ProjectExecutionStatus.PAUSED,
                task_status=TaskStatus.READY,
            )
        elif result.state.stage is ProjectLifecycleStage.FAILED:
            final_state = self._state_after_resume(
                running_state,
                status=ProjectExecutionStatus.FAILED,
                task_status=TaskStatus.FAILED,
                last_error=result.action_result.message,
            )
        elif result.state.stage is ProjectLifecycleStage.READY:
            final_state = self._state_after_resume(
                running_state,
                status=ProjectExecutionStatus.READY,
                task_status=TaskStatus.READY,
            )
        else:
            raise ProjectExecutionRestartResumeError(
                "lifecycle resume returned an unsupported terminal stage"
            )

        try:
            self._execution_state_store.save(final_state)
        except Exception as exc:
            raise ProjectExecutionRestartResumeError(
                "durable terminal execution state could not be persisted"
            ) from exc
        return result

    @staticmethod
    def _state_after_resume(
        state: ProjectExecutionState,
        *,
        status: ProjectExecutionStatus,
        task_status: TaskStatus,
        last_error: str | None = None,
    ) -> ProjectExecutionState:
        return ProjectExecutionState(
            project_id=state.project_id,
            workspace_id=state.workspace_id,
            plan_id=state.plan_id,
            status=status,
            current_phase_id=state.current_phase_id,
            current_batch_id=state.current_batch_id,
            active_task_id=None,
            tasks=tuple(
                ProjectTaskExecutionState(
                    task_id=task.task_id,
                    status=task_status if task.task_id == state.active_task_id else task.status,
                    attempt_count=task.attempt_count,
                    last_error=last_error if task.task_id == state.active_task_id else task.last_error,
                    verification_status=task.verification_status,
                    verification_reason=task.verification_reason,
                )
                for task in state.tasks
            ),
            verification_status=state.verification_status,
            verification_reason=state.verification_reason,
            recovery_attempts=state.recovery_attempts,
            replan_attempts=state.replan_attempts,
            plan_revision_id=state.plan_revision_id,
            execution_lineage_id=state.execution_lineage_id,
            active_revision=state.active_revision,
            project_version=state.project_version,
            project_revision_id=state.project_revision_id,
        )

    @staticmethod
    def _validate_checkpoint(
        checkpoint: ProjectLifecycleCheckpoint,
        expected_identity: ProjectLifecycleIdentity,
        operation_id: str,
    ) -> None:
        if checkpoint.identity != expected_identity:
            raise ProjectExecutionRestartResumeError(
                "durable lifecycle checkpoint identity does not match expected identity"
            )
        if checkpoint.stage is not ProjectLifecycleStage.PAUSED:
            raise ProjectExecutionRestartResumeError(
                "durable lifecycle checkpoint is not paused"
            )
        if checkpoint.operation_id != operation_id.strip():
            raise ProjectExecutionRestartResumeError(
                "durable lifecycle checkpoint operation does not match requested operation"
            )
        if checkpoint.resume_token != f"operation:{checkpoint.operation_id}":
            raise ProjectExecutionRestartResumeError(
                "durable lifecycle checkpoint resume token is invalid"
            )
        if checkpoint.operation not in {
            ProjectLifecycleOperation.BUILD,
            ProjectLifecycleOperation.TEST,
            ProjectLifecycleOperation.LINT,
            ProjectLifecycleOperation.FORMAT,
        }:
            raise ProjectExecutionRestartResumeError(
                "durable lifecycle checkpoint operation is not resumable"
            )
