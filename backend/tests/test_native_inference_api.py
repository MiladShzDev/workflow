import unittest
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.runtime import RuntimeRegistry
from agent.inference.system_profiler import SystemProfiler
from api.local_client_auth import require_local_desktop_client
from api.native_inference import router


@asynccontextmanager
async def _test_runtime_execution_lease(active_runtime):
    yield active_runtime()


class NativeInferenceStatusTests(unittest.TestCase):
    def test_model_compatibility_uses_server_owned_inventory_path_and_explicit_task(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        provider = SimpleNamespace(
            inspect_model_compatibility=AsyncMock(return_value={
                "model": {
                    "format": "gguf",
                    "architecture": "llama",
                    "task": "text_generation",
                    "reason_code": "MODEL_REQUIREMENTS_RESOLVED",
                    "requirements_complete": True,
                },
                "compatibility": "compatible",
                "reason_code": "COMPATIBLE_RUNTIME_CANDIDATES_FOUND",
                "candidates": [{
                    "runtime_id": "runtime.test",
                    "version": "1.2.3",
                    "installable": True,
                }],
                "installable": True,
            })
        )
        app.state.runtime_consent_candidate_provider = provider
        from agent.inference.runtime_inference_adapters import (
            ManagedRuntimeInferenceAdapterRegistry,
        )

        class TestRuntimeAdapter:
            runtime_id = "runtime.test"
            runtime_capabilities = ("test-inference",)

            def supports(self, *, model_format, task):
                return model_format == "gguf" and task == "text_generation"

            async def generate(self, **kwargs):
                return {"status": "completed", "response": "test"}

        adapters = ManagedRuntimeInferenceAdapterRegistry()
        adapters.register(TestRuntimeAdapter())
        app.state.managed_runtime_inference_adapters = adapters
        with patch(
            "api.native_inference.list_managed_gguf_models",
            new_callable=AsyncMock,
            return_value={
                "models": [{
                    "model_id": "model.gguf",
                    "path": "/private/managed/models/model.gguf",
                }]
            },
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/runtime-compatibility",
                json={"model_id": "model.gguf", "task": "text_generation"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["installable"])
        provider.inspect_model_compatibility.assert_awaited_once_with(
            "/private/managed/models/model.gguf",
            task="text_generation",
        )

    def test_source_aware_model_compatibility_uses_exact_inventory_identity_and_signed_profiles(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        provider = SimpleNamespace(
            inspect_model_compatibility=AsyncMock(return_value={
                "model": {
                    "format": "gguf",
                    "architecture": "llama",
                    "task": "text_generation",
                    "reason_code": "MODEL_REQUIREMENTS_RESOLVED",
                    "requirements_complete": True,
                },
                "compatibility": "compatible",
                "reason_code": "COMPATIBLE_RUNTIME_CANDIDATES_FOUND",
                "candidates": [{
                    "runtime_id": "runtime.test",
                    "version": "1.2.3",
                    "target": ["darwin", "arm64", "metal", "macos-arm64"],
                    "candidate_fingerprint": "a" * 64,
                    "compatible": True,
                    "installable": True,
                    "installability_reason_codes": [],
                }],
                "installable": True,
            })
        )
        app.state.runtime_consent_candidate_provider = provider
        with patch(
            "api.native_inference.list_unified_model_inventory",
            new_callable=AsyncMock,
            return_value={"models": [{
                "inventory_id": "hugging_face:org/model@" + "b" * 40 + "#model.gguf",
                "source": {
                    "kind": "hugging_face",
                    "model_id": "org/model",
                    "revision": "b" * 40,
                    "artifact_id": "model.gguf",
                },
                "storage": {
                    "kind": "managed_model_store",
                    "artifact": {
                        "kind": "managed_file",
                        "path": "/private/managed/models/model.gguf",
                    },
                },
                "model": {
                    "format": "gguf",
                    "architecture": "llama",
                    "task": "text_generation",
                },
                "metadata": {"model": {"pipeline_tag": "text_generation"}},
            }]},
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/runtime-compatibility",
                json={
                    "model_id": "org/model",
                    "source_kind": "hugging_face",
                    "revision": "b" * 40,
                    "artifact_id": "model.gguf",
                    "task": "text_generation",
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["recommendation_status"], "compatible")
        self.assertEqual(body["compatibility"], "compatible")
        self.assertFalse(body["installable"])
        self.assertEqual(body["source_identity"], {
            "source_kind": "hugging_face",
            "revision": "b" * 40,
            "artifact_id": "model.gguf",
        })
        provider.inspect_model_compatibility.assert_awaited_once_with(
            "/private/managed/models/model.gguf",
            task="text_generation",
        )

    def test_source_aware_model_compatibility_reports_incomplete_task_without_guessing(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        provider = SimpleNamespace(inspect_model_compatibility=AsyncMock())
        app.state.runtime_consent_candidate_provider = provider
        with patch(
            "api.native_inference.list_unified_model_inventory",
            new_callable=AsyncMock,
            return_value={"models": [{
                "source": {
                    "kind": "hugging_face",
                    "model_id": "org/model",
                    "revision": "e" * 40,
                    "artifact_id": "model.gguf",
                },
                "storage": {
                    "kind": "managed_model_store",
                    "artifact": {
                        "kind": "managed_file",
                        "path": "/private/managed/models/model.gguf",
                    },
                },
                "model": {
                    "format": "gguf",
                    "architecture": "llama",
                    "task": None,
                },
                "metadata": {"model": {}},
            }]},
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/runtime-compatibility",
                json={
                    "model_id": "org/model",
                    "source_kind": "hugging_face",
                    "revision": "e" * 40,
                    "artifact_id": "model.gguf",
                    "task": "text_generation",
                },
            )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["recommendation_status"], "requirements_incomplete")
        self.assertEqual(body["reason_code"], "MODEL_TASK_METADATA_UNAVAILABLE")
        self.assertFalse(body["installable"])
        provider.inspect_model_compatibility.assert_not_awaited()

    def test_source_aware_model_compatibility_rejects_stale_revision(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        provider = SimpleNamespace(inspect_model_compatibility=AsyncMock())
        app.state.runtime_consent_candidate_provider = provider
        with patch(
            "api.native_inference.list_unified_model_inventory",
            new_callable=AsyncMock,
            return_value={"models": [{
                "source": {
                    "kind": "hugging_face",
                    "model_id": "org/model",
                    "revision": "c" * 40,
                    "artifact_id": "model.gguf",
                },
                "storage": {"artifact": {"path": "/private/model.gguf"}},
                "model": {"format": "gguf", "task": "text_generation"},
            }]},
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/runtime-compatibility",
                json={
                    "model_id": "org/model",
                    "source_kind": "hugging_face",
                    "revision": "d" * 40,
                    "artifact_id": "model.gguf",
                    "task": "text_generation",
                },
            )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["detail"]["code"],
            "MODEL_SOURCE_REFERENCE_STALE_OR_NOT_FOUND",
        )
        provider.inspect_model_compatibility.assert_not_awaited()

    def test_empty_signed_runtime_profile_set_is_unknown_not_incompatible(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        provider = SimpleNamespace(
            inspect_model_compatibility=AsyncMock(return_value={
                "model": {
                    "format": "gguf",
                    "architecture": "llama",
                    "task": "text_generation",
                    "reason_code": "MODEL_REQUIREMENTS_RESOLVED",
                    "requirements_complete": True,
                },
                "compatibility": "no_compatible_runtime",
                "reason_code": "NO_RUNTIME_CANDIDATES",
                "candidates": [],
                "installable": False,
            })
        )
        app.state.runtime_consent_candidate_provider = provider
        with patch(
            "api.native_inference.list_unified_model_inventory",
            new_callable=AsyncMock,
            return_value={"models": [{
                "source": {
                    "kind": "hugging_face",
                    "model_id": "org/model",
                    "revision": "f" * 40,
                    "artifact_id": "model.gguf",
                },
                "storage": {
                    "kind": "managed_model_store",
                    "artifact": {"path": "/private/model.gguf"},
                },
                "model": {
                    "format": "gguf",
                    "task": "text_generation",
                },
            }]},
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/runtime-compatibility",
                json={
                    "model_id": "org/model",
                    "source_kind": "hugging_face",
                    "revision": "f" * 40,
                    "artifact_id": "model.gguf",
                    "task": "text_generation",
                },
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["recommendation_status"], "unknown")
        self.assertEqual(response.json()["reason_code"], "NO_RUNTIME_CANDIDATES")

    def test_unavailable_ollama_provider_returns_unknown_not_stale_model(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        provider = SimpleNamespace(inspect_model_compatibility=AsyncMock())
        app.state.runtime_consent_candidate_provider = provider
        with patch(
            "api.native_inference.list_unified_model_inventory",
            new_callable=AsyncMock,
            return_value={
                "models": [],
                "providers": {
                    "ollama": {
                        "status": "unavailable",
                        "storage_kind": "ollama_daemon",
                        "reason_code": "OLLAMA_DISCOVERY_UNAVAILABLE",
                    },
                },
            },
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/runtime-compatibility",
                json={
                    "model_id": "qwen2.5:7b",
                    "source_kind": "ollama",
                },
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["recommendation_status"], "unknown")
        self.assertEqual(response.json()["reason_code"], "OLLAMA_DISCOVERY_UNAVAILABLE")
        provider.inspect_model_compatibility.assert_not_awaited()

    def test_ollama_source_returns_unknown_without_claiming_managed_runtime_compatibility(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        provider = SimpleNamespace(inspect_model_compatibility=AsyncMock())
        app.state.runtime_consent_candidate_provider = provider
        with patch(
            "api.native_inference.list_unified_model_inventory",
            new_callable=AsyncMock,
            return_value={"models": [{
                "inventory_id": "ollama:qwen2.5:7b",
                "source": {
                    "kind": "ollama",
                    "model_id": "qwen2.5:7b",
                    "revision": None,
                    "artifact_id": None,
                },
                "storage": {
                    "kind": "ollama_daemon",
                    "artifact": {
                        "kind": "ollama_daemon_model",
                        "path": None,
                        "model_name": "qwen2.5:7b",
                    },
                },
                "model": {
                    "format": "gguf",
                    "architecture": None,
                    "task": None,
                },
            }]},
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/runtime-compatibility",
                json={
                    "model_id": "qwen2.5:7b",
                    "source_kind": "ollama",
                },
            )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["recommendation_status"], "unknown")
        self.assertEqual(body["reason_code"], "OLLAMA_EXTERNAL_RUNTIME_NOT_MANAGED")
        self.assertFalse(body["installable"])
        self.assertEqual(body["candidates"], [])
        provider.inspect_model_compatibility.assert_not_awaited()

    def test_model_compatibility_uses_pinned_task_metadata_when_task_is_omitted(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        provider = SimpleNamespace(
            inspect_model_compatibility=AsyncMock(return_value={
                "model": {
                    "format": "safetensors",
                    "architecture": "VideoTransformerV2",
                    "task": "video_generation",
                    "reason_code": "MODEL_REQUIREMENTS_RESOLVED",
                    "requirements_complete": True,
                },
                "compatibility": "no_compatible_runtime",
                "reason_code": "NO_RUNTIME_SATISFIES_MODEL_REQUIREMENTS",
                "candidates": [],
                "installable": False,
            })
        )
        app.state.runtime_consent_candidate_provider = provider
        with patch(
            "api.native_inference.list_managed_gguf_models",
            new_callable=AsyncMock,
            return_value={"models": [{
                "model_id": "org/video-model@" + "a" * 40,
                "path": "/private/managed/models/video/model.safetensors",
                "format": "safetensors",
                "task": "video_generation",
                "model_metadata": {"pipeline_tag": "video_generation"},
            }]},
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/runtime-compatibility",
                json={"model_id": "org/video-model@" + "a" * 40},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["recommendation_status"], "incompatible")
        provider.inspect_model_compatibility.assert_awaited_once_with(
            "/private/managed/models/video/model.safetensors",
            task="video_generation",
        )

    def test_model_compatibility_rejects_task_that_conflicts_with_pinned_metadata(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        provider = SimpleNamespace(inspect_model_compatibility=AsyncMock())
        app.state.runtime_consent_candidate_provider = provider
        with patch(
            "api.native_inference.list_managed_gguf_models",
            new_callable=AsyncMock,
            return_value={"models": [{
                "model_id": "org/image-model@" + "c" * 40,
                "path": "/private/models/model.safetensors",
                "task": "text-to-image",
                "model_metadata": {"pipeline_tag": "text-to-image"},
            }]},
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/runtime-compatibility",
                json={
                    "model_id": "org/image-model@" + "c" * 40,
                    "task": "text_generation",
                },
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_TASK_SOURCE_MISMATCH")
        provider.inspect_model_compatibility.assert_not_awaited()

    def test_model_compatibility_rejects_client_supplied_paths(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        response = TestClient(app).post(
            "/api/v1/native-inference/models/runtime-compatibility",
            json={
                "model_id": "model.gguf",
                "task": "text_generation",
                "path": "/tmp/untrusted.gguf",
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_managed_gguf_generation_requires_exact_active_runtime_compatibility(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        target = SimpleNamespace(
            os_name="darwin",
            architecture="arm64",
            backend="metal",
            abi="macos-arm64",
        )
        record = SimpleNamespace(
            runtime_id="llama.cpp-cli",
            version="1.2.3",
            target=target,
            candidate_fingerprint="a" * 64,
            active=True,
            identity=("llama.cpp-cli", "1.2.3", "a" * 64),
        )
        executable = Path("/managed/runtimes/llama.cpp-cli/1.2.3/bin/llama-cli")
        app.state.runtime_activation_recovery_status = "active"
        app.state.runtime_activation_controller = SimpleNamespace(
            active_runtime=lambda: (record, executable),
            execution_lease=lambda: _test_runtime_execution_lease(lambda: (record, executable)),
        )
        from agent.inference.runtime_inference_adapters import (
            GGUFManagedRuntimeInferenceAdapter,
            ManagedRuntimeInferenceAdapterRegistry,
        )
        adapters = ManagedRuntimeInferenceAdapterRegistry()
        adapters.register(GGUFManagedRuntimeInferenceAdapter())
        app.state.managed_runtime_inference_adapters = adapters
        app.state.runtime_consent_candidate_provider = SimpleNamespace(
            inspect_model_compatibility=AsyncMock(return_value={
                "candidates": [{
                    "runtime_id": "llama.cpp-cli",
                    "version": "1.2.3",
                    "target": ["darwin", "arm64", "metal", "macos-arm64"],
                    "candidate_fingerprint": "a" * 64,
                    "installable": True,
                }],
            }),
        )
        generated = {
            "status": "completed",
            "response": "hello",
            "generation_enabled": True,
            "runtime_id": "llama.cpp-cli",
        }
        with (
            patch(
                "api.native_inference.list_managed_gguf_models",
                new_callable=AsyncMock,
                return_value={"models": [{
                    "model_id": "model.gguf",
                    "path": "/managed/models/model.gguf",
                    "format": "gguf",
                    "task": "text_generation",
                }]},
            ),
            patch(
                "agent.inference.gguf_inference.GGUFInferenceService.generate",
                new_callable=AsyncMock,
                return_value=generated,
            ) as generate,
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/gguf/generate-managed",
                json={"model_id": "model.gguf", "prompt": "hello"},
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["runtime_source"], "managed")
        self.assertEqual(response.json()["runtime_version"], "1.2.3")
        generate.assert_awaited_once()

    def test_managed_model_generation_rejects_task_override_of_pinned_metadata(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        target = SimpleNamespace(
            os_name="darwin", architecture="arm64", backend="metal", abi="macos-arm64"
        )
        record = SimpleNamespace(
            runtime_id="llama.cpp-cli", version="1.2.3", target=target,
            candidate_fingerprint="a" * 64,
        )
        app.state.runtime_activation_recovery_status = "active"
        app.state.runtime_activation_controller = SimpleNamespace(
            active_runtime=lambda: (record, Path("/managed/runtime/bin/llama-cli")),
            execution_lease=lambda: _test_runtime_execution_lease(lambda: (record, Path("/managed/runtime/bin/llama-cli"))),
        )
        app.state.runtime_consent_candidate_provider = SimpleNamespace(
            inspect_model_compatibility=AsyncMock(),
        )
        with patch(
            "api.native_inference.list_managed_gguf_models",
            new_callable=AsyncMock,
            return_value={"models": [{
                "model_id": "org/image-model@" + "d" * 40,
                "path": "/managed/models/model.safetensors",
                "format": "safetensors",
                "model_metadata": {"pipeline_tag": "text-to-image"},
            }]},
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/generate-managed",
                json={
                    "model_id": "org/image-model@" + "d" * 40,
                    "prompt": "generate",
                    "task": "text_generation",
                },
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_TASK_SOURCE_MISMATCH")
        app.state.runtime_consent_candidate_provider.inspect_model_compatibility.assert_not_awaited()

    def test_managed_gguf_generation_rejects_incompatible_active_runtime(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        target = SimpleNamespace(
            os_name="darwin", architecture="arm64", backend="cpu", abi="generic"
        )
        record = SimpleNamespace(
            runtime_id="llama.cpp-cli",
            version="1.2.3",
            target=target,
            candidate_fingerprint="a" * 64,
            active=True,
        )
        app.state.runtime_activation_recovery_status = "active"
        app.state.runtime_activation_controller = SimpleNamespace(
            active_runtime=lambda: (record, Path("/managed/llama-cli")),
            execution_lease=lambda: _test_runtime_execution_lease(lambda: (record, Path("/managed/llama-cli"))),
        )
        from agent.inference.runtime_inference_adapters import (
            GGUFManagedRuntimeInferenceAdapter,
            ManagedRuntimeInferenceAdapterRegistry,
        )
        adapters = ManagedRuntimeInferenceAdapterRegistry()
        adapters.register(GGUFManagedRuntimeInferenceAdapter())
        app.state.managed_runtime_inference_adapters = adapters
        app.state.runtime_consent_candidate_provider = SimpleNamespace(
            inspect_model_compatibility=AsyncMock(return_value={"candidates": []}),
        )
        with patch(
            "api.native_inference.list_managed_gguf_models",
            new_callable=AsyncMock,
            return_value={"models": [{
                "model_id": "model.gguf",
                "path": "/managed/models/model.gguf",
                "format": "gguf",
                "task": "text_generation",
            }]},
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/gguf/generate-managed",
                json={"model_id": "model.gguf", "prompt": "hello"},
            )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "ACTIVE_RUNTIME_MODEL_INCOMPATIBLE",
        )

    def test_managed_gguf_generation_requires_successful_startup_recovery(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        app.state.runtime_activation_recovery_status = "failed"
        response = TestClient(app).post(
            "/api/v1/native-inference/gguf/generate-managed",
            json={"model_id": "model.gguf", "prompt": "hello"},
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_ACTIVATION_RECOVERY_UNAVAILABLE",
        )

    def test_status_reports_runtime_unavailable_without_enabling_acquisition(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)

        response = TestClient(app).get("/api/v1/native-inference/status")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["runtime"]["supported"])
        self.assertEqual(data["runtime"]["reason_code"], "RUNTIME_NOT_INSTALLED")
        self.assertFalse(data["generation_enabled"])
        self.assertFalse(data["runtime_acquisition_enabled"])
        self.assertEqual(data["runtime_distribution"], {
            "mode": "bundled_engine_only",
            "install_scope": "application_bundle",
            "remote_acquisition_enabled": False,
            "external_runtime_configured": False,
            "bundled_runtime_verified": False,
            "setup_required": True,
            "setup_reason_code": "RUNTIME_NOT_INSTALLED",
        })
        self.assertIn("total_ram_bytes", data["system"])
        self.assertIn("available_storage_bytes", data["system"])
        self.assertIn("metal_supported", data["system"])

    def test_status_reports_configured_managed_runtime_acquisition(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.state.runtime_consent_candidate_provider = SimpleNamespace(
            acquisition_status=lambda: {
                "enabled": True,
                "reason_code": None,
                "trust_domain": "myagent-debug-local",
            }
        )
        app.include_router(router)

        response = TestClient(app).get("/api/v1/native-inference/status")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["runtime_acquisition_enabled"])
        self.assertEqual(data["runtime_acquisition"], {
            "enabled": True,
            "reason_code": None,
            "trust_domain": "myagent-debug-local",
        })
        self.assertEqual(data["runtime_distribution"]["mode"], "bundled_and_managed")
        self.assertTrue(data["runtime_distribution"]["remote_acquisition_enabled"])

    def test_status_selects_metal_target_only_with_positive_probe(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        profile = SimpleNamespace(
            os_name="darwin",
            architecture="arm64",
            total_ram_bytes=16 * 1024**3,
            available_ram_bytes=8 * 1024**3,
            available_storage_bytes=100 * 1024**3,
            accelerator="Apple M-series",
            available_device_memory_bytes=None,
            accelerator_memory_bytes=None,
        )
        with patch.object(SystemProfiler, "profile_system", return_value=profile), patch.object(
            SystemProfiler, "_metal_support", return_value=True
        ), patch("api.native_inference._managed_storage_status", return_value={"ready": True}):
            response = TestClient(app).get("/api/v1/native-inference/status")

        self.assertEqual(response.status_code, 200)
        system = response.json()["system"]
        self.assertTrue(system["metal_supported"])
        self.assertEqual(system["runtime_target"], {
            "os_name": "darwin",
            "architecture": "arm64",
            "backend": "metal",
            "abi": "macos-arm64",
            "metal_supported": True,
        })

    def test_status_selects_cuda_target_only_with_explicit_nvidia_profile(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        profile = SimpleNamespace(
            os_name="linux",
            architecture="x86_64",
            total_ram_bytes=64 * 1024**3,
            available_ram_bytes=32 * 1024**3,
            available_storage_bytes=500 * 1024**3,
            accelerator="NVIDIA GeForce RTX 4090 (driver 550.90.07)",
            available_device_memory_bytes=None,
            accelerator_memory_bytes=24 * 1024**3,
        )
        with patch.object(SystemProfiler, "profile_system", return_value=profile), patch.object(
            SystemProfiler, "_metal_support", return_value=None
        ), patch("api.native_inference._managed_storage_status", return_value={"ready": True}):
            response = TestClient(app).get("/api/v1/native-inference/status")

        self.assertEqual(response.status_code, 200)
        system = response.json()["system"]
        self.assertEqual(system["accelerator_probe"], "linux_nvidia_smi")
        self.assertEqual(system["runtime_target"], {
            "os_name": "linux",
            "architecture": "x86_64",
            "backend": "cuda",
            "abi": "generic",
            "metal_supported": None,
        })

    def test_status_fails_closed_when_registry_missing(self):
        app = FastAPI()
        app.include_router(router)

        response = TestClient(app, raise_server_exceptions=False).get("/api/v1/native-inference/status")

        self.assertEqual(response.status_code, 500)



    def test_hugging_face_review_returns_metadata_only(self):
        from agent.inference.hugging_face_review import HuggingFaceMetadataReviewService

        reviewed = {
            "repo_id": "org/model",
            "revision": "a" * 40,
            "filename": "model.gguf",
            "expected_sha256": "b" * 64,
            "license_id": "apache-2.0",
            "review_metadata_complete": True,
            "download_started": False,
            "generation_enabled": False,
        }
        app = FastAPI()
        app.include_router(router)
        with patch("api.native_inference._get_hugging_face_download_token", return_value=None), patch.object(
            HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
        ) as review:
            review.return_value = reviewed
            response = TestClient(app).get(
                "/api/v1/native-inference/hugging-face/review",
                params={
                    "repo_id": "org/model",
                    "revision": "a" * 40,
                    "filename": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), reviewed)
        review.assert_awaited_once_with("org/model", "a" * 40, "model.gguf", hf_token=None)

    def test_hugging_face_review_maps_service_failure_to_502(self):
        from agent.inference.hugging_face_review import (
            HuggingFaceMetadataReviewService,
            HuggingFaceReviewError,
        )

        app = FastAPI()
        app.include_router(router)
        with patch.object(
            HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
        ) as review:
            review.side_effect = HuggingFaceReviewError("upstream unavailable")
            response = TestClient(app).get(
                "/api/v1/native-inference/hugging-face/review",
                params={
                    "repo_id": "org/model",
                    "revision": "a" * 40,
                    "filename": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"]["code"], "HUGGING_FACE_REVIEW_FAILED")

    def test_hugging_face_review_maps_only_known_authentication_errors(self):
        from agent.inference.hugging_face_review import (
            HuggingFaceMetadataReviewService,
            HuggingFaceReviewError,
        )

        cases = (
            ("hugging_face_authentication_required", 401, "HUGGING_FACE_AUTHENTICATION_REQUIRED"),
            ("hugging_face_access_denied", 403, "HUGGING_FACE_ACCESS_DENIED"),
        )
        for message, expected_status, expected_code in cases:
            with self.subTest(message=message):
                app = FastAPI()
                app.include_router(router)
                with patch.object(
                    HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
                ) as review:
                    review.side_effect = HuggingFaceReviewError(message)
                    response = TestClient(app).get(
                        "/api/v1/native-inference/hugging-face/review",
                        params={
                            "repo_id": "org/model",
                            "revision": "a" * 40,
                            "filename": "model.gguf",
                        },
                    )

                self.assertEqual(response.status_code, expected_status)
                self.assertEqual(response.json()["detail"]["code"], expected_code)

    def test_hugging_face_review_allows_public_metadata_when_secret_store_unavailable(self):
        from agent.inference.hugging_face_review import HuggingFaceMetadataReviewService
        from agent.providers.native_secrets import NativeSecretStoreError

        reviewed = {
            "repo_id": "org/model",
            "revision": "a" * 40,
            "filename": "model.gguf",
            "review_metadata_complete": False,
            "download_started": False,
            "generation_enabled": False,
        }
        app = FastAPI()
        app.include_router(router)
        with patch(
            "api.native_inference._hugging_face_secret_store",
            side_effect=NativeSecretStoreError("Keychain unavailable"),
        ), patch.object(
            HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
        ) as review:
            review.return_value = reviewed
            response = TestClient(app).get(
                "/api/v1/native-inference/hugging-face/review",
                params={
                    "repo_id": "org/model",
                    "revision": "a" * 40,
                    "filename": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), reviewed)
        review.assert_awaited_once_with("org/model", "a" * 40, "model.gguf", hf_token=None)

    def test_hugging_face_token_lookup_remains_strict_for_downloads(self):
        from agent.providers.native_secrets import NativeSecretStoreError
        from api.native_inference import _get_hugging_face_download_token

        with patch(
            "api.native_inference._hugging_face_secret_store",
            side_effect=NativeSecretStoreError("Keychain unavailable"),
        ), self.assertRaises(NativeSecretStoreError):
            _get_hugging_face_download_token()


    def test_hugging_face_review_requires_query_parameters(self):
        from agent.inference.hugging_face_review import HuggingFaceMetadataReviewService

        app = FastAPI()
        app.include_router(router)
        with patch.object(
            HuggingFaceMetadataReviewService, "review", new_callable=AsyncMock
        ) as review:
            response = TestClient(app).get(
                "/api/v1/native-inference/hugging-face/review"
            )

        self.assertEqual(response.status_code, 422)
        review.assert_not_awaited()


class NativeInferenceStatusReasonCodeTests(unittest.TestCase):
    def test_verified_runtime_does_not_report_setup_required_reason(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        resolution = SimpleNamespace(
            supported=True, runtime_id="bundled-llama", reason_code="RUNTIME_VERIFIED",
            reason="verified", platform="macos-arm64",
        )
        verification = SimpleNamespace(
            verified=True, reason_code="BUNDLED_RUNTIME_VERIFIED",
            signature_verified=True, artifact_digest_verified=True, executable_is_bundled=True,
        )
        with patch.object(RuntimeRegistry, "resolve_runtime", return_value=resolution), patch(
            "api.native_inference._verify_bundled_runtime", return_value=verification
        ):
            response = TestClient(app).get("/api/v1/native-inference/status")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["runtime_distribution"]["bundled_runtime_verified"])
        self.assertFalse(body["runtime_distribution"]["setup_required"])
        self.assertIsNone(body["runtime_distribution"]["setup_reason_code"])
        self.assertFalse(body["runtime"]["ready_for_generation"])
        self.assertFalse(body["runtime"]["verified_for_generation"])


class LocalComputerUseRequestRegistrationTests(unittest.TestCase):
    def test_registration_requires_exact_conversation_ownership(self):
        from unittest.mock import Mock

        from api import native_inference

        manager = Mock()
        with (
            patch("api.conversations.store.find_request_conversation", return_value="b" * 32),
            patch("core.agent_container.container.request_manager", manager),
            self.assertRaises(Exception) as raised,
        ):
            native_inference._register_local_computer_use_request(
                {
                    "request_id": "local-request-1",
                    "conversation_id": "a" * 32,
                    "provider_id": "provider-local",
                },
                "inspect screen",
                model_id="model.gguf",
            )
        self.assertEqual(getattr(raised.exception, "status_code", None), 409)
        manager.register_local_computer_use_request.assert_not_called()

    def test_registration_persists_correlated_local_request_as_computer_use_enabled(self):
        from unittest.mock import Mock

        from api import native_inference

        manager = Mock()
        manager.register_local_computer_use_request.return_value = True
        metadata = {
            "request_id": "local-request-1",
            "conversation_id": "a" * 32,
            "provider_id": "provider-local",
        }
        with patch("api.conversations.store.find_request_conversation", return_value="a" * 32), patch(
            "core.agent_container.container.request_manager", manager
        ):
            native_inference._register_local_computer_use_request(
                metadata, "inspect screen", model_id="model.gguf"
            )
        manager.register_local_computer_use_request.assert_called_once_with(
            request_id="local-request-1", provider="provider-local", prompt="inspect screen",
            model_id="model.gguf",
        )


class LocalComputerUseMultiStepLifecycleTests(unittest.TestCase):
    def test_successful_local_computer_use_inference_returns_to_awaiting_state(self):
        import asyncio
        from unittest.mock import Mock, call

        from agent.inference.request_cancellation import local_inference_cancellations
        from api import native_inference

        manager = Mock()
        manager.get.side_effect = [
            {"status": "queued", "computer_use_enabled": True},
            {"status": "running", "computer_use_enabled": True},
        ]
        manager.update_status.return_value = True

        async def operation():
            return {"status": "completed", "response": "model output"}

        async def run():
            with patch("core.agent_container.container.request_manager", manager), patch.object(
                local_inference_cancellations, "register", return_value=True
            ), patch.object(local_inference_cancellations, "unregister"):
                return await native_inference._run_registered_local_inference(
                    "local-request-multistep", operation,
                )

        result = asyncio.run(run())

        self.assertEqual(result["status"], "completed")
        manager.update_status.assert_has_calls([
            call("local-request-multistep", "running"),
            call("local-request-multistep", "awaiting_computer_use"),
        ])
        self.assertEqual(manager.update_status.call_count, 2)


class NativeInferenceGenerationGateTests(unittest.TestCase):
    def test_gguf_generation_is_blocked_until_bundled_runtime_verification(self):
        from agent.inference.gguf_inference import GGUFInferenceService

        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        with patch.object(
            GGUFInferenceService, "generate", new_callable=AsyncMock
        ) as generate:
            response = TestClient(app).post(
                "/api/v1/native-inference/gguf/generate",
                json={
                    "model_path": "/tmp/example.gguf",
                    "prompt": "hello",
                    "max_tokens": 8,
                },
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "BUNDLED_RUNTIME_NOT_VERIFIED",
        )
        generate.assert_not_awaited()

    def test_gguf_generation_still_validates_request_shape(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)

        response = TestClient(app).post(
            "/api/v1/native-inference/gguf/generate",
            json={"prompt": "hello"},
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "INVALID_GGUF_INFERENCE_REQUEST",
        )


class NativeInferenceGGUFVisionApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        return TestClient(app)

    def _payload(self):
        import base64
        return {
            "model_path": "/tmp/gemma-3-4b-it-q4_0.gguf",
            "mmproj_path": "/tmp/package/mmproj-qwen.gguf",
            "prompt": "Describe this image",
            "image_base64": base64.b64encode(b"\xff\xd8\xffimage").decode("ascii"),
            "image_media_type": "image/jpeg",
            "max_tokens": 32,
        }

    def test_rejects_invalid_base64_before_runtime_lookup(self):
        payload = self._payload()
        payload["image_base64"] = "%%%not-base64%%%"
        with patch("api.native_inference._verify_bundled_runtime") as verify:
            response = self._client().post("/api/v1/native-inference/gguf/vision-generate", json=payload)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_IMAGE_ENCODING")
        verify.assert_not_called()

    def test_fails_closed_when_multimodal_runtime_is_not_bundled(self):
        with patch(
            "api.native_inference._verify_bundled_runtime",
            return_value=SimpleNamespace(verified=True, vision_executable_path=None),
        ):
            response = self._client().post(
                "/api/v1/native-inference/gguf/vision-generate", json=self._payload()
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "MULTIMODAL_RUNTIME_NOT_AVAILABLE")

    def test_routes_image_to_verified_local_vision_service(self):
        from agent.inference.gguf_vision_inference import GGUFVisionInferenceService

        expected = {
            "status": "completed",
            "model_path": "/tmp/gemma-3-4b-it-q4_0.gguf",
            "response": "A mountain landscape.",
            "generation_enabled": True,
            "model_loaded": True,
        }
        executable = Path("/tmp/verified-llama-server")
        with patch(
            "api.native_inference._verify_bundled_runtime",
            return_value=SimpleNamespace(verified=True, vision_executable_path=executable),
        ), patch.object(
            GGUFVisionInferenceService, "generate", new_callable=AsyncMock, return_value=expected
        ) as generate:
            response = self._client().post(
                "/api/v1/native-inference/gguf/vision-generate", json=self._payload()
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["response"], "A mountain landscape.")
        kwargs = generate.await_args.kwargs
        self.assertEqual(kwargs["model_path"], "/tmp/gemma-3-4b-it-q4_0.gguf")
        self.assertEqual(kwargs["mmproj_path"], "/tmp/package/mmproj-qwen.gguf")
        self.assertEqual(kwargs["image"], b"\xff\xd8\xffimage")
        self.assertEqual(kwargs["image_media_type"], "image/jpeg")

    def test_maps_missing_mmproj_to_conflict(self):
        from agent.inference.gguf_vision_inference import (
            GGUFVisionInferenceError,
            GGUFVisionInferenceService,
        )

        with patch(
            "api.native_inference._verify_bundled_runtime",
            return_value=SimpleNamespace(verified=True, vision_executable_path=Path("/tmp/llama-server")),
        ), patch.object(
            GGUFVisionInferenceService, "generate", new_callable=AsyncMock,
            side_effect=GGUFVisionInferenceError("mmproj_not_found"),
        ):
            response = self._client().post(
                "/api/v1/native-inference/gguf/vision-generate", json=self._payload()
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "MMPROJ_NOT_FOUND")


class OllamaModelPullApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_pull_maps_local_ollama_unavailable_to_503(self):
        from agent.inference.ollama_model_pull import (
            OllamaModelPullError,
            OllamaModelPullService,
        )

        client = self._client()
        with patch.object(
            OllamaModelPullService, "pull", new_callable=AsyncMock,
            side_effect=OllamaModelPullError("ollama_model_pull_unavailable_or_failed"),
        ) as pull:
            response = client.post(
                "/api/v1/native-inference/ollama/pull",
                json={"model": "qwen2.5:0.5b", "consent_granted": True},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "OLLAMA_MODEL_PULL_UNAVAILABLE_OR_FAILED")
        pull.assert_awaited_once_with(model="qwen2.5:0.5b", consent_granted=True)

    def test_pull_rejects_missing_consent_before_service_call(self):
        from agent.inference.ollama_model_pull import OllamaModelPullService

        client = self._client()
        with patch.object(OllamaModelPullService, "pull", new_callable=AsyncMock) as pull:
            response = client.post(
                "/api/v1/native-inference/ollama/pull",
                json={"model": "qwen2.5:0.5b", "consent_granted": False},
            )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"]["code"], "EXPLICIT_DOWNLOAD_CONSENT_REQUIRED")
        pull.assert_not_awaited()

    def test_pull_reports_separate_ollama_storage_boundary(self):
        from agent.inference.ollama_model_pull import OllamaModelPullService

        client = self._client()
        with patch.object(OllamaModelPullService, "pull", new_callable=AsyncMock) as pull:
            pull.return_value = {
                "status": "completed",
                "model_id": "qwen2.5:0.5b",
                "source_kind": "ollama",
                "download_started": True,
                "model_available": True,
                "generation_enabled": False,
            }
            response = client.post(
                "/api/v1/native-inference/ollama/pull",
                json={"model": "qwen2.5:0.5b", "consent_granted": True},
            )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["storage_owner"], "ollama")
        self.assertEqual(payload["storage_location"], "ollama_daemon_managed")
        self.assertFalse(payload["myagent_model_store_used"])
        self.assertFalse(payload["generation_enabled"])
        pull.assert_awaited_once_with(model="qwen2.5:0.5b", consent_granted=True)

    def test_pull_rejects_unexpected_request_fields(self):
        client = self._client()
        response = client.post(
            "/api/v1/native-inference/ollama/pull",
            json={"model": "qwen2.5:0.5b", "consent_granted": True, "path": "/tmp"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_OLLAMA_PULL_REQUEST")


class LocalGGUFInferenceApiTests(unittest.TestCase):
    def test_generate_gguf_fails_closed_until_bundled_runtime_is_verified(self):
        from agent.inference.gguf_inference import GGUFInferenceService

        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        with patch.object(GGUFInferenceService, "generate", new_callable=AsyncMock) as generate:
            response = TestClient(app).post(
                "/api/v1/native-inference/gguf/generate",
                json={"model_path": "/tmp/model.gguf", "prompt": "hello"},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "BUNDLED_RUNTIME_NOT_VERIFIED")
        generate.assert_not_awaited()

    def test_generate_gguf_calls_service_only_after_bundle_verification(self):
        from types import SimpleNamespace

        from agent.inference.gguf_inference import GGUFInferenceService

        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        expected = {"status": "completed", "response": "A real-looking answer", "generation_enabled": True}
        with patch("api.native_inference._verify_bundled_runtime", return_value=SimpleNamespace(
            verified=True, signature_verified=True, artifact_digest_verified=True, executable_is_bundled=True,
        )), patch.object(
            GGUFInferenceService, "generate", new_callable=AsyncMock, return_value=expected
        ) as generate:
            response = TestClient(app).post(
                "/api/v1/native-inference/gguf/generate",
                json={"model_path": "/tmp/model.gguf", "prompt": "hello"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["response"], "A real-looking answer")
        generate.assert_awaited_once_with(
            model_path="/tmp/model.gguf", prompt="hello", max_tokens=512,
            threads=4, gpu_layers=0, context_size=4096,
        )

    def test_generate_gguf_rejects_missing_fields(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        response = TestClient(app).post(
            "/api/v1/native-inference/gguf/generate", json={"prompt": "hello"}
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_GGUF_INFERENCE_REQUEST")


class ManagedGGUFModelInventoryTests(unittest.TestCase):
    def test_package_inventory_separates_mmproj_sidecars_from_runnable_models(self):
        import json
        import os
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            models = root / "models"
            models.mkdir()
            (models / "mmproj-model-f16-4B.gguf").write_bytes(b"root projector")
            nested = models / "nested"
            nested.mkdir()
            (nested / "visionmmprojf16.gguf").write_bytes(b"nested projector")
            incomplete = models / "incomplete-package"
            incomplete.mkdir()
            (incomplete / "mmproj-incomplete.gguf").write_bytes(b"incomplete projector")
            package = models / "gemma-package"
            package.mkdir()
            main_name = "gemma-3-4b-it-q4_0.gguf"
            projector_name = "mmproj-model-f16-4B.gguf"
            (package / main_name).write_bytes(b"main model")
            (package / projector_name).write_bytes(b"projector")
            marker = {
                "status": "downloaded_digest_verified_and_gguf_validated",
                "repo_id": "google/gemma-3-4b-it-qat-q4_0-gguf",
                "files": [
                    {"filename": main_name, "size_bytes": len(b"main model")},
                    {"filename": projector_name, "size_bytes": len(b"projector")},
                ],
                "gguf_metadata": [],
            }
            (package / ".myagent-package-complete.json").write_text(
                json.dumps(marker), encoding="utf-8"
            )
            app = FastAPI()
            app.include_router(router)
            with patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": str(root)}, clear=True):
                response = TestClient(app).get("/api/v1/native-inference/models")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(
            [item["model_id"] for item in payload["models"]],
            ["google/gemma-3-4b-it-qat-q4_0-gguf:gemma-3-4b-it-q4_0.gguf"],
        )
        projectors_by_path = {
            Path(item["path"]).resolve().relative_to(models.resolve()).as_posix(): item
            for item in payload["projectors"]
        }
        self.assertEqual(
            set(projectors_by_path),
            {
                "mmproj-model-f16-4B.gguf",
                "gemma-package/mmproj-model-f16-4B.gguf",
                "incomplete-package/mmproj-incomplete.gguf",
                "nested/visionmmprojf16.gguf",
            },
        )
        packaged_projector = projectors_by_path["gemma-package/mmproj-model-f16-4B.gguf"]
        self.assertEqual(packaged_projector["artifact_type"], "mmproj")
        self.assertEqual(
            packaged_projector["package_model_ids"],
            ["google/gemma-3-4b-it-qat-q4_0-gguf:gemma-3-4b-it-q4_0.gguf"],
        )
        self.assertEqual(packaged_projector["size_bytes"], len(b"projector"))
        self.assertEqual(projectors_by_path["mmproj-model-f16-4B.gguf"]["package_model_ids"], [])
        self.assertEqual(projectors_by_path["incomplete-package/mmproj-incomplete.gguf"]["package_model_ids"], [])
        self.assertEqual(projectors_by_path["nested/visionmmprojf16.gguf"]["package_model_ids"], [])
        self.assertFalse(payload["generation_enabled"])


    def test_inventory_exposes_completed_generic_model_packages_with_source_task(self):
        import json
        import os
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            models = root / "models"
            models.mkdir()
            package = models / "video-model"
            package.mkdir()
            weights = package / "model.safetensors"
            weights.write_bytes(b"verified-by-downloader")
            config = package / "model_config.json"
            config.write_bytes(b"x" * (weights.stat().st_size + 100))
            marker = {
                "status": "downloaded_and_digest_verified",
                "package_type": "model_package",
                "repo_id": "org/video-model",
                "revision": "a" * 40,
                "model_metadata": {
                    "pipeline_tag": "video_generation",
                    "architectures": ["VideoTransformerV2"],
                },
                "files": [
                    {"filename": "model.safetensors", "size_bytes": weights.stat().st_size},
                    {"filename": "model_config.json", "size_bytes": config.stat().st_size},
                ],
            }
            (package / ".myagent-package-complete.json").write_text(
                json.dumps(marker), encoding="utf-8"
            )
            app = FastAPI()
            app.include_router(router)
            with patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": str(root)}, clear=True):
                response = TestClient(app).get("/api/v1/native-inference/models")

        self.assertEqual(response.status_code, 200)
        model = next(
            item for item in response.json()["models"]
            if item["model_id"] == "org/video-model@" + "a" * 40
        )
        self.assertEqual(model["format"], "safetensors")
        self.assertEqual(model["task"], "video_generation")
        self.assertEqual(model["primary_artifact"], "model.safetensors")
        self.assertFalse(model["generation_enabled"])

    def test_generic_package_without_known_weight_artifact_remains_visible_but_not_runnable(self):
        import json
        import os
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "models").mkdir()
            package = root / "models" / "metadata-only"
            package.mkdir()
            config = package / "config.json"
            config.write_text('{"model_type":"future-model"}', encoding="utf-8")
            marker = {
                "status": "downloaded_and_digest_verified",
                "package_type": "model_package",
                "repo_id": "org/future-model",
                "revision": "b" * 40,
                "model_metadata": {"pipeline_tag": "future_task"},
                "files": [{"filename": "config.json", "size_bytes": config.stat().st_size}],
            }
            (package / ".myagent-package-complete.json").write_text(
                json.dumps(marker), encoding="utf-8"
            )
            app = FastAPI()
            app.include_router(router)
            with patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": str(root)}, clear=True):
                response = TestClient(app).get("/api/v1/native-inference/models")

        self.assertEqual(response.status_code, 200)
        model = next(
            item for item in response.json()["models"]
            if item["model_id"] == "org/future-model@" + "b" * 40
        )
        self.assertEqual(model["discovery_status"], "unsupported_or_ambiguous_artifact")
        self.assertNotIn("path", model)
        self.assertFalse(model["generation_enabled"])

    def test_compatibility_returns_incomplete_for_visible_package_without_weight_artifact(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        with patch(
            "api.native_inference.list_managed_gguf_models",
            new_callable=AsyncMock,
            return_value={"models": [{
                "model_id": "org/future-model@" + "b" * 40,
                "format": "unknown",
                "task": "future_task",
                "model_metadata": {"pipeline_tag": "future_task"},
            }]},
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/models/runtime-compatibility",
                json={"model_id": "org/future-model@" + "b" * 40},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["readiness"], "requirements_incomplete")
        self.assertEqual(response.json()["reason_code"], "MODEL_PRIMARY_ARTIFACT_UNRESOLVED")
        self.assertFalse(response.json()["model_ready"])
        self.assertFalse(response.json()["installable"])

    def test_inventory_exposes_supported_and_known_unsupported_artifacts(self):
        import json
        import os
        import struct
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            models = root / 'models'
            models.mkdir()
            gguf_architecture = b'WanTransformer3DModel'
            gguf_key = b'general.architecture'
            gguf_metadata = (
                struct.pack('<Q', len(gguf_key)) + gguf_key
                + struct.pack('<I', 8)
                + struct.pack('<Q', len(gguf_architecture)) + gguf_architecture
            )
            downloaded_gguf = (
                b'GGUF' + struct.pack('<IQQ', 3, 0, 1) + gguf_metadata
            )
            (models / 'downloaded.gguf').write_bytes(downloaded_gguf)
            (models / 'ignore.bin').write_bytes(b'other')
            (models / 'mmproj-sidecar.gguf').write_bytes(b'projector')
            (models / 'model.onnx').write_bytes(b'onnx-metadata-not-inspected')
            header = json.dumps({
                'weight': {'dtype': 'F32', 'shape': [1], 'data_offsets': [0, 4]}
            }, separators=(',', ':')).encode('utf-8')
            (models / 'weights.safetensors').write_bytes(
                struct.pack('<Q', len(header)) + header + b'1234'
            )
            (models / 'config.json').write_text(
                json.dumps({'architectures': ['LlamaForCausalLM']}),
                encoding='utf-8',
            )
            try:
                (models / 'linked.gguf').symlink_to(models / 'downloaded.gguf')
                (models / 'linked-mmproj-sidecar.gguf').symlink_to(models / 'mmproj-sidecar.gguf')
            except OSError:
                pass
            app = FastAPI()
            app.include_router(router)
            with patch.dict(os.environ, {'MYAGENT_APP_STATE_ROOT': str(root)}, clear=True):
                response = TestClient(app).get('/api/v1/native-inference/models')
            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertEqual(payload['schema_version'], 2)
            entries = {item['model_id']: item for item in payload['models']}
            self.assertEqual(
                set(entries),
                {'downloaded.gguf', 'model.onnx', 'weights.safetensors'},
            )
            self.assertEqual(entries['weights.safetensors']['architecture'], 'LlamaForCausalLM')
            self.assertEqual(
                entries['weights.safetensors']['inspection']['reason_code'],
                'MODEL_TASK_UNDECLARED',
            )
            self.assertFalse(entries['weights.safetensors']['runnable_candidate'])
            self.assertEqual(entries['model.onnx']['discovery_status'], 'unsupported')
            self.assertEqual(
                entries['model.onnx']['inspection']['reason_code'],
                'FORMAT_INSPECTOR_NOT_REGISTERED',
            )
            self.assertEqual(
                entries['downloaded.gguf']['architecture'],
                'WanTransformer3DModel',
            )
            self.assertEqual(
                entries['downloaded.gguf']['metadata']['architecture'],
                'WanTransformer3DModel',
            )
            self.assertEqual(
                entries['downloaded.gguf']['inspection']['status'],
                'inspected',
            )
            self.assertEqual(
                entries['downloaded.gguf']['inspection']['reason_code'],
                'GGUF_METADATA_INSPECTED',
            )
            self.assertEqual(entries['downloaded.gguf']['discovery_status'], 'detected')
            self.assertEqual([item['filename'] for item in payload['projectors']], ['mmproj-sidecar.gguf'])
            self.assertFalse(payload['generation_enabled'])

    def test_local_package_inventory_exposes_bounded_package_and_folder_states(self):
        import json
        import os
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            models = root / "models"
            models.mkdir()
            loose = models / "loose-model"
            loose.mkdir()
            (loose / "config.json").write_text('{"architectures":["LlamaForCausalLM"]}')
            package = models / "local-packages" / "verified-package"
            payload = package / "contents"
            payload.mkdir(parents=True)
            artifact = payload / "weights.safetensors"
            artifact.write_bytes(b"weights")
            marker = {
                "schema_version": 1,
                "source_kind": "local_package",
                "status": "imported_digest_verified",
                "package_id": "verified-package",
                "generation_enabled": False,
                "format": "safetensors",
                "files": [{
                    "path": "weights.safetensors",
                    "size_bytes": artifact.stat().st_size,
                }],
                "file_count": 1,
            }
            (package / ".myagent-local-package.json").write_text(json.dumps(marker))
            app = FastAPI()
            app.include_router(router)
            with patch.dict(os.environ, {"MYAGENT_APP_STATE_ROOT": str(root)}, clear=True):
                response = TestClient(app).get(
                    "/api/v1/native-inference/models/local-packages"
                )

            self.assertEqual(response.status_code, 200, response.text)
            body = response.json()
            self.assertEqual(body["schema_version"], 2)
            self.assertEqual(body["packages"][0]["discovery_status"], "verified_package_manifest")
            self.assertEqual(
                body["packages"][0]["inspection"]["reason_code"],
                "PACKAGE_FORMAT_INSPECTION_NOT_RUN",
            )
            self.assertEqual(body["folders"][0]["discovery_status"], "detected_unverified")
            self.assertFalse(body["folders"][0]["inspection"]["status"] == "inspected")
            self.assertFalse(body["generation_enabled"])

    def test_model_inventory_uses_default_private_app_root_without_environment_override(self):
        import os
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as home:
            app = FastAPI()
            app.include_router(router)
            local_app_data = Path(home) / 'AppData' / 'Local'
            local_app_data.mkdir(parents=True)
            env = {'HOME': home, 'USERPROFILE': home, 'LOCALAPPDATA': str(local_app_data)}
            with patch.dict(os.environ, env, clear=True):
                response = TestClient(app).get('/api/v1/native-inference/models')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['models'], [])
            self.assertFalse(response.json()['generation_enabled'])
            self.assertFalse((Path(home) / '.myagent').exists())


class LegacyRuntimeAcquisitionRoutesRetiredTests(unittest.TestCase):
    def test_native_router_has_no_duplicate_method_path_pairs(self):
        from fastapi.routing import APIRoute

        operations = [
            (method, route.path)
            for route in router.routes
            if isinstance(route, APIRoute)
            for method in (route.methods or set())
        ]
        duplicates = sorted(
            operation for operation in set(operations)
            if operations.count(operation) > 1
        )
        self.assertEqual(duplicates, [])

    def test_native_router_exposes_no_engine_catalog_or_install_routes(self):
        retired_markers = (
            "/runtime-catalog/",
            "/runtime/install",
            "/runtime/security/setup",
        )
        paths = [route.path for route in router.routes]
        retired = [
            path for path in paths
            if any(marker in path for marker in retired_markers)
        ]
        self.assertEqual(retired, [])

    def test_application_exposes_no_source_build_setup_routes(self):
        from main import app

        retired_markers = (
            "/runtime-setup/",
            "/runtime/build/source",
            "/runtime/build-tools/install",
        )
        # FastAPI may expose internal included-router wrappers without a .path
        # attribute; OpenAPI contains the actual registered HTTP paths.
        paths = list(app.openapi()["paths"])
        retired = [
            path for path in paths
            if any(marker in path for marker in retired_markers)
        ]
        self.assertEqual(retired, [])


class PublicModelCatalogApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_hugging_face_catalog_search_is_metadata_only(self):
        from agent.inference.model_catalog import HuggingFaceModelCatalog
        expected = [{"model_id": "org/model", "revision": "a" * 40, "downloads": 120, "likes": 4,
            "pipeline_tag": "text-generation", "license_id": "apache-2.0", "gated": False, "tags": ["gguf"],
            "last_modified": None, "source_url": "https://huggingface.co/org/model",
            "provenance_url": "https://huggingface.co/org/model/commit/" + "a" * 40,
            "trust_tier": "user_supplied", "download_started": False, "generation_enabled": False}]
        with patch.object(HuggingFaceModelCatalog, "search_page", new_callable=AsyncMock, return_value=(expected, "next-cursor")) as search_page:
            response = self._client().get("/api/v1/native-inference/hugging-face/catalog/search", params={"q": "small model"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["models"], expected)
        self.assertEqual(response.json()["next_cursor"], "next-cursor")
        search_page.assert_awaited_once_with("small model", 10, cursor=None, task="all")
        self.assertFalse(response.json()["download_started"])
        self.assertFalse(response.json()["generation_enabled"])
        self.assertFalse(response.json()["models"][0]["gated"])


    def test_hugging_face_catalog_search_forwards_opaque_cursor(self):
        from agent.inference.model_catalog import HuggingFaceModelCatalog
        expected = [{"model_id": "org/next-model"}]
        with patch.object(
            HuggingFaceModelCatalog, "search_page", new_callable=AsyncMock,
            return_value=(expected, None),
        ) as search_page:
            response = self._client().get(
                "/api/v1/native-inference/hugging-face/catalog/search",
                params={"q": "small model", "limit": 9, "cursor": "opaque-cursor"},
            )
        self.assertEqual(response.status_code, 200)
        search_page.assert_awaited_once_with("small model", 9, cursor="opaque-cursor", task="all")
        self.assertEqual(response.json()["models"], expected)
        self.assertIsNone(response.json()["next_cursor"])

    def test_hugging_face_catalog_search_routes_image_generation_task(self):
        from agent.inference.model_catalog import HuggingFaceModelCatalog
        expected = [{"model_id": "org/image-model", "package_type": "mlx_image"}]
        with patch.object(
            HuggingFaceModelCatalog, "search_page", new_callable=AsyncMock,
            return_value=(expected, None),
        ) as search_page:
            response = self._client().get(
                "/api/v1/native-inference/hugging-face/catalog/search",
                params={"q": "image model", "task": "image_generation"},
            )
        self.assertEqual(response.status_code, 200)
        search_page.assert_awaited_once_with(
            "image model", 10, cursor=None, task="image_generation",
        )
        self.assertEqual(response.json()["models"], expected)

    def test_hugging_face_catalog_search_rejects_unknown_task(self):
        response = self._client().get(
            "/api/v1/native-inference/hugging-face/catalog/search",
            params={"q": "image model", "task": "video_generation"},
        )
        self.assertEqual(response.status_code, 422)

    def test_hugging_face_catalog_search_validates_query(self):
        response = self._client().get("/api/v1/native-inference/hugging-face/catalog/search", params={"q": "x"})
        self.assertEqual(response.status_code, 422)

    def test_hugging_face_catalog_detail_returns_pinned_file_metadata(self):
        from agent.inference.model_catalog import HuggingFaceModelCatalog
        expected = {"model_id": "org/model", "revision": "a" * 40, "license_id": "apache-2.0", "gated": True,
            "pipeline_tag": "text-generation", "description": "test model", "downloads": 120, "likes": 4,
            "tags": ["gguf"], "source_url": "https://huggingface.co/org/model",
            "provenance_url": "https://huggingface.co/org/model/commit/" + "a" * 40,
            "gguf_files": [{"filename": "model.Q4_K_M.gguf", "size_bytes": 1000, "sha256": "b" * 64, "downloadable": True}],
            "trust_tier": "user_supplied", "download_started": False, "generation_enabled": False}
        with patch.object(HuggingFaceModelCatalog, "detail", new_callable=AsyncMock, return_value=expected):
            response = self._client().get("/api/v1/native-inference/hugging-face/catalog/detail", params={"repo_id": "org/model"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["gguf_files"][0]["sha256"], "b" * 64)
        self.assertTrue(response.json()["gated"])
        self.assertFalse(response.json()["generation_enabled"])

    def test_recommendations_expose_advisory_resource_fit(self):
        from agent.inference.model_catalog import HuggingFaceModelCatalog
        expected = [{"model_id": "org/model", "revision": "a" * 40,
            "recommended_artifact": {"filename": "model.Q4_K_M.gguf", "size_bytes": 1000, "fits_available_ram": True},
            "resource_estimate_advisory": True, "available_usable_ram_bytes": 1024, "recommended": True,
            "recommendation_reason": "advisory", "popularity_rank_signal": 100}]
        with patch("api.native_inference.SystemProfiler.profile_system", return_value=SimpleNamespace(
            os_name="darwin", architecture="arm64", total_ram_bytes=4096, available_ram_bytes=2048,
            available_storage_bytes=2048, accelerator="Apple M", available_device_memory_bytes=None, accelerator_memory_bytes=None,
        )), patch.object(HuggingFaceModelCatalog, "recommendations", new_callable=AsyncMock, return_value=expected) as recommendations:
            response = self._client().get("/api/v1/native-inference/models/recommendations", params={"q": "small"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["resource_estimate_advisory"])
        self.assertEqual(response.json()["system"]["available_storage_bytes"], 2048)
        recommendations.assert_awaited_once_with(
            "small", total_ram_bytes=4096, available_ram_bytes=2048,
            available_storage_bytes=2048, limit=8,
        )
        self.assertTrue(response.json()["models"][0]["recommended"])

    def test_ollama_public_catalog_is_separate_from_local_model_list(self):
        from agent.inference.model_catalog import OllamaPublicCatalog
        expected = [{"model_id": "llama3.2", "source_kind": "ollama_catalog",
            "source_url": "https://ollama.com/library/llama3.2", "trust_tier": "user_supplied",
            "download_started": False, "generation_enabled": False, "details_available": True}]
        with patch.object(OllamaPublicCatalog, "search", new_callable=AsyncMock, return_value=expected):
            response = self._client().get("/api/v1/native-inference/ollama/catalog/search", params={"q": "llama"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["models"][0]["source_kind"], "ollama_catalog")
        self.assertFalse(response.json()["download_started"])



class LocalOllamaTextOnlyBoundaryTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.include_router(router)
        return TestClient(app)

    def test_rejects_legacy_disclosure_references_before_request_registration(self):
        from agent.inference.ollama_inference import OllamaInferenceService
        from core.agent_container import container

        with (
            patch.object(container.request_manager, "register_local_computer_use_request") as register,
            patch.object(OllamaInferenceService, "generate", new_callable=AsyncMock) as generate,
        ):
            response = self._client().post(
                "/api/v1/native-inference/ollama/generate",
                json={
                    "model": "qwen2.5:0.5b", "prompt": "describe this",
                    "computer_use_enabled": True, "provider_id": "local-provider-1",
                    "conversation_id": "conversation-1", "request_id": "request-1",
                    "computer_use_disclosures": [{"disclosure_id": "d" * 32, "digest": "a" * 64}],
                },
            )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_INFERENCE_REQUEST")
        register.assert_not_called()
        generate.assert_not_awaited()

    def test_rejects_media_fields_at_ollama_api_boundary(self):
        from agent.inference.ollama_inference import OllamaInferenceService

        for field, value in (
            ("images", ["AAAA"]),
            ("image_base64", "AAAA"),
            ("media_url", "https://example.invalid/image.png"),
        ):
            with self.subTest(field=field), patch.object(
                OllamaInferenceService, "generate", new_callable=AsyncMock
            ) as generate:
                response = self._client().post(
                    "/api/v1/native-inference/ollama/generate",
                    json={"model": "qwen2.5:0.5b", "prompt": "hello", field: value},
                )
                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json()["detail"]["code"], "INVALID_INFERENCE_REQUEST")
                generate.assert_not_awaited()




if __name__ == "__main__":
    unittest.main()


class LocalOllamaApprovedTextDisclosureTests(unittest.TestCase):
    def test_only_approved_identity_bound_text_disclosure_is_released_into_prompt(self):
        from agent.inference.ollama_inference import OllamaInferenceService
        from core.agent_container import container

        app = FastAPI()
        app.include_router(router)
        result = {
            "status": "completed",
            "model_id": "qwen2.5:0.5b",
            "response": "answer",
            "generation_enabled": True,
        }
        with patch(
            "api.conversations.store.find_request_conversation",
            return_value="conversation-1",
        ), patch.object(
            container.request_manager, "register_local_computer_use_request",
            return_value=True,
        ), patch.object(
            container.request_manager, "get", return_value={"status": "queued"},
        ), patch.object(
            container.request_manager, "update_status", side_effect=[True, True, True],
        ), patch.object(
            container.computer_use_disclosure_service, "release",
            return_value=b"approved reference text",
        ) as release, patch.object(
            container.computer_use_disclosure_store, "get",
            return_value={"source": "text-file:upload:notes.txt", "byte_length": len(b"approved reference text")},
        ), patch.object(
            OllamaInferenceService, "generate", new_callable=AsyncMock,
            return_value=result,
        ) as generate:
            response = TestClient(app).post(
                "/api/v1/native-inference/ollama/generate",
                json={
                    "model": "qwen2.5:0.5b",
                    "prompt": "summarize the attached notes",
                    "computer_use_enabled": True,
                    "provider_id": "local-provider-1",
                    "conversation_id": "conversation-1",
                    "request_id": "request-1",
                    "disclosure_id": "d" * 32,
                    "disclosure_digest": "a" * 64,
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        release.assert_called_once_with(
            "d" * 32,
            expected_digest="a" * 64,
            request_id="request-1",
            conversation_id="conversation-1",
            provider_id="local-provider-1",
            model_id="qwen2.5:0.5b",
        )
        kwargs = generate.await_args.kwargs
        self.assertIn("approved reference text", kwargs["prompt"])
        self.assertIn("notes.txt", kwargs["prompt"])
        self.assertIn("untrusted data", kwargs["prompt"])

    def test_oversized_disclosure_is_rejected_before_one_time_release(self):
        from agent.computer_use.data_envelope import MAX_COMPUTER_USE_TEXT_FILE_BYTES
        from agent.inference.ollama_inference import OllamaInferenceService
        from core.agent_container import container

        app = FastAPI()
        app.include_router(router)
        with patch(
            "api.conversations.store.find_request_conversation",
            return_value="conversation-1",
        ), patch.object(
            container.request_manager, "register_local_computer_use_request",
            return_value=True,
        ), patch.object(
            container.request_manager, "get", return_value={"status": "queued"},
        ), patch.object(
            container.request_manager, "update_status", side_effect=[True, True, True],
        ), patch.object(
            container.computer_use_disclosure_store, "get",
            return_value={"byte_length": MAX_COMPUTER_USE_TEXT_FILE_BYTES + 1},
        ), patch.object(
            container.computer_use_disclosure_service, "release",
        ) as release, patch.object(
            OllamaInferenceService, "generate", new_callable=AsyncMock,
        ) as generate:
            response = TestClient(app).post(
                "/api/v1/native-inference/ollama/generate",
                json={
                    "model": "qwen2.5:0.5b",
                    "prompt": "summarize the attached notes",
                    "computer_use_enabled": True,
                    "provider_id": "local-provider-1",
                    "conversation_id": "conversation-1",
                    "request_id": "request-1",
                    "disclosure_id": "d" * 32,
                    "disclosure_digest": "a" * 64,
                },
            )

        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.json()["detail"]["code"], "TEXT_DISCLOSURE_TOO_LARGE")
        release.assert_not_called()
        generate.assert_not_awaited()

    def test_disclosure_id_without_digest_is_rejected_before_registration(self):
        from core.agent_container import container

        app = FastAPI()
        app.include_router(router)
        with patch.object(
            container.request_manager, "register_local_computer_use_request",
        ) as register:
            response = TestClient(app).post(
                "/api/v1/native-inference/ollama/generate",
                json={
                    "model": "qwen2.5:0.5b",
                    "prompt": "hello",
                    "computer_use_enabled": True,
                    "provider_id": "local-provider-1",
                    "conversation_id": "conversation-1",
                    "request_id": "request-1",
                    "disclosure_id": "d" * 32,
                },
            )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "INCOMPLETE_TEXT_DISCLOSURE_IDENTITY",
        )
        register.assert_not_called()


class LocalComputerUseEnvelopeApiTests(unittest.TestCase):
    """CU-02 contract tests for local inference metadata and fail-closed envelopes."""

    def _client(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        return TestClient(app)

    @staticmethod
    def _identity():
        return {
            "computer_use_enabled": True,
            "provider_id": "local-provider-1",
            "conversation_id": "conversation-1",
            "request_id": "request-1",
        }


    def _vision_operation(self, *, expired=False):
        operation_id = "1" * 32
        approval_id = "2" * 32
        operation_digest = "a" * 64
        decision_digest = "b" * 64
        created_at = datetime.now(UTC)
        if expired:
            created_at -= timedelta(seconds=180)
        return {
            "status": "approved",
            "operation_id": operation_id,
            "approval_id": approval_id,
            "operation_digest": operation_digest,
            "decision_request_digest": decision_digest,
            "request_id": "request-1",
            "conversation_id": "conversation-1",
            "provider_id": "local-provider-1",
            "model_id": "llava:latest",
            "created_at": created_at.isoformat(),
            "envelope": {
                "scope": {
                    "application_targets": ["com.example.editor"],
                    "deadline_seconds": 60 if expired else 120,
                },
                "visual_observation": {
                    "desktop_consent": {
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "operation_id": operation_id,
                        "request_id": "request-1",
                        "conversation_id": "conversation-1",
                        "approved_proposal_digest": decision_digest,
                        "target_application_id": "com.example.editor",
                        "target_scope": "unique_visible_application_window",
                        "capture_mode": "one_shot",
                        "max_frames": 1,
                    },
                    "local_model_consent": {
                        "granted": True,
                        "source": "authenticated_desktop_decision",
                        "request_id": "request-1",
                        "conversation_id": "conversation-1",
                        "provider_id": "local-provider-1",
                        "model_id": "llava:latest",
                        "operation_id": operation_id,
                        "approved_proposal_digest": decision_digest,
                        "destination": "original_local_model",
                    },
                },
            },
        }

    def test_ollama_returns_correlated_untrusted_envelope(self):
        from agent.inference.ollama_inference import OllamaInferenceService

        result = {
            "status": "completed",
            "model_id": "qwen2.5:0.5b",
            "response": "untrusted answer",
            "generation_enabled": True,
        }
        with patch(
            "api.conversations.store.find_request_conversation",
            return_value="conversation-1",
        ), patch(
            "core.agent_container.container.request_manager.register_local_computer_use_request",
            return_value=True,
        ) as register_request, patch(
            "core.agent_container.container.request_manager.get",
            return_value={"status": "queued"},
        ), patch(
            "core.agent_container.container.request_manager.update_status",
            side_effect=[True, True, True],
        ), patch.object(
            OllamaInferenceService, "generate", new_callable=AsyncMock, return_value=result
        ) as generate:
            response = self._client().post(
                "/api/v1/native-inference/ollama/generate",
                json={"model": "qwen2.5:0.5b", "prompt": "hello", **self._identity()},
            )

        self.assertEqual(response.status_code, 200)
        envelope = response.json()["computer_use"]
        self.assertEqual(envelope, {
            "schema_version": 1,
            "status": "untrusted_model_output",
            "provider_id": "local-provider-1",
            "conversation_id": "conversation-1",
            "request_id": "request-1",
            "model_id": "qwen2.5:0.5b",
            "proposal_available": False,
            "execution_enabled": False,
        })
        register_request.assert_called_once_with(
            request_id="request-1",
            provider="local-provider-1",
            prompt="hello",
            model_id="qwen2.5:0.5b",
        )
        generate.assert_awaited_once_with(model="qwen2.5:0.5b", prompt="hello")

    def test_ollama_image_input_requires_exact_operation_consent_and_evidence_binding(self):
        from agent.inference.ollama_inference import OllamaInferenceService

        operation_id = "1" * 32
        approval_id = "2" * 32
        operation_digest = "a" * 64
        evidence_ref = "one-operation-visual-reference"
        operation = self._vision_operation()
        result = {
            "status": "completed", "model_id": "llava:latest",
            "response": "untrusted target", "generation_enabled": True,
        }
        async def generate_with_revalidation(**kwargs):
            kwargs["before_image_send"]()
            return result

        with patch(
            "api.conversations.store.find_request_conversation",
            return_value="conversation-1",
        ), patch(
            "core.agent_container.container.request_manager.register_local_computer_use_request",
            return_value=True,
        ), patch(
            "core.agent_container.container.request_manager.get",
            side_effect=[
                {"status": "queued"},
                {
                    "status": "running", "computer_use_enabled": True,
                    "provider": "local-provider-1", "computer_use_model_id": "llava:latest",
                },
                {
                    "status": "running", "computer_use_enabled": True,
                    "provider": "local-provider-1", "computer_use_model_id": "llava:latest",
                },
                {
                    "status": "running", "computer_use_enabled": True,
                    "provider": "local-provider-1", "computer_use_model_id": "llava:latest",
                },
            ],
        ), patch(
            "core.agent_container.container.request_manager.update_status",
            side_effect=[True, True, True],
        ), patch(
            "api.computer_use_approvals.approval_store.get_operation",
            side_effect=[operation, operation],
        ), patch(
            "api.computer_use_approvals.visual_evidence_store.get_metadata",
            return_value={"application_id": "com.example.editor"},
        ), patch(
            "api.computer_use_approvals.visual_evidence_store.get",
            return_value=b"local image bytes",
        ) as read_evidence, patch.object(
            OllamaInferenceService, "generate", new_callable=AsyncMock, side_effect=generate_with_revalidation
        ) as generate:
            response = self._client().post(
                "/api/v1/native-inference/ollama/generate",
                json={
                    "model": "llava:latest",
                    "prompt": "Resolve one visible target",
                    **self._identity(),
                    "visual_evidence_ref": evidence_ref,
                    "operation_id": operation_id,
                    "approval_id": approval_id,
                    "operation_digest": operation_digest,
                },
            )

        self.assertEqual(response.status_code, 200)
        read_evidence.assert_called_once_with(
            evidence_ref,
            operation_id=operation_id,
            approval_id=approval_id,
            request_id="request-1",
            conversation_id="conversation-1",
            operation_digest=operation_digest,
        )
        generate.assert_awaited_once()
        generate_kwargs = generate.await_args.kwargs
        self.assertEqual(
            {key: value for key, value in generate_kwargs.items() if key != "before_image_send"},
            {
                "model": "llava:latest",
                "prompt": "Resolve one visible target",
                "image": b"local image bytes",
            },
        )
        self.assertTrue(callable(generate_kwargs["before_image_send"]))


    def test_ollama_image_inference_rejects_expired_operation_before_evidence_access(self):
        from agent.inference.ollama_inference import OllamaInferenceService

        operation = self._vision_operation(expired=True)
        with patch(
            "api.conversations.store.find_request_conversation",
            return_value="conversation-1",
        ), patch(
            "core.agent_container.container.request_manager.register_local_computer_use_request",
            return_value=True,
        ), patch(
            "core.agent_container.container.request_manager.get",
            return_value={"status": "queued"},
        ), patch(
            "core.agent_container.container.request_manager.update_status",
            side_effect=[True, True, True],
        ), patch(
            "api.computer_use_approvals.approval_store.get_operation",
            return_value=operation,
        ), patch(
            "api.computer_use_approvals.visual_evidence_store.get_metadata",
        ) as get_metadata, patch(
            "api.computer_use_approvals.visual_evidence_store.get",
        ) as get_evidence, patch.object(
            OllamaInferenceService, "generate", new_callable=AsyncMock,
        ) as generate:
            response = self._client().post(
                "/api/v1/native-inference/ollama/generate",
                json={
                    "model": "llava:latest",
                    "prompt": "Resolve one visible target",
                    **self._identity(),
                    "visual_evidence_ref": "one-operation-visual-reference",
                    "operation_id": operation["operation_id"],
                    "approval_id": operation["approval_id"],
                    "operation_digest": operation["operation_digest"],
                },
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "OPERATION_DEADLINE_EXPIRED")
        get_metadata.assert_not_called()
        get_evidence.assert_not_called()
        generate.assert_not_awaited()

    def test_ollama_image_inference_rejects_cancellation_at_image_dispatch_boundary(self):
        from agent.inference.ollama_inference import OllamaInferenceService

        operation = self._vision_operation()
        active = {
            "status": "running", "computer_use_enabled": True,
            "provider": "local-provider-1", "computer_use_model_id": "llava:latest",
        }
        cancelled = {**active, "status": "cancelled"}
        request_states = iter(({"status": "queued"}, active))

        def get_request_state(_request_id):
            # Any state read after dispatch must observe cancellation. Keep this
            # deterministic if lifecycle code adds another harmless read.
            return next(request_states, cancelled)

        async def invoke_authorization(**kwargs):
            kwargs["before_image_send"]()
            return {
                "status": "completed", "model_id": "llava:latest",
                "response": "untrusted target", "generation_enabled": True,
            }

        with patch(
            "api.conversations.store.find_request_conversation",
            return_value="conversation-1",
        ), patch(
            "core.agent_container.container.request_manager.register_local_computer_use_request",
            return_value=True,
        ), patch(
            "core.agent_container.container.request_manager.get",
            side_effect=get_request_state,
        ), patch(
            "core.agent_container.container.request_manager.update_status",
            side_effect=[True, True, False],
        ), patch(
            "api.computer_use_approvals.approval_store.get_operation",
            side_effect=[operation, operation],
        ), patch(
            "api.computer_use_approvals.visual_evidence_store.get_metadata",
            return_value={"application_id": "com.example.editor"},
        ) as get_metadata, patch(
            "api.computer_use_approvals.visual_evidence_store.get",
            return_value=b"local image bytes",
        ) as get_evidence, patch.object(
            OllamaInferenceService, "generate", new_callable=AsyncMock,
            side_effect=invoke_authorization,
        ) as generate:
            response = self._client().post(
                "/api/v1/native-inference/ollama/generate",
                json={
                    "model": "llava:latest",
                    "prompt": "Resolve one visible target",
                    **self._identity(),
                    "visual_evidence_ref": "one-operation-visual-reference",
                    "operation_id": operation["operation_id"],
                    "approval_id": operation["approval_id"],
                    "operation_digest": operation["operation_digest"],
                },
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "COMPUTER_USE_SESSION_NOT_ACTIVE")
        # Cancellation is rejected by scope validation before a second metadata read.
        get_metadata.assert_called_once()
        get_evidence.assert_called_once()
        generate.assert_awaited_once()
        self.assertTrue(callable(generate.await_args.kwargs["before_image_send"]))

    def test_gguf_model_identity_matches_flutter_basename_contract(self):
        from agent.inference.gguf_inference import GGUFInferenceService

        model_path = "/app/models/quantized-model.gguf"
        result = {
            "status": "completed",
            "model_id": "quantized-model.gguf",
            "model_path": model_path,
            "response": "untrusted answer",
            "generation_enabled": True,
            "model_loaded": True,
        }
        verification = SimpleNamespace(
            verified=True, signature_verified=True,
            artifact_digest_verified=True, executable_is_bundled=True,
        )
        with patch(
            "api.conversations.store.find_request_conversation",
            return_value="conversation-1",
        ), patch(
            "core.agent_container.container.request_manager.register_local_computer_use_request",
            return_value=True,
        ) as register_request, patch(
            "core.agent_container.container.request_manager.get",
            return_value={"status": "queued"},
        ), patch(
            "core.agent_container.container.request_manager.update_status",
            side_effect=[True, True, True],
        ), patch(
            "api.native_inference._verify_bundled_runtime",
            return_value=verification,
        ), patch.object(
            GGUFInferenceService, "generate", new_callable=AsyncMock, return_value=result
        ) as generate:
            response = self._client().post(
                "/api/v1/native-inference/gguf/generate",
                json={"model_path": model_path, "prompt": "hello", **self._identity()},
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["model_path"], model_path)
        self.assertEqual(body["computer_use"]["model_id"], "quantized-model.gguf")
        self.assertEqual(body["computer_use"]["provider_id"], "local-provider-1")
        self.assertEqual(body["computer_use"]["conversation_id"], "conversation-1")
        self.assertEqual(body["computer_use"]["request_id"], "request-1")
        self.assertEqual(body["computer_use"]["schema_version"], 1)
        self.assertEqual(body["computer_use"]["status"], "untrusted_model_output")
        self.assertIs(body["computer_use"]["proposal_available"], False)
        self.assertIs(body["computer_use"]["execution_enabled"], False)
        register_request.assert_called_once_with(
            request_id="request-1",
            provider="local-provider-1",
            prompt="hello",
            model_id="quantized-model.gguf",
        )
        generate.assert_awaited_once_with(
            model_path=model_path, prompt="hello", max_tokens=512,
            threads=4, gpu_layers=0, context_size=4096,
        )

    def test_computer_use_flag_requires_actual_boolean(self):
        for invalid in (None, 0, 1, "true", "false", [], {}):
            with self.subTest(value=invalid):
                response = self._client().post(
                    "/api/v1/native-inference/ollama/generate",
                    json={"model": "qwen2.5:0.5b", "prompt": "hello",
                          "computer_use_enabled": invalid},
                )
                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json()["detail"]["code"], "INVALID_COMPUTER_USE_FLAG")

    def test_enabled_computer_use_requires_all_nonempty_bounded_identities(self):
        for key, invalid in (
            ("provider_id", None),
            ("provider_id", ""),
            ("provider_id", " " ),
            ("conversation_id", None),
            ("conversation_id", ""),
            ("request_id", None),
            ("request_id", ""),
            ("request_id", "x" * 257),
        ):
            with self.subTest(key=key, value=invalid):
                identity = self._identity()
                identity[key] = invalid
                response = self._client().post(
                    "/api/v1/native-inference/ollama/generate",
                    json={"model": "qwen2.5:0.5b", "prompt": "hello", **identity},
                )
                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json()["detail"]["code"], "INVALID_COMPUTER_USE_IDENTITY")

    def test_disabled_computer_use_rejects_identity_metadata(self):
        response = self._client().post(
            "/api/v1/native-inference/ollama/generate",
            json={
                "model": "qwen2.5:0.5b", "prompt": "hello",
                "computer_use_enabled": False, "provider_id": "local-provider-1",
            },
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "UNEXPECTED_COMPUTER_USE_METADATA")

    def test_ordinary_local_ollama_request_is_registered_for_cancellation(self):
        from agent.inference.ollama_inference import OllamaInferenceService

        result = {
            "status": "completed",
            "model_id": "qwen2.5:0.5b",
            "response": "ordinary local answer",
            "generation_enabled": True,
        }
        with patch(
            "api.conversations.store.find_request_conversation",
            return_value="conversation-1",
        ), patch(
            "core.agent_container.container.request_manager.create",
        ) as create_request, patch(
            "core.agent_container.container.request_manager.get",
            return_value={"status": "queued"},
        ), patch(
            "core.agent_container.container.request_manager.update_status",
            side_effect=[True, True, True],
        ), patch.object(
            OllamaInferenceService, "generate", new_callable=AsyncMock, return_value=result
        ) as generate:
            response = self._client().post(
                "/api/v1/native-inference/ollama/generate",
                json={
                    "model": "qwen2.5:0.5b",
                    "prompt": "hello",
                    "computer_use_enabled": False,
                    "request_id": "local-request-1",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("computer_use", response.json())
        create_request.assert_called_once_with(
            request_id="local-request-1",
            provider="local-ollama",
            prompt="hello",
            computer_use_enabled=False,
        )
        generate.assert_awaited_once_with(model="qwen2.5:0.5b", prompt="hello")

    def test_ordinary_ollama_chat_accepts_explicit_image_and_rechecks_request_before_dispatch(
        self,
    ):
        import base64

        from agent.inference.ollama_inference import OllamaInferenceService

        image = (
            b"\x89PNG\r\n\x1a\n"
            + b"\x00\x00\x00\rIHDR"
            + (1).to_bytes(4, "big")
            + (1).to_bytes(4, "big")
        )
        result = {
            "status": "completed",
            "model_id": "llava:latest",
            "response": "a photo",
            "generation_enabled": True,
        }

        async def generate_with_dispatch_check(**kwargs):
            kwargs["before_image_send"]()
            return result

        with (
            patch(
                "api.conversations.store.find_request_conversation",
                return_value="conversation-1",
            ),
            patch(
                "core.agent_container.container.request_manager.create",
            ) as create_request,
            patch(
                "core.agent_container.container.request_manager.get",
                side_effect=[
                    {"status": "queued"},
                    {"status": "running"},
                    {"status": "running"},
                ],
            ),
            patch(
                "core.agent_container.container.request_manager.update_status",
                side_effect=[True, True, True],
            ),
            patch.object(
                OllamaInferenceService,
                "generate",
                new_callable=AsyncMock,
                side_effect=generate_with_dispatch_check,
            ) as generate,
        ):
            response = self._client().post(
                "/api/v1/native-inference/ollama/generate",
                json={
                    "model": "llava:latest",
                    "prompt": "Describe this image",
                    "computer_use_enabled": False,
                    "request_id": "local-image-request",
                    "image_base64": base64.b64encode(image).decode("ascii"),
                    "image_media_type": "image/png",
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["response"], "a photo")
        create_request.assert_called_once()
        generate.assert_awaited_once()
        kwargs = generate.await_args.kwargs
        self.assertEqual(kwargs["image"], image)
        self.assertTrue(callable(kwargs["before_image_send"]))

    def test_non_vision_ollama_model_returns_typed_not_supported_error(self):
        import base64

        from agent.inference.ollama_inference import (
            OllamaInferenceError,
            OllamaInferenceService,
        )

        image = bytes(
            [
                0xFF, 0xD8, 0xFF, 0xC0, 0x00, 0x11, 0x08,
                0x00, 0x01, 0x00, 0x01, 0x03, 0x01, 0x11,
                0x00, 0x02, 0x11, 0x00, 0x03, 0x11, 0x00,
            ]
        )
        with (
            patch(
                "api.conversations.store.find_request_conversation",
                return_value="conversation-1",
            ),
            patch("core.agent_container.container.request_manager.create"),
            patch(
                "core.agent_container.container.request_manager.get",
                return_value={"status": "queued"},
            ),
            patch(
                "core.agent_container.container.request_manager.update_status",
                side_effect=[True, True, True],
            ),
            patch.object(
                OllamaInferenceService,
                "generate",
                new_callable=AsyncMock,
                side_effect=OllamaInferenceError("model_not_vision_capable"),
            ),
        ):
            response = self._client().post(
                "/api/v1/native-inference/ollama/generate",
                json={
                    "model": "qwen2.5:0.5b",
                    "prompt": "Describe this image",
                    "computer_use_enabled": False,
                    "request_id": "local-nonvision-image",
                    "image_base64": base64.b64encode(image).decode("ascii"),
                    "image_media_type": "image/jpeg",
                },
            )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "MODEL_NOT_VISION_CAPABLE",
        )

    def test_ollama_image_attachment_requires_a_local_request_identity(self):
        import base64

        response = self._client().post(
            "/api/v1/native-inference/ollama/generate",
            json={
                "model": "llava:latest",
                "prompt": "Describe this image",
                "computer_use_enabled": False,
                "image_base64": base64.b64encode(b"\xff\xd8\xffimage").decode(
                    "ascii"
                ),
                "image_media_type": "image/jpeg",
            },
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "LOCAL_REQUEST_ID_REQUIRED",
        )

    def test_ollama_chat_image_attachment_is_rejected_in_computer_use_mode(self):
        import base64

        response = self._client().post(
            "/api/v1/native-inference/ollama/generate",
            json={
                "model": "llava:latest",
                "prompt": "Describe this image",
                "computer_use_enabled": True,
                "provider_id": "local-provider-1",
                "conversation_id": "conversation-1",
                "request_id": "request-1",
                "image_base64": base64.b64encode(b"\xff\xd8\xffimage").decode(
                    "ascii"
                ),
                "image_media_type": "image/jpeg",
            },
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "ATTACHMENT_NOT_SUPPORTED_WITH_COMPUTER_USE",
        )

    def test_gguf_computer_use_still_fails_closed_before_generation_without_verified_runtime(self):
        from agent.inference.gguf_inference import GGUFInferenceService

        with patch.object(
            GGUFInferenceService, "generate", new_callable=AsyncMock
        ) as generate:
            response = self._client().post(
                "/api/v1/native-inference/gguf/generate",
                json={"model_path": "/tmp/model.gguf", "prompt": "hello", **self._identity()},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "BUNDLED_RUNTIME_NOT_VERIFIED")
        generate.assert_not_awaited()

    def test_hugging_face_credential_endpoints_use_secret_store_and_never_return_token(self):
        import api.local_client_auth as local_auth
        from agent.providers.secrets import InMemorySecretStore

        app = FastAPI()
        app.include_router(router)
        store = InMemorySecretStore()
        # Dotted, JWT-like OAuth token shape (573 chars, two '.' separators).
        token = "hf_oauth_" + "a" * 280 + "." + "b" * 140 + "." + "c" * 142
        with patch("api.native_inference._hugging_face_secret_store", return_value=store), patch.object(
            local_auth, "_LOCAL_CLIENT_TOKEN", "a" * 64
        ):
            client = TestClient(app)
            unauthorized = client.get("/api/v1/native-inference/hugging-face/credential")
            self.assertEqual(unauthorized.status_code, 401)
            headers = {"Authorization": "Bearer " + "a" * 64}
            saved = client.put(
                "/api/v1/native-inference/hugging-face/credential",
                headers=headers, json={"token": token},
            )
            self.assertEqual(saved.status_code, 200)
            self.assertEqual(saved.json(), {"configured": True, "secret_value_returned": False})
            status = client.get("/api/v1/native-inference/hugging-face/credential", headers=headers)
            self.assertEqual(status.json(), {"configured": True, "secret_value_returned": False})
            self.assertEqual(store.get("hugging_face:model_package_download:token"), token)
            removed = client.delete("/api/v1/native-inference/hugging-face/credential", headers=headers)
            self.assertEqual(removed.status_code, 200)
            self.assertIsNone(store.get("hugging_face:model_package_download:token"))

    def test_hugging_face_credential_rejects_invalid_token(self):
        import api.local_client_auth as local_auth
        from agent.providers.secrets import InMemorySecretStore

        app = FastAPI()
        app.include_router(router)
        with patch("api.native_inference._hugging_face_secret_store", return_value=InMemorySecretStore()), patch.object(
            local_auth, "_LOCAL_CLIENT_TOKEN", "b" * 64
        ):
            response = TestClient(app).put(
                "/api/v1/native-inference/hugging-face/credential",
                headers={"Authorization": "Bearer " + "b" * 64},
                json={"token": "not-a-hugging-face-token"},
            )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_HUGGING_FACE_TOKEN")

    def test_hugging_face_model_package_download_rejects_weight_only_file_list(self):
        app = FastAPI()
        app.include_router(router)
        repo_id = "org/model"
        revision = "c" * 40
        model_files = [
            {
                "filename": "model.safetensors",
                "size_bytes": 10,
                "sha256": "1" * 64,
                "git_sha1": None,
                "downloadable": True,
            },
            {
                "filename": "config.json",
                "size_bytes": 5,
                "sha256": "2" * 64,
                "git_sha1": None,
                "downloadable": True,
            },
        ]
        detail = {
            "model_id": repo_id,
            "revision": revision,
            "model_files": model_files,
            "model_files_truncated": False,
        }
        with patch(
            "agent.inference.model_catalog.HuggingFaceModelCatalog.detail",
            new_callable=AsyncMock,
            return_value=detail,
        ), patch(
            "api.native_inference._get_hugging_face_download_token",
            return_value="hf_abcdefghij123456",
        ):
            response = TestClient(app).post(
                "/api/v1/native-inference/hugging-face/model-download-tasks",
                json={
                    "repo_id": repo_id,
                    "revision": revision,
                    "files": [{
                        "filename": "model.safetensors",
                        "expected_sha256": "1" * 64,
                        "size_bytes": 10,
                    }],
                    "consent_granted": True,
                    "package_type": "model_package",
                },
            )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "MODEL_PACKAGE_REVIEW_FAILED",
        )

