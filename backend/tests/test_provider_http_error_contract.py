import asyncio
import json
import unittest
from unittest.mock import patch

from agent.execution.provider_bridge import ProviderBridge
from agent.providers.http import DynamicHTTPProvider, ProviderHTTPStatusError
from agent.providers.models import ProviderDefinition, ProviderType


class _Response:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload
        self.content = json.dumps(payload).encode("utf-8")

    def json(self):
        return self._payload


class _Client:
    def __init__(self, response):
        self.response = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def post(self, *_args, **_kwargs):
        return self.response


class ProviderHTTPErrorContractTests(unittest.TestCase):
    def _provider(self):
        return DynamicHTTPProvider(ProviderDefinition(
            id="local-test-provider",
            display_name="Local test provider",
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:8765/api/v1/native-inference/gguf/generate",
        ))

    def test_extracts_only_stable_code_from_http_error_envelope(self):
        response = _Response(422, {
            "detail": {
                "code": "INVALID_GGUF_COMPUTER_USE_REQUEST",
                "message": "private path and request content must not escape",
            }
        })
        with (
            patch("agent.providers.http.httpx.AsyncClient", return_value=_Client(response)),
            self.assertRaises(ProviderHTTPStatusError) as raised,
        ):
            asyncio.run(self._provider().send("prompt", "request-safe-code"))

        self.assertEqual(raised.exception.status_code, 422)
        self.assertEqual(raised.exception.error_code, "INVALID_GGUF_COMPUTER_USE_REQUEST")
        self.assertEqual(str(raised.exception), "provider_http_status_error")
        self.assertNotIn("private path", str(raised.exception))

    def test_rejects_untrusted_or_unbounded_error_code(self):
        response = _Response(422, {
            "detail": {"code": "INVALID/Users/private/model.gguf"}
        })
        with (
            patch("agent.providers.http.httpx.AsyncClient", return_value=_Client(response)),
            self.assertRaises(ProviderHTTPStatusError) as raised,
        ):
            asyncio.run(self._provider().send("prompt", "request-no-code"))

        self.assertEqual(raised.exception.status_code, 422)
        self.assertIsNone(raised.exception.error_code)

    def test_ignores_error_envelopes_larger_than_the_diagnostic_limit(self):
        response = _Response(422, {
            "detail": {"code": "INVALID_GGUF_COMPUTER_USE_REQUEST"}
        })
        response.content = b"x" * 4_097
        with (
            patch("agent.providers.http.httpx.AsyncClient", return_value=_Client(response)),
            self.assertRaises(ProviderHTTPStatusError) as raised,
        ):
            asyncio.run(self._provider().send("prompt", "request-large-error"))

        self.assertEqual(raised.exception.status_code, 422)
        self.assertIsNone(raised.exception.error_code)

    def test_bridge_returns_safe_http_status_and_code_instead_of_generic_failure(self):
        class _Provider:
            name = "local-test-provider"

            def status(self):
                return {"connected": True}

            async def send(self, *_args, **_kwargs):
                raise ProviderHTTPStatusError(
                    422, "INVALID_GGUF_COMPUTER_USE_REQUEST"
                )

        with patch(
            "agent.execution.provider_bridge.get_provider", return_value=_Provider()
        ):
            result = asyncio.run(ProviderBridge().execute(
                "local-test-provider", "observation-only request", "request-http-diagnostic"
            ))

        self.assertFalse(result["success"])
        self.assertEqual(
            result["reason"],
            "Provider HTTP error (status=422, code=INVALID_GGUF_COMPUTER_USE_REQUEST)",
        )
        self.assertEqual(result["result"], "")
        self.assertEqual(result["actions"], [])


if __name__ == "__main__":
    unittest.main()
