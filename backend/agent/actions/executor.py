from agent.actions.models import ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.actions.validator import ActionValidator
from agent.command_executor import CommandExecutor
from agent.workspace import WorkspaceManager


class ActionExecutor:

    def __init__(
        self,
        registry: ActionRegistry,
        workspace_manager: WorkspaceManager | None = None,
        command_executor: CommandExecutor | None = None,
    ):
        self._registry = registry

        self._workspace_manager = workspace_manager
        self._command_executor = command_executor

        self._validator = ActionValidator(
            registry,
            workspace_manager,
            command_executor,
        )

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:

        try:
            validation = self._validator.validate(request)
        except Exception:
            return ActionResult(
                success=False,
                message="Action validation failed",
            )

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

        try:
            result = action.execute(request)
        except Exception as exc:
            return ActionResult(
                success=False,
                message=f"Action execution failed: {exc}",
            )

        if not isinstance(result, ActionResult):
            return ActionResult(
                success=False,
                message="Action returned an invalid result",
            )

        if not isinstance(result.success, bool):
            return ActionResult(
                success=False,
                message="Action returned an invalid success flag",
            )

        if not isinstance(result.message, str):
            return ActionResult(
                success=False,
                message="Action returned an invalid message",
            )

        if not isinstance(result.data, dict):
            return ActionResult(
                success=False,
                message="Action returned invalid result data",
            )

        return result
