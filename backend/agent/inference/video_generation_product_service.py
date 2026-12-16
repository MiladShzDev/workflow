"""Application-owned lifecycle primitives for managed video Product execution."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
    VideoGenerationProductExecution,
    VideoGenerationRequestBuildContext,
)


class VideoGenerationClientDisconnected(RuntimeError):
    """Raised when the requesting HTTP client disconnects before task completion."""


class VideoGenerationProductService:
    """Own request-task observation and cleanup without owning model execution.

    Cancelling this task cancels MYAGENT's awaited Driver/client coroutine. It does
    not claim that a remote Runtime or external inference process has stopped.
    """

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
