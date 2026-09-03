import asyncio

from agent.execution.execution_engine import ExecutionEngine


class RequestWorker:

    def __init__(
        self,
    ):
        self.engine = ExecutionEngine()


    async def process(
        self,
        request_id: str,
        project_id: str,
        capability: str,
        task: str,
        request_manager,
    ):

        request_manager.update_status(
            request_id,
            "running",
        )


        try:

            result = await self.engine.execute(
                project_id,
                capability,
                task,
                request_id,
            )


            request_manager.set_response(
                request_id,
                result,
            )


            return result


        except Exception as exc:

            request_manager.set_response(
                request_id,
                {
                    "success": False,
                    "error": str(exc),
                },
            )

            return {
                "success": False,
                "error": str(exc),
            }
