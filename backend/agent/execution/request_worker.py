from agent.execution.execution_engine import ExecutionEngine


class RequestWorker:

    def __init__(
        self,
        engine: ExecutionEngine,
    ):
        self.engine = engine

    async def process(
        self,
        request_id: str,
        project_id: str,
        capability: str,
        task: str,
        request_manager,
        provider_name: str | None = None,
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
                provider_name=provider_name,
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