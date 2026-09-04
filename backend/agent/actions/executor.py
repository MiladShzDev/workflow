from agent.actions.models import (
    ActionRequest,
    ActionResult,
)
from agent.actions.registry import ActionRegistry


class ActionExecutor:

    def __init__(
        self,
        registry: ActionRegistry,
    ):
        self._registry = registry

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:

        action = self._registry.get(
            request.name
        )

        if action is None:
            return ActionResult(
                success=False,
                message=f"Action not found: {request.name}",
            )

        return action.execute(
            request
        )