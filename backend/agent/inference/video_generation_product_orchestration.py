"""Product-owned Wan and CogVideoX generation orchestration.

The API supplies HTTP-facing adapters; registered Product dispatch binds these
entrypoints directly rather than re-entering FastAPI route handlers.
"""
from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from typing import Any

from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetError,
    ChatVideoAssetManager,
)
from agent.inference.cogvideox_video_driver import (
    COGVIDEOX_DRIVER_ID,
    COGVIDEOX_MODE,
    COGVIDEOX_RUNTIME_ID,
)
from agent.inference.comfyui_video_api import (
    COMFYUI_VIDEO_DRIVER_ID,
    ComfyUIVideoApiError,
    build_comfyui_video_request,
)
from agent.inference.managed_storage import ManagedInferenceStorage
from agent.inference.runtime_inference_adapters import RuntimeInferenceError
from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
    VideoGenerationProductResult,
    VideoGenerationRequestBuildContext,
    VideoRuntimeIdentity,
)
from agent.inference.video_generation_product_service import (
    VideoGenerationClientDisconnected,
    VideoGenerationProductService,
    VideoGenerationProgressReservationError,
)
from agent.inference.video_generation_profile import (
    VideoGenerationProfileError,
    resolve_video_generation_profile,
)
from agent.inference.video_generation_providers import VideoGenerationProviderStore
from agent.inference.video_transcoder import VideoTranscodeError, transcode_video_output
from agent.inference.wan_video_driver import (
    WAN_DRIVER_ID,
    WAN_RUNTIME_ID,
    WanStableDiffusionCppVideoDriver,
)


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
) -> dict[str, Any]:
    """Delegate transient asset publication to the application Product service."""
    return await dependencies.product_service(request_context).publish_transient_video(
        dependencies.video_assets(request_context),
        product_result,
        request_id=request_id,
        conversation_id=conversation_id,
        model_id=model_id,
        is_disconnected=request_context.is_disconnected,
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
    progress_records[payload.request_id].update({"progress_percent": 100, "stage": "completed", "status": "completed", "updated_at": time.monotonic()})
    return {
        "status": "completed", "asset": asset, "saved": False,
        "provider_id": payload.provider_id, "model_id": payload.model_id,
        "generation_profile": profile,
        "diagnostics": result["diagnostics"],
        "generation_enabled": True, "model_loaded": False,
    }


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
