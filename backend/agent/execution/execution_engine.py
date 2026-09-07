from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest
from agent.context.project_context import ProjectContext
from agent.events.event_manager import event_manager
from agent.execution.provider_bridge import ProviderBridge
from agent.planner.planner import ActionPlanner
from agent.router.ai_router import AIRouter


class ExecutionEngine:

    def __init__(
        self,
        action_executor: ActionExecutor,
        planner: ActionPlanner,
    ):
        self.router = AIRouter()
        self.bridge = ProviderBridge()
        self.action_executor = action_executor
        self.planner = planner


    async def execute(
        self,
        project_id: str,
        capability: str,
        task: str,
        request_id: str,
        provider_name: str | None = None,
    ) -> dict:

        context = ProjectContext(
            project_id
        )

        context.add_task(
            task
        )


        planned_actions = self.planner.plan(
            task
        )


        if planned_actions:

            action_results = []

            await event_manager.publish(
                {
                    "type": "local_execution_started",
                    "request_id": request_id,
                    "task": task,
                }
            )


            for request in planned_actions:

                result = self.action_executor.execute(
                    request
                )

                action_results.append(
                    {
                        "name": request.name,
                        "success": result.success,
                        "message": result.message,
                        "data": result.data,
                    }
                )


                if not result.success:
                    break


            execution = {
                "success": True,
                "provider": "local",
                "result": "",
                "actions": action_results,
                "metadata": {},
                "raw": None,
            }


            await event_manager.publish(
                {
                    "type": "execution_result_ready",
                    "request_id": request_id,
                    "provider": "local",
                    "result": execution,
                }
            )


            return {
                "project": project_id,
                "task": task,
                "provider": "local",
                "status": "completed",
                "route": {
                    "provider": "local",
                    "reason": "Handled by ActionPlanner",
                },
                "execution": execution,
                "context": context.get_context(),
            }


        if provider_name:

            route = {
                "provider": provider_name,
                "capability": capability,
                "task": task,
            }

            provider = provider_name

        else:

            route = self.router.select_provider(
                capability,
                task,
            )

            if route["provider"] is None:
                return {
                    "project": project_id,
                    "task": task,
                    "status": "no_provider_available",
                    "route": route,
                }

            provider = route["provider"]


        await event_manager.publish(
            {
                "type": "execution_started",
                "request_id": request_id,
                "provider": provider,
                "task": task,
            }
        )


        bridge_result = await self.bridge.execute(
            provider,
            task,
            request_id,
        )


        if not bridge_result.get(
            "success",
            False
        ):

            return {
                "project": project_id,
                "task": task,
                "provider": provider,
                "status": "failed",
                "route": route,
                "execution": bridge_result,
                "context": context.get_context(),
            }


        action_results = []


        for action_data in bridge_result.get(
            "actions",
            []
        ):

            if not isinstance(
                action_data,
                dict
            ):
                continue


            request = ActionRequest(
                name=action_data.get(
                    "name",
                    ""
                ),
                parameters=action_data.get(
                    "parameters",
                    {}
                ),
            )


            result = self.action_executor.execute(
                request
            )


            action_results.append(
                {
                    "name": request.name,
                    "success": result.success,
                    "message": result.message,
                    "data": result.data,
                }
            )


        execution = {
            "success": True,
            "provider": provider,
            "result": bridge_result.get(
                "result",
                ""
            ),
            "actions": action_results,
            "metadata": bridge_result.get(
                "metadata",
                {}
            ),
            "raw": bridge_result.get(
                "raw"
            ),
        }


        await event_manager.publish(
            {
                "type": "execution_result_ready",
                "request_id": request_id,
                "provider": provider,
                "result": execution,
            }
        )


        return {
            "project": project_id,
            "task": task,
            "provider": provider,
            "status": "completed",
            "route": route,
            "execution": execution,
            "context": context.get_context(),
        }