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
from agent.inference.video_benchmark_framework import (
    VideoBenchmarkEnvironment,
    VideoBenchmarkFramework,
    VideoBenchmarkMetric,
    VideoBenchmarkScenario,
)
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoExecutionResult,
    VideoModelArtifact,
    VideoModelIdentity,
)


class VideoBenchmarkFrameworkTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        path = Path(self.temp.name) / "model.bin"
        path.write_bytes(b"benchmark-model")
        self.artifact = VideoModelArtifact(
            "primary_model", path, path.stat().st_size, "b" * 64,
        )
        self.host = RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "cpu")
        self.model = VideoModelIdentity(
            "publisher/model-a", "revision-1", "architecture-a", "video_generation",
            "gguf", "a" * 64,
        )
        self.request = self._request(self.model, "request-template")
        self.environment = VideoBenchmarkEnvironment(
            self.host, "27.0", "Apple M-series", 16 * 1024**3, "c" * 40,
        )
        self.result = VideoExecutionResult(
            "engine-a", self.model, "video/mp4", b"0" * 16, 640, 360, 12, 24.0,
        )

    def tearDown(self):
        self.temp.cleanup()

    def _request(self, model, request_id):
        return VideoExecutionRequest(
            request_id, "engine-a", self.host, model, "text_to_video",
            "A private prompt that must not be stored", {"frames": 12, "seed": 7},
            (self.artifact,), 30,
        )

    def test_runs_repetitions_once_and_records_only_bounded_evidence(self):
        framework = VideoBenchmarkFramework()
        calls = []

        async def execute(request):
            calls.append(request.request_id)
            return self.result

        scenario = VideoBenchmarkScenario("coastal-scene", self.request, repetitions=3)
        records = asyncio.run(framework.run_scenario(
            scenario, self.environment, execute, runtime_build="stable-diffusion.cpp-1",
        ))
        self.assertEqual(len(records), 3)
        self.assertEqual(len(set(calls)), 3)
        self.assertTrue(all(record.outcome == "succeeded" for record in records))
        self.assertEqual(records[0].metrics[0].name, "generation_duration_ms")
        self.assertEqual(records[0].metrics[1].value, 16)
        self.assertEqual(records[0].output_sha256, self.result.sha256)
        self.assertNotIn("private prompt", repr(framework.snapshot()))
        self.assertEqual(framework.snapshot("coastal-scene"), records)

    def test_failure_is_recorded_without_exception_text_or_retry(self):
        framework = VideoBenchmarkFramework()
        calls = 0

        async def execute(_request):
            nonlocal calls
            calls += 1
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.DEADLINE_EXCEEDED)

        records = asyncio.run(framework.run_scenario(
            VideoBenchmarkScenario("timeout-scene", self.request, repetitions=2),
            self.environment, execute, runtime_build="runtime-1",
        ))
        self.assertEqual(calls, 2)
        self.assertEqual([record.reason_code for record in records], ["DEADLINE_EXCEEDED"] * 2)
        self.assertTrue(all(record.outcome == "failed" for record in records))
        self.assertTrue(all(record.output_sha256 is None for record in records))

    def test_cancellation_is_recorded_and_propagated(self):
        framework = VideoBenchmarkFramework()

        async def execute(_request):
            raise asyncio.CancelledError

        with self.assertRaises(asyncio.CancelledError):
            asyncio.run(framework.run_scenario(
                VideoBenchmarkScenario("cancel-scene", self.request, repetitions=2),
                self.environment, execute, runtime_build="runtime-1",
            ))
        runs = framework.snapshot("cancel-scene")
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0].outcome, "cancelled")
        self.assertEqual(runs[0].reason_code, "cancelled")

    def test_rejects_host_target_mismatch_before_execution(self):
        framework = VideoBenchmarkFramework()
        other_host = VideoBenchmarkEnvironment(
            RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
            "1", "host", 8 * 1024**3, "c" * 40,
        )
        called = False

        async def execute(_request):
            nonlocal called
            called = True
            return self.result

        with self.assertRaisesRegex(ValueError, "host_target_mismatch"):
            asyncio.run(framework.run_scenario(
                VideoBenchmarkScenario("host-mismatch", self.request),
                other_host, execute, runtime_build="runtime-1",
            ))
        self.assertFalse(called)

    def test_summarizes_and_compares_only_matching_host_and_scenario(self):
        framework = VideoBenchmarkFramework()

        async def execute_baseline(_request):
            return self.result

        baseline_scenario = VideoBenchmarkScenario("same-scene", self.request, repetitions=2)
        baseline_runs = asyncio.run(framework.run_scenario(
            baseline_scenario, self.environment, execute_baseline, runtime_build="runtime-1",
        ))
        baseline_subject = baseline_runs[0].subject_fingerprint
        baseline = framework.summarize("same-scene", baseline_subject)

        model_b = VideoModelIdentity(
            "publisher/model-b", "revision-1", "architecture-b", "video_generation",
            "gguf", "d" * 64,
        )
        request_b = self._request(model_b, "request-model-b")
        result_b = VideoExecutionResult(
            "engine-a", model_b, "video/mp4", b"1" * 32, 640, 360, 12, 24.0,
        )

        async def execute_candidate(_request):
            return result_b

        candidate_runs = asyncio.run(framework.run_scenario(
            VideoBenchmarkScenario("same-scene", request_b, repetitions=2),
            self.environment, execute_candidate, runtime_build="runtime-2",
        ))
        candidate = framework.summarize("same-scene", candidate_runs[0].subject_fingerprint)
        comparison = framework.compare(baseline, candidate)
        self.assertEqual(comparison.scenario_id, "same-scene")
        comparison_metric_names = {metric.name for metric in comparison.metrics}
        self.assertIn("frame_count", comparison_metric_names)
        self.assertNotEqual(baseline.subject_fingerprint, candidate.subject_fingerprint)

        other_environment = VideoBenchmarkEnvironment(
            self.host, "27.1", "Apple M-series", 16 * 1024**3, "c" * 40,
        )
        other_runs = asyncio.run(framework.run_scenario(
            VideoBenchmarkScenario("same-scene", self.request, repetitions=1),
            other_environment, execute_baseline, runtime_build="runtime-1",
        ))
        other_summary = framework.summarize(
            "same-scene", other_runs[0].subject_fingerprint,
            host_fingerprint=other_environment.host_fingerprint,
        )
        with self.assertRaisesRegex(ValueError, "comparison_scope_mismatch"):
            framework.compare(baseline, other_summary)

    def test_rejects_mismatched_result_provenance(self):
        framework = VideoBenchmarkFramework()
        other_model = VideoModelIdentity(
            "publisher/other", "revision-1", "architecture-b", "video_generation",
            "gguf", "d" * 64,
        )
        mismatched = VideoExecutionResult(
            "engine-a", other_model, "video/mp4", b"2" * 16, 640, 360, 12, 24.0,
        )

        async def execute(_request):
            return mismatched

        records = asyncio.run(framework.run_scenario(
            VideoBenchmarkScenario("provenance-scene", self.request, repetitions=1),
            self.environment, execute, runtime_build="runtime-1",
        ))
        self.assertEqual(records[0].outcome, "failed")
        self.assertEqual(records[0].reason_code, "RESPONSE_INVALID")
        self.assertIsNone(records[0].output_sha256)

    def test_rejects_duplicate_run_ids_and_evicts_oldest(self):
        framework = VideoBenchmarkFramework(capacity=1)

        async def execute(_request):
            return self.result

        first = asyncio.run(framework.run_scenario(
            VideoBenchmarkScenario("bounded-scene", self.request, repetitions=1),
            self.environment, execute, runtime_build="runtime-1",
        ))[0]
        with self.assertRaisesRegex(ValueError, "duplicate_run"):
            framework.record(first)

        second = asyncio.run(framework.run_scenario(
            VideoBenchmarkScenario("bounded-scene", self.request, repetitions=1),
            self.environment, execute, runtime_build="runtime-1",
        ))[0]
        self.assertEqual(framework.snapshot(), (second,))

    def test_external_measurements_can_be_added_as_typed_run_evidence(self):
        framework = VideoBenchmarkFramework()

        async def execute(_request):
            return self.result

        runs = asyncio.run(framework.run_scenario(
            VideoBenchmarkScenario("measured-scene", self.request, repetitions=1),
            self.environment, execute, runtime_build="runtime-1",
        ))
        measured = replace(
            runs[0],
            run_id="external-measurement-1",
            repetition=2,
            metrics=runs[0].metrics + (
                VideoBenchmarkMetric("peak_memory_bytes", 1024, "bytes", "process_monitor"),
            ),
        )
        framework.record(measured)
        summary = framework.summarize("measured-scene", measured.subject_fingerprint)
        self.assertEqual(summary.metrics["peak_memory_bytes"].median, 1024.0)

    def test_summary_preserves_metrics_that_are_entirely_unavailable(self):
        framework = VideoBenchmarkFramework()

        async def execute(_request):
            return self.result

        run = asyncio.run(framework.run_scenario(
            VideoBenchmarkScenario("unavailable-scene", self.request, repetitions=1),
            self.environment, execute, runtime_build="runtime-1",
        ))[0]
        unavailable = replace(
            run,
            run_id="unavailable-memory-run",
            repetition=2,
            metrics=run.metrics + (
                VideoBenchmarkMetric(
                    "peak_memory_bytes", None, "bytes", "process_monitor",
                    status="unavailable", reason_code="measurement_not_supported",
                ),
            ),
        )
        framework.record(unavailable)
        summary = framework.summarize("unavailable-scene", run.subject_fingerprint)
        memory = summary.metrics["peak_memory_bytes"]
        self.assertEqual(memory.measured_count, 0)
        self.assertEqual(memory.unavailable_count, 1)
        self.assertIsNone(memory.median)

    def test_metric_rejects_non_finite_or_wrong_source(self):
        with self.assertRaisesRegex(ValueError, "metric_value_invalid"):
            VideoBenchmarkMetric("generation_duration_ms", float("nan"), "ms", "benchmark_harness")
        with self.assertRaisesRegex(ValueError, "metric_contract_invalid"):
            VideoBenchmarkMetric("peak_memory_bytes", 100, "bytes", "execution_result")

    def test_metric_name_rejects_non_string_type(self):
        with self.assertRaisesRegex(TypeError, "metric_name_type_invalid"):
            VideoBenchmarkMetric(123, 1, "ms", "benchmark_harness")

    def test_unavailable_metric_is_not_encoded_as_zero(self):
        metric = VideoBenchmarkMetric(
            "peak_memory_bytes", None, "bytes", "process_monitor",
            status="unavailable", reason_code="measurement_not_supported",
        )
        self.assertIsNone(metric.value)
        self.assertEqual(metric.status, "unavailable")


if __name__ == "__main__":
    unittest.main()
