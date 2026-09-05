from agent.actions.models import ActionRequest, ActionResult
from agent.actions.executor import ActionExecutor


class Orchestrator:

    def __init__(
        self,
        action_executor: ActionExecutor,
    ):
        self._action_executor = action_executor

    def execute(
        self,
        actions: list[ActionRequest],
    ) -> list[ActionResult]:

        results = []

        for action in actions:
            result = self._action_executor.execute(action)
            results.append(result)

            if not result.success:
                break

        return results
