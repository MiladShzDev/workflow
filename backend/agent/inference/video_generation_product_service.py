"""Application-owned lifecycle primitives for managed video Product execution."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any


class VideoGenerationClientDisconnected(RuntimeError):
    """Raised when the requesting HTTP client disconnects before task completion."""


class VideoGenerationProductService:
    """Own request-task observation and cleanup without owning model execution.

    Cancelling this task cancels MYAGENT's awaited Driver/client coroutine. It does
    not claim that a remote Runtime or external inference process has stopped.
    """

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
