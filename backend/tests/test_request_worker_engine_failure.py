import asyncio
import unittest

from agent.execution.request_worker import RequestWorker


class FakeRequestManager:
    TERMINAL_STATUSES = {"completed", "failed", "cancelled"}

    def __init__(self):
        self.states = {}

    def create(self, request_id):
        self.states[request_id] = {"status": "created", "response": None}

    def get(self, request_id):
        return self.states.get(request_id)

    def update_status(self, request_id, status):
        state = self.states.get(request_id)
        if state is None or state["status"] in self.TERMINAL_STATUSES:
            return False
        state["status"] = status
        return True

    def set_response(self, request_id, response):
        state = self.states.get(request_id)
        if state is None or state["status"] in self.TERMINAL_STATUSES:
            return False
        state["response"] = response
        state["status"] = "completed" if response.get("success") else "failed"
        return True

    def cancel(self, request_id, reason="Request cancelled"):
        state = self.states.get(request_id)
        if state is None or state["status"] in self.TERMINAL_STATUSES:
            return False
        state["status"] = "cancelled"
        state["response"] = {"success": False, "status": "cancelled", "reason": reason}
        return True


class FailingEngine:
    def __init__(self):
        self.calls = []

    async def execute(self, project_id, capability, task, request_id, **kwargs):
        self.calls.append(request_id)
        raise RuntimeError("engine failure")


class RequestWorkerEngineFailureTests(unittest.IsolatedAsyncioTestCase):

    async def test_engine_failure_is_terminal_and_not_reexecuted(self):
        engine = FailingEngine()
        worker = RequestWorker(engine, max_concurrent_requests=1, timeout_seconds=1)
        manager = FakeRequestManager()
        request_id = "request-engine-failure"
        manager.create(request_id)

        submitted = await worker.submit(
            request_id=request_id,
            project_id="project",
            capability="coding",
            task="fail",
            request_manager=manager,
        )
        self.assertTrue(submitted)

        while worker.is_running(request_id):
            await asyncio.sleep(0)

        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"],
            {
                "success": False,
                "status": "failed",
                "error": "engine failure",
            },
        )
        self.assertEqual(engine.calls, [request_id])
        self.assertFalse(worker.is_running(request_id))

        submitted_again = await worker.submit(
            request_id=request_id,
            project_id="project",
            capability="coding",
            task="fail",
            request_manager=manager,
        )
        self.assertFalse(submitted_again)
        self.assertEqual(engine.calls, [request_id])


if __name__ == "__main__":
    unittest.main()
