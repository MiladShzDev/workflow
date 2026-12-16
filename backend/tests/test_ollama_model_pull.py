import unittest
from unittest.mock import AsyncMock, patch

from agent.inference.ollama_model_pull import OllamaModelPullError, OllamaModelPullService


class OllamaModelPullTests(unittest.IsolatedAsyncioTestCase):
    async def test_requires_explicit_consent(self):
        service = OllamaModelPullService()
        with self.assertRaisesRegex(OllamaModelPullError, "explicit_download_consent_required"):
            await service.pull(model="qwen2.5:0.5b", consent_granted=False)

    async def test_rejects_invalid_model_identifier(self):
        service = OllamaModelPullService()
        with self.assertRaisesRegex(OllamaModelPullError, "invalid_model_identifier"):
            await service.pull(model="../outside", consent_granted=True)

    async def test_sends_pull_to_loopback_ollama_and_returns_success(self):
        response = type("Response", (), {
            "raise_for_status": lambda self: None,
            "json": lambda self: {"status": "success"},
        })()
        class Client:
            def __init__(self, *args, **kwargs):
                self.post = AsyncMock(return_value=response)

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        client = Client()
        service = OllamaModelPullService(timeout_seconds=30)
        with patch("agent.inference.ollama_model_pull.httpx.AsyncClient", return_value=client):
            result = await service.pull(model="qwen2.5:0.5b", consent_granted=True)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["model_id"], "qwen2.5:0.5b")
        client.post.assert_awaited_once_with(
            "http://127.0.0.1:11434/api/pull",
            json={"model": "qwen2.5:0.5b", "stream": False},
        )


if __name__ == "__main__":
    unittest.main()
