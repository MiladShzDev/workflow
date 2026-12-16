"""Model-agnostic, bounded benchmark runner for video Runtime executions."""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import re
import threading
import time
import uuid
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from statistics import median
from types import MappingProxyType
from typing import Literal

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoExecutionResult,
)

_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/+-]{0,255}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{7,40}")
_REASON = re.compile(r"[A-Za-z0-9][A-Za-z0-9_]{0,127}")
_MAX_REPETITIONS = 100
_MAX_METRICS_PER_RUN = 32

_METRIC_CONTRACT: dict[str, tuple[str, str]] = {
    "generation_duration_ms": ("ms", "benchmark_harness"),
    "output_bytes": ("bytes", "execution_result"),
    "width": ("pixels", "execution_result"),
    "height": ("pixels", "execution_result"),
    "frame_count": ("frames", "execution_result"),
    "fps": ("frames_per_second", "execution_result"),
    "peak_memory_bytes": ("bytes", "process_monitor"),
    "cpu_utilization_percent": ("percent", "host_monitor"),
    "thermal_pressure_events": ("count", "runtime_monitor"),
    "human_quality_score": ("score_0_5", "human_review"),
    "temporal_coherence_score": ("score_0_5", "human_review"),
    "prompt_adherence_score": ("score_0_5", "human_review"),
}


def _token(value: object, field_name: str) -> None:
    if not isinstance(value, str) or value != value.strip() or not _TOKEN.fullmatch(value):
        raise ValueError(f"video_benchmark_{field_name}_invalid")


def _digest(value: object, field_name: str) -> None:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise ValueError(f"video_benchmark_{field_name}_invalid")


