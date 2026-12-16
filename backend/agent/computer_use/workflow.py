from dataclasses import dataclass
from enum import Enum
from time import monotonic
from types import MappingProxyType
from typing import Any, Mapping

from agent.actions.models import ActionRequest, ActionResult
from agent.actions.executor import ActionExecutor


class WorkflowCapability(str, Enum):
    DISCOVER_APPLICATION = "discover_application"
    DISCOVER_WINDOW = "discover_window"
    READ_SCREEN = "read_screen"
    OBSERVE_UI_TEXT = "observe_ui_text"
    CLICK = "click"
    DOUBLE_CLICK = "double_click"
    TYPE_TEXT = "type_text"
    PRESS_KEY = "press_key"
    HOTKEY = "hotkey"
    SCROLL = "scroll"
    DRAG = "drag"
    RUN_PROCESS = "run_process"
    WAIT = "wait"
    VERIFY = "verify"


_MAX_WORKFLOW_STEPS = 64
_MAX_TIMEOUT_SECONDS = 600


def _immutable_value(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType(
            {key: _immutable_value(item) for key, item in value.items()}
        )
    if isinstance(value, (list, tuple)):
        return tuple(_immutable_value(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_immutable_value(item) for item in value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError("Workflow parameters must contain only immutable scalar/container values")


def _mutable_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _mutable_value(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_mutable_value(item) for item in value]
    if isinstance(value, frozenset):
        return {_mutable_value(item) for item in value}
    return value


def _validate_identifier(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError(f"{field_name} must be a non-empty canonical string")
    return value


@dataclass(frozen=True)
class WorkflowStep:
    step_id: str
    capability: WorkflowCapability
    parameters: Mapping[str, Any]
    timeout_seconds: int | None = None

    def __post_init__(self) -> None:
        _validate_identifier(self.step_id, "step_id")
        if not isinstance(self.capability, WorkflowCapability):
            raise TypeError("capability must be a WorkflowCapability")
        if not isinstance(self.parameters, Mapping):
            raise TypeError("parameters must be a mapping")
        object.__setattr__(
            self,
            "parameters",
            MappingProxyType(
                {key: _immutable_value(value) for key, value in dict(self.parameters).items()}
            ),
        )
        if self.timeout_seconds is not None:
            if (
                not isinstance(self.timeout_seconds, int)
                or isinstance(self.timeout_seconds, bool)
                or self.timeout_seconds < 1
                or self.timeout_seconds > _MAX_TIMEOUT_SECONDS
            ):
                raise ValueError("step timeout is outside the allowed range")


@dataclass(frozen=True)
class WorkflowRequest:
    workflow_id: str
    request_id: str
    steps: tuple[WorkflowStep, ...]
    max_steps: int
    timeout_seconds: int
    verification_policy: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        _validate_identifier(self.workflow_id, "workflow_id")
        _validate_identifier(self.request_id, "request_id")
        if not isinstance(self.steps, tuple):
            object.__setattr__(self, "steps", tuple(self.steps))
        if not self.steps:
            raise ValueError("workflow steps must not be empty")
        if (
            not isinstance(self.max_steps, int)
            or isinstance(self.max_steps, bool)
            or self.max_steps < 1
            or self.max_steps > _MAX_WORKFLOW_STEPS
        ):
            raise ValueError("max_steps is outside the allowed range")
        if len(self.steps) > self.max_steps:
            raise ValueError("workflow contains more steps than max_steps")
        if (
            not isinstance(self.timeout_seconds, int)
            or isinstance(self.timeout_seconds, bool)
            or self.timeout_seconds < 1
            or self.timeout_seconds > _MAX_TIMEOUT_SECONDS
        ):
            raise ValueError("workflow timeout is outside the allowed range")
        if any(not isinstance(step, WorkflowStep) for step in self.steps):
            raise TypeError("workflow steps must contain WorkflowStep values")
        step_ids = [step.step_id for step in self.steps]
        if len(step_ids) != len(set(step_ids)):
            raise ValueError("workflow step identifiers must be unique")
        if any(
            step.timeout_seconds is not None
            and step.timeout_seconds > self.timeout_seconds
            for step in self.steps
        ):
            raise ValueError("step timeout must not exceed workflow timeout")
        if self.verification_policy is not None:
            if not isinstance(self.verification_policy, Mapping):
                raise TypeError("verification_policy must be a mapping")
            object.__setattr__(
                self,
                "verification_policy",
                MappingProxyType(
                    {
                        key: _immutable_value(value)
                        for key, value in dict(self.verification_policy).items()
                    }
                ),
            )


@dataclass(frozen=True)
class WorkflowStepResult:
    step_id: str
    capability: WorkflowCapability
    result: ActionResult


@dataclass(frozen=True)
class WorkflowResult:
    success: bool
    message: str
    steps: tuple[WorkflowStepResult, ...]
    cancelled: bool = False


class IDEWorkflowComposer:
    """Bounded sequential composition over the canonical ActionExecutor."""

    _ACTION_MAP = {
        WorkflowCapability.READ_SCREEN: "computer_use",
        WorkflowCapability.OBSERVE_UI_TEXT: "computer_use",
        WorkflowCapability.CLICK: "computer_use",
        WorkflowCapability.DOUBLE_CLICK: "computer_use",
        WorkflowCapability.TYPE_TEXT: "computer_use",
        WorkflowCapability.PRESS_KEY: "computer_use",
        WorkflowCapability.HOTKEY: "computer_use",
        WorkflowCapability.SCROLL: "computer_use",
        WorkflowCapability.DRAG: "computer_use",
        WorkflowCapability.RUN_PROCESS: "computer_use",
        WorkflowCapability.WAIT: "computer_use",
        WorkflowCapability.DISCOVER_WINDOW: "computer_use",
        WorkflowCapability.DISCOVER_APPLICATION: "computer_use",
    }

    _COMPUTER_ACTION_MAP = {
        WorkflowCapability.DISCOVER_WINDOW: "find_window",
        WorkflowCapability.READ_SCREEN: "read_screen",
        WorkflowCapability.OBSERVE_UI_TEXT: "observe_ui_text",
        WorkflowCapability.CLICK: "click",
        WorkflowCapability.DOUBLE_CLICK: "double_click",
        WorkflowCapability.TYPE_TEXT: "type_text",
        WorkflowCapability.PRESS_KEY: "press_key",
        WorkflowCapability.HOTKEY: "hotkey",
        WorkflowCapability.SCROLL: "scroll",
        WorkflowCapability.DRAG: "drag",
        WorkflowCapability.RUN_PROCESS: "run_process",
        WorkflowCapability.WAIT: "wait_for",
    }

    def __init__(self, action_executor: ActionExecutor):
        if not isinstance(action_executor, ActionExecutor):
            raise TypeError("action_executor must be an ActionExecutor")
        self._action_executor = action_executor

    def to_action_request(self, step: WorkflowStep) -> ActionRequest:
        if not isinstance(step, WorkflowStep):
            raise TypeError("step must be a WorkflowStep")
        action_name = self._ACTION_MAP.get(step.capability)
        if action_name is None:
            raise ValueError(f"Unsupported workflow capability: {step.capability.value}")
        computer_action = self._COMPUTER_ACTION_MAP.get(step.capability)
        if computer_action is None:
            raise ValueError(f"Unsupported workflow capability: {step.capability.value}")
        parameters = _mutable_value(step.parameters)
        parameters = {
            "action": computer_action,
            "parameters": parameters,
        }
        if step.timeout_seconds is not None:
            parameters["timeout_seconds"] = step.timeout_seconds
        return ActionRequest(name=action_name, parameters=parameters)

    def execute(self, workflow: WorkflowRequest) -> WorkflowResult:
        if not isinstance(workflow, WorkflowRequest):
            return WorkflowResult(False, "Invalid workflow request", ())

        # Validate and translate the complete immutable step sequence before
        # executing anything. This prevents partial execution when a later
        # step is unsupported or malformed.
        requests: list[tuple[WorkflowStep, ActionRequest]] = []
        try:
            for step in workflow.steps:
                requests.append((step, self.to_action_request(step)))
        except (TypeError, ValueError) as exc:
            return WorkflowResult(False, str(exc), ())

        started = monotonic()
        results: list[WorkflowStepResult] = []
        for step, request in requests:
            elapsed = monotonic() - started
            remaining = workflow.timeout_seconds - elapsed
            if remaining <= 0:
                return WorkflowResult(
                    False,
                    "Workflow timeout exceeded",
                    tuple(results),
                )

            if step.timeout_seconds is not None:
                effective_timeout = min(step.timeout_seconds, max(1, int(remaining)))
            else:
                effective_timeout = max(1, int(remaining))

            if effective_timeout != step.timeout_seconds:
                parameters = dict(request.parameters)
                parameters["timeout_seconds"] = effective_timeout
                request = ActionRequest(name=request.name, parameters=parameters)

            result = self._action_executor.execute(request)
            results.append(WorkflowStepResult(step.step_id, step.capability, result))
            if not result.success:
                return WorkflowResult(
                    False,
                    result.message,
                    tuple(results),
                    cancelled=False,
                )
        return WorkflowResult(True, "Workflow completed successfully", tuple(results))
