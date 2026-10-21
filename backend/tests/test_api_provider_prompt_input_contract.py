import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.providers import request_manager, request_worker, router


class ProviderApiPromptInputContractTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app = FastAPI()
        app.include_router(router)
        cls.client = TestClient(app)

    def test_response_boundary_diagnostics_understands_valid_semantic_frame(self):
        import hashlib
        import json

        from api.providers import _response_boundary_diagnostics

        request_id = "semantic-diagnostics-test"
        token = hashlib.sha256(request_id.encode("utf-8")).hexdigest()[:20]
        payload = {
            "intent_class": "TASK",
            "operations": [{"kind": "create_file", "parameters": {"path": "x.txt"}}],
        }
        response = (
            f"MYAGENT_SEMANTIC_BEGIN_{token}\\n"
            f"{json.dumps(payload)}\\n"
            f"MYAGENT_SEMANTIC_END_{token}"
        )

        diagnostics = _response_boundary_diagnostics(
            {"success": True, "response": response},
            request_id,
        )

        self.assertFalse(diagnostics["json_parseable"])
        self.assertTrue(diagnostics["semantic_frame_valid"])
        self.assertTrue(diagnostics["semantic_json_parseable"])
        self.assertTrue(diagnostics["semantic_has_intent_class"])
        self.assertTrue(diagnostics["semantic_has_operations"])

    def test_response_boundary_diagnostics_rejects_wrong_request_frame(self):
        import hashlib
        import json

        from api.providers import _response_boundary_diagnostics

        token = hashlib.sha256(b"another-request").hexdigest()[:20]
        response = (
            f"MYAGENT_SEMANTIC_BEGIN_{token}\\n"
            f"{json.dumps({'intent_class': 'TASK', 'operations': []})}\\n"
            f"MYAGENT_SEMANTIC_END_{token}"
        )

        diagnostics = _response_boundary_diagnostics(
            {"success": True, "response": response},
            "expected-request",
        )

        self.assertFalse(diagnostics["semantic_frame_valid"])
        self.assertFalse(diagnostics["semantic_json_parseable"])

    def test_prompt_must_be_a_non_empty_string(self):
        for prompt in (None, 123, {}, [], "", "   "):
            with self.subTest(prompt=prompt):
                response = self.client.post(
                    "/api/v1/providers/chatgpt_web/send",
                    json={"prompt": prompt},
                )

                self.assertEqual(response.status_code, 422)

    def test_blank_prompt_is_rejected_before_request_creation(self):
        calls = []
        original_create = request_manager.create
        original_submit = request_worker.submit

        async def fail_if_submitted(*args, **kwargs):
            calls.append("submit")
            raise AssertionError("invalid prompt reached request worker")

        def record_create(*args, **kwargs):
            calls.append("create")
            raise AssertionError("invalid prompt reached request manager")

        request_manager.create = record_create
        request_worker.submit = fail_if_submitted
        try:
            response = self.client.post(
                "/api/v1/providers/chatgpt_web/send",
                json={"prompt": "   "},
            )
        finally:
            request_manager.create = original_create
            request_worker.submit = original_submit

        self.assertEqual(response.status_code, 422)
        self.assertEqual(calls, [])

    def test_valid_prompt_is_accepted_by_request_model(self):
        from api.providers import PromptRequest

        request = PromptRequest(prompt="  test prompt  ")
        self.assertEqual(request.prompt, "  test prompt  ")


if __name__ == "__main__":
    unittest.main()
