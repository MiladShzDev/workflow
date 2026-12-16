from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.gguf_computer_use_inference import (
    GGUFComputerUseInferenceError,
    GGUFComputerUseInferenceService,
)
from agent.inference.runtime import RuntimeRegistry
from api.native_inference import router


class GGUFComputerUseInferenceApiTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.state.native_runtime_registry = RuntimeRegistry()
        self.app.include_router(router)
        self.client = TestClient(self.app)
        self.payload = {
            "model": "model-q4.gguf",
            "model_path": "/models/model-q4.gguf",
            "messages": [{"role": "user", "content": "Open TextEdit"}],
            "response_format": {"type": "json_schema"},
            "request_id": "request-1",
            "stream": False,
            "max_tokens": 128,
            "threads": 2,
            "gpu_layers": 0,
            "context_size": 2048,
            "mmproj_path": "/models/mmproj.gguf",
        }

    def test_rejects_unexpected_fields_before_runtime_verification(self):
        payload = {**self.payload, "executable_path": "/tmp/attacker-controlled"}
        with patch("api.native_inference._verify_bundled_runtime") as verify:
            response = self.client.post(
                "/api/v1/native-inference/gguf/computer-use", json=payload
            )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "INVALID_GGUF_COMPUTER_USE_REQUEST",
        )
        verify.assert_not_called()

    def test_rejects_streaming_requests_before_runtime_verification(self):
        payload = {**self.payload, "stream": True}
        with patch("api.native_inference._verify_bundled_runtime") as verify:
            response = self.client.post(
                "/api/v1/native-inference/gguf/computer-use", json=payload
            )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "INVALID_GGUF_COMPUTER_USE_REQUEST",
        )
        verify.assert_not_called()

    def test_fails_closed_when_bundled_runtime_is_not_verified(self):
        with (
            patch(
                "api.native_inference._verify_bundled_runtime",
                return_value=SimpleNamespace(verified=False),
            ),
            patch.object(
                GGUFComputerUseInferenceService,
                "complete",
                new_callable=AsyncMock,
            ) as complete,
        ):
            response = self.client.post(
                "/api/v1/native-inference/gguf/computer-use", json=self.payload
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"], "BUNDLED_RUNTIME_NOT_VERIFIED"
        )
        complete.assert_not_awaited()

    def test_fails_closed_when_verified_bundle_has_no_verified_llama_server(self):
        with (
            patch(
                "api.native_inference._verify_bundled_runtime",
                return_value=SimpleNamespace(
                    verified=True, vision_executable_path=None
                ),
            ),
            patch.object(
                GGUFComputerUseInferenceService,
                "complete",
                new_callable=AsyncMock,
            ) as complete,
        ):
            response = self.client.post(
                "/api/v1/native-inference/gguf/computer-use", json=self.payload
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "LLAMA_SERVER_NOT_VERIFIED")
        complete.assert_not_awaited()

    def test_delegates_only_after_bundle_verification_with_exact_request_options(self):
        executable = Path("/verified/llama-server")
        expected = {
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": '{"intent":null}',
                },
                "finish_reason": "stop",
            }]
        }
        with (
            patch(
                "api.native_inference._verify_bundled_runtime",
                return_value=SimpleNamespace(
                    verified=True, vision_executable_path=executable
                ),
            ) as verify,
            patch.object(
                GGUFComputerUseInferenceService,
                "complete",
                new_callable=AsyncMock,
                return_value=expected,
            ) as complete,
        ):
            response = self.client.post(
                "/api/v1/native-inference/gguf/computer-use", json=self.payload
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), expected)
        verify.assert_called_once()
        complete.assert_awaited_once_with(
            model_path="/models/model-q4.gguf",
            model_id="model-q4.gguf",
            messages=[{"role": "user", "content": "Open TextEdit"}],
            response_format={"type": "json_schema"},
            max_tokens=128,
            threads=2,
            gpu_layers=0,
            context_size=2048,
            mmproj_path="/models/mmproj.gguf",
        )

    def test_maps_inference_failures_to_stable_http_status_codes(self):
        cases = (
            ("invalid_response_format", 422),
            ("model_file_unavailable", 404),
            ("inference_timeout", 504),
            ("gguf_tool_runtime_busy", 409),
            ("llama_server_start_failed", 503),
        )
        for code, expected_status in cases:
            with self.subTest(code=code):
                with (
                    patch(
                        "api.native_inference._verify_bundled_runtime",
                        return_value=SimpleNamespace(
                            verified=True,
                            vision_executable_path=Path("/verified/llama-server"),
                        ),
                    ),
                    patch.object(
                        GGUFComputerUseInferenceService,
                        "complete",
                        new_callable=AsyncMock,
                        side_effect=GGUFComputerUseInferenceError(code),
                    ),
                ):
                    response = self.client.post(
                        "/api/v1/native-inference/gguf/computer-use",
                        json=self.payload,
                    )

                self.assertEqual(response.status_code, expected_status)
                self.assertEqual(response.json()["detail"]["code"], code.upper())


if __name__ == "__main__":
    unittest.main()
