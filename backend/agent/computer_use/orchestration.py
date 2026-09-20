from dataclasses import dataclass
from enum import Enum
from time import monotonic
from typing import Callable

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest, ActionResult
from agent.computer_use.workflow import (
    IDEWorkflowComposer,
    WorkflowCapability,
    WorkflowRequest,
    WorkflowStep,
)


class ExecutionStatus(str, Enum):
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


@dataclass(frozen=True)
class StepExecutionResult:
    step_id: str
    capability: WorkflowCapability
    status: ExecutionStatus
    result: ActionResult | None = None
    message: str = ""


@dataclass(frozen=True)
class WorkflowExecutionResult:
    workflow_id: str
    request_id: str
    status: ExecutionStatus
    steps: tuple[StepExecutionResult, ...]
    message: str

    @property
    def success(self) -> bool:
        return self.status is ExecutionStatus.COMPLETED

    @property
    def cancelled(self) -> bool:
        return self.status is ExecutionStatus.CANCELLED


class ComputerUseExecutionOrchestrator:
    """Bounded sequential orchestration over the canonical ActionExecutor."""

    def __init__(
        self,
        action_executor: ActionExecutor,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> None:
        if not isinstance(action_executor, ActionExecutor):
            raise TypeError("action_executor must be an ActionExecutor")
        if is_cancelled is not None and not callable(is_cancelled):
            raise TypeError("is_cancelled must be callable")
        self._action_executor = action_executor
        self._composer = IDEWorkflowComposer(action_executor)
        self._is_cancelled = is_cancelled or (lambda: False)

    def _cancelled(self) -> bool:
        try:
            return bool(self._is_cancelled())
        except Exception:
            return True

    def execute(self, workflow: WorkflowRequest) -> WorkflowExecutionResult:
        if not isinstance(workflow, WorkflowRequest):
            return WorkflowExecutionResult(
                "", "", ExecutionStatus.FAILED, (), "Invalid workflow request"
            )

        requests: list[tuple[WorkflowStep, ActionRequest]] = []
        try:
            for step in workflow.steps:
                requests.append((step, self._composer.to_action_request(step)))
        except (TypeError, ValueError) as exc:
            return WorkflowExecutionResult(
                workflow.workflow_id,
                workflow.request_id,
                ExecutionStatus.FAILED,
                (),
                str(exc),
            )

        started = monotonic()
        results: list[StepExecutionResult] = []
        for step, request in requests:
            if self._cancelled():
                return WorkflowExecutionResult(
                    workflow.workflow_id,
                    workflow.request_id,
                    ExecutionStatus.CANCELLED,
                    tuple(results),
                    "Workflow cancelled",
                )

            remaining = workflow.timeout_seconds - (monotonic() - started)
            if remaining <= 0:
                return WorkflowExecutionResult(
                    workflow.workflow_id,
                    workflow.request_id,
                    ExecutionStatus.TIMEOUT,
                    tuple(results),
                    "Workflow timeout exceeded",
                )

            effective_timeout = max(1, int(remaining))
            if step.timeout_seconds is not None:
                effective_timeout = min(effective_timeout, step.timeout_seconds)

            parameters = dict(request.parameters)
            parameters["timeout_seconds"] = effective_timeout
            bounded_request = ActionRequest(name=request.name, parameters=parameters)
            action_result = self._action_executor.execute(bounded_request)

            if not isinstance(action_result, ActionResult):
                action_result = ActionResult(False, "Action returned an invalid result")

            step_status = (
                ExecutionStatus.COMPLETED
                if action_result.success
                else ExecutionStatus.FAILED
            )
            results.append(
                StepExecutionResult(
                    step.step_id,
                    step.capability,
                    step_status,
                    action_result,
                    action_result.message,
                )
            )
            if not action_result.success:
                return WorkflowExecutionResult(
                    workflow.workflow_id,
                    workflow.request_id,
                    ExecutionStatus.FAILED,
                    tuple(results),
                    action_result.message,
                )

        return WorkflowExecutionResult(
            workflow.workflow_id,
            workflow.request_id,
            ExecutionStatus.COMPLETED,
            tuple(results),
            "Workflow completed successfully",
        )
