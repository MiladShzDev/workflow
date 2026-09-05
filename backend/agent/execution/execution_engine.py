from agent.actions.executor import ActionExecutor
from agent.context.project_context import ProjectContext
from agent.events.event_manager import event_manager
from agent.execution.provider_bridge import ProviderBridge
from agent.router.ai_router import AIRouter


class ExecutionEngine:

    def __init__(
        self,
        action_executor: ActionExecutor,
    ):
        self.router = AIRouter()
        self.bridge = ProviderBridge()
        self.action_executor = action_executor

    async def execute(
        self,
        project_id: str,
        capability: str,
        task: str,
        request_id: str,
        provider_name: str | None = None,
    ) -> dict:

        if provider_name:
            provider = provider_name
            route = {
                "provider": provider,
                "capability": capability,
                "task": task,
            }
        else:
            route = self.router.select_provider(
                capability,
                task,
            )
            provider = route.get("provider")

        if provider is None:
            return {
                "project": project_id,
                "task": task,
                "status": "no_provider_available",
                "route": route,
            }

        context = ProjectContext(project_id)

        context.add_task(task)

        context.add_provider_event(
            provider,
            f"execution started: {task}",
        )

        await event_manager.publish(
            {
                "type": "execution_started",
                "request_id": request_id,
                "provider": provider,
                "task": task,
            }
        )

        try:
            bridge_result = await self.bridge.execute(
                provider,
                task,
                request_id,
            )

            if not bridge_result.get("success", False):
                execution_result = {
                    "success": False,
                    "provider": provider,
                    "result": bridge_result.get("result", ""),
                    "reason": bridge_result.get(
                        "reason",
                        "Provider execution failed",
                    ),
                    "actions": [],
                }

                await event_manager.publish(
                    {
                        "type": "execution_failed",
                        "request_id": request_id,
                        "provider": provider,
                        "result": execution_result,
                    }
                )

                return {
                    "project": project_id,
                    "task": task,
                    "provider": provider,
                    "status": "failed",
                    "route": route,
                    "execution": execution_result,
                    "context": context.get_context(),
                }

            action_results = []

            for action_data in bridge_result.get(
                "actions",
                [],
            ):
                if not isinstance(action_data, dict):
                    continue

                action_name = action_data.get("name")

                if not isinstance(action_name, str):
                    continue

                parameters = action_data.get(
                    "parameters",
                    {},
                )

                if not isinstance(parameters, dict):
                    parameters = {}

                from agent.actions.models import ActionRequest

                action_request = ActionRequest(
                    name=action_name,
                    parameters=parameters,
                )

                action_result = self.action_executor.execute(
                    action_request
                )

                action_results.append(
                    {
                        "name": action_request.name,
                        "success": action_result.success,
                        "message": action_result.message,
                        "data": action_result.data,
                    }
                )

                if not action_result.success:
                    execution_result = {
                        "success": False,
                        "provider": provider,
                        "result": bridge_result.get(
                            "result",
                            "",
                        ),
                        "reason": action_result.message,
                        "actions": action_results,
                        "metadata": bridge_result.get(
                            "metadata",
                            {},
                        ),
                        "raw": bridge_result.get("raw"),
                    }

                    await event_manager.publish(
                        {
                            "type": "execution_failed",
                            "request_id": request_id,
                            "provider": provider,
                            "result": execution_result,
                        }
                    )

                    return {
                        "project": project_id,
                        "task": task,
                        "provider": provider,
                        "status": "failed",
                        "route": route,
                        "execution": execution_result,
                        "context": context.get_context(),
                    }

            execution_result = {
                "success": True,
                "provider": provider,
                "result": bridge_result.get(
                    "result",
                    "",
                ),
                "actions": action_results,
                "metadata": bridge_result.get(
                    "metadata",
                    {},
                ),
                "raw": bridge_result.get("raw"),
            }

            context.add_provider_event(
                provider,
                f"execution completed: {task}",
            )

            await event_manager.publish(
                {
                    "type": "execution_result_ready",
                    "request_id": request_id,
                    "provider": provider,
                    "result": execution_result,
                }
            )

            return {
                "project": project_id,
                "task": task,
                "provider": provider,
                "status": "completed",
                "route": route,
                "execution": execution_result,
                "context": context.get_context(),
            }

        except Exception as exc:
            execution_result = {
                "success": False,
                "provider": provider,
                "result": "",
                "reason": str(exc),
                "actions": [],
            }

            await event_manager.publish(
                {
                    "type": "execution_failed",
                    "request_id": request_id,
                    "provider": provider,
                    "result": execution_result,
                }
            )

            return {
                "project": project_id,
                "task": task,
                "provider": provider,
                "status": "failed",
                "route": route,
                "execution": execution_result,
                "context": context.get_context(),
            }