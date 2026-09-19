from __future__ import annotations

from dataclasses import dataclass

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest, ActionResult
from agent.domain.project_lifecycle import (
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.process_manager import ProcessManager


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
    ) -> None:
        if not isinstance(action_executor, ActionExecutor):
            raise TypeError("action_executor must be ActionExecutor")
        if not isinstance(process_manager, ProcessManager):
            raise TypeError("process_manager must be ProcessManager")
        self._action_executor = action_executor
        self._process_manager = process_manager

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
        finally:
            self._process_manager.reset_request_id(token)

        final_stage = (
            ProjectLifecycleStage.READY
            if action_result.success
            else ProjectLifecycleStage.FAILED
        )
        final_state = active_state.transition(final_stage)

        return ProjectOperationResult(
            operation=operation,
            operation_id=operation_id,
            state=final_state,
            action_result=action_result,
        )

    def cancel(self, operation_id: str) -> int:
        return self._process_manager.cancel(operation_id)
