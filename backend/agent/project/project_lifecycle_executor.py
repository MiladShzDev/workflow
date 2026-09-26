from __future__ import annotations

from dataclasses import dataclass

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest, ActionResult
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.process_manager import ProcessManager
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore


@dataclass(frozen=True, slots=True)
class ProjectOperationResult:
    operation: ProjectLifecycleOperation
    operation_id: str
    state: ProjectLifecycleState
    action_result: ActionResult


_OPERATION_COMMAND = {
    ProjectLifecycleOperation.BUILD: ("flutter", ("build",)),
    ProjectLifecycleOperation.TEST: ("flutter", ("test",)),
    ProjectLifecycleOperation.LINT: ("flutter", ("analyze",)),
    ProjectLifecycleOperation.FORMAT: (
        "dart",
        ("format", "--output=none", "--set-exit-if-changed", "."),
    ),
}

_OPERATION_STAGE = {
    ProjectLifecycleOperation.BUILD: ProjectLifecycleStage.BUILDING,
    ProjectLifecycleOperation.TEST: ProjectLifecycleStage.TESTING,
    ProjectLifecycleOperation.LINT: ProjectLifecycleStage.LINTING,
    ProjectLifecycleOperation.FORMAT: ProjectLifecycleStage.FORMATTING,
}


class ProjectLifecycleExecutor:
    """Execute one bounded project operation through the canonical Action boundary."""

    def __init__(
        self,
        action_executor: ActionExecutor,
        process_manager: ProcessManager,
        checkpoint_store: ProjectLifecycleCheckpointStore,
    ) -> None:
        if not isinstance(action_executor, ActionExecutor):
            raise TypeError("action_executor must be ActionExecutor")
        if not isinstance(process_manager, ProcessManager):
            raise TypeError("process_manager must be ProcessManager")
        if not isinstance(checkpoint_store, ProjectLifecycleCheckpointStore):
            raise TypeError("checkpoint_store must be ProjectLifecycleCheckpointStore")
        self._action_executor = action_executor
        self._process_manager = process_manager
        self._checkpoint_store = checkpoint_store

    def execute(
        self,
        state: ProjectLifecycleState,
        operation: ProjectLifecycleOperation,
        operation_id: str,
        *,
        timeout: int = 120,
    ) -> ProjectOperationResult:
        if not isinstance(state, ProjectLifecycleState):
            raise ValueError("state must be ProjectLifecycleState")
        if not isinstance(operation, ProjectLifecycleOperation):
            raise ValueError("operation must be ProjectLifecycleOperation")
        if operation not in _OPERATION_COMMAND:
            raise ValueError("operation is not executable in this batch")
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise ValueError("operation_id must be a non-empty string")
        if operation_id.strip() != operation_id:
            raise ValueError("operation_id must not contain surrounding whitespace")
        if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0:
            raise ValueError("timeout must be a positive integer")
        if timeout > self._process_manager.MAX_TIMEOUT_SECONDS:
            raise ValueError("timeout exceeds process manager limit")

        active_state = state.transition(
            _OPERATION_STAGE[operation],
            operation=operation,
            operation_id=operation_id,
        )

        checkpoint = ProjectLifecycleCheckpoint(
            identity=active_state.identity,
            operation=operation,
            operation_id=operation_id,
            stage=active_state.stage,
            step_index=0,
            total_steps=1,
            resume_token=f"operation:{operation_id}",
        )
        self._checkpoint_store.save(checkpoint)

        executable, arguments = _OPERATION_COMMAND[operation]
        request = ActionRequest(
            "process",
            {
                "executable": executable,
                "arguments": list(arguments),
                "cwd": ".",
                "timeout": timeout,
            },
        )

        token = self._process_manager.set_request_id(operation_id)
        try:
            action_result = self._action_executor.execute(request)
        except Exception:
            self._checkpoint_store.save(
                ProjectLifecycleCheckpoint(
                    identity=active_state.identity,
                    operation=operation,
                    operation_id=operation_id,
                    stage=ProjectLifecycleStage.PAUSED,
                    step_index=0,
                    total_steps=1,
                    resume_token=f"operation:{operation_id}",
                )
            )
            raise
        finally:
            self._process_manager.reset_request_id(token)

        if action_result.data.get("cancelled") is True:
            final_state = active_state.transition(ProjectLifecycleStage.PAUSED)
            self._checkpoint_store.save(
                ProjectLifecycleCheckpoint(
                    identity=active_state.identity,
                    operation=operation,
                    operation_id=operation_id,
                    stage=ProjectLifecycleStage.PAUSED,
                    step_index=0,
                    total_steps=1,
                    resume_token=f"operation:{operation_id}",
                )
            )
        else:
            final_stage = (
                ProjectLifecycleStage.READY
                if action_result.success
                else ProjectLifecycleStage.FAILED
            )
            final_state = active_state.transition(final_stage)
            self._checkpoint_store.delete(active_state.identity)

        return ProjectOperationResult(
            operation=operation,
            operation_id=operation_id,
            state=final_state,
            action_result=action_result,
        )

    def resume(
        self,
        state: ProjectLifecycleState,
        operation_id: str,
        *,
        timeout: int = 120,
    ) -> ProjectOperationResult:
        if not isinstance(state, ProjectLifecycleState):
            raise ValueError("state must be ProjectLifecycleState")
        if state.stage is not ProjectLifecycleStage.PAUSED:
            raise ValueError("resume requires PAUSED lifecycle state")
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise ValueError("operation_id must be a non-empty string")
        if state.operation_id != operation_id:
            raise ValueError("resume operation_id does not match lifecycle state")
        checkpoint = self._checkpoint_store.load(state.identity)
        if checkpoint is None:
            raise ValueError("resume checkpoint is missing")
        if checkpoint.stage is not ProjectLifecycleStage.PAUSED:
            raise ValueError("resume checkpoint is not paused")
        if checkpoint.operation_id != operation_id:
            raise ValueError("resume operation_id does not match checkpoint")
        if state.operation is not None and checkpoint.operation is not state.operation:
            raise ValueError("resume operation does not match lifecycle state")
        if checkpoint.resume_token != f"operation:{operation_id}":
            raise ValueError("resume checkpoint token does not match operation")
        restored_state = ProjectLifecycleState.restore_from_checkpoint(checkpoint, state.identity)
        return self.execute(
            restored_state,
            checkpoint.operation,
            checkpoint.operation_id,
            timeout=timeout,
        )

    def cancel(self, operation_id: str) -> int:
        return self._process_manager.cancel(operation_id)
