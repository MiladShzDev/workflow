import asyncio
import inspect
import unittest
from unittest.mock import AsyncMock

import agent.inference.video_generation_product_orchestration as product_orchestration
from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
    VideoGenerationRequestBuildContext,
)
from agent.inference.video_generation_product_orchestration import (
    VideoGenerationProductError,
    VideoGenerationProductRequestContext,
)
from agent.inference.video_generation_product_service import (
    VideoGenerationClientDisconnected,
    VideoGenerationProductService,
)


class VideoGenerationProductContextTests(unittest.TestCase):
    @staticmethod
    def _dependencies(**overrides):
        values = {
            "storage": lambda: None,
            "store": lambda _storage: None,
            "inventory_models": AsyncMock(return_value=[]),
            "video_assets": lambda _context: None,
            "product_service": lambda _context: None,
            "await_task": AsyncMock(),
            "cancel_task": AsyncMock(),
        }
        values.update(overrides)
        return product_orchestration.VideoGenerationProductDependencies(**values)

    def _context(self, **overrides):
        values = {
            "execution_registry": VideoGenerationExecutionRegistry(),
            "progress_records": {},
            "is_disconnected": AsyncMock(return_value=False),
            "product_dependencies": self._dependencies(),
        }
        values.update(overrides)
        return VideoGenerationProductRequestContext(**values)

    def test_context_exposes_only_explicit_registry_progress_and_disconnect_capabilities(self):
        registry = VideoGenerationExecutionRegistry()
        progress_records = {}
        disconnect_probe = AsyncMock(return_value=False)
        dependencies = self._dependencies()

        context = VideoGenerationProductRequestContext(
            execution_registry=registry,
            progress_records=progress_records,
            is_disconnected=disconnect_probe,
            product_dependencies=dependencies,
        )

        self.assertIs(context.execution_registry, registry)
        self.assertIs(context.progress_records, progress_records)
        self.assertIs(context.is_disconnected, disconnect_probe)
        self.assertIs(context.product_dependencies, dependencies)
        self.assertFalse(hasattr(context, "app_state"))

    def test_context_rejects_missing_or_untyped_capabilities(self):
        with self.assertRaisesRegex(TypeError, "request_context_invalid"):
            self._context(execution_registry=None)
        with self.assertRaisesRegex(TypeError, "request_context_invalid"):
            self._context(progress_records=None)
        with self.assertRaisesRegex(TypeError, "request_context_invalid"):
            self._context(is_disconnected=None)

    def test_context_accepts_explicit_product_dependencies(self):
        dependencies = product_orchestration.VideoGenerationProductDependencies(
            storage=lambda: None,
            store=lambda _storage: None,
            inventory_models=AsyncMock(return_value=[]),
            video_assets=lambda _context: None,
            product_service=lambda _context: None,
            await_task=AsyncMock(),
            cancel_task=AsyncMock(),
        )
        context = self._context(product_dependencies=dependencies)
        self.assertIs(context.product_dependencies, dependencies)

    def test_context_rejects_missing_or_untyped_product_dependencies(self):
        for dependencies in (None, object()):
            with self.subTest(dependencies=dependencies):
                with self.assertRaisesRegex(TypeError, "request_context_invalid"):
                    self._context(product_dependencies=dependencies)

    def test_product_dependencies_reject_non_callable_adapters(self):
        valid = {
            "storage": lambda: None,
            "store": lambda _storage: None,
            "inventory_models": AsyncMock(return_value=[]),
            "video_assets": lambda _context: None,
            "product_service": lambda _context: None,
            "await_task": AsyncMock(),
            "cancel_task": AsyncMock(),
        }
        for name in valid:
            invalid = dict(valid)
            invalid[name] = None
            with self.subTest(adapter=name):
                with self.assertRaisesRegex(
                    TypeError, "video_product_dependencies_invalid",
                ):
                    product_orchestration.VideoGenerationProductDependencies(
                        **invalid,
                    )

    def test_family_orchestration_requires_explicit_dependencies(self):
        for executor in (
            product_orchestration.execute_wan_product_generation,
            product_orchestration.execute_cogvideox_product_generation,
        ):
            parameter = inspect.signature(executor).parameters["dependencies"]
            self.assertIs(parameter.default, inspect.Parameter.empty)
        self.assertFalse(
            hasattr(
                product_orchestration,
                "DEFAULT_VIDEO_GENERATION_PRODUCT_DEPENDENCIES",
            )
        )

    def test_product_error_preserves_http_mapping_without_http_dependency(self):
        error = VideoGenerationProductError(
            409, "VIDEO_CAPABILITY_CHANGED", "Review readiness again.",
        )

        self.assertEqual(error.status_code, 409)
        self.assertEqual(error.code, "VIDEO_CAPABILITY_CHANGED")
        self.assertEqual(str(error), "VIDEO_CAPABILITY_CHANGED")
        self.assertEqual(error.message, "Review readiness again.")
        self.assertNotIn("Request", vars(product_orchestration))
        self.assertNotIn("HTTPException", vars(product_orchestration))

    def test_product_error_rejects_invalid_status_or_code(self):
        with self.assertRaisesRegex(ValueError, "product_error_invalid"):
            VideoGenerationProductError(200, "INVALID", "message")


class VideoGenerationProductServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_registers_driver_owned_product_adapter_through_application_service(self):
        service = VideoGenerationProductService()
        registry = VideoGenerationExecutionRegistry()
        registered = {}

        class FakeDriver:
            def build_product_payload(self, common, parameters):
                return {**common, **parameters}

            async def execute_product(self, payload, request_context):
                return {"payload": payload, "request_context": request_context}

        driver = FakeDriver()
        registry.is_registered_driver_method = lambda driver_id, method: (
            driver_id == "test-driver"
            and getattr(method, "__self__", None) is driver
        )
        registry.register_product_executor = lambda driver_id, executor: registered.update(
            driver_id=driver_id, executor=executor,
        )

        service.register_product_driver(
            registry, "test-driver", driver.build_product_payload,
            driver.execute_product,
        )
        request_context = object()
        result = await registered["executor"](
            {"request_id": "request"}, {"frames": 12}, request_context,
        )

        self.assertEqual(registered["driver_id"], "test-driver")
        self.assertEqual(result["payload"], {"request_id": "request", "frames": 12})
        self.assertIs(result["request_context"], request_context)

    async def test_rejects_unbound_product_payload_builder(self):
        service = VideoGenerationProductService()
        registry = VideoGenerationExecutionRegistry()

        class FakeDriver:
            def build_product_payload(self, common, parameters):
                return {**common, **parameters}

            async def execute_product(self, payload, request_context):
                return {"status": "completed"}

        driver = FakeDriver()
        registry.is_registered_driver_method = lambda _driver_id, method: (
            getattr(method, "__self__", None) is driver
        )

        with self.assertRaisesRegex(ValueError, "payload_builder_driver_mismatch"):
            service.register_product_driver(
                registry, "test-driver",
                lambda common, parameters: {},
                driver.execute_product,
            )

    async def test_rejects_product_executor_from_another_driver_instance(self):
        service = VideoGenerationProductService()
        registry = VideoGenerationExecutionRegistry()

        class FakeDriver:
            def build_product_payload(self, common, parameters):
                return {**common, **parameters}

            async def execute_product(self, payload, request_context):
                return {"status": "completed"}

        registered_driver = FakeDriver()
        foreign_driver = FakeDriver()
        registry.is_registered_driver_method = lambda _driver_id, method: (
            getattr(method, "__self__", None) is registered_driver
        )

        with self.assertRaisesRegex(ValueError, "product_executor_driver_mismatch"):
            service.register_product_driver(
                registry, "test-driver", registered_driver.build_product_payload,
                foreign_driver.execute_product,
            )

    async def test_product_registration_is_rejected_after_startup_seal(self):
        service = VideoGenerationProductService()
        service.seal()
        registry = VideoGenerationExecutionRegistry()

        class FakeDriver:
            def build_product_payload(self, common, parameters):
                return {**common, **parameters}

            async def execute_product(self, payload, request_context):
                return {"status": "completed"}

        driver = FakeDriver()
        with self.assertRaisesRegex(
            RuntimeError,
            "video_product_driver_registration_after_startup_forbidden",
        ):
            service.register_product_driver(
                registry, "test-driver", driver.build_product_payload,
                driver.execute_product,
            )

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
