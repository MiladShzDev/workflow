from agent.actions.models import (
    ActionExecutionResult,
    ActionRequest,
)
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
        request_id: str | None = None,
    ) -> list[ActionExecutionResult]:

        if request_id is not None and (
            not isinstance(request_id, str)
            or not request_id.strip()
        ):
            raise ValueError("Invalid request identity")

        planned_actions = self._planner.plan_strict(
            actions
        )

        results = []

        for action in planned_actions:
            result = self._action_executor.execute(
                action
            )

            results.append(
                ActionExecutionResult(
                    request=action,
                    result=result,
                    request_id=request_id,
                )
            )

            if not result.success:
                break

        return results
