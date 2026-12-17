import asyncio
import inspect
import unittest
from unittest.mock import AsyncMock

import agent.inference.video_generation_product_orchestration as product_orchestration
from agent.inference import cogvideox_video_product, wan_video_product
from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetError,
    ChatVideoAssetManager,
)
from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
    VideoGenerationProductResult,
    VideoGenerationRequestBuildContext,
)
from agent.inference.video_generation_product_orchestration import (
    VideoGenerationProductError,
    VideoGenerationProductRequestContext,
)
from agent.inference.video_generation_product_service import (
    VideoGenerationClientDisconnected,
    VideoGenerationProductService,
    VideoGenerationProgressReservationError,
)
from agent.inference.video_runtime_observability import (
    BoundedVideoRuntimeEventRecorder,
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

    def test_context_exposes_explicit_application_and_request_capabilities(self):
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
            with (
                self.subTest(dependencies=dependencies),
                self.assertRaisesRegex(
                    TypeError,
                    "request_context_invalid",
                ),
            ):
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
            with (
                self.subTest(adapter=name),
                self.assertRaisesRegex(
                    TypeError,
                    "video_product_dependencies_invalid",
                ),
            ):
                product_orchestration.VideoGenerationProductDependencies(
                    **invalid,
                )

    def test_family_orchestration_requires_explicit_dependencies(self):
        for executor in (
            wan_video_product.execute_wan_product_generation,
            cogvideox_video_product.execute_cogvideox_product_generation,
        ):
            parameter = inspect.signature(executor).parameters["dependencies"]
            self.assertIs(parameter.default, inspect.Parameter.empty)
        self.assertFalse(
            hasattr(
                product_orchestration,
                "DEFAULT_VIDEO_GENERATION_PRODUCT_DEPENDENCIES",
            )
        )

    def test_progress_reservation_never_evicts_running_requests(self):
        records = {
            f"active-{index}": {
                "request_id": f"active-{index}",
                "conversation_id": "conversation",
                "status": "running",
                "updated_at": float(index),
            }
            for index in range(64)
        }

        with self.assertRaisesRegex(
            VideoGenerationProgressReservationError,
            "VIDEO_PROGRESS_CAPACITY_REACHED",
        ) as raised:
            VideoGenerationProductService().reserve_progress_record(
                records,
                request_id="new-request",
                conversation_id="conversation",
                now=100.0,
            )

        self.assertEqual(raised.exception.status_code, 429)
        self.assertEqual(len(records), 64)
        self.assertIn("active-0", records)
        self.assertNotIn("new-request", records)

    def test_progress_reservation_evicts_terminal_before_active_requests(self):
        records = {
            f"active-{index}": {
                "request_id": f"active-{index}",
                "conversation_id": "conversation",
                "status": "running",
                "updated_at": float(index),
            }
            for index in range(63)
        }
        records["completed-oldest"] = {
            "request_id": "completed-oldest",
            "conversation_id": "conversation",
            "status": "completed",
            "updated_at": 1.0,
        }

        VideoGenerationProductService().reserve_progress_record(
            records,
            request_id="new-request",
            conversation_id="conversation",
            now=100.0,
        )

        self.assertEqual(len(records), 64)
        self.assertNotIn("completed-oldest", records)
        self.assertIn("active-0", records)
        self.assertEqual(records["new-request"]["status"], "running")

    def test_progress_reservation_rejects_duplicate_before_capacity_eviction(self):
        records = {
            "active-request": {
                "request_id": "active-request",
                "conversation_id": "conversation",
                "status": "running",
                "updated_at": 1.0,
            },
            **{
                f"completed-{index}": {
                    "request_id": f"completed-{index}",
                    "conversation_id": "conversation",
                    "status": "completed",
                    "updated_at": float(index + 2),
                }
                for index in range(63)
            },
        }
        original_ids = set(records)

        with self.assertRaisesRegex(
            VideoGenerationProgressReservationError,
            "DUPLICATE_VIDEO_REQUEST",
        ):
            VideoGenerationProductService().reserve_progress_record(
                records,
                request_id="active-request",
                conversation_id="conversation",
                now=100.0,
            )

        self.assertEqual(set(records), original_ids)

    def test_progress_reservation_preserves_unknown_same_id_records(self):
        for prior_record in (
            {"status": "queued"},
            {"status": "unknown"},
            {"status": None},
            {},
        ):
            with self.subTest(prior_record=prior_record):
                records = {"reused-request": prior_record}

                with self.assertRaisesRegex(
                    VideoGenerationProgressReservationError,
                    "DUPLICATE_VIDEO_REQUEST",
                ):
                    VideoGenerationProductService().reserve_progress_record(
                        records,
                        request_id="reused-request",
                        conversation_id="conversation",
                        now=100.0,
                    )

                self.assertIs(records["reused-request"], prior_record)
                self.assertEqual(len(records), 1)

    def test_progress_reservation_errors_map_to_transport_neutral_product_errors(self):
        service = VideoGenerationProductService()
        dependencies = self._dependencies(product_service=lambda _context: service)
        context = self._context(product_dependencies=dependencies)
        prior_record = {"status": "running"}
        context.progress_records["duplicate"] = prior_record

        with self.assertRaisesRegex(
            VideoGenerationProductError,
            "DUPLICATE_VIDEO_REQUEST",
        ) as raised:
            product_orchestration._reserve_product_progress(
                context,
                dependencies,
                request_id="duplicate",
                conversation_id="conversation",
                now=100.0,
            )

        self.assertEqual(raised.exception.status_code, 409)
        self.assertIs(context.progress_records["duplicate"], prior_record)

    def test_product_error_preserves_http_mapping_without_http_dependency(self):
        error = VideoGenerationProductError(
            409,
            "VIDEO_CAPABILITY_CHANGED",
            "Review readiness again.",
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
    def test_progress_reservation_rejects_invalid_bindings(self):
        service = VideoGenerationProductService()
        for records, request_id, conversation_id, now in (
            (None, "request", "conversation", 1.0),
            ({}, "", "conversation", 1.0),
            ({}, "request", "", 1.0),
            ({}, "request", "conversation", True),
        ):
            with (
                self.subTest(records=records, request_id=request_id, now=now),
                self.assertRaisesRegex(
                    TypeError,
                    "video_progress_reservation_binding_invalid",
                ),
            ):
                service.reserve_progress_record(
                    records,
                    request_id=request_id,
                    conversation_id=conversation_id,
                    now=now,
                )

    async def test_registers_driver_owned_product_adapter_through_application_service(
        self,
    ):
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
            driver_id == "test-driver" and getattr(method, "__self__", None) is driver
        )
        registry.register_product_executor = lambda driver_id, executor: (
            registered.update(driver_id=driver_id, executor=executor)
        )

        service.register_product_driver(
            registry,
            "test-driver",
            driver.build_product_payload,
            driver.execute_product,
        )
        request_context = object()
        result = await registered["executor"](
            {"request_id": "request"},
            {"frames": 12},
            request_context,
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
                registry,
                "test-driver",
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
                registry,
                "test-driver",
                registered_driver.build_product_payload,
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
                registry,
                "test-driver",
                driver.build_product_payload,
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
            registry,
            "test-driver",
            context,
            profile,
        )

        self.assertIs(result, expected)
        registry.execute_product_generation.assert_awaited_once_with(
            "test-driver",
            context,
            profile,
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
            registry,
            "test-driver",
            common,
            parameters,
            request_context,
        )

        self.assertEqual(result, expected)
        registry.execute_product.assert_awaited_once_with(
            "test-driver",
            common,
            parameters,
            request_context,
        )

    async def test_rejects_invalid_registered_product_binding(self):
        service = VideoGenerationProductService()

        with self.assertRaisesRegex(TypeError, "registered_product_binding_invalid"):
            await service.execute_registered_product(
                object(),
                "test-driver",
                {},
                {},
                object(),
            )

    async def test_rejects_invalid_product_generation_binding(self):
        service = VideoGenerationProductService()

        with self.assertRaisesRegex(TypeError, "generation_binding_invalid"):
            await service.execute_generation(
                object(),
                "test-driver",
                object(),
                {},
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
        observer = asyncio.create_task(
            service.await_request_task(
                task,
                is_disconnected=lambda: asyncio.sleep(0, result=False),
                poll_interval_seconds=0.01,
            )
        )
        await started.wait()
        observer.cancel()

        with self.assertRaises(asyncio.CancelledError):
            await observer

        self.assertTrue(task.done())
        self.assertTrue(cancelled.is_set())

    async def test_repeated_caller_cancellation_does_not_interrupt_task_reaping(self):
        service = VideoGenerationProductService()
        started = asyncio.Event()
        cancellation_started = asyncio.Event()
        allow_exit = asyncio.Event()

        async def execute():
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cancellation_started.set()
                await allow_exit.wait()

        task = asyncio.create_task(execute())
        observer = asyncio.create_task(
            service.await_request_task(
                task,
                is_disconnected=lambda: asyncio.sleep(0, result=False),
                poll_interval_seconds=0.01,
            )
        )
        await started.wait()
        observer.cancel()
        await cancellation_started.wait()
        observer.cancel()
        await asyncio.sleep(0)
        self.assertFalse(observer.done())
        self.assertFalse(task.done())

        allow_exit.set()
        with self.assertRaises(asyncio.CancelledError):
            await observer

        self.assertTrue(task.done())
        self.assertTrue(observer.done())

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


class VideoGenerationProductPublicationTests(unittest.IsolatedAsyncioTestCase):
    @staticmethod
    def _result() -> VideoGenerationProductResult:
        return VideoGenerationProductResult(
            data=b"\x00\x00\x00\x18ftypisom" + b"\x00" * 16,
            media_type="video/mp4",
            width=64,
            height=64,
            frame_count=8,
            fps=8,
            duration_seconds=1.0,
            generation_profile={
                "schema_version": 1,
                "native_width": 64,
                "native_height": 64,
                "fps": 8,
                "frame_count": 8,
                "duration_seconds": 1.0,
            },
            diagnostics={},
        )

    async def _publish(self, assets, is_disconnected, service=None):
        service = service or VideoGenerationProductService()
        return await service.publish_transient_video(
            assets,
            self._result(),
            request_id="req",
            conversation_id="chat",
            model_id="model",
            runtime_id="engine-a",
            driver_id="engine-a-driver",
            is_disconnected=is_disconnected,
        )

    async def test_connected_client_keeps_published_asset(self) -> None:
        assets = ChatVideoAssetManager()

        async def connected() -> bool:
            return False

        asset = await self._publish(assets, connected)
        data, media_type = assets.get_bytes(
            asset["asset_id"],
            request_id="req",
            conversation_id="chat",
        )
        self.assertEqual(media_type, "video/mp4")
        self.assertEqual(data, self._result().data)

    async def test_successful_publication_emits_bounded_asset_event(self) -> None:
        recorder = BoundedVideoRuntimeEventRecorder()
        service = VideoGenerationProductService(observer=recorder)
        assets = ChatVideoAssetManager()

        async def connected() -> bool:
            return False

        await self._publish(assets, connected, service)
        events = recorder.snapshot(request_id="req")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_name, "video_asset_published")
        self.assertEqual(events[0].component, "asset_manager")
        self.assertEqual(events[0].runtime_id, "engine-a")
        self.assertEqual(events[0].driver_id, "engine-a-driver")
        self.assertEqual(events[0].attributes["output_bytes"], len(self._result().data))

    async def test_registration_failure_emits_stable_failure_event(self) -> None:
        recorder = BoundedVideoRuntimeEventRecorder()
        service = VideoGenerationProductService(observer=recorder)
        assets = ChatVideoAssetManager()

        def fail_registration(*args, **kwargs):
            raise ChatVideoAssetError("video_asset_entry_quota_exceeded")

        assets.create_transient = fail_registration

        async def connected() -> bool:
            return False

        with self.assertRaisesRegex(ChatVideoAssetError, "quota_exceeded"):
            await self._publish(assets, connected, service)
        event = recorder.snapshot(request_id="req")[0]
        self.assertEqual(event.event_name, "video_asset_publication_failed")
        self.assertEqual(event.reason_code, "ASSET_REGISTRATION_FAILED")

    async def test_rollback_failure_is_observed_without_leaking_asset_identity(
        self,
    ) -> None:
        recorder = BoundedVideoRuntimeEventRecorder()
        service = VideoGenerationProductService(observer=recorder)
        assets = ChatVideoAssetManager()

        def fail_rollback(*args, **kwargs):
            raise RuntimeError("cleanup failed")

        assets.delete_transient = fail_rollback

        async def disconnected() -> bool:
            return True

        with self.assertRaisesRegex(RuntimeError, "cleanup failed"):
            await self._publish(assets, disconnected, service)
        event = recorder.snapshot(request_id="req")[0]
        self.assertEqual(event.event_name, "video_asset_publication_failed")
        self.assertEqual(event.reason_code, "ASSET_ROLLBACK_FAILED")
        self.assertNotIn("asset_id", event.attributes)

    async def test_undeliverable_asset_is_released(self) -> None:
        for failure, expected in (
            (None, VideoGenerationClientDisconnected),
            (asyncio.CancelledError(), asyncio.CancelledError),
        ):
            assets = ChatVideoAssetManager()

            async def disconnected(failure=failure) -> bool:
                if failure is not None:
                    raise failure
                return True

            recorder = BoundedVideoRuntimeEventRecorder()
            service = VideoGenerationProductService(observer=recorder)
            with self.subTest(expected=expected.__name__):
                with self.assertRaises(expected):
                    await self._publish(assets, disconnected, service)
                self.assertEqual(assets.release_request("req", "chat"), 0)
                event = recorder.snapshot(request_id="req")[0]
                self.assertEqual(
                    event.event_name, "video_asset_publication_rolled_back"
                )
                self.assertEqual(event.outcome, "cancelled")


if __name__ == "__main__":
    unittest.main()
