from agent.actions.models import ActionRequest, ActionResult
from agent.actions.executor import ActionExecutor
from agent.planner.planner import ActionPlanner


class Orchestrator:

    def __init__(
        self,
        action_executor: ActionExecutor,
        planner: ActionPlanner | None = None,
    ):
        self._action_executor = action_executor
        self._planner = planner or ActionPlanner()

    def execute(
        self,
        actions: list[ActionRequest],
    ) -> list[ActionResult]:

        planned_actions = self._planner.plan_strict(
            actions
        )

        results = []

        for action in planned_actions:
            result = self._action_executor.execute(
                action
            )

            results.append(result)

            if not result.success:
                break

        return results
