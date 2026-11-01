from agent.actions.models import Action, ActionRequest, ActionResult
from agent.computer_use.engine import ComputerUseEngine
from agent.computer_use.models import ComputerUseAction, ComputerUseRequest
from agent.process_manager import ProcessManager


class ComputerUseActionExecutor(Action):
    name = "computer_use"

    def __init__(self, engine: ComputerUseEngine):
        self._engine = engine

    def execute(self, request: ActionRequest) -> ActionResult:
        parameters = request.parameters
        try:
            action = ComputerUseAction(parameters["action"])
        except (KeyError, ValueError, TypeError):
            return ActionResult(False, "Invalid computer-use action")

        computer_request = ComputerUseRequest(
            action=action,
            parameters=dict(parameters.get("parameters", {})),
            timeout_seconds=parameters.get("timeout_seconds", 30),
            destructive=parameters.get("destructive", False),
            confirmation_required=parameters.get("confirmation_required", False),
        )
        request_token = ProcessManager.set_request_id(request.request_id)
        try:
            result = self._engine.execute(computer_request)
        finally:
            ProcessManager.reset_request_id(request_token)
        return ActionResult(
            success=result.success,
            message=result.message,
            data=dict(result.data),
        )
