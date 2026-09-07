from agent.actions.models import ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry


class ActionValidator:

    def __init__(
        self,
        registry: ActionRegistry,
    ):
        self._registry = registry

    def validate(
        self,
        request: ActionRequest,
    ) -> ActionResult:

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

        action_name = request.name.strip()

        action = self._registry.get(action_name)

        if action is None:
            return ActionResult(
                success=False,
                message=f"Action not found: {action_name}",
            )

        validation = self._validate_parameters(
            action_name,
            request.parameters,
        )

        if not validation.success:
            return validation

        return ActionResult(
            success=True,
            message="Action is valid",
            data={
                "action": action.name,
            },
        )

    def _validate_parameters(
        self,
        action_name: str,
        parameters: dict,
    ) -> ActionResult:

        if action_name == "create_file":

            path = (
                parameters.get("path")
                or parameters.get("filename")
            )

            if not path:
                return ActionResult(
                    success=False,
                    message="File path is required",
                )

        elif action_name == "write_file":

            if not parameters.get("path"):
                return ActionResult(
                    success=False,
                    message="File path is required",
                )

            if "content" not in parameters:
                return ActionResult(
                    success=False,
                    message="File content is required",
                )

        elif action_name == "delete_file":

            if not parameters.get("path"):
                return ActionResult(
                    success=False,
                    message="File path is required",
                )

        elif action_name == "move_file":

            if not parameters.get("source"):
                return ActionResult(
                    success=False,
                    message="Source path is required",
                )

            if not parameters.get("destination"):
                return ActionResult(
                    success=False,
                    message="Destination path is required",
                )

        return ActionResult(
            success=True,
            message="Parameters are valid",
        )
