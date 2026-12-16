"""Trusted Backend composition for the sole universal video execution registry."""
from __future__ import annotations

import inspect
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

    def register_product_orchestrator(
        self,
        driver_id: str,
        payload_builder: Callable[[Mapping[str, Any], Mapping[str, Any]], Any],
        orchestrator: Callable[[Any, Any], Any],
    ) -> None:
        """Compose a Driver-owned request builder with an API-level lifecycle.

        The Driver validates and constructs its strict Product payload. The
        orchestration callback remains outside the Driver and is invoked only by
        this trusted application-composition adapter.
        """
        if not callable(payload_builder) or not callable(orchestrator):
            raise TypeError("video_product_orchestrator_binding_invalid")
        if not self._registry.is_registered_driver_method(driver_id, payload_builder):
            raise ValueError("video_product_payload_builder_driver_mismatch")

        async def execute_product(
            common: Mapping[str, Any],
            parameters: Mapping[str, Any],
            request_context: Any,
        ) -> Any:
            product_request = payload_builder(common, parameters)
            result = orchestrator(product_request, request_context)
            if not inspect.isawaitable(result):
                raise TypeError("video_product_orchestrator_must_be_async")
            return await result

        self.register_product_executor(driver_id, execute_product)

    def seal(self) -> None:
        """Make the Driver allowlist immutable for the running application lifetime."""
        with self._registration_lock:
            self._sealed = True
