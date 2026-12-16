import logging

from agent.actions.models import (
    ActionExecutionOutcomeUnknown,
    ActionMutationContext,
    ActionRequest,
    ActionResult,
)
from agent.actions.registry import ActionRegistry
from agent.actions.validator import ActionValidator
from agent.command_executor import CommandExecutor
from agent.workspace import WorkspaceManager


class ActionExecutor:

    _REQUEST_MUTATION_ACTIONS = frozenset({
        "create_file", "write_file", "delete_file", "move_file", "create_directory",
    })

    _logger = logging.getLogger(__name__)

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

    @property
    def workspace_manager(self) -> WorkspaceManager | None:
        """Expose the Workspace boundary identity without exposing mutation internals."""
        return self._workspace_manager

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:

        try:
            validation = self._validator.validate(request)
            parameters = getattr(request, "parameters", None)
            request_id = parameters.get("request_id") if isinstance(parameters, dict) else None
            action_name = getattr(request, "name", None)
            self._logger.info("E2E ACTION_VALIDATOR request=%s success=%s action=%s", request_id, validation.success, action_name)
        except Exception:  # noqa: BLE001 - validation failures must fail closed at this boundary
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
            self._logger.info("E2E ACTION_EXECUTOR START action=%s", request.name)
            mutation_context = request.trusted_context
            if request.name in self._REQUEST_MUTATION_ACTIONS and mutation_context is not None:
                if not isinstance(mutation_context, ActionMutationContext):
                    return ActionResult(
                        success=False,
                        message="Invalid trusted mutation execution context",
                    )
                result = mutation_context.run(lambda: action.execute(request))
            else:
                result = action.execute(request)
            self._logger.info("E2E ACTION_EXECUTOR RESULT action=%s success=%s", request.name, getattr(result, "success", None))
        except ActionExecutionOutcomeUnknown:
            # The caller owns durable UNKNOWN recording and must retain its fence.
            raise
        except Exception as exc:  # noqa: BLE001 - convert action failures while preserving UNKNOWN above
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
