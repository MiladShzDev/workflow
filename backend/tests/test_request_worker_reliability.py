import asyncio
import unittest

from tests.request_store_isolation import RequestStoreIsolationMixin

from agent.core.request_state import RequestStateManager
from agent.execution.request_worker import RequestWorker


class BlockingEngine:

    def __init__(self):
        self.started = asyncio.Event()
        self.calls = []
        self.cancel_calls = []
        self.cancelled = False

    async def cancel(self, request_id):
        self.cancel_calls.append(request_id)
        return True

    async def execute(
        self,
        project_id,
        capability,
        task,
        request_id,
        provider_name=None,
        provider_names=None,
        **_kwargs,
    ):
        self.calls.append(request_id)
        self.started.set()
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            self.cancelled = True
            raise


class ImmediateEngine:

    def __init__(self):
        self.calls = []
        self.cancel_calls = []

    async def cancel(self, request_id):
        self.cancel_calls.append(request_id)
        return True

    async def execute(
        self,
        project_id,
        capability,
        task,
        request_id,
        provider_name=None,
        provider_names=None,
        **_kwargs,
    ):
        self.calls.append(request_id)
        await asyncio.sleep(0)
        return {
            "success": True,
            "status": "completed",
            "request_id": request_id,
            "provider": provider_name,
            "providers": provider_names,
        }


class RequestWorkerReliabilityTests(RequestStoreIsolationMixin, unittest.IsolatedAsyncioTestCase):

    @staticmethod
    def _create(manager, request_id):
        manager.create(request_id, "auto", "test prompt")

    async def test_duplicate_submit_for_active_request_is_rejected(self):
        manager = RequestStateManager()
        engine = BlockingEngine()
        worker = RequestWorker(engine)
        request_id = "duplicate-submit"
        self._create(manager, request_id)

        self.assertTrue(
            await worker.submit(
                request_id,
                "default",
                "coding",
                "first",
                manager,
            )
        )
        task = worker._tasks[request_id]
        await engine.started.wait()

        self.assertFalse(
            await worker.submit(
                request_id,
                "default",
                "coding",
                "duplicate",
                manager,
            )
        )
        self.assertEqual(engine.calls, [request_id])

        self.assertTrue(worker.cancel(request_id, manager))
        with self.assertRaises(asyncio.CancelledError):
            await task
        await asyncio.sleep(0)

        self.assertEqual(engine.cancel_calls, [request_id])
        self.assertTrue(engine.cancelled)
        self.assertEqual(manager.get(request_id)["status"], "cancelled")

    async def test_cancel_is_idempotent_for_terminal_request(self):
        manager = RequestStateManager()
        engine = BlockingEngine()
        worker = RequestWorker(engine)
        request_id = "cancel-idempotent"
        self._create(manager, request_id)

        self.assertTrue(
            await worker.submit(
                request_id,
                "default",
                "coding",
                "cancel me",
                manager,
            )
        )
        task = worker._tasks[request_id]
        await engine.started.wait()

        self.assertTrue(worker.cancel(request_id, manager))
        self.assertFalse(worker.cancel(request_id, manager))
        with self.assertRaises(asyncio.CancelledError):
            await task
        await asyncio.sleep(0)

        self.assertEqual(engine.cancel_calls, [request_id])
        self.assertEqual(manager.get(request_id)["status"], "cancelled")

    async def test_cancel_before_worker_starts_never_enters_execution(self):
        manager = RequestStateManager()
        engine = ImmediateEngine()
        worker = RequestWorker(engine)
        request_id = "cancel-before-start"
        self._create(manager, request_id)

        self.assertTrue(
            await worker.submit(
                request_id,
                "default",
                "coding",
                "cancel immediately",
                manager,
            )
        )
        task = worker._tasks[request_id]
        self.assertTrue(worker.cancel(request_id, manager))

        with self.assertRaises(asyncio.CancelledError):
            await task
        await asyncio.sleep(0)

        self.assertEqual(engine.calls, [])
        self.assertEqual(engine.cancel_calls, [request_id])
        self.assertEqual(manager.get(request_id)["status"], "cancelled")

    async def test_cancel_after_timeout_is_terminal_and_not_repeated(self):
        manager = RequestStateManager()
        engine = BlockingEngine()
        worker = RequestWorker(engine, timeout_seconds=0.01)
        request_id = "cancel-after-timeout"
        self._create(manager, request_id)

        self.assertTrue(
            await worker.submit(
                request_id,
                "default",
                "coding",
                "timeout",
                manager,
            )
        )
        task = worker._tasks[request_id]
        result = await task
        await asyncio.sleep(0)

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(engine.cancel_calls, [request_id])
        self.assertTrue(engine.cancelled)
        self.assertFalse(worker.cancel(request_id, manager))
        self.assertEqual(engine.cancel_calls, [request_id])
        self.assertEqual(manager.get(request_id)["status"], "failed")


if __name__ == "__main__":
    unittest.main()
