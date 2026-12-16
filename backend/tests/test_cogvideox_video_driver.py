from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from agent.inference.cogvideox_video_driver import (
    COGVIDEOX_DRIVER_ID,
    COGVIDEOX_HOST_TARGET,
    CogVideoXDiffusersVideoDriver,
)
from agent.inference.runtime_inference_adapters import RuntimeInferenceError
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoModelArtifact,
    VideoModelIdentity,
    VideoRuntimeIdentity,
)


class CogVideoXDriverTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "model_index.json").write_text("{}", encoding="utf-8")
        self.weight = self.root / "diffusion_pytorch_model.safetensors"
        self.weight.write_bytes(b"fixture-model-weights")
        digest = hashlib.sha256(self.weight.read_bytes()).hexdigest()
        self.artifact = VideoModelArtifact(
            role="primary_model",
            path=self.weight,
            size_bytes=self.weight.stat().st_size,
            sha256=digest,
            package_root=self.root,
        )
        self.model = VideoModelIdentity(
            model_id="trusted-cogvideox-model",
            revision="a" * 40,
            architecture="cogvideox_t2v",
            task="video_generation",
            artifact_format="safetensors",
            fingerprint="b" * 64,
        )
        self.runtime = VideoRuntimeIdentity(
            runtime_id="diffusers",
            version="1.0.0",
            target=PlatformTarget("linux", "x86_64", "cuda", "generic"),
            candidate_fingerprint="c" * 64,
            package_sha256="d" * 64,
            manifest_sequence=1,
            manifest_sha256="e" * 64,
        )
        self.executable = self.root / "python"
        self.executable.write_text("#!/bin/sh\n", encoding="utf-8")
        self.executable.chmod(0o755)
        self.adapter = AsyncMock()
        self.adapter.generate_video.return_value = {
            "media_type": "video/mp4",
            "bytes": bytes.fromhex("000000186674797069736f6d0000000069736f6d"),
            "width": 480,
            "height": 720,
            "frame_count": 9,
            "fps": 8.0,
            "duration_seconds": 1.125,
            "inspection": {"inspection_level": "container_and_timing"},
        }
        self.driver = CogVideoXDiffusersVideoDriver(
            adapter=self.adapter,
            runtime_executable_resolver=lambda identity: self.executable,
        )

    def request(self, **overrides):
        values = {
            "request_id": "cogvideox-request-1",
            "runtime_id": "diffusers",
            "host_target": COGVIDEOX_HOST_TARGET,
            "model": self.model,
            "mode": "text_to_video",
            "prompt": "A lighthouse beside a calm sea",
            "parameters": {
                "num_frames": 9,
                "num_inference_steps": 10,
                "guidance_scale": 6.0,
                "fps": 8,
                "seed": 7,
            },
            "artifacts": (self.artifact,),
            "timeout_seconds": 120,
            "runtime_identity": self.runtime,
        }
        values.update(overrides)
        return VideoExecutionRequest(**values)

    async def test_product_execution_requires_application_composed_dependencies(self):
        from agent.inference.video_generation_product_orchestration import (
            VideoGenerationProductError,
        )

        with self.assertRaisesRegex(
            VideoGenerationProductError,
            "VIDEO_PRODUCT_DEPENDENCIES_UNAVAILABLE",
        ):
            await self.driver.execute_product(None, object())

    def test_descriptor_is_narrow_linux_cuda_cogvideox_t2v(self):
        descriptor = self.driver.descriptor
        self.assertEqual(descriptor.driver_id, COGVIDEOX_DRIVER_ID)
        self.assertEqual(descriptor.host_targets, (COGVIDEOX_HOST_TARGET,))
        self.assertEqual(descriptor.modes, ("text_to_video",))
        self.assertEqual(descriptor.required_compute_capabilities, ("video.backend.cuda",))

    def test_rejects_unqualified_host_mode_and_mutable_revision(self):
        with self.assertRaisesRegex(ValueError, "video_execution_request_invalid"):
            self.request(
                host_target=type(COGVIDEOX_HOST_TARGET)(
                    "darwin", "arm64", "macos-arm64", "mps"
                )
            )
        self.assertFalse(self.driver.supports(self.request(mode="image_to_video")))
        self.assertFalse(self.driver.supports(self.request(
            model=VideoModelIdentity(
                model_id=self.model.model_id,
                revision="mutable",
                architecture=self.model.architecture,
                task=self.model.task,
                artifact_format=self.model.artifact_format,
                fingerprint=self.model.fingerprint,
            )
        )))

    async def test_dispatch_returns_exact_model_runtime_and_artifact_provenance(self):
        request = self.request()
        self.assertTrue(self.driver.supports(request))
        result = await self.driver.execute(request)
        self.assertEqual(result.driver_id, COGVIDEOX_DRIVER_ID)
        self.assertEqual(result.runtime_identity, self.runtime)
        self.assertEqual(result.model, self.model)
        self.assertEqual(result.artifact_fingerprint, request.artifact_fingerprint)
        self.assertEqual(result.media_type, "video/mp4")
        self.assertEqual(
            result.diagnostics["output_inspection"],
            {"inspection_level": "container_and_timing"},
        )
        self.assertEqual(
            dict(result.diagnostics["effective_settings"]),
            {
                "num_frames": 9,
                "num_inference_steps": 10,
                "guidance_scale": 6.0,
                "fps": 8.0,
                "seed": 7,
            },
        )
        self.adapter.generate_video.assert_awaited_once_with(
            executable=self.executable,
            model_path=self.root.resolve(),
            prompt=request.prompt,
            options=dict(request.parameters),
            timeout_seconds=120,
        )

    async def test_rejects_non_safetensors_primary_artifact(self):
        unsupported_weight = self.root / "diffusion_pytorch_model.bin"
        unsupported_weight.write_bytes(b"not-safetensors")
        artifact = VideoModelArtifact(
            role="primary_model",
            path=unsupported_weight,
            size_bytes=unsupported_weight.stat().st_size,
            sha256=hashlib.sha256(unsupported_weight.read_bytes()).hexdigest(),
            package_root=self.root,
        )
        request = self.request(artifacts=(artifact,))
        self.assertFalse(self.driver.supports(request))
        with self.assertRaises(RuntimeInferenceError):
            await self.driver.execute(request)
        self.adapter.generate_video.assert_not_awaited()

    async def test_missing_package_root_fails_before_adapter(self):
        artifact = VideoModelArtifact(
            role="primary_model",
            path=self.weight,
            size_bytes=self.weight.stat().st_size,
            sha256=hashlib.sha256(self.weight.read_bytes()).hexdigest(),
        )
        request = self.request(artifacts=(artifact,))
        self.assertFalse(self.driver.supports(request))
        with self.assertRaises(RuntimeInferenceError):
            await self.driver.execute(request)
        self.adapter.generate_video.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
