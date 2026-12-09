import asyncio
import unittest
from unittest.mock import AsyncMock

from agent.inference.video_generation_scheduler import (
    POLICIES,
    VideoGenerationAdmissionError,
    VideoGenerationScheduler,
    VideoResourceProfile,
    required_free_memory,
)


class _Profiler:
    memory = (16 * 1024**3, 12 * 1024**3)
    thermal = "normal"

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
    def _thermal_pressure(cls):
        if isinstance(cls.thermal, list):
            return cls.thermal.pop(0)
        return cls.thermal


class VideoGenerationSchedulerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        _Profiler.memory = (16 * 1024**3, 12 * 1024**3)
        _Profiler.thermal = "normal"
        self.scheduler = VideoGenerationScheduler(
            profiler=_Profiler, thermal_recheck_delay_seconds=0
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

    async def test_executes_with_policy_deadline(self):
        async def operation(deadline, priority):
            self.assertEqual(priority, "normal")
            return deadline

        result = await self.scheduler.execute(
            request_id="request-1",
            profile=VideoResourceProfile.BALANCED,
            operation=operation,
        )
        self.assertEqual(
            result, POLICIES[VideoResourceProfile.BALANCED].generation_deadline_seconds
        )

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

        async def operation(_, __):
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

        async def operation(_, __):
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

        async def operation(_, __):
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

        async def operation(_, __):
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


if __name__ == "__main__":
    unittest.main()
