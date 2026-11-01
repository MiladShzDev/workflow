"""Request-scoped cancellation for active Local inference HTTP operations.

The registry only owns the lifetime of an inference coroutine. Request lifecycle
state remains authoritative in RequestStateManager; cancellation never implies
that generated output or external computation can be rolled back.
"""
from __future__ import annotations

import asyncio


class LocalInferenceCancellationRegistry:
    """Tracks active local inference handler tasks by their opaque request ID."""

    def __init__(self) -> None:
        self._tasks: dict[str, asyncio.Task] = {}

    def register(self, request_id: str, task: asyncio.Task) -> bool:
        if not isinstance(request_id, str) or not request_id.strip() or task.done():
            return False
        current = self._tasks.get(request_id)
        if current is not None and not current.done():
            return False
        self._tasks[request_id] = task
        return True

    def cancel(self, request_id: str) -> bool:
        task = self._tasks.get(request_id)
        if task is None or task.done():
            return False
        task.cancel()
        return True

    def unregister(self, request_id: str, task: asyncio.Task) -> None:
        if self._tasks.get(request_id) is task:
            self._tasks.pop(request_id, None)


local_inference_cancellations = LocalInferenceCancellationRegistry()


def cancel_local_inference_request(request_id: str) -> bool:
    """Signal cancellation to the exact active inference handler, if present."""
    return local_inference_cancellations.cancel(request_id)
