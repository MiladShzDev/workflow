from agent.actions.models import (
    Action,
    ActionRequest,
    ActionResult,
)

from agent.command_executor import CommandExecutor
from agent.workspace import WorkspaceManager


class CommandAction(Action):

    name = "command"

    def __init__(
        self,
        command_executor: CommandExecutor,
        workspace_manager: WorkspaceManager,
    ):
        self._command_executor = command_executor
        self._workspace_manager = workspace_manager

    def execute(self, request: ActionRequest) -> ActionResult:
        command = request.parameters.get("command")
        if not command:
            return ActionResult(success=False, message="Command is required")

        workspace = self._workspace_manager.get_workspace()
        if workspace is None:
            return ActionResult(success=False, message="Workspace is not configured")

        cwd = request.parameters.get("cwd")
        if cwd is None:
            cwd = str(workspace)

        timeout = request.parameters.get("timeout", 30)

        try:
            result = self._command_executor.execute(
                command=command,
                cwd=cwd,
                timeout=timeout,
                workspace=workspace,
            )

            return ActionResult(
                success=result["success"],
                message=result["message"],
                data={
                    "command": command,
                    "cwd": cwd,
                    "stdout": result["stdout"],
                    "stderr": result["stderr"],
                    "return_code": result["return_code"],
                },
            )
        except Exception as exc:
            return ActionResult(success=False, message=str(exc))
