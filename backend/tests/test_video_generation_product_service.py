import asyncio
import unittest
from unittest.mock import AsyncMock

from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
    VideoGenerationRequestBuildContext,
)
from agent.inference.video_generation_product_service import (
    VideoGenerationClientDisconnected,
    VideoGenerationProductService,
)


class VideoGenerationProductServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_dispatches_product_generation_through_application_service(self):
        service = VideoGenerationProductService()
        registry = VideoGenerationExecutionRegistry()
        expected = object()
        registry.execute_product_generation = AsyncMock(return_value=expected)
        context = object.__new__(VideoGenerationRequestBuildContext)
        profile = {"architecture": "test-video"}

        result = await service.execute_generation(
            registry, "test-driver", context, profile,
        )

        self.assertIs(result, expected)
        registry.execute_product_generation.assert_awaited_once_with(
            "test-driver", context, profile,
        )

    async def test_dispatches_registered_product_through_application_service(self):
        service = VideoGenerationProductService()
        registry = VideoGenerationExecutionRegistry()
        expected = {"status": "completed", "driver_id": "test-driver"}
        registry.execute_product = AsyncMock(return_value=expected)
        common = {"model_id": "test-model"}
        parameters = {"quality": "high"}
        request_context = object()

        result = await service.execute_registered_product(
            registry, "test-driver", common, parameters, request_context,
        )

        self.assertEqual(result, expected)
        registry.execute_product.assert_awaited_once_with(
            "test-driver", common, parameters, request_context,
        )

    async def test_rejects_invalid_registered_product_binding(self):
        service = VideoGenerationProductService()

        with self.assertRaisesRegex(TypeError, "registered_product_binding_invalid"):
            await service.execute_registered_product(
                object(), "test-driver", {}, {}, object(),
            )

    async def test_rejects_invalid_product_generation_binding(self):
        service = VideoGenerationProductService()

        with self.assertRaisesRegex(TypeError, "generation_binding_invalid"):
            await service.execute_generation(
                object(), "test-driver", object(), {},
            )

    async def test_returns_completed_request_task_result(self):
        service = VideoGenerationProductService()
        task = asyncio.create_task(asyncio.sleep(0, result={"status": "completed"}))

        result = await service.await_request_task(
            task,
            is_disconnected=lambda: asyncio.sleep(0, result=False),
            poll_interval_seconds=0.01,
        )

        self.assertEqual(result, {"status": "completed"})

    async def test_disconnect_cancels_and_reaps_only_the_client_task(self):
        service = VideoGenerationProductService()
        started = asyncio.Event()
        cancelled = asyncio.Event()

        async def execute():
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cancelled.set()
                raise

        task = asyncio.create_task(execute())

        async def disconnected():
            await started.wait()
            return True

        with self.assertRaises(VideoGenerationClientDisconnected):
            await service.await_request_task(
                task,
                is_disconnected=disconnected,
                poll_interval_seconds=0.01,
            )

        self.assertTrue(task.done())
        self.assertTrue(cancelled.is_set())

    async def test_caller_cancellation_cancels_and_reaps_request_task(self):
        service = VideoGenerationProductService()
        started = asyncio.Event()
        cancelled = asyncio.Event()

        async def execute():
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cancelled.set()
                raise

        task = asyncio.create_task(execute())
        observer = asyncio.create_task(service.await_request_task(
            task,
            is_disconnected=lambda: asyncio.sleep(0, result=False),
            poll_interval_seconds=0.01,
        ))
        await started.wait()
        observer.cancel()

        with self.assertRaises(asyncio.CancelledError):
            await observer

        self.assertTrue(task.done())
        self.assertTrue(cancelled.is_set())

    async def test_rejects_unbounded_poll_interval(self):
        service = VideoGenerationProductService()
        task = asyncio.create_task(asyncio.sleep(0))

        with self.assertRaisesRegex(ValueError, "poll_interval_invalid"):
            await service.await_request_task(
                task,
                is_disconnected=lambda: asyncio.sleep(0, result=False),
                poll_interval_seconds=10,
            )

        await task


if __name__ == "__main__":
    unittest.main()
