from __future__ import annotations

import asyncio
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoExecutionResult,
    VideoGenerationDriverDescriptor,
    VideoGenerationExecutionRegistry,
    VideoGenerationProductResult,
    VideoGenerationRequestBuildContext,
    VideoModelArtifact,
    VideoModelIdentity,
    VideoRuntimeIdentity,
)
from agent.inference.video_runtime_observability import BoundedVideoRuntimeEventRecorder


class Driver:
    runtime_id = "engine-a"

    def __init__(
        self,
        result,
        supported=True,
        driver_id="engine-a-driver",
        architecture="architecture-a",
    ):
        self.descriptor = VideoGenerationDriverDescriptor(
            driver_id,
            "engine-a",
            (architecture,),
            ("video_generation",),
            ("text_to_video",),
            ("format-a",),
            ("primary_model",),
            (RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),),
            ("frames", "seed"),
        )
        self.result = result
        self.supported = supported
        self.calls = 0

    def matches_inventory_model(self, model):
        return model.get("candidate_architecture") == self.descriptor.architectures[0]

    def supports(self, request):
        return self.supported

    async def execute(self, request):
        self.calls += 1
        return VideoExecutionResult(
            self.result.runtime_id,
            request.model,
            self.result.media_type,
            self.result.data,
            self.result.width,
            self.result.height,
            self.result.frame_count,
            self.result.fps,
            self.descriptor.driver_id,
            request.host_target,
            request.artifact_fingerprint,
        )


class VideoGenerationExecutionContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        path = Path(self.temp.name) / "model.bin"
        path.write_bytes(b"model artifact payload")
        self.model = VideoModelIdentity(
            "publisher/model",
            "revision-1",
            "architecture-a",
            "video_generation",
            "format-a",
            "a" * 64,
        )
        self.artifact = VideoModelArtifact(
            "primary_model",
            path,
            path.stat().st_size,
            "b" * 64,
        )
        self.request = VideoExecutionRequest(
            "request-1",
            "engine-a",
            RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
            self.model,
            "text_to_video",
            "A moving landscape",
            {"frames": 12, "seed": 7},
            (self.artifact,),
            30,
        )
        self.result = VideoExecutionResult(
            "engine-a",
            self.model,
            "video/mp4",
            b"0" * 16,
            640,
            360,
            12,
            24.0,
            "engine-a-driver",
            self.request.host_target,
            self.request.artifact_fingerprint,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_registry_delegates_product_request_build_and_result_finalization(self):
        class ProductDriver(Driver):
            def build_execution_request(self, context):
                return VideoExecutionRequest(
                    request_id=context.request_id,
                    runtime_id=self.runtime_id,
                    host_target=self.descriptor.host_targets[0],
                    model=context.model,
                    mode=self.descriptor.modes[0],
                    prompt=context.prompt,
                    parameters=context.parameters,
                    artifacts=context.artifacts,
                    timeout_seconds=context.timeout_seconds,
                    runtime_identity=context.runtime_identity,
                    progress_callback=context.progress_callback,
                )

            async def execute(self, request):
                self.calls += 1
                return VideoExecutionResult(
                    self.runtime_id,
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
                    diagnostics={
                        "output_inspection": {
                            "inspection_level": "decoded_frames",
                            "frame_decode_status": "complete",
                            "decoded_frame_count": 12,
                        }
                    },
                    runtime_identity=request.runtime_identity,
                )

            def finalize_product_result(self, request, result, generation_profile):
                return VideoGenerationProductResult(
                    data=result.data,
                    media_type=result.media_type,
                    width=result.width,
                    height=result.height,
                    frame_count=result.frame_count,
                    fps=result.fps,
                    duration_seconds=result.frame_count / result.fps,
                    generation_profile=generation_profile,
                    diagnostics=dict(result.diagnostics or {}),
                )

        runtime_identity = VideoRuntimeIdentity(
            "engine-a",
            "1.0.0",
            PlatformTarget("linux", "x86_64", "cpu", "generic"),
            "c" * 64,
            "d" * 64,
            1,
            "e" * 64,
        )
        recorder = BoundedVideoRuntimeEventRecorder()
        registry = VideoGenerationExecutionRegistry(observer=recorder)
        driver = ProductDriver(self.result)
        registry.register(driver)
        context = VideoGenerationRequestBuildContext(
            request_id="product-request",
            prompt="A moving landscape",
            model=self.model,
            artifacts=(self.artifact,),
            parameters={"frames": 12, "seed": 7},
            timeout_seconds=30,
            runtime_identity=runtime_identity,
        )
        execution = asyncio.run(
            registry.execute_product_generation(
                "engine-a-driver",
                context,
                {"architecture": "architecture-a"},
            )
        )
        self.assertEqual(execution.request.runtime_identity, runtime_identity)
        self.assertEqual(execution.product_result.duration_seconds, 0.5)
        self.assertEqual(
            execution.product_result.generation_profile["architecture"],
            "architecture-a",
        )
        self.assertEqual(
            execution.product_result.data,
            execution.execution_result.data,
        )
        self.assertEqual(driver.calls, 1)
        inspection_events = tuple(
            event
            for event in recorder.snapshot(request_id="product-request")
            if event.event_name == "driver_output_inspected"
        )
        self.assertEqual(len(inspection_events), 1)
        self.assertEqual(inspection_events[0].driver_id, "engine-a-driver")
        self.assertEqual(
            dict(inspection_events[0].attributes),
            {
                "inspection_level": "decoded_frames",
                "frame_decode_status": "complete",
                "decoded_frame_count": 12,
            },
        )
        finalization_events = tuple(
            event
            for event in recorder.snapshot(request_id="product-request")
            if event.event_name == "driver_output_finalized"
        )
        self.assertEqual(len(finalization_events), 1)
        self.assertEqual(finalization_events[0].component, "driver")
        self.assertEqual(finalization_events[0].outcome, "succeeded")
        self.assertEqual(
            dict(finalization_events[0].attributes),
            {
                "output_bytes": len(execution.product_result.data),
                "frame_count": 12,
                "width": 640,
                "height": 360,
                "fps": 24.0,
            },
        )

    def test_product_finalization_failure_emits_bounded_failure_event(self):
        recorder = BoundedVideoRuntimeEventRecorder()
        registry = VideoGenerationExecutionRegistry(observer=recorder)
        registry.register(Driver(self.result))

        with self.assertRaises(RuntimeInferenceError):
            registry.finalize_product_result(
                "engine-a-driver",
                self.request,
                self.result,
                {},
            )

        events = tuple(
            event
            for event in recorder.snapshot(request_id="request-1")
            if event.event_name == "driver_output_finalized"
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].component, "driver")
        self.assertEqual(events[0].outcome, "failed")
        self.assertEqual(
            events[0].reason_code,
            RuntimeInferenceFailureCode.TASK_UNSUPPORTED.value,
        )

    def test_product_parameter_names_separate_public_product_fields_from_driver_defaults(
        self,
    ):
        registry = VideoGenerationExecutionRegistry()
        driver = Driver(self.result)
        registry.register(driver)

        self.assertEqual(
            registry.product_parameter_names("engine-a-driver"),
            driver.descriptor.parameter_names,
        )

        driver.product_parameter_names = ("profile_version", "resolution_preset")
        self.assertEqual(
            registry.product_parameter_names("engine-a-driver"),
            ("profile_version", "resolution_preset"),
        )

        driver.product_parameter_names = ("duplicate", "duplicate")
        with self.assertRaisesRegex(
            ValueError, "video_driver_product_parameter_names_invalid"
        ):
            registry.product_parameter_names("engine-a-driver")

    def test_registry_records_only_bounded_measured_driver_progress(self):
        recorder = BoundedVideoRuntimeEventRecorder()
        callback_values = []

        class ProgressDriver(Driver):
            async def execute(self, request):
                self.calls += 1
                request.progress_callback(37, "sampling")
                request.progress_callback(42, "prompt:must-not-be-recorded")
                request.progress_callback(101, "sampling")
                return VideoExecutionResult(
                    self.result.runtime_id,
                    request.model,
                    self.result.media_type,
                    self.result.data,
                    self.result.width,
                    self.result.height,
                    self.result.frame_count,
                    self.result.fps,
                    self.descriptor.driver_id,
                    request.host_target,
                    request.artifact_fingerprint,
                )

        registry = VideoGenerationExecutionRegistry(observer=recorder)
        driver = ProgressDriver(self.result)
        registry.register(driver)
        request = replace(
            self.request,
            progress_callback=lambda percent, stage: callback_values.append(
                (percent, stage)
            ),
        )

        asyncio.run(registry.execute(request))

        self.assertEqual(
            callback_values,
            [
                (37, "sampling"),
                (42, "prompt:must-not-be-recorded"),
                (101, "sampling"),
            ],
        )
        events = tuple(
            item
            for item in recorder.snapshot(request_id="request-1")
            if item.event_name == "driver_progress"
        )
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].event_name, "driver_progress")
        self.assertEqual(events[0].component, "driver")
        self.assertEqual(events[0].outcome, "progress")
        self.assertEqual(
            dict(events[0].attributes),
            {"progress_percent": 37, "progress_stage": "sampling"},
        )
        self.assertEqual(
            dict(events[1].attributes),
            {"progress_percent": 42, "progress_stage": "other"},
        )
        self.assertNotIn("prompt:must-not-be-recorded", repr(events))

    def test_registry_dispatches_product_through_exact_registered_executor(self):
        registry = VideoGenerationExecutionRegistry()
        driver = Driver(self.result)
        registry.register(driver)
        received = {}

        async def executor(common, parameters, request_context):
            received["common"] = common
            received["parameters"] = parameters
            received["request_context"] = request_context
            return {"status": "completed", "driver_id": "engine-a-driver"}

        registry.register_product_executor("engine-a-driver", executor)
        request_context = object()
        result = asyncio.run(
            registry.execute_product(
                "engine-a-driver",
                {"request_id": "product-request"},
                {"frames": 12},
                request_context,
            )
        )
        self.assertEqual(result["status"], "completed")
        self.assertIs(received["request_context"], request_context)
        with self.assertRaises(TypeError):
            received["common"]["request_id"] = "mutated"
        with self.assertRaises(TypeError):
            received["parameters"]["frames"] = 20

    def test_registry_resolves_product_model_through_exact_registered_driver(self):
        from agent.inference.video_model_package import VideoCapabilityDescriptor
        from agent.inference.video_model_resolution import VideoModelResolution

        resolution = VideoModelResolution(
            model=self.model,
            state="ready",
            manifest_fingerprint="c" * 64,
            capabilities=VideoCapabilityDescriptor(
                schema_version=1,
                state="known",
                modes=("text_to_video",),
                output_formats=("mp4",),
            ),
            components=(),
            artifacts=(self.artifact,),
        )

        class ProductModelDriver(Driver):
            async def resolve_product_model(self, inventory_model):
                self.inventory_model = inventory_model
                return resolution

        recorder = BoundedVideoRuntimeEventRecorder()
        registry = VideoGenerationExecutionRegistry(observer=recorder)
        driver = ProductModelDriver(self.result)
        registry.register(driver)
        resolved = asyncio.run(
            registry.resolve_product_model(
                "engine-a-driver",
                {"model_id": "trusted-inventory-entry"},
            )
        )
        self.assertIs(resolved, resolution)
        self.assertEqual(driver.inventory_model["model_id"], "trusted-inventory-entry")
        model_events = recorder.snapshot(request_id="resolve:publisher/model")
        self.assertEqual(len(model_events), 1)
        self.assertEqual(model_events[0].event_name, "driver_model_resolved")
        self.assertEqual(model_events[0].attributes["resolution_status"], "ready")
        with self.assertRaises(TypeError):
            driver.inventory_model["model_id"] = "mutated"

    def test_registry_resolves_product_runtime_through_exact_registered_driver(self):
        from types import SimpleNamespace

        from agent.inference.runtime_packages import PlatformTarget
        from agent.inference.video_model_package import VideoCapabilityDescriptor
        from agent.inference.video_model_resolution import VideoModelResolution

        model_resolution = VideoModelResolution(
            model=self.model,
            state="ready",
            manifest_fingerprint="c" * 64,
            capabilities=VideoCapabilityDescriptor(
                schema_version=1,
                state="known",
                modes=("text_to_video",),
                output_formats=("mp4",),
            ),
            components=(),
            artifacts=(self.artifact,),
        )
        target = PlatformTarget("linux", "x86_64", "cpu", "generic")
        runtime = VideoRuntimeIdentity(
            "engine-a",
            "1.0.0",
            target,
            "c" * 64,
            "d" * 64,
            1,
            "e" * 64,
        )

        class ProductRuntimeDriver(Driver):
            async def resolve_product_runtime(self, received_model):
                self.received_model = received_model
                return SimpleNamespace(
                    ready=True,
                    driver_id=self.descriptor.driver_id,
                    host_target=target,
                    runtime=runtime,
                    reason_code=None,
                )

        recorder = BoundedVideoRuntimeEventRecorder()
        registry = VideoGenerationExecutionRegistry(observer=recorder)
        driver = ProductRuntimeDriver(self.result)
        registry.register(driver)
        resolved = asyncio.run(
            registry.resolve_product_runtime(
                "engine-a-driver",
                model_resolution,
            )
        )
        self.assertTrue(resolved.ready)
        self.assertIs(driver.received_model, model_resolution)
        self.assertEqual(resolved.runtime, runtime)
        runtime_events = recorder.snapshot(request_id="resolve:publisher/model")
        self.assertEqual(len(runtime_events), 1)
        self.assertEqual(runtime_events[0].event_name, "driver_runtime_resolved")
        self.assertEqual(runtime_events[0].attributes["resolution_status"], "ready")

    def test_registry_rejects_product_runtime_resolution_for_wrong_driver(self):
        from types import SimpleNamespace

        from agent.inference.runtime_packages import PlatformTarget
        from agent.inference.video_model_package import VideoCapabilityDescriptor
        from agent.inference.video_model_resolution import VideoModelResolution

        model_resolution = VideoModelResolution(
            model=self.model,
            state="ready",
            manifest_fingerprint="c" * 64,
            capabilities=VideoCapabilityDescriptor(
                schema_version=1,
                state="known",
                modes=("text_to_video",),
                output_formats=("mp4",),
            ),
            components=(),
            artifacts=(self.artifact,),
        )
        target = PlatformTarget("linux", "x86_64", "cpu", "generic")

        class InvalidRuntimeDriver(Driver):
            async def resolve_product_runtime(self, _model):
                return SimpleNamespace(
                    ready=True,
                    driver_id="another-driver",
                    host_target=target,
                    runtime=None,
                    reason_code=None,
                )

        registry = VideoGenerationExecutionRegistry()
        registry.register(InvalidRuntimeDriver(self.result))
        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(
                registry.resolve_product_runtime(
                    "engine-a-driver",
                    model_resolution,
                )
            )
        self.assertEqual(
            error.exception.reason_code,
            "VIDEO_DRIVER_RUNTIME_RESOLUTION_INVALID",
        )

    def test_registry_rejects_product_model_resolution_from_wrong_driver_family(self):
        from agent.inference.video_model_package import VideoCapabilityDescriptor
        from agent.inference.video_model_resolution import VideoModelResolution

        wrong_model = VideoModelIdentity(
            "publisher/model",
            "revision-1",
            "other-architecture",
            "video_generation",
            "format-a",
            "a" * 64,
        )
        resolution = VideoModelResolution(
            model=wrong_model,
            state="ready",
            manifest_fingerprint="c" * 64,
            capabilities=VideoCapabilityDescriptor(
                schema_version=1,
                state="known",
                modes=("text_to_video",),
                output_formats=("mp4",),
            ),
            components=(),
            artifacts=(self.artifact,),
        )

        class ProductModelDriver(Driver):
            async def resolve_product_model(self, _inventory_model):
                return resolution

        registry = VideoGenerationExecutionRegistry()
        registry.register(ProductModelDriver(self.result))
        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(
                registry.resolve_product_model(
                    "engine-a-driver",
                    {"model_id": "trusted-inventory-entry"},
                )
            )
        self.assertEqual(
            error.exception.reason_code,
            "VIDEO_DRIVER_MODEL_RESOLUTION_INVALID",
        )

    def test_registry_binds_registered_driver_id_to_product_response(self):
        registry = VideoGenerationExecutionRegistry()
        registry.register(Driver(self.result))

        async def executor(_common, _parameters, _request):
            return {"status": "completed"}

        registry.register_product_executor("engine-a-driver", executor)
        result = asyncio.run(
            registry.execute_product(
                "engine-a-driver",
                {},
                {},
                object(),
            )
        )
        self.assertEqual(result["driver_id"], "engine-a-driver")

    def test_registry_rejects_product_parameters_shadowing_common_envelope(self):
        registry = VideoGenerationExecutionRegistry()
        registry.register(Driver(self.result))

        async def executor(_common, _parameters, _request):
            return {"status": "completed"}

        registry.register_product_executor("engine-a-driver", executor)
        with self.assertRaisesRegex(ValueError, "context_invalid"):
            asyncio.run(
                registry.execute_product(
                    "engine-a-driver",
                    {"provider_id": "trusted-provider"},
                    {"provider_id": "untrusted-override"},
                    object(),
                )
            )

    def test_registry_product_dispatch_fails_closed_without_registered_executor(self):
        registry = VideoGenerationExecutionRegistry()
        registry.register(Driver(self.result))
        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(
                registry.execute_product(
                    "engine-a-driver",
                    {},
                    {},
                    object(),
                )
            )
        self.assertEqual(
            error.exception.reason_code,
            "VIDEO_DRIVER_PRODUCT_DISPATCH_UNAVAILABLE",
        )

    def test_registry_rejects_duplicate_or_unbound_product_executor(self):
        registry = VideoGenerationExecutionRegistry()

        async def executor(_common, _parameters, _request):
            return {"status": "completed"}

        with self.assertRaisesRegex(ValueError, "registration_invalid"):
            registry.register_product_executor("missing-driver", executor)
        registry.register(Driver(self.result))
        registry.register_product_executor("engine-a-driver", executor)
        with self.assertRaisesRegex(ValueError, "registration_invalid"):
            registry.register_product_executor("engine-a-driver", executor)

    def test_registry_normalizes_product_parameters_through_registered_driver(self):
        class ProductParameterDriver(Driver):
            def normalize_product_parameters(self, parameters):
                if set(parameters) - {"frames", "seed"}:
                    raise ValueError("parameters_invalid")
                return {
                    "frames": parameters.get("frames", 12),
                    "seed": parameters.get("seed", 7),
                }

        registry = VideoGenerationExecutionRegistry()
        registry.register(ProductParameterDriver(self.result))
        normalized = registry.normalize_product_parameters(
            "engine-a-driver", {"frames": 20}
        )
        self.assertEqual(dict(normalized), {"frames": 20, "seed": 7})
        with self.assertRaises(TypeError):
            normalized["seed"] = 9
        with self.assertRaisesRegex(ValueError, "parameters_invalid"):
            registry.normalize_product_parameters(
                "engine-a-driver", {"untrusted": "value"}
            )

    def test_product_parameter_normalization_fails_closed_without_driver_hook(self):
        registry = VideoGenerationExecutionRegistry()
        registry.register(Driver(self.result))
        with self.assertRaisesRegex(TypeError, "unsupported"):
            registry.normalize_product_parameters("engine-a-driver", {})
        with self.assertRaisesRegex(ValueError, "not_registered"):
            registry.normalize_product_parameters("missing-driver", {})

    def test_wan_and_cogvideox_drivers_own_strict_product_parameter_schemas(self):
        from agent.inference.cogvideox_video_driver import (
            CogVideoXDiffusersVideoDriver,
        )
        from agent.inference.wan_video_driver import (
            WanStableDiffusionCppVideoDriver,
        )

        wan = WanStableDiffusionCppVideoDriver()
        wan_defaults = wan.normalize_product_parameters({})
        self.assertEqual(wan_defaults["resolution_preset"], "480p")
        self.assertEqual(wan_defaults["output_codec"], "h264")
        with self.assertRaises(ValueError):
            wan.normalize_product_parameters({"untrusted_flag": True})
        with self.assertRaises(ValueError):
            wan.normalize_product_parameters(
                {
                    "output_container": "avi",
                    "output_codec": "h264",
                }
            )

        cogvideox = CogVideoXDiffusersVideoDriver()
        cog_defaults = cogvideox.normalize_product_parameters({})
        self.assertEqual(cog_defaults["num_frames"], 49)
        self.assertEqual(cog_defaults["fps"], 8)
        # Cross-field frame-sequence constraints belong to Product orchestration,
        # not generic field normalization.
        self.assertEqual(
            cogvideox.normalize_product_parameters({"num_frames": 10})["num_frames"],
            10,
        )
        with self.assertRaises(ValueError):
            cogvideox.normalize_product_parameters({"untrusted_flag": True})

    def test_request_parameters_are_immutable(self):
        with self.assertRaises(TypeError):
            self.request.parameters["frames"] = 20

    def test_request_rejects_non_video_task(self):
        model = VideoModelIdentity(
            "publisher/model",
            "revision-1",
            "architecture-a",
            "text_generation",
            "format-a",
            "a" * 64,
        )
        with self.assertRaisesRegex(ValueError, "task_unsupported"):
            VideoExecutionRequest(
                "request-1",
                "engine-a",
                self.request.host_target,
                model,
                "text_to_video",
                "scene",
                {},
                (self.artifact,),
                30,
            )

    def test_registry_requires_explicit_driver_registration(self):
        with self.assertRaises(RuntimeInferenceError) as error:
            VideoGenerationExecutionRegistry().resolve(self.request)
        self.assertEqual(
            error.exception.code,
            RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED.value,
        )

    def test_inventory_candidate_projection_is_driver_owned_and_fail_closed(self):
        registry = VideoGenerationExecutionRegistry()
        selected = Driver(self.result)
        registry.register(selected)
        self.assertEqual(
            registry.inventory_candidate_driver_ids(
                {"candidate_architecture": "architecture-a"}
            ),
            ("engine-a-driver",),
        )
        self.assertEqual(
            registry.inventory_candidate_driver_ids(
                {"candidate_architecture": "architecture-unknown"}
            ),
            (),
        )

    def test_ambiguous_inventory_candidates_are_reported_without_order_selection(self):
        registry = VideoGenerationExecutionRegistry()
        registry.register(Driver(self.result, driver_id="engine-a-one"))
        registry.register(Driver(self.result, driver_id="engine-a-two"))
        self.assertEqual(
            registry.inventory_candidate_driver_ids(
                {"candidate_architecture": "architecture-a"}
            ),
            ("engine-a-one", "engine-a-two"),
        )

    def test_generic_readiness_fails_closed_without_driver_hook(self):
        registry = VideoGenerationExecutionRegistry()
        registry.register(Driver(self.result))
        readiness = asyncio.run(
            registry.resolve_readiness(
                "engine-a-driver", {"candidate_architecture": "architecture-a"}
            )
        )
        self.assertFalse(readiness["ready"])
        self.assertEqual(
            readiness["reason_code"], "VIDEO_DRIVER_READINESS_UNAVAILABLE"
        )

    def test_generic_readiness_emits_correlated_blocked_event_without_dispatch(self):
        recorder = BoundedVideoRuntimeEventRecorder()
        registry = VideoGenerationExecutionRegistry(observer=recorder)
        driver = Driver(self.result)
        registry.register(driver)
        model = {
            "model_id": "publisher/model",
            "candidate_architecture": "architecture-a",
        }
        readiness = asyncio.run(
            registry.resolve_readiness("engine-a-driver", model)
        )
        self.assertFalse(readiness["ready"])
        self.assertEqual(readiness["reason_code"], "VIDEO_DRIVER_READINESS_UNAVAILABLE")
        events = recorder.snapshot(request_id="readiness:publisher/model")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_name, "driver_readiness_resolved")
        self.assertEqual(events[0].component, "driver")
        self.assertEqual(events[0].driver_id, "engine-a-driver")
        self.assertEqual(events[0].outcome, "succeeded")
        self.assertEqual(events[0].reason_code, "VIDEO_DRIVER_READINESS_UNAVAILABLE")
        self.assertEqual(
            dict(events[0].attributes), {"readiness_status": "blocked"}
        )
        self.assertGreaterEqual(events[0].duration_ms, 0)

    def test_generic_readiness_resolver_failure_emits_failed_event(self):
        class RaisingReadinessDriver(Driver):
            async def resolve_readiness(self, _inventory_model):
                raise RuntimeError("private resolver detail")

        recorder = BoundedVideoRuntimeEventRecorder()
        registry = VideoGenerationExecutionRegistry(observer=recorder)
        registry.register(RaisingReadinessDriver(self.result))
        readiness = asyncio.run(
            registry.resolve_readiness(
                "engine-a-driver", {"model_id": "publisher/model"}
            )
        )
        self.assertFalse(readiness["ready"])
        self.assertEqual(
            readiness["reason_code"], "VIDEO_DRIVER_READINESS_FAILED"
        )
        events = recorder.snapshot(request_id="readiness:publisher/model")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].outcome, "failed")
        self.assertEqual(events[0].reason_code, "VIDEO_DRIVER_READINESS_FAILED")
        self.assertNotIn("private resolver detail", repr(events[0]))

    def test_generic_readiness_delegates_to_registered_driver_and_validates_claim(self):
        class ReadinessDriver(Driver):
            async def resolve_readiness(self, inventory_model):
                self.received_model = inventory_model
                return {
                    "ready": True,
                    "driver_id": self.descriptor.driver_id,
                    "architecture": "architecture-a",
                    "mode": "text_to_video",
                    "modes": ["text_to_video"],
                    "package_ready": True,
                    "runtime_ready": True,
                    "runtime_id": "engine-a",
                    "runtime_version": "1.0.0",
                    "model_fingerprint": "a" * 64,
                    "runtime_fingerprint": "b" * 64,
                    "driver_preflight": {
                        "title": "Engine A",
                        "mode": "text_to_video",
                        "summary": "Prompt-to-video",
                        "parameters": [],
                    },
                    "reason_code": None,
                }

        recorder = BoundedVideoRuntimeEventRecorder()
        registry = VideoGenerationExecutionRegistry(observer=recorder)
        driver = ReadinessDriver(self.result)
        registry.register(driver)
        model = {
            "model_id": "publisher/model",
            "candidate_architecture": "architecture-a",
        }
        readiness = asyncio.run(registry.resolve_readiness("engine-a-driver", model))
        self.assertTrue(readiness["ready"])
        self.assertIs(driver.received_model, model)
        self.assertEqual(readiness["runtime_id"], "engine-a")
        self.assertEqual(readiness["driver_preflight"]["parameters"], [])
        events = recorder.snapshot(request_id="readiness:publisher/model")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_name, "driver_readiness_resolved")
        self.assertEqual(events[0].outcome, "succeeded")
        self.assertIsNone(events[0].reason_code)
        self.assertEqual(dict(events[0].attributes), {"readiness_status": "ready"})

    def test_generic_readiness_rejects_unqualified_ready_claim(self):
        class InvalidReadinessDriver(Driver):
            def resolve_readiness(self, _inventory_model):
                return {
                    "ready": True,
                    "driver_id": self.descriptor.driver_id,
                    "architecture": "architecture-a",
                    "mode": "text_to_video",
                    "package_ready": True,
                    "runtime_ready": True,
                    "runtime_id": "engine-a",
                    "model_fingerprint": "not-a-fingerprint",
                    "runtime_fingerprint": "b" * 64,
                    "driver_preflight": {
                        "title": "Engine A",
                        "mode": "text_to_video",
                        "summary": "Prompt-to-video",
                        "parameters": [],
                    },
                }

        registry = VideoGenerationExecutionRegistry()
        registry.register(InvalidReadinessDriver(self.result))
        readiness = asyncio.run(
            registry.resolve_readiness(
                "engine-a-driver", {"candidate_architecture": "architecture-a"}
            )
        )
        self.assertFalse(readiness["ready"])
        self.assertEqual(
            readiness["reason_code"], "VIDEO_DRIVER_READINESS_RESPONSE_INVALID"
        )

    def test_generic_readiness_rejects_runtime_ready_without_ready_claim(self):
        class ContradictoryReadinessDriver(Driver):
            def resolve_readiness(self, _inventory_model):
                return {
                    "ready": False,
                    "driver_id": self.descriptor.driver_id,
                    "package_ready": True,
                    "runtime_ready": True,
                    "reason_code": "VIDEO_RUNTIME_NOT_QUALIFIED",
                }

        registry = VideoGenerationExecutionRegistry()
        registry.register(ContradictoryReadinessDriver(self.result))
        readiness = asyncio.run(
            registry.resolve_readiness(
                "engine-a-driver", {"candidate_architecture": "architecture-a"}
            )
        )
        self.assertFalse(readiness["ready"])
        self.assertFalse(readiness["runtime_ready"])
        self.assertEqual(
            readiness["reason_code"], "VIDEO_DRIVER_READINESS_RESPONSE_INVALID"
        )

    def test_generic_readiness_keeps_unregistered_driver_blocked(self):
        readiness = asyncio.run(
            VideoGenerationExecutionRegistry().resolve_readiness(
                "future-driver", {"candidate_architecture": "architecture-a"}
            )
        )
        self.assertFalse(readiness["ready"])
        self.assertEqual(readiness["driver_id"], "future-driver")
        self.assertEqual(readiness["reason_code"], "VIDEO_DRIVER_NOT_REGISTERED")

    def test_registry_executes_exactly_one_compatible_driver(self):
        recorder = BoundedVideoRuntimeEventRecorder()
        registry = VideoGenerationExecutionRegistry(observer=recorder)
        driver = Driver(self.result)
        registry.register(driver)
        self.assertEqual(asyncio.run(registry.execute(self.request)), self.result)
        self.assertEqual(driver.calls, 1)
        self.assertEqual(
            [event.event_name for event in recorder.snapshot(self.request.request_id)],
            ["driver_dispatched", "driver_completed"],
        )
        self.assertEqual(
            [event.driver_id for event in recorder.snapshot(self.request.request_id)],
            ["engine-a-driver", "engine-a-driver"],
        )

    def test_unsupported_request_fails_before_driver_execution(self):
        registry = VideoGenerationExecutionRegistry()
        driver = Driver(self.result, supported=False)
        registry.register(driver)
        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(registry.execute(self.request))
        self.assertEqual(
            error.exception.code, RuntimeInferenceFailureCode.TASK_UNSUPPORTED.value
        )
        self.assertEqual(driver.calls, 0)

    def test_result_must_match_exact_runtime_and_model(self):
        registry = VideoGenerationExecutionRegistry()
        mismatch = VideoExecutionResult(
            "engine-b",
            self.model,
            "video/mp4",
            b"0" * 16,
            640,
            360,
            12,
            24.0,
            "engine-a-driver",
            self.request.host_target,
            self.request.artifact_fingerprint,
        )
        registry.register(Driver(mismatch))
        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(registry.execute(self.request))
        self.assertEqual(
            error.exception.code, RuntimeInferenceFailureCode.RESPONSE_INVALID.value
        )

    def test_duplicate_driver_id_is_rejected(self):
        registry = VideoGenerationExecutionRegistry()
        registry.register(Driver(self.result))
        with self.assertRaisesRegex(ValueError, "registration_invalid"):
            registry.register(Driver(self.result))

    def test_multiple_disjoint_drivers_can_share_one_runtime(self):
        registry = VideoGenerationExecutionRegistry()
        selected = Driver(self.result)
        registry.register(selected)
        registry.register(
            Driver(
                self.result,
                driver_id="engine-a-arch-b",
                architecture="architecture-b",
            )
        )
        self.assertIs(registry.resolve(self.request), selected)

    def test_registry_uses_registration_time_descriptor_snapshot(self):
        registry = VideoGenerationExecutionRegistry()
        driver = Driver(self.result)
        registry.register(driver)
        driver.descriptor = VideoGenerationDriverDescriptor(
            "swapped-driver",
            "engine-a",
            ("architecture-b",),
            ("video_generation",),
            ("text_to_video",),
            ("format-a",),
            ("primary_model",),
            (self.request.host_target,),
            ("frames", "seed"),
        )
        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(registry.execute(self.request))
        self.assertEqual(
            error.exception.code, RuntimeInferenceFailureCode.RESPONSE_INVALID.value
        )

    def test_ambiguous_matching_drivers_fail_closed(self):
        registry = VideoGenerationExecutionRegistry()
        registry.register(Driver(self.result, driver_id="engine-a-one"))
        registry.register(Driver(self.result, driver_id="engine-a-two"))
        with self.assertRaises(RuntimeInferenceError) as error:
            registry.resolve(self.request)
        self.assertEqual(
            error.exception.code, RuntimeInferenceFailureCode.DRIVER_AMBIGUOUS.value
        )

    def test_descriptor_rejects_wrong_host_and_unlisted_parameter(self):
        registry = VideoGenerationExecutionRegistry()
        registry.register(Driver(self.result))
        wrong_host = VideoExecutionRequest(
            "request-host",
            "engine-a",
            RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cuda"),
            self.model,
            "text_to_video",
            "scene",
            {"frames": 12, "seed": 7},
            (self.artifact,),
            30,
        )
        with self.assertRaises(RuntimeInferenceError):
            registry.resolve(wrong_host)
        wrong_parameter = VideoExecutionRequest(
            "request-param",
            "engine-a",
            self.request.host_target,
            self.model,
            "text_to_video",
            "scene",
            {"frames": 12, "seed": 7, "native_flag": "--unsafe"},
            (self.artifact,),
            30,
        )
        with self.assertRaises(RuntimeInferenceError):
            registry.resolve(wrong_parameter)

    def test_result_requires_exact_driver_host_and_artifact_provenance(self):
        class ProvenanceMismatchDriver(Driver):
            async def execute(self, request):
                self.calls += 1
                return VideoExecutionResult(
                    self.runtime_id,
                    request.model,
                    "video/mp4",
                    b"0" * 16,
                    640,
                    360,
                    12,
                    24.0,
                    self.descriptor.driver_id,
                    request.host_target,
                    "f" * 64,
                )

        registry = VideoGenerationExecutionRegistry()
        driver = ProvenanceMismatchDriver(self.result)
        registry.register(driver)
        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(registry.execute(self.request))
        self.assertEqual(
            error.exception.code, RuntimeInferenceFailureCode.RESPONSE_INVALID.value
        )
        self.assertEqual(driver.calls, 1)

    def test_observer_failure_does_not_change_successful_driver_execution(self):
        class BrokenObserver:
            def record(self, event):
                raise RuntimeError("telemetry sink unavailable")

        registry = VideoGenerationExecutionRegistry(observer=BrokenObserver())
        driver = Driver(self.result)
        registry.register(driver)

        result = asyncio.run(registry.execute(self.request))

        self.assertEqual(result.data, self.result.data)
        self.assertEqual(result.driver_id, "engine-a-driver")
        self.assertEqual(driver.calls, 1)

    def test_observer_failure_does_not_mask_driver_execution_failure(self):
        class BrokenObserver:
            def record(self, event):
                raise RuntimeError("telemetry sink unavailable")

        class FailingDriver(Driver):
            async def execute(self, request):
                self.calls += 1
                raise RuntimeError("driver execution failed")

        registry = VideoGenerationExecutionRegistry(observer=BrokenObserver())
        driver = FailingDriver(self.result)
        registry.register(driver)

        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(registry.execute(self.request))

        self.assertEqual(
            error.exception.code, RuntimeInferenceFailureCode.EXECUTION_FAILED.value
        )
        self.assertEqual(driver.calls, 1)

    def test_timeout_dispatches_once_without_retry(self):
        class SlowDriver(Driver):
            async def execute(self, request):
                self.calls += 1
                await asyncio.sleep(1.1)
                return self.result

        recorder = BoundedVideoRuntimeEventRecorder()
        registry = VideoGenerationExecutionRegistry(observer=recorder)
        driver = SlowDriver(self.result)
        registry.register(driver)
        short = VideoExecutionRequest(
            "request-2",
            "engine-a",
            self.request.host_target,
            self.model,
            "text_to_video",
            "scene",
            {},
            (self.artifact,),
            1,
        )
        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(registry.execute(short))
        self.assertEqual(
            error.exception.code, RuntimeInferenceFailureCode.DEADLINE_EXCEEDED.value
        )
        self.assertEqual(driver.calls, 1)
        events = recorder.snapshot("request-2")
        self.assertEqual(
            [event.event_name for event in events],
            ["driver_dispatched", "driver_failed"],
        )
        self.assertEqual(
            events[-1].reason_code,
            RuntimeInferenceFailureCode.DEADLINE_EXCEEDED.value,
        )

    def test_external_cancellation_emits_one_terminal_event_without_retry(self):
        class WaitingDriver(Driver):
            def __init__(self, result):
                super().__init__(result)
                self.started = asyncio.Event()

            async def execute(self, request):
                self.calls += 1
                self.started.set()
                await asyncio.Event().wait()
                return self.result

        async def run():
            recorder = BoundedVideoRuntimeEventRecorder()
            registry = VideoGenerationExecutionRegistry(observer=recorder)
            driver = WaitingDriver(self.result)
            registry.register(driver)
            task = asyncio.create_task(registry.execute(self.request))
            await driver.started.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            events = recorder.snapshot(self.request.request_id)
            self.assertEqual(
                [event.event_name for event in events],
                ["driver_dispatched", "driver_cancelled"],
            )
            self.assertEqual(events[-1].driver_id, "engine-a-driver")
            self.assertEqual(events[-1].outcome, "cancelled")
            self.assertIsNone(events[-1].reason_code)
            self.assertEqual(driver.calls, 1)

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
