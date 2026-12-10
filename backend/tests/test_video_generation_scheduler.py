import asyncio
import os
import unittest
from unittest.mock import AsyncMock, patch

from agent.inference.video_generation_scheduler import (
    POLICIES,
    VideoGenerationAdmissionError,
    VideoGenerationScheduler,
    VideoResourceProfile,
    required_free_memory,
)
from agent.inference.video_resource_planner import (
    VideoComputeBackend,
    VideoPipelineStage,
    VideoStageRequirement,
)


class _Profiler:
    memory = (16 * 1024**3, 12 * 1024**3)
    thermal = "normal"
    physical_cores = 8

    @classmethod
    def _memory_bytes(cls):
        if isinstance(cls.memory, list):
            if len(cls.memory) > 1:
                sample = cls.memory.pop(0)
            else:
                sample = cls.memory[0]
        else:
            sample = cls.memory
        if isinstance(sample, BaseException):
            raise sample
        return sample

    @classmethod
    def _physical_cpu_count(cls):
        if isinstance(cls.physical_cores, BaseException):
            raise cls.physical_cores
        return cls.physical_cores

    @classmethod
    def _thermal_pressure(cls):
        if isinstance(cls.thermal, list):
            return cls.thermal.pop(0)
        return cls.thermal


class VideoGenerationSchedulerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        _Profiler.memory = (16 * 1024**3, 12 * 1024**3)
        _Profiler.thermal = "normal"
        _Profiler.physical_cores = 8
        self.scheduler = VideoGenerationScheduler(
            profiler=_Profiler, thermal_recheck_delay_seconds=0, reserved_cpu_cores=1
        )

    async def test_profiles_have_bounded_and_distinct_memory_policies(self):
        balanced = POLICIES[VideoResourceProfile.BALANCED]
        performance = POLICIES[VideoResourceProfile.PERFORMANCE]
        quiet = POLICIES[VideoResourceProfile.QUIET]
        self.assertLess(
            required_free_memory(16 * 1024**3, performance),
            required_free_memory(16 * 1024**3, balanced),
        )
        self.assertLess(
            required_free_memory(16 * 1024**3, balanced),
            required_free_memory(16 * 1024**3, quiet),
        )
        self.assertEqual(self.scheduler.capabilities()["quiet"]["max_concurrent_generations"], 1)
        self.assertEqual(self.scheduler.capabilities()["quiet"]["process_priority"], "low")
        balanced_capabilities = self.scheduler.capabilities()["balanced"]
        self.assertEqual(balanced_capabilities["inflight_memory_recheck_interval_seconds"], 5.0)
        self.assertEqual(balanced_capabilities["inflight_memory_pressure_samples"], 2)
        self.assertEqual(
            balanced_capabilities["inflight_thermal_recheck_interval_seconds"], 3.0
        )
        self.assertEqual(balanced_capabilities["inflight_thermal_pressure_samples"], 2)
        self.assertEqual(balanced_capabilities["cpu_cores_reserved"], 1)
        self.assertEqual(
            balanced_capabilities["cpu_threads_limit_policy"],
            "max(1, physical_cores - cpu_cores_reserved)",
        )

    async def test_executes_with_policy_deadline(self):
        async def operation(deadline, priority, cpu_threads):
            self.assertEqual(priority, "normal")
            self.assertEqual(cpu_threads, 7)
            return deadline

        result = await self.scheduler.execute(
            request_id="request-1",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
        )
        self.assertEqual(
            result, POLICIES[VideoResourceProfile.BALANCED].generation_deadline_seconds
        )

    async def test_reserved_cpu_cores_are_configurable_and_bounded(self):
        scheduler = VideoGenerationScheduler(
            profiler=_Profiler, thermal_recheck_delay_seconds=0, reserved_cpu_cores=3
        )
        received = []

        async def operation(_, __, cpu_threads):
            received.append(cpu_threads)
            return "ok"

        await scheduler.execute(
            request_id="reserved-cpu-cores",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
        )
        self.assertEqual(received, [5])
        for invalid in (True, -1, 65):
            with self.assertRaises(ValueError):
                VideoGenerationScheduler(profiler=_Profiler, reserved_cpu_cores=invalid)

    async def test_reserved_cpu_cores_can_be_configured_by_environment(self):
        with patch.dict(os.environ, {"MYAGENT_VIDEO_RESERVED_CPU_CORES": "2"}):
            scheduler = VideoGenerationScheduler(profiler=_Profiler, thermal_recheck_delay_seconds=0)
            self.assertEqual(scheduler.capabilities()["balanced"]["cpu_cores_reserved"], 2)
            result = await scheduler.execute(
                request_id="environment-reserved-cpu-cores",
                profile=VideoResourceProfile.BALANCED,
                operation=lambda *_: asyncio.sleep(0, result="ok"),
            )
        self.assertEqual(result, "ok")

    async def test_unknown_cpu_topology_uses_one_inference_thread(self):
        _Profiler.physical_cores = OSError("sysctl unavailable")
        received = []

        async def operation(_, __, cpu_threads):
            received.append(cpu_threads)
            return "ok"

        result = await self.scheduler.execute(
            request_id="unknown-cpu-topology",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
        )
        self.assertEqual(result, "ok")
        self.assertEqual(received, [1])

    async def test_invalid_reserved_cpu_environment_fails_closed(self):
        with (
            patch.dict(os.environ, {"MYAGENT_VIDEO_RESERVED_CPU_CORES": "-1"}),
            self.assertRaises(ValueError),
        ):
            VideoGenerationScheduler(profiler=_Profiler)

    async def test_transient_inflight_memory_pressure_does_not_cancel_operation(self):
        _Profiler.memory = [
            (16 * 1024**3, 12 * 1024**3),
            (16 * 1024**3, 1 * 1024**3),
            (16 * 1024**3, 12 * 1024**3),
        ]
        scheduler = VideoGenerationScheduler(
            profiler=_Profiler,
            thermal_recheck_delay_seconds=0,
            memory_recheck_interval_seconds=0.001,
            memory_pressure_samples=2,
        )
        result = await scheduler.execute(
            request_id="transient-inflight-memory-pressure",
            profile=VideoResourceProfile.BALANCED,
            operation=lambda *_: asyncio.sleep(0.02, result="completed"),
        )
        self.assertEqual(result, "completed")

    async def test_sustained_inflight_thermal_pressure_cancels_operation(self):
        _Profiler.thermal = ["normal", "constrained", "constrained"]
        cancelled = asyncio.Event()
        scheduler = VideoGenerationScheduler(
            profiler=_Profiler,
            thermal_recheck_delay_seconds=0,
            thermal_recheck_interval_seconds=0.001,
            thermal_pressure_samples=2,
            reserved_cpu_cores=1,
        )

        async def operation(*_):
            try:
                await asyncio.sleep(0.1)
            except asyncio.CancelledError:
                cancelled.set()
                raise

        with self.assertRaises(VideoGenerationAdmissionError) as raised:
            await scheduler.execute(
                request_id="inflight-thermal-pressure",
                profile=VideoResourceProfile.BALANCED,
                operation=operation,
            )
        self.assertEqual(raised.exception.code, "VIDEO_THERMAL_PRESSURE")
        self.assertTrue(cancelled.is_set())

    async def test_inflight_unknown_thermal_sample_resets_pressure_streak(self):
        _Profiler.thermal = ["normal", "constrained", "unknown", "constrained", "constrained"]
        scheduler = VideoGenerationScheduler(
            profiler=_Profiler,
            thermal_recheck_delay_seconds=0,
            thermal_recheck_interval_seconds=0.001,
            thermal_pressure_samples=2,
            reserved_cpu_cores=1,
        )
        with self.assertRaises(VideoGenerationAdmissionError) as raised:
            await scheduler.execute(
                request_id="inflight-thermal-gap",
                profile=VideoResourceProfile.BALANCED,
                operation=lambda *_: asyncio.sleep(0.1, result="finished"),
            )
        self.assertEqual(raised.exception.code, "VIDEO_THERMAL_PRESSURE")

    async def test_memory_pressure_fails_before_starting_operation(self):
        _Profiler.memory = (16 * 1024**3, 1 * 1024**3)
        operation = AsyncMock()
        with self.assertRaises(VideoGenerationAdmissionError) as raised:
            await self.scheduler.execute(
                request_id="request-memory",
                profile=VideoResourceProfile.BALANCED,
                operation=operation,
            )
        self.assertEqual(raised.exception.code, "VIDEO_MEMORY_PRESSURE")
        operation.assert_not_awaited()

    async def test_thermal_pressure_fails_closed(self):
        _Profiler.thermal = "constrained"
        operation = AsyncMock()
        with self.assertRaises(VideoGenerationAdmissionError) as raised:
            await self.scheduler.execute(
                request_id="request-thermal",
                profile=VideoResourceProfile.PERFORMANCE,
                operation=operation,
            )
        self.assertEqual(raised.exception.code, "VIDEO_THERMAL_PRESSURE")
        operation.assert_not_awaited()

    async def test_transient_thermal_signal_is_rechecked_before_deferral(self):
        _Profiler.thermal = ["constrained", "normal"]
        result = await self.scheduler.execute(
            request_id="transient-thermal",
            profile=VideoResourceProfile.BALANCED,
            operation=lambda *_: asyncio.sleep(0, result="started"),
        )
        self.assertEqual(result, "started")

    async def test_unknown_thermal_state_does_not_claim_thermal_safety(self):
        _Profiler.thermal = "unknown"
        result = await self.scheduler.execute(
            request_id="request-unknown-thermal",
            profile=VideoResourceProfile.BALANCED,
            operation=lambda *_: asyncio.sleep(0, result="ok"),
        )
        self.assertEqual(result, "ok")

    async def test_duplicate_active_request_is_rejected(self):
        started = asyncio.Event()
        release = asyncio.Event()

        async def operation(_, __, ___):
            started.set()
            await release.wait()

        first = asyncio.create_task(self.scheduler.execute(
            request_id="same-request",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
        ))
        await started.wait()
        with self.assertRaises(VideoGenerationAdmissionError) as raised:
            await self.scheduler.execute(
                request_id="same-request",
                profile=VideoResourceProfile.BALANCED,
                operation=operation,
            )
        self.assertEqual(raised.exception.code, "DUPLICATE_VIDEO_REQUEST")
        release.set()
        await first

    async def test_cancellation_releases_slot_and_request_identity(self):
        started = asyncio.Event()
        cleaned = asyncio.Event()

        async def operation(_, __, ___):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cleaned.set()

        task = asyncio.create_task(self.scheduler.execute(
            request_id="cancel-request",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
        ))
        await started.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(cleaned.is_set())
        self.assertEqual(await self.scheduler.execute(
            request_id="cancel-request",
            profile=VideoResourceProfile.BALANCED,
            operation=lambda *_: asyncio.sleep(0, result="reused"),
        ), "reused")

    async def test_waiting_queue_is_bounded_and_cancelled_waiters_are_removed(self):
        started = asyncio.Event()
        release = asyncio.Event()

        async def operation(_, __, ___):
            started.set()
            await release.wait()

        first = asyncio.create_task(self.scheduler.execute(
            request_id="queue-active",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
        ))
        await started.wait()
        second = asyncio.create_task(self.scheduler.execute(
            request_id="queue-2",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
        ))
        third = asyncio.create_task(self.scheduler.execute(
            request_id="queue-3",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
        ))
        for _ in range(10):
            if len(self.scheduler._queued) == 2:
                break
            await asyncio.sleep(0)
        self.assertEqual(len(self.scheduler._queued), 2)
        with self.assertRaises(VideoGenerationAdmissionError) as raised:
            await self.scheduler.execute(
                request_id="queue-overflow",
                profile=VideoResourceProfile.BALANCED,
                operation=operation,
            )
        self.assertEqual(raised.exception.code, "VIDEO_QUEUE_FULL")
        second.cancel()
        third.cancel()
        for waiter in (second, third):
            with self.assertRaises(asyncio.CancelledError):
                await waiter
        release.set()
        await first

    async def test_sustained_inflight_memory_pressure_cancels_and_cleans_operation(self):
        _Profiler.memory = [
            (16 * 1024**3, 12 * 1024**3),
            (16 * 1024**3, 1 * 1024**3),
            (16 * 1024**3, 1 * 1024**3),
        ]
        scheduler = VideoGenerationScheduler(
            profiler=_Profiler,
            thermal_recheck_delay_seconds=0,
            memory_recheck_interval_seconds=0.001,
            memory_pressure_samples=2,
        )
        started = asyncio.Event()
        cleaned = asyncio.Event()

        async def operation(_, __, ___):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cleaned.set()

        task = asyncio.create_task(scheduler.execute(
            request_id="inflight-memory-pressure",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
        ))
        await started.wait()
        with self.assertRaises(VideoGenerationAdmissionError) as raised:
            await task
        self.assertEqual(raised.exception.code, "VIDEO_MEMORY_PRESSURE")
        self.assertTrue(cleaned.is_set())

        _Profiler.memory = (16 * 1024**3, 12 * 1024**3)
        result = await scheduler.execute(
            request_id="after-memory-pressure",
            profile=VideoResourceProfile.BALANCED,
            operation=lambda *_: asyncio.sleep(0, result="slot-released"),
        )
        self.assertEqual(result, "slot-released")

    async def test_invalid_inflight_sample_breaks_consecutive_pressure_sequence(self):
        _Profiler.memory = [
            (16 * 1024**3, 12 * 1024**3),
            (16 * 1024**3, 1 * 1024**3),
            (16 * 1024**3, 20 * 1024**3),
            (16 * 1024**3, 1 * 1024**3),
            (16 * 1024**3, 12 * 1024**3),
        ]
        scheduler = VideoGenerationScheduler(
            profiler=_Profiler,
            thermal_recheck_delay_seconds=0,
            memory_recheck_interval_seconds=0.001,
            memory_pressure_samples=2,
        )
        result = await scheduler.execute(
            request_id="invalid-sample-breaks-pressure",
            profile=VideoResourceProfile.BALANCED,
            operation=lambda *_: asyncio.sleep(0.015, result="completed"),
        )
        self.assertEqual(result, "completed")

    async def test_unavailable_inflight_sample_breaks_consecutive_pressure_sequence(self):
        _Profiler.memory = [
            (16 * 1024**3, 12 * 1024**3),
            (16 * 1024**3, 1 * 1024**3),
            OSError("telemetry unavailable"),
            (16 * 1024**3, 1 * 1024**3),
            (16 * 1024**3, 12 * 1024**3),
        ]
        scheduler = VideoGenerationScheduler(
            profiler=_Profiler,
            thermal_recheck_delay_seconds=0,
            memory_recheck_interval_seconds=0.001,
            memory_pressure_samples=2,
        )
        result = await scheduler.execute(
            request_id="unavailable-sample-breaks-pressure",
            profile=VideoResourceProfile.BALANCED,
            operation=lambda *_: asyncio.sleep(0.015, result="completed"),
        )
        self.assertEqual(result, "completed")

    def test_memory_monitor_configuration_is_bounded(self):
        with self.assertRaises(ValueError):
            VideoGenerationScheduler(memory_recheck_interval_seconds=61)
        with self.assertRaises(ValueError):
            VideoGenerationScheduler(memory_pressure_samples=0)

    async def test_invalid_telemetry_fails_closed(self):
        _Profiler.memory = (16 * 1024**3, 20 * 1024**3)
        with self.assertRaises(VideoGenerationAdmissionError) as raised:
            await self.scheduler.execute(
                request_id="bad-telemetry",
                profile=VideoResourceProfile.BALANCED,
                operation=lambda *_: asyncio.sleep(0),
            )
        self.assertEqual(raised.exception.code, "VIDEO_RESOURCE_TELEMETRY_INVALID")

    async def test_stage_plan_is_built_after_resource_admission_and_passed_to_operation(
        self,
    ):
        received = []

        async def operation(_, __, cpu_threads, stage_plan):
            received.extend(stage_plan)
            self.assertEqual(cpu_threads, 7)
            return "planned"

        result = await self.scheduler.execute(
            request_id="stage-plan-cpu-fallback",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
            stage_requirements=(
                VideoStageRequirement(
                    VideoPipelineStage.DENOISING,
                    (VideoComputeBackend.METAL, VideoComputeBackend.CPU),
                    None,
                    cpu_thread_demand=8,
                ),
            ),
        )
        self.assertEqual(result, "planned")
        self.assertEqual(len(received), 1)
        self.assertEqual(received[0].backend, VideoComputeBackend.CPU)
        self.assertEqual(
            received[0].reason_code,
            "CPU_SELECTED_WITH_SCHEDULER_MEMORY_GUARD",
        )

    async def test_stage_plan_fails_closed_when_no_backend_is_qualified(
        self,
    ):
        operation = AsyncMock()
        with self.assertRaises(VideoGenerationAdmissionError) as raised:
            await self.scheduler.execute(
                request_id="stage-plan-no-qualified-backend",
                profile=VideoResourceProfile.BALANCED,
                operation=operation,
                stage_requirements=(
                    VideoStageRequirement(
                        VideoPipelineStage.DENOISING,
                        (VideoComputeBackend.METAL,),
                        None,
                    ),
                ),
            )
        self.assertEqual(raised.exception.code, "VIDEO_STAGE_PLAN_UNAVAILABLE")
        operation.assert_not_awaited()

    async def test_stage_planning_rechecks_memory_after_preflight(self):
        _Profiler.memory = [
            (16 * 1024**3, 12 * 1024**3),
            (16 * 1024**3, 1 * 1024**3),
        ]
        operation = AsyncMock()
        with self.assertRaises(VideoGenerationAdmissionError) as raised:
            await self.scheduler.execute(
                request_id="stage-plan-fresh-memory",
                profile=VideoResourceProfile.BALANCED,
                operation=operation,
                stage_requirements=(
                    VideoStageRequirement(
                        VideoPipelineStage.DENOISING,
                        (VideoComputeBackend.METAL, VideoComputeBackend.CPU),
                        None,
                    ),
                ),
            )
        self.assertEqual(raised.exception.code, "VIDEO_MEMORY_PRESSURE")
        operation.assert_not_awaited()


    async def test_monitor_pressure_wins_when_operation_finishes_in_same_turn(self):
        operation_finished = asyncio.Event()

        async def operation(*_):
            operation_finished.set()
            await asyncio.sleep(0)
            return "completed"

        async def memory_monitor(**_):
            await operation_finished.wait()
            raise VideoGenerationAdmissionError("VIDEO_MEMORY_PRESSURE")

        async def thermal_monitor(**_):
            await asyncio.Event().wait()

        with (
            patch.object(self.scheduler, "_monitor_memory", side_effect=memory_monitor),
            patch.object(self.scheduler, "_monitor_thermal", side_effect=thermal_monitor),
        ):
            with self.assertRaises(VideoGenerationAdmissionError) as raised:
                await self.scheduler._run_with_memory_guard(
                    operation=operation,
                    policy=POLICIES[VideoResourceProfile.BALANCED],
                    profile=VideoResourceProfile.BALANCED,
                    cpu_threads=1,
                )

        self.assertEqual(raised.exception.code, "VIDEO_MEMORY_PRESSURE")


if __name__ == "__main__":
    unittest.main()
