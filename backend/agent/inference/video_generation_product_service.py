"""Application-owned lifecycle primitives for managed video Product execution."""

from __future__ import annotations

import asyncio
import inspect
import time
from collections.abc import Awaitable, Callable, Mapping
from threading import Lock
from typing import Any

from agent.inference.chat_video_asset_manager import ChatVideoAssetManager
from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
    VideoGenerationProductExecution,
    VideoGenerationProductResult,
    VideoGenerationRequestBuildContext,
)
from agent.inference.video_runtime_observability import (
    VideoRuntimeEventObserver,
    emit_video_runtime_event,
)


class VideoGenerationClientDisconnected(RuntimeError):
    """Raised when the requesting HTTP client disconnects before task completion."""


class VideoGenerationProgressReservationError(RuntimeError):
    """Stable Product progress admission failure with HTTP-neutral metadata."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code
        self.message = message


_PROGRESS_RECORD_CAPACITY = 64
_PROGRESS_RECORD_RETENTION_SECONDS = 6 * 60 * 60
_TERMINAL_PROGRESS_STATUSES = frozenset({"completed", "failed", "cancelled"})


class VideoGenerationProductService:
    """Own managed Product executor registration and request-task cleanup.

    Cancelling this task cancels MYAGENT's awaited Driver/client coroutine. It does
    not claim that a remote Runtime or external inference process has stopped.
    """

    def __init__(self, *, observer: VideoRuntimeEventObserver | None = None) -> None:
        self._registration_lock = Lock()
        self._progress_lock = Lock()
        self._observer = observer
        self._sealed = False

    def register_product_driver(
        self,
        registry: VideoGenerationExecutionRegistry,
        driver_id: str,
        payload_builder: Callable[[Mapping[str, Any], Mapping[str, Any]], Any],
        product_executor: Callable[[Any, Any], Any],
    ) -> None:
        """Register Product execution only through methods of the exact Driver instance."""
        if (
            not isinstance(registry, VideoGenerationExecutionRegistry)
            or not isinstance(driver_id, str)
            or not driver_id.strip()
            or not callable(payload_builder)
            or not callable(product_executor)
        ):
            raise TypeError("video_product_driver_binding_invalid")
        with self._registration_lock:
            if self._sealed:
                raise RuntimeError(
                    "video_product_driver_registration_after_startup_forbidden"
                )
            if not registry.is_registered_driver_method(driver_id, payload_builder):
                raise ValueError("video_product_payload_builder_driver_mismatch")
            if not registry.is_registered_driver_method(driver_id, product_executor):
                raise ValueError("video_product_executor_driver_mismatch")

            async def execute_product(
                common: Mapping[str, Any],
                parameters: Mapping[str, Any],
                request_context: Any,
            ) -> Any:
                product_request = payload_builder(common, parameters)
                result = product_executor(product_request, request_context)
                if not inspect.isawaitable(result):
                    raise TypeError("video_product_executor_must_be_async")
                return await result

            registry.register_product_executor(driver_id, execute_product)

    def reserve_progress_record(
        self,
        progress_records: dict[str, dict[str, Any]],
        *,
        request_id: str,
        conversation_id: str,
        now: float,
    ) -> None:
        """Reserve bounded Product progress capacity without evicting live work.

        Only recognized terminal records are eligible for retention pruning or
        capacity eviction. Unknown/malformed states fail closed when their
        Request ID is reused and are never silently discarded.
        """
        if (
            not isinstance(progress_records, dict)
            or not isinstance(request_id, str)
            or not request_id.strip()
            or not isinstance(conversation_id, str)
            or not conversation_id.strip()
            or type(now) not in (int, float)
        ):
            raise TypeError("video_progress_reservation_binding_invalid")

        with self._progress_lock:
            existing = progress_records.get(request_id)
            if request_id in progress_records:
                if not (
                    isinstance(existing, dict)
                    and isinstance(existing.get("status"), str)
                    and existing["status"] in _TERMINAL_PROGRESS_STATUSES
                ):
                    raise VideoGenerationProgressReservationError(
                        409,
                        "DUPLICATE_VIDEO_REQUEST",
                        "This video request ID is already reserved or has an invalid prior state.",
                    )
                progress_records.pop(request_id)

            for old_id, record in list(progress_records.items()):
                if (
                    isinstance(record, dict)
                    and isinstance(record.get("status"), str)
                    and record["status"] in _TERMINAL_PROGRESS_STATUSES
                    and type(record.get("updated_at")) in (int, float)
                    and now - record["updated_at"] > _PROGRESS_RECORD_RETENTION_SECONDS
                ):
                    progress_records.pop(old_id, None)

            while len(progress_records) >= _PROGRESS_RECORD_CAPACITY:
                evictable = [
                    (
                        record.get("updated_at", 0)
                        if type(record.get("updated_at", 0)) in (int, float)
                        else 0,
                        old_id,
                    )
                    for old_id, record in progress_records.items()
                    if isinstance(record, dict)
                    and isinstance(record.get("status"), str)
                    and record["status"] in _TERMINAL_PROGRESS_STATUSES
                ]
                if not evictable:
                    raise VideoGenerationProgressReservationError(
                        429,
                        "VIDEO_PROGRESS_CAPACITY_REACHED",
                        "Video progress capacity is occupied by active requests. Retry later.",
                    )
                _, oldest_id = min(evictable)
                progress_records.pop(oldest_id, None)

            progress_records[request_id] = {
                "request_id": request_id,
                "conversation_id": conversation_id,
                "progress_percent": 0,
                "stage": "queued",
                "status": "running",
                "updated_at": now,
            }

    def seal(self) -> None:
        """Freeze Product executor registration before request serving."""
        with self._registration_lock:
            self._sealed = True

    async def execute_generation(
        self,
        registry: VideoGenerationExecutionRegistry,
        driver_id: str,
        context: VideoGenerationRequestBuildContext,
        generation_profile: Mapping[str, Any],
    ) -> VideoGenerationProductExecution:
        """Own the application-level Product dispatch into the execution contract."""
        if (
            not isinstance(registry, VideoGenerationExecutionRegistry)
            or not isinstance(driver_id, str)
            or not driver_id.strip()
            or not isinstance(context, VideoGenerationRequestBuildContext)
            or not isinstance(generation_profile, Mapping)
        ):
            raise TypeError("video_product_generation_binding_invalid")
        return await registry.execute_product_generation(
            driver_id,
            context,
            generation_profile,
        )

    async def execute_registered_product(
        self,
        registry: VideoGenerationExecutionRegistry,
        driver_id: str,
        common: Mapping[str, Any],
        parameters: Mapping[str, Any],
        request_context: Any,
    ) -> Mapping[str, Any]:
        """Own dispatch for registered Product adapters on the generic API path."""
        if (
            not isinstance(registry, VideoGenerationExecutionRegistry)
            or not isinstance(driver_id, str)
            or not driver_id.strip()
            or not isinstance(common, Mapping)
            or not isinstance(parameters, Mapping)
        ):
            raise TypeError("video_registered_product_binding_invalid")
        return await registry.execute_product(
            driver_id,
            common,
            parameters,
            request_context,
        )

    def _record_asset_event(
        self,
        *,
        request_id: str,
        runtime_id: str,
        model_id: str,
        driver_id: str,
        event_name: str,
        outcome: str,
        started_at: float,
        reason_code: str | None = None,
        output_bytes: int | None = None,
    ) -> None:
        attributes = (
            {"output_bytes": output_bytes} if type(output_bytes) is int else None
        )
        emit_video_runtime_event(
            self._observer,
            request_id=request_id,
            runtime_id=runtime_id,
            model_id=model_id,
            driver_id=driver_id,
            component="asset_manager",
            event_name=event_name,
            outcome=outcome,
            reason_code=reason_code,
            duration_ms=(time.monotonic() - started_at) * 1000,
            attributes=attributes,
        )

    async def publish_transient_video(
        self,
        assets: ChatVideoAssetManager,
        product_result: VideoGenerationProductResult,
        *,
        request_id: str,
        conversation_id: str,
        model_id: str,
        runtime_id: str,
        driver_id: str,
        is_disconnected: Callable[[], Awaitable[bool]],
    ) -> dict[str, Any]:
        """Publish an inspected result and release it if it cannot be delivered."""
        if (
            not callable(getattr(assets, "create_transient", None))
            or not callable(getattr(assets, "delete_transient", None))
            or not isinstance(product_result, VideoGenerationProductResult)
            or not callable(is_disconnected)
            or not isinstance(request_id, str)
            or not request_id.strip()
            or not isinstance(conversation_id, str)
            or not conversation_id.strip()
            or not isinstance(model_id, str)
            or not model_id.strip()
            or not isinstance(runtime_id, str)
            or not runtime_id.strip()
            or not isinstance(driver_id, str)
            or not driver_id.strip()
        ):
            raise TypeError("video_product_publication_binding_invalid")
        started_at = time.monotonic()
        try:
            asset = assets.create_transient(
                product_result.data,
                product_result.media_type,
                request_id=request_id,
                conversation_id=conversation_id,
                model_id=model_id,
                duration_seconds=product_result.duration_seconds,
                width=product_result.width,
                height=product_result.height,
                fps=product_result.fps,
                frame_count=product_result.frame_count,
                generation_profile=dict(product_result.generation_profile),
                generation_diagnostics=dict(product_result.diagnostics),
            )
        except Exception:
            self._record_asset_event(
                request_id=request_id,
                runtime_id=runtime_id,
                model_id=model_id,
                driver_id=driver_id,
                event_name="video_asset_publication_failed",
                outcome="failed",
                started_at=started_at,
                reason_code="ASSET_REGISTRATION_FAILED",
                output_bytes=len(product_result.data),
            )
            raise
        try:
            if await is_disconnected():
                raise VideoGenerationClientDisconnected(
                    "video_generation_client_disconnected"
                )
        except BaseException as publication_error:
            try:
                assets.delete_transient(
                    asset["asset_id"],
                    request_id=request_id,
                    conversation_id=conversation_id,
                )
            except Exception:
                self._record_asset_event(
                    request_id=request_id,
                    runtime_id=runtime_id,
                    model_id=model_id,
                    driver_id=driver_id,
                    event_name="video_asset_publication_failed",
                    outcome="failed",
                    started_at=started_at,
                    reason_code="ASSET_ROLLBACK_FAILED",
                    output_bytes=len(product_result.data),
                )
                raise
            self._record_asset_event(
                request_id=request_id,
                runtime_id=runtime_id,
                model_id=model_id,
                driver_id=driver_id,
                event_name="video_asset_publication_rolled_back",
                outcome=(
                    "cancelled"
                    if isinstance(
                        publication_error,
                        (VideoGenerationClientDisconnected, asyncio.CancelledError),
                    )
                    else "failed"
                ),
                started_at=started_at,
                reason_code=(
                    "CLIENT_DELIVERY_UNAVAILABLE"
                    if isinstance(
                        publication_error,
                        (VideoGenerationClientDisconnected, asyncio.CancelledError),
                    )
                    else "DELIVERY_CHECK_FAILED"
                ),
                output_bytes=len(product_result.data),
            )
            raise
        self._record_asset_event(
            request_id=request_id,
            runtime_id=runtime_id,
            model_id=model_id,
            driver_id=driver_id,
            event_name="video_asset_published",
            outcome="succeeded",
            started_at=started_at,
            output_bytes=len(product_result.data),
        )
        return asset

    @staticmethod
    async def _cancel_and_reap_task(task: asyncio.Task[Any]) -> None:
        """Finish request-task cancellation even if this waiter is cancelled again."""
        if not task.done():
            task.cancel()
        cleanup = asyncio.gather(task, return_exceptions=True)
        cancellation_received = False
        while not cleanup.done():
            try:
                await asyncio.shield(cleanup)
            except asyncio.CancelledError:
                cancellation_received = True
        cleanup.result()
        if cancellation_received:
            raise asyncio.CancelledError

    async def await_request_task(
        self,
        task: asyncio.Task[Any],
        *,
        is_disconnected: Callable[[], Awaitable[bool]],
        poll_interval_seconds: float = 0.5,
    ) -> Any:
        if not isinstance(task, asyncio.Task) or not callable(is_disconnected):
            raise TypeError("video_product_task_binding_invalid")
        if (
            isinstance(poll_interval_seconds, bool)
            or not isinstance(poll_interval_seconds, (int, float))
            or not 0 < poll_interval_seconds <= 5
        ):
            raise ValueError("video_product_poll_interval_invalid")
        try:
            while not task.done():
                if await is_disconnected():
                    raise VideoGenerationClientDisconnected(
                        "video_generation_client_disconnected"
                    )
                await asyncio.sleep(poll_interval_seconds)
            return await task
        except BaseException:
            await self._cancel_and_reap_task(task)
            raise
