import asyncio
import unittest
from unittest.mock import patch

from agent.execution.request_worker import RequestWorker


class FakeRequestManager:
    TERMINAL_STATUSES = {"completed", "failed", "cancelled"}

    def __init__(self):
        self.states = {}

    def create(self, request_id):
        self.states[request_id] = {
            "status": "created",
            "response": None,
        }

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
        state["status"] = response.get("status", "failed")
        return True


class RequestWorkerTaskCreationFailureTests(unittest.IsolatedAsyncioTestCase):

    async def test_task_creation_failure_does_not_leave_request_queued(self):
        manager = FakeRequestManager()
        manager.create("request-task-create-failure")
        worker = RequestWorker(object())

        def fail_create_task(coroutine):
            coroutine.close()
            raise RuntimeError("event loop is unavailable")

        with patch(
            "agent.execution.request_worker.asyncio.create_task",
            side_effect=fail_create_task,
        ):
            submitted = await worker.submit(
                request_id="request-task-create-failure",
                project_id="project",
                capability="coding",
                task="test",
                request_manager=manager,
            )

        self.assertFalse(submitted)
        self.assertEqual(
            manager.get("request-task-create-failure")["status"],
            "failed",
        )
        self.assertEqual(
            manager.get("request-task-create-failure")["response"],
            {
                "success": False,
                "status": "failed",
                "reason": "Request execution task could not be created: event loop is unavailable",
            },
        )
        self.assertFalse(worker.is_running("request-task-create-failure"))
        self.assertEqual(worker._tasks, {})


if __name__ == "__main__":
    unittest.main()
