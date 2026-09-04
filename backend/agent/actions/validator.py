from agent.actions.models import ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry


class ActionValidator:

    def __init__(self, registry: ActionRegistry):
        self._registry = registry

    def validate(self, request: ActionRequest) -> ActionResult:
        if not isinstance(request, ActionRequest):
            return ActionResult(
                success=False,
                message="Invalid action request",
            )

        if not isinstance(request.name, str) or not request.name.strip():
            return ActionResult(
                success=False,
                message="Action name is required",
            )

        if not isinstance(request.parameters, dict):
            return ActionResult(
                success=False,
                message=f"Invalid parameters for action: {request.name}",
            )

        action = self._registry.get(request.name.strip())

        if action is None:
            return ActionResult(
                success=False,
                message=f"Action not found: {request.name}",
            )

        return ActionResult(
            success=True,
            message="Action is valid",
            data={"action": action.name},
        )
