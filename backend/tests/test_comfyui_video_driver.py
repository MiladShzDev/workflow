from __future__ import annotations

import hashlib
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from agent.inference.comfyui_artifact_resolver import (
    ComfyUIManagedArtifactRecord,
    ComfyUIManagedReference,
)
from agent.inference.comfyui_execution_api import ComfyUIExecutionArtifact
from agent.inference.comfyui_video_driver import ComfyUIVideoDriver
from agent.inference.comfyui_workflow_execution import (
    ComfyUIVideoOutputInspection,
    ComfyUIWorkflowExecutionResult,
)
from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceHostTarget,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_generation_execution_composition import (
    VideoGenerationExecutionComposition,
)
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoGenerationExecutionRegistry,
    VideoGenerationProductResult,
    VideoModelArtifact,
    VideoModelIdentity,
    VideoRuntimeIdentity,
)


class ComfyUIVideoDriverTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.model_path = Path(self.temp.name) / "model.safetensors"
        self.model_bytes = b"managed ComfyUI model fixture"
        self.model_path.write_bytes(self.model_bytes)
        self.model_sha256 = hashlib.sha256(self.model_bytes).hexdigest()
        self.target = RuntimeInferenceHostTarget(
            "linux", "x86_64", "generic", "cpu"
        )
        self.runtime_identity = VideoRuntimeIdentity(
            runtime_id="comfyui-local",
            version="0.46.4",
            target=PlatformTarget("linux", "x86_64", "cpu", "generic"),
            candidate_fingerprint="d" * 64,
            package_sha256="e" * 64,
            manifest_sequence=1,
            manifest_sha256="f" * 64,
        )
        self.model = VideoModelIdentity(
            "publisher/video-model",
            "revision-1",
            "new-family-architecture",
            "video_generation",
            "safetensors",
            hashlib.sha256(b"model-identity").hexdigest(),
        )
        self.request = VideoExecutionRequest(
            request_id="comfyui-video-test",
            runtime_id="comfyui-local",
            host_target=self.target,
            model=self.model,
            mode="text_to_video",
            prompt="A cinematic mountain landscape",
            parameters={"frames": 24, "seed": 17, "custom_sampler_steps": 28},
            artifacts=(
                VideoModelArtifact(
                    "primary_model",
                    self.model_path,
                    len(self.model_bytes),
                    self.model_sha256,
                ),
            ),
            timeout_seconds=120,
            runtime_identity=self.runtime_identity,
        )
        self.model_record = ComfyUIManagedArtifactRecord(
            reference=ComfyUIManagedReference("model", "model-main"),
            relative_path="checkpoints/model.safetensors",
            size_bytes=len(self.model_bytes),
            sha256=self.model_sha256,
            model_category="checkpoints",
            model_architecture="new-family-architecture",
            artifact_format="safetensors",
        )
        output_data = b"v" * 32
        output = ComfyUIExecutionArtifact(
            node_id="42",
            kind="video",
            filename="generated.mp4",
            media_type="video/mp4",
            data=output_data,
            sha256=hashlib.sha256(output_data).hexdigest(),
        )
        inspection = ComfyUIVideoOutputInspection(
            container="mp4",
            media_type="video/mp4",
            extension=".mp4",
            codec="avc1",
            width=640,
            height=360,
            frame_count=24,
            fps=24.0,
            duration_seconds=1.0,
            inspection_level="container_and_timing",
            frame_decode_status="unavailable_no_approved_video_decoder",
        )
        self.workflow_result = ComfyUIWorkflowExecutionResult(
            task="video",
            workflow_id="video.family-neutral.v1",
            workflow_fingerprint="a" * 64,
            catalog_fingerprint="b" * 64,
            package_fingerprints=("c" * 64,),
            artifacts=(output,),
            video_output_inspections=(inspection,),
        )
        self.workflow_service = SimpleNamespace(
            execute_compatible=AsyncMock(return_value=self.workflow_result)
        )
        self.ensure_process_ready = AsyncMock()
        self.records_factory = Mock(return_value=(
            "model-main", {"model:model-main": self.model_record}
        ))
        self.driver = ComfyUIVideoDriver(
            runtime_id="comfyui-local",
            host_targets=(self.target,),
            workflow_execution_service=self.workflow_service,
            ensure_process_ready=self.ensure_process_ready,
            artifact_records_factory=self.records_factory,
        )

    def tearDown(self):
        self.temp.cleanup()

    async def test_registry_dispatches_one_family_neutral_comfyui_driver(self):
        composition = VideoGenerationExecutionComposition()
        composition.register_driver(self.driver)

        result = await composition.registry.execute(self.request)

        self.assertEqual(result.driver_id, "comfyui-universal-video")
        self.assertEqual(result.model, self.request.model)
        self.assertEqual(result.data, self.workflow_result.artifacts[0].data)
        self.assertEqual(result.width, 640)
        self.assertEqual(result.frame_count, 24)
        self.assertEqual(
            result.diagnostics["workflow_fingerprint"],
            self.workflow_result.workflow_fingerprint,
        )
        self.ensure_process_ready.assert_awaited_once_with(self.request)
        self.workflow_service.execute_compatible.assert_awaited_once()
        self.assertEqual(
            self.workflow_service.execute_compatible.await_args.kwargs["task"],
            "video",
        )
        self.assertEqual(
            self.workflow_service.execute_compatible.await_args.kwargs["mode"],
            "text_to_video",
        )
        self.assertEqual(
            self.workflow_service.execute_compatible.await_args.kwargs["parameters"]["prompt"],
            self.request.prompt,
        )

    async def test_comfyui_driver_finalizes_bounded_product_result(self):
        result = await self.driver.execute(self.request)
        registry = VideoGenerationExecutionRegistry()
        registry.register(self.driver)

        finalized = registry.finalize_product_result(
            self.driver.descriptor.driver_id,
            self.request,
            result,
            {},
        )

        self.assertIsInstance(finalized, VideoGenerationProductResult)
        self.assertEqual(finalized.data, result.data)
        self.assertEqual(finalized.duration_seconds, 1.0)
        self.assertEqual(finalized.generation_profile["model_fingerprint"], self.model.fingerprint)
        self.assertEqual(
            finalized.generation_profile["runtime_fingerprint"],
            self.runtime_identity.candidate_fingerprint,
        )
        self.assertEqual(
            finalized.generation_profile["workflow_fingerprint"],
            self.workflow_result.workflow_fingerprint,
        )

        invalid_result = replace(result, width=1281)
        with self.assertRaises(RuntimeInferenceError) as raised:
            registry.finalize_product_result(
                self.driver.descriptor.driver_id,
                self.request,
                invalid_result,
                {},
            )
        self.assertEqual(
            raised.exception.reason_code,
            "COMFYUI_VIDEO_OUTPUT_PROVENANCE_INVALID",
        )

    async def test_finalization_rejects_changed_registered_driver_identity(self):
        result = await self.driver.execute(self.request)
        registry = VideoGenerationExecutionRegistry()
        registry.register(self.driver)
        self.driver.descriptor = replace(
            self.driver.descriptor,
            runtime_id="different-runtime",
        )

        with self.assertRaises(RuntimeInferenceError) as raised:
            registry.finalize_product_result(
                "comfyui-universal-video", self.request, result, {},
            )
        self.assertEqual(
            raised.exception.reason_code,
            "VIDEO_DRIVER_REGISTRATION_CHANGED",
        )

    async def test_descriptor_accepts_unlisted_model_family_format_mode_and_parameters(self):
        model = replace(
            self.model,
            architecture="another-unlisted-video-architecture",
            artifact_format="another-format",
        )
        request = replace(
            self.request,
            model=model,
            mode="new-workflow-mode",
            parameters={"future_parameter": "accepted-by-driver-contract"},
        )
        self.assertTrue(self.driver.supports(request))
        self.assertEqual(self.driver.descriptor.architectures, ("*",))
        self.assertEqual(self.driver.descriptor.artifact_formats, ("*",))
        self.assertEqual(self.driver.descriptor.modes, ("*",))
        self.assertEqual(self.driver.descriptor.parameter_names, ("*",))

    async def test_unbound_runtime_identity_is_not_supported(self):
        request = replace(self.request, runtime_identity=None)
        self.assertFalse(self.driver.supports(request))
        with self.assertRaisesRegex(RuntimeError, "COMFYUI_VIDEO_REQUEST_UNSUPPORTED"):
            await self.driver.execute(request)

    async def test_async_managed_inventory_callback_is_supported(self):
        self.records_factory = AsyncMock(return_value=(
            "model-main", {"model:model-main": self.model_record}
        ))
        self.driver._artifact_records_factory = self.records_factory

        await self.driver.execute(self.request)

        self.records_factory.assert_awaited_once_with(self.request)

    async def test_primary_model_record_must_match_verified_artifact_identity(self):
        self.records_factory.return_value = (
            "model-main",
            {"model:model-main": ComfyUIManagedArtifactRecord(
                reference=ComfyUIManagedReference("model", "model-main"),
                relative_path="checkpoints/other.safetensors",
                size_bytes=len(self.model_bytes) + 1,
                sha256="d" * 64,
                model_category="checkpoints",
                model_architecture="new-family-architecture",
                artifact_format="safetensors",
            )},
        )
        with self.assertRaisesRegex(
            RuntimeError, "COMFYUI_VIDEO_ARTIFACT_IDENTITY_MISMATCH"
        ):
            await self.driver.execute(self.request)
        self.workflow_service.execute_compatible.assert_not_awaited()

    async def test_primary_model_record_must_match_family_and_format(self):
        self.records_factory.return_value = (
            "model-main",
            {"model:model-main": ComfyUIManagedArtifactRecord(
                reference=ComfyUIManagedReference("model", "model-main"),
                relative_path="checkpoints/model.safetensors",
                size_bytes=len(self.model_bytes),
                sha256=self.model_sha256,
                model_category="checkpoints",
                model_architecture="different-family",
                artifact_format="safetensors",
            )},
        )
        with self.assertRaisesRegex(
            RuntimeError, "COMFYUI_VIDEO_ARTIFACT_IDENTITY_MISMATCH"
        ):
            await self.driver.execute(self.request)
        self.workflow_service.execute_compatible.assert_not_awaited()

    async def test_multiple_video_outputs_are_rejected_by_single_result_contract(self):
        second = replace(
            self.workflow_result.artifacts[0],
            node_id="43",
            filename="second.mp4",
        )
        self.workflow_service.execute_compatible.return_value = replace(
            self.workflow_result,
            artifacts=(self.workflow_result.artifacts[0], second),
            video_output_inspections=(
                self.workflow_result.video_output_inspections[0],
                self.workflow_result.video_output_inspections[0],
            ),
        )
        with self.assertRaisesRegex(
            RuntimeError, "COMFYUI_VIDEO_OUTPUT_CARDINALITY_INVALID"
        ):
            await self.driver.execute(self.request)

    async def test_prompt_conflict_is_rejected_before_dispatch(self):
        request = replace(
            self.request,
            parameters={"prompt": "different prompt"},
        )
        with self.assertRaisesRegex(RuntimeError, "COMFYUI_VIDEO_PROMPT_CONFLICT"):
            await self.driver.execute(request)
        self.workflow_service.execute_compatible.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
