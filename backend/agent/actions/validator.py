from pathlib import Path

from agent.actions.models import ActionRequest, ActionResult
from agent.actions.protocol import ActionProtocol
from agent.actions.registry import ActionRegistry
from agent.command_executor import CommandExecutor
from agent.workspace import WorkspaceManager


class ActionValidator:

    _ALLOWED_GIT_OPERATIONS = frozenset({
        "status",
        "diff",
        "log",
        "branch",
    })

    def __init__(
        self,
        registry: ActionRegistry,
        workspace_manager: WorkspaceManager | None = None,
        command_executor: CommandExecutor | None = None,
    ):
        self._registry = registry
        self._workspace_manager = workspace_manager
        self._command_executor = command_executor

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

        action_name = request.name
        canonical_name = ActionProtocol.canonical_name(action_name)

        if not canonical_name or action_name != canonical_name:
            return ActionResult(
                success=False,
                message=f"Non-canonical action name: {action_name}",
            )

        action = self._registry.get(canonical_name)

        if action is None:
            return ActionResult(
                success=False,
                message=f"Action not found: {canonical_name}",
            )

        if action.name != canonical_name:
            return ActionResult(
                success=False,
                message=f"Action registry identity mismatch: {canonical_name}",
            )

        validation = self._validate_parameters(
            canonical_name,
            request.parameters,
        )

        if not validation.success:
            return validation

        return ActionResult(
            success=True,
            message="Action is valid",
            data={
                "action": canonical_name,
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

            path_validation = self._validate_workspace_path(path)

            if not path_validation.success:
                return path_validation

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

            path_validation = self._validate_workspace_path(
                parameters["path"]
            )

            if not path_validation.success:
                return path_validation

        elif action_name == "read_file":

            if not parameters.get("path"):
                return ActionResult(
                    success=False,
                    message="File path is required",
                )

            path_validation = self._validate_workspace_path(
                parameters["path"]
            )

            if not path_validation.success:
                return path_validation

        elif action_name == "delete_file":

            if not parameters.get("path"):
                return ActionResult(
                    success=False,
                    message="File path is required",
                )

            path_validation = self._validate_workspace_path(
                parameters["path"]
            )

            if not path_validation.success:
                return path_validation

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

            source_validation = self._validate_workspace_path(
                parameters["source"]
            )

            if not source_validation.success:
                return source_validation

            destination_validation = self._validate_workspace_path(
                parameters["destination"]
            )

            if not destination_validation.success:
                return destination_validation

        elif action_name == "create_directory":

            if not parameters.get("path"):
                return ActionResult(
                    success=False,
                    message="Directory path is required",
                )

            path_validation = self._validate_workspace_path(
                parameters["path"]
            )

            if not path_validation.success:
                return path_validation

        elif action_name == "list_files":

            path = parameters.get("path", ".")

            path_validation = self._validate_workspace_path(path)

            if not path_validation.success:
                return path_validation

        elif action_name == "search_files":

            if not parameters.get("query"):
                return ActionResult(
                    success=False,
                    message="Search query is required",
                )

            path = parameters.get("path", ".")

            path_validation = self._validate_workspace_path(path)

            if not path_validation.success:
                return path_validation

        elif action_name == "command":

            if not parameters.get("command"):
                return ActionResult(
                    success=False,
                    message="Command is required",
                )

            command_validation = self._validate_command(
                parameters["command"]
            )

            if not command_validation.success:
                return command_validation

            cwd = parameters.get("cwd")

            if cwd is not None:
                cwd_validation = self._validate_workspace_path(cwd)

                if not cwd_validation.success:
                    return cwd_validation

            workspace_validation = self._validate_command_workspace_arguments(
                parameters["command"]
            )

            if not workspace_validation.success:
                return workspace_validation

            timeout = parameters.get("timeout", 30)

            if (
                not isinstance(timeout, int)
                or isinstance(timeout, bool)
                or timeout <= 0
                or timeout > 300
            ):
                return ActionResult(
                    success=False,
                    message="Invalid command timeout",
                )

        elif action_name == "git":

            operation = parameters.get("operation")

            if not isinstance(operation, str) or not operation.strip():
                return ActionResult(
                    success=False,
                    message="Git operation is required",
                )

            operation = operation.strip().lower()

            if operation not in self._ALLOWED_GIT_OPERATIONS:
                return ActionResult(
                    success=False,
                    message=(
                        "Git operation is not allowed: "
                        f"{operation}"
                    ),
                )

        return ActionResult(
            success=True,
            message="Parameters are valid",
        )

    def _validate_workspace_path(
        self,
        path: str,
    ) -> ActionResult:

        if not isinstance(path, str) or not path.strip():
            return ActionResult(
                success=False,
                message="Path is required",
            )

        if self._workspace_manager is None:
            return ActionResult(
                success=False,
                message="Workspace validation is not configured",
            )

        workspace = self._workspace_manager.get_workspace()

        if workspace is None:
            return ActionResult(
                success=False,
                message="Workspace is not configured",
            )

        try:
            requested = (workspace / path).resolve()
            requested.relative_to(workspace)
        except (OSError, ValueError):
            return ActionResult(
                success=False,
                message="Path is outside workspace",
            )

        return ActionResult(
            success=True,
            message="Path is valid",
        )

    def _validate_command_workspace_arguments(
        self,
        command: str,
    ) -> ActionResult:
        if self._workspace_manager is None:
            return ActionResult(
                success=False,
                message="Workspace validation is not configured",
            )

        workspace = self._workspace_manager.get_workspace()

        if workspace is None:
            return ActionResult(
                success=False,
                message="Workspace is not configured",
            )

        if not self._command_executor.validate_workspace_arguments(
            command,
            workspace,
        ):
            return ActionResult(
                success=False,
                message="Command path is outside workspace",
            )

        return ActionResult(
            success=True,
            message="Command paths are valid",
        )

    def _validate_command(
        self,
        command: str,
    ) -> ActionResult:

        if not isinstance(command, str) or not command.strip():
            return ActionResult(
                success=False,
                message="Command cannot be empty",
            )

        if self._command_executor is None:
            return ActionResult(
                success=False,
                message="Command validation is not configured",
            )

        if not self._command_executor.is_allowed(command):
            return ActionResult(
                success=False,
                message="Command is not allowed",
            )

        return ActionResult(
            success=True,
            message="Command is valid",
        )
