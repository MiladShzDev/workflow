"""CogVideoX family Product lifecycle, entered through its registered Driver."""
from __future__ import annotations

import asyncio
import time
from dataclasses import replace
from typing import Any

from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetError,
)
from agent.inference.cogvideox_video_driver import (
    COGVIDEOX_DRIVER_ID,
    COGVIDEOX_MODE,
    COGVIDEOX_RUNTIME_ID,
)
from agent.inference.runtime_inference_adapters import RuntimeInferenceError
from agent.inference.video_generation_execution_contract import (
    VideoGenerationRequestBuildContext,
    VideoRuntimeIdentity,
)
from agent.inference.video_generation_product_orchestration import (
    VideoGenerationProductDependencies,
    VideoGenerationProductError,
    VideoGenerationProductRequestContext,
    _publish_product_video,
    _reserve_product_progress,
)
from agent.inference.video_generation_product_service import (
    VideoGenerationClientDisconnected,
)


async def execute_cogvideox_product_generation(payload: Any, request: VideoGenerationProductRequestContext, *, dependencies: VideoGenerationProductDependencies):
    """Execute only the manifest-resolved CogVideoX prompt-to-video contract."""
    if any(
        not value.strip() or len(value) > 128
        for value in (
            payload.provider_id, payload.model_id,
            payload.request_id, payload.conversation_id,
        )
    ):
        raise VideoGenerationProductError(
            422, "INVALID_VIDEO_GENERATION_REQUEST",
            "The video generation request is invalid.",
        )
    if not payload.prompt.strip():
        raise VideoGenerationProductError(422, "INVALID_VIDEO_GENERATION_PROMPT", "The prompt is empty or invalid.")
    if (payload.num_frames - 1) % 4:
        raise VideoGenerationProductError(
            422, "INVALID_COGVIDEOX_FRAME_COUNT",
            "CogVideoX frame count must be 9..49 and satisfy (frames - 1) % 4 == 0.",
        )

    storage = dependencies.storage()
    provider = next((
        item for item in dependencies.store(storage).list()
        if item["provider_id"] == payload.provider_id
        and item["model_id"] == payload.model_id
        and item["enabled"] is True
    ), None)
    if provider is None:
        raise VideoGenerationProductError(
            409, "VIDEO_PROVIDER_NOT_ENABLED",
            "Select an enabled exact CogVideoX Provider in Chat.",
        )

    model = next((
        item for item in await dependencies.inventory_models()
        if item.get("model_id") == payload.model_id
    ), None)
    if not isinstance(model, dict):
        raise VideoGenerationProductError(
            409, "VIDEO_MODEL_UNAVAILABLE",
            "The selected local model package is not in the managed inventory.",
        )
    driver_registry = request.execution_registry
    descriptor = driver_registry.descriptor(COGVIDEOX_DRIVER_ID)
    if descriptor is None:
        raise VideoGenerationProductError(
            409, "VIDEO_DRIVER_NOT_REGISTERED",
            "The CogVideoX Driver is not registered in this application build.",
        )
    try:
        model_resolution = await driver_registry.resolve_product_model(
            COGVIDEOX_DRIVER_ID, model
        )
    except (OSError, RuntimeError, ValueError) as exc:
        code = (
            getattr(exc, "reason_code", None)
            or getattr(exc, "code", "COGVIDEOX_MODEL_PACKAGE_UNAVAILABLE")
        )
        raise VideoGenerationProductError(
            409, code,
            "The exact pinned CogVideoX T2V package is not verified.",
        ) from exc
    if not model_resolution.ready:
        raise VideoGenerationProductError(
            409,
            model_resolution.reason_code or "COGVIDEOX_MODEL_PACKAGE_NOT_READY",
            "The exact pinned CogVideoX T2V package is not ready for execution.",
        )
    try:
        runtime_resolution = await driver_registry.resolve_product_runtime(
            COGVIDEOX_DRIVER_ID, model_resolution
        )
    except (RuntimeError, TypeError, ValueError) as exc:
        code = (
            getattr(exc, "reason_code", None)
            or getattr(exc, "code", None)
            or "VIDEO_RUNTIME_RESOLUTION_FAILED"
        )
        raise VideoGenerationProductError(
            409, code,
            "The CogVideoX Runtime readiness contract could not be resolved.",
        ) from exc
    if not getattr(runtime_resolution, "ready", False):
        reason = getattr(runtime_resolution, "reason_code", None) or "VIDEO_RUNTIME_NOT_QUALIFIED"
        raise VideoGenerationProductError(
            409, reason,
            "The exact CogVideoX model, Driver, signed Runtime, Linux CUDA host "
            "and probe evidence are not qualified.",
        )
    runtime_identity = getattr(runtime_resolution, "runtime", None)
    if (
        not isinstance(runtime_identity, VideoRuntimeIdentity)
        or runtime_identity.runtime_id != COGVIDEOX_RUNTIME_ID
    ):
        raise VideoGenerationProductError(
            409, "VIDEO_RUNTIME_IDENTITY_UNAVAILABLE",
            "The qualified Diffusers Runtime identity is unavailable.",
        )
    if (
        model_resolution.manifest_fingerprint != payload.expected_model_fingerprint
        or runtime_identity.candidate_fingerprint != payload.expected_runtime_fingerprint
    ):
        raise VideoGenerationProductError(
            409, "VIDEO_CAPABILITY_CHANGED",
            "The exact CogVideoX package or signed Runtime changed after Chat preflight. Review readiness again.",
        )

    progress_records = request.progress_records
    now = time.monotonic()
    _reserve_product_progress(
        request, dependencies,
        request_id=payload.request_id,
        conversation_id=payload.conversation_id,
        now=now,
    )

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

    profile = {
        "schema_version": 1,
        "architecture": "cogvideox_t2v",
        "task": "video_generation",
        "mode": COGVIDEOX_MODE,
        "num_inference_steps": payload.num_inference_steps,
        "guidance_scale": payload.guidance_scale,
        "seed": payload.seed,
    }
    task = asyncio.create_task(dependencies.product_service(request).execute_generation(
        driver_registry,
        COGVIDEOX_DRIVER_ID,
        VideoGenerationRequestBuildContext(
            request_id=payload.request_id,
            prompt=payload.prompt,
            model=model_resolution.model,
            artifacts=model_resolution.execution_artifacts(),
            parameters={
                "num_frames": payload.num_frames,
                "num_inference_steps": payload.num_inference_steps,
                "guidance_scale": payload.guidance_scale,
                "fps": payload.fps,
                "seed": payload.seed,
            },
            timeout_seconds=6 * 60 * 60,
            runtime_identity=runtime_identity,
            progress_callback=report_progress,
        ),
        profile,
    ))
    try:
        report_progress(5, "execution_started")
        execution = await dependencies.await_task(request, task)
        finalized = execution.product_result
        profile = dict(finalized.generation_profile)
        diagnostics = dict(finalized.diagnostics)
        output_fps = int(finalized.fps)
        report_progress(96, "registering_asset")
        asset = await _publish_product_video(
            request, dependencies, replace(finalized, fps=output_fps),
            request_id=payload.request_id,
            conversation_id=payload.conversation_id,
            model_id=payload.model_id,
            runtime_id=runtime_identity.runtime_id,
            driver_id=COGVIDEOX_DRIVER_ID,
        )
    except RuntimeInferenceError as exc:
        code = exc.reason_code
        progress_records[payload.request_id].update({
            "status": "failed", "stage": code, "updated_at": time.monotonic()
        })
        status = (
            429 if code in {"VIDEO_QUEUE_FULL", "VIDEO_QUEUE_TIMEOUT"}
            else 503 if exc.code == "RESOURCE_EXHAUSTED"
            else 409 if code.startswith("VIDEO_RUNTIME_") or code in {
                "VIDEO_RUNTIME_NOT_ACTIVE", "VIDEO_RUNTIME_IDENTITY_CHANGED",
                "VIDEO_RUNTIME_PATH_INVALID", "COGVIDEOX_RUNTIME_NOT_ACTIVE",
                "COGVIDEOX_RUNTIME_IDENTITY_CHANGED",
            }
            else 500
        )
        raise VideoGenerationProductError(
            status, code,
            "The qualified CogVideoX Driver could not complete this generation request.",
        ) from exc
    except ChatVideoAssetError as exc:
        progress_records[payload.request_id].update({
            "status": "failed", "stage": "asset_registration_failed",
            "updated_at": time.monotonic(),
        })
        raise VideoGenerationProductError(
            413, str(exc).upper(),
            "The generated video could not be retained in Chat.",
        ) from exc
    except VideoGenerationClientDisconnected as exc:
        progress_records[payload.request_id].update({
            "status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()
        })
        raise VideoGenerationProductError(
            499, "VIDEO_GENERATION_CANCELLED", "Video generation was cancelled.",
        ) from exc
    except asyncio.CancelledError:
        progress_records[payload.request_id].update({
            "status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()
        })
        await dependencies.cancel_task(task)
        raise
    except VideoGenerationProductError as exc:
        if exc.status_code == 499:
            progress_records[payload.request_id].update({
                "status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()
            })
        else:
            progress_records[payload.request_id].update({
                "status": "failed", "stage": "request_rejected", "updated_at": time.monotonic()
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
