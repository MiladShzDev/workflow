from __future__ import annotations

from dataclasses import dataclass

from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_execution_state import ProjectExecutionState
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
        executor: ProjectLifecycleExecutor,
        *,
        timeout: int = 120,
    ) -> ProjectOperationResult:
        if not isinstance(executor, ProjectLifecycleExecutor):
            raise TypeError("executor must be ProjectLifecycleExecutor")
        recovery = self.recover(expected_identity, model, operation_id)
        return executor.resume(
            recovery.lifecycle_state,
            operation_id,
            timeout=timeout,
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
