import unittest
from unittest.mock import AsyncMock, patch

import httpx

from agent.inference.ollama_discovery import (
    OllamaDiscoveryError,
    OllamaDiscoveryService,
    validate_ollama_base_url,
)
from agent.inference.model_sources import ModelSourceValidationError


class OllamaBaseUrlTests(unittest.TestCase):
    def test_accepts_loopback_only(self):
        self.assertEqual(validate_ollama_base_url("http://127.0.0.1:11434"), "http://127.0.0.1:11434")
        self.assertEqual(validate_ollama_base_url("http://localhost:11434/"), "http://localhost:11434")
        self.assertEqual(validate_ollama_base_url("http://[::1]:11434"), "http://[::1]:11434")

    def test_rejects_non_loopback_and_url_injection(self):
        for value in (
            "http://example.com:11434",
            "http://127.0.0.1:11434/path",
            "http://user:pass@127.0.0.1:11434",
            "http://127.0.0.1:11434?next=x",
            "http://127.0.0.1:99999",
        ):
            with self.subTest(value=value), self.assertRaises(ModelSourceValidationError):
                validate_ollama_base_url(value)


class OllamaDiscoveryTests(unittest.IsolatedAsyncioTestCase):
    async def _client_response(self, payload, status=200):
        response = httpx.Response(status, json=payload, request=httpx.Request("GET", "http://127.0.0.1:11434/api/tags"))
        client = AsyncMock()
        client.get.return_value = response
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        return client, manager

    async def test_lists_existing_models_as_user_supplied_without_download(self):
        client, manager = await self._client_response({
            "models": [{
                "name": "llama3.2:latest",
                "size": 123,
                "digest": "sha256:abc",
                "details": {"family": "llama", "parameter_size": "3B"},
            }]
        })
        with patch("agent.inference.ollama_discovery.httpx.AsyncClient", return_value=manager):
            models = await OllamaDiscoveryService().list_models()
        self.assertEqual(models[0]["model_id"], "llama3.2:latest")
        self.assertEqual(models[0]["trust_tier"], "user_supplied")
        self.assertFalse(models[0]["download_started"])
        self.assertFalse(models[0]["generation_enabled"])
        client.get.assert_awaited_once_with("http://127.0.0.1:11434/api/tags")

    async def test_rejects_invalid_response_and_model_identifier(self):
        for payload in ({"wrong": []}, {"models": [{"name": "../escape"}]}):
            _, manager = await self._client_response(payload)
            with patch("agent.inference.ollama_discovery.httpx.AsyncClient", return_value=manager):
                with self.assertRaises(OllamaDiscoveryError):
                    await OllamaDiscoveryService().list_models()

    async def test_http_error_fails_closed(self):
        _, manager = await self._client_response({"error": "offline"}, status=503)
        with patch("agent.inference.ollama_discovery.httpx.AsyncClient", return_value=manager):
            with self.assertRaises(OllamaDiscoveryError):
                await OllamaDiscoveryService().list_models()


if __name__ == "__main__":
    unittest.main()
