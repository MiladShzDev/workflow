import asyncio
import hashlib
import json
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from agent.inference import cogvideox_video_product, wan_video_product
from agent.inference.chat_video_asset_manager import ChatVideoAssetManager
from agent.inference.managed_storage import ManagedInferenceStorage
from agent.inference.model_dependency_resolver import ModelDependencyResolutionError
from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceHostTarget,
)
from agent.inference.video_generation_execution_composition import (
    VideoGenerationExecutionComposition,
)
from agent.inference.video_generation_execution_contract import (
    VideoGenerationDriverDescriptor,
    VideoGenerationExecutionRegistry,
    VideoRuntimeIdentity,
)
from agent.inference.video_generation_product_service import (
    VideoGenerationProductService,
)
from agent.inference.video_generation_providers import VideoGenerationProviderStore
from agent.inference.video_resource_planner import (
    VideoComputeBackend,
    VideoStagePlan,
)
from agent.inference.wan_video_driver import (
    UMT5_FILENAME,
    UMT5_REPOSITORY,
    WAN_DRIVER_ID,
    WAN_REPOSITORY,
    WAN_VAE_FILENAME,
    WanStableDiffusionCppVideoDriver,
)
from api import video_generation
from api.local_client_auth import require_local_desktop_client

MODEL_ID = "off-grid-ai/Wan2.2-TI2V-5B-GGUF:Wan2.2-TI2V-5B-Q4_K_S.gguf"

def _generation_diagnostics():
    return {
        "schema_version": 1,
        "effective_settings": {
            "width": 480, "height": 864, "frame_count": 33, "fps": 16,
            "steps": 20, "cfg_scale": 6.0, "seed": 42,
            "resource_profile": "quiet", "process_priority": "low",
            "cpu_threads": 1, "negative_prompt_source": "adapter_default",
        },
        "execution_mode": "single_process_serial_cli",
        "planned_backend": "cpu",
        "actual_backend_status": "unverified",
        "actual_backend": None,
        "device_selection_status": "unverified",
        "selected_device": None,
        "generation_elapsed_seconds": 1.25,
        "output_inspection_elapsed_seconds": 0.03,
        "stage_timing_status": "unavailable_monolithic_cli",
        "stage_timings_seconds": {
            "model_load": None, "text_encoding": None,
            "latent_initialization": None, "denoising": None,
            "frame_decode": None, "video_encoding": None,
        },
        "peak_memory_bytes": None,
        "peak_memory_status": "unavailable",
        "fallback_reason": None,
        "post_processing": "none",
        "output_inspection": {
            "codec": "MJPG", "decoded_frame_count": 33,
            "timestamp_start_seconds": 0.0,
            "timestamp_end_seconds": 2.0,
            "timestamp_interval_seconds": 1 / 16,
            "timestamp_monotonic": True,
            "mean_luma": 128.0, "mean_luma_variance": 0.0,
            "mean_red": 128.0, "mean_green": 128.0, "mean_blue": 128.0,
            "mean_red_variance": 0.0, "mean_green_variance": 0.0,
            "mean_blue_variance": 0.0,
            "near_uniform_frame_count": 33, "near_uniform_ratio": 1.0,
            "blank_frame_count": 0,
            "visual_content_signal": "gray_near_uniform",
        },
        "warnings": [
            "ACTUAL_BACKEND_UNVERIFIED",
            "DEVICE_SELECTION_UNVERIFIED",
            "STAGE_TIMINGS_UNAVAILABLE_MONOLITHIC_CLI",
            "PEAK_MEMORY_UNAVAILABLE",
            "OUTPUT_NEAR_UNIFORM_VISUAL_SIGNAL",
        ],
    }


class VideoGenerationProviderApiTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name).resolve()
        self.state = root / "state"
        self.models = root / "models"
        self.state.mkdir()
        self.models.mkdir()
        self.storage = ManagedInferenceStorage(self.state, root / "runtimes", self.models)
        inventory = [{"model_id": MODEL_ID, "detected_capabilities": ["video-generation"]}]
        for patcher in (
            patch.object(video_generation, "_storage", return_value=self.storage),
            patch.object(video_generation, "_engine_installed", return_value=True),
            patch.object(video_generation, "_inventory_models", AsyncMock(return_value=inventory)),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        app = FastAPI()
        app.include_router(video_generation.router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.app = app
        self.composition = VideoGenerationExecutionComposition()
        wan_driver = WanStableDiffusionCppVideoDriver(
            model_resolver=self._resolve_wan_model,
            runtime_resolver_provider=lambda: getattr(
                self.app.state, "video_runtime_compatibility_resolver", None
            ),
        )
        self.composition.register_driver(wan_driver)
        self.product_service = VideoGenerationProductService()
        self.product_service.register_product_driver(
            self.composition.registry,
            WAN_DRIVER_ID,
            wan_driver.build_product_payload,
            wan_driver.execute_product,
        )
        self.app.state.video_generation_product_service = self.product_service
        self.app.state.video_generation_execution_registry = (
            self.composition.registry
        )
        self.client = TestClient(app)
        self.url = "/api/v1/video-generation/providers"

    def test_legacy_wan_endpoint_adapter_uses_registered_driver_product_dispatch(self):
        payload = video_generation.GenerateVideoPayload(
            provider_id="provider",
            model_id=MODEL_ID,
            prompt="A cinematic landscape",
            request_id="request",
            conversation_id="conversation",
            resolution_preset="720p",
            output_codec="h265_main10",
        )
        request = SimpleNamespace(
            app=SimpleNamespace(state=self.app.state),
            is_disconnected=AsyncMock(return_value=False),
        )
        expected = {"status": "completed", "driver_id": WAN_DRIVER_ID}
        with patch.object(
            self.product_service,
            "execute_registered_product",
            new=AsyncMock(return_value=expected),
        ) as dispatch:
            result = asyncio.run(
                video_generation._execute_registered_product_payload(
                    WAN_DRIVER_ID, payload, request,
                )
            )

        self.assertEqual(result, expected)
        args = dispatch.await_args.args
        self.assertIs(args[0], self.composition.registry)
        self.assertEqual(args[1], WAN_DRIVER_ID)
        self.assertEqual(args[2]["provider_id"], "provider")
        self.assertEqual(args[2]["request_id"], "request")
        self.assertEqual(args[3]["resolution_preset"], "720p")
        self.assertEqual(args[3]["output_codec"], "h265_main10")
        self.assertNotIn("resolution_preset", args[2])
        self.assertNotIn("output_codec", args[2])
        self.assertIsInstance(
            args[4], video_generation.VideoGenerationProductRequestContext,
        )
        self.assertIsInstance(
            args[4].product_dependencies,
            video_generation.VideoGenerationProductDependencies,
        )

    def test_legacy_driver_endpoint_rejects_provider_driver_drift_before_dispatch(self):
        from agent.inference.cogvideox_video_driver import COGVIDEOX_DRIVER_ID

        provider = video_generation._store(self.storage).add(
            MODEL_ID, "Wan", driver_id=COGVIDEOX_DRIVER_ID,
        )
        payload = video_generation.GenerateVideoPayload(
            provider_id=provider["provider_id"],
            model_id=MODEL_ID,
            prompt="A cinematic landscape",
            request_id="request",
            conversation_id="conversation",
        )
        request = SimpleNamespace(
            app=SimpleNamespace(state=self.app.state),
            is_disconnected=AsyncMock(return_value=False),
        )
        with patch.object(
            self.product_service,
            "execute_registered_product",
            new=AsyncMock(),
        ) as dispatch, self.assertRaises(HTTPException) as raised:
            asyncio.run(
                video_generation._execute_registered_product_payload(
                    WAN_DRIVER_ID, payload, request,
                )
            )

        self.assertEqual(raised.exception.status_code, 409)
        self.assertEqual(
            raised.exception.detail["code"], "VIDEO_PROVIDER_DRIVER_CHANGED",
        )
        dispatch.assert_not_awaited()

    def _resolve_wan_model(self, entry):
        from agent.inference.wan_video_driver import resolve_wan_video_model

        return resolve_wan_video_model(entry, self.storage.model_root)

    def _resolve_cogvideox_model(self, entry):
        from agent.inference.cogvideox_video_model import resolve_cogvideox_video_model

        return resolve_cogvideox_video_model(entry, self.storage.model_root)

    def _register_wan_driver(self, registry, driver):
        from agent.inference.wan_video_driver import WAN_DRIVER_ID

        registry.register(driver)
        self.product_service.register_product_driver(
            registry,
            WAN_DRIVER_ID,
            driver.build_product_payload,
            driver.execute_product,
        )

    def _register_cogvideox_driver(self, registry, driver):
        from agent.inference.cogvideox_video_driver import COGVIDEOX_DRIVER_ID

        registry.register(driver)
        self.product_service.register_product_driver(
            registry,
            COGVIDEOX_DRIVER_ID,
            driver.build_product_payload,
            driver.execute_product,
        )

    def _install_cogvideox_package(self):
        package = self.models / "org--cogvideox"
        package.mkdir()
        revision = "a" * 40
        repo_id = "org/cogvideox"
        metadata = {
            "pipeline_tag": "text-to-video",
            "architectures": ["CogVideoXTransformer3DModel"],
            "model_type": "cogvideox",
            "library_name": "diffusers",
            "tags": [],
            "metadata_source": "hugging_face_pinned_revision",
        }
        files = {
            "model_index.json": json.dumps({
                "_class_name": "CogVideoXPipeline",
                "_diffusers_version": "0.0.0",
            }).encode(),
            "transformer/diffusion_pytorch_model.safetensors": b"verified-cogvideox-weights",
        }
        for name, data in files.items():
            path = package / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        source_files = []
        completed_files = []
        for name, data in files.items():
            digest = hashlib.sha256(data).hexdigest()
            source_files.append({
                "filename": name, "sha256": digest,
                "git_sha1": None, "size_bytes": len(data),
            })
            completed_files.append({
                "filename": name, "path": str(package / name),
                "sha256": digest, "git_sha1": None,
                "size_bytes": len(data),
            })
        marker = {
            "repo_id": repo_id,
            "revision": revision,
            "package_type": "model_package",
            "model_metadata": metadata,
        }
        (package / ".myagent-package.json").write_text(json.dumps({
            **marker, "files": source_files,
        }), encoding="utf-8")
        (package / ".myagent-package-complete.json").write_text(json.dumps({
            **marker,
            "files": completed_files,
            "status": "downloaded_and_digest_verified",
            "package_complete": True,
        }), encoding="utf-8")
        model_id = f"{repo_id}@{revision}"
        return {
            "model_id": model_id,
            "source": {
                "kind": "hugging_face",
                "model_id": repo_id,
                "revision": revision,
                "trust_tier": "user_supplied",
                "artifact_id": "transformer/diffusion_pytorch_model.safetensors",
            },
            "package_id": package.name,
            "primary_artifact": "transformer/diffusion_pytorch_model.safetensors",
            "path": str(package / "transformer/diffusion_pytorch_model.safetensors"),
            "format": "safetensors",
            "task": "text-to-video",
            "model_metadata": metadata,
            "display_name": "CogVideoX",
        }

    def test_wan_provider_registration_does_not_require_runtime_or_components(self):
        from agent.inference.wan_video_driver import WAN_DRIVER_ID

        with (
            patch.object(video_generation, "_engine_installed", return_value=False),
            patch.object(video_generation, "_missing", return_value=["vae.gguf"]),
        ):
            response = self.client.post(
                "/api/v1/video-generation/providers",
                json={"model_id": MODEL_ID},
            )

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["driver_id"], WAN_DRIVER_ID)

    def test_legacy_wan_provider_uses_registered_driver_inventory_projection(self):
        provider = video_generation._store(self.storage).add(
            MODEL_ID, "Legacy Wan", driver_id=None
        )
        listed = self.client.get(self.url).json()["providers"]
        self.assertEqual(listed[0]["provider_id"], provider["provider_id"])
        self.assertEqual(listed[0]["driver_id"], WAN_DRIVER_ID)
        self.assertTrue(listed[0]["driver_candidate"])

    def test_missing_inventory_model_readiness_preserves_unknown_driver(self):
        provider = video_generation._store(self.storage).add(
            "community/missing-video-model", "Missing video model", driver_id=None
        )
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[]),
        ):
            readiness = self.client.get(
                f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
            )

        self.assertEqual(readiness.status_code, 200, readiness.text)
        self.assertFalse(readiness.json()["ready"])
        self.assertIsNone(readiness.json()["driver_id"])
        self.assertEqual(
            readiness.json()["reason_code"], "VIDEO_MODEL_UNAVAILABLE"
        )

    def test_unregistered_persisted_driver_returns_blocked_readiness(self):
        provider = video_generation._store(self.storage).add(
            MODEL_ID, "Future video model", driver_id="future-video-driver"
        )
        readiness = self.client.get(
            f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
        )

        self.assertEqual(readiness.status_code, 200, readiness.text)
        self.assertFalse(readiness.json()["ready"])
        self.assertEqual(
            readiness.json()["driver_id"], "future-video-driver"
        )
        self.assertEqual(
            readiness.json()["reason_code"], "VIDEO_DRIVER_NOT_REGISTERED"
        )

    def test_registered_future_driver_uses_generic_provider_readiness_hook(self):
        class FutureDriver:
            runtime_id = "future-runtime"

            def __init__(self):
                self.descriptor = VideoGenerationDriverDescriptor(
                    "future-video-driver",
                    self.runtime_id,
                    ("future_video_arch",),
                    ("video_generation",),
                    ("text_to_video",),
                    ("gguf",),
                    ("primary_model",),
                    (RuntimeInferenceHostTarget(
                        "linux", "x86_64", "generic", "cpu"
                    ),),
                    ("frames",),
                )

            def supports(self, _request):
                return False

            async def execute(self, _request):
                raise AssertionError("readiness must not dispatch inference")

            async def resolve_readiness(self, inventory_model):
                self.inventory_model = inventory_model
                return {
                    "ready": True,
                    "driver_id": self.descriptor.driver_id,
                    "architecture": "future_video_arch",
                    "mode": "text_to_video",
                    "modes": ["text_to_video"],
                    "package_ready": True,
                    "runtime_ready": True,
                    "runtime_id": self.runtime_id,
                    "runtime_version": "1.0.0",
                    "model_fingerprint": "a" * 64,
                    "runtime_fingerprint": "b" * 64,
                    "driver_preflight": {
                        "title": "Future video model",
                        "mode": "text_to_video",
                        "summary": "Future Driver-owned readiness",
                        "parameters": [],
                    },
                    "reason_code": None,
                }

        model = {
            "model_id": MODEL_ID,
            "architecture": "future_video_arch",
            "format": "gguf",
        }
        provider = video_generation._store(self.storage).add(
            MODEL_ID, "Future video model", driver_id="future-video-driver"
        )
        registry = VideoGenerationExecutionRegistry()
        driver = FutureDriver()
        registry.register(driver)
        self.app.state.video_generation_execution_registry = registry
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            readiness = self.client.get(
                f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
            )

        self.assertEqual(readiness.status_code, 200, readiness.text)
        self.assertTrue(readiness.json()["ready"])
        self.assertEqual(readiness.json()["driver_id"], "future-video-driver")
        self.assertEqual(readiness.json()["runtime_id"], "future-runtime")
        self.assertIs(driver.inventory_model, model)

    def test_unknown_video_model_can_be_registered_but_remains_blocked(self):
        model = {
            "model_id": "community/unknown-video-model",
            "display_name": "Unknown video model",
            "format": "gguf",
            "detected_capabilities": ["video-generation"],
        }
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            added = self.client.post(
                "/api/v1/video-generation/providers",
                json={"model_id": model["model_id"]},
            )
            self.assertEqual(added.status_code, 201, added.text)
            self.assertIsNone(added.json()["driver_id"])
            readiness = self.client.get(
                f"/api/v1/video-generation/providers/{added.json()['provider_id']}/readiness"
            )

        self.assertEqual(readiness.status_code, 200, readiness.text)
        self.assertFalse(readiness.json()["ready"])
        self.assertEqual(readiness.json()["reason_code"], "VIDEO_DRIVER_UNAVAILABLE")

    def test_cogvideox_provider_registration_does_not_require_package_readiness(self):
        from agent.inference.cogvideox_video_driver import (
            CogVideoXDiffusersVideoDriver,
        )

        model = self._install_cogvideox_package()
        registry = VideoGenerationExecutionRegistry()
        self._register_cogvideox_driver(registry, CogVideoXDiffusersVideoDriver())
        self.app.state.video_generation_execution_registry = registry
        with (
            patch.object(
                video_generation, "_inventory_models",
                AsyncMock(return_value=[model]),
            ),
            patch.object(
                CogVideoXDiffusersVideoDriver,
                "resolve_product_model",
                side_effect=AssertionError(
                    "Provider registration must not resolve package readiness"
                ),
            ),
        ):
            response = self.client.post(
                "/api/v1/video-generation/providers",
                json={"model_id": model["model_id"]},
            )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["model_id"], model["model_id"])
        self.assertEqual(response.json()["display_name"], "CogVideoX")
        self.assertEqual(response.json()["driver_id"], "cogvideox-diffusers")
        listed = self.client.get(
            "/api/v1/video-generation/providers"
        ).json()["providers"]
        self.assertEqual(listed[0]["driver_id"], "cogvideox-diffusers")
        self.assertTrue(listed[0]["driver_candidate"])
        self.assertFalse(listed[0]["runtime_active"])

    def test_legacy_provider_uses_registered_driver_inventory_projection(self):
        from agent.inference.cogvideox_video_driver import (
            COGVIDEOX_DRIVER_ID,
            CogVideoXDiffusersVideoDriver,
        )
        from agent.inference.cogvideox_video_model import resolve_cogvideox_video_model

        model = self._install_cogvideox_package()
        provider = video_generation._store(self.storage).add(
            model["model_id"], "Legacy CogVideoX", driver_id=None
        )

        registry = VideoGenerationExecutionRegistry()
        self._register_cogvideox_driver(registry, CogVideoXDiffusersVideoDriver(
            model_resolver=lambda entry: resolve_cogvideox_video_model(
                entry, self.storage.model_root
            ),
            runtime_resolver_provider=lambda: None,
        ))
        self.app.state.video_generation_execution_registry = registry
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            listed = self.client.get(
                "/api/v1/video-generation/providers"
            ).json()["providers"]
            readiness = self.client.get(
                f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
            )
        self.assertEqual(listed[0]["driver_id"], COGVIDEOX_DRIVER_ID)
        self.assertTrue(listed[0]["driver_candidate"])
        self.assertEqual(readiness.status_code, 200, readiness.text)
        self.assertEqual(readiness.json()["driver_id"], COGVIDEOX_DRIVER_ID)
        self.assertEqual(
            readiness.json()["reason_code"],
            "VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
        )

    def test_unknown_safetensors_video_model_is_registered_without_driver(self):
        model = {
            "model_id": "community/unknown-video@" + ("b" * 40),
            "display_name": "Unknown Safetensors video model",
            "format": "safetensors",
            "detected_capabilities": ["video-generation"],
            "model_metadata": {
                "architectures": ["UnrecognizedVideoTransformer"],
                "pipeline_tag": "text-to-video",
            },
        }
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            response = self.client.post(
                "/api/v1/video-generation/providers",
                json={"model_id": model["model_id"]},
            )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertIsNone(response.json()["driver_id"])
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            listed = self.client.get(
                "/api/v1/video-generation/providers"
            ).json()["providers"]
            readiness = self.client.get(
                f"/api/v1/video-generation/providers/{response.json()['provider_id']}/readiness"
            )
        self.assertIsNone(listed[0]["driver_id"])
        self.assertFalse(listed[0]["driver_candidate"])
        self.assertEqual(readiness.status_code, 200, readiness.text)
        self.assertIsNone(readiness.json()["driver_id"])
        self.assertEqual(readiness.json()["reason_code"], "VIDEO_DRIVER_UNAVAILABLE")

    def test_cogvideox_readiness_reports_exact_signed_runtime_block_reason(self):
        from agent.inference.cogvideox_video_driver import (
            COGVIDEOX_DRIVER_ID,
            COGVIDEOX_PLATFORM_TARGET,
            CogVideoXDiffusersVideoDriver,
        )
        from agent.inference.cogvideox_video_model import resolve_cogvideox_video_model

        model = self._install_cogvideox_package()
        provider = video_generation._store(self.storage).add(
            model["model_id"], "CogVideoX", driver_id=COGVIDEOX_DRIVER_ID
        )
        registry = VideoGenerationExecutionRegistry()
        self._register_cogvideox_driver(registry, CogVideoXDiffusersVideoDriver(
            runtime_executable_resolver=lambda _identity: self.models / "unused-python",
            model_resolver=lambda entry: resolve_cogvideox_video_model(
                entry, self.storage.model_root
            ),
            runtime_resolver_provider=lambda: getattr(
                self.app.state, "video_runtime_compatibility_resolver", None
            ),
        ))
        self.app.state.video_generation_execution_registry = registry
        self.app.state.video_runtime_compatibility_resolver = SimpleNamespace(
            resolve=lambda **_kwargs: SimpleNamespace(
                ready=False, driver_id=COGVIDEOX_DRIVER_ID,
                host_target=COGVIDEOX_PLATFORM_TARGET,
                reason_code="COGVIDEOX_RUNTIME_NOT_ACTIVE",
            ),
        )
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            response = self.client.get(
                f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertFalse(response.json()["ready"])
        self.assertTrue(response.json()["package_ready"])
        self.assertFalse(response.json()["runtime_ready"])
        self.assertEqual(response.json()["reason_code"], "COGVIDEOX_RUNTIME_NOT_ACTIVE")

    def test_wan_readiness_returns_exact_package_and_runtime_fingerprints(self):
        from agent.inference.wan_video_driver import (
            WAN_DRIVER_ID,
            WAN_PLATFORM_TARGET,
            WAN_RUNTIME_ID,
        )

        provider = video_generation._store(self.storage).add(
            MODEL_ID, "Wan", driver_id=WAN_DRIVER_ID
        )
        model_resolution = SimpleNamespace(
            ready=True,
            model=SimpleNamespace(architecture="wan22_ti2v"),
            manifest_fingerprint="b" * 64,
            reason_code=None,
        )
        runtime_identity = VideoRuntimeIdentity(
            runtime_id=WAN_RUNTIME_ID,
            version="1.2.3",
            target=WAN_PLATFORM_TARGET,
            candidate_fingerprint="c" * 64,
            package_sha256="d" * 64,
            manifest_sequence=1,
            manifest_sha256="e" * 64,
        )
        registry = VideoGenerationExecutionRegistry()
        self._register_wan_driver(registry, WanStableDiffusionCppVideoDriver(
            runtime_executable_resolver=lambda _identity: self.models / "unused-sd-cli",
            model_resolver=lambda _entry: model_resolution,
            runtime_resolver_provider=lambda: runtime_resolver,
        ))
        self.app.state.video_generation_execution_registry = registry
        runtime_resolver = SimpleNamespace(resolve=lambda **_kwargs: SimpleNamespace(
            ready=True, driver_id=WAN_DRIVER_ID, host_target=WAN_PLATFORM_TARGET,
            runtime=runtime_identity, reason_code=None,
        ))
        self.app.state.video_runtime_compatibility_resolver = runtime_resolver

        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[{"model_id": MODEL_ID}]),
        ):
            response = self.client.get(
                f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
            )

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertTrue(body["ready"])
        self.assertEqual(body["driver_id"], WAN_DRIVER_ID)
        self.assertEqual(body["architecture"], "wan22_ti2v")
        self.assertEqual(body["mode"], "text_to_video")
        self.assertEqual(body["runtime_id"], WAN_RUNTIME_ID)
        self.assertEqual(body["model_fingerprint"], "b" * 64)
        self.assertEqual(body["runtime_fingerprint"], "c" * 64)
        self.assertEqual(body["driver_preflight"]["parameters"], [])

    def test_cogvideox_readiness_returns_exact_model_and_runtime_fingerprints(self):
        from agent.inference.cogvideox_video_driver import (
            COGVIDEOX_DRIVER_ID,
            COGVIDEOX_PLATFORM_TARGET,
            COGVIDEOX_RUNTIME_ID,
            CogVideoXDiffusersVideoDriver,
        )
        from agent.inference.cogvideox_video_model import resolve_cogvideox_video_model

        model = self._install_cogvideox_package()
        provider = video_generation._store(self.storage).add(
            model["model_id"], "CogVideoX", driver_id=COGVIDEOX_DRIVER_ID
        )
        resolved_model = resolve_cogvideox_video_model(model, self.storage.model_root)
        runtime_identity = VideoRuntimeIdentity(
            runtime_id=COGVIDEOX_RUNTIME_ID,
            version="1.0.0",
            target=COGVIDEOX_PLATFORM_TARGET,
            candidate_fingerprint="c" * 64,
            package_sha256="d" * 64,
            manifest_sequence=1,
            manifest_sha256="e" * 64,
        )
        registry = VideoGenerationExecutionRegistry()
        self._register_cogvideox_driver(registry, CogVideoXDiffusersVideoDriver(
            runtime_executable_resolver=lambda _identity: self.models / "unused-python",
            model_resolver=lambda entry: resolve_cogvideox_video_model(
                entry, self.storage.model_root
            ),
            runtime_resolver_provider=lambda: getattr(
                self.app.state, "video_runtime_compatibility_resolver", None
            ),
        ))
        self.app.state.video_generation_execution_registry = registry
        self.app.state.video_runtime_compatibility_resolver = SimpleNamespace(
            resolve=lambda **_kwargs: SimpleNamespace(
                ready=True, driver_id=COGVIDEOX_DRIVER_ID,
                host_target=COGVIDEOX_PLATFORM_TARGET, runtime=runtime_identity,
            ),
        )
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            response = self.client.get(
                f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["ready"])
        self.assertEqual(
            response.json()["model_fingerprint"],
            resolved_model.manifest_fingerprint,
        )
        self.assertEqual(response.json()["runtime_fingerprint"], "c" * 64)
        self.assertEqual(
            response.json()["driver_preflight"]["parameters"][0]["name"],
            "num_frames",
        )

    def test_cogvideox_generation_rejects_changed_preflight_fingerprints(self):
        from agent.inference.cogvideox_video_driver import (
            COGVIDEOX_DRIVER_ID,
            COGVIDEOX_PLATFORM_TARGET,
            COGVIDEOX_RUNTIME_ID,
            CogVideoXDiffusersVideoDriver,
        )

        model = self._install_cogvideox_package()
        provider = video_generation._store(self.storage).add(
            model["model_id"], "CogVideoX", driver_id=COGVIDEOX_DRIVER_ID
        )
        runtime_identity = VideoRuntimeIdentity(
            runtime_id=COGVIDEOX_RUNTIME_ID,
            version="1.0.0",
            target=COGVIDEOX_PLATFORM_TARGET,
            candidate_fingerprint="c" * 64,
            package_sha256="d" * 64,
            manifest_sequence=1,
            manifest_sha256="e" * 64,
        )
        registry = VideoGenerationExecutionRegistry()
        self._register_cogvideox_driver(registry, CogVideoXDiffusersVideoDriver(
            runtime_executable_resolver=lambda _identity: self.models / "unused-python",
            model_resolver=self._resolve_cogvideox_model,
            runtime_resolver_provider=lambda: getattr(
                self.app.state, "video_runtime_compatibility_resolver", None
            ),
        ))
        self.app.state.video_generation_execution_registry = registry
        self.app.state.video_runtime_compatibility_resolver = SimpleNamespace(
            resolve=lambda **_kwargs: SimpleNamespace(
                ready=True, driver_id=COGVIDEOX_DRIVER_ID,
                host_target=COGVIDEOX_PLATFORM_TARGET, runtime=runtime_identity,
            ),
        )
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            response = self.client.post(
                "/api/v1/video-generation/generate/cogvideox",
                json={
                    "provider_id": provider["provider_id"],
                    "model_id": model["model_id"],
                    "prompt": "A quiet mountain lake",
                    "request_id": "cog-stale-request",
                    "conversation_id": "cog-stale-conversation",
                    "expected_model_fingerprint": "b" * 64,
                    "expected_runtime_fingerprint": "a" * 64,
                },
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "VIDEO_CAPABILITY_CHANGED")

    def test_cogvideox_generation_fails_closed_when_signed_runtime_is_not_ready(self):
        from agent.inference.cogvideox_video_driver import (
            COGVIDEOX_DRIVER_ID,
            COGVIDEOX_PLATFORM_TARGET,
            CogVideoXDiffusersVideoDriver,
        )

        model = self._install_cogvideox_package()
        provider = video_generation._store(self.storage).add(
            model["model_id"], "CogVideoX"
        )
        registry = VideoGenerationExecutionRegistry()
        self._register_cogvideox_driver(registry, CogVideoXDiffusersVideoDriver(
            runtime_executable_resolver=lambda _identity: self.models / "unused-python",
            model_resolver=self._resolve_cogvideox_model,
            runtime_resolver_provider=lambda: getattr(
                self.app.state, "video_runtime_compatibility_resolver", None
            ),
        ))
        self.app.state.video_generation_execution_registry = registry
        self.app.state.video_runtime_compatibility_resolver = SimpleNamespace(
            resolve=lambda **_kwargs: SimpleNamespace(
                ready=False, driver_id=COGVIDEOX_DRIVER_ID,
                host_target=COGVIDEOX_PLATFORM_TARGET,
                reason_code="COGVIDEOX_RUNTIME_NOT_ACTIVE",
            ),
        )
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            response = self.client.post(
                "/api/v1/video-generation/generate/cogvideox",
                json={
                    "provider_id": provider["provider_id"],
                    "model_id": model["model_id"],
                    "prompt": "A quiet mountain lake",
                    "request_id": "cog-request",
                    "conversation_id": "cog-conversation",
                    "expected_model_fingerprint": "b" * 64,
                    "expected_runtime_fingerprint": "c" * 64,
                },
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "COGVIDEOX_RUNTIME_NOT_ACTIVE",
        )

    def test_cogvideox_generation_dispatches_and_creates_request_owned_chat_asset(self):
        from agent.inference.cogvideox_video_driver import (
            COGVIDEOX_DRIVER_ID,
            COGVIDEOX_PLATFORM_TARGET,
            COGVIDEOX_RUNTIME_ID,
            CogVideoXDiffusersVideoDriver,
        )
        from agent.inference.cogvideox_video_model import resolve_cogvideox_video_model

        model = self._install_cogvideox_package()
        provider = video_generation._store(self.storage).add(
            model["model_id"], "CogVideoX", driver_id=COGVIDEOX_DRIVER_ID
        )
        resolved_model = resolve_cogvideox_video_model(model, self.storage.model_root)
        runtime_identity = VideoRuntimeIdentity(
            runtime_id=COGVIDEOX_RUNTIME_ID,
            version="1.0.0",
            target=COGVIDEOX_PLATFORM_TARGET,
            candidate_fingerprint="c" * 64,
            package_sha256="d" * 64,
            manifest_sequence=1,
            manifest_sha256="e" * 64,
        )
        executable = self.models / "diffusers-python"
        executable.write_text("#!/bin/sh\n", encoding="utf-8")
        executable.chmod(0o755)
        adapter = AsyncMock()
        video_bytes = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 8
        adapter.generate_video.return_value = {
            "media_type": "video/mp4",
            "extension": ".mp4",
            "bytes": video_bytes,
            "width": 480,
            "height": 720,
            "frame_count": 9,
            "fps": 8.0,
            "duration_seconds": 1.125,
            "inspection": {"inspection_level": "container_and_timing"},
        }
        registry = VideoGenerationExecutionRegistry()
        self._register_cogvideox_driver(registry, CogVideoXDiffusersVideoDriver(
            adapter=adapter,
            runtime_executable_resolver=lambda _identity: executable,
            model_resolver=self._resolve_cogvideox_model,
            runtime_resolver_provider=lambda: getattr(
                self.app.state, "video_runtime_compatibility_resolver", None
            ),
        ))
        self.app.state.video_generation_execution_registry = registry
        self.app.state.video_runtime_compatibility_resolver = SimpleNamespace(
            resolve=lambda **_kwargs: SimpleNamespace(
                ready=True, driver_id=COGVIDEOX_DRIVER_ID,
                host_target=COGVIDEOX_PLATFORM_TARGET, runtime=runtime_identity,
            ),
        )

        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            response = self.client.post(
                "/api/v1/video-generation/generate/cogvideox",
                json={
                    "provider_id": provider["provider_id"],
                    "model_id": model["model_id"],
                    "prompt": "A quiet mountain lake at sunrise",
                    "request_id": "cog-success-request",
                    "conversation_id": "cog-success-conversation",
                    "expected_model_fingerprint": resolved_model.manifest_fingerprint,
                    "expected_runtime_fingerprint": runtime_identity.candidate_fingerprint,
                    "num_frames": 9,
                    "num_inference_steps": 10,
                    "guidance_scale": 6.0,
                    "fps": 8,
                    "seed": 7,
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["status"], "completed")
        self.assertEqual(body["asset"]["media_type"], "video/mp4")
        self.assertEqual(body["asset"]["extension"], ".mp4")
        self.assertFalse(body["saved"])
        self.assertEqual(body["asset"]["request_id"], "cog-success-request")
        self.assertEqual(body["asset"]["conversation_id"], "cog-success-conversation")
        self.assertEqual(body["asset"]["model_id"], model["model_id"])
        self.assertEqual(
            self.app.state.video_generation_progress["cog-success-request"]["status"],
            "completed",
        )
        stored_bytes, media_type = self.app.state.chat_video_asset_manager.get_bytes(
            body["asset"]["asset_id"],
            request_id="cog-success-request",
            conversation_id="cog-success-conversation",
        )
        self.assertEqual(stored_bytes, video_bytes)
        self.assertEqual(media_type, "video/mp4")
        adapter.generate_video.assert_awaited_once_with(
            executable=executable,
            model_path=resolved_model.artifacts[0].package_root,
            prompt="A quiet mountain lake at sunrise",
            options={
                "num_frames": 9,
                "num_inference_steps": 10,
                "guidance_scale": 6.0,
                "fps": 8,
                "seed": 7,
            },
            timeout_seconds=1800,
        )

    def test_cogvideox_payload_has_strict_driver_owned_defaults_and_bounds(self):
        payload = video_generation.GenerateCogVideoXPayload.model_validate({
            "provider_id": "provider",
            "model_id": "org/model@" + "a" * 40,
            "prompt": "A quiet mountain lake",
            "request_id": "request",
            "conversation_id": "conversation",
            "expected_model_fingerprint": "b" * 64,
            "expected_runtime_fingerprint": "c" * 64,
        })
        self.assertEqual(payload.num_frames, 49)
        self.assertEqual(payload.num_inference_steps, 25)
        self.assertEqual(payload.guidance_scale, 6.0)
        self.assertEqual(payload.fps, 8)
        self.assertEqual(payload.seed, 0)
        self.assertFalse(hasattr(payload, "mode"))
        for override in (
            {"num_frames": 8},
            {"num_frames": 50},
            {"num_inference_steps": 0},
            {"num_inference_steps": 51},
            {"guidance_scale": 0.99},
            {"guidance_scale": 10.01},
            {"guidance_scale": float("nan")},
            {"fps": 0},
            {"fps": 17},
            {"seed": -1},
            {"seed": 2**31},
            {"num_frames": True},
            {"expected_model_fingerprint": "x" * 64},
            {"expected_runtime_fingerprint": "x" * 64},
            {"unexpected": "field"},
        ):
            with self.subTest(override=override), self.assertRaises(ValueError):
                video_generation.GenerateCogVideoXPayload.model_validate({
                    "provider_id": "provider",
                    "model_id": "org/model@" + "a" * 40,
                    "prompt": "scene",
                    "request_id": "request",
                    "conversation_id": "conversation",
                    "expected_model_fingerprint": "b" * 64,
                    "expected_runtime_fingerprint": "c" * 64,
                    **override,
                })

    def test_cogvideox_endpoint_rejects_invalid_frame_sequence_before_provider_lookup(self):
        response = self.client.post(
            "/api/v1/video-generation/generate/cogvideox",
            json={
                "provider_id": "provider",
                "model_id": "org/model@" + "a" * 40,
                "prompt": "scene",
                "request_id": "request",
                "conversation_id": "conversation",
                "expected_model_fingerprint": "b" * 64,
                "expected_runtime_fingerprint": "c" * 64,
                "num_frames": 10,
            },
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "INVALID_COGVIDEOX_FRAME_COUNT",
        )

    def test_video_asset_download_uses_actual_container_extension(self):
        fixtures = (
            (
                "video/mp4",
                b"\x00\x00\x00\x18ftypisom" + b"\x00" * 8,
                ".mp4",
            ),
            (
                "video/x-msvideo",
                b"RIFF" + (20).to_bytes(4, "little") + b"AVI " + b"\x00" * 16,
                ".avi",
            ),
        )
        for media_type, data, extension in fixtures:
            manager = ChatVideoAssetManager()
            asset = manager.create_transient(
                data,
                media_type,
                request_id="request-asset",
                conversation_id="conversation-asset",
                model_id="trusted-video-model",
                duration_seconds=9 / 8,
                width=16,
                height=16,
                fps=8,
                frame_count=9,
            )
            self.app.state.chat_video_asset_manager = manager
            response = self.client.get(
                "/api/v1/video-generation/assets/" + asset["asset_id"],
                params={
                    "request_id": "request-asset",
                    "conversation_id": "conversation-asset",
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["content-type"], media_type)
            self.assertEqual(
                response.headers["content-disposition"],
                f'inline; filename="myagent-generated-video{extension}"',
            )
            self.assertEqual(response.content, data)

    def test_video_progress_is_bound_to_exact_conversation(self):
        app = FastAPI()
        app.include_router(video_generation.router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        app.state.video_generation_progress = {
            "request-1": {
                "conversation_id": "conversation-1",
                "progress_percent": 48,
                "stage": "denoising",
                "status": "running",
            }
        }
        client = TestClient(app)
        response = client.get(
            "/api/v1/video-generation/progress/request-1",
            params={"conversation_id": "conversation-1"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["progress_percent"], 48)
        denied = client.get(
            "/api/v1/video-generation/progress/request-1",
            params={"conversation_id": "another-conversation"},
        )
        self.assertEqual(denied.status_code, 404)

    def test_missing_components_are_downloaded_after_consent(self):
        sources = [{
            "name": "vae", "repo_id": "owner/repo", "revision": "a" * 40,
            "filename": "wan2.2_vae.safetensors",
            "source_path": "split_files/vae/wan2.2_vae.safetensors",
            "sha256": "b" * 64, "size_bytes": 10,
        }]
        url = "/api/v1/video-generation/components"
        start = AsyncMock()
        with patch.object(
            video_generation, "resolve_component_sources", AsyncMock(return_value=sources)
        ), patch.object(video_generation.HuggingFaceDownloadTaskManager, "start", start):
            self.assertEqual(self.client.get(url).json()["missing"], ["vae", "text_encoder"])
            refused = self.client.post(url + "/download", json={"consent": False})
            self.assertEqual(refused.status_code, 422)
            start.assert_not_awaited()
            accepted = self.client.post(url + "/download", json={"consent": True})
            self.assertEqual(accepted.status_code, 202)
        arguments = start.await_args.kwargs
        self.assertTrue(arguments["model_store_root"].startswith(
            str(self.models / "video-components")
        ))
        self.assertTrue(arguments["model_store_root"].endswith("owner--repo--" + "a" * 40))
        self.assertEqual(arguments["expected_sha256"], "b" * 64)

    def test_missing_components_do_not_block_provider_registration(self):
        response = self.client.post(self.url, json={"model_id": MODEL_ID})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["driver_id"], WAN_DRIVER_ID)
        self.assertEqual(
            self.client.get(self.url).json()["providers"][0]["provider_id"],
            response.json()["provider_id"],
        )

    def test_provider_store_persists_opaque_model_identity_without_family_gate(self):
        store = VideoGenerationProviderStore(self.storage.app_state_root)
        model_id = "example/another-video-family:immutable-revision"
        provider = store.add(
            model_id, "Generic video model", driver_id="cogvideox-diffusers"
        )
        self.assertEqual(provider["model_id"], model_id)
        self.assertEqual(provider["driver_id"], "cogvideox-diffusers")
        self.assertTrue(provider["provider_id"].startswith("video-provider-"))
        self.assertEqual(store.list()[0]["driver_id"], "cogvideox-diffusers")

    def test_provider_store_reads_legacy_records_without_driver_identity(self):
        registry = self.state / VideoGenerationProviderStore.FILE_NAME
        registry.write_text(json.dumps({
            "schema_version": 1,
            "providers": [{
                "provider_id": "video-provider-" + "a" * 24,
                "model_id": "legacy/wan-model",
                "display_name": "Legacy Wan",
                "enabled": True,
            }],
        }), encoding="utf-8")
        provider = VideoGenerationProviderStore(self.state).list()[0]
        self.assertIsNone(provider["driver_id"])

    def test_provider_store_binds_and_reloads_verified_identities(self):
        store = VideoGenerationProviderStore(self.state)
        added = store.add("org/model", "Model", driver_id="future-video-driver")
        path = self.state / VideoGenerationProviderStore.FILE_NAME
        self.assertEqual(json.loads(path.read_text())["schema_version"], 2)

        self.assertFalse(store.record_verification(
            added["provider_id"], driver_id="other-driver",
            model_fingerprint="a" * 64, runtime_fingerprint="b" * 64,
        ))
        self.assertTrue(store.record_verification(
            added["provider_id"], driver_id="future-video-driver",
            model_fingerprint="a" * 64, runtime_fingerprint="b" * 64,
        ))

        self.assertEqual(json.loads(path.read_text())["schema_version"], 3)
        reloaded = VideoGenerationProviderStore(self.state).list()[0]
        self.assertEqual(reloaded["verified_model_fingerprint"], "a" * 64)
        self.assertEqual(reloaded["verified_runtime_fingerprint"], "b" * 64)
        listed = self.client.get(self.url).json()["providers"]
        self.assertTrue(listed[0]["generation_verified"])

    def test_add_disable_and_remove(self):
        folder = self.models / "video-components"
        folder.mkdir()
        vae = folder / "wan2.2_vae.safetensors"
        encoder = folder / "umt5-xxl-encoder-Q8_0.gguf"
        vae.write_bytes(b"x")
        encoder.write_bytes(b"x")
        provenance = []
        for role, path in (("vae", vae), ("text_encoder", encoder)):
            provenance.append({
                "role": role,
                "relative_path": path.relative_to(self.models).as_posix(),
                "size_bytes": path.stat().st_size,
            })
        (folder / ".myagent-component-provenance.json").write_text(
            json.dumps({"schema_version": 1, "artifacts": provenance}),
            encoding="utf-8",
        )

        created = self.client.post(self.url, json={"model_id": MODEL_ID})
        self.assertEqual(created.status_code, 201)
        provider_url = f"{self.url}/{created.json()['provider_id']}"
        listed = self.client.get(self.url).json()["providers"]
        self.assertTrue(listed[0]["enabled"] and listed[0]["components_ready"])
        self.assertNotIn("setup_action", created.json())
        self.assertNotIn("setup_action", listed[0])

        disabled = self.client.patch(provider_url, json={"enabled": False})
        self.assertFalse(disabled.json()["enabled"])
        self.assertEqual(self.client.delete(provider_url).status_code, 204)
        self.assertEqual(self.client.get(self.url).json(), {"providers": []})

    def test_wan_registration_reports_missing_components_without_installing(self):
        created = self.client.post(self.url, json={"model_id": MODEL_ID})

        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["setup_action"], "video_components")
        listed = self.client.get(self.url).json()["providers"]
        self.assertEqual(listed[0]["setup_action"], "video_components")
        self.assertFalse((self.models / "video-components").exists())

    def test_vae_downloaded_with_the_model_package_is_reused(self):
        package = self.models / "owner--repo"
        package.mkdir()
        (package / "wan2.2_vae.safetensors").write_bytes(b"x")
        url = "/api/v1/video-generation/components"
        self.assertEqual(self.client.get(url).json()["missing"], ["vae", "text_encoder"])
        payload = b"x"
        (package / ".myagent-package-complete.json").write_text(
            json.dumps({
                "files": [{
                    "filename": "wan2.2_vae.safetensors",
                    "size_bytes": len(payload),
                    "sha256": hashlib.sha256(payload).hexdigest(),
                }]
            }),
            "utf-8",
        )
        self.assertEqual(self.client.get(url).json()["missing"], ["text_encoder"])

    def test_dependency_plan_exposes_only_safe_resolution_reason_code(self):
        with patch(
            "agent.inference.model_dependency_resolver.resolve_dependency_sources",
            AsyncMock(side_effect=ModelDependencyResolutionError("metadata_rate_limited")),
        ):
            response = self.client.get(
                "/api/v1/video-generation/dependencies/plan",
                params={"repo_id": "off-grid-ai/Wan2.2-TI2V-5B-GGUF", "revision": "a" * 40},
            )
        self.assertEqual(response.status_code, 502)
        detail = response.json()["detail"]
        self.assertEqual(detail["code"], "MODEL_DEPENDENCY_RESOLUTION_FAILED")
        self.assertEqual(detail["reason_code"], "metadata_rate_limited")
        self.assertNotIn("exception", detail)

    def test_dependency_plan_returns_none_for_verified_empty_resolution(self):
        with patch(
            "agent.inference.model_dependency_resolver.resolve_dependency_sources",
            AsyncMock(return_value=[]),
        ):
            response = self.client.get(
                "/api/v1/video-generation/dependencies/plan",
                params={"repo_id": "off-grid-ai/Wan2.2-TI2V-5B-GGUF", "revision": "a" * 40},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "none")
        self.assertEqual(response.json()["files"], [])
        self.assertEqual(response.json()["dependency_size_bytes"], 0)

    def test_nested_managed_model_package_path_is_accepted(self):
        package = self.models / "off-grid-ai--Wan2.2-TI2V-5B-GGUF"
        package.mkdir()
        model_path = package / "Wan2.2-TI2V-5B-Q4_K_S.gguf"
        model_path.write_bytes(b"gguf")
        resolved = video_generation._resolve_managed_video_model(str(model_path), self.models)
        self.assertEqual(resolved, model_path.resolve(strict=True))

    def test_model_path_outside_managed_root_is_rejected(self):
        outside = self.state / "outside.gguf"
        outside.write_bytes(b"gguf")
        with self.assertRaises(OSError):
            video_generation._resolve_managed_video_model(str(outside), self.models)

    def test_symlinked_model_file_is_rejected(self):
        target = self.models / "target.gguf"
        target.write_bytes(b"gguf")
        link = self.models / "linked.gguf"
        try:
            link.symlink_to(target)
        except (NotImplementedError, OSError):
            self.skipTest("symlinks are unavailable in this environment")
        with self.assertRaises(OSError):
            video_generation._resolve_managed_video_model(str(link), self.models)

    def test_unknown_model_is_rejected(self):
        response = self.client.post(self.url, json={"model_id": "other.gguf"})
        self.assertEqual(response.status_code, 404)


    def test_capabilities_report_native_only_resolution_support(self):
        response = self.client.get("/api/v1/video-generation/capabilities")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["profile_version"], 1)
        self.assertFalse(body["resolution_presets"]["144p"]["16:9"]["supported"])
        self.assertTrue(body["resolution_presets"]["480p"]["9:16"]["supported"])
        self.assertEqual(body["resolution_presets"]["480p"]["16:9"]["native_aspect_ratio"], "9:5")
        self.assertFalse(body["resolution_presets"]["1080p"]["9:16"]["supported"])
        self.assertTrue(body["resolution_presets"]["1080p"]["1:1"]["supported"])
        self.assertEqual(body["post_processing"], {"resize": False, "upscale": False})
        self.assertEqual(body["compute_backends"]["actual_device_selection"], "unverified")
        self.assertFalse(body["compute_backends"]["runtime_active"])
        self.assertEqual(body["compute_backends"]["runtime_status"], "inactive")
        self.assertFalse(body["compute_backends"]["metal_qualified"])
        self.assertFalse(body["compute_backends"]["ane_qualified"])
        self.assertEqual(
            body["execution_topology"],
            {
                "execution_mode": "single_process_serial_cli",
                "independent_stage_processes_enabled": False,
                "durable_stage_artifact_handoff_enabled": False,
                "cancellation_scope": "generation_process_group",
            },
        )

    def test_compute_backend_policy_does_not_promote_cpu_runtime_to_metal_or_ane(self):
        with patch.object(
            video_generation, "_engine_status", return_value="active"
        ), patch.object(
            video_generation.SystemProfiler, "_metal_support", return_value=True
        ):
            response = self.client.get("/api/v1/video-generation/capabilities")
        self.assertEqual(response.status_code, 200)
        backends = response.json()["compute_backends"]
        self.assertEqual(backends["registered_runtime_target"], "darwin/arm64/cpu/macos-arm64")
        self.assertFalse(backends["cpu_route_enabled"])
        self.assertFalse(backends["cpu_qualified"])
        self.assertEqual(
            backends["cpu_reason_code"],
            "VIDEO_RUNTIME_MODEL_DRIVER_QUALIFICATION_REQUIRED",
        )
        self.assertEqual(backends["metal_host_support"], "supported")
        self.assertEqual(backends["metal_runtime_status"], "cpu_only")
        self.assertFalse(backends["metal_route_enabled"])
        self.assertFalse(backends["metal_qualified"])
        self.assertEqual(backends["metal_reason_code"], "RUNTIME_NOT_BUILT_WITH_METAL")
        self.assertEqual(backends["ane_runtime_status"], "not_implemented")
        self.assertFalse(backends["ane_route_enabled"])
        self.assertFalse(backends["ane_qualified"])
        self.assertEqual(
            backends["ane_reason_code"], "COREML_VIDEO_ADAPTER_NOT_IMPLEMENTED"
        )

    def test_compute_backend_policy_fails_closed_when_metal_host_probe_is_unknown(self):
        with patch.object(
            video_generation, "_engine_status", return_value="active"
        ), patch.object(
            video_generation.SystemProfiler, "_metal_support", return_value=None
        ):
            response = self.client.get("/api/v1/video-generation/capabilities")
        backends = response.json()["compute_backends"]
        self.assertEqual(backends["metal_host_support"], "unknown")
        self.assertFalse(backends["metal_route_enabled"])
        self.assertFalse(backends["metal_qualified"])
        self.assertEqual(backends["metal_reason_code"], "METAL_HOST_SUPPORT_UNKNOWN")

    def test_compute_backend_policy_rejects_explicitly_unsupported_metal_host(self):
        with patch.object(
            video_generation, "_engine_status", return_value="active"
        ), patch.object(
            video_generation.SystemProfiler, "_metal_support", return_value=False
        ):
            response = self.client.get("/api/v1/video-generation/capabilities")
        backends = response.json()["compute_backends"]
        self.assertEqual(backends["metal_host_support"], "unsupported")
        self.assertFalse(backends["metal_route_enabled"])
        self.assertEqual(backends["metal_reason_code"], "METAL_HOST_UNSUPPORTED")

    def _install_wan_package(self):
        revision = "a" * 40
        package = self.models / "off-grid-ai--Wan2.2-TI2V-5B-GGUF"
        package.mkdir()
        primary_name = "Wan2.2-TI2V-5B-Q4_K_S.gguf"
        primary = package / primary_name
        vae = package / WAN_VAE_FILENAME
        primary.write_bytes(b"wan primary model fixture")
        vae.write_bytes(b"wan vae fixture")
        records = []
        source_files = []
        for name, path in ((primary_name, primary), (WAN_VAE_FILENAME, vae)):
            payload = path.read_bytes()
            digest = hashlib.sha256(payload).hexdigest()
            records.append({
                "filename": name,
                "path": str(path),
                "size_bytes": len(payload),
                "sha256": digest,
                "git_sha1": None,
            })
            source_files.append({
                "filename": name,
                "size_bytes": len(payload),
                "sha256": digest,
                "git_sha1": None,
            })
        (package / ".myagent-package.json").write_text(json.dumps({
            "repo_id": WAN_REPOSITORY,
            "revision": revision,
            "package_type": "gguf",
            "model_metadata": {"pipeline_tag": "text-to-video"},
            "files": source_files,
        }), encoding="utf-8")
        (package / ".myagent-package-complete.json").write_text(json.dumps({
            "repo_id": WAN_REPOSITORY,
            "revision": revision,
            "package_type": "gguf",
            "files": records,
            "status": "downloaded_digest_verified_and_gguf_validated",
            "package_complete": True,
        }), encoding="utf-8")
        component_folder = self.models / "video-components" / "umt5-pinned"
        component_folder.mkdir(parents=True)
        encoder = component_folder / UMT5_FILENAME
        encoder_payload = b"umt5 text encoder fixture"
        encoder.write_bytes(encoder_payload)
        (self.models / "video-components" / ".myagent-component-provenance.json").write_text(
            json.dumps({
                "schema_version": 1,
                "artifacts": [{
                    "role": "text_encoder",
                    "repo_id": UMT5_REPOSITORY,
                    "revision": "b" * 40,
                    "filename": UMT5_FILENAME,
                    "source_path": UMT5_FILENAME,
                    "relative_path": encoder.relative_to(self.models).as_posix(),
                    "size_bytes": len(encoder_payload),
                    "sha256": hashlib.sha256(encoder_payload).hexdigest(),
                }],
            }),
            encoding="utf-8",
        )
        return {
            "model_id": MODEL_ID,
            "path": str(primary),
            "source": {
                "kind": "hugging_face",
                "model_id": WAN_REPOSITORY,
                "revision": revision,
                "trust_tier": "user_supplied",
                "artifact_id": primary_name,
            },
        }

    def test_runtime_executable_revalidation_binds_exact_signed_identity(self):
        package = self.storage.runtime_root / "stable-diffusion.cpp" / "2.4.1"
        executable = package / "bin" / "sd-cli"
        executable.parent.mkdir(parents=True)
        executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        executable.chmod(0o755)
        record = SimpleNamespace(
            runtime_id=video_generation.RUNTIME_ID,
            version="2.4.1",
            target=video_generation.WAN_PLATFORM_TARGET,
            active=True,
            candidate_fingerprint="d" * 64,
            package_sha256="b" * 64,
            manifest_sequence=17,
            manifest_sha256="c" * 64,
            package_directory="stable-diffusion.cpp/2.4.1",
            entrypoint="bin/sd-cli",
        )

        class _Registry:
            def __init__(self, root):
                self.root = root

            def list(self):
                return [record]

        identity = VideoRuntimeIdentity(
            runtime_id=video_generation.RUNTIME_ID,
            version="2.4.1",
            target=video_generation.WAN_PLATFORM_TARGET,
            candidate_fingerprint="d" * 64,
            package_sha256="b" * 64,
            manifest_sequence=17,
            manifest_sha256="c" * 64,
        )
        with patch.object(video_generation, "ManagedRuntimeRegistry", _Registry):
            self.assertEqual(
                video_generation._safe_runtime_executable(self.storage, identity),
                executable.resolve(),
            )
            changed_identity = VideoRuntimeIdentity(
                runtime_id=video_generation.RUNTIME_ID,
                version="2.4.1",
                target=video_generation.WAN_PLATFORM_TARGET,
                candidate_fingerprint="e" * 64,
                package_sha256="b" * 64,
                manifest_sequence=17,
                manifest_sha256="c" * 64,
            )
            with self.assertRaises(RuntimeInferenceError) as raised:
                video_generation._safe_runtime_executable(
                    self.storage, changed_identity
                )
        self.assertEqual(raised.exception.reason_code, "VIDEO_RUNTIME_IDENTITY_CHANGED")

    def test_generation_fails_closed_without_runtime_qualification_resolver(self):
        model = self._install_wan_package()
        provider = video_generation._store(self.storage).add(MODEL_ID, "Wan 2.2 TI2V")
        registry = VideoGenerationExecutionRegistry()
        self._register_wan_driver(registry, WanStableDiffusionCppVideoDriver(
            model_resolver=self._resolve_wan_model,
            runtime_resolver_provider=lambda: getattr(
                self.app.state, "video_runtime_compatibility_resolver", None
            ),
        ))
        self.app.state.video_generation_execution_registry = registry
        with patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ):
            response = self.client.post("/api/v1/video-generation/generate", json={
                "provider_id": provider["provider_id"], "model_id": MODEL_ID,
                "prompt": "A quiet mountain lake", "request_id": "request-no-runtime",
                "conversation_id": "conversation-no-runtime", "resource_profile": "quiet",
            })
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
        )

    def _post_wan_generation(self, request_id="request-1", extra_patches=()):
        """Run the Wan Product path with fully faked Runtime and return the response."""
        model = self._install_wan_package()
        provider = video_generation._store(self.storage).add(MODEL_ID, "Wan 2.2 TI2V")
        generated = {
            "bytes": b"RIFF" + (20).to_bytes(4, "little") + b"AVI " + b"\x00" * 16,
            "media_type": "video/x-msvideo", "duration_seconds": 33 / 16,
            "width": 480, "height": 864, "fps": 16, "frame_count": 33,
            "diagnostics": _generation_diagnostics(),
        }
        generation = AsyncMock(return_value=generated)

        class _Scheduler:
            async def execute(self, *, request_id, profile, operation, stage_requirements):
                stage_plan = tuple(
                    VideoStagePlan(
                        item.stage,
                        VideoComputeBackend.CPU,
                        1,
                        None,
                        "CPU_SELECTED_WITH_SCHEDULER_MEMORY_GUARD",
                    )
                    for item in stage_requirements
                )
                return await operation(3 * 60 * 60, "low", 1, stage_plan)

        registry = VideoGenerationExecutionRegistry()
        self._register_wan_driver(registry, WanStableDiffusionCppVideoDriver(
            adapter=SimpleNamespace(generate_video=generation),
            scheduler=_Scheduler(),
            runtime_executable_resolver=lambda _identity: executable,
            model_resolver=self._resolve_wan_model,
            runtime_resolver_provider=lambda: getattr(
                self.app.state, "video_runtime_compatibility_resolver", None
            ),
        ))
        self.app.state.video_generation_execution_registry = registry
        runtime_identity = VideoRuntimeIdentity(
            runtime_id=video_generation.RUNTIME_ID,
            version="2.4.1",
            target=video_generation.WAN_PLATFORM_TARGET,
            candidate_fingerprint="d" * 64,
            package_sha256="b" * 64,
            manifest_sequence=17,
            manifest_sha256="c" * 64,
        )

        class _RuntimeResolver:
            def resolve(self, **kwargs):
                return SimpleNamespace(
                    ready=True, driver_id=WAN_DRIVER_ID,
                    host_target=video_generation.WAN_PLATFORM_TARGET,
                    runtime=runtime_identity, reason_code=None
                )

        self.app.state.video_runtime_compatibility_resolver = _RuntimeResolver()
        executable = self.state / "sd-cli"
        executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        executable.chmod(0o755)
        converted = {
            "bytes": (28).to_bytes(4, "big") + b"ftypisom" + bytes(16),
            "media_type": "video/mp4",
            "extension": ".mp4",
            "inspection": {
                "container": "mp4", "inspection_level": "container_and_timing",
                "frame_decode_status": "unavailable_no_approved_video_decoder",
                "major_brand": "isom", "codec": "avc1", "pixel_format": "yuv420p",
                "bit_depth": 8, "codec_profile": "High", "decoded_frame_count": None,
                "timestamp_start_seconds": 0.0, "timestamp_end_seconds": 2.0,
                "timestamp_interval_seconds": 1 / 16, "timestamp_monotonic": True,
                "fps": 16.0, "duration_seconds": 33 / 16,
                "mean_luma": None, "mean_luma_variance": None, "mean_red": None,
                "mean_green": None, "mean_blue": None, "mean_red_variance": None,
                "mean_green_variance": None, "mean_blue_variance": None,
                "near_uniform_frame_count": None, "near_uniform_ratio": None,
                "blank_frame_count": None, "visual_content_signal": "unavailable",
            },
            "post_processing": "transcoded",
        }
        transcoding = AsyncMock(return_value=converted)
        with ExitStack() as extra, patch.dict("os.environ", {"MYAGENT_VIDEO_RESERVED_CPU_CORES": "1"}), patch.object(
            video_generation, "_inventory_models",
            AsyncMock(return_value=[model]),
        ), patch.object(
            wan_video_product,
            "transcode_video_output", new=transcoding,
        ), patch.object(
            video_generation.SystemProfiler, "_memory_bytes",
            return_value=(16 * 1024**3, 12 * 1024**3),
        ), patch.object(
            video_generation.SystemProfiler, "_thermal_pressure",
            return_value="normal",
        ), patch.object(
            video_generation.SystemProfiler, "_physical_cpu_count",
            return_value=2,
        ):
            for extra_patch in extra_patches:
                extra.enter_context(extra_patch)
            response = self.client.post("/api/v1/video-generation/generate", json={
                "provider_id": provider["provider_id"], "model_id": MODEL_ID,
                "prompt": "A quiet mountain lake", "request_id": request_id,
                "conversation_id": "conversation-1", "resource_profile": "quiet",
            })
        return response, generation, transcoding

    def test_generation_returns_typed_effective_profile_and_asset_metadata(self):
        response, generation, transcoding = self._post_wan_generation()
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["driver_id"], WAN_DRIVER_ID)
        self.assertEqual(body["generation_profile"]["schema_version"], 1)
        self.assertEqual(body["generation_profile"]["native_width"], 480)
        self.assertEqual(body["asset"]["generation_profile"]["frame_count"], 33)
        self.assertEqual(body["asset"]["duration_seconds"], 33 / 16)
        self.assertFalse(body["asset"]["saved"])
        self.assertEqual(body["asset"]["media_type"], "video/mp4")
        self.assertEqual(body["diagnostics"]["post_processing"], "transcoded")
        self.assertEqual(body["diagnostics"]["output_inspection"]["bit_depth"], 8)
        self.assertEqual(transcoding.await_args.kwargs["output_container"], "mp4")
        self.assertEqual(transcoding.await_args.kwargs["output_codec"], "h264")
        self.assertEqual(body["generation_profile"]["resource_profile"], "quiet")
        self.assertEqual(body["diagnostics"]["planned_backend"], "cpu")
        self.assertEqual(body["diagnostics"]["actual_backend_status"], "unverified")
        self.assertEqual(body["diagnostics"]["device_selection_status"], "unverified")
        self.assertIsNone(body["diagnostics"]["output_inspection"]["decoded_frame_count"])
        self.assertEqual(
            body["asset"]["generation_diagnostics"]["output_inspection"]["visual_content_signal"],
            "unavailable",
        )
        self.assertEqual(
            body["asset"]["generation_diagnostics"]["source_output_inspection"]["visual_content_signal"],
            "gray_near_uniform",
        )
        self.assertEqual(generation.await_args.kwargs["process_priority"], "low")
        self.assertEqual(generation.await_args.kwargs["cpu_threads"], 1)
        stage_plan = generation.await_args.kwargs["stage_plan"]
        self.assertEqual(
            [item.stage.value for item in stage_plan],
            [
                "model_load",
                "text_encoding",
                "latent_initialization",
                "denoising",
                "frame_decode",
                "video_encoding",
            ],
        )
        self.assertTrue(all(item.backend.value == "cpu" for item in stage_plan))
        self.assertTrue(all(
            item.reason_code == "CPU_SELECTED_WITH_SCHEDULER_MEMORY_GUARD"
            for item in stage_plan
        ))
        self.assertEqual(generation.await_args.kwargs["timeout_seconds"], 3 * 60 * 60)

    def test_unexpected_asset_publication_error_leaves_terminal_progress_record(self):
        class _Unexpected(Exception):
            pass

        with self.assertRaises(_Unexpected):
            self._post_wan_generation(
                "request-publish-failure",
                extra_patches=(
                    patch.object(
                        wan_video_product,
                        "_publish_product_video",
                        AsyncMock(side_effect=_Unexpected("private detail")),
                    ),
                ),
            )
        record = self.app.state.video_generation_progress["request-publish-failure"]
        self.assertEqual(record["status"], "failed")
        self.assertEqual(record["stage"], "internal_error")

    def test_generation_payload_enforces_numeric_schema_bounds(self):
        base = {
            "provider_id": "provider", "model_id": MODEL_ID, "prompt": "scene",
            "request_id": "request", "conversation_id": "conversation",
        }
        invalid_values = (
            {"duration_frames": 4}, {"duration_frames": 122},
            {"duration_frames": True}, {"fps": 0}, {"fps": 25}, {"fps": 16.0},
            {"cfg_scale": 0.99}, {"cfg_scale": 10.01},
            {"seed": -1}, {"seed": 2**31}, {"seed": True},
            {"profile_version": True}, {"negative_prompt": "x" * 1001},
            {"resource_profile": "turbo"},
            {"output_container": "avi", "output_codec": "h264"},
            {"output_container": "mp4", "output_codec": "mjpeg"},
        )
        for override in invalid_values:
            with self.subTest(override=override):
                response = self.client.post(
                    "/api/v1/video-generation/generate", json={**base, **override},
                )
                self.assertEqual(response.status_code, 422)

    def test_capabilities_publish_bounded_resource_profiles(self):
        response = self.client.get("/api/v1/video-generation/capabilities")
        self.assertEqual(response.status_code, 200)
        profiles = response.json()["resource_profiles"]
        self.assertEqual(set(profiles), {"balanced", "performance", "quiet"})
        self.assertEqual(profiles["balanced"]["max_concurrent_generations"], 1)
        output_formats = response.json()["output_formats"]
        self.assertEqual(output_formats["mp4"], ["h264", "h265_main10"])
        self.assertEqual(output_formats["avi"], ["mjpeg"])
        self.assertNotIn("reserve_ratio", profiles["balanced"])
        self.assertNotIn("minimum_free_bytes", profiles["balanced"])

    def test_generation_rejects_invalid_resource_profile(self):
        response = self.client.post("/api/v1/video-generation/generate", json={
            "provider_id": "provider", "model_id": MODEL_ID, "prompt": "scene",
            "request_id": "request", "conversation_id": "conversation",
            "resource_profile": "unbounded",
        })
        self.assertEqual(response.status_code, 422)

    def test_generation_payload_rejects_non_finite_cfg_values(self):
        base = {
            "provider_id": "provider", "model_id": MODEL_ID, "prompt": "scene",
            "request_id": "request", "conversation_id": "conversation",
        }
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                video_generation.GenerateVideoPayload.model_validate({
                    **base, "cfg_scale": value,
                })

    def test_generation_payload_preserves_version_one_defaults(self):
        payload = video_generation.GenerateVideoPayload.model_validate({
            "provider_id": "provider", "model_id": MODEL_ID, "prompt": "scene",
            "request_id": "request", "conversation_id": "conversation",
        })
        self.assertEqual(payload.profile_version, 1)
        self.assertEqual(payload.output_container, "mp4")
        self.assertEqual(payload.output_codec, "h264")
        self.assertEqual(payload.resolution_preset, "480p")
        self.assertEqual(payload.aspect_ratio, "9:16")
        self.assertEqual(payload.duration_frames, 33)
        self.assertEqual(payload.fps, 16)
        self.assertEqual(payload.detail_preset, "standard")
        self.assertEqual(payload.cfg_scale, 6.0)
        self.assertEqual(payload.seed, 42)
        self.assertEqual(payload.negative_prompt, "")
        self.assertEqual(payload.resource_profile, "balanced")

    def test_cancel_video_task_waits_for_owned_task_cleanup(self):
        async def exercise():
            started = asyncio.Event()
            cleaned = asyncio.Event()

            async def generation():
                started.set()
                try:
                    await asyncio.Event().wait()
                finally:
                    cleaned.set()

            task = asyncio.create_task(generation())
            await started.wait()
            await video_generation._cancel_video_task(task)
            self.assertTrue(task.cancelled())
            self.assertTrue(cleaned.is_set())

        asyncio.run(exercise())

    def test_capabilities_distinguish_unavailable_runtime_registry(self):
        with patch.object(
            video_generation.ManagedRuntimeRegistry, "list",
            side_effect=video_generation.ManagedRuntimeRegistryError("registry_unavailable"),
        ):
            response = self.client.get("/api/v1/video-generation/capabilities")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["compute_backends"]["runtime_active"])
        self.assertEqual(response.json()["compute_backends"]["runtime_status"], "unavailable")

    def test_generation_rejects_unknown_profile_version(self):
        response = self.client.post("/api/v1/video-generation/generate", json={
            "provider_id": "provider", "model_id": MODEL_ID, "prompt": "scene",
            "request_id": "request", "conversation_id": "conversation",
            "profile_version": 2,
        })
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_VIDEO_GENERATION_PROFILE")

    def test_generation_rejects_wan_invalid_frame_count(self):
        response = self.client.post("/api/v1/video-generation/generate", json={
            "provider_id": "provider", "model_id": MODEL_ID, "prompt": "scene",
            "request_id": "request", "conversation_id": "conversation",
            "duration_frames": 32,
        })
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "INVALID_VIDEO_GENERATION_PROFILE")

    def test_generation_rejects_resolution_that_requires_missing_upscaler(self):
        response = self.client.post("/api/v1/video-generation/generate", json={
            "provider_id": "provider", "model_id": MODEL_ID, "prompt": "scene",
            "request_id": "request", "conversation_id": "conversation",
            "resolution_preset": "1080p",
        })
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "VIDEO_PROFILE_REQUIRES_UNAVAILABLE_POSTPROCESSING",
        )


    def test_inspection_response_accepts_metadata_only_mp4_measurements(self):
        inspection = video_generation.VideoOutputInspectionResponse.model_validate({
            "container": "mp4",
            "inspection_level": "container_and_timing",
            "frame_decode_status": "unavailable_no_approved_video_decoder",
            "major_brand": "isom",
            "codec": "avc1",
            "decoded_frame_count": None,
            "timestamp_start_seconds": 0.0,
            "timestamp_end_seconds": 1.0,
            "timestamp_interval_seconds": 0.125,
            "timestamp_monotonic": True,
            "fps": 8.0,
            "duration_seconds": 1.125,
            "mean_luma": None,
            "mean_luma_variance": None,
            "mean_red": None,
            "mean_green": None,
            "mean_blue": None,
            "mean_red_variance": None,
            "mean_green_variance": None,
            "mean_blue_variance": None,
            "near_uniform_frame_count": None,
            "near_uniform_ratio": None,
            "blank_frame_count": None,
            "visual_content_signal": "unavailable",
        })
        self.assertEqual(inspection.container, "mp4")
        self.assertIsNone(inspection.decoded_frame_count)
        self.assertEqual(inspection.visual_content_signal, "unavailable")


    def test_provider_listing_uses_fallback_for_inventory_unavailable_503(self):
        from agent.inference.cogvideox_video_driver import COGVIDEOX_DRIVER_ID

        provider = video_generation._store(self.storage).add(
            "org/cogvideox@revision", "CogVideoX", driver_id=COGVIDEOX_DRIVER_ID
        )
        with patch.object(
            video_generation,
            "_inventory_models",
            AsyncMock(side_effect=HTTPException(status_code=503, detail={"code": "INVENTORY_UNAVAILABLE"})),
        ):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200, response.text)
        listed = response.json()["providers"]
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["provider_id"], provider["provider_id"])
        self.assertEqual(listed[0]["driver_id"], COGVIDEOX_DRIVER_ID)
        self.assertTrue(listed[0]["driver_candidate"])

    def test_provider_listing_propagates_non_service_unavailable_http_errors(self):
        with patch.object(
            video_generation,
            "_inventory_models",
            AsyncMock(side_effect=HTTPException(
                status_code=500, detail={"code": "INVENTORY_INTERNAL_ERROR"}
            )),
        ):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json()["detail"]["code"],
            "INVENTORY_INTERNAL_ERROR",
        )

    def test_provider_listing_does_not_swallow_unexpected_inventory_errors(self):
        with patch.object(
            video_generation,
            "_inventory_models",
            AsyncMock(side_effect=RuntimeError("unexpected inventory failure")),
        ), self.assertRaisesRegex(RuntimeError, "unexpected inventory failure"):
            self.client.get(self.url)


    def test_generic_managed_driver_dispatch_accepts_new_registered_product_adapter(self):
        driver_id = "future-test-video-driver"

        class FutureVideoDriver:
            runtime_id = "future-test-runtime"
            descriptor = VideoGenerationDriverDescriptor(
                driver_id=driver_id,
                runtime_id=runtime_id,
                architectures=("future-architecture",),
                tasks=("video_generation",),
                modes=("text_to_video",),
                artifact_formats=("future-format",),
                artifact_roles=("primary_model",),
                host_targets=(RuntimeInferenceHostTarget(
                    "linux", "x86_64", "generic", "cpu",
                ),),
                parameter_names=("quality",),
            )

            def supports(self, _request):
                return True

            async def execute(self, _request):
                raise AssertionError("Product adapter dispatch test must not execute inference")

            def normalize_product_parameters(self, parameters):
                if set(parameters) - {"quality"}:
                    raise ValueError("future_parameters_invalid")
                return {"quality": parameters.get("quality", "standard")}

        received = {}
        async def execute_product(common, parameters, request_context):
            received["common"] = dict(common)
            received["parameters"] = dict(parameters)
            received["request_context"] = request_context
            return {"status": "completed", "model_id": common["model_id"]}

        registry = self.app.state.video_generation_execution_registry
        registry.register(FutureVideoDriver())
        registry.register_product_executor(driver_id, execute_product)
        provider = video_generation._store(self.storage).add(
            MODEL_ID, "Future model", driver_id=driver_id,
        )
        response = self.client.post(
            "/api/v1/video-generation/generate/driver",
            json={
                "provider_id": provider["provider_id"],
                "model_id": MODEL_ID,
                "driver_id": driver_id,
                "prompt": "A cinematic landscape",
                "request_id": "request",
                "conversation_id": "conversation",
                "expected_model_fingerprint": "a" * 64,
                "expected_runtime_fingerprint": "b" * 64,
                "parameters": {"quality": "high"},
            },
        )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["driver_id"], driver_id)
        self.assertEqual(received["parameters"], {"quality": "high"})
        self.assertEqual(received["common"]["provider_id"], provider["provider_id"])
        self.assertIsNotNone(received["request_context"])
        stored = video_generation._store(self.storage).list()[0]
        self.assertEqual(stored["verified_model_fingerprint"], "a" * 64)
        self.assertEqual(stored["verified_runtime_fingerprint"], "b" * 64)

    def test_generic_managed_driver_dispatch_uses_exact_envelope_and_cog_adapter(self):
        from agent.inference.cogvideox_video_driver import COGVIDEOX_DRIVER_ID

        generated = {
            "status": "completed",
            "asset": {"asset_id": "vid_0123456789abcdef0123456789abcdef"},
            "saved": False,
            "provider_id": "provider",
            "model_id": "org/model@revision",
            "generation_enabled": True,
            "generation_profile": {"architecture": "cogvideox_t2v"},
        }
        from agent.inference.cogvideox_video_driver import (
            CogVideoXDiffusersVideoDriver,
        )
        cogvideox_driver = CogVideoXDiffusersVideoDriver()
        self.composition.register_driver(cogvideox_driver)
        self.product_service.register_product_driver(
            self.composition.registry,
            COGVIDEOX_DRIVER_ID,
            cogvideox_driver.build_product_payload,
            cogvideox_driver.execute_product,
        )
        provider = video_generation._store(self.storage).add(
            "org/model@revision", "CogVideoX", driver_id=COGVIDEOX_DRIVER_ID
        )
        with patch.object(
            cogvideox_video_product,
            "execute_cogvideox_product_generation",
            new=AsyncMock(return_value=generated),
        ) as execute:
            response = self.client.post(
                "/api/v1/video-generation/generate/driver",
                json={
                    "provider_id": provider["provider_id"],
                    "model_id": "org/model@revision",
                    "driver_id": COGVIDEOX_DRIVER_ID,
                    "prompt": "A cinematic landscape",
                    "request_id": "request",
                    "conversation_id": "conversation",
                    "expected_model_fingerprint": "a" * 64,
                    "expected_runtime_fingerprint": "b" * 64,
                    "parameters": {
                        "num_frames": 49,
                        "num_inference_steps": 25,
                        "guidance_scale": 6.0,
                        "fps": 8,
                        "seed": 0,
                    },
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["driver_id"], COGVIDEOX_DRIVER_ID)
        driver_payload = execute.await_args.args[0]
        self.assertEqual(driver_payload.num_frames, 49)
        self.assertEqual(driver_payload.num_inference_steps, 25)
        self.assertEqual(
            driver_payload.expected_model_fingerprint, "a" * 64
        )

    def test_generic_managed_driver_rejects_parameters_outside_driver_schema(self):
        provider = video_generation._store(self.storage).add(
            MODEL_ID, "Wan", driver_id=WAN_DRIVER_ID
        )
        with patch.object(
            video_generation, "generate_video", new=AsyncMock()
        ) as execute:
            response = self.client.post(
                "/api/v1/video-generation/generate/driver",
                json={
                    "provider_id": provider["provider_id"],
                    "model_id": MODEL_ID,
                    "driver_id": WAN_DRIVER_ID,
                    "prompt": "A cinematic landscape",
                    "request_id": "request",
                    "conversation_id": "conversation",
                    "expected_model_fingerprint": "a" * 64,
                    "expected_runtime_fingerprint": "b" * 64,
                    "parameters": {"untrusted_runtime_flag": True},
                },
            )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"], "VIDEO_DRIVER_PARAMETERS_INVALID"
        )
        execute.assert_not_awaited()

    def test_generic_managed_driver_dispatch_preserves_wan_profile_and_fingerprints(self):
        generated = {
            "status": "completed",
            "asset": {"asset_id": "vid_0123456789abcdef0123456789abcdef"},
            "saved": False,
            "provider_id": "provider",
            "model_id": MODEL_ID,
            "generation_enabled": True,
            "generation_profile": {"architecture": "wan22_ti2v"},
        }
        provider = video_generation._store(self.storage).add(
            MODEL_ID, "Wan", driver_id=WAN_DRIVER_ID
        )
        with patch.object(
            wan_video_product,
            "execute_wan_product_generation",
            new=AsyncMock(return_value=generated),
        ) as execute:
            response = self.client.post(
                "/api/v1/video-generation/generate/driver",
                json={
                    "provider_id": provider["provider_id"],
                    "model_id": MODEL_ID,
                    "driver_id": WAN_DRIVER_ID,
                    "prompt": "A cinematic landscape",
                    "request_id": "request",
                    "conversation_id": "conversation",
                    "expected_model_fingerprint": "a" * 64,
                    "expected_runtime_fingerprint": "b" * 64,
                    "parameters": {
                        "profile_version": 1,
                        "resolution_preset": "480p",
                        "aspect_ratio": "9:16",
                        "duration_frames": 33,
                        "fps": 16,
                        "detail_preset": "standard",
                        "cfg_scale": 6.0,
                        "seed": 42,
                        "negative_prompt": "",
                        "resource_profile": "balanced",
                        "output_container": "mp4",
                        "output_codec": "h264",
                    },
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["driver_id"], WAN_DRIVER_ID)
        driver_payload = execute.await_args.args[0]
        self.assertEqual(driver_payload.resolution_preset, "480p")
        self.assertEqual(
            driver_payload.expected_model_fingerprint, "a" * 64
        )
        self.assertEqual(
            driver_payload.expected_runtime_fingerprint, "b" * 64
        )
        self.assertIsInstance(
            execute.await_args.kwargs["dependencies"],
            video_generation.VideoGenerationProductDependencies,
        )

    def test_generic_managed_driver_dispatch_rejects_provider_driver_drift(self):
        from agent.inference.cogvideox_video_driver import COGVIDEOX_DRIVER_ID

        provider = video_generation._store(self.storage).add(
            "org/model@revision", "CogVideoX", driver_id=COGVIDEOX_DRIVER_ID
        )
        with patch.object(
            video_generation, "generate_video", new=AsyncMock()
        ) as execute:
            response = self.client.post(
                "/api/v1/video-generation/generate/driver",
                json={
                    "provider_id": provider["provider_id"],
                    "model_id": "org/model@revision",
                    "driver_id": WAN_DRIVER_ID,
                    "prompt": "A cinematic landscape",
                    "request_id": "request",
                    "conversation_id": "conversation",
                    "expected_model_fingerprint": "a" * 64,
                    "expected_runtime_fingerprint": "b" * 64,
                    "parameters": {},
                },
            )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"], "VIDEO_PROVIDER_DRIVER_CHANGED"
        )
        execute.assert_not_awaited()


class VideoGenerationApiCancellationTests(unittest.IsolatedAsyncioTestCase):
    async def test_api_cancel_adapter_survives_repeated_waiter_cancellation(self):
        started = asyncio.Event()
        cancellation_started = asyncio.Event()
        allow_exit = asyncio.Event()

        async def request_work():
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cancellation_started.set()
                await allow_exit.wait()

        task = asyncio.create_task(request_work())
        cleanup = asyncio.create_task(video_generation._cancel_video_task(task))
        await started.wait()
        cleanup.cancel()
        await cancellation_started.wait()
        cleanup.cancel()
        await asyncio.sleep(0)
        self.assertFalse(cleanup.done())
        self.assertFalse(task.done())

        allow_exit.set()
        with self.assertRaises(asyncio.CancelledError):
            await cleanup

        self.assertTrue(task.done())
        self.assertTrue(cleanup.done())



if __name__ == "__main__":
    unittest.main()
