import asyncio
import unittest

from tests.request_store_isolation import RequestStoreIsolationMixin

from agent.core.request_state import RequestStateManager
from agent.execution.request_worker import RequestWorker


class FakeEngine:

    async def execute(
        self,
        project_id,
        capability,
        task,
        request_id,
        provider_name=None,
        **_kwargs,
    ):
        await asyncio.sleep(0)
        return {
            "success": True,
            "status": "completed",
            "request_id": request_id,
            "provider": provider_name,
        }


class RequestLifecycleTests(RequestStoreIsolationMixin, unittest.IsolatedAsyncioTestCase):

    async def test_submit_returns_before_execution_completes(self):
        manager = RequestStateManager()
        worker = RequestWorker(FakeEngine())
        request_id = "request-lifecycle-test"

        manager.create(request_id, "chatgpt_web", "test prompt")

        submitted = await worker.submit(
            request_id=request_id,
            project_id="default",
            capability="coding",
            task="test prompt",
            request_manager=manager,
            provider_name="chatgpt_web",
        )

        self.assertTrue(submitted)
        self.assertIn(
            manager.get(request_id)["status"],
            {"queued", "running"},
        )

        await asyncio.sleep(0)
        self.assertIn(
            manager.get(request_id)["status"],
            {"running", "completed"},
        )

        await worker._tasks[request_id]

        self.assertEqual(
            manager.get(request_id)["status"],
            "completed",
        )
        self.assertTrue(
            manager.get(request_id)["response"]["success"]
        )

    async def test_invalid_state_transition_is_rejected(self):
        manager = RequestStateManager()
        request_id = "request-transition-test"

        manager.create(
            request_id,
            "chatgpt_web",
            "test prompt",
        )

        self.assertTrue(
            manager.update_status(request_id, "queued")
        )
        self.assertFalse(
            manager.update_status(request_id, "completed")
        )
        self.assertEqual(
            manager.get(request_id)["status"],
            "queued",
        )

    async def test_created_request_cannot_be_cancelled(self):
        manager = RequestStateManager()
        request_id = "request-created-cancellation-test"

        manager.create(
            request_id,
            "chatgpt_web",
            "test prompt",
        )

        self.assertFalse(manager.cancel(request_id))
        self.assertEqual(
            manager.get(request_id)["status"],
            "created",
        )
        self.assertIsNone(manager.get(request_id)["response"])


if __name__ == "__main__":
    unittest.main()
