import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from agent.core.request_state import RequestStateManager
from main import app
from api import providers as providers_api


class RejectingRequestWorker:
    def __init__(self):
        self.submissions = []

    async def submit(self, **kwargs):
        self.submissions.append(kwargs)
        return False

    def cancel(self, request_id, request_manager):
        return False


class ProviderApiQueueSaturationTest(unittest.TestCase):
    def setUp(self):
        self.original_request_manager = providers_api.request_manager
        self.original_request_worker = providers_api.request_worker
        self.request_manager = RequestStateManager()
        providers_api.request_manager = self.request_manager
        self.request_worker = RejectingRequestWorker()
        providers_api.request_worker = self.request_worker
        self.admission_patch = patch.object(
            providers_api.container,
            "application_intent_integration",
            SimpleNamespace(
                evaluate_async=AsyncMock(
                    return_value=SimpleNamespace(
                        handled=False,
                        decision=None,
                        provider_plan=None,
                        plan=None,
                        execution_intent=None,
                        resolved_intent=None,
                        kind="TASK",
                    )
                )
            ),
        )
        self.admission_patch.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.admission_patch.stop()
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
        self.assertEqual(
            state["memory_owner_scope"],
            {"kind": "ephemeral", "owner_id": None},
        )
        self.assertIsNone(self.request_worker.submissions[0]["project_id"])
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
