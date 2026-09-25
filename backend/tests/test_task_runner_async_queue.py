import asyncio
import unittest
from unittest.mock import AsyncMock

from agent.task_runner import TaskRunner
from agent.core.request_state import RequestStateManager


class TaskRunnerAsyncQueueTests(unittest.IsolatedAsyncioTestCase):
    async def test_queue_returns_before_execution_finishes(self):
        manager = RequestStateManager()
        runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=None,
            context=None,
            request_manager=manager,
        )

        started = asyncio.Event()
        release = asyncio.Event()

        async def slow_run(
            task,
            provider_name=None,
            provider_names=None,
            *,
            request_id=None,
        ):
            started.set()
            await release.wait()
            manager.update_status(request_id, "running")
            manager.set_response(
                request_id,
                {"success": True, "status": "completed"},
            )
            return {
                "success": True,
                "id": request_id,
                "task": task,
                "status": "completed",
                "message": "Task completed successfully",
                "created_at": "now",
                "data": {"success": True, "status": "completed"},
                "actions": [],
            }

        runner.run = slow_run

        queued = await runner.queue("long-running project request")

        self.assertTrue(queued["success"])
        self.assertEqual(queued["status"], "queued")
        self.assertIsInstance(queued["id"], str)
        self.assertEqual(manager.get(queued["id"])["status"], "queued")

        await asyncio.wait_for(started.wait(), timeout=1)
        self.assertEqual(manager.get(queued["id"])["status"], "queued")

        release.set()
        await asyncio.sleep(0)
        self.assertEqual(manager.get(queued["id"])["status"], "completed")

    async def test_queue_rejects_invalid_provider_combination_without_scheduling(self):
        manager = RequestStateManager()
        runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=None,
            context=None,
            request_manager=manager,
        )
        runner.run = AsyncMock()

        result = await runner.queue(
            "request",
            provider_name="openai",
            provider_names=["claude"],
        )

        self.assertFalse(result["success"])
        runner.run.assert_not_awaited()
        self.assertEqual(manager.requests, {})


if __name__ == "__main__":
    unittest.main()
