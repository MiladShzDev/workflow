import asyncio

from agent.execution.provider_bridge import ProviderBridge
from agent.router.ai_router import AIRouter
from agent.context.project_context import ProjectContext
from agent.events.event_manager import event_manager


class ExecutionEngine:

    def __init__(self):
        self.router = AIRouter()
        self.bridge = ProviderBridge()


    async def execute(
        self,
        project_id: str,
        capability: str,
        task: str,
        request_id: str,
    ):

        route = self.router.select_provider(
            capability,
            task,
        )

        provider = route["provider"]

        if provider is None:

            return {
                "project": project_id,
                "task": task,
                "status": "no_provider_available",
                "route": route,
            }


        context = ProjectContext(
            project_id
        )

        context.add_task(
            task
        )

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


        event_queue = event_manager.subscribe(
            request_id
        )


        try:

            result = await self.bridge.execute(
                provider,
                task,
                request_id,
            )


            final_response = None


            while True:

                event = await asyncio.wait_for(
                    event_queue.get(),
                    timeout=120,
                )


                event_type = event.get(
                    "type"
                )


                if event_type != "execution_completed":
                    continue


                if event.get(
                    "request_id"
                ) != request_id:
                    continue


                data = event.get(
                    "data"
                )


                if isinstance(data, dict):

                    final_response = data.get(
                        "response"
                    )


                if final_response is None:

                    final_response = event.get(
                        "result"
                    )


                break


            execution_result = {
                "success": True,
                "provider": provider,
                "result": final_response or "",
            }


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


        except asyncio.TimeoutError:

            execution_result = {
                "success": False,
                "provider": provider,
                "result": "",
                "reason": "timeout_waiting_for_chatgpt_response",
            }


            await event_manager.publish(
                {
                    "type": "execution_timeout",
                    "request_id": request_id,
                    "provider": provider,
                    "result": execution_result,
                }
            )


            return {
                "project": project_id,
                "task": task,
                "provider": provider,
                "status": "timeout",
                "route": route,
                "execution": execution_result,
                "context": context.get_context(),
            }


        finally:

            event_manager.unsubscribe(
                request_id,
                event_queue,
            )