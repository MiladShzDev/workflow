"""Bounded resource admission and in-flight memory protection for local video generation.

The current stable-diffusion.cpp adapter is CPU-only and serializes its
process execution. This scheduler preserves that single-generation boundary,
bounds waiting requests, and monitors host headroom while a generation runs.
"""
from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import Enum
from typing import TypeVar

from agent.inference.system_profiler import SystemProfiler
from agent.inference.video_resource_planner import (
    VideoBackendCapability,
    VideoComputeBackend,
    VideoResourceSnapshot,
    VideoStageRequirement,
    plan_video_stages,
)

logger = logging.getLogger(__name__)
T = TypeVar("T")
_GIB = 1024**3
_DEFAULT_MEMORY_RECHECK_INTERVAL_SECONDS = 5.0
_DEFAULT_MEMORY_PRESSURE_SAMPLES = 2
_DEFAULT_THERMAL_RECHECK_INTERVAL_SECONDS = 3.0
_DEFAULT_THERMAL_PRESSURE_SAMPLES = 2
_DEFAULT_RESERVED_CPU_CORES = 1
_RESERVED_CPU_CORES_ENV = "MYAGENT_VIDEO_RESERVED_CPU_CORES"


def _configured_reserved_cpu_cores() -> int:
    raw = os.environ.get(_RESERVED_CPU_CORES_ENV, str(_DEFAULT_RESERVED_CPU_CORES))
    if not isinstance(raw, str) or not raw.isascii() or not raw.isdecimal():
        raise ValueError("invalid_reserved_cpu_cores")
    value = int(raw)
    if not 0 <= value <= 64:
        raise ValueError("invalid_reserved_cpu_cores")
    return value


class VideoResourceProfile(str, Enum):
    BALANCED = "balanced"
    PERFORMANCE = "performance"
    QUIET = "quiet"


@dataclass(frozen=True, slots=True)
class VideoResourcePolicy:
    minimum_free_bytes: int
    reserve_ratio: float
    max_queued_requests: int
    queue_timeout_seconds: int
    generation_deadline_seconds: int
    process_priority: str
    description: str


POLICIES: dict[VideoResourceProfile, VideoResourcePolicy] = {
    VideoResourceProfile.BALANCED: VideoResourcePolicy(
        minimum_free_bytes=2 * _GIB,
        reserve_ratio=0.25,
        max_queued_requests=2,
        queue_timeout_seconds=60,
        generation_deadline_seconds=4 * 60 * 60,
        process_priority="normal",
        description="Balanced memory headroom and bounded waiting.",
    ),
    VideoResourceProfile.PERFORMANCE: VideoResourcePolicy(
        minimum_free_bytes=1 * _GIB,
        reserve_ratio=0.10,
        max_queued_requests=1,
        queue_timeout_seconds=30,
        generation_deadline_seconds=6 * 60 * 60,
        process_priority="normal",
        description="Lower memory reserve and a longer generation deadline.",
    ),
    VideoResourceProfile.QUIET: VideoResourcePolicy(
        minimum_free_bytes=3 * _GIB,
        reserve_ratio=0.40,
        max_queued_requests=1,
        queue_timeout_seconds=90,
        generation_deadline_seconds=3 * 60 * 60,
        process_priority="low",
        description="Conservative memory headroom and a shorter execution window.",
    ),
}


