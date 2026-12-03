import unittest

from fastapi.testclient import TestClient

from api import task as task_api
from core.agent_container import container
from main import app


class _CapturingRunner:
    def __init__(self):
        self.kwargs = None

    async def run(self, task, **kwargs):
        self.kwargs = kwargs
        return {"success": True, "status": "queued", "id": "request-owner-test"}


class TaskMemoryOwnerAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.original_runner = task_api.runner
        self.runner = _CapturingRunner()
        task_api.runner = self.runner
        self.client = TestClient(app)

    def tearDown(self):
        task_api.runner = self.original_runner

    def test_unscoped_task_is_admitted_without_implicit_project(self):
        response = self.client.post("/api/v1/task", json={"task": "hello"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.assertIsNone(self.runner.kwargs["conversation_id"])
        self.assertIsNone(self.runner.kwargs["project_id"])

    def test_conversation_and_project_ids_are_mutually_exclusive(self):
        response = self.client.post(
            "/api/v1/task",
            json={
                "task": "must reject",
                "conversation_id": "conversation-a",
                "project_id": "project-a",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["error_code"], "conflicting_memory_owner")
        self.assertIsNone(self.runner.kwargs)

    def test_invalid_project_id_is_rejected(self):
        response = self.client.post(
            "/api/v1/task",
            json={"task": "must reject", "project_id": "../escape"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["error_code"], "invalid_project_id")
        self.assertIsNone(self.runner.kwargs)

    def test_missing_project_is_not_admitted(self):
        response = self.client.post(
            "/api/v1/task",
            json={"task": "must reject", "project_id": "coc-missing-project"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "not_found")
        self.assertIsNone(self.runner.kwargs)

    def test_existing_conversation_is_forwarded_as_exact_owner(self):
        conversation = task_api.conversation_store.create("COC owner admission test")
        conversation_id = conversation["conversation_id"]
        try:
            response = self.client.post(
                "/api/v1/task",
                json={"task": "conversation task", "conversation_id": conversation_id},
            )
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json()["success"])
            self.assertEqual(self.runner.kwargs["conversation_id"], conversation_id)
            self.assertIsNone(self.runner.kwargs["project_id"])
        finally:
            task_api.conversation_store.delete(conversation_id)

    def test_existing_project_is_forwarded_as_explicit_owner(self):
        project_id = "coc-owner-admission-test"
        container.project_manager.create_project(project_id, "COC owner admission test")
        try:
            response = self.client.post(
                "/api/v1/task",
                json={"task": "project task", "project_id": project_id},
            )
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json()["success"])
            self.assertEqual(self.runner.kwargs["project_id"], project_id)
            self.assertIsNone(self.runner.kwargs["conversation_id"])
        finally:
            container.project_manager.delete_project(project_id)


if __name__ == "__main__":
    unittest.main()
