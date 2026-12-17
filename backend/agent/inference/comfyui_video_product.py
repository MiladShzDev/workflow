"""Managed ComfyUI family Product lifecycle, entered through its registered Driver."""
from __future__ import annotations

import asyncio
import time
from dataclasses import replace
from typing import Any

from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetError,
)
from agent.inference.comfyui_video_api import (
    COMFYUI_VIDEO_DRIVER_ID,
    ComfyUIVideoApiError,
    build_comfyui_video_request,
)
from agent.inference.runtime_inference_adapters import RuntimeInferenceError
from agent.inference.video_generation_product_orchestration import (
    VideoGenerationProductDependencies,
    VideoGenerationProductError,
    VideoGenerationProductRequestContext,
)
from agent.inference.video_generation_product_service import (
    VideoGenerationClientDisconnected,
    VideoGenerationProgressReservationError,
)


async def execute_comfyui_product_generation(payload: Any, request: VideoGenerationProductRequestContext, *, dependencies: VideoGenerationProductDependencies):
    """Dispatch a catalogued ComfyUI video workflow through the sole Driver registry."""
    if any(
        not value.strip() or len(value) > 128
        for value in (
            payload.provider_id, payload.model_id,
            payload.request_id, payload.conversation_id, payload.mode,
        )
    ) or not payload.prompt.strip():
        raise VideoGenerationProductError(
            422, "INVALID_VIDEO_GENERATION_REQUEST",
            "The ComfyUI video generation request is invalid.",
        )
    if (
        len(payload.parameters) > 128
        or any(
            not key.strip() or len(key) > 128
            or (isinstance(value, str) and len(value) > 4096)
            for key, value in payload.parameters.items()
        )
        or sum(len(key) + len(str(value)) for key, value in payload.parameters.items()) > 64 * 1024
    ):
        raise VideoGenerationProductError(
            422, "COMFYUI_VIDEO_PARAMETERS_INVALID",
            "The workflow parameter set exceeds the supported bound.",
        )

    storage = dependencies.storage()
    provider = next((
        item for item in dependencies.store(storage).list()
        if item["provider_id"] == payload.provider_id
        and item["model_id"] == payload.model_id
        and item["enabled"] is True
        and item.get("driver_id") == COMFYUI_VIDEO_DRIVER_ID
    ), None)
    if provider is None:
        raise VideoGenerationProductError(
            409, "COMFYUI_VIDEO_PROVIDER_NOT_ENABLED",
            "Select an enabled ComfyUI video Provider for this exact model.",
        )

    model = next((
        item for item in await dependencies.comfyui_inventory_models()
        if isinstance(item, dict) and item.get("model_id") == payload.model_id
    ), None)
    if not isinstance(model, dict):
        raise VideoGenerationProductError(
            409, "VIDEO_MODEL_UNAVAILABLE",
            "The selected model is not present in the managed model inventory.",
        )

    driver_registry = request.execution_registry
    descriptor = driver_registry.descriptor(COMFYUI_VIDEO_DRIVER_ID)
    if descriptor is None:
        raise VideoGenerationProductError(
            409, "VIDEO_DRIVER_NOT_REGISTERED",
            "The universal ComfyUI video Driver is not registered.",
        )
    factory = dependencies.comfyui_request_factory
    if not callable(factory):
        raise VideoGenerationProductError(
            409, "COMFYUI_VIDEO_REQUEST_FACTORY_UNAVAILABLE",
            "The trusted ComfyUI model/Runtime resolver is not configured.",
        )

    progress_records = request.progress_records
    product_service = dependencies.product_service(request)
    now = time.monotonic()
    try:
        product_service.reserve_progress_record(
            progress_records,
            request_id=payload.request_id,
            conversation_id=payload.conversation_id,
            now=now,
        )
    except VideoGenerationProgressReservationError as exc:
        raise VideoGenerationProductError(exc.status_code, exc.code, exc.message) from exc
    progress_records[payload.request_id]["stage"] = "resolving_model_runtime"

    def report_progress(progress_percent: int, stage: str) -> None:
        record = progress_records.get(payload.request_id)
        if record is None or record.get("conversation_id") != payload.conversation_id:
            return
        record.update({
            "progress_percent": max(
                record["progress_percent"], min(98, progress_percent)
            ),
            "stage": stage,
            "updated_at": time.monotonic(),
        })

    task: asyncio.Task | None = None
    try:
        execution_request = await build_comfyui_video_request(
            factory,
            model_record=model,
            request_id=payload.request_id,
            mode=payload.mode,
            prompt=payload.prompt,
            parameters=payload.parameters,
            progress_callback=report_progress,
            expected_model_fingerprint=payload.expected_model_fingerprint,
            expected_runtime_fingerprint=payload.expected_runtime_fingerprint,
        )
        selected_driver = driver_registry.resolve(execution_request)
        if (
            getattr(selected_driver, "descriptor", None) is None
            or selected_driver.descriptor.driver_id != COMFYUI_VIDEO_DRIVER_ID
            or selected_driver.runtime_id != descriptor.runtime_id
        ):
            raise ComfyUIVideoApiError(
                "COMFYUI_VIDEO_DRIVER_RESOLUTION_MISMATCH"
            )
        task = asyncio.create_task(driver_registry.execute(execution_request))
        report_progress(5, "execution_started")
        execution_result = await dependencies.await_task(request, task)
        finalized = driver_registry.finalize_product_result(
            COMFYUI_VIDEO_DRIVER_ID,
            execution_request,
            execution_result,
            {},
        )
        report_progress(96, "registering_asset")
        diagnostics = dict(finalized.diagnostics)
        profile = dict(finalized.generation_profile)
        try:
            asset = await product_service.publish_transient_video(
                dependencies.video_assets(request),
                replace(finalized, fps=int(finalized.fps)),
                request_id=payload.request_id,
                conversation_id=payload.conversation_id,
                model_id=payload.model_id,
                runtime_id=descriptor.runtime_id,
                driver_id=COMFYUI_VIDEO_DRIVER_ID,
                is_disconnected=request.is_disconnected,
            )
        except VideoGenerationClientDisconnected as exc:
            raise VideoGenerationProductError(
                499, "VIDEO_GENERATION_CANCELLED",
                "ComfyUI video generation was cancelled.",
            ) from exc
    except RuntimeInferenceError as exc:
        code = exc.reason_code or exc.code
        progress_records[payload.request_id].update({
            "status": "failed", "stage": code, "updated_at": time.monotonic()
        })
        status = (
            429 if code in {"VIDEO_QUEUE_FULL", "VIDEO_QUEUE_TIMEOUT"}
            else 503 if exc.code == "RESOURCE_EXHAUSTED"
            else 409 if code.startswith(("VIDEO_RUNTIME_", "COMFYUI_"))
            else 500
        )
        raise VideoGenerationProductError(
            status, code,
            "The catalogued ComfyUI video Driver could not complete the request.",
        ) from exc
    except (ComfyUIVideoApiError, ChatVideoAssetError) as exc:
        code = getattr(exc, "code", str(exc).upper())
        progress_records[payload.request_id].update({
            "status": "failed", "stage": code, "updated_at": time.monotonic()
        })
        raise VideoGenerationProductError(
            409 if isinstance(exc, ComfyUIVideoApiError) else 413,
            code,
            "The ComfyUI video request or generated Chat asset was rejected.",
        ) from exc
    except asyncio.CancelledError:
        progress_records[payload.request_id].update({
            "status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()
        })
        if task is not None:
            await dependencies.cancel_task(task)
        raise
    except VideoGenerationProductError as exc:
        progress_records[payload.request_id].update({
            "status": "cancelled" if exc.status_code == 499 else "failed",
            "stage": "cancelled" if exc.status_code == 499 else "request_rejected",
            "updated_at": time.monotonic(),
        })
        raise
    except Exception:
        progress_records[payload.request_id].update({
            "status": "failed", "stage": "internal_error", "updated_at": time.monotonic()
        })
        raise

    progress_records[payload.request_id].update({
        "progress_percent": 100, "stage": "completed",
        "status": "completed", "updated_at": time.monotonic(),
    })
    return {
        "status": "completed",
        "asset": asset,
        "saved": False,
        "provider_id": payload.provider_id,
        "model_id": payload.model_id,
        "generation_profile": profile,
        "diagnostics": diagnostics,
        "generation_enabled": True,
    }
