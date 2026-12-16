import asyncio
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.comfyui_video_driver import ComfyUIVideoDriver
from agent.inference.managed_storage import ManagedInferenceStorage
from agent.inference.runtime_inference_adapters import RuntimeInferenceHostTarget
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoExecutionResult,
    VideoGenerationDriverDescriptor,
    VideoGenerationExecutionRegistry,
    VideoGenerationProductResult,
    VideoModelArtifact,
    VideoModelIdentity,
    VideoRuntimeIdentity,
)
from agent.inference.video_generation_product_service import (
    VideoGenerationProductService,
)
from agent.inference.video_generation_providers import VideoGenerationProviderStore
from api import video_generation
from api.local_client_auth import require_local_desktop_client

_COMFYUI_INVENTORY_MODELS = video_generation._comfyui_inventory_models

MODEL_ID = "publisher/video-model"


class _ComfyUIDriver:
    def __init__(self, host, *, modes=("*",)):
        self.runtime_id = "comfyui-local"
        self.descriptor = VideoGenerationDriverDescriptor(
            driver_id="comfyui-universal-video",
            runtime_id=self.runtime_id,
            architectures=("*",),
            tasks=("video_generation",),
            modes=modes,
            artifact_formats=("*",),
            artifact_roles=("*",),
            host_targets=(host,),
            parameter_names=("*",),
        )

    def supports(self, request):
        return self.descriptor.matches(request)

    async def execute(self, request):
        return VideoExecutionResult(
            runtime_id=request.runtime_id,
            model=request.model,
            media_type="video/mp4",
            data=b"\x00\x00\x00\x18ftypisom0000",
            width=640,
            height=360,
            frame_count=24,
            fps=24.0,
            driver_id=self.descriptor.driver_id,
            host_target=request.host_target,
            artifact_fingerprint=request.artifact_fingerprint,
            diagnostics={
                "workflow_id": "family-neutral.video.v1",
                "workflow_fingerprint": "d" * 64,
                "catalog_fingerprint": "e" * 64,
            },
            runtime_identity=request.runtime_identity,
        )

    def finalize_product_result(self, request, result, generation_profile):
        diagnostics = dict(result.diagnostics or {})
        duration = result.frame_count / result.fps
        profile = dict(generation_profile)
        profile.update({
            "schema_version": 1,
            "architecture": request.model.architecture,
            "task": request.model.task,
            "model_fingerprint": request.model.fingerprint,
            "runtime_id": request.runtime_id,
            "runtime_fingerprint": request.runtime_identity.candidate_fingerprint,
            "mode": request.mode,
            "native_width": result.width,
            "native_height": result.height,
            "fps": int(result.fps),
            "frame_count": result.frame_count,
            "duration_seconds": duration,
            "parameters": dict(request.parameters),
            "workflow_id": diagnostics.get("workflow_id"),
            "workflow_fingerprint": diagnostics.get("workflow_fingerprint"),
            "catalog_fingerprint": diagnostics.get("catalog_fingerprint"),
        })
        return VideoGenerationProductResult(
            data=result.data,
            media_type=result.media_type,
            width=result.width,
            height=result.height,
            frame_count=result.frame_count,
            fps=result.fps,
            duration_seconds=duration,
            generation_profile=profile,
            diagnostics=diagnostics,
        )


class ComfyUIVideoGenerationApiTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        state_root = root / "state"
        model_root = root / "models"
        state_root.mkdir()
        model_root.mkdir()
        self.storage = ManagedInferenceStorage(
            state_root, root / "runtimes", model_root
        )
        self.model_path = model_root / "model.safetensors"
        self.model_path.write_bytes(b"managed-model-fixture")
        self.host = RuntimeInferenceHostTarget(
            "linux", "x86_64", "generic", "cpu"
        )
        self.runtime = VideoRuntimeIdentity(
            runtime_id="comfyui-local",
            version="0.46.4",
            target=PlatformTarget("linux", "x86_64", "cpu", "generic"),
            candidate_fingerprint="e" * 64,
            package_sha256="b" * 64,
            manifest_sequence=1,
            manifest_sha256="c" * 64,
        )
        self.model = VideoModelIdentity(
            MODEL_ID, "revision-1", "video_architecture",
            "video_generation", "safetensors",
            "d" * 64,
        )
        self.model_record = {
            "model_id": MODEL_ID,
            "architecture": "video_architecture",
            "format": "safetensors",
            "task": "video_generation",
            "path": str(self.model_path),
            "size_bytes": self.model_path.stat().st_size,
            "display_name": "Managed video model",
        }
        self.registry = VideoGenerationExecutionRegistry()
        self.registry.register(_ComfyUIDriver(self.host))
        self.asset_manager = Mock()
        self.asset_manager.create_transient.return_value = {"asset_id": "asset-1"}
        self.patches = [
            patch.object(video_generation, "_storage", return_value=self.storage),
            patch.object(
                video_generation, "_comfyui_inventory_models",
                new=AsyncMock(return_value=[self.model_record]),
            ),
            patch.object(
                video_generation, "_video_assets",
                return_value=self.asset_manager,
            ),
        ]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

        app = FastAPI()
        app.include_router(video_generation.router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        app.state.video_generation_execution_registry = self.registry
        app.state.comfyui_video_request_factory = self._request_factory
        app.state.comfyui_video_readiness_resolver = self._readiness
        self.app = app
        self.client = TestClient(app)
        self.providers = VideoGenerationProviderStore(self.storage.app_state_root)

    def _readiness(self, model, *, mode="text_to_video", parameters=None):
        if parameters is None:
            parameters = [{
                "name": "frames", "label": "Frames", "type": "integer",
                "default": 24, "minimum": 8, "maximum": 121, "step": 8,
            }]
        return {
            "ready": True,
            "driver_id": "comfyui-universal-video",
            "architecture": model["architecture"],
            "mode": mode,
            "driver_preflight": {
                "title": "Universal ComfyUI video workflow",
                "mode": mode,
                "summary": "Catalog-resolved video workflow.",
                "parameters": parameters,
            },
            "package_ready": True,
            "runtime_ready": True,
            "runtime_id": "comfyui-local",
            "model_fingerprint": "d" * 64,
            "runtime_fingerprint": "e" * 64,
            "reason_code": None,
        }

    def _request_factory(
        self, model_record, *, request_id, mode, prompt, parameters,
        progress_callback,
    ):
        data = self.model_path.read_bytes()
        return VideoExecutionRequest(
            request_id=request_id,
            runtime_id=self.runtime.runtime_id,
            host_target=self.host,
            model=self.model,
            mode=mode,
            prompt=prompt,
            parameters=parameters,
            artifacts=(VideoModelArtifact(
                "primary_model",
                self.model_path,
                len(data),
                hashlib.sha256(data).hexdigest(),
                self.storage.model_root,
            ),),
            timeout_seconds=120,
            runtime_identity=self.runtime,
            progress_callback=progress_callback,
        )

    def test_provider_registration_and_catalogued_generation_asset_delivery(self):
        provider_response = self.client.post(
            "/api/v1/video-generation/providers",
            json={"model_id": MODEL_ID, "driver_id": "comfyui-universal-video"},
        )
        self.assertEqual(provider_response.status_code, 201)
        provider = provider_response.json()
        self.assertEqual(provider["driver_id"], "comfyui-universal-video")

        readiness = self.client.get(
            f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
        )
        self.assertEqual(readiness.status_code, 200, readiness.text)
        self.assertTrue(readiness.json()["ready"])

        response = self.client.post(
            "/api/v1/video-generation/generate/comfyui",
            json={
                "provider_id": provider["provider_id"],
                "model_id": MODEL_ID,
                "mode": "text_to_video",
                "prompt": "A moving landscape",
                "request_id": "request-1",
                "conversation_id": "conversation-1",
                "expected_model_fingerprint": "d" * 64,
                "expected_runtime_fingerprint": "e" * 64,
                "parameters": {"frames": 24, "seed": 17},
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["status"], "completed")
        self.assertEqual(body["asset"]["asset_id"], "asset-1")
        self.assertEqual(
            body["generation_profile"]["workflow_id"],
            "family-neutral.video.v1",
        )
        self.asset_manager.create_transient.assert_called_once()

    def test_generation_rejects_duplicate_active_request_id_without_mutation(self):
        provider = self.providers.add(
            MODEL_ID, "Managed video model",
            driver_id="comfyui-universal-video",
        )
        active_record = {
            "request_id": "duplicate-request",
            "conversation_id": "conversation-1",
            "status": "running",
            "updated_at": 1.0,
        }
        self.app.state.video_generation_progress = {
            "duplicate-request": active_record,
        }

        response = self.client.post(
            "/api/v1/video-generation/generate/comfyui",
            json={
                "provider_id": provider["provider_id"],
                "model_id": MODEL_ID,
                "mode": "text_to_video",
                "prompt": "A moving landscape",
                "request_id": "duplicate-request",
                "conversation_id": "conversation-1",
                "expected_model_fingerprint": "d" * 64,
                "expected_runtime_fingerprint": "e" * 64,
                "parameters": {"frames": 24},
            },
        )

        self.assertEqual(response.status_code, 409, response.text)
        self.assertIs(
            self.app.state.video_generation_progress["duplicate-request"],
            active_record,
        )
        self.assertEqual(len(self.app.state.video_generation_progress), 1)

    def test_generation_capacity_rejects_without_evicting_active_requests(self):
        provider = self.providers.add(
            MODEL_ID, "Managed video model",
            driver_id="comfyui-universal-video",
        )
        active_records = {
            f"active-{index}": {
                "request_id": f"active-{index}",
                "conversation_id": "conversation",
                "status": "running",
                "updated_at": float(index),
            }
            for index in range(64)
        }
        self.app.state.video_generation_progress = dict(active_records)

        response = self.client.post(
            "/api/v1/video-generation/generate/comfyui",
            json={
                "provider_id": provider["provider_id"],
                "model_id": MODEL_ID,
                "mode": "text_to_video",
                "prompt": "A moving landscape",
                "request_id": "new-request",
                "conversation_id": "conversation-new",
                "expected_model_fingerprint": "d" * 64,
                "expected_runtime_fingerprint": "e" * 64,
                "parameters": {"frames": 24},
            },
        )

        self.assertEqual(response.status_code, 429, response.text)
        self.assertEqual(
            set(self.app.state.video_generation_progress),
            set(active_records),
        )
        self.assertNotIn("new-request", self.app.state.video_generation_progress)

    def test_readiness_accepts_non_t2v_mode_from_wildcard_driver(self):
        provider = self.providers.add(
            MODEL_ID, "Managed video model",
            driver_id="comfyui-universal-video",
        )
        self.app.state.comfyui_video_readiness_resolver = lambda model: self._readiness(
            model, mode="image_to_video", parameters=[],
        )

        response = self.client.get(
            f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
        )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["ready"])
        self.assertEqual(response.json()["mode"], "image_to_video")
        self.assertEqual(response.json()["driver_preflight"]["parameters"], [])

    def test_readiness_rejects_mode_outside_registered_driver_descriptor(self):
        provider = self.providers.add(
            MODEL_ID, "Managed video model",
            driver_id="comfyui-universal-video",
        )
        restricted_registry = VideoGenerationExecutionRegistry()
        restricted_registry.register(
            _ComfyUIDriver(self.host, modes=("text_to_video",))
        )
        self.app.state.video_generation_execution_registry = restricted_registry
        self.app.state.comfyui_video_readiness_resolver = lambda model: self._readiness(
            model, mode="image_to_video",
        )

        response = self.client.get(
            f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
        )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertFalse(response.json()["ready"])
        self.assertEqual(
            response.json()["reason_code"],
            "COMFYUI_VIDEO_READINESS_RESPONSE_INVALID",
        )

    def test_readiness_rejects_preflight_parameters_outside_driver_descriptor(self):
        provider = self.providers.add(
            MODEL_ID, "Managed video model",
            driver_id="comfyui-universal-video",
        )
        restricted = _ComfyUIDriver(self.host)
        restricted.descriptor = VideoGenerationDriverDescriptor(
            driver_id=restricted.descriptor.driver_id,
            runtime_id=restricted.descriptor.runtime_id,
            architectures=restricted.descriptor.architectures,
            tasks=restricted.descriptor.tasks,
            modes=restricted.descriptor.modes,
            artifact_formats=restricted.descriptor.artifact_formats,
            artifact_roles=restricted.descriptor.artifact_roles,
            host_targets=restricted.descriptor.host_targets,
            parameter_names=("frames",),
        )
        restricted_registry = VideoGenerationExecutionRegistry()
        restricted_registry.register(restricted)
        self.app.state.video_generation_execution_registry = restricted_registry
        self.app.state.comfyui_video_readiness_resolver = lambda model: self._readiness(
            model,
            parameters=[
                {"name": "frames", "type": "integer"},
                {"name": "unregistered_parameter", "type": "number"},
            ],
        )

        response = self.client.get(
            f"/api/v1/video-generation/providers/{provider['provider_id']}/readiness"
        )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertFalse(response.json()["ready"])
        self.assertEqual(
            response.json()["reason_code"],
            "COMFYUI_VIDEO_READINESS_RESPONSE_INVALID",
        )

    def test_canonical_inventory_projection_requires_pinned_managed_video_artifact(self):
        revision = "f" * 40
        managed_inventory = {
            "models": [{
                "model_id": MODEL_ID,
                "source": {
                    "kind": "hugging_face",
                    "model_id": MODEL_ID,
                    "revision": revision,
                    "artifact_id": "weights.safetensors",
                    "trust_tier": "user_supplied",
                },
                "path": str(self.model_path),
                "size_bytes": self.model_path.stat().st_size,
                "format": "safetensors",
                "model_metadata": {
                    "architectures": ["video_architecture"],
                    "pipeline_tag": "text-to-video",
                },
                "display_name": "Managed video model",
            }],
        }
        with (
            patch.object(
                video_generation,
                "_comfyui_inventory_models",
                new=_COMFYUI_INVENTORY_MODELS,
            ),
            patch(
                "api.native_inference.list_managed_gguf_models",
                new=AsyncMock(return_value=managed_inventory),
            ),
        ):
            models = asyncio.run(video_generation._comfyui_inventory_models())

        self.assertEqual(len(models), 1)
        self.assertEqual(models[0]["model_id"], f"{MODEL_ID}:{revision}")
        self.assertEqual(models[0]["architecture"], "video_architecture")
        self.assertEqual(models[0]["task"], "video_generation")
        self.assertEqual(models[0]["path"], str(self.model_path))

    def test_raw_workflow_json_is_rejected_by_request_schema(self):
        provider = self.providers.add(
            MODEL_ID, "Managed video model",
            driver_id="comfyui-universal-video",
        )
        response = self.client.post(
            "/api/v1/video-generation/generate/comfyui",
            json={
                "provider_id": provider["provider_id"],
                "model_id": MODEL_ID,
                "mode": "text_to_video",
                "prompt": "A moving landscape",
                "request_id": "request-2",
                "conversation_id": "conversation-1",
                "workflow": {"nodes": []},
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_common_driver_route_runs_the_comfyui_product_lifecycle(self):
        registry = VideoGenerationExecutionRegistry()
        driver = ComfyUIVideoDriver(
            runtime_id="comfyui-local",
            host_targets=(self.host,),
            workflow_execution_service=Mock(),
            ensure_process_ready=Mock(),
            artifact_records_factory=Mock(),
        )
        fake = _ComfyUIDriver(self.host)
        driver.execute = fake.execute
        driver.finalize_product_result = fake.finalize_product_result
        registry.register(driver)
        service = VideoGenerationProductService()
        service.register_product_driver(
            registry, "comfyui-universal-video",
            driver.build_product_payload, driver.execute_product,
        )
        self.app.state.video_generation_execution_registry = registry
        self.app.state.video_generation_product_service = service
        self.providers.add(
            model_id=MODEL_ID, display_name="Managed video model",
            driver_id="comfyui-universal-video",
        )
        provider = self.providers.list()[0]
        response = self.client.post("/api/v1/video-generation/generate/driver", json={
            "provider_id": provider["provider_id"],
            "model_id": MODEL_ID,
            "driver_id": "comfyui-universal-video",
            "mode": "text_to_video",
            "prompt": "A lake at sunrise.",
            "request_id": "common-route",
            "conversation_id": "chat",
            "expected_model_fingerprint": "d" * 64,
            "expected_runtime_fingerprint": "e" * 64,
            "parameters": {"frames": 24},
        })
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["driver_id"], "comfyui-universal-video")
        self.assertEqual(body["asset"]["asset_id"], "asset-1")


if __name__ == "__main__":
    unittest.main()
