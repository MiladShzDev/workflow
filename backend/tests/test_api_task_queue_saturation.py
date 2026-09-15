import unittest

from fastapi.testclient import TestClient

from agent.core.request_state import RequestStateManager
from agent.task_runner import TaskRunner
from main import app
from api import task as task_api


class RejectingRequestWorker:
    async def submit(self, **kwargs):
        return False

    def cancel(self, request_id, request_manager):
        return False


class TaskApiQueueSaturationTest(unittest.TestCase):
    def setUp(self):
        self.original_runner = task_api.runner
        self.request_manager = RequestStateManager()
        task_api.runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=RejectingRequestWorker(),
            context=None,
            request_manager=self.request_manager,
        )
        self.client = TestClient(app)

    def tearDown(self):
        task_api.runner = self.original_runner

    def test_queue_saturation_is_exposed_as_failed_task(self):
        response = self.client.post(
            "/api/v1/task",
            json={"task": "queued task"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertFalse(payload.get("success", True))
        self.assertEqual(payload["status"], "failed")
        self.assertEqual(payload["message"], "Task could not be queued")
        self.assertIsNotNone(payload["id"])

        state = self.request_manager.get(payload["id"])
        self.assertIsNotNone(state)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["prompt"], "queued task")
        self.assertEqual(state["response"]["success"], False)
        self.assertEqual(state["response"]["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "Task could not be queued",
        )

    def test_queue_saturation_does_not_report_success(self):
        response = self.client.post(
            "/api/v1/task",
            json={"task": "must not execute"},
        )

        payload = response.json()
        self.assertNotEqual(payload.get("status"), "queued")
        self.assertNotEqual(payload.get("status"), "running")
        self.assertNotEqual(payload.get("success"), True)


if __name__ == "__main__":
    unittest.main()
