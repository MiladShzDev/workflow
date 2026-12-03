import base64
import unittest
from unittest.mock import AsyncMock, Mock, patch

import httpx

from agent.inference.ollama_inference import (
    OllamaInferenceError,
    OllamaInferenceService,
)



def _stream_manager(response=None, *, error=None):
    manager = AsyncMock()
    manager.__aenter__.return_value = response
    manager.__aenter__.side_effect = error
    manager.__aexit__.return_value = False
    return manager


class OllamaInferenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_generates_prompt_with_installed_model(self):
        request = httpx.Request("POST", "http://127.0.0.1:11434/api/generate")
        response = httpx.Response(
            200, json={"response": "hello", "done": True, "total_duration": 12}, request=request
        )
        client = AsyncMock()
        client.stream = Mock(return_value=_stream_manager(response))
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        with patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager):
            result = await OllamaInferenceService().generate(model="llama3.2:latest", prompt="say hello")
        self.assertEqual(result["response"], "hello")
        self.assertTrue(result["generation_enabled"])
        client.stream.assert_called_once_with(
            "POST",
            "http://127.0.0.1:11434/api/generate",
            json={"model": "llama3.2:latest", "prompt": "say hello", "stream": False},
        )

    async def test_rejects_invalid_prompt_and_model(self):
        service = OllamaInferenceService()
        for model, prompt in (("../escape", "hello"), ("llama3.2", "  "), ("llama3.2", "x\x00y")):
            with self.subTest(model=model, prompt=prompt), self.assertRaises(OllamaInferenceError):
                await service.generate(model=model, prompt=prompt)

    async def test_generation_options_are_bounded_and_forwarded(self):
        request = httpx.Request("POST", "http://127.0.0.1:11434/api/generate")
        response = httpx.Response(200, json={"response": "ok"}, request=request)
        client = AsyncMock()
        client.stream = Mock(return_value=_stream_manager(response))
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        with patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager):
            await OllamaInferenceService().generate(
                model="llama3.2:latest",
                prompt="say hello",
                options={"num_predict": 64, "num_ctx": 2048},
            )
        self.assertEqual(
            client.stream.call_args.kwargs["json"]["options"],
            {"num_predict": 64, "num_ctx": 2048},
        )

    async def test_generation_options_reject_unknown_or_out_of_range_values(self):
        service = OllamaInferenceService()
        for options in (
            {"num_predict": 0},
            {"num_predict": 8193},
            {"num_ctx": 127},
            {"num_ctx": 131073},
            {"temperature": 0},
            {"num_predict": True},
        ):
            with self.subTest(options=options), self.assertRaisesRegex(
                OllamaInferenceError, "invalid_generation_options"
            ):
                await service.generate(
                    model="llama3.2:latest",
                    prompt="say hello",
                    options=options,
                )

    async def test_oversized_capability_probe_is_rejected_before_image_dispatch(self):
        request = httpx.Request("POST", "http://127.0.0.1:11434/api/show")
        response = httpx.Response(
            200,
            content=b"x" * (8 * 1024 * 1024 + 1),
            request=request,
        )
        client = AsyncMock()
        client.stream = Mock(return_value=_stream_manager(response))
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        authorize = Mock()

        with (
            patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager),
            self.assertRaisesRegex(OllamaInferenceError, "response_too_large"),
        ):
            await OllamaInferenceService().generate(
                model="llava:latest",
                prompt="Describe the screen",
                image=b"image",
                before_image_send=authorize,
            )

        authorize.assert_not_called()
        client.stream.assert_called_once_with(
            "POST", "http://127.0.0.1:11434/api/show", json={"model": "llava:latest"}
        )


    async def test_oversized_response_is_rejected(self):
        request = httpx.Request("POST", "http://127.0.0.1:11434/api/generate")
        response = httpx.Response(
            200,
            content=b"x" * (8 * 1024 * 1024 + 1),
            request=request,
        )
        client = AsyncMock()
        client.stream = Mock(return_value=_stream_manager(response))
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        with (
            patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager),
            self.assertRaisesRegex(OllamaInferenceError, "response_too_large"),
        ):
            await OllamaInferenceService().generate(
                model="llama3.2:latest",
                prompt="say hello",
            )

    async def test_timeout_is_reported(self):
        client = AsyncMock()
        client.stream = Mock(return_value=_stream_manager(error=httpx.ReadTimeout("timed out")))
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        with (
            patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager),
            self.assertRaisesRegex(OllamaInferenceError, "inference_timeout"),
        ):
            await OllamaInferenceService().generate(model="llama3.2", prompt="hello")

    async def test_sends_image_only_to_a_model_with_vision_capability(self):
        image = b"bounded png bytes"
        capability_request = httpx.Request("POST", "http://127.0.0.1:11434/api/show")
        generation_request = httpx.Request("POST", "http://127.0.0.1:11434/api/generate")
        client = AsyncMock()
        client.stream = Mock(side_effect=[
            _stream_manager(httpx.Response(200, json={"capabilities": ["completion", "vision"]}, request=capability_request)),
            _stream_manager(httpx.Response(200, json={"response": "button"}, request=generation_request)),
        ])
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False

        with patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager):
            result = await OllamaInferenceService().generate(
                model="llava:latest", prompt="Describe the screen", image=image,
                before_image_send=Mock(),
            )

        self.assertEqual(result["response"], "button")
        self.assertEqual(client.stream.call_count, 2)
        self.assertEqual(
            client.stream.call_args_list[1].kwargs["json"]["images"],
            [base64.b64encode(image).decode("ascii")],
        )


    async def test_image_requires_a_pre_dispatch_authorization_callback(self):
        capability_request = httpx.Request("POST", "http://127.0.0.1:11434/api/show")
        client = AsyncMock()
        client.stream = Mock(return_value=_stream_manager(
            httpx.Response(200, json={"capabilities": ["completion", "vision"]}, request=capability_request)
        ))
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        with (
            patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager),
            self.assertRaisesRegex(
                OllamaInferenceError, "image_dispatch_authorization_required"
            ),
        ):
            await OllamaInferenceService().generate(
                model="llava:latest", prompt="Describe the screen", image=b"image"
            )
        client.stream.assert_called_once()

    async def test_failed_pre_dispatch_revalidation_prevents_image_post(self):
        image = b"bounded png bytes"
        capability_request = httpx.Request("POST", "http://127.0.0.1:11434/api/show")
        client = AsyncMock()
        client.stream = Mock(return_value=_stream_manager(httpx.Response(
            200, json={"capabilities": ["completion", "vision"]}, request=capability_request
        )))
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False

        def reject_dispatch():
            raise OllamaInferenceError("computer_use_session_not_active")

        with (
            patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager),
            self.assertRaisesRegex(
                OllamaInferenceError, "computer_use_session_not_active"
            ),
        ):
            await OllamaInferenceService().generate(
                model="llava:latest", prompt="Describe the screen", image=image,
                before_image_send=reject_dispatch,
            )
        client.stream.assert_called_once_with(
            "POST", "http://127.0.0.1:11434/api/show", json={"model": "llava:latest"}
        )

    async def test_does_not_send_image_to_a_non_vision_model(self):
        capability_request = httpx.Request("POST", "http://127.0.0.1:11434/api/show")
        client = AsyncMock()
        client.stream = Mock(return_value=_stream_manager(httpx.Response(
            200, json={"capabilities": ["completion"]}, request=capability_request
        )))
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False

        with (
            patch("agent.inference.ollama_inference.httpx.AsyncClient", return_value=manager),
            self.assertRaisesRegex(OllamaInferenceError, "model_not_vision_capable"),
        ):
            await OllamaInferenceService().generate(
                model="llama3.2", prompt="Describe the screen", image=b"image",
                before_image_send=Mock(),
            )
        client.stream.assert_called_once()


if __name__ == "__main__":
    unittest.main()
