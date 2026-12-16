from __future__ import annotations

import asyncio
import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)
from agent.inference.video_benchmark_framework import (
    VideoBenchmarkEnvironment,
    VideoBenchmarkFramework,
    VideoBenchmarkScenario,
)
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoExecutionResult,
    VideoGenerationDriverDescriptor,
    VideoGenerationExecutionRegistry,
    VideoModelArtifact,
    VideoModelIdentity,
)


class _ModelFamilyDriver:
    def __init__(
        self,
        *,
        runtime_id: str,
        architecture: str,
        artifact_format: str,
        host_target: RuntimeInferenceHostTarget,
        media_type: str,
        model: VideoModelIdentity,
        artifact_manifest: tuple[tuple[str, str], ...],
    ) -> None:
        self.runtime_id = runtime_id
        self.descriptor = VideoGenerationDriverDescriptor(
            f"{runtime_id}-driver", runtime_id, (architecture,), ("video_generation",),
            ("text_to_video",), (artifact_format,),
            tuple(role for role, _ in artifact_manifest), (host_target,),
            ("frames", "fps", "seed"),
        )
        self.architecture = architecture
        self.artifact_format = artifact_format
        self.host_target = host_target
        self.media_type = media_type
        self.model = model
        self.artifact_manifest = artifact_manifest
        self.calls = 0

    def supports(self, request: VideoExecutionRequest) -> bool:
        return (
            request.runtime_id == self.runtime_id
            and request.model == self.model
            and request.model.architecture == self.architecture
            and request.model.artifact_format == self.artifact_format
            and tuple(sorted((item.role, item.sha256) for item in request.artifacts))
            == self.artifact_manifest
            and request.host_target == self.host_target
        )

    async def execute(self, request: VideoExecutionRequest) -> VideoExecutionResult:
        self.calls += 1
        return VideoExecutionResult(
            runtime_id=self.runtime_id,
            model=request.model,
            media_type=self.media_type,
            data=(self.architecture.encode("ascii") + b"-output-payload"),
            width=480,
            height=864,
            frame_count=33,
            fps=16.0,
            driver_id=self.descriptor.driver_id,
            host_target=request.host_target,
            artifact_fingerprint=request.artifact_fingerprint,
        )


