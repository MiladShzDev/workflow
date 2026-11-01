"""Bounded synchronous dispatch coordinator for Computer Use Actions.

The coordinator deliberately does not claim, retry, or interpret approvals.
A capacity lease is acquired before the caller consumes an approval. A timed
out worker retains its capacity slot until the underlying thread actually exits.
"""
from __future__ import annotations

import threading
from concurrent.futures import Future, ThreadPoolExecutor, TimeoutError
from typing import Callable, Generic, TypeVar


T = TypeVar("T")


class _ExecutionLease:
    def __init__(self, coordinator: "ComputerUseExecutionCoordinator"):
        self._coordinator = coordinator
        self._transferred = False
        self._released = False
        self._lock = threading.Lock()

    def dispatch(self, operation: Callable[[], T], *, timeout_seconds: int) -> tuple[str, T | None]:
        try:
            future: Future[T] = self._coordinator._executor.submit(operation)
        except Exception:
            return "dispatch_failed", None

        self._transferred = True
        future.add_done_callback(lambda _completed: self._release())
        try:
            return "completed", future.result(timeout=timeout_seconds)
        except TimeoutError:
            # The thread may still be performing an OS side effect. Do not cancel
            # the Future or release capacity until its actual completion.
            return "timed_out", None
        except Exception:
            return "worker_failed", None

    def _release(self) -> None:
        with self._lock:
            if self._released:
                return
            self._released = True
        self._coordinator._capacity.release()

    def __enter__(self) -> "_ExecutionLease":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        if not self._transferred:
            self._release()


class ComputerUseExecutionCoordinator:
    """Bounds active plus queued Action dispatches within one Backend process."""

    def __init__(self, *, max_concurrent: int = 1, max_pending: int = 0):
        if type(max_concurrent) is not int or max_concurrent < 1:
            raise ValueError("max_concurrent must be a positive integer")
        if type(max_pending) is not int or max_pending < 0:
            raise ValueError("max_pending must be a non-negative integer")
        self.max_concurrent = max_concurrent
        self.max_pending = max_pending
        self._capacity = threading.BoundedSemaphore(max_concurrent + max_pending)
        self._executor = ThreadPoolExecutor(
            max_workers=max_concurrent,
            thread_name_prefix="computer-use",
        )

    def reserve(self) -> _ExecutionLease | None:
        """Reserve bounded capacity before an approval claim is consumed."""
        if not self._capacity.acquire(blocking=False):
            return None
        return _ExecutionLease(self)

    def shutdown(self, *, wait: bool = False) -> None:
        # Running OS operations are not cancellable by shutting down this pool.
        self._executor.shutdown(wait=wait, cancel_futures=True)
