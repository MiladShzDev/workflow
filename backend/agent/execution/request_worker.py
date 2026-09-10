import asyncio
from collections.abc import Coroutine
from typing import Any

from agent.execution.execution_engine import ExecutionEngine


class RequestWorker:

    def __init__(self, engine: ExecutionEngine):
        self.engine = engine
        self._tasks: dict[str, asyncio.Task] = {}

    async def process(
        self,
        request_id: str,
        project_id: str,
        capability: str,
        task: str,
        request_manager,
        provider_name: str | None = None,
    ):
        request_manager.update_status(request_id, "running")

        try:
            result = await self.engine.execute(
                project_id,
                capability,
                task,
                request_id,
                provider_name=provider_name,
            )
            request_manager.set_response(request_id, result)
            return result
        except Exception as exc:
            result = {
                "success": False,
                "error": str(exc),
            }
            request_manager.set_response(request_id, result)
            return result

    async def submit(
        self,
        request_id: str,
        project_id: str,
        capability: str,
        task: str,
        request_manager,
        provider_name: str | None = None,
    ) -> bool:
        existing = self._tasks.get(request_id)
        if existing is not None and not existing.done():
            return False

        request_manager.update_status(request_id, "queued")

        task_handle = asyncio.create_task(
            self.process(
                request_id=request_id,
                project_id=project_id,
                capability=capability,
                task=task,
                request_manager=request_manager,
                provider_name=provider_name,
            )
        )
        self._tasks[request_id] = task_handle
        task_handle.add_done_callback(
            lambda completed: self._cleanup_task(request_id, completed)
        )
        return True

    def _cleanup_task(self, request_id: str, task: asyncio.Task):
        current = self._tasks.get(request_id)
        if current is task:
            self._tasks.pop(request_id, None)

        if not task.cancelled():
            task.exception()

    def is_running(self, request_id: str) -> bool:
        task = self._tasks.get(request_id)
        return task is not None and not task.done()