class VideoCrossModelAcceptanceTests(unittest.TestCase):
    """Contract-level matrix; fixture drivers do not claim real inference."""

    def setUp(self) -> None:
        self.temp = TemporaryDirectory()
        self.wan_artifacts = self._artifacts("wan", (
            ("primary_model", b"wan-model-fixture"),
            ("vae", b"wan-vae-fixture"),
            ("text_encoder", b"wan-umt5-fixture"),
        ))
        self.cogvideo_artifacts = self._artifacts("cogvideo", (
            ("primary_model", b"cogvideox-model-fixture"),
        ))
        self.wan_host = RuntimeInferenceHostTarget(
            "darwin", "arm64", "macos-arm64", "cpu",
        )
        self.cogvideo_host = RuntimeInferenceHostTarget(
            "linux", "x86_64", "generic", "cuda",
        )
        self.wan_model = VideoModelIdentity(
            model_id="wan2.2-ti2v-5b",
            revision="fixture-revision",
            architecture="wan22_ti2v",
            task="video_generation",
            artifact_format="gguf",
            fingerprint="a" * 64,
        )
        self.cogvideo_model = VideoModelIdentity(
            model_id="cogvideox-5b",
            revision="fixture-revision",
            architecture="cogvideox_t2v",
            task="video_generation",
            artifact_format="safetensors",
            fingerprint="b" * 64,
        )
        self.prompt = "A coastal lighthouse at sunrise with natural wave motion."
        self.parameters = {"frames": 33, "fps": 16, "seed": 42}

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _artifacts(self, prefix: str, entries: tuple[tuple[str, bytes], ...]):
        artifacts = []
        for role, payload in entries:
            path = Path(self.temp.name) / f"{prefix}-{role}.fixture"
            path.write_bytes(payload)
            artifacts.append(VideoModelArtifact(
                role=role,
                path=path,
                size_bytes=len(payload),
                sha256=hashlib.sha256(payload).hexdigest(),
            ))
        return tuple(artifacts)

    def _request(
        self,
        *,
        request_id: str,
        runtime_id: str,
        host_target: RuntimeInferenceHostTarget,
        model: VideoModelIdentity,
        artifacts: tuple[VideoModelArtifact, ...] | None = None,
    ) -> VideoExecutionRequest:
        if artifacts is None:
            artifacts = self.wan_artifacts if model == self.wan_model else self.cogvideo_artifacts
        return VideoExecutionRequest(
            request_id=request_id,
            runtime_id=runtime_id,
            host_target=host_target,
            model=model,
            mode="text_to_video",
            prompt=self.prompt,
            parameters=self.parameters,
            artifacts=artifacts,
            timeout_seconds=30,
        )

    def _environment(
        self,
        host_target: RuntimeInferenceHostTarget,
        *,
        os_version: str,
        chip: str,
        memory_bytes: int,
    ) -> VideoBenchmarkEnvironment:
        return VideoBenchmarkEnvironment(
            host_target=host_target,
            os_version=os_version,
            chip=chip,
            unified_memory_bytes=memory_bytes,
            app_commit="d" * 40,
        )

    def test_wan_and_cogvideox_pass_their_exact_model_runtime_host_contracts(self) -> None:
        registry = VideoGenerationExecutionRegistry()
        wan_driver = _ModelFamilyDriver(
            runtime_id="stable-diffusion-cpp",
            architecture="wan22_ti2v",
            artifact_format="gguf",
            host_target=self.wan_host,
            media_type="video/x-msvideo",
            model=self.wan_model,
            artifact_manifest=tuple(sorted((item.role, item.sha256) for item in self.wan_artifacts)),
        )
        cogvideo_driver = _ModelFamilyDriver(
            runtime_id="diffusers",
            architecture="cogvideox_t2v",
            artifact_format="safetensors",
            host_target=self.cogvideo_host,
            media_type="video/mp4",
            model=self.cogvideo_model,
            artifact_manifest=tuple(sorted((item.role, item.sha256) for item in self.cogvideo_artifacts)),
        )
        registry.register(wan_driver)
        registry.register(cogvideo_driver)

        wan_request = self._request(
            request_id="wan-acceptance-1",
            runtime_id="stable-diffusion-cpp",
            host_target=self.wan_host,
            model=self.wan_model,
        )
        cogvideo_request = self._request(
            request_id="cogvideo-acceptance-1",
            runtime_id="diffusers",
            host_target=self.cogvideo_host,
            model=self.cogvideo_model,
        )

        wan_result, cogvideo_result = asyncio.run(self._execute_both(
            registry, wan_request, cogvideo_request,
        ))

        self.assertEqual(wan_result.runtime_id, "stable-diffusion-cpp")
        self.assertEqual(wan_result.model, self.wan_model)
        self.assertEqual(wan_result.media_type, "video/x-msvideo")
        self.assertEqual(cogvideo_result.runtime_id, "diffusers")
        self.assertEqual(cogvideo_result.model, self.cogvideo_model)
        self.assertEqual(cogvideo_result.media_type, "video/mp4")
        self.assertEqual(wan_driver.calls, 1)
        self.assertEqual(cogvideo_driver.calls, 1)

    async def _execute_both(self, registry, wan_request, cogvideo_request):
        wan_result = await registry.execute(wan_request)
        cogvideo_result = await registry.execute(cogvideo_request)
        return wan_result, cogvideo_result

    def test_benchmark_evidence_keeps_cross_host_subjects_separate(self) -> None:
        registry = VideoGenerationExecutionRegistry()
        registry.register(_ModelFamilyDriver(
            runtime_id="stable-diffusion-cpp",
            architecture="wan22_ti2v",
            artifact_format="gguf",
            host_target=self.wan_host,
            media_type="video/x-msvideo",
            model=self.wan_model,
            artifact_manifest=tuple(sorted((item.role, item.sha256) for item in self.wan_artifacts)),
        ))
        registry.register(_ModelFamilyDriver(
            runtime_id="diffusers",
            architecture="cogvideox_t2v",
            artifact_format="safetensors",
            host_target=self.cogvideo_host,
            media_type="video/mp4",
            model=self.cogvideo_model,
            artifact_manifest=tuple(sorted((item.role, item.sha256) for item in self.cogvideo_artifacts)),
        ))
        framework = VideoBenchmarkFramework()
        scenario_id = "coastal-lighthouse"

        wan_request = self._request(
            request_id="wan-benchmark-template",
            runtime_id="stable-diffusion-cpp",
            host_target=self.wan_host,
            model=self.wan_model,
        )
        cogvideo_request = self._request(
            request_id="cogvideo-benchmark-template",
            runtime_id="diffusers",
            host_target=self.cogvideo_host,
            model=self.cogvideo_model,
        )
        wan_environment = self._environment(
            self.wan_host, os_version="27.0", chip="Apple-M-series",
            memory_bytes=16 * 1024**3,
        )
        cogvideo_environment = self._environment(
            self.cogvideo_host, os_version="Linux-kernel-host",
            chip="NVIDIA-CUDA-host", memory_bytes=64 * 1024**3,
        )

        wan_runs, cogvideo_runs = asyncio.run(self._benchmark_both(
            framework, registry, scenario_id, wan_request, wan_environment,
            cogvideo_request, cogvideo_environment,
        ))
        self.assertEqual(wan_runs[0].outcome, "succeeded")
        self.assertEqual(cogvideo_runs[0].outcome, "succeeded")
        self.assertNotEqual(wan_runs[0].subject_fingerprint, cogvideo_runs[0].subject_fingerprint)
        self.assertNotEqual(wan_runs[0].host_fingerprint, cogvideo_runs[0].host_fingerprint)

        wan_summary = framework.summarize(scenario_id, wan_runs[0].subject_fingerprint)
        cogvideo_summary = framework.summarize(scenario_id, cogvideo_runs[0].subject_fingerprint)
        with self.assertRaisesRegex(ValueError, "comparison_scope_mismatch"):
            framework.compare(wan_summary, cogvideo_summary)

    async def _benchmark_both(
        self,
        framework,
        registry,
        scenario_id,
        wan_request,
        wan_environment,
        cogvideo_request,
        cogvideo_environment,
    ):
        wan_runs = await framework.run_scenario(
            VideoBenchmarkScenario(scenario_id, wan_request, repetitions=1),
            wan_environment,
            registry.execute,
            runtime_build="fixture-wan-runtime",
        )
        cogvideo_runs = await framework.run_scenario(
            VideoBenchmarkScenario(scenario_id, cogvideo_request, repetitions=1),
            cogvideo_environment,
            registry.execute,
            runtime_build="fixture-diffusers-runtime",
        )
        return wan_runs, cogvideo_runs

    def test_model_revision_fingerprint_and_artifact_manifest_are_exact(self) -> None:
        registry = VideoGenerationExecutionRegistry()
        wan_driver = _ModelFamilyDriver(
            runtime_id="stable-diffusion-cpp",
            architecture="wan22_ti2v",
            artifact_format="gguf",
            host_target=self.wan_host,
            media_type="video/x-msvideo",
            model=self.wan_model,
            artifact_manifest=tuple(sorted((item.role, item.sha256) for item in self.wan_artifacts)),
        )
        registry.register(wan_driver)

        wrong_revision = VideoModelIdentity(
            model_id=self.wan_model.model_id,
            revision="unexpected-revision",
            architecture=self.wan_model.architecture,
            task=self.wan_model.task,
            artifact_format=self.wan_model.artifact_format,
            fingerprint=self.wan_model.fingerprint,
        )
        wrong_fingerprint = VideoModelIdentity(
            model_id=self.wan_model.model_id,
            revision=self.wan_model.revision,
            architecture=self.wan_model.architecture,
            task=self.wan_model.task,
            artifact_format=self.wan_model.artifact_format,
            fingerprint="e" * 64,
        )
        wrong_artifact = VideoModelArtifact(
            role=self.wan_artifacts[-1].role,
            path=self.wan_artifacts[-1].path,
            size_bytes=self.wan_artifacts[-1].size_bytes,
            sha256="f" * 64,
        )
        wrong_artifact_manifest = (*self.wan_artifacts[:-1], wrong_artifact)
        requests = (
            self._request(
                request_id="wan-wrong-revision",
                runtime_id="stable-diffusion-cpp",
                host_target=self.wan_host,
                model=wrong_revision,
                artifacts=self.wan_artifacts,
            ),
            self._request(
                request_id="wan-wrong-fingerprint",
                runtime_id="stable-diffusion-cpp",
                host_target=self.wan_host,
                model=wrong_fingerprint,
                artifacts=self.wan_artifacts,
            ),
            self._request(
                request_id="wan-missing-sidecar",
                runtime_id="stable-diffusion-cpp",
                host_target=self.wan_host,
                model=self.wan_model,
                artifacts=self.wan_artifacts[:-1],
            ),
            self._request(
                request_id="wan-wrong-artifact-digest",
                runtime_id="stable-diffusion-cpp",
                host_target=self.wan_host,
                model=self.wan_model,
                artifacts=wrong_artifact_manifest,
            ),
        )
        for request in requests:
            with self.subTest(request_id=request.request_id):
                with self.assertRaises(RuntimeInferenceError) as error:
                    asyncio.run(registry.execute(request))
                self.assertEqual(
                    error.exception.code,
                    RuntimeInferenceFailureCode.TASK_UNSUPPORTED.value,
                )
        self.assertEqual(wan_driver.calls, 0)

    def test_wrong_host_or_model_architecture_fails_before_driver_execution(self) -> None:
        registry = VideoGenerationExecutionRegistry()
        wan_driver = _ModelFamilyDriver(
            runtime_id="stable-diffusion-cpp",
            architecture="wan22_ti2v",
            artifact_format="gguf",
            host_target=self.wan_host,
            media_type="video/x-msvideo",
            model=self.wan_model,
            artifact_manifest=tuple(
                sorted((item.role, item.sha256) for item in self.wan_artifacts)
            ),
        )
        registry.register(wan_driver)
        wrong_host_request = self._request(
            request_id="wan-wrong-host",
            runtime_id="stable-diffusion-cpp",
            host_target=self.cogvideo_host,
            model=self.wan_model,
        )
        with self.assertRaises(RuntimeInferenceError) as error:
            asyncio.run(registry.execute(wrong_host_request))
        self.assertEqual(
            error.exception.code,
            RuntimeInferenceFailureCode.TASK_UNSUPPORTED.value,
        )
        self.assertEqual(wan_driver.calls, 0)


if __name__ == "__main__":
    unittest.main()