class VideoGenerationAdmissionError(RuntimeError):
    """Stable, safe failure from resource-aware generation admission."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def required_free_memory(total_bytes: int, policy: VideoResourcePolicy) -> int:
    if isinstance(total_bytes, bool) or not isinstance(total_bytes, int) or total_bytes <= 0:
        raise ValueError("invalid_total_memory")
    return max(policy.minimum_free_bytes, int(total_bytes * policy.reserve_ratio))


class VideoGenerationScheduler:
    """One active video process, bounded FIFO waiters, and request de-duplication."""

    def __init__(
        self,
        *,
        profiler: type[SystemProfiler] = SystemProfiler,
        thermal_recheck_delay_seconds: float = 3.0,
        memory_recheck_interval_seconds: float = _DEFAULT_MEMORY_RECHECK_INTERVAL_SECONDS,
        memory_pressure_samples: int = _DEFAULT_MEMORY_PRESSURE_SAMPLES,
        thermal_recheck_interval_seconds: float = _DEFAULT_THERMAL_RECHECK_INTERVAL_SECONDS,
        thermal_pressure_samples: int = _DEFAULT_THERMAL_PRESSURE_SAMPLES,
        reserved_cpu_cores: int | None = None,
    ) -> None:
        if (
            isinstance(thermal_recheck_delay_seconds, bool)
            or not isinstance(thermal_recheck_delay_seconds, (int, float))
            or not 0 <= thermal_recheck_delay_seconds <= 30
        ):
            raise ValueError("invalid_thermal_recheck_delay")
        if (
            isinstance(memory_recheck_interval_seconds, bool)
            or not isinstance(memory_recheck_interval_seconds, (int, float))
            or not 0 <= memory_recheck_interval_seconds <= 60
        ):
            raise ValueError("invalid_memory_recheck_interval")
        if (
            isinstance(memory_pressure_samples, bool)
            or not isinstance(memory_pressure_samples, int)
            or not 1 <= memory_pressure_samples <= 5
        ):
            raise ValueError("invalid_memory_pressure_samples")
        if (
            isinstance(thermal_recheck_interval_seconds, bool)
            or not isinstance(thermal_recheck_interval_seconds, (int, float))
            or not 0 <= thermal_recheck_interval_seconds <= 60
        ):
            raise ValueError("invalid_inflight_thermal_recheck_interval")
        if (
            isinstance(thermal_pressure_samples, bool)
            or not isinstance(thermal_pressure_samples, int)
            or not 1 <= thermal_pressure_samples <= 5
        ):
            raise ValueError("invalid_inflight_thermal_pressure_samples")
        if reserved_cpu_cores is None:
            reserved_cpu_cores = _configured_reserved_cpu_cores()
        if (
            isinstance(reserved_cpu_cores, bool)
            or not isinstance(reserved_cpu_cores, int)
            or not 0 <= reserved_cpu_cores <= 64
        ):
            raise ValueError("invalid_reserved_cpu_cores")
        self._reserved_cpu_cores = reserved_cpu_cores
        self._profiler = profiler
        self._thermal_recheck_delay_seconds = float(thermal_recheck_delay_seconds)
        self._memory_recheck_interval_seconds = float(memory_recheck_interval_seconds)
        self._memory_pressure_samples = memory_pressure_samples
        self._thermal_recheck_interval_seconds = float(thermal_recheck_interval_seconds)
        self._thermal_pressure_samples = thermal_pressure_samples
        self._semaphore = asyncio.Semaphore(1)
        self._lock = asyncio.Lock()
        self._queued: set[str] = set()
        self._active: set[str] = set()

    @staticmethod
    def _valid_memory_snapshot(total_bytes: object, available_bytes: object) -> bool:
        return (
            not isinstance(total_bytes, bool)
            and not isinstance(available_bytes, bool)
            and isinstance(total_bytes, int)
            and isinstance(available_bytes, int)
            and total_bytes > 0
            and 0 <= available_bytes <= total_bytes
        )

    async def _monitor_memory(
        self,
        *,
        profile: VideoResourceProfile,
        policy: VideoResourcePolicy,
    ) -> None:
        """Abort an active generation only after repeated, valid low-headroom samples."""
        consecutive_pressure_samples = 0
        telemetry_unavailable_logged = False
        while True:
            await asyncio.sleep(self._memory_recheck_interval_seconds)
            try:
                total_bytes, available_bytes = await asyncio.to_thread(
                    self._profiler._memory_bytes
                )
            except (OSError, RuntimeError, TypeError, ValueError) as exc:
                consecutive_pressure_samples = 0
                if not telemetry_unavailable_logged:
                    logger.warning(
                        "Video generation in-flight memory telemetry unavailable (%s)",
                        type(exc).__name__,
                    )
                    telemetry_unavailable_logged = True
                continue

            if not self._valid_memory_snapshot(total_bytes, available_bytes):
                consecutive_pressure_samples = 0
                if not telemetry_unavailable_logged:
                    logger.warning("Video generation in-flight memory telemetry invalid")
                    telemetry_unavailable_logged = True
                continue

            if telemetry_unavailable_logged:
                logger.info("Video generation in-flight memory telemetry recovered")
                telemetry_unavailable_logged = False

            required = required_free_memory(total_bytes, policy)
            if available_bytes < required:
                consecutive_pressure_samples += 1
                logger.warning(
                    "Video generation memory headroom below policy "
                    "profile=%s available_bytes=%s required_bytes=%s sample=%s/%s",
                    profile.value,
                    available_bytes,
                    required,
                    consecutive_pressure_samples,
                    self._memory_pressure_samples,
                )
                if consecutive_pressure_samples >= self._memory_pressure_samples:
                    logger.error(
                        "Cancelling video generation after sustained memory pressure profile=%s",
                        profile.value,
                    )
                    raise VideoGenerationAdmissionError("VIDEO_MEMORY_PRESSURE")
            else:
                consecutive_pressure_samples = 0

    async def _monitor_thermal(self, *, profile: VideoResourceProfile) -> None:
        """Abort an active generation only after repeated explicit thermal constraints."""
        consecutive_pressure_samples = 0
        telemetry_unavailable_logged = False
        while True:
            await asyncio.sleep(self._thermal_recheck_interval_seconds)
            try:
                pressure = await asyncio.to_thread(self._profiler._thermal_pressure)
            except (OSError, RuntimeError, TypeError, ValueError) as exc:
                pressure = "unknown"
                if not telemetry_unavailable_logged:
                    logger.warning(
                        "Video generation in-flight thermal telemetry unavailable (%s)",
                        type(exc).__name__,
                    )
                    telemetry_unavailable_logged = True
            if not isinstance(pressure, str) or pressure not in {"normal", "constrained"}:
                consecutive_pressure_samples = 0
                if not telemetry_unavailable_logged:
                    logger.warning("Video generation in-flight thermal telemetry unknown")
                    telemetry_unavailable_logged = True
                continue
            if telemetry_unavailable_logged:
                logger.info("Video generation in-flight thermal telemetry recovered")
                telemetry_unavailable_logged = False
            if pressure == "normal":
                consecutive_pressure_samples = 0
                continue
            consecutive_pressure_samples += 1
            logger.warning(
                "Video generation thermal constraint persists profile=%s sample=%s/%s",
                profile.value,
                consecutive_pressure_samples,
                self._thermal_pressure_samples,
            )
            if consecutive_pressure_samples >= self._thermal_pressure_samples:
                logger.error(
                    "Cancelling video generation after sustained thermal constraint profile=%s",
                    profile.value,
                )
                raise VideoGenerationAdmissionError("VIDEO_THERMAL_PRESSURE")

    async def _cpu_threads(self) -> int:
        """Apply a soft CLI thread budget while retaining at least one worker."""
        try:
            physical_cores = await asyncio.to_thread(self._profiler._physical_cpu_count)
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
            logger.warning(
                "Video CPU topology unavailable; using one inference thread (%s)",
                type(exc).__name__,
            )
            return 1
        if (
            isinstance(physical_cores, bool)
            or not isinstance(physical_cores, int)
            or not 1 <= physical_cores <= 512
        ):
            logger.warning("Video CPU topology invalid; using one inference thread")
            return 1
        effective_reserve = min(self._reserved_cpu_cores, physical_cores - 1)
        return max(1, physical_cores - effective_reserve)

    async def _run_with_memory_guard(
        self,
        *,
        operation: Callable[[int, str, int], Awaitable[T]],
        policy: VideoResourcePolicy,
        profile: VideoResourceProfile,
        cpu_threads: int,
    ) -> T:
        operation_task = asyncio.create_task(
            operation(policy.generation_deadline_seconds, policy.process_priority, cpu_threads)
        )
        monitor_tasks = (
            asyncio.create_task(self._monitor_memory(profile=profile, policy=policy)),
            asyncio.create_task(self._monitor_thermal(profile=profile)),
        )
        tasks = (operation_task, *monitor_tasks)
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            completed_monitors = [task for task in monitor_tasks if task in done]
            for monitor_task in completed_monitors:
                await monitor_task
            if completed_monitors:
                raise RuntimeError("video_resource_monitor_exited_unexpectedly")
            if operation_task in done:
                return await operation_task
            raise RuntimeError("video_resource_monitor_exited_unexpectedly")
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def execute(
        self,
        *,
        request_id: str,
        profile: VideoResourceProfile,
        operation: Callable[..., Awaitable[T]],
        stage_requirements: tuple[VideoStageRequirement, ...] | None = None,
    ) -> T:
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 128:
            raise VideoGenerationAdmissionError("INVALID_REQUEST_ID")
        if not isinstance(profile, VideoResourceProfile):
            raise VideoGenerationAdmissionError("INVALID_RESOURCE_PROFILE")
        policy = POLICIES[profile]

        async with self._lock:
            if request_id in self._queued or request_id in self._active:
                raise VideoGenerationAdmissionError("DUPLICATE_VIDEO_REQUEST")
            if len(self._queued) >= policy.max_queued_requests:
                logger.warning(
                    "Video generation queue is full profile=%s queued=%s",
                    profile.value,
                    len(self._queued),
                )
                raise VideoGenerationAdmissionError("VIDEO_QUEUE_FULL")
            self._queued.add(request_id)

        acquired = False
        try:
            try:
                await asyncio.wait_for(
                    self._semaphore.acquire(),
                    timeout=policy.queue_timeout_seconds,
                )
                acquired = True
            except TimeoutError as exc:
                logger.warning("Video generation queue wait expired profile=%s", profile.value)
                raise VideoGenerationAdmissionError("VIDEO_QUEUE_TIMEOUT") from exc

            async with self._lock:
                self._queued.discard(request_id)
                self._active.add(request_id)

            try:
                total_bytes, available_bytes = await asyncio.to_thread(
                    self._profiler._memory_bytes
                )
            except (OSError, RuntimeError, TypeError, ValueError) as exc:
                raise VideoGenerationAdmissionError("VIDEO_RESOURCE_TELEMETRY_UNAVAILABLE") from exc

            if not self._valid_memory_snapshot(total_bytes, available_bytes):
                raise VideoGenerationAdmissionError("VIDEO_RESOURCE_TELEMETRY_INVALID")

            required = required_free_memory(total_bytes, policy)
            if available_bytes < required:
                logger.warning(
                    "Video generation deferred by memory policy "
                    "profile=%s available_bytes=%s required_bytes=%s",
                    profile.value,
                    available_bytes,
                    required,
                )
                raise VideoGenerationAdmissionError("VIDEO_MEMORY_PRESSURE")

            thermal_pressure = await asyncio.to_thread(self._profiler._thermal_pressure)
            if thermal_pressure == "constrained":
                await asyncio.sleep(self._thermal_recheck_delay_seconds)
                thermal_pressure = await asyncio.to_thread(self._profiler._thermal_pressure)
                if thermal_pressure == "constrained":
                    logger.warning(
                        "Video generation deferred by sustained thermal throttling profile=%s",
                        profile.value,
                    )
                    raise VideoGenerationAdmissionError("VIDEO_THERMAL_PRESSURE")
            if thermal_pressure not in {"normal", "unknown"}:
                raise VideoGenerationAdmissionError("VIDEO_THERMAL_TELEMETRY_INVALID")
            if thermal_pressure == "unknown":
                logger.info(
                    "Video thermal telemetry unavailable; admission remains "
                    "single-process and memory-bounded"
                )

            cpu_threads = await self._cpu_threads()
            scheduled_operation = operation
            if stage_requirements is not None:
                try:
                    stage_total_bytes, stage_available_bytes = await asyncio.to_thread(
                        self._profiler._memory_bytes
                    )
                except (OSError, RuntimeError, TypeError, ValueError) as exc:
                    raise VideoGenerationAdmissionError(
                        "VIDEO_RESOURCE_TELEMETRY_UNAVAILABLE"
                    ) from exc
                if not self._valid_memory_snapshot(
                    stage_total_bytes,
                    stage_available_bytes,
                ):
                    raise VideoGenerationAdmissionError(
                        "VIDEO_RESOURCE_TELEMETRY_INVALID"
                    )
                stage_required = required_free_memory(stage_total_bytes, policy)
                if stage_available_bytes < stage_required:
                    logger.warning(
                        "Video generation stage planning deferred by memory policy "
                        "profile=%s available_bytes=%s required_bytes=%s",
                        profile.value,
                        stage_available_bytes,
                        stage_required,
                    )
                    raise VideoGenerationAdmissionError("VIDEO_MEMORY_PRESSURE")
                resources = VideoResourceSnapshot(
                    total_ram_bytes=stage_total_bytes,
                    available_ram_bytes=stage_available_bytes,
                    cpu_thread_budget=cpu_threads,
                    capabilities=(
                        VideoBackendCapability(
                            VideoComputeBackend.CPU,
                            True,
                            "CPU_RUNTIME_ACTIVE",
                        ),
                        VideoBackendCapability(
                            VideoComputeBackend.METAL,
                            False,
                            "RUNTIME_NOT_BUILT_WITH_METAL",
                        ),
                        VideoBackendCapability(
                            VideoComputeBackend.ANE,
                            False,
                            "COREML_VIDEO_ADAPTER_NOT_IMPLEMENTED",
                        ),
                    ),
                )
                try:
                    stage_plan = plan_video_stages(
                        stage_requirements,
                        resources,
                        ram_reserve_bytes=stage_required,
                    )
                except (TypeError, ValueError) as exc:
                    raise VideoGenerationAdmissionError(
                        "VIDEO_STAGE_PLAN_INVALID"
                    ) from exc
                if any(item.backend is None for item in stage_plan):
                    raise VideoGenerationAdmissionError(
                        "VIDEO_STAGE_PLAN_UNAVAILABLE"
                    )

                async def run_with_stage_plan(
                    deadline_seconds: int,
                    process_priority: str,
                    effective_cpu_threads: int,
                ) -> T:
                    return await operation(
                        deadline_seconds,
                        process_priority,
                        effective_cpu_threads,
                        stage_plan,
                    )

                scheduled_operation = run_with_stage_plan

            return await self._run_with_memory_guard(
                operation=scheduled_operation,
                policy=policy,
                profile=profile,
                cpu_threads=cpu_threads,
            )
        finally:
            async with self._lock:
                self._queued.discard(request_id)
                self._active.discard(request_id)
            if acquired:
                self._semaphore.release()

    @staticmethod
    def capabilities() -> dict[str, dict[str, int | float | str]]:
        reserved_cpu_cores = _configured_reserved_cpu_cores()
        return {
            profile.value: {
                "minimum_free_bytes": policy.minimum_free_bytes,
                "reserve_ratio": policy.reserve_ratio,
                "max_queued_requests": policy.max_queued_requests,
                "queue_timeout_seconds": policy.queue_timeout_seconds,
                "generation_deadline_seconds": policy.generation_deadline_seconds,
                "process_priority": policy.process_priority,
                "cpu_cores_reserved": reserved_cpu_cores,
                "cpu_threads_limit_policy": "max(1, physical_cores - cpu_cores_reserved)",
                "description": policy.description,
                "max_concurrent_generations": 1,
                "inflight_memory_recheck_interval_seconds": (
                    _DEFAULT_MEMORY_RECHECK_INTERVAL_SECONDS
                ),
                "inflight_memory_pressure_samples": _DEFAULT_MEMORY_PRESSURE_SAMPLES,
                "inflight_thermal_recheck_interval_seconds": (
                    _DEFAULT_THERMAL_RECHECK_INTERVAL_SECONDS
                ),
                "inflight_thermal_pressure_samples": _DEFAULT_THERMAL_PRESSURE_SAMPLES,
            }
            for profile, policy in POLICIES.items()
        }
