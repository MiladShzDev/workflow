from agent.actions.models import (
    ActionRequest,
    ActionResult,
)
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
