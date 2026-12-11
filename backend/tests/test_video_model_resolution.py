from __future__ import annotations

import asyncio
import hashlib
import tempfile
import unittest
from pathlib import Path

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoExecutionResult,
    VideoGenerationDriverDescriptor,
    VideoGenerationExecutionRegistry,
    VideoModelArtifact,
    VideoModelIdentity,
)
from agent.inference.video_model_resolution import VideoModelPackageResolver


class _Driver:
    runtime_id = "engine-a"

    def __init__(self, host: RuntimeInferenceHostTarget, model: VideoModelIdentity):
        self.descriptor = VideoGenerationDriverDescriptor(
            "engine-a-video-driver",
            "engine-a",
            (model.architecture,),
            ("video_generation",),
            ("text_to_video",),
            (model.artifact_format,),
            ("primary_model",),
            (host,),
            ("frames",),
        )
        self.calls = 0

    def supports(self, request):
        return True

    async def execute(self, request):
        self.calls += 1
        return VideoExecutionResult(
            request.runtime_id,
            request.model,
            "video/mp4",
            b"0" * 16,
            640,
            360,
            12,
            24.0,
            self.descriptor.driver_id,
            request.host_target,
            request.artifact_fingerprint,
        )


class VideoModelPackageResolutionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.payload = b"immutable model weights"
        (self.root / "model.bin").write_bytes(self.payload)
        self.model = VideoModelIdentity(
            "publisher/model",
            "immutable-revision",
            "architecture-a",
            "video_generation",
            "safetensors",
            "a" * 64,
        )
        self.resolver = VideoModelPackageResolver()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _mapping(self) -> dict:
        return {
            "schema_version": 1,
            "model": {
                "model_id": self.model.model_id,
                "revision": self.model.revision,
                "architecture": self.model.architecture,
                "task": self.model.task,
                "artifact_format": self.model.artifact_format,
                "fingerprint": self.model.fingerprint,
            },
            "artifacts": [{
                "role": "primary_model",
                "relative_path": "model.bin",
                "size_bytes": len(self.payload),
                "sha256": hashlib.sha256(self.payload).hexdigest(),
                "required": True,
            }],
            "capabilities": {
                "schema_version": 1,
                "state": "known",
                "modes": ["text_to_video"],
                "input_requirements": ["text_prompt"],
                "parameters": [],
                "width": {"minimum": 256, "maximum": 1024, "step": 64},
                "height": {"minimum": 256, "maximum": 1024, "step": 64},
                "frame_count": {"minimum": 1, "maximum": 121, "step": 1},
                "fps": {"minimum": 1.0, "maximum": 60.0, "step": 1.0},
                "output_formats": ["mp4"],
                "optional_features": [],
            },
        }

    def test_resolves_exact_identity_and_returns_root_bound_artifacts(self) -> None:
        result = self.resolver.resolve(
            expected_model=self.model,
            manifest=self._mapping(),
            package_root=self.root,
            mode="text_to_video",
        )
        self.assertTrue(result.ready)
        self.assertEqual(result.model, self.model)
        self.assertEqual(result.components[0].state, "verified")
        self.assertEqual(result.execution_artifacts()[0].package_root, self.root.resolve())

    def test_non_video_task_is_rejected(self) -> None:
        text_model = VideoModelIdentity(
            self.model.model_id,
            self.model.revision,
            self.model.architecture,
            "text_generation",
            self.model.artifact_format,
            self.model.fingerprint,
        )
        result = self.resolver.resolve(
            expected_model=text_model,
            manifest=self._mapping(),
            package_root=self.root,
        )
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "VIDEO_TASK_UNSUPPORTED")

    def test_model_identity_mismatch_blocks_readiness(self) -> None:
        other = VideoModelIdentity(
            self.model.model_id,
            "mutable-or-stale-revision",
            self.model.architecture,
            self.model.task,
            self.model.artifact_format,
            self.model.fingerprint,
        )
        result = self.resolver.resolve(
            expected_model=other,
            manifest=self._mapping(),
            package_root=self.root,
        )
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "MODEL_REVISION_UNVERIFIED")
        self.assertEqual(result.artifacts, ())

    def test_unknown_capabilities_block_readiness(self) -> None:
        mapping = self._mapping()
        mapping["capabilities"] = {
            "schema_version": 1,
            "state": "unknown",
            "modes": [],
            "input_requirements": [],
            "parameters": [],
            "width": None,
            "height": None,
            "frame_count": None,
            "fps": None,
            "output_formats": [],
            "optional_features": [],
        }
        result = self.resolver.resolve(
            expected_model=self.model,
            manifest=mapping,
            package_root=self.root,
        )
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "VIDEO_MODEL_CAPABILITIES_UNKNOWN")

    def test_unsupported_mode_blocks_readiness(self) -> None:
        result = self.resolver.resolve(
            expected_model=self.model,
            manifest=self._mapping(),
            package_root=self.root,
            mode="image_to_video",
        )
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "VIDEO_MODE_UNSUPPORTED")

    def test_mode_required_role_missing_from_manifest_blocks(self) -> None:
        result = self.resolver.resolve(
            expected_model=self.model,
            manifest=self._mapping(),
            package_root=self.root,
            required_artifact_roles=("vae",),
        )
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "MODEL_COMPONENT_MISSING")
        self.assertTrue(any(
            component.role == "vae" and component.state == "missing"
            for component in result.components
        ))

    def test_missing_required_artifact_blocks_readiness(self) -> None:
        mapping = self._mapping()
        mapping["artifacts"][0]["relative_path"] = "missing/model.bin"
        result = self.resolver.resolve(
            expected_model=self.model,
            manifest=mapping,
            package_root=self.root,
        )
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "MODEL_COMPONENT_MISSING")
        self.assertEqual(result.components[0].state, "missing")

    def test_missing_optional_artifact_does_not_block_readiness(self) -> None:
        mapping = self._mapping()
        mapping["artifacts"].append({
            "role": "optional_decoder",
            "relative_path": "optional/decoder.bin",
            "size_bytes": 4,
            "sha256": hashlib.sha256(b"data").hexdigest(),
            "required": False,
        })
        result = self.resolver.resolve(
            expected_model=self.model,
            manifest=mapping,
            package_root=self.root,
        )
        self.assertTrue(result.ready)
        optional = next(item for item in result.components if item.role == "optional_decoder")
        self.assertEqual(optional.state, "missing_optional")
        self.assertNotIn("optional_decoder", {item.role for item in result.artifacts})

    def test_digest_mismatch_blocks_readiness(self) -> None:
        (self.root / "model.bin").write_bytes(b"immutable model weighXs")
        result = self.resolver.resolve(
            expected_model=self.model,
            manifest=self._mapping(),
            package_root=self.root,
        )
        self.assertFalse(result.ready)
        self.assertEqual(
            result.reason_code, "MODEL_COMPONENT_DIGEST_MISMATCH"
        )

    def test_optional_component_required_by_selected_mode_blocks_when_missing(self) -> None:
        mapping = self._mapping()
        mapping["artifacts"].append({
            "role": "vae",
            "relative_path": "components/vae.bin",
            "size_bytes": 4,
            "sha256": hashlib.sha256(b"data").hexdigest(),
            "required": False,
        })
        result = self.resolver.resolve(
            expected_model=self.model,
            manifest=mapping,
            package_root=self.root,
            required_artifact_roles=("vae",),
        )
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "MODEL_COMPONENT_MISSING")
        component = next(item for item in result.components if item.role == "vae")
        self.assertTrue(component.required)
        self.assertEqual(component.state, "missing")

    def test_symlink_component_blocks_readiness(self) -> None:
        outside = self.root.parent / f"{self.root.name}-outside.bin"
        outside.write_bytes(self.payload)
        link = self.root / "model-link.bin"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            outside.unlink(missing_ok=True)
            self.skipTest("symlink creation is unavailable on this host")
        mapping = self._mapping()
        mapping["artifacts"][0]["relative_path"] = "model-link.bin"
        result = self.resolver.resolve(
            expected_model=self.model,
            manifest=mapping,
            package_root=self.root,
        )
        self.assertFalse(result.ready)
        self.assertEqual(
            result.reason_code, "MODEL_ARTIFACT_MANIFEST_INVALID"
        )
        outside.unlink(missing_ok=True)

    def test_invalid_manifest_is_a_typed_blocked_result(self) -> None:
        result = self.resolver.resolve(
            expected_model=self.model,
            manifest='{"schema_version":1,"schema_version":1}',
            package_root=self.root,
        )
        self.assertFalse(result.ready)
        self.assertEqual(
            result.reason_code, "MODEL_ARTIFACT_MANIFEST_INVALID"
        )

    def test_execution_request_rejects_mixed_bound_and_unbound_artifacts(self) -> None:
        resolved = self.resolver.resolve(
            expected_model=self.model,
            manifest=self._mapping(),
            package_root=self.root,
        )
        artifact = resolved.execution_artifacts()[0]
        unbound = VideoModelArtifact(
            "secondary_model",
            artifact.path,
            artifact.size_bytes,
            artifact.sha256,
        )
        with self.assertRaisesRegex(ValueError, "request_invalid"):
            VideoExecutionRequest(
                "mixed-roots",
                "engine-a",
                RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
                self.model,
                "text_to_video",
                "A moving landscape",
                {},
                (artifact, unbound),
                30,
            )

    def test_artifact_drift_after_resolution_blocks_before_driver_dispatch(self) -> None:
        resolved = self.resolver.resolve(
            expected_model=self.model,
            manifest=self._mapping(),
            package_root=self.root,
            mode="text_to_video",
        )
        self.assertTrue(resolved.ready)
        artifact = resolved.execution_artifacts()[0]
        host = RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu")
        request = VideoExecutionRequest(
            "resolution-drift",
            "engine-a",
            host,
            self.model,
            "text_to_video",
            "A moving landscape",
            {"frames": 12},
            (artifact,),
            30,
        )
        driver = _Driver(host, self.model)
        registry = VideoGenerationExecutionRegistry()
        registry.register(driver)

        (self.root / "model.bin").write_bytes(b"replaced after readiness")
        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(registry.execute(request))

        self.assertEqual(
            error.exception.code, RuntimeInferenceFailureCode.RESPONSE_INVALID.value
        )
        self.assertEqual(driver.calls, 0)


if __name__ == "__main__":
    unittest.main()
