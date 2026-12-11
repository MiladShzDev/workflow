from __future__ import annotations

import hashlib
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from agent.inference.runtime_activation_controller import ResolvedRuntimeActivation
from agent.inference.runtime_inference_adapters import RuntimeInferenceHostTarget
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import ManagedRuntimeRegistry, RuntimeRecord
from agent.inference.video_generation_execution_contract import (
    VideoGenerationDriverDescriptor,
    VideoGenerationExecutionRegistry,
    VideoModelIdentity,
)
from agent.inference.video_model_resolution import VideoModelPackageResolver
from agent.inference.video_runtime_resolution import VideoRuntimeCompatibilityResolver


class _ClosureResolver:
    def __init__(self, registry, records, required_capabilities):
        self.registry = registry
        self.records = records
        self.required_capabilities = required_capabilities
        self.error = None
        self.calls = []

    def resolve(self, runtime_id, version):
        self.calls.append((runtime_id, version))
        if self.error is not None:
            raise self.error
        return ResolvedRuntimeActivation(
            records=self.records,
            required_capabilities=self.required_capabilities,
        )


class _RegisteredDriver:
    def __init__(self, descriptor):
        self.descriptor = descriptor
        self.runtime_id = descriptor.runtime_id

    def supports(self, request):
        return True

    async def execute(self, request):
        raise NotImplementedError


class _Probes:
    def __init__(
        self,
        registry,
        capabilities=frozenset({"runtime.video", "video.backend.cpu"}),
    ):
        self.registry = registry
        self.capabilities = capabilities
        self.healthy = True
        self.health_error = None
        self.capability_error = None
        self.health_calls = []
        self.capability_calls = []

    def health_check(self, executable):
        self.health_calls.append(executable)
        if self.health_error is not None:
            raise self.health_error
        return self.healthy

    def capability_probe(self, executable):
        self.capability_calls.append(executable)
        if self.capability_error is not None:
            raise self.capability_error
        return self.capabilities


class VideoRuntimeCompatibilityResolutionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app_state = Path(self.temp.name) / "state"
        self.app_state.mkdir()
        self.runtime_root = self.app_state / "runtimes"
        self.runtime_root.mkdir()
        self.target = PlatformTarget("linux", "x86_64", "cpu", "generic")
        self.registry = ManagedRuntimeRegistry(self.app_state)
        self.model_root = Path(self.temp.name) / "model"
        self.model_root.mkdir()
        self.model_payload = b"verified video model"
        (self.model_root / "model.safetensors").write_bytes(self.model_payload)
        self.model = VideoModelIdentity(
            "publisher/video-model",
            "immutable-revision",
            "video-architecture",
            "video_generation",
            "safetensors",
            "a" * 64,
        )
        self.model_resolution = VideoModelPackageResolver().resolve(
            expected_model=self.model,
            manifest=self._manifest(),
            package_root=self.model_root,
            mode="text_to_video",
        )
        self.driver = self._driver()
        self.driver_registry = VideoGenerationExecutionRegistry()
        self.driver_registry.register(_RegisteredDriver(self.driver))
        self.probes = _Probes(self.registry)
        self.record = self._record(active=True)
        self._write_entrypoint(self.record)
        self.registry.register(self.record)
        self.closure = _ClosureResolver(
            self.registry,
            (self.record,),
            {"video-engine": ("runtime.video",)},
        )
        self.resolver = VideoRuntimeCompatibilityResolver(
            registry=self.registry,
            runtime_root=self.runtime_root,
            closure_resolver=self.closure,
            probes=self.probes,
            driver_registry=self.driver_registry,
        )

    def tearDown(self):
        self.temp.cleanup()

    def _manifest(self):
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
                "relative_path": "model.safetensors",
                "size_bytes": len(self.model_payload),
                "sha256": hashlib.sha256(self.model_payload).hexdigest(),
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

    def _record(self, *, active, target=None):
        return RuntimeRecord(
            runtime_id="video-engine",
            version="2.4.1",
            target=target or self.target,
            package_sha256="b" * 64,
            manifest_sequence=17,
            manifest_sha256="c" * 64,
            candidate_fingerprint="d" * 64,
            package_directory="video-engine-2.4.1",
            entrypoint="bin/video-engine",
            installed_at="2026-12-11T00:00:00+00:00",
            active=active,
        )

    def _write_entrypoint(self, record):
        path = self.runtime_root / record.package_directory / record.entrypoint
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        path.chmod(0o755)

    def _driver(
        self,
        *,
        host=None,
        required=("video.backend.cpu",),
        compute=(),
    ):
        return VideoGenerationDriverDescriptor(
            driver_id="video-engine-driver",
            runtime_id="video-engine",
            architectures=(self.model.architecture,),
            tasks=("video_generation",),
            modes=("text_to_video",),
            artifact_formats=("safetensors",),
            artifact_roles=("primary_model",),
            host_targets=(host or RuntimeInferenceHostTarget(
                "linux", "x86_64", "generic", "cpu"
            ),),
            parameter_names=(),
            required_runtime_capabilities=required,
            required_compute_capabilities=compute,
        )

    def _resolve(self, **overrides):
        values = {
            "model": self.model_resolution,
            "driver_id": self.driver.driver_id,
            "mode": "text_to_video",
            "host_target": self.target,
        }
        values.update(overrides)
        return self.resolver.resolve(**values)

    def test_probe_callbacks_must_share_the_managed_runtime_registry(self):
        other_state = self.app_state / "other"
        other_state.mkdir()
        other_registry = ManagedRuntimeRegistry(other_state)
        with self.assertRaisesRegex(
            ValueError,
            "video_runtime_probe_registry_mismatch",
        ):
            VideoRuntimeCompatibilityResolver(
                registry=self.registry,
                runtime_root=self.runtime_root,
                closure_resolver=self.closure,
                probes=_Probes(other_registry),
                driver_registry=self.driver_registry,
            )

    def test_driver_rejects_malformed_compute_capability_requirements(self):
        with self.assertRaisesRegex(
            ValueError,
            "video_execution_driver_compute_capabilities_invalid",
        ):
            self._driver(compute=("video/compute/metal",))

    def test_driver_rejects_malformed_runtime_capability_requirements(self):
        with self.assertRaisesRegex(
            ValueError,
            "video_execution_driver_runtime_capabilities_invalid",
        ):
            self._driver(required=("video/backend/cpu",))

    def test_resolves_exact_active_signed_runtime_and_probe_evidence(self):
        result = self._resolve()
        self.assertTrue(result.ready)
        self.assertEqual(result.runtime.runtime_id, "video-engine")
        self.assertEqual(result.runtime.version, "2.4.1")
        self.assertEqual(result.runtime.candidate_fingerprint, "d" * 64)
        self.assertEqual(result.runtime_capabilities, ("runtime.video", "video.backend.cpu"))
        self.assertEqual(result.actual_device_selection, "unverified")
        self.assertEqual(self.closure.calls, [("video-engine", "2.4.1")])
        self.assertEqual(len(self.probes.health_calls), 1)
        self.assertEqual(len(self.probes.capability_calls), 1)

    def test_missing_runtime_is_blocked(self):
        empty_state = self.app_state / "empty"
        empty_state.mkdir()
        empty = ManagedRuntimeRegistry(empty_state)
        empty_probes = _Probes(empty)
        resolver = VideoRuntimeCompatibilityResolver(
            registry=empty,
            runtime_root=self.runtime_root,
            closure_resolver=_ClosureResolver(empty, (), {}),
            probes=empty_probes,
            driver_registry=self.driver_registry,
        )
        result = resolver.resolve(
            model=self.model_resolution, driver_id=self.driver.driver_id,
            mode="text_to_video", host_target=self.target,
        )
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "VIDEO_RUNTIME_NOT_FOUND")

    def test_installed_but_inactive_runtime_is_blocked(self):
        inactive = self._record(active=False)
        inactive_state = self.app_state / "inactive"
        inactive_state.mkdir()
        registry = ManagedRuntimeRegistry(inactive_state)
        inactive_probes = _Probes(registry)
        result = VideoRuntimeCompatibilityResolver(
            registry=registry,
            runtime_root=self.runtime_root,
            closure_resolver=_ClosureResolver(registry, (inactive,), {}),
            probes=inactive_probes,
            driver_registry=self.driver_registry,
        )
        registry.register(inactive)
        resolution = result.resolve(
            model=self.model_resolution, driver_id=self.driver.driver_id,
            mode="text_to_video", host_target=self.target,
        )
        self.assertEqual(resolution.reason_code, "VIDEO_RUNTIME_INACTIVE")
        self.assertFalse(inactive_probes.health_calls)

    def test_exact_host_target_mismatch_is_blocked(self):
        wrong_target = PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
        result = self._resolve(host_target=wrong_target)
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "VIDEO_HOST_INCOMPATIBLE")
        self.assertFalse(self.probes.health_calls)

    def test_unregistered_driver_cannot_be_reported_ready(self):
        empty_drivers = VideoGenerationExecutionRegistry()
        resolver = VideoRuntimeCompatibilityResolver(
            registry=self.registry,
            runtime_root=self.runtime_root,
            closure_resolver=self.closure,
            probes=self.probes,
            driver_registry=empty_drivers,
        )
        result = resolver.resolve(
            model=self.model_resolution,
            driver_id="video-engine-driver",
            mode="text_to_video",
            host_target=self.target,
        )
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "VIDEO_DRIVER_NOT_REGISTERED")
        self.assertFalse(self.closure.calls)
        self.assertFalse(self.probes.health_calls)

    def test_driver_host_declaration_must_match_measured_host(self):
        wrong_driver = self._driver(
            host=RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cuda")
        )
        wrong_registry = VideoGenerationExecutionRegistry()
        wrong_registry.register(_RegisteredDriver(wrong_driver))
        resolver = VideoRuntimeCompatibilityResolver(
            registry=self.registry,
            runtime_root=self.runtime_root,
            closure_resolver=self.closure,
            probes=self.probes,
            driver_registry=wrong_registry,
        )
        result = resolver.resolve(
            model=self.model_resolution,
            driver_id=wrong_driver.driver_id,
            mode="text_to_video",
            host_target=self.target,
        )
        self.assertEqual(result.reason_code, "VIDEO_HOST_INCOMPATIBLE")
        self.assertFalse(self.probes.health_calls)

    def test_runtime_catalog_closure_must_resolve_exact_identity(self):
        from agent.inference.runtime_activation import RuntimeActivationError

        self.closure.error = RuntimeActivationError("catalog unavailable")
        result = self._resolve()
        self.assertEqual(result.reason_code, "VIDEO_RUNTIME_CATALOG_UNAVAILABLE")
        self.assertEqual(result.runtime.candidate_fingerprint, "d" * 64)
        self.assertFalse(self.probes.health_calls)

    def test_unexpected_closure_errors_propagate(self):
        self.closure.error = TypeError("programming defect")
        with self.assertRaisesRegex(TypeError, "programming defect"):
            self._resolve()

    def test_unexpected_probe_errors_propagate(self):
        self.probes.health_error = TypeError("programming defect")
        with self.assertRaisesRegex(TypeError, "programming defect"):
            self._resolve()

    def test_installed_closure_must_match_exact_active_registry_record(self):
        drifted = replace(self.record, candidate_fingerprint="e" * 64)
        self.closure.records = (drifted,)
        result = self._resolve()
        self.assertEqual(result.reason_code, "VIDEO_RUNTIME_IDENTITY_MISMATCH")
        self.assertFalse(self.probes.health_calls)

    def test_unhealthy_runtime_is_not_ready(self):
        self.probes.healthy = False
        result = self._resolve()
        self.assertEqual(result.reason_code, "VIDEO_RUNTIME_PROBE_FAILED")
        self.assertFalse(result.ready)

    def test_missing_signed_runtime_capability_blocks_readiness(self):
        self.probes.capabilities = frozenset({"runtime.video"})
        result = self._resolve()
        self.assertEqual(result.reason_code, "VIDEO_RUNTIME_CAPABILITY_MISSING")
        self.assertEqual(result.missing_runtime_capabilities, ("video.backend.cpu",))

    def test_missing_accelerator_build_capability_is_not_qualified(self):
        metal = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        metal_record = replace(
            self._record(active=True, target=metal),
            package_directory="video-engine-2.4.1-metal",
        )
        metal_state = self.app_state / "metal-state"
        metal_state.mkdir()
        metal_registry = ManagedRuntimeRegistry(metal_state)
        metal_registry.register(metal_record)
        metal_root = self.runtime_root / metal_record.package_directory
        metal_entrypoint = metal_root / metal_record.entrypoint
        metal_entrypoint.parent.mkdir(parents=True)
        metal_entrypoint.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        metal_entrypoint.chmod(0o755)
        metal_closure = _ClosureResolver(
            metal_registry, (metal_record,), {"video-engine": ("runtime.video",)}
        )
        metal_probes = _Probes(metal_registry)
        driver = self._driver(
            host=RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "metal"),
            required=("runtime.video",),
            compute=("video.compute.metal",),
        )
        metal_driver_registry = VideoGenerationExecutionRegistry()
        metal_driver_registry.register(_RegisteredDriver(driver))
        metal_resolver = VideoRuntimeCompatibilityResolver(
            registry=metal_registry,
            runtime_root=self.runtime_root,
            closure_resolver=metal_closure,
            probes=metal_probes,
            driver_registry=metal_driver_registry,
        )
        result = metal_resolver.resolve(
            model=self.model_resolution,
            driver_id=driver.driver_id,
            mode="text_to_video",
            host_target=metal,
        )
        self.assertEqual(result.reason_code, "VIDEO_COMPUTE_BACKEND_UNQUALIFIED")
        self.assertEqual(
            result.missing_compute_capabilities,
            ("video.compute.metal",),
        )
        self.assertEqual(result.actual_device_selection, "unverified")

    def test_accelerator_requires_explicit_driver_compute_capabilities(self):
        metal = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        driver = self._driver(
            host=RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "metal"),
        )
        registry = VideoGenerationExecutionRegistry()
        registry.register(_RegisteredDriver(driver))
        resolver = VideoRuntimeCompatibilityResolver(
            registry=self.registry,
            runtime_root=self.runtime_root,
            closure_resolver=self.closure,
            probes=self.probes,
            driver_registry=registry,
        )
        result = resolver.resolve(
            model=self.model_resolution,
            driver_id=driver.driver_id,
            mode="text_to_video",
            host_target=metal,
        )
        self.assertEqual(result.reason_code, "VIDEO_COMPUTE_BACKEND_UNQUALIFIED")
        self.assertFalse(self.probes.health_calls)

    def test_package_bound_model_must_be_ready_before_runtime_probe(self):
        blocked_model = VideoModelPackageResolver().resolve(
            expected_model=self.model,
            manifest={},
            package_root=self.model_root,
        )
        result = self._resolve(model=blocked_model)
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_code, "MODEL_ARTIFACT_MANIFEST_INVALID")
        self.assertFalse(self.probes.health_calls)

    def test_readiness_projection_keeps_device_selection_unverified(self):
        result = self._resolve()
        payload = result.to_dict()
        self.assertEqual(payload["runtime"]["candidate_fingerprint"], "d" * 64)
        self.assertEqual(payload["compute_backend"], "cpu")
        self.assertEqual(payload["host_compute_backend"], "cpu")
        self.assertEqual(
            payload["runtime_build_capabilities"],
            ["runtime.video", "video.backend.cpu"],
        )
        self.assertEqual(payload["driver_required_compute_capabilities"], [])
        self.assertEqual(payload["actual_device_selection"], "unverified")


if __name__ == "__main__":
    unittest.main()
