import base64
import json
import unittest

import httpx

from agent.inference.api_vision import (
    ApiVisionInferenceError,
    ApiVisionInferenceService,
)


class ApiVisionInferenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_protocol_adapter_accepts_non_allowlisted_model_identifiers(self):
        requests = []

        async def handler(request):
            requests.append(request)
            return httpx.Response(200, json={
                "content": [{"type": "text", "text": "ready"}],
            })

        service = ApiVisionInferenceService(transport=httpx.MockTransport(handler))
        result = await service.generate_text(
            protocol="anthropic_messages",
            model_id="tenant-managed-vision-model",
            endpoint="https://api.example.test/v1/messages",
            credentials={"x-api-key": "test-key"},
            prompt="Describe the visible application.",
        )

        self.assertEqual(result["model_id"], "tenant-managed-vision-model")
        self.assertEqual(
            json.loads(requests[0].content)["model"],
            "tenant-managed-vision-model",
        )

    async def test_text_generation_uses_typed_protocol_without_sending_image_data(self):
        requests = []

        async def handler(request):
            requests.append(request)
            if request.url.path.endswith("messages"):
                return httpx.Response(200, json={
                    "content": [{"type": "text", "text": "operation proposal"}],
                })
            if ":generateContent" in request.url.path:
                return httpx.Response(200, json={
                    "candidates": [{"content": {"parts": [{"text": "operation proposal"}]}}],
                })
            return httpx.Response(200, json={
                "choices": [{"message": {"content": "operation proposal"}}],
            })

        cases = (
            (
                "openai_chat_completions", "gpt-4o-mini",
                "https://api.example.test/v1/chat/completions",
                {"Authorization": "Bearer test"},
            ),
            (
                "anthropic_messages", "claude-sonnet-4-20250514",
                "https://api.example.test/v1/messages",
                {"x-api-key": "test"},
            ),
            (
                "gemini_generate_content", "gemini-2.5-flash",
                "https://api.example.test/v1beta/models/{model}:generateContent",
                {"x-goog-api-key": "test"},
            ),
        )
        for protocol, model_id, endpoint, credentials in cases:
            with self.subTest(protocol=protocol):
                result = await ApiVisionInferenceService(
                    transport=httpx.MockTransport(handler),
                ).generate_text(
                    protocol=protocol,
                    model_id=model_id,
                    endpoint=endpoint,
                    credentials=credentials,
                    prompt="Return a bounded Operation proposal.",
                )
                self.assertEqual(result["response"], "operation proposal")

        for request in requests:
            payload = json.loads(request.content)
            self.assertNotIn("image", json.dumps(payload).lower())
            self.assertNotIn("inline_data", json.dumps(payload))
            self.assertNotIn("image_url", json.dumps(payload))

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
            with (
                self.subTest(protocol=protocol, model=model, endpoint=endpoint),
                self.assertRaises(ApiVisionInferenceError),
            ):
                await service.generate(
                    protocol=protocol, model_id=model, endpoint=endpoint, **common,
                )


    async def test_oversized_provider_response_is_rejected_while_streaming(self):
        async def handler(request):
            return httpx.Response(200, content=b"x" * (8 * 1024 * 1024 + 1))

        service = ApiVisionInferenceService(transport=httpx.MockTransport(handler))
        with self.assertRaisesRegex(
            ApiVisionInferenceError, "api_vision_response_too_large"
        ):
            await service.generate_text(
                protocol="openai_chat_completions",
                model_id="gpt-4o-mini",
                endpoint="https://api.example.test/v1/chat/completions",
                credentials={"Authorization": "Bearer test"},
                prompt="Return a short response.",
            )


if __name__ == "__main__":
    unittest.main()
