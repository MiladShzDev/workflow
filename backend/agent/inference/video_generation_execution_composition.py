"""Trusted Backend composition for the sole universal video execution registry."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from threading import Lock
from typing import Any

from agent.inference.video_generation_execution_contract import (
    VideoGenerationDriver,
    VideoGenerationExecutionRegistry,
)
from agent.inference.video_runtime_observability import VideoRuntimeEventObserver


class VideoGenerationExecutionComposition:
    """Own one registry and close registration before request serving begins."""

    def __init__(self, *, observer: VideoRuntimeEventObserver | None = None) -> None:
        self._registry = VideoGenerationExecutionRegistry(observer=observer)
        self._registration_lock = Lock()
        self._sealed = False

    @property
    def registry(self) -> VideoGenerationExecutionRegistry:
        """Return the one application-scoped dispatch registry."""
        return self._registry

    @property
    def sealed(self) -> bool:
        with self._registration_lock:
            return self._sealed

    def register_driver(self, driver: VideoGenerationDriver) -> None:
        """Register trusted, code-owned Driver implementations before startup."""
        with self._registration_lock:
            if self._sealed:
                raise RuntimeError("video_generation_driver_registration_after_startup_forbidden")
            self._registry.register(driver)

    def register_product_executor(
        self,
        driver_id: str,
        executor: Callable[[Mapping[str, Any], Mapping[str, Any], Any], Any],
    ) -> None:
        """Bind one trusted Product adapter before the application starts serving."""
        with self._registration_lock:
            if self._sealed:
                raise RuntimeError("video_generation_driver_registration_after_startup_forbidden")
            self._registry.register_product_executor(driver_id, executor)

    def seal(self) -> None:
        """Make the Driver allowlist immutable for the running application lifetime."""
        with self._registration_lock:
            self._sealed = True
