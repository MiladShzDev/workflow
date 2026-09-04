from agent.actions.models import (
    ActionRequest,
    ActionResult,
)
from agent.actions.registry import ActionRegistry
from agent.actions.validator import ActionValidator


class ActionExecutor:

    def __init__(
        self,
        registry: ActionRegistry,
    ):
        self._registry = registry
        self._validator = ActionValidator(registry)

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:

        validation = self._validator.validate(request)

        if not validation.success:
            return validation

        action = self._registry.get(
            request.name.strip()
        )

        if action is None:
            return ActionResult(
                success=False,
                message=f"Action not found: {request.name}",
            )

        return action.execute(
            request
        )
