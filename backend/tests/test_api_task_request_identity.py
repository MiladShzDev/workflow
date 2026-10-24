import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.task import router


class TaskApiRequestIdentityTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app = FastAPI()
        app.include_router(router)
        cls.client = TestClient(app)

    def test_task_must_be_a_non_empty_string(self):
        for task in (None, 123, {}, [], "", "   "):
            with self.subTest(task=task):
                response = self.client.post(
                    "/api/v1/task",
                    json={"task": task},
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["success"], False)
                self.assertEqual(response.json()["status"], "invalid_request")
                self.assertEqual(
                    response.json()["message"],
                    "task must be a non-empty string",
                )

    def test_provider_name_must_be_a_non_empty_string(self):
        for provider_name in (123, {}, [], "", "   "):
            with self.subTest(provider_name=provider_name):
                response = self.client.post(
                    "/api/v1/task",
                    json={"task": "test", "provider_name": provider_name},
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["success"], False)
                self.assertEqual(response.json()["status"], "invalid_request")
                self.assertEqual(
                    response.json()["message"],
                    "provider_name must be a non-empty string",
                )

    def test_provider_names_must_be_a_list(self):
        response = self.client.post(
            "/api/v1/task",
            json={"task": "test", "provider_names": "chatgpt_web"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["success"], False)
        self.assertEqual(response.json()["status"], "invalid_request")

    def test_provider_names_must_be_non_empty_strings(self):
        for provider_names in ([123], [""], ["   "], []):
            with self.subTest(provider_names=provider_names):
                response = self.client.post(
                    "/api/v1/task",
                    json={"task": "test", "provider_names": provider_names},
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["success"], False)
                self.assertEqual(response.json()["status"], "invalid_request")

    def test_provider_name_and_provider_names_cannot_be_combined(self):
        response = self.client.post(
            "/api/v1/task",
            json={
                "task": "test",
                "provider_name": "chatgpt_web",
                "provider_names": ["claude_web"],
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["success"], False)
        self.assertEqual(response.json()["status"], "invalid_request")
        self.assertEqual(
            response.json()["message"],
            "provider_name and provider_names cannot be used together",
        )

    def test_valid_provider_names_reach_runner(self):
        from api.task import runner

        original_run = runner.run

        async def fake_run(
            task,
            provider_name=None,
            provider_names=None,
            _request_id=None,
            conversation_id=None,
        ):
            return {
                "success": True,
                "status": "queued",
                "provider_names": provider_names,
            }

        runner.run = fake_run
        try:
            response = self.client.post(
                "/api/v1/task",
                json={
                    "task": "test",
                    "provider_names": ["chatgpt_web", "claude_web"],
                },
            )
        finally:
            runner.run = original_run

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["success"], True)
        self.assertEqual(
            response.json()["provider_names"],
            ["chatgpt_web", "claude_web"],
        )


if __name__ == "__main__":
    unittest.main()
