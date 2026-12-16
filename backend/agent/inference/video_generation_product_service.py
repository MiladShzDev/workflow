"""Application-owned lifecycle primitives for managed video Product execution."""
from __future__ import annotations

import asyncio
import inspect
from collections.abc import Awaitable, Callable, Mapping
from threading import Lock
from typing import Any

from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
    VideoGenerationProductExecution,
    VideoGenerationRequestBuildContext,
)


class VideoGenerationClientDisconnected(RuntimeError):
    """Raised when the requesting HTTP client disconnects before task completion."""


class VideoGenerationProductService:
    """Own managed Product executor registration and request-task cleanup.

    Cancelling this task cancels MYAGENT's awaited Driver/client coroutine. It does
    not claim that a remote Runtime or external inference process has stopped.
    """

    def __init__(self) -> None:
        self._registration_lock = Lock()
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
            driver_id, context, generation_profile,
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
            driver_id, common, parameters, request_context,
        )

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
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            raise
