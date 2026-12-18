"""Wan family Product lifecycle, entered through its registered Driver."""
from __future__ import annotations

import asyncio
import time
from dataclasses import replace
from typing import Any

from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetError,
)
from agent.inference.runtime_inference_adapters import RuntimeInferenceError
from agent.inference.video_generation_execution_contract import (
    VideoGenerationRequestBuildContext,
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
from agent.inference.video_generation_profile import (
    VideoGenerationProfileError,
    resolve_video_generation_profile,
)
from agent.inference.video_transcoder import VideoTranscodeError, transcode_video_output
from agent.inference.wan_video_driver import (
    WAN_DRIVER_ID,
    WAN_RUNTIME_ID,
    WanStableDiffusionCppVideoDriver,
)


async def execute_wan_product_generation(payload: Any, request: VideoGenerationProductRequestContext, *, dependencies: VideoGenerationProductDependencies):
    if any(
        not value.strip() or len(value) > 128
        for value in (payload.provider_id, payload.model_id, payload.request_id, payload.conversation_id)
    ):
        raise VideoGenerationProductError(422, "INVALID_VIDEO_GENERATION_REQUEST", "The video generation request is invalid.")
    if not payload.prompt.strip() or len(payload.prompt) > WanStableDiffusionCppVideoDriver.MAX_PROMPT_CHARS:
        raise VideoGenerationProductError(422, "INVALID_VIDEO_GENERATION_PROMPT", "The prompt is empty or too long.")
    if (
        (payload.expected_model_fingerprint is None)
        != (payload.expected_runtime_fingerprint is None)
    ):
        raise VideoGenerationProductError(
            422, "VIDEO_PREFLIGHT_FINGERPRINTS_REQUIRED",
            "Both model and Runtime fingerprints must be supplied together.",
        )
    if (
        (payload.output_container == "avi" and payload.output_codec != "mjpeg")
        or (payload.output_container == "mp4" and payload.output_codec == "mjpeg")
    ):
        raise VideoGenerationProductError(
            422, "VIDEO_OUTPUT_FORMAT_CODEC_MISMATCH",
            "AVI supports MJPEG only; MP4 supports H.264 or H.265 Main10.",
        )
    try:
        profile = resolve_video_generation_profile(
            profile_version=payload.profile_version,
            resolution_preset=payload.resolution_preset,
            aspect_ratio=payload.aspect_ratio,
            duration_frames=payload.duration_frames,
            fps=payload.fps,
            detail_preset=payload.detail_preset,
            cfg_scale=payload.cfg_scale,
            seed=payload.seed,
            negative_prompt=payload.negative_prompt,
        )
    except VideoGenerationProfileError as exc:
        raise VideoGenerationProductError(
            422,
            "INVALID_VIDEO_GENERATION_PROFILE",
            "The video generation profile is invalid or unsupported.",
        ) from exc
    profile["resource_profile"] = payload.resource_profile
    if not profile["supported"]:
        raise VideoGenerationProductError(
            422,
            "VIDEO_PROFILE_REQUIRES_UNAVAILABLE_POSTPROCESSING",
            "The selected output resolution requires a resize/upscale stage that is not available in this Runtime.",
        )
    provider = next((
        item for item in dependencies.store(dependencies.storage()).list()
        if item["provider_id"] == payload.provider_id
        and item["model_id"] == payload.model_id
        and item["enabled"] is True
    ), None)
    if provider is None:
        raise VideoGenerationProductError(409, "VIDEO_PROVIDER_NOT_ENABLED", "Select an enabled exact Video Provider in Chat.")
    model = next((
        item for item in await dependencies.inventory_models()
        if item.get("model_id") == payload.model_id
    ), None)
    if not isinstance(model, dict):
        raise VideoGenerationProductError(409, "VIDEO_MODEL_UNAVAILABLE", "The selected local video model is not in the managed inventory.")

    driver_registry = request.execution_registry
    driver_descriptor = driver_registry.descriptor(WAN_DRIVER_ID)
    if driver_descriptor is None:
        raise VideoGenerationProductError(
            409, "VIDEO_DRIVER_NOT_REGISTERED",
            "The Wan video Driver is not registered in this application build.",
        )
    try:
        model_resolution = await driver_registry.resolve_product_model(
            WAN_DRIVER_ID, model
        )
    except (OSError, RuntimeError, ValueError) as exc:
        code = (
            getattr(exc, "reason_code", None)
            or getattr(exc, "code", "WAN_MODEL_PACKAGE_UNAVAILABLE")
        )
        raise VideoGenerationProductError(
            409, code,
            "The selected Wan model package or its exact VAE/UMT5 sidecars are not verified.",
        ) from exc
    if not model_resolution.ready:
        raise VideoGenerationProductError(
            409,
            model_resolution.reason_code or "WAN_MODEL_PACKAGE_NOT_READY",
            "The selected Wan model package and required components are not ready for execution.",
        )
    try:
        runtime_resolution = await driver_registry.resolve_product_runtime(
            WAN_DRIVER_ID, model_resolution
        )
    except (RuntimeError, TypeError, ValueError) as exc:
        code = (
            getattr(exc, "reason_code", None)
            or getattr(exc, "code", None)
            or "VIDEO_RUNTIME_RESOLUTION_FAILED"
        )
        raise VideoGenerationProductError(
            409, code,
            "The Wan Runtime readiness contract could not be resolved.",
        ) from exc
    if not getattr(runtime_resolution, "ready", False):
        reason = getattr(runtime_resolution, "reason_code", None) or "VIDEO_RUNTIME_NOT_QUALIFIED"
        raise VideoGenerationProductError(
            409, reason,
            "The exact Wan model, Driver, Runtime, host and CPU capability set is not qualified.",
        )
    runtime_identity = getattr(runtime_resolution, "runtime", None)
    if runtime_identity is None or runtime_identity.runtime_id != WAN_RUNTIME_ID:
        raise VideoGenerationProductError(
            409, "VIDEO_RUNTIME_IDENTITY_UNAVAILABLE",
            "The qualified Wan Runtime identity is unavailable.",
        )
    if (
        payload.expected_model_fingerprint is not None
        and (
            model_resolution.manifest_fingerprint != payload.expected_model_fingerprint
            or runtime_identity.candidate_fingerprint
            != payload.expected_runtime_fingerprint
        )
    ):
        raise VideoGenerationProductError(
            409, "VIDEO_CAPABILITY_CHANGED",
            "The exact Wan package or signed Runtime changed after Chat preflight. Review readiness again.",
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
        previous = record["progress_percent"]
        record.update({
            "progress_percent": max(previous, min(98, progress_percent)),
            "stage": stage,
            "updated_at": time.monotonic(),
        })

    task = asyncio.create_task(dependencies.product_service(request).execute_generation(
        driver_registry,
        WAN_DRIVER_ID,
        VideoGenerationRequestBuildContext(
            request_id=payload.request_id,
            prompt=payload.prompt,
            model=model_resolution.model,
            artifacts=model_resolution.execution_artifacts(),
            parameters={
                "width": profile["native_width"],
                "height": profile["native_height"],
                "num_frames": profile["frame_count"],
                "steps": profile["steps"],
                "cfg_scale": profile["cfg_scale"],
                "fps": profile["fps"],
                "seed": profile["seed"],
                "negative_prompt": profile["negative_prompt"],
                "resource_profile": payload.resource_profile,
            },
            timeout_seconds=6 * 60 * 60,
            runtime_identity=runtime_identity,
            progress_callback=report_progress,
        ),
        profile,
    ))
    transcoding_task: asyncio.Task | None = None
    try:
        execution = await dependencies.await_task(request, task)
        finalized = execution.product_result
        profile = dict(finalized.generation_profile)
        result = {
            "bytes": finalized.data,
            "media_type": finalized.media_type,
            "duration_seconds": finalized.duration_seconds,
            "width": finalized.width,
            "height": finalized.height,
            "fps": finalized.fps,
            "frame_count": finalized.frame_count,
            "diagnostics": dict(finalized.diagnostics),
        }
        report_progress(96, "output_transcoding")
        transcoding_task = asyncio.create_task(transcode_video_output(
            result["bytes"],
            source_media_type=result["media_type"],
            output_container=payload.output_container,
            output_codec=payload.output_codec,
            expected_width=profile["native_width"],
            expected_height=profile["native_height"],
            expected_frame_count=profile["frame_count"],
            expected_fps=profile["fps"],
            cpu_threads=result["diagnostics"]["effective_settings"].get("cpu_threads", 1),
        ))
        converted = await dependencies.await_task(
            request, transcoding_task, poll_interval_seconds=0.25,
        )
        diagnostics = dict(result["diagnostics"])
        diagnostics["source_output_inspection"] = diagnostics.get("output_inspection")
        diagnostics["post_processing"] = converted["post_processing"]
        diagnostics["output_inspection"] = converted["inspection"]
        effective_settings = dict(diagnostics["effective_settings"])
        effective_settings["output_container"] = payload.output_container
        effective_settings["output_codec"] = payload.output_codec
        diagnostics["effective_settings"] = effective_settings
        result.update({
            "bytes": converted["bytes"],
            "media_type": converted["media_type"],
            "extension": converted["extension"],
            "diagnostics": diagnostics,
        })
        report_progress(98, "registering_asset")
    except RuntimeInferenceError as exc:
        code = exc.reason_code
        progress_records[payload.request_id].update({
            "status": "failed", "stage": code, "updated_at": time.monotonic()
        })
        status = (
            429 if code in {"VIDEO_QUEUE_FULL", "VIDEO_QUEUE_TIMEOUT"}
            else 503 if (
                exc.code == "RESOURCE_EXHAUSTED"
                or code in {"RUNTIME_REGISTRY_UNAVAILABLE", "VIDEO_RUNTIME_UNAVAILABLE"}
            )
            else 409 if (
                code.startswith("VIDEO_RUNTIME_")
                or code in {
                    "DUPLICATE_VIDEO_REQUEST", "VIDEO_THERMAL_PRESSURE",
                    "VIDEO_STAGE_PLAN_UNAVAILABLE", "VIDEO_RUNTIME_NOT_ACTIVE",
                    "VIDEO_RUNTIME_IDENTITY_CHANGED", "VIDEO_RUNTIME_PATH_INVALID",
                }
            )
            else 500
        )
        raise VideoGenerationProductError(
            status, code,
            "The qualified Wan Driver could not complete this generation request.",
        ) from exc
    except VideoTranscodeError as exc:
        progress_records[payload.request_id].update({"status": "failed", "stage": exc.code, "updated_at": time.monotonic()})
        raise VideoGenerationProductError(500, exc.code, "The requested video format could not be produced and verified.") from exc
    except asyncio.CancelledError:
        progress_records[payload.request_id].update({"status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()})
        if transcoding_task is not None:
            await dependencies.cancel_task(transcoding_task)
        await dependencies.cancel_task(task)
        raise
    except VideoGenerationProductError as exc:
        if exc.status_code == 499:
            progress_records[payload.request_id].update({"status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()})
        else:
            progress_records[payload.request_id].update({"status": "failed", "stage": "request_rejected", "updated_at": time.monotonic()})
        raise
    except Exception:
        progress_records[payload.request_id].update({"status": "failed", "stage": "internal_error", "updated_at": time.monotonic()})
        raise
    try:
        asset = await _publish_product_video(
            request, dependencies,
            replace(
                finalized,
                data=result["bytes"],
                media_type=result["media_type"],
                diagnostics=result["diagnostics"],
            ),
            request_id=payload.request_id,
            conversation_id=payload.conversation_id,
            model_id=payload.model_id,
            runtime_id=runtime_identity.runtime_id,
            driver_id=WAN_DRIVER_ID,
        )
    except VideoGenerationClientDisconnected as exc:
        progress_records[payload.request_id].update({"status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()})
        raise VideoGenerationProductError(499, "VIDEO_GENERATION_CANCELLED", "Video generation was cancelled.") from exc
    except asyncio.CancelledError:
        progress_records[payload.request_id].update({"status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()})
        raise
    except ChatVideoAssetError as exc:
        progress_records[payload.request_id].update({"status": "failed", "stage": "asset_registration_failed", "updated_at": time.monotonic()})
        raise VideoGenerationProductError(413, str(exc).upper(), "The generated video could not be retained in Chat.") from exc
    except VideoGenerationProductError as exc:
        progress_records[payload.request_id].update({
            "status": "cancelled" if exc.status_code == 499 else "failed",
            "stage": "cancelled" if exc.status_code == 499 else "request_rejected",
            "updated_at": time.monotonic(),
        })
        raise
    except Exception:
        # An unrecognised publication failure must still release the bounded
        # progress slot and the Request ID; only terminal records are evictable.
        progress_records[payload.request_id].update({"status": "failed", "stage": "internal_error", "updated_at": time.monotonic()})
        raise
    progress_records[payload.request_id].update({"progress_percent": 100, "stage": "completed", "status": "completed", "updated_at": time.monotonic()})
    return {
        "status": "completed", "asset": asset, "saved": False,
        "provider_id": payload.provider_id, "model_id": payload.model_id,
        "generation_profile": profile,
        "diagnostics": result["diagnostics"],
        "generation_enabled": True, "model_loaded": False,
    }
