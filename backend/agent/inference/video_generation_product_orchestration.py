"""Product-owned Wan and CogVideoX generation orchestration.

The API supplies HTTP-facing adapters; registered Product dispatch binds these
entrypoints directly rather than re-entering FastAPI route handlers.
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetManager,
)
from agent.inference.managed_storage import ManagedInferenceStorage
from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
    VideoGenerationProductResult,
)
from agent.inference.video_generation_product_service import (
    VideoGenerationProductService,
    VideoGenerationProgressReservationError,
)
from agent.inference.video_generation_providers import VideoGenerationProviderStore


class VideoGenerationProductError(RuntimeError):
    """Transport-neutral failure raised by managed Product orchestration."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        if (
            type(status_code) is not int or not 400 <= status_code <= 599
            or not isinstance(code, str) or not code.strip()
            or not isinstance(message, str) or not message.strip()
        ):
            raise ValueError("video_product_error_invalid")
        super().__init__(code)
        self.status_code = status_code
        self.code = code
        self.message = message


@dataclass(frozen=True, slots=True)
class VideoGenerationProductRequestContext:
    """Transport-neutral request capabilities supplied by the API adapter."""

    execution_registry: VideoGenerationExecutionRegistry
    progress_records: dict[str, dict[str, Any]]
    is_disconnected: Callable[[], Awaitable[bool]]
    product_dependencies: VideoGenerationProductDependencies

    def __post_init__(self) -> None:
        if (
            not isinstance(self.execution_registry, VideoGenerationExecutionRegistry)
            or not isinstance(self.progress_records, dict)
            or not callable(self.is_disconnected)
            or not isinstance(
                self.product_dependencies, VideoGenerationProductDependencies,
            )
        ):
            raise TypeError("video_product_request_context_invalid")


@dataclass(frozen=True, slots=True)
class VideoGenerationProductDependencies:
    """Explicit infrastructure adapters consumed by Product orchestration."""

    storage: Callable[[], ManagedInferenceStorage]
    store: Callable[[ManagedInferenceStorage], VideoGenerationProviderStore]
    inventory_models: Callable[[], Awaitable[list[dict[str, Any]]]]
    video_assets: Callable[[VideoGenerationProductRequestContext], ChatVideoAssetManager]
    product_service: Callable[[VideoGenerationProductRequestContext], VideoGenerationProductService]
    await_task: Callable[..., Awaitable[Any]]
    cancel_task: Callable[[asyncio.Task[Any]], Awaitable[None]]
    # Only composed when a Managed ComfyUI release is configured.
    comfyui_inventory_models: Callable[[], Awaitable[list[dict[str, Any]]]] | None = None
    comfyui_request_factory: Callable[..., Any] | None = None

    def __post_init__(self) -> None:
        adapters = (
            self.storage,
            self.store,
            self.inventory_models,
            self.video_assets,
            self.product_service,
            self.await_task,
            self.cancel_task,
        )
        if not all(callable(adapter) for adapter in adapters):
            raise TypeError("video_product_dependencies_invalid")


def _reserve_product_progress(
    request_context: VideoGenerationProductRequestContext,
    dependencies: VideoGenerationProductDependencies,
    *,
    request_id: str,
    conversation_id: str,
    now: float,
) -> None:
    """Delegate bounded progress admission to the application Product service."""
    try:
        dependencies.product_service(request_context).reserve_progress_record(
            request_context.progress_records,
            request_id=request_id,
            conversation_id=conversation_id,
            now=now,
        )
    except VideoGenerationProgressReservationError as exc:
        raise VideoGenerationProductError(
            exc.status_code, exc.code, exc.message,
        ) from exc


async def _publish_product_video(
    request_context: VideoGenerationProductRequestContext,
    dependencies: VideoGenerationProductDependencies,
    product_result: VideoGenerationProductResult,
    *,
    request_id: str,
    conversation_id: str,
    model_id: str,
    runtime_id: str,
    driver_id: str,
) -> dict[str, Any]:
    """Delegate transient asset publication to the application Product service."""
    return await dependencies.product_service(request_context).publish_transient_video(
        dependencies.video_assets(request_context),
        product_result,
        request_id=request_id,
        conversation_id=conversation_id,
        model_id=model_id,
        runtime_id=runtime_id,
        driver_id=driver_id,
        is_disconnected=request_context.is_disconnected,
    )
