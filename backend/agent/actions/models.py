from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ActionMutationContext:
    """Trusted Request-scoped admission context for a bounded Workspace mutation."""

    process_manager: object = field(repr=False, compare=False)
    request_id: str
    deadline_epoch: float

    def run(self, mutation: Callable[[], object]) -> object:
        runner = getattr(self.process_manager, "run_with_request_mutation_guard", None)
        if not callable(runner):
            raise TypeError("Request mutation guard is unavailable")
        return runner(self.request_id, self.deadline_epoch, mutation)


class ActionExecutionOutcomeUnknown(RuntimeError):
    """A side effect may have occurred, but its execution outcome is unknown."""


@dataclass
class ActionRequest:
    name: str
    parameters: dict[str, Any] = field(default_factory=dict)
    request_id: str | None = None
    # Trusted in-process execution context; never accepted from Provider payloads.
    trusted_context: object | None = field(default=None, repr=False, compare=False)


@dataclass
class ActionResult:
    success: bool
    message: str
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class ActionExecutionResult:
    """Pair the planned action identity with its runtime result."""

    request: ActionRequest
    result: ActionResult
    request_id: str | None = None


class Action:
    name: str = ""

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:
        raise NotImplementedError
