import unittest
from unittest.mock import AsyncMock, patch

import httpx

from agent.inference.ollama_inference import OllamaInferenceError, OllamaInferenceService


class OllamaInferenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_generates_prompt_with_installed_model(self):
        request = httpx.Request("POST", "http://127.0.0.1:11434/api/generate")
        response = httpx.Response(
            200, json={"response": "hello", "done": True, "total_duration": 12}, request=request
        )
        client = AsyncMock()
        client.post.return_value = response
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        with patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager):
            result = await OllamaInferenceService().generate(model="llama3.2:latest", prompt="say hello")
        self.assertEqual(result["response"], "hello")
        self.assertTrue(result["generation_enabled"])
        client.post.assert_awaited_once_with(
            "http://127.0.0.1:11434/api/generate",
            json={"model": "llama3.2:latest", "prompt": "say hello", "stream": False},
        )

    async def test_rejects_invalid_prompt_and_model(self):
        service = OllamaInferenceService()
        for model, prompt in (("../escape", "hello"), ("llama3.2", "  "), ("llama3.2", "x\x00y")):
            with self.subTest(model=model, prompt=prompt), self.assertRaises(OllamaInferenceError):
                await service.generate(model=model, prompt=prompt)

    async def test_timeout_is_reported(self):
        client = AsyncMock()
        client.post.side_effect = httpx.ReadTimeout("timed out")
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        with patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager):
            with self.assertRaisesRegex(OllamaInferenceError, "inference_timeout"):
                await OllamaInferenceService().generate(model="llama3.2", prompt="hello")


if __name__ == "__main__":
    unittest.main()
