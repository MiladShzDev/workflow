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
