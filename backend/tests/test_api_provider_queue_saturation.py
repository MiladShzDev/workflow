import unittest

from fastapi.testclient import TestClient

from agent.core.request_state import RequestStateManager
from agent.task_runner import TaskRunner
from main import app
from api import providers as providers_api


class RejectingRequestWorker:
    async def submit(self, **kwargs):
        return False

    def cancel(self, request_id, request_manager):
        return False


class ProviderApiQueueSaturationTest(unittest.TestCase):
    def setUp(self):
        self.original_request_manager = providers_api.request_manager
        self.original_request_worker = providers_api.request_worker
        self.request_manager = RequestStateManager()
        providers_api.request_manager = self.request_manager
        providers_api.request_worker = RejectingRequestWorker()
        self.client = TestClient(app)

    def tearDown(self):
        providers_api.request_manager = self.original_request_manager
        providers_api.request_worker = self.original_request_worker

    def test_submission_failure_is_persisted_as_terminal_response(self):
        response = self.client.post(
            "/api/v1/providers/chatgpt_web/send",
            json={"prompt": "queued provider task"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertFalse(payload["success"])
        self.assertEqual(payload["status"], "failed")
        self.assertEqual(payload["reason"], "Request could not be queued")
        self.assertIsNotNone(payload["request_id"])

        state = self.request_manager.get(payload["request_id"])
        self.assertIsNotNone(state)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["response"]["success"], False)
        self.assertEqual(state["response"]["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "Request could not be queued",
        )

    def test_submission_failure_is_visible_through_status_endpoint(self):
        response = self.client.post(
            "/api/v1/providers/chatgpt_web/send",
            json={"prompt": "must not execute"},
        )
        request_id = response.json()["request_id"]

        status_response = self.client.get(
            f"/api/v1/providers/request/{request_id}"
        )

        self.assertEqual(status_response.status_code, 200)
        payload = status_response.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["request"]["status"], "failed")
        self.assertEqual(
            payload["request"]["response"]["reason"],
            "Request could not be queued",
        )


if __name__ == "__main__":
    unittest.main()
