import unittest

from fastapi.testclient import TestClient

from agent.core.request_state import RequestStateManager
from agent.task_runner import TaskRunner
from main import app
from api import task as task_api


class LifecycleRequestWorker:
    async def submit(self, **kwargs):
        request_manager = kwargs["request_manager"]
        request_manager.update_status(kwargs["request_id"], "running")
        return True

    def cancel(self, request_id, request_manager):
        return request_manager.cancel(request_id)


class TaskApiRequestIdentityTest(unittest.TestCase):
    def setUp(self):
        self.original_runner = task_api.runner
        self.request_manager = RequestStateManager()
        task_api.runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=LifecycleRequestWorker(),
            context=None,
            request_manager=self.request_manager,
        )
        self.client = TestClient(app)

    def tearDown(self):
        task_api.runner = self.original_runner

    def test_request_id_is_preserved_through_submit_status_and_cancel(self):
        submit = self.client.post(
            "/api/v1/task",
            json={"task": "identity lifecycle"},
        )

        self.assertEqual(submit.status_code, 200)
        submitted = submit.json()
        self.assertTrue(submitted["success"])
        request_id = submitted["id"]
        self.assertTrue(request_id)
        self.assertEqual(submitted["status"], "running")

        status = self.client.get(f"/api/v1/task/{request_id}")
        self.assertEqual(status.status_code, 200)
        status_payload = status.json()
        self.assertTrue(status_payload["success"])
        self.assertEqual(status_payload["request"]["id"], request_id)
        self.assertEqual(status_payload["request"]["status"], "running")

        cancelled = self.client.post(f"/api/v1/task/{request_id}/cancel")
        self.assertEqual(cancelled.status_code, 200)
        cancelled_payload = cancelled.json()
        self.assertTrue(cancelled_payload["success"])
        self.assertEqual(cancelled_payload["request"]["id"], request_id)
        self.assertEqual(cancelled_payload["request"]["status"], "cancelled")

        terminal = self.client.get(f"/api/v1/task/{request_id}")
        terminal_payload = terminal.json()
        self.assertTrue(terminal_payload["success"])
        self.assertEqual(terminal_payload["request"]["id"], request_id)
        self.assertEqual(terminal_payload["request"]["status"], "cancelled")


if __name__ == "__main__":
    unittest.main()