def _canonical_digest(payload: object) -> str:
    encoded = json.dumps(
        payload, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _safe_reason(value: object) -> str:
    if isinstance(value, str) and _REASON.fullmatch(value):
        return value
    return "execution_failed"


@dataclass(frozen=True, slots=True)
class VideoBenchmarkEnvironment:
    """Host facts required to keep benchmark comparisons scientifically bounded."""
    host_target: RuntimeInferenceHostTarget
    os_version: str
    chip: str
    unified_memory_bytes: int
    app_commit: str

    def __post_init__(self) -> None:
        if not isinstance(self.host_target, RuntimeInferenceHostTarget):
            raise TypeError("video_benchmark_host_target_invalid")
        for field_name in ("os_version", "chip"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                raise ValueError(f"video_benchmark_{field_name}_invalid")
        if type(self.unified_memory_bytes) is not int or self.unified_memory_bytes <= 0:
            raise ValueError("video_benchmark_memory_invalid")
        if not isinstance(self.app_commit, str) or not _COMMIT.fullmatch(self.app_commit):
            raise ValueError("video_benchmark_app_commit_invalid")

    @property
    def host_fingerprint(self) -> str:
        return _canonical_digest({
            "os_name": self.host_target.os_name,
            "architecture": self.host_target.architecture,
            "abi": self.host_target.abi,
            "os_version": self.os_version,
            "chip": self.chip,
            "unified_memory_bytes": self.unified_memory_bytes,
        })


@dataclass(frozen=True, slots=True)
class VideoBenchmarkScenario:
    """A repeatable request template; prompt text is never copied into benchmark records."""
    scenario_id: str
    request_template: VideoExecutionRequest
    repetitions: int = 3

    def __post_init__(self) -> None:
        _token(self.scenario_id, "scenario_id")
        if not isinstance(self.request_template, VideoExecutionRequest):
            raise TypeError("video_benchmark_request_invalid")
        if type(self.repetitions) is not int or not 1 <= self.repetitions <= _MAX_REPETITIONS:
            raise ValueError("video_benchmark_repetitions_invalid")

    @property
    def scenario_fingerprint(self) -> str:
        request = self.request_template
        return _canonical_digest({
            "mode": request.mode,
            "prompt_sha256": hashlib.sha256(request.prompt.encode("utf-8")).hexdigest(),
            "parameters": dict(request.parameters),
            "timeout_seconds": request.timeout_seconds,
        })


@dataclass(frozen=True, slots=True)
class VideoBenchmarkMetric:
    """One explicitly sourced measurement; unavailable is distinct from zero."""
    name: str
    value: float | int | None
    unit: str
    source: str
    status: Literal["measured", "unavailable"] = "measured"
    reason_code: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str):
            raise TypeError("video_benchmark_metric_name_type_invalid")
        expected = _METRIC_CONTRACT.get(self.name)
        if expected is None or (self.unit, self.source) != expected:
            raise ValueError("video_benchmark_metric_contract_invalid")
        if self.status not in ("measured", "unavailable"):
            raise ValueError("video_benchmark_metric_status_invalid")
        if self.status == "unavailable":
            if self.value is not None or not isinstance(self.reason_code, str) or not _REASON.fullmatch(self.reason_code):
                raise ValueError("video_benchmark_metric_unavailable_invalid")
            return
        if (
            self.value is None or isinstance(self.value, bool)
            or not isinstance(self.value, (int, float))
            or not math.isfinite(float(self.value)) or self.value < 0
            or self.reason_code is not None
        ):
            raise ValueError("video_benchmark_metric_value_invalid")
        if self.name.endswith("_score") and self.value > 5:
            raise ValueError("video_benchmark_metric_score_invalid")
        if self.name == "cpu_utilization_percent" and self.value > 100:
            raise ValueError("video_benchmark_metric_percent_invalid")
        if self.name == "fps" and self.value > 240:
            raise ValueError("video_benchmark_metric_fps_invalid")


@dataclass(frozen=True, slots=True)
class VideoBenchmarkRun:
    """Immutable run evidence without prompts, paths, command output or media payloads."""
    run_id: str
    request_id: str
    scenario_id: str
    scenario_fingerprint: str
    repetition: int
    host_fingerprint: str
    app_commit: str
    runtime_id: str
    runtime_build: str
    model_id: str
    model_fingerprint: str
    artifact_fingerprints: tuple[str, ...]
    outcome: Literal["succeeded", "failed", "cancelled"]
    started_at: str
    duration_ms: float
    metrics: tuple[VideoBenchmarkMetric, ...]
    output_sha256: str | None = None
    reason_code: str | None = None

    def __post_init__(self) -> None:
        for name in ("run_id", "request_id", "scenario_id", "runtime_id", "runtime_build", "model_id"):
            _token(getattr(self, name), name)
        for name in ("scenario_fingerprint", "host_fingerprint", "model_fingerprint"):
            _digest(getattr(self, name), name)
        if not isinstance(self.app_commit, str) or not _COMMIT.fullmatch(self.app_commit):
            raise ValueError("video_benchmark_app_commit_invalid")
        if (
            type(self.repetition) is not int or self.repetition < 1
            or self.outcome not in ("succeeded", "failed", "cancelled")
            or not isinstance(self.started_at, str) or not self.started_at.endswith("+00:00")
            or isinstance(self.duration_ms, bool)
            or not isinstance(self.duration_ms, (int, float))
            or not math.isfinite(self.duration_ms) or self.duration_ms < 0
            or not isinstance(self.artifact_fingerprints, tuple) or not self.artifact_fingerprints
            or any(
                not isinstance(item, str) or not _SHA256.fullmatch(item)
                for item in self.artifact_fingerprints
            )
            or not isinstance(self.metrics, tuple) or len(self.metrics) > _MAX_METRICS_PER_RUN
            or any(not isinstance(item, VideoBenchmarkMetric) for item in self.metrics)
            or len({item.name for item in self.metrics}) != len(self.metrics)
        ):
            raise ValueError("video_benchmark_run_invalid")
        if self.output_sha256 is not None:
            _digest(self.output_sha256, "output_sha256")
        if self.reason_code is not None and (
            not isinstance(self.reason_code, str) or not _REASON.fullmatch(self.reason_code)
        ):
            raise ValueError("video_benchmark_reason_invalid")
        if self.outcome == "succeeded" and (self.output_sha256 is None or self.reason_code is not None):
            raise ValueError("video_benchmark_success_evidence_invalid")
        if self.outcome != "succeeded" and (self.output_sha256 is not None or self.reason_code is None):
            raise ValueError("video_benchmark_non_success_output_invalid")

    @property
    def subject_fingerprint(self) -> str:
        return _canonical_digest({
            "runtime_id": self.runtime_id,
            "runtime_build": self.runtime_build,
            "model_id": self.model_id,
            "model_fingerprint": self.model_fingerprint,
            "artifact_fingerprints": list(self.artifact_fingerprints),
        })


@dataclass(frozen=True, slots=True)
class VideoBenchmarkMetricStatistics:
    name: str
    unit: str
    measured_count: int
    unavailable_count: int
    minimum: float | None
    median: float | None
    maximum: float | None


@dataclass(frozen=True, slots=True)
class VideoBenchmarkSummary:
    scenario_id: str
    scenario_fingerprint: str
    host_fingerprint: str
    app_commit: str
    subject_fingerprint: str
    run_count: int
    success_count: int
    failure_count: int
    cancelled_count: int
    metrics: Mapping[str, VideoBenchmarkMetricStatistics] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metrics", MappingProxyType(dict(self.metrics)))


@dataclass(frozen=True, slots=True)
class VideoBenchmarkMetricDelta:
    name: str
    unit: str
    baseline_median: float
    candidate_median: float
    absolute_delta: float
    relative_delta_percent: float | None


@dataclass(frozen=True, slots=True)
class VideoBenchmarkComparison:
    scenario_id: str
    host_fingerprint: str
    baseline_subject_fingerprint: str
    candidate_subject_fingerprint: str
    metrics: tuple[VideoBenchmarkMetricDelta, ...]


VideoBenchmarkExecutor = Callable[[VideoExecutionRequest], Awaitable[VideoExecutionResult]]


class VideoBenchmarkFramework:
    """Sequential repeat runner and bounded evidence ledger; it never chooses a Runtime."""
    def __init__(self, capacity: int = 10_000) -> None:
        if type(capacity) is not int or not 1 <= capacity <= 100_000:
            raise ValueError("video_benchmark_capacity_invalid")
        self._runs: deque[VideoBenchmarkRun] = deque(maxlen=capacity)
        self._run_ids: set[str] = set()
        self._lock = threading.RLock()

    async def run_scenario(
        self,
        scenario: VideoBenchmarkScenario,
        environment: VideoBenchmarkEnvironment,
        execute: VideoBenchmarkExecutor,
        *,
        runtime_build: str,
    ) -> tuple[VideoBenchmarkRun, ...]:
        """Run each repetition once, serially, through the caller's trusted executor."""
        if not isinstance(scenario, VideoBenchmarkScenario) or not isinstance(environment, VideoBenchmarkEnvironment):
            raise TypeError("video_benchmark_input_invalid")
        _token(runtime_build, "runtime_build")
        if not callable(execute):
            raise TypeError("video_benchmark_executor_invalid")
        template = scenario.request_template
        if template.host_target != environment.host_target:
            raise ValueError("video_benchmark_host_target_mismatch")

        records: list[VideoBenchmarkRun] = []
        for repetition in range(1, scenario.repetitions + 1):
            request_id = f"benchmark-{uuid.uuid4().hex}"
            request = replace(template, request_id=request_id)
            run_id = uuid.uuid4().hex
            started_at = datetime.now(UTC).isoformat(timespec="milliseconds")
            started = time.monotonic()
            outcome: Literal["succeeded", "failed", "cancelled"] = "failed"
            reason_code: str | None = "execution_failed"
            result: VideoExecutionResult | None = None
            try:
                result = await execute(request)
                if (
                    not isinstance(result, VideoExecutionResult)
                    or result.runtime_id != request.runtime_id
                    or result.model != request.model
                ):
                    raise RuntimeInferenceError(RuntimeInferenceFailureCode.RESPONSE_INVALID)
                outcome = "succeeded"
                reason_code = None
            except asyncio.CancelledError:
                outcome = "cancelled"
                reason_code = "cancelled"
                duration_ms = (time.monotonic() - started) * 1000
                record = self._make_record(
                    run_id, request_id, scenario, environment, repetition, runtime_build,
                    started_at, duration_ms, outcome, reason_code, None,
                )
                self._record(record)
                records.append(record)
                raise
            except RuntimeInferenceError as exc:
                reason_code = _safe_reason(exc.code)
            except Exception:  # noqa: BLE001 - benchmark records unexpected executor failures without leaking exception text
                reason_code = "execution_failed"

            duration_ms = (time.monotonic() - started) * 1000
            record = self._make_record(
                run_id, request_id, scenario, environment, repetition, runtime_build,
                started_at, duration_ms, outcome, reason_code, result,
            )
            self._record(record)
            records.append(record)
        return tuple(records)

    @staticmethod
    def _make_record(
        run_id: str,
        request_id: str,
        scenario: VideoBenchmarkScenario,
        environment: VideoBenchmarkEnvironment,
        repetition: int,
        runtime_build: str,
        started_at: str,
        duration_ms: float,
        outcome: Literal["succeeded", "failed", "cancelled"],
        reason_code: str | None,
        result: VideoExecutionResult | None,
    ) -> VideoBenchmarkRun:
        metrics = [
            VideoBenchmarkMetric("generation_duration_ms", duration_ms, "ms", "benchmark_harness"),
        ]
        output_sha256 = None
        if outcome == "succeeded" and result is not None:
            metrics.extend((
                VideoBenchmarkMetric("output_bytes", len(result.data), "bytes", "execution_result"),
                VideoBenchmarkMetric("width", result.width, "pixels", "execution_result"),
                VideoBenchmarkMetric("height", result.height, "pixels", "execution_result"),
                VideoBenchmarkMetric("frame_count", result.frame_count, "frames", "execution_result"),
                VideoBenchmarkMetric("fps", float(result.fps), "frames_per_second", "execution_result"),
            ))
            output_sha256 = result.sha256
        return VideoBenchmarkRun(
            run_id=run_id,
            request_id=request_id,
            scenario_id=scenario.scenario_id,
            scenario_fingerprint=scenario.scenario_fingerprint,
            repetition=repetition,
            host_fingerprint=environment.host_fingerprint,
            app_commit=environment.app_commit,
            runtime_id=scenario.request_template.runtime_id,
            runtime_build=runtime_build,
            model_id=scenario.request_template.model.model_id,
            model_fingerprint=scenario.request_template.model.fingerprint,
            artifact_fingerprints=tuple(sorted(item.sha256 for item in scenario.request_template.artifacts)),
            outcome=outcome,
            started_at=started_at,
            duration_ms=duration_ms,
            metrics=tuple(metrics),
            output_sha256=output_sha256,
            reason_code=reason_code,
        )

    def record(self, run: VideoBenchmarkRun) -> None:
        """Record a typed run assembled by a trusted external measurement collector."""
        if not isinstance(run, VideoBenchmarkRun):
            raise TypeError("video_benchmark_run_type_invalid")
        self._record(run)

    def _record(self, run: VideoBenchmarkRun) -> None:
        with self._lock:
            if run.run_id in self._run_ids:
                raise ValueError("video_benchmark_duplicate_run")
            if len(self._runs) == self._runs.maxlen:
                evicted = self._runs[0]
                self._run_ids.discard(evicted.run_id)
            self._runs.append(run)
            self._run_ids.add(run.run_id)

    def snapshot(self, scenario_id: str | None = None) -> tuple[VideoBenchmarkRun, ...]:
        with self._lock:
            runs = tuple(self._runs)
        if scenario_id is None:
            return runs
        _token(scenario_id, "scenario_id")
        return tuple(run for run in runs if run.scenario_id == scenario_id)

    def summarize(
        self,
        scenario_id: str,
        subject_fingerprint: str,
        *,
        host_fingerprint: str | None = None,
        app_commit: str | None = None,
    ) -> VideoBenchmarkSummary:
        _token(scenario_id, "scenario_id")
        _digest(subject_fingerprint, "subject_fingerprint")
        if host_fingerprint is not None:
            _digest(host_fingerprint, "host_fingerprint")
        if app_commit is not None and (
            not isinstance(app_commit, str) or not _COMMIT.fullmatch(app_commit)
        ):
            raise ValueError("video_benchmark_app_commit_invalid")
        runs = tuple(
            run for run in self.snapshot(scenario_id)
            if run.subject_fingerprint == subject_fingerprint
            and (host_fingerprint is None or run.host_fingerprint == host_fingerprint)
            and (app_commit is None or run.app_commit == app_commit)
        )
        if not runs:
            raise ValueError("video_benchmark_runs_not_found")
        scenario_fingerprints = {run.scenario_fingerprint for run in runs}
        host_fingerprints = {run.host_fingerprint for run in runs}
        app_commits = {run.app_commit for run in runs}
        if len(scenario_fingerprints) != 1 or len(host_fingerprints) != 1 or len(app_commits) != 1:
            raise ValueError("video_benchmark_summary_scope_mismatch")

        values: dict[str, list[float]] = defaultdict(list)
        unavailable: dict[str, int] = defaultdict(int)
        units: dict[str, str] = {}
        for run in runs:
            for metric in run.metrics:
                units[metric.name] = metric.unit
                if metric.status == "measured" and metric.value is not None:
                    values[metric.name].append(float(metric.value))
                else:
                    unavailable[metric.name] += 1
        statistics = {
            name: VideoBenchmarkMetricStatistics(
                name=name,
                unit=units[name],
                measured_count=len(values[name]),
                unavailable_count=unavailable[name],
                minimum=min(values[name]) if values[name] else None,
                median=float(median(values[name])) if values[name] else None,
                maximum=max(values[name]) if values[name] else None,
            )
            for name in sorted(set(values) | set(unavailable))
        }
        first = runs[0]
        return VideoBenchmarkSummary(
            scenario_id=scenario_id,
            scenario_fingerprint=first.scenario_fingerprint,
            host_fingerprint=first.host_fingerprint,
            app_commit=first.app_commit,
            subject_fingerprint=subject_fingerprint,
            run_count=len(runs),
            success_count=sum(run.outcome == "succeeded" for run in runs),
            failure_count=sum(run.outcome == "failed" for run in runs),
            cancelled_count=sum(run.outcome == "cancelled" for run in runs),
            metrics=statistics,
        )

    @staticmethod
    def compare(
        baseline: VideoBenchmarkSummary,
        candidate: VideoBenchmarkSummary,
    ) -> VideoBenchmarkComparison:
        if (
            baseline.scenario_id != candidate.scenario_id
            or baseline.scenario_fingerprint != candidate.scenario_fingerprint
            or baseline.host_fingerprint != candidate.host_fingerprint
            or baseline.app_commit != candidate.app_commit
        ):
            raise ValueError("video_benchmark_comparison_scope_mismatch")
        deltas: list[VideoBenchmarkMetricDelta] = []
        for name in sorted(set(baseline.metrics) & set(candidate.metrics)):
            left = baseline.metrics[name]
            right = candidate.metrics[name]
            if left.unit != right.unit or left.measured_count == 0 or right.measured_count == 0:
                continue
            absolute = right.median - left.median
            relative = (absolute / left.median * 100) if left.median != 0 else None
            deltas.append(VideoBenchmarkMetricDelta(
                name=name,
                unit=left.unit,
                baseline_median=left.median,
                candidate_median=right.median,
                absolute_delta=absolute,
                relative_delta_percent=relative,
            ))
        return VideoBenchmarkComparison(
            scenario_id=baseline.scenario_id,
            host_fingerprint=baseline.host_fingerprint,
            baseline_subject_fingerprint=baseline.subject_fingerprint,
            candidate_subject_fingerprint=candidate.subject_fingerprint,
            metrics=tuple(deltas),
        )
