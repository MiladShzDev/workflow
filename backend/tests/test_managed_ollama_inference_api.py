import asyncio
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.ollama_runtime_adapter import (
    OllamaManagedRuntimeError,
    OllamaManagedRuntimeInferenceAdapter,
)
from agent.inference.runtime_inference_adapters import (
    ManagedRuntimeInferenceAdapterRegistry,
)
from api.local_client_auth import require_local_desktop_client
from api.native_inference import _current_ollama_host_platform, router


class _Controller:
    def __init__(self, active, leased=None):
        self._active = active
        self._leased = active if leased is None else leased

    def active_runtime(self):
        return self._active

    @asynccontextmanager
    async def execution_lease(self):
        yield self._leased


class OllamaHostGateTests(unittest.TestCase):
    def test_macos_sonoma_arm64_and_intel_are_supported(self):
        with (
            patch("api.native_inference.platform.system", return_value="Darwin"),
            patch("api.native_inference.platform.machine", return_value="arm64"),
            patch(
                "api.native_inference.platform.mac_ver",
                return_value=("14.0.0", ("", "", ""), ""),
            ),
        ):
            self.assertEqual(
                _current_ollama_host_platform(),
                ("darwin", "arm64"),
            )
        with (
            patch("api.native_inference.platform.system", return_value="Darwin"),
            patch("api.native_inference.platform.machine", return_value="x86_64"),
            patch(
                "api.native_inference.platform.mac_ver",
                return_value=("14.4.0", ("", "", ""), ""),
            ),
        ):
            self.assertEqual(
                _current_ollama_host_platform(),
                ("darwin", "x86_64"),
            )

    def test_windows_10_22h2_home_and_pro_are_supported(self):
        for edition in ("Core", "Professional"):
            with (
                self.subTest(edition=edition),
                patch("api.native_inference.platform.system", return_value="Windows"),
                patch("api.native_inference.platform.machine", return_value="AMD64"),
                patch(
                    "api.native_inference.sys.getwindowsversion",
                    return_value=SimpleNamespace(build=19045),
                    create=True,
                ),
                patch(
                    "api.native_inference.platform.win32_edition",
                    return_value=edition,
                    create=True,
                ),
            ):
                self.assertEqual(
                    _current_ollama_host_platform(),
                    ("windows", "x86_64"),
                )

    def test_old_macos_and_windows_server_are_rejected(self):
        with (
            patch("api.native_inference.platform.system", return_value="Darwin"),
            patch("api.native_inference.platform.machine", return_value="arm64"),
            patch(
                "api.native_inference.platform.mac_ver",
                return_value=("13.6.0", ("", "", ""), ""),
            ),
        ):
            self.assertIsNone(
                _current_ollama_host_platform()
            )
        with (
            patch("api.native_inference.platform.system", return_value="Windows"),
            patch("api.native_inference.platform.machine", return_value="AMD64"),
            patch(
                "api.native_inference.sys.getwindowsversion",
                return_value=SimpleNamespace(build=19045),
                create=True,
            ),
            patch(
                "api.native_inference.platform.win32_edition",
                return_value="ServerStandard",
                create=True,
            ),
        ):
            self.assertIsNone(
                _current_ollama_host_platform()
            )


class ManagedOllamaInferenceApiTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.record = SimpleNamespace(
            runtime_id="ollama",
            version="0.40.18",
            target=SimpleNamespace(
                os_name="darwin", architecture="arm64", abi="generic", backend="cpu"
            ),
            candidate_fingerprint="f" * 64,
        )
        self.executable = Path("/trusted/runtime/ollama")
        self.active = (self.record, self.executable)
        self.adapter = OllamaManagedRuntimeInferenceAdapter()
        self.adapters = ManagedRuntimeInferenceAdapterRegistry()
        self.adapters.register(self.adapter)
        self.app.state.runtime_activation_recovery_status = "active"
        self.app.state.runtime_activation_controller = _Controller(self.active)
        self.app.state.managed_runtime_inference_adapters = self.adapters
        self.client = TestClient(self.app)

    def test_managed_route_uses_exact_active_runtime_lease_and_host_adapter(self):
        self.adapter.generate_model = AsyncMock(return_value={
            "status": "completed",
            "model_id": "qwen2.5:0.5b",
            "response": "local response",
            "generation_enabled": True,
        })
        with patch(
            "api.native_inference._current_ollama_host_platform",
            return_value=("darwin", "arm64"),
        ):
            response = self.client.post(
                "/api/v1/native-inference/ollama/generate-managed",
                json={
                    "model_id": "qwen2.5:0.5b",
                    "prompt": "hello",
                    "max_tokens": 64,
                    "context_size": 2048,
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["runtime_id"], "ollama")
        self.assertEqual(body["runtime_version"], "0.40.18")
        self.assertEqual(body["candidate_fingerprint"], "f" * 64)
        self.assertEqual(body["runtime_source"], "managed")
        self.adapter.generate_model.assert_awaited_once_with(
            executable=self.executable,
            model_id="qwen2.5:0.5b",
            prompt="hello",
            options={"max_tokens": 64, "context_size": 2048},
            expected_version="0.40.18",
        )

    def test_managed_route_rejects_runtime_identity_change_before_dispatch(self):
        changed = SimpleNamespace(
            runtime_id="ollama",
            version="0.40.17",
            target=self.record.target,
            candidate_fingerprint="g" * 64,
        )
        self.app.state.runtime_activation_controller = _Controller(
            self.active,
            leased=(changed, self.executable),
        )
        self.adapter.generate_model = AsyncMock()
        with patch(
            "api.native_inference._current_ollama_host_platform",
            return_value=("darwin", "arm64"),
        ):
            response = self.client.post(
                "/api/v1/native-inference/ollama/generate-managed",
                json={"model_id": "qwen2.5:0.5b", "prompt": "hello"},
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "ACTIVE_RUNTIME_CHANGED_BEFORE_INFERENCE",
        )
        self.adapter.generate_model.assert_not_awaited()

    def test_managed_route_rejects_non_ollama_active_runtime(self):
        self.record.runtime_id = "llama.cpp-cli"
        response = self.client.post(
            "/api/v1/native-inference/ollama/generate-managed",
            json={"model_id": "qwen2.5:0.5b", "prompt": "hello"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "OLLAMA_RUNTIME_NOT_ACTIVE")

    def test_managed_route_fails_closed_for_unsupported_host(self):
        self.adapter.generate_model = AsyncMock()
        with patch(
            "api.native_inference._current_ollama_host_platform",
            return_value=None,
        ):
            response = self.client.post(
                "/api/v1/native-inference/ollama/generate-managed",
                json={"model_id": "qwen2.5:0.5b", "prompt": "hello"},
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "OLLAMA_ADAPTER_UNAVAILABLE_FOR_HOST",
        )
        self.adapter.generate_model.assert_not_awaited()

    def test_managed_route_maps_timeout_and_capacity_errors(self):
        for error_code, expected_status in (
            ("inference_timeout", 504),
            ("ollama_generation_capacity_exceeded", 429),
        ):
            with self.subTest(error_code=error_code):
                self.adapter.generate_model = AsyncMock(
                    side_effect=OllamaManagedRuntimeError(error_code)
                )
                with patch(
                    "api.native_inference._current_ollama_host_platform",
                    return_value=("darwin", "arm64"),
                ):
                    response = self.client.post(
                        "/api/v1/native-inference/ollama/generate-managed",
                        json={"model_id": "qwen2.5:0.5b", "prompt": "hello"},
                    )
                self.assertEqual(response.status_code, expected_status)
                self.assertEqual(
                    response.json()["detail"]["code"],
                    error_code.upper(),
                )

    def test_managed_route_rejects_cloud_model_identifiers(self):
        self.adapter.generate_model = AsyncMock()
        response = self.client.post(
            "/api/v1/native-inference/ollama/generate-managed",
            json={"model_id": "gemma4:cloud", "prompt": "hello"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "OLLAMA_CLOUD_MODEL_NOT_SUPPORTED",
        )
        self.adapter.generate_model.assert_not_awaited()

    def test_managed_route_maps_missing_local_model_without_pulling(self):
        self.adapter.generate_model = AsyncMock(
            side_effect=OllamaManagedRuntimeError("ollama_model_not_installed")
        )
        with patch(
            "api.native_inference._current_ollama_host_platform",
            return_value=("darwin", "arm64"),
        ):
            response = self.client.post(
                "/api/v1/native-inference/ollama/generate-managed",
                json={"model_id": "qwen2.5:0.5b", "prompt": "hello"},
            )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["detail"]["code"],
            "OLLAMA_MODEL_NOT_INSTALLED",
        )


    def test_managed_route_enforces_request_deadline(self):
        async def slow_generation(**kwargs):
            await asyncio.sleep(1.2)
            return {"status": "completed", "response": "late"}

        self.adapter.generate_model = AsyncMock(side_effect=slow_generation)
        with patch(
            "api.native_inference._current_ollama_host_platform",
            return_value=("darwin", "arm64"),
        ):
            response = self.client.post(
                "/api/v1/native-inference/ollama/generate-managed",
                json={
                    "model_id": "qwen2.5:0.5b",
                    "prompt": "hello",
                    "timeout_seconds": 1,
                },
            )
        self.assertEqual(response.status_code, 504, response.text)
        self.assertEqual(
            response.json()["detail"]["code"], "DEADLINE_EXCEEDED"
        )


if __name__ == "__main__":
    unittest.main()
