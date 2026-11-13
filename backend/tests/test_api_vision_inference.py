import base64
import json
import unittest

import httpx

from agent.inference.api_vision import (
    ApiVisionInferenceError,
    ApiVisionInferenceService,
)


class ApiVisionInferenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_openai_protocol_sends_operation_image_with_exact_allowlisted_model(self):
        requests = []

        async def handler(request):
            requests.append(request)
            return httpx.Response(200, json={
                "choices": [{"message": {"content": "click the Save button"}}],
            })

        service = ApiVisionInferenceService(transport=httpx.MockTransport(handler))
        result = await service.generate(
            protocol="openai_chat_completions",
            model_id="gpt-4o-mini",
            endpoint="https://api.example.test/v1/chat/completions",
            credentials={"Authorization": "Bearer test"},
            prompt="Find the approved target",
            image=b"png-data",
            media_type="image/png",
        )

        self.assertEqual(result["response"], "click the Save button")
        request = requests[0]
        payload = json.loads(request.content)
        image_url = payload["messages"][0]["content"][1]["image_url"]["url"]
        self.assertEqual(image_url, "data:image/png;base64," + base64.b64encode(b"png-data").decode())
        self.assertEqual(payload["model"], "gpt-4o-mini")
        self.assertEqual(request.headers["Authorization"], "Bearer test")

    async def test_anthropic_protocol_uses_its_typed_image_shape(self):
        requests = []

        async def handler(request):
            requests.append(request)
            return httpx.Response(200, json={
                "content": [{"type": "text", "text": "target found"}],
            })

        service = ApiVisionInferenceService(transport=httpx.MockTransport(handler))
        result = await service.generate(
            protocol="anthropic_messages",
            model_id="claude-sonnet-4-20250514",
            endpoint="https://api.example.test/v1/messages",
            credentials={"x-api-key": "test"},
            prompt="Inspect",
            image=b"jpeg-data",
            media_type="image/jpeg",
        )

        payload = json.loads(requests[0].content)
        self.assertEqual(result["response"], "target found")
        self.assertEqual(payload["messages"][0]["content"][1]["source"]["media_type"], "image/jpeg")
        self.assertEqual(requests[0].headers["anthropic-version"], "2023-06-01")

    async def test_gemini_protocol_requires_model_endpoint_binding(self):
        requests = []

        async def handler(request):
            requests.append(request)
            return httpx.Response(200, json={
                "candidates": [{"content": {"parts": [{"text": "target found"}]}}],
            })

        service = ApiVisionInferenceService(transport=httpx.MockTransport(handler))
        result = await service.generate(
            protocol="gemini_generate_content",
            model_id="gemini-2.5-flash",
            endpoint="https://api.example.test/v1beta/models/{model}:generateContent",
            credentials={"x-goog-api-key": "test"},
            prompt="Inspect",
            image=b"png-data",
            media_type="image/png",
        )

        self.assertEqual(result["response"], "target found")
        self.assertTrue(requests[0].url.path.endswith("/models/gemini-2.5-flash:generateContent"))

    async def test_unknown_models_protocols_and_non_https_endpoints_fail_closed(self):
        service = ApiVisionInferenceService()
        common = {
            "credentials": {"Authorization": "Bearer test"},
            "prompt": "Inspect",
            "image": b"png-data",
            "media_type": "image/png",
        }
        for protocol, model, endpoint in (
            ("openai_chat_completions", "unknown-model", "https://api.example.test/v1/chat/completions"),
            ("custom", "gpt-4o", "https://api.example.test/v1/chat/completions"),
            ("openai_chat_completions", "gpt-4o", "http://api.example.test/chat"),
        ):
            with self.subTest(protocol=protocol, model=model, endpoint=endpoint):
                with self.assertRaises(ApiVisionInferenceError):
                    await service.generate(
                        protocol=protocol, model_id=model, endpoint=endpoint, **common,
                    )


if __name__ == "__main__":
    unittest.main()
