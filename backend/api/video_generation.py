"""Local-only Video Provider registration and Chat generation API."""
from __future__ import annotations

import asyncio
import inspect
import logging
import os
import time
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
)

from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetError,
    ChatVideoAssetManager,
)
from agent.inference.cogvideox_video_driver import (
    COGVIDEOX_DRIVER_ID,
    COGVIDEOX_HOST_TARGET,
    COGVIDEOX_MODE,
    COGVIDEOX_PARAMETER_DEFAULTS,
    COGVIDEOX_PARAMETER_SCHEMA,
    COGVIDEOX_PLATFORM_TARGET,
    COGVIDEOX_RUNTIME_ID,
    CogVideoXDiffusersVideoDriver,
)
from agent.inference.cogvideox_video_model import (
    CogVideoXModelPackageError,
    resolve_cogvideox_video_model,
)
from agent.inference.comfyui_video_api import (
    COMFYUI_VIDEO_DRIVER_ID,
    ComfyUIVideoApiError,
    build_comfyui_video_request,
)
from agent.inference.hugging_face_download_tasks import (
    HuggingFaceDownloadTaskManager,
)
from agent.inference.managed_storage import (
    ManagedInferenceStorage,
    ManagedInferenceStorageError,
)
from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistry,
    ManagedRuntimeRegistryError,
)
from agent.inference.system_profiler import SystemProfiler
from agent.inference.video_component_sources import (
    VideoComponentSourceError,
    resolve_component_sources,
)
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoExecutionResult,
    VideoGenerationExecutionRegistry,
    VideoRuntimeIdentity,
)
from agent.inference.video_generation_profile import (
    PROFILE_SCHEMA_VERSION,
    VideoGenerationProfileError,
    resolve_video_generation_profile,
)
from agent.inference.video_generation_providers import (
    COMPONENT_DIRECTORY,
    VideoGenerationProviderError,
    VideoGenerationProviderStore,
)
from agent.inference.video_generation_scheduler import VideoGenerationScheduler
from agent.inference.video_transcoder import VideoTranscodeError, transcode_video_output
from agent.inference.wan_video_driver import (
    WAN_DRIVER_ID,
    WAN_HOST_TARGET,
    WAN_MODE,
    WAN_PLATFORM_TARGET,
    WAN_RUNTIME_ID,
    WanStableDiffusionCppVideoDriver,
    find_verified_wan_component,
    has_exact_wan_component_source,
    record_wan_component_provenance,
    resolve_wan_video_model,
)
from api.local_client_auth import require_local_desktop_client

logger = logging.getLogger(__name__)

# Compatibility alias for callers using the pre-migration Runtime constant.
RUNTIME_ID = WAN_RUNTIME_ID

router = APIRouter(
    prefix="/api/v1/video-generation",
    tags=["video-generation"],
    dependencies=[Depends(require_local_desktop_client)],
)


class AddVideoProviderPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    model_id: StrictStr = Field(min_length=1, max_length=512)
    driver_id: StrictStr | None = Field(default=None, min_length=1, max_length=128)


class DownloadComponentsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    consent: StrictBool


class EnableVideoProviderPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    enabled: StrictBool


class GenerateVideoPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    provider_id: StrictStr = Field(min_length=1, max_length=128)
    model_id: StrictStr = Field(min_length=1, max_length=512)
    prompt: StrictStr = Field(min_length=1, max_length=WanStableDiffusionCppVideoDriver.MAX_PROMPT_CHARS)
    request_id: StrictStr = Field(min_length=1, max_length=128)
    conversation_id: StrictStr = Field(min_length=1, max_length=128)
    profile_version: StrictInt = PROFILE_SCHEMA_VERSION
    resolution_preset: StrictStr = "480p"
    aspect_ratio: StrictStr = "9:16"
    duration_frames: StrictInt = Field(default=33, ge=5, le=121)
    fps: StrictInt = Field(default=16, ge=1, le=24)
    detail_preset: StrictStr = "standard"
    cfg_scale: float = Field(default=6.0, ge=1.0, le=10.0, allow_inf_nan=False)
    seed: StrictInt = Field(default=42, ge=0, le=2**31 - 1)
    negative_prompt: StrictStr = Field(default="", max_length=1000)
    resource_profile: Literal["balanced", "performance", "quiet"] = "balanced"
    output_container: Literal["mp4", "avi"] = "mp4"
    output_codec: Literal["h264", "h265_main10", "mjpeg"] = "h264"


class GenerateComfyUIVideoPayload(BaseModel):
    """Typed prompt/parameter input; raw ComfyUI workflow JSON is never accepted."""

    model_config = ConfigDict(extra="forbid", strict=True)

    provider_id: StrictStr = Field(min_length=1, max_length=128)
    model_id: StrictStr = Field(min_length=1, max_length=512)
    mode: StrictStr = Field(min_length=1, max_length=128)
    prompt: StrictStr = Field(min_length=1, max_length=12_000)
    request_id: StrictStr = Field(min_length=1, max_length=128)
    conversation_id: StrictStr = Field(min_length=1, max_length=128)
    expected_model_fingerprint: StrictStr = Field(
        min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$"
    )
    expected_runtime_fingerprint: StrictStr = Field(
        min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$"
    )
    parameters: dict[
        StrictStr, StrictStr | StrictInt | StrictFloat | StrictBool | None
    ] = Field(default_factory=dict)


class GenerateCogVideoXPayload(BaseModel):
    """Strict prompt-only request profile for the CogVideoX T2V Driver."""

    model_config = ConfigDict(extra="forbid", strict=True)

    provider_id: StrictStr = Field(min_length=1, max_length=128)
    model_id: StrictStr = Field(min_length=1, max_length=512)
    prompt: StrictStr = Field(min_length=1, max_length=CogVideoXDiffusersVideoDriver.MAX_PROMPT_CHARS)
    request_id: StrictStr = Field(min_length=1, max_length=128)
    conversation_id: StrictStr = Field(min_length=1, max_length=128)
    expected_model_fingerprint: StrictStr = Field(
        min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$"
    )
    expected_runtime_fingerprint: StrictStr = Field(
        min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$"
    )
    num_frames: StrictInt = Field(default=COGVIDEOX_PARAMETER_DEFAULTS["num_frames"], ge=9, le=49)
    num_inference_steps: StrictInt = Field(default=COGVIDEOX_PARAMETER_DEFAULTS["num_inference_steps"], ge=1, le=50)
    guidance_scale: float = Field(default=COGVIDEOX_PARAMETER_DEFAULTS["guidance_scale"], ge=1.0, le=10.0, allow_inf_nan=False)
    fps: StrictInt = Field(default=COGVIDEOX_PARAMETER_DEFAULTS["fps"], ge=1, le=16)
    seed: StrictInt = Field(default=COGVIDEOX_PARAMETER_DEFAULTS["seed"], ge=0, le=2**31 - 1)


class VideoResolutionCapability(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    supported: bool
    requested_width: StrictInt
    requested_height: StrictInt
    native_width: StrictInt
    native_height: StrictInt
    native_short_edge: StrictInt
    native_aspect_ratio: StrictStr
    resolution_error_ratio: float
    pipeline: Literal["native_only", "requires_downscale", "requires_upscale"]
    reason: StrictStr | None


class VideoExecutionTopologyResponse(BaseModel):
    """Describe the actual process boundary of the admitted video driver."""

    model_config = ConfigDict(extra="forbid", strict=True)

    execution_mode: Literal["single_process_serial_cli"]
    independent_stage_processes_enabled: Literal[False]
    durable_stage_artifact_handoff_enabled: Literal[False]
    cancellation_scope: Literal["generation_process_group"]


class VideoGenerationCapabilitiesResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    profile_version: StrictInt
    resolution_presets: dict[StrictStr, dict[StrictStr, VideoResolutionCapability]]
    fps: dict[Literal["min", "max"], StrictInt]
    duration_frame_constraints: dict[StrictStr, StrictInt | StrictStr]
    detail_presets: dict[StrictStr, StrictInt]
    post_processing: dict[Literal["resize", "upscale"], StrictBool]
    output_formats: dict[StrictStr, list[StrictStr]]
    native_dimension_constraints: dict[Literal["min", "max", "alignment"], StrictInt]
    compute_backends: VideoComputeBackendsResponse
    execution_topology: VideoExecutionTopologyResponse
    resource_profiles: dict[StrictStr, dict[StrictStr, StrictStr | StrictInt | float]]


class VideoComputeBackendsResponse(BaseModel):
    """Report host capability separately from an installed, qualified execution route."""

    model_config = ConfigDict(extra="forbid", strict=True)

    registered_runtime_target: StrictStr
    runtime_active: StrictBool
    runtime_status: Literal["active", "inactive", "unavailable"]
    actual_device_selection: Literal["unverified"]
    cpu_route_enabled: StrictBool
    cpu_qualified: StrictBool
    cpu_reason_code: StrictStr
    metal_host_support: Literal["supported", "unsupported", "unknown"]
    metal_runtime_status: Literal["cpu_only", "not_active", "unavailable"]
    metal_route_enabled: StrictBool
    metal_qualified: StrictBool
    metal_reason_code: StrictStr
    ane_runtime_status: Literal["not_implemented"]
    ane_route_enabled: StrictBool
    ane_qualified: StrictBool
    ane_reason_code: StrictStr


class VideoGenerationProfileResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    schema_version: StrictInt
    resolution_preset: StrictStr
    aspect_ratio: StrictStr
    requested_short_edge: StrictInt
    requested_width: StrictInt
    requested_height: StrictInt
    native_width: StrictInt
    native_height: StrictInt
    native_short_edge: StrictInt
    native_aspect_ratio: StrictStr
    resolution_error_ratio: float
    final_width: StrictInt | None
    final_height: StrictInt | None
    pipeline: Literal["native_only", "requires_downscale", "requires_upscale"]
    post_processing: dict[Literal["resize_available", "upscale_available", "required"], StrictBool]
    duration_seconds: float
    fps: StrictInt
    frame_count: StrictInt
    detail_preset: StrictStr
    steps: StrictInt
    cfg_scale: float
    seed: StrictInt
    negative_prompt: StrictStr
    negative_prompt_source: Literal["user", "adapter_default"]
    resource_profile: Literal["balanced", "performance", "quiet"]
    supported: StrictBool
    unsupported_reason: StrictStr | None


class VideoOutputInspectionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    container: StrictStr | None = None
    inspection_level: Literal["decoded_frames", "container_and_timing"] | None = None
    frame_decode_status: StrictStr | None = None
    major_brand: StrictStr | None = None
    codec: StrictStr
    pixel_format: StrictStr | None = None
    bit_depth: StrictInt | None = None
    codec_profile: StrictStr | None = None
    decoded_frame_count: StrictInt | None = None
    timestamp_start_seconds: float
    timestamp_end_seconds: float
    timestamp_interval_seconds: float
    timestamp_monotonic: StrictBool
    fps: float | None = None
    duration_seconds: float | None = None
    mean_luma: float | None = None
    mean_luma_variance: float | None = None
    mean_red: float | None = None
    mean_green: float | None = None
    mean_blue: float | None = None
    mean_red_variance: float | None = None
    mean_green_variance: float | None = None
    mean_blue_variance: float | None = None
    near_uniform_frame_count: StrictInt | None = None
    near_uniform_ratio: float | None = None
    blank_frame_count: StrictInt | None = None
    visual_content_signal: Literal[
        "varied", "near_uniform", "gray_near_uniform",
        "blank_or_near_uniform", "unavailable",
    ]


class VideoGenerationDiagnosticsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    schema_version: Literal[1]
    effective_settings: dict[StrictStr, StrictInt | float | StrictStr]
    execution_mode: Literal["single_process_serial_cli"]
    planned_backend: Literal["cpu"]
    actual_backend_status: Literal["unverified"]
    actual_backend: StrictStr | None
    device_selection_status: Literal["unverified"]
    selected_device: StrictStr | None
    generation_elapsed_seconds: float
    output_inspection_elapsed_seconds: float
    stage_timing_status: Literal["unavailable_monolithic_cli"]
    stage_timings_seconds: dict[StrictStr, float | None]
    peak_memory_bytes: StrictInt | None
    peak_memory_status: Literal["unavailable"]
    fallback_reason: StrictStr | None
    post_processing: Literal["none", "transcoded"]
    output_inspection: VideoOutputInspectionResponse
    source_output_inspection: VideoOutputInspectionResponse | None = None
    warnings: list[StrictStr]


class VideoGenerationAssetResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    asset_id: StrictStr
    purpose: Literal["generated"]
    media_type: StrictStr
    extension: StrictStr
    size_bytes: StrictInt
    sha256: StrictStr
    saved: StrictBool
    request_id: StrictStr
    conversation_id: StrictStr
    model_id: StrictStr
    duration_seconds: float
    width: StrictInt
    height: StrictInt
    fps: StrictInt
    frame_count: StrictInt
    generation_profile: VideoGenerationProfileResponse
    generation_diagnostics: VideoGenerationDiagnosticsResponse


class GenerateVideoResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    status: Literal["completed"]
    asset: VideoGenerationAssetResponse
    saved: StrictBool
    provider_id: StrictStr
    model_id: StrictStr
    generation_profile: VideoGenerationProfileResponse
    diagnostics: VideoGenerationDiagnosticsResponse
    generation_enabled: StrictBool
    model_loaded: StrictBool


async def _cancel_video_task(task: asyncio.Task) -> None:
    """Cancel and reap the request-owned task, consuming its terminal result."""
    if not task.done():
        task.cancel()
    await asyncio.gather(task, return_exceptions=True)


def _error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _storage() -> ManagedInferenceStorage:
    try:
        return ManagedInferenceStorage.from_environment()
    except ManagedInferenceStorageError as exc:
        raise _error(503, str(exc).upper(), "Local AI storage is not available.") from exc


def _store(storage: ManagedInferenceStorage) -> VideoGenerationProviderStore:
    try:
        return VideoGenerationProviderStore(storage.app_state_root)
    except VideoGenerationProviderError as exc:
        raise _error(503, str(exc).upper(), "Video Provider registry is not available.") from exc


def _engine_status(storage: ManagedInferenceStorage) -> str:
    try:
        records = ManagedRuntimeRegistry(storage.app_state_root).list()
    except ManagedRuntimeRegistryError:
        return "unavailable"
    target = PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
    return "active" if any(
        record.runtime_id == WAN_RUNTIME_ID and record.active and record.target == target
        for record in records
    ) else "inactive"


def _engine_active(storage: ManagedInferenceStorage) -> bool:
    return _engine_status(storage) == "active"


def _video_compute_backend_capabilities(runtime_status: str) -> dict[str, str | bool]:
    """Report host/runtime facts separately from model-specific Driver qualification.

    An active CPU Runtime is not, by itself, a qualified Wan execution route.
    The exact signed Runtime, model package, sidecars and Driver capabilities are
    resolved for each generation request. Host Metal support cannot promote this
    CPU package to Metal, and the Wan path has no Core ML/ANE adapter.
    """
    metal_support = SystemProfiler._metal_support()
    metal_host_status = (
        "supported" if metal_support is True
        else "unsupported" if metal_support is False
        else "unknown"
    )
    metal_runtime_status = {
        "active": "cpu_only",
        "inactive": "not_active",
        "unavailable": "unavailable",
    }.get(runtime_status, "unavailable")
    metal_reason = {
        "active": "RUNTIME_NOT_BUILT_WITH_METAL",
        "inactive": "RUNTIME_NOT_ACTIVE",
        "unavailable": "RUNTIME_REGISTRY_UNAVAILABLE",
    }.get(runtime_status, "RUNTIME_REGISTRY_UNAVAILABLE")
    if runtime_status == "active":
        if metal_support is False:
            metal_reason = "METAL_HOST_UNSUPPORTED"
        elif metal_support is None:
            metal_reason = "METAL_HOST_SUPPORT_UNKNOWN"
    return {
        "registered_runtime_target": "darwin/arm64/cpu/macos-arm64",
        "runtime_active": runtime_status == "active",
        "runtime_status": runtime_status,
        "actual_device_selection": "unverified",
        "cpu_route_enabled": False,
        "cpu_qualified": False,
        "cpu_reason_code": {
            "active": "VIDEO_RUNTIME_MODEL_DRIVER_QUALIFICATION_REQUIRED",
            "inactive": "RUNTIME_NOT_ACTIVE",
            "unavailable": "RUNTIME_REGISTRY_UNAVAILABLE",
        }.get(runtime_status, "RUNTIME_REGISTRY_UNAVAILABLE"),
        "metal_host_support": metal_host_status,
        "metal_runtime_status": metal_runtime_status,
        "metal_route_enabled": False,
        "metal_qualified": False,
        "metal_reason_code": metal_reason,
        "ane_runtime_status": "not_implemented",
        "ane_route_enabled": False,
        "ane_qualified": False,
        "ane_reason_code": "COREML_VIDEO_ADAPTER_NOT_IMPLEMENTED",
    }


def _engine_installed(storage: ManagedInferenceStorage) -> bool:
    try:
        records = ManagedRuntimeRegistry(storage.app_state_root).list()
    except ManagedRuntimeRegistryError:
        return False
    return any(record.runtime_id == WAN_RUNTIME_ID for record in records)


async def _inventory_models() -> list[dict]:
    from api.native_inference import list_managed_gguf_models

    return list((await list_managed_gguf_models()).get("models", []))



async def _comfyui_inventory_models() -> list[dict]:
    """Project the canonical source-aware inventory into exact ComfyUI candidates.

    Only pinned/local managed artifacts with declared video task, architecture,
    format and an existing path beneath the managed model root are exposed.
    The injected request factory still verifies the exact package manifest,
    artifact digest, Runtime identity and workflow compatibility at dispatch.
    """
    from agent.inference.model_inventory import build_unified_model_inventory
    from api.native_inference import list_managed_gguf_models

    storage = _storage()
    managed_inventory = await list_managed_gguf_models()
    managed_records = (
        managed_inventory.get("models")
        if isinstance(managed_inventory, dict)
        else None
    )
    if not isinstance(managed_records, list):
        managed_records = []
    inventory = build_unified_model_inventory(
        managed_records, (), ollama_available=True
    )
    records = inventory.get("models") if isinstance(inventory, dict) else None
    if not isinstance(records, list):
        return []

    video_tasks = {
        "text-to-video", "text_to_video",
        "video-generation", "video_generation",
    }
    resolved: list[dict] = []
    for item in records:
        if not isinstance(item, dict):
            continue
        source = item.get("source")
        source = source if isinstance(source, dict) else {}
        storage_record = item.get("storage")
        storage_record = storage_record if isinstance(storage_record, dict) else {}
        artifact = storage_record.get("artifact")
        artifact = artifact if isinstance(artifact, dict) else {}
        model = item.get("model")
        model = model if isinstance(model, dict) else {}
        metadata = item.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        architecture = model.get("architecture")
        model_format = model.get("format")
        task = model.get("task")
        source_kind = source.get("kind")
        revision = source.get("revision")
        source_model_id = source.get("model_id")
        artifact_path = artifact.get("path")
        if (
            storage_record.get("kind") != "managed_model_store"
            or artifact.get("kind") != "managed_file"
            or not isinstance(architecture, str) or not architecture.strip()
            or not isinstance(model_format, str) or model_format in {"", "unknown"}
            or not isinstance(task, str) or task not in video_tasks
            or source_kind not in {"hugging_face", "local_file"}
            or not isinstance(source_model_id, str) or not source_model_id.strip()
            or (source_kind == "hugging_face" and (
                not isinstance(revision, str)
                or len(revision) != 40
                or any(char not in "0123456789abcdef" for char in revision.lower())
            ))
            or not isinstance(artifact_path, str)
        ):
            continue
        try:
            path = _resolve_managed_video_model(artifact_path, storage.model_root)
        except (OSError, RuntimeError, ValueError):
            continue
        model_id = (
            f"{source_model_id}:{revision}"
            if source_kind == "hugging_face"
            else source_model_id
        )
        if len(model_id) > 128:
            continue
        resolved.append({
            "model_id": model_id,
            "inventory_id": item.get("inventory_id"),
            "source": source,
            "source_kind": source_kind,
            "path": str(path),
            "size_bytes": path.stat().st_size,
            "format": model_format,
            "architecture": architecture,
            "task": "video_generation",
            "artifact_id": source.get("artifact_id"),
            "revision": revision,
            "display_name": metadata.get("display_name") or source_model_id,
            "trust_tier": source.get("trust_tier"),
        })
    return resolved


def _downloads(request: Request) -> HuggingFaceDownloadTaskManager:
    manager = getattr(request.app.state, "video_component_downloads", None)
    if manager is None:
        storage = _storage()
        manager = HuggingFaceDownloadTaskManager(
            completion_callback=lambda record: record_wan_component_provenance(
                storage.model_root, record
            )
        )
        request.app.state.video_component_downloads = manager
    return manager


def _missing(storage: ManagedInferenceStorage) -> list[str]:
    return [
        name for name in ("vae", "text_encoder")
        if find_verified_wan_component(storage.model_root, name) is None
    ]


def _resolve_managed_video_model(model_path: str, model_root: Path) -> Path:
    """Resolve an inventory model while keeping it inside managed model storage."""
    candidate = Path(model_path)
    if not candidate.is_absolute() or candidate.is_symlink() or model_root.is_symlink():
        raise OSError("unsafe_model_path")
    root = model_root.resolve(strict=True)
    resolved = candidate.resolve(strict=True)
    if not resolved.is_relative_to(root) or resolved == root or not resolved.is_file():
        raise OSError("model_path_invalid")
    return resolved


async def _sources(names: list[str]) -> list[dict]:
    try:
        return await resolve_component_sources(names)
    except VideoComponentSourceError as exc:
        raise _error(
            502, "VIDEO_COMPONENT_SOURCE_UNAVAILABLE",
            "Could not read the required file details from Hugging Face.",
        ) from exc


@router.get("/components")
async def get_video_components(request: Request):
    """Missing files and the latest download state of each; no network access."""
    latest = {
        item["artifact_filename"]: item for item in await _downloads(request).list_tasks()
    }
    return {"missing": _missing(_storage()), "downloads": list(latest.values())}


@router.get("/components/plan")
async def plan_video_components():
    """What would be downloaded, for the user to review before consenting."""
    return {"files": await _sources(_missing(_storage()))}


@router.post("/components/download", status_code=202)
async def download_video_components(payload: DownloadComponentsPayload, request: Request):
    if payload.consent is not True:
        raise _error(422, "CONSENT_REQUIRED", "Download consent is required.")
    storage = _storage()
    folder = storage.model_root / COMPONENT_DIRECTORY
    try:
        if folder.is_symlink():
            raise OSError("unsafe_component_folder")
        folder.mkdir(exist_ok=True)
    except OSError as exc:
        raise _error(503, "VIDEO_COMPONENT_FOLDER_UNAVAILABLE",
                     "The video component folder could not be created.") from exc
    manager = _downloads(request)
    for source in await _sources(_missing(storage)):
        try:
            revision_folder = folder / (
                source["repo_id"].replace("/", "--") + "--" + source["revision"]
            )
            revision_folder.mkdir(parents=True, exist_ok=True)
            await manager.start(
                repo_id=source["repo_id"],
                revision=source["revision"],
                filename=source["filename"],
                source_path=source["source_path"],
                expected_sha256=source["sha256"],
                model_store_root=str(revision_folder),
            )
        except ValueError as exc:
            if str(exc) != "model_download_already_active":
                raise _error(429, str(exc).upper(), "Too many active downloads.") from exc
    return await get_video_components(request)


@router.delete("/components/download")
async def cancel_video_component_downloads(request: Request):
    manager = _downloads(request)
    for item in await manager.list_tasks():
        await manager.cancel(item["task_id"])
    return await get_video_components(request)



@router.get("/dependencies/plan")
async def plan_model_dependencies(
    repo_id: str = Query(..., min_length=3, max_length=128),
    revision: str = Query(..., min_length=40, max_length=40),
    architecture: str | None = Query(default=None, max_length=128),
):
    from agent.inference.model_dependency_resolver import (
        ModelDependencyResolutionError,
        resolve_dependency_sources,
    )
    from agent.inference.model_sources import (
        ModelSourceValidationError,
        validate_hugging_face_repo_id,
        validate_hugging_face_revision,
    )

    try:
        repo_id = validate_hugging_face_repo_id(repo_id)
        revision = validate_hugging_face_revision(revision)
    except ModelSourceValidationError as exc:
        raise _error(422, "MODEL_DEPENDENCY_MODEL_IDENTITY_INVALID",
                     "The downloaded model source identity is invalid.") from exc

    try:
        sources = await resolve_dependency_sources(repo_id, revision, architecture)
    except ModelDependencyResolutionError as exc:
        raise HTTPException(status_code=502, detail={
            "code": "MODEL_DEPENDENCY_RESOLUTION_FAILED",
            "reason_code": exc.reason_code,
            "message": "Could not resolve verified model dependencies.",
        }) from exc
    except VideoComponentSourceError as exc:
        raise HTTPException(status_code=502, detail={
            "code": "MODEL_DEPENDENCY_RESOLUTION_FAILED",
            "reason_code": exc.reason_code,
            "message": "Could not resolve verified model dependencies.",
        }) from exc
    except Exception as exc:
        logger.exception("Unexpected model dependency resolution failure (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail={
            "code": "MODEL_DEPENDENCY_RESOLUTION_FAILED",
            "reason_code": "unexpected_resolution_error",
            "message": "Could not resolve verified model dependencies.",
        }) from exc
    storage = _storage()
    missing = []
    for source in sources:
        if not has_exact_wan_component_source(storage.model_root, source):
            missing.append({
                **source,
                "role": source["role"],
            })
    return {
        "status": "available" if missing else ("complete" if sources else "none"),
        "files": missing,
        "dependency_size_bytes": sum(item["size_bytes"] for item in missing),
        "generation_enabled": False,
        "model_loaded": False,
    }


@router.post("/dependencies/download", status_code=202)
async def download_model_dependencies(payload: DownloadComponentsPayload, request: Request):
    if payload.consent is not True:
        raise _error(422, "CONSENT_REQUIRED", "Download consent is required.")
    # The plan is re-resolved by the Backend at acquisition time; Desktop-supplied
    # file paths, hashes and sizes are never accepted.
    query = request.query_params
    repo_id, revision = query.get("repo_id"), query.get("revision")
    architecture = query.get("architecture")
    if not repo_id or not revision:
        raise _error(422, "MODEL_IDENTITY_REQUIRED", "A pinned model identity is required.")
    plan = await plan_model_dependencies(repo_id, revision, architecture)
    folder = _storage().model_root / COMPONENT_DIRECTORY
    try:
        if folder.is_symlink():
            raise OSError("unsafe_dependency_folder")
        folder.mkdir(exist_ok=True)
        if folder.resolve(strict=True).parent != _storage().model_root.resolve(strict=True):
            raise OSError("unsafe_dependency_folder")
    except OSError as exc:
        raise _error(503, "DEPENDENCY_STORAGE_UNAVAILABLE", "Dependency storage is unavailable.") from exc
    manager = _downloads(request)
    started = []
    for source in plan["files"]:
        try:
            revision_folder = folder / (
                source["repo_id"].replace("/", "--") + "--" + source["revision"]
            )
            revision_folder.mkdir(parents=True, exist_ok=True)
            started.append(await manager.start(
                repo_id=source["repo_id"], revision=source["revision"],
                filename=source["filename"], source_path=source["source_path"],
                expected_sha256=source["sha256"], model_store_root=str(revision_folder),
            ))
        except ValueError as exc:
            if str(exc) != "model_download_already_active":
                raise _error(429, str(exc).upper(), "Dependency download capacity is unavailable.") from exc
    return {"downloads": started, "generation_enabled": False, "model_loaded": False}


@router.get("/dependencies/downloads")
async def list_model_dependency_downloads(request: Request):
    return {"downloads": await _downloads(request).list_tasks(), "generation_enabled": False}


@router.delete("/dependencies/downloads/{task_id}")
async def cancel_model_dependency_download(task_id: str, request: Request):
    task = await _downloads(request).cancel(task_id)
    if task is None:
        raise _error(404, "DEPENDENCY_DOWNLOAD_NOT_FOUND", "Dependency download not found.")
    return {"download": task, "generation_enabled": False, "model_loaded": False}


def _video_assets(request: Request) -> ChatVideoAssetManager:
    manager = getattr(request.app.state, "chat_video_asset_manager", None)
    if not isinstance(manager, ChatVideoAssetManager):
        manager = ChatVideoAssetManager()
        request.app.state.chat_video_asset_manager = manager
    return manager


def _safe_runtime_executable(
    storage: ManagedInferenceStorage,
    expected_runtime: VideoRuntimeIdentity,
) -> Path:
    try:
        records = ManagedRuntimeRegistry(storage.app_state_root).list()
    except ManagedRuntimeRegistryError as exc:
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="RUNTIME_REGISTRY_UNAVAILABLE",
        ) from exc
    target = WAN_PLATFORM_TARGET
    record = next((
        item for item in records
        if item.runtime_id == WAN_RUNTIME_ID and item.active and item.target == target
    ), None)
    if record is None:
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="VIDEO_RUNTIME_NOT_ACTIVE",
        )
    if (
        record.runtime_id != expected_runtime.runtime_id
        or record.version != expected_runtime.version
        or record.target != expected_runtime.target
        or record.candidate_fingerprint != expected_runtime.candidate_fingerprint
        or record.package_sha256 != expected_runtime.package_sha256
        or record.manifest_sequence != expected_runtime.manifest_sequence
        or record.manifest_sha256 != expected_runtime.manifest_sha256
    ):
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="VIDEO_RUNTIME_IDENTITY_CHANGED",
        )
    relative = f"{record.package_directory}/{record.entrypoint}"
    if (
        not relative or relative.startswith("/") or "\\" in relative
        or any(part in {"", ".", ".."} for part in relative.split("/"))
    ):
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="VIDEO_RUNTIME_PATH_INVALID",
        )
    candidate = storage.runtime_root.joinpath(*relative.split("/"))
    cursor = storage.runtime_root
    for part in relative.split("/"):
        cursor = cursor / part
        if cursor.is_symlink():
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="VIDEO_RUNTIME_PATH_INVALID",
            )
    try:
        resolved = candidate.resolve(strict=True)
        root = storage.runtime_root.resolve(strict=True)
        if not resolved.is_relative_to(root) or not resolved.is_file() or not os.access(resolved, os.X_OK):
            raise OSError("runtime_entrypoint_invalid")
    except (OSError, RuntimeError, ValueError) as exc:
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="VIDEO_RUNTIME_UNAVAILABLE",
        ) from exc
    return resolved


@router.get("/capabilities", response_model=VideoGenerationCapabilitiesResponse)
async def get_video_generation_capabilities():
    """Expose only native dimensions supported by the currently registered path."""
    runtime_status = _engine_status(_storage())
    presets = {}
    for preset in ("144p", "320p", "480p", "540p", "720p", "1080p", "2k", "4k"):
        presets[preset] = {}
        for ratio in ("16:9", "9:16", "1:1", "4:3", "3:2"):
            profile = resolve_video_generation_profile(
                resolution_preset=preset,
                aspect_ratio=ratio,
            )
            presets[preset][ratio] = {
                "supported": profile["supported"],
                "requested_width": profile["requested_width"],
                "requested_height": profile["requested_height"],
                "native_width": profile["native_width"],
                "native_height": profile["native_height"],
                "native_short_edge": profile["native_short_edge"],
                "native_aspect_ratio": profile["native_aspect_ratio"],
                "resolution_error_ratio": profile["resolution_error_ratio"],
                "pipeline": profile["pipeline"],
                "reason": profile["unsupported_reason"],
            }
    return {
        "profile_version": PROFILE_SCHEMA_VERSION,
        "resolution_presets": presets,
        "fps": {"min": 1, "max": 24},
        "duration_frame_constraints": {
            "min_frames": 5, "max_frames": 121, "frame_count_rule": "(frames - 1) % 4 == 0",
            "duration_semantics": "frame_count / fps",
        },
        "detail_presets": {"draft": 12, "standard": 20, "high": 30},
        "post_processing": {"resize": False, "upscale": False},
        "output_formats": {
            "mp4": ["h264", "h265_main10"],
            "avi": ["mjpeg"],
        },
        "native_dimension_constraints": {"min": 256, "max": 1280, "alignment": 32},
        "compute_backends": _video_compute_backend_capabilities(runtime_status),
        "execution_topology": {
            "execution_mode": "single_process_serial_cli",
            "independent_stage_processes_enabled": False,
            "durable_stage_artifact_handoff_enabled": False,
            "cancellation_scope": "generation_process_group",
        },
        "resource_profiles": VideoGenerationScheduler.capabilities(),
    }


@router.post("/generate/cogvideox")
async def generate_cogvideox_video(
    payload: GenerateCogVideoXPayload,
    request: Request,
):
    """Execute only the manifest-resolved CogVideoX prompt-to-video contract."""
    if any(
        not value.strip() or len(value) > 128
        for value in (
            payload.provider_id, payload.model_id,
            payload.request_id, payload.conversation_id,
        )
    ):
        raise _error(
            422, "INVALID_VIDEO_GENERATION_REQUEST",
            "The video generation request is invalid.",
        )
    if not payload.prompt.strip():
        raise _error(422, "INVALID_VIDEO_GENERATION_PROMPT", "The prompt is empty or invalid.")
    if (payload.num_frames - 1) % 4:
        raise _error(
            422, "INVALID_COGVIDEOX_FRAME_COUNT",
            "CogVideoX frame count must be 9..49 and satisfy (frames - 1) % 4 == 0.",
        )

    storage = _storage()
    provider = next((
        item for item in _store(storage).list()
        if item["provider_id"] == payload.provider_id
        and item["model_id"] == payload.model_id
        and item["enabled"] is True
    ), None)
    if provider is None:
        raise _error(
            409, "VIDEO_PROVIDER_NOT_ENABLED",
            "Select an enabled exact CogVideoX Provider in Chat.",
        )

    model = next((
        item for item in await _inventory_models()
        if item.get("model_id") == payload.model_id
    ), None)
    if not isinstance(model, dict):
        raise _error(
            409, "VIDEO_MODEL_UNAVAILABLE",
            "The selected local model package is not in the managed inventory.",
        )
    try:
        model_resolution = await asyncio.to_thread(
            resolve_cogvideox_video_model, model, storage.model_root
        )
    except (CogVideoXModelPackageError, OSError, RuntimeError, ValueError) as exc:
        code = getattr(exc, "code", "COGVIDEOX_MODEL_PACKAGE_UNAVAILABLE")
        raise _error(
            409, code,
            "The exact pinned CogVideoX T2V package is not verified.",
        ) from exc

    driver_registry = getattr(
        request.app.state, "video_generation_execution_registry", None
    )
    if not isinstance(driver_registry, VideoGenerationExecutionRegistry):
        raise _error(
            503, "VIDEO_DRIVER_REGISTRY_UNAVAILABLE",
            "The application-owned video Driver registry is unavailable.",
        )
    descriptor = driver_registry.descriptor(COGVIDEOX_DRIVER_ID)
    if descriptor is None:
        raise _error(
            409, "VIDEO_DRIVER_NOT_REGISTERED",
            "The CogVideoX Driver is not registered in this application build.",
        )
    runtime_resolver = getattr(
        request.app.state, "video_runtime_compatibility_resolver", None
    )
    if runtime_resolver is None or not callable(getattr(runtime_resolver, "resolve", None)):
        raise _error(
            409, "VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
            "The exact signed Diffusers Runtime/host/compute readiness resolver is not configured.",
        )
    try:
        runtime_resolution = runtime_resolver.resolve(
            model=model_resolution,
            driver_id=COGVIDEOX_DRIVER_ID,
            mode=COGVIDEOX_MODE,
            host_target=COGVIDEOX_PLATFORM_TARGET,
        )
    except (TypeError, ValueError) as exc:
        raise _error(
            409, "VIDEO_RUNTIME_RESOLUTION_FAILED",
            "The CogVideoX Runtime readiness contract could not be resolved.",
        ) from exc
    if not getattr(runtime_resolution, "ready", False):
        reason = getattr(runtime_resolution, "reason_code", None) or "VIDEO_RUNTIME_NOT_QUALIFIED"
        raise _error(
            409, reason,
            "The exact CogVideoX model, Driver, signed Runtime, Linux CUDA host "
            "and probe evidence are not qualified.",
        )
    runtime_identity = getattr(runtime_resolution, "runtime", None)
    if (
        not isinstance(runtime_identity, VideoRuntimeIdentity)
        or runtime_identity.runtime_id != COGVIDEOX_RUNTIME_ID
    ):
        raise _error(
            409, "VIDEO_RUNTIME_IDENTITY_UNAVAILABLE",
            "The qualified Diffusers Runtime identity is unavailable.",
        )
    if (
        model_resolution.manifest_fingerprint != payload.expected_model_fingerprint
        or runtime_identity.candidate_fingerprint != payload.expected_runtime_fingerprint
    ):
        raise _error(
            409, "VIDEO_CAPABILITY_CHANGED",
            "The exact CogVideoX package or signed Runtime changed after Chat preflight. Review readiness again.",
        )

    progress_records = getattr(request.app.state, "video_generation_progress", None)
    if not isinstance(progress_records, dict):
        progress_records = {}
        request.app.state.video_generation_progress = progress_records
    now = time.monotonic()
    for old_id, record in list(progress_records.items()):
        if now - record.get("updated_at", now) > 6 * 60 * 60:
            progress_records.pop(old_id, None)
    while len(progress_records) >= 64:
        oldest_id = min(
            progress_records,
            key=lambda item: progress_records[item].get("updated_at", 0),
        )
        progress_records.pop(oldest_id, None)
    existing = progress_records.get(payload.request_id)
    if isinstance(existing, dict) and existing.get("status") == "running":
        raise _error(409, "DUPLICATE_VIDEO_REQUEST", "This video request is already active.")
    progress_records[payload.request_id] = {
        "request_id": payload.request_id,
        "conversation_id": payload.conversation_id,
        "progress_percent": 0,
        "stage": "queued",
        "status": "running",
        "updated_at": now,
    }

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

    execution_request = VideoExecutionRequest(
        request_id=payload.request_id,
        runtime_id=COGVIDEOX_RUNTIME_ID,
        host_target=COGVIDEOX_HOST_TARGET,
        model=model_resolution.model,
        mode=COGVIDEOX_MODE,
        prompt=payload.prompt,
        parameters={
            "num_frames": payload.num_frames,
            "num_inference_steps": payload.num_inference_steps,
            "guidance_scale": payload.guidance_scale,
            "fps": payload.fps,
            "seed": payload.seed,
        },
        artifacts=model_resolution.execution_artifacts(),
        timeout_seconds=6 * 60 * 60,
        runtime_identity=runtime_identity,
        progress_callback=report_progress,
    )
    task = asyncio.create_task(driver_registry.execute(execution_request))
    try:
        report_progress(5, "execution_started")
        while not task.done():
            if await request.is_disconnected():
                await _cancel_video_task(task)
                raise _error(499, "VIDEO_GENERATION_CANCELLED", "Video generation was cancelled.")
            await asyncio.sleep(0.5)
        execution_result = await task
        report_progress(96, "registering_asset")
        diagnostics = dict(execution_result.diagnostics or {})
        output_fps = int(execution_result.fps)
        duration_seconds = execution_result.frame_count / output_fps
        profile = {
            "schema_version": 1,
            "architecture": "cogvideox_t2v",
            "task": "video_generation",
            "mode": COGVIDEOX_MODE,
            "native_width": execution_result.width,
            "native_height": execution_result.height,
            "fps": int(execution_result.fps),
            "frame_count": execution_result.frame_count,
            "duration_seconds": duration_seconds,
            "num_inference_steps": payload.num_inference_steps,
            "guidance_scale": payload.guidance_scale,
            "seed": payload.seed,
        }
        asset = _video_assets(request).create_transient(
            execution_result.data,
            execution_result.media_type,
            request_id=payload.request_id,
            conversation_id=payload.conversation_id,
            model_id=payload.model_id,
            duration_seconds=duration_seconds,
            width=execution_result.width,
            height=execution_result.height,
            fps=output_fps,
            frame_count=execution_result.frame_count,
            generation_profile=profile,
            generation_diagnostics=diagnostics,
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
        raise _error(
            status, code,
            "The qualified CogVideoX Driver could not complete this generation request.",
        ) from exc
    except ChatVideoAssetError as exc:
        progress_records[payload.request_id].update({
            "status": "failed", "stage": "asset_registration_failed",
            "updated_at": time.monotonic(),
        })
        raise _error(
            413, str(exc).upper(),
            "The generated video could not be retained in Chat.",
        ) from exc
    except asyncio.CancelledError:
        progress_records[payload.request_id].update({
            "status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()
        })
        await _cancel_video_task(task)
        raise
    except HTTPException as exc:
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



@router.post("/generate/comfyui")
async def generate_comfyui_video(
    payload: GenerateComfyUIVideoPayload,
    request: Request,
):
    """Dispatch a catalogued ComfyUI video workflow through the sole Driver registry."""
    if any(
        not value.strip() or len(value) > 128
        for value in (
            payload.provider_id, payload.model_id,
            payload.request_id, payload.conversation_id, payload.mode,
        )
    ) or not payload.prompt.strip():
        raise _error(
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
        raise _error(
            422, "COMFYUI_VIDEO_PARAMETERS_INVALID",
            "The workflow parameter set exceeds the supported bound.",
        )

    storage = _storage()
    provider = next((
        item for item in _store(storage).list()
        if item["provider_id"] == payload.provider_id
        and item["model_id"] == payload.model_id
        and item["enabled"] is True
        and item.get("driver_id") == COMFYUI_VIDEO_DRIVER_ID
    ), None)
    if provider is None:
        raise _error(
            409, "COMFYUI_VIDEO_PROVIDER_NOT_ENABLED",
            "Select an enabled ComfyUI video Provider for this exact model.",
        )

    model = next((
        item for item in await _comfyui_inventory_models()
        if isinstance(item, dict) and item.get("model_id") == payload.model_id
    ), None)
    if not isinstance(model, dict):
        raise _error(
            409, "VIDEO_MODEL_UNAVAILABLE",
            "The selected model is not present in the managed model inventory.",
        )

    driver_registry = getattr(
        request.app.state, "video_generation_execution_registry", None
    )
    if not isinstance(driver_registry, VideoGenerationExecutionRegistry):
        raise _error(
            503, "VIDEO_DRIVER_REGISTRY_UNAVAILABLE",
            "The application-owned video Driver registry is unavailable.",
        )
    descriptor = driver_registry.descriptor(COMFYUI_VIDEO_DRIVER_ID)
    if descriptor is None:
        raise _error(
            409, "VIDEO_DRIVER_NOT_REGISTERED",
            "The universal ComfyUI video Driver is not registered.",
        )
    factory = getattr(request.app.state, "comfyui_video_request_factory", None)
    if not callable(factory):
        raise _error(
            409, "COMFYUI_VIDEO_REQUEST_FACTORY_UNAVAILABLE",
            "The trusted ComfyUI model/Runtime resolver is not configured.",
        )

    progress_records = getattr(request.app.state, "video_generation_progress", None)
    if not isinstance(progress_records, dict):
        progress_records = {}
        request.app.state.video_generation_progress = progress_records
    now = time.monotonic()
    for old_id, record in list(progress_records.items()):
        if now - record.get("updated_at", now) > 6 * 60 * 60:
            progress_records.pop(old_id, None)
    while len(progress_records) >= 64:
        oldest_id = min(
            progress_records,
            key=lambda item: progress_records[item].get("updated_at", 0),
        )
        progress_records.pop(oldest_id, None)
    existing = progress_records.get(payload.request_id)
    if isinstance(existing, dict) and existing.get("status") == "running":
        raise _error(409, "DUPLICATE_VIDEO_REQUEST", "This video request is already active.")
    progress_records[payload.request_id] = {
        "request_id": payload.request_id,
        "conversation_id": payload.conversation_id,
        "progress_percent": 0,
        "stage": "resolving_model_runtime",
        "status": "running",
        "updated_at": now,
    }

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
        while not task.done():
            if await request.is_disconnected():
                await _cancel_video_task(task)
                raise _error(
                    499, "VIDEO_GENERATION_CANCELLED",
                    "ComfyUI video generation was cancelled.",
                )
            await asyncio.sleep(0.5)
        execution_result = await task
        if (
            not isinstance(execution_result, VideoExecutionResult)
            or execution_result.driver_id != COMFYUI_VIDEO_DRIVER_ID
            or execution_result.model != execution_request.model
            or execution_result.runtime_id != execution_request.runtime_id
            or execution_result.host_target != execution_request.host_target
            or execution_result.artifact_fingerprint != execution_request.artifact_fingerprint
            or execution_result.runtime_identity != execution_request.runtime_identity
            or execution_result.media_type not in {"video/mp4", "video/x-msvideo"}
            or execution_result.width > 1280
            or execution_result.height > 1280
            or execution_result.frame_count > 121
            or not 1 <= execution_result.fps <= 24
            or not float(execution_result.fps).is_integer()
        ):
            raise ComfyUIVideoApiError(
                "COMFYUI_VIDEO_OUTPUT_PROVENANCE_INVALID"
            )

        report_progress(96, "registering_asset")
        diagnostics = dict(execution_result.diagnostics or {})
        output_fps = int(execution_result.fps)
        duration_seconds = execution_result.frame_count / output_fps
        profile = {
            "schema_version": 1,
            "architecture": execution_request.model.architecture,
            "task": execution_request.model.task,
            "model_fingerprint": execution_request.model.fingerprint,
            "runtime_id": execution_request.runtime_id,
            "runtime_fingerprint": execution_request.runtime_identity.candidate_fingerprint,
            "mode": execution_request.mode,
            "native_width": execution_result.width,
            "native_height": execution_result.height,
            "fps": output_fps,
            "frame_count": execution_result.frame_count,
            "duration_seconds": duration_seconds,
            "parameters": dict(execution_request.parameters),
            "workflow_id": diagnostics.get("workflow_id"),
            "workflow_fingerprint": diagnostics.get("workflow_fingerprint"),
            "catalog_fingerprint": diagnostics.get("catalog_fingerprint"),
        }
        asset = _video_assets(request).create_transient(
            execution_result.data,
            execution_result.media_type,
            request_id=payload.request_id,
            conversation_id=payload.conversation_id,
            model_id=payload.model_id,
            duration_seconds=duration_seconds,
            width=execution_result.width,
            height=execution_result.height,
            fps=output_fps,
            frame_count=execution_result.frame_count,
            generation_profile=profile,
            generation_diagnostics=diagnostics,
        )
    except RuntimeInferenceError as exc:
        code = exc.reason_code
        progress_records[payload.request_id].update({
            "status": "failed", "stage": code, "updated_at": time.monotonic()
        })
        status = (
            429 if code in {"VIDEO_QUEUE_FULL", "VIDEO_QUEUE_TIMEOUT"}
            else 503 if exc.code == "RESOURCE_EXHAUSTED"
            else 409 if code.startswith(("VIDEO_RUNTIME_", "COMFYUI_"))
            else 500
        )
        raise _error(
            status, code,
            "The catalogued ComfyUI video Driver could not complete the request.",
        ) from exc
    except (ComfyUIVideoApiError, ChatVideoAssetError) as exc:
        code = getattr(exc, "code", str(exc).upper())
        progress_records[payload.request_id].update({
            "status": "failed", "stage": code, "updated_at": time.monotonic()
        })
        raise _error(
            409 if isinstance(exc, ComfyUIVideoApiError) else 413,
            code,
            "The ComfyUI video request or generated Chat asset was rejected.",
        ) from exc
    except asyncio.CancelledError:
        progress_records[payload.request_id].update({
            "status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()
        })
        if task is not None:
            await _cancel_video_task(task)
        raise
    except HTTPException as exc:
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


@router.post("/generate", response_model=GenerateVideoResponse)
async def generate_video(payload: GenerateVideoPayload, request: Request):
    if any(
        not value.strip() or len(value) > 128
        for value in (payload.provider_id, payload.model_id, payload.request_id, payload.conversation_id)
    ):
        raise _error(422, "INVALID_VIDEO_GENERATION_REQUEST", "The video generation request is invalid.")
    if not payload.prompt.strip() or len(payload.prompt) > WanStableDiffusionCppVideoDriver.MAX_PROMPT_CHARS:
        raise _error(422, "INVALID_VIDEO_GENERATION_PROMPT", "The prompt is empty or too long.")
    if (
        (payload.output_container == "avi" and payload.output_codec != "mjpeg")
        or (payload.output_container == "mp4" and payload.output_codec == "mjpeg")
    ):
        raise _error(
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
        raise _error(
            422,
            "INVALID_VIDEO_GENERATION_PROFILE",
            "The video generation profile is invalid or unsupported.",
        ) from exc
    profile["resource_profile"] = payload.resource_profile
    if not profile["supported"]:
        raise _error(
            422,
            "VIDEO_PROFILE_REQUIRES_UNAVAILABLE_POSTPROCESSING",
            "The selected output resolution requires a resize/upscale stage that is not available in this Runtime.",
        )
    provider = next((
        item for item in _store(_storage()).list()
        if item["provider_id"] == payload.provider_id
        and item["model_id"] == payload.model_id
        and item["enabled"] is True
    ), None)
    if provider is None:
        raise _error(409, "VIDEO_PROVIDER_NOT_ENABLED", "Select an enabled exact Video Provider in Chat.")
    storage = _storage()
    model = next((
        item for item in await _inventory_models()
        if item.get("model_id") == payload.model_id
    ), None)
    if not isinstance(model, dict):
        raise _error(409, "VIDEO_MODEL_UNAVAILABLE", "The selected local video model is not in the managed inventory.")
    try:
        model_resolution = await asyncio.to_thread(
            resolve_wan_video_model, model, storage.model_root
        )
    except (OSError, RuntimeError, ValueError) as exc:
        code = getattr(exc, "code", "WAN_MODEL_PACKAGE_UNAVAILABLE")
        raise _error(
            409, code,
            "The selected Wan model package or its exact VAE/UMT5 sidecars are not verified.",
        ) from exc

    driver_registry = getattr(
        request.app.state, "video_generation_execution_registry", None
    )
    if not isinstance(driver_registry, VideoGenerationExecutionRegistry):
        raise _error(
            503, "VIDEO_DRIVER_REGISTRY_UNAVAILABLE",
            "The application-owned video Driver registry is unavailable.",
        )
    driver_descriptor = driver_registry.descriptor(WAN_DRIVER_ID)
    if driver_descriptor is None:
        raise _error(
            409, "VIDEO_DRIVER_NOT_REGISTERED",
            "The Wan video Driver is not registered in this application build.",
        )
    runtime_resolver = getattr(
        request.app.state, "video_runtime_compatibility_resolver", None
    )
    if runtime_resolver is None or not callable(getattr(runtime_resolver, "resolve", None)):
        raise _error(
            409, "VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
            "The exact signed Runtime/host/compute readiness resolver is not configured.",
        )
    try:
        runtime_resolution = runtime_resolver.resolve(
            model=model_resolution,
            driver_id=WAN_DRIVER_ID,
            mode=WAN_MODE,
            host_target=WAN_PLATFORM_TARGET,
        )
    except (TypeError, ValueError) as exc:
        raise _error(
            409, "VIDEO_RUNTIME_RESOLUTION_FAILED",
            "The Wan Runtime readiness contract could not be resolved.",
        ) from exc
    if not getattr(runtime_resolution, "ready", False):
        reason = getattr(runtime_resolution, "reason_code", None) or "VIDEO_RUNTIME_NOT_QUALIFIED"
        raise _error(
            409, reason,
            "The exact Wan model, Driver, Runtime, host and CPU capability set is not qualified.",
        )
    runtime_identity = getattr(runtime_resolution, "runtime", None)
    if runtime_identity is None or runtime_identity.runtime_id != WAN_RUNTIME_ID:
        raise _error(
            409, "VIDEO_RUNTIME_IDENTITY_UNAVAILABLE",
            "The qualified Wan Runtime identity is unavailable.",
        )
    progress_records = getattr(request.app.state, "video_generation_progress", None)
    if not isinstance(progress_records, dict):
        progress_records = {}
        request.app.state.video_generation_progress = progress_records
    now = time.monotonic()
    for old_id, record in list(progress_records.items()):
        if now - record.get("updated_at", now) > 6 * 60 * 60:
            progress_records.pop(old_id, None)
    while len(progress_records) >= 64:
        oldest_id = min(
            progress_records,
            key=lambda item: progress_records[item].get("updated_at", 0),
        )
        progress_records.pop(oldest_id, None)
    existing_progress = progress_records.get(payload.request_id)
    if isinstance(existing_progress, dict) and existing_progress.get("status") == "running":
        raise _error(409, "DUPLICATE_VIDEO_REQUEST", "This video request is already active.")
    progress_records[payload.request_id] = {
        "request_id": payload.request_id,
        "conversation_id": payload.conversation_id,
        "progress_percent": 0,
        "stage": "queued",
        "status": "running",
        "updated_at": now,
    }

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

    execution_request = VideoExecutionRequest(
        request_id=payload.request_id,
        runtime_id=WAN_RUNTIME_ID,
        host_target=WAN_HOST_TARGET,
        model=model_resolution.model,
        mode=WAN_MODE,
        prompt=payload.prompt,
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
        artifacts=model_resolution.execution_artifacts(),
        timeout_seconds=6 * 60 * 60,
        runtime_identity=runtime_identity,
        progress_callback=report_progress,
    )
    task = asyncio.create_task(driver_registry.execute(execution_request))
    transcoding_task: asyncio.Task | None = None
    try:
        while not task.done():
            if await request.is_disconnected():
                await _cancel_video_task(task)
                raise _error(499, "VIDEO_GENERATION_CANCELLED", "Video generation was cancelled.")
            await asyncio.sleep(0.5)
        execution_result = await task
        result = {
            "bytes": execution_result.data,
            "media_type": execution_result.media_type,
            "duration_seconds": execution_result.frame_count / execution_result.fps,
            "width": execution_result.width,
            "height": execution_result.height,
            "fps": execution_result.fps,
            "frame_count": execution_result.frame_count,
            "diagnostics": dict(execution_result.diagnostics or {}),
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
        while not transcoding_task.done():
            if await request.is_disconnected():
                await _cancel_video_task(transcoding_task)
                raise _error(499, "VIDEO_GENERATION_CANCELLED", "Video generation was cancelled.")
            await asyncio.sleep(0.25)
        converted = await transcoding_task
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
        raise _error(
            status, code,
            "The qualified Wan Driver could not complete this generation request.",
        ) from exc
    except VideoTranscodeError as exc:
        progress_records[payload.request_id].update({"status": "failed", "stage": exc.code, "updated_at": time.monotonic()})
        raise _error(500, exc.code, "The requested video format could not be produced and verified.") from exc
    except asyncio.CancelledError:
        progress_records[payload.request_id].update({"status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()})
        if transcoding_task is not None:
            await _cancel_video_task(transcoding_task)
        await _cancel_video_task(task)
        raise
    except HTTPException as exc:
        if exc.status_code == 499:
            progress_records[payload.request_id].update({"status": "cancelled", "stage": "cancelled", "updated_at": time.monotonic()})
        else:
            progress_records[payload.request_id].update({"status": "failed", "stage": "request_rejected", "updated_at": time.monotonic()})
        raise
    except Exception:
        progress_records[payload.request_id].update({"status": "failed", "stage": "internal_error", "updated_at": time.monotonic()})
        raise
    try:
        asset = _video_assets(request).create_transient(
            result["bytes"], result["media_type"],
            request_id=payload.request_id, conversation_id=payload.conversation_id,
            model_id=payload.model_id, duration_seconds=result["duration_seconds"],
            width=result["width"], height=result["height"], fps=result["fps"],
            frame_count=result["frame_count"],
            generation_profile=profile,
            generation_diagnostics=result["diagnostics"],
        )
    except ChatVideoAssetError as exc:
        progress_records[payload.request_id].update({"status": "failed", "stage": "asset_registration_failed", "updated_at": time.monotonic()})
        raise _error(413, str(exc).upper(), "The generated video could not be retained in Chat.") from exc
    progress_records[payload.request_id].update({"progress_percent": 100, "stage": "completed", "status": "completed", "updated_at": time.monotonic()})
    return {
        "status": "completed", "asset": asset, "saved": False,
        "provider_id": payload.provider_id, "model_id": payload.model_id,
        "generation_profile": profile,
        "diagnostics": result["diagnostics"],
        "generation_enabled": True, "model_loaded": False,
    }


@router.get("/progress/{request_id}")
def get_video_generation_progress(
    request_id: str,
    request: Request,
    conversation_id: str = Query(..., min_length=1, max_length=128),
):
    records = getattr(request.app.state, "video_generation_progress", {})
    record = records.get(request_id) if isinstance(records, dict) else None
    if (
        not isinstance(record, dict)
        or record.get("conversation_id") != conversation_id
    ):
        raise _error(404, "VIDEO_PROGRESS_NOT_FOUND", "The video progress record was not found.")
    return {
        "request_id": request_id,
        "progress_percent": record["progress_percent"],
        "stage": record["stage"],
        "status": record["status"],
    }


@router.get("/assets/{asset_id}")
def get_video_asset(
    asset_id: str, request: Request,
    request_id: str = Query(..., min_length=1, max_length=128),
    conversation_id: str = Query(..., min_length=1, max_length=128),
):
    try:
        data, media_type = _video_assets(request).get_bytes(
            asset_id, request_id=request_id, conversation_id=conversation_id,
        )
    except ChatVideoAssetError as exc:
        raise _error(404, "VIDEO_ASSET_NOT_FOUND", "The requested Chat video asset was not found.") from exc
    extension_by_media_type = {
        "video/x-msvideo": ".avi",
        "video/mp4": ".mp4",
    }
    extension = extension_by_media_type.get(media_type)
    if extension is None:
        raise _error(
            500, "VIDEO_ASSET_MEDIA_TYPE_INVALID",
            "The retained Chat video asset has an unsupported media type.",
        )
    return Response(
        content=data, media_type=media_type,
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": (
                f'inline; filename="myagent-generated-video{extension}"'
            ),
        },
    )


@router.get("/providers")
async def list_video_providers(request: Request):
    storage = _storage()
    try:
        providers = _store(storage).list()
    except VideoGenerationProviderError as exc:
        raise _error(503, str(exc).upper(), "Video Provider registry is invalid.") from exc
    wan_components_ready = not _missing(storage)
    wan_runtime_active = _engine_active(storage)
    try:
        inventory_by_id = {
            item.get("model_id"): item
            for item in await _inventory_models()
            if isinstance(item, dict) and isinstance(item.get("model_id"), str)
        }
    except HTTPException as exc:
        if exc.status_code != 503:
            raise
        logger.warning(
            "Video Provider model inventory unavailable during driver projection",
            extra={"status_code": exc.status_code},
        )
        inventory_by_id = {}
    driver_registry = getattr(
        request.app.state, "video_generation_execution_registry", None
    )
    enriched = []
    for item in providers:
        driver_id = item.get("driver_id")
        if driver_id is None:
            legacy_model = inventory_by_id.get(item["model_id"])
            if (
                isinstance(legacy_model, dict)
                and isinstance(driver_registry, VideoGenerationExecutionRegistry)
            ):
                candidates = driver_registry.inventory_candidate_driver_ids(legacy_model)
                if len(candidates) == 1:
                    driver_id = candidates[0]
        is_wan = driver_id == WAN_DRIVER_ID
        driver_candidate = (
            driver_id in {
                WAN_DRIVER_ID,
                COGVIDEOX_DRIVER_ID,
                COMFYUI_VIDEO_DRIVER_ID,
            }
            or (
                isinstance(driver_registry, VideoGenerationExecutionRegistry)
                and driver_registry.descriptor(driver_id) is not None
                if driver_id is not None else False
            )
        )
        enriched.append({
            **item,
            "driver_id": driver_id,
            "driver_candidate": driver_candidate,
            # These legacy flags describe only the Wan Runtime. Other Drivers
            # expose exact package/Runtime state through the readiness endpoint.
            "components_ready": wan_components_ready if is_wan else False,
            "runtime_active": wan_runtime_active if is_wan else False,
        })
    return {"providers": enriched}


@router.get("/providers/{provider_id}/readiness")
async def get_video_provider_readiness(provider_id: str, request: Request):
    storage = _storage()
    try:
        providers = _store(storage).list()
    except VideoGenerationProviderError as exc:
        raise _error(503, "VIDEO_PROVIDER_REGISTRY_INVALID", "Video Provider registry is invalid.") from exc
    provider = next((
        item for item in providers
        if item["provider_id"] == provider_id and item["enabled"] is True
    ), None)
    if provider is None:
        raise _error(404, "VIDEO_PROVIDER_NOT_FOUND", "Enabled Video Provider not found.")

    driver_id = provider.get("driver_id")
    inventory_models = (
        await _comfyui_inventory_models()
        if driver_id == COMFYUI_VIDEO_DRIVER_ID
        else await _inventory_models()
    )
    model = next((
        item for item in inventory_models
        if item.get("model_id") == provider["model_id"]
    ), None)
    if not isinstance(model, dict):
        return {
            "ready": False,
            "driver_id": driver_id,
            "package_ready": False,
            "runtime_ready": False,
            "reason_code": "VIDEO_MODEL_UNAVAILABLE",
        }
    if driver_id is None:
        driver_registry = getattr(
            request.app.state, "video_generation_execution_registry", None
        )
        candidates = (
            driver_registry.inventory_candidate_driver_ids(model)
            if isinstance(driver_registry, VideoGenerationExecutionRegistry)
            else ()
        )
        if len(candidates) > 1:
            return {
                "ready": False, "driver_id": None,
                "candidate_driver_ids": list(candidates),
                "package_ready": False, "runtime_ready": False,
                "reason_code": "VIDEO_DRIVER_AMBIGUOUS",
            }
        if len(candidates) == 1:
            driver_id = candidates[0]
    if driver_id == COMFYUI_VIDEO_DRIVER_ID:
        resolver = getattr(
            request.app.state, "comfyui_video_readiness_resolver", None
        )
        if not callable(resolver):
            return {
                "ready": False, "driver_id": COMFYUI_VIDEO_DRIVER_ID,
                "package_ready": False, "runtime_ready": False,
                "reason_code": "COMFYUI_VIDEO_READINESS_UNAVAILABLE",
            }
        driver_registry = getattr(
            request.app.state, "video_generation_execution_registry", None
        )
        descriptor = (
            driver_registry.descriptor(COMFYUI_VIDEO_DRIVER_ID)
            if isinstance(driver_registry, VideoGenerationExecutionRegistry)
            else None
        )
        if descriptor is None:
            return {
                "ready": False, "driver_id": COMFYUI_VIDEO_DRIVER_ID,
                "package_ready": False, "runtime_ready": False,
                "reason_code": "VIDEO_DRIVER_NOT_REGISTERED",
            }
        try:
            readiness = resolver(model)
            if inspect.isawaitable(readiness):
                readiness = await readiness
        except Exception:
            logger.exception("ComfyUI video readiness resolution failed")
            readiness = None
        ready_claim_valid = (
            isinstance(readiness, dict)
            and readiness.get("ready") is True
            and readiness.get("package_ready") is True
            and readiness.get("runtime_ready") is True
            and readiness.get("runtime_id") == descriptor.runtime_id
            and readiness.get("architecture") == model.get("architecture")
            and isinstance(readiness.get("model_fingerprint"), str)
            and len(readiness["model_fingerprint"]) == 64
            and all(char in "0123456789abcdef" for char in readiness["model_fingerprint"])
            and isinstance(readiness.get("runtime_fingerprint"), str)
            and len(readiness["runtime_fingerprint"]) == 64
            and all(char in "0123456789abcdef" for char in readiness["runtime_fingerprint"])
        )
        selected_mode = readiness.get("mode") if isinstance(readiness, dict) else None
        mode_supported = (
            isinstance(selected_mode, str)
            and bool(selected_mode)
            and selected_mode == selected_mode.strip()
            and (
                "*" in descriptor.modes
                or selected_mode in descriptor.modes
            )
        )
        preflight = (
            readiness.get("driver_preflight")
            if isinstance(readiness, dict) else None
        )
        parameter_descriptors = (
            preflight.get("parameters") if isinstance(preflight, dict) else None
        )
        parameter_names = [
            item.get("name")
            for item in parameter_descriptors
            if isinstance(item, dict)
        ] if isinstance(parameter_descriptors, list) else []
        parameter_descriptors_valid = (
            isinstance(parameter_descriptors, list)
            and len(parameter_descriptors) <= 128
            and len(parameter_names) == len(parameter_descriptors)
            and all(
                isinstance(name, str)
                and bool(name)
                and name == name.strip()
                and len(name) <= 128
                for name in parameter_names
            )
            and len(set(parameter_names)) == len(parameter_names)
            and (
                descriptor.parameter_names == ("*",)
                or set(parameter_names).issubset(descriptor.parameter_names)
            )
        )
        advertised_modes = (
            readiness.get("modes") if isinstance(readiness, dict) else None
        )
        advertised_modes_valid = (
            "modes" not in readiness
            if isinstance(readiness, dict)
            else False
        ) or (
            isinstance(advertised_modes, list)
            and 1 <= len(advertised_modes) <= 32
            and all(
                isinstance(mode, str)
                and bool(mode)
                and mode == mode.strip()
                and ("*" in descriptor.modes or mode in descriptor.modes)
                for mode in advertised_modes
            )
            and selected_mode in advertised_modes
        )
        if (
            not isinstance(readiness, dict)
            or type(readiness.get("ready")) is not bool
            or readiness.get("driver_id") != COMFYUI_VIDEO_DRIVER_ID
            or (
                readiness.get("ready") is True
                and (
                    not mode_supported
                    or not isinstance(preflight, dict)
                    or not isinstance(preflight.get("title"), str)
                    or not preflight["title"].strip()
                    or preflight.get("mode") != selected_mode
                    or not isinstance(preflight.get("summary"), str)
                    or not preflight["summary"].strip()
                    or not parameter_descriptors_valid
                    or not advertised_modes_valid
                )
            )
            or (
                readiness.get("reason_code") is not None
                and not isinstance(readiness.get("reason_code"), str)
            )
            or (readiness.get("ready") is True and not ready_claim_valid)
        ):
            return {
                "ready": False, "driver_id": COMFYUI_VIDEO_DRIVER_ID,
                "package_ready": False, "runtime_ready": False,
                "reason_code": "COMFYUI_VIDEO_READINESS_RESPONSE_INVALID",
            }
        allowed = {
            "ready", "driver_id", "architecture", "mode", "modes",
            "package_ready", "runtime_ready", "runtime_id", "runtime_version",
            "model_fingerprint", "runtime_fingerprint", "driver_preflight",
            "reason_code",
        }
        return {key: value for key, value in readiness.items() if key in allowed}
    if driver_id == WAN_DRIVER_ID:
        try:
            model_resolution = await asyncio.to_thread(
                resolve_wan_video_model, model, storage.model_root
            )
        except (OSError, RuntimeError, ValueError) as exc:
            return {
                "ready": False, "driver_id": WAN_DRIVER_ID,
                "package_ready": False, "runtime_ready": False,
                "reason_code": getattr(exc, "code", "WAN_MODEL_PACKAGE_UNAVAILABLE"),
            }
        if not model_resolution.ready:
            return {
                "ready": False, "driver_id": WAN_DRIVER_ID,
                "package_ready": False, "runtime_ready": False,
                "reason_code": model_resolution.reason_code or "VIDEO_MODEL_NOT_READY",
            }

        driver_registry = getattr(
            request.app.state, "video_generation_execution_registry", None
        )
        if not isinstance(driver_registry, VideoGenerationExecutionRegistry):
            return {
                "ready": False, "driver_id": WAN_DRIVER_ID,
                "package_ready": True, "runtime_ready": False,
                "reason_code": "VIDEO_DRIVER_REGISTRY_UNAVAILABLE",
            }
        if driver_registry.descriptor(WAN_DRIVER_ID) is None:
            return {
                "ready": False, "driver_id": WAN_DRIVER_ID,
                "package_ready": True, "runtime_ready": False,
                "reason_code": "VIDEO_DRIVER_NOT_REGISTERED",
            }

        runtime_resolver = getattr(
            request.app.state, "video_runtime_compatibility_resolver", None
        )
        if runtime_resolver is None or not callable(
            getattr(runtime_resolver, "resolve", None)
        ):
            return {
                "ready": False, "driver_id": WAN_DRIVER_ID,
                "package_ready": True, "runtime_ready": False,
                "reason_code": "VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
            }
        try:
            runtime_resolution = runtime_resolver.resolve(
                model=model_resolution,
                driver_id=WAN_DRIVER_ID,
                mode=WAN_MODE,
                host_target=WAN_PLATFORM_TARGET,
            )
        except (TypeError, ValueError):
            return {
                "ready": False, "driver_id": WAN_DRIVER_ID,
                "package_ready": True, "runtime_ready": False,
                "reason_code": "VIDEO_RUNTIME_RESOLUTION_FAILED",
            }
        if not getattr(runtime_resolution, "ready", False):
            return {
                "ready": False, "driver_id": WAN_DRIVER_ID,
                "architecture": model_resolution.model.architecture,
                "mode": WAN_MODE,
                "package_ready": True, "runtime_ready": False,
                "reason_code": getattr(runtime_resolution, "reason_code", None)
                or "VIDEO_RUNTIME_NOT_QUALIFIED",
            }
        runtime_identity = getattr(runtime_resolution, "runtime", None)
        if (
            not isinstance(runtime_identity, VideoRuntimeIdentity)
            or runtime_identity.runtime_id != WAN_RUNTIME_ID
            or runtime_identity.target != WAN_PLATFORM_TARGET
        ):
            return {
                "ready": False, "driver_id": WAN_DRIVER_ID,
                "architecture": model_resolution.model.architecture,
                "mode": WAN_MODE,
                "package_ready": True, "runtime_ready": False,
                "reason_code": "VIDEO_RUNTIME_IDENTITY_UNAVAILABLE",
            }
        return {
            "ready": True, "driver_id": WAN_DRIVER_ID,
            "architecture": model_resolution.model.architecture,
            "mode": WAN_MODE, "modes": [WAN_MODE],
            "package_ready": True, "runtime_ready": True,
            "runtime_id": runtime_identity.runtime_id,
            "runtime_version": runtime_identity.version,
            "model_fingerprint": model_resolution.manifest_fingerprint,
            "runtime_fingerprint": runtime_identity.candidate_fingerprint,
            "driver_preflight": {
                "title": "Wan T2V",
                "mode": WAN_MODE,
                "summary": (
                    "Prompt-only text-to-video. macOS arm64 CPU and the exact "
                    "active signed stable-diffusion.cpp Runtime are required."
                ),
                "parameters": [],
            },
            "reason_code": None,
        }

    if driver_id is None:
        return {
            "ready": False, "driver_id": None,
            "package_ready": False, "runtime_ready": False,
            "reason_code": "VIDEO_DRIVER_UNAVAILABLE",
        }
    if driver_id != COGVIDEOX_DRIVER_ID:
        driver_registry = getattr(
            request.app.state, "video_generation_execution_registry", None
        )
        descriptor = (
            driver_registry.descriptor(driver_id)
            if isinstance(driver_registry, VideoGenerationExecutionRegistry)
            else None
        )
        return {
            "ready": False,
            "driver_id": driver_id,
            "package_ready": False,
            "runtime_ready": False,
            "reason_code": (
                "VIDEO_DRIVER_READINESS_UNAVAILABLE"
                if descriptor is not None
                else "VIDEO_DRIVER_NOT_REGISTERED"
            ),
        }
    try:
        model_resolution = await asyncio.to_thread(
            resolve_cogvideox_video_model, model, storage.model_root
        )
    except (CogVideoXModelPackageError, OSError, RuntimeError, ValueError) as exc:
        return {
            "ready": False, "driver_id": COGVIDEOX_DRIVER_ID,
            "package_ready": False, "runtime_ready": False,
            "reason_code": getattr(exc, "code", "COGVIDEOX_MODEL_PACKAGE_UNAVAILABLE"),
        }
    if not model_resolution.ready:
        return {
            "ready": False, "driver_id": COGVIDEOX_DRIVER_ID,
            "package_ready": False, "runtime_ready": False,
            "reason_code": model_resolution.reason_code or "VIDEO_MODEL_NOT_READY",
        }

    driver_registry = getattr(
        request.app.state, "video_generation_execution_registry", None
    )
    if not isinstance(driver_registry, VideoGenerationExecutionRegistry):
        return {
            "ready": False, "driver_id": COGVIDEOX_DRIVER_ID,
            "package_ready": True, "runtime_ready": False,
            "reason_code": "VIDEO_DRIVER_REGISTRY_UNAVAILABLE",
        }
    if driver_registry.descriptor(COGVIDEOX_DRIVER_ID) is None:
        return {
            "ready": False, "driver_id": COGVIDEOX_DRIVER_ID,
            "package_ready": True, "runtime_ready": False,
            "reason_code": "VIDEO_DRIVER_NOT_REGISTERED",
        }
    runtime_resolver = getattr(
        request.app.state, "video_runtime_compatibility_resolver", None
    )
    if runtime_resolver is None or not callable(getattr(runtime_resolver, "resolve", None)):
        return {
            "ready": False, "driver_id": COGVIDEOX_DRIVER_ID,
            "package_ready": True, "runtime_ready": False,
            "reason_code": "VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
        }
    try:
        runtime_resolution = runtime_resolver.resolve(
            model=model_resolution,
            driver_id=COGVIDEOX_DRIVER_ID,
            mode=COGVIDEOX_MODE,
            host_target=COGVIDEOX_PLATFORM_TARGET,
        )
    except (TypeError, ValueError):
        return {
            "ready": False, "driver_id": COGVIDEOX_DRIVER_ID,
            "package_ready": True, "runtime_ready": False,
            "reason_code": "VIDEO_RUNTIME_RESOLUTION_FAILED",
        }
    if not getattr(runtime_resolution, "ready", False):
        return {
            "ready": False, "driver_id": COGVIDEOX_DRIVER_ID,
            "architecture": "cogvideox_t2v", "mode": COGVIDEOX_MODE,
            "package_ready": True, "runtime_ready": False,
            "reason_code": getattr(runtime_resolution, "reason_code", None)
            or "VIDEO_RUNTIME_NOT_QUALIFIED",
        }
    runtime_identity = getattr(runtime_resolution, "runtime", None)
    if (
        not isinstance(runtime_identity, VideoRuntimeIdentity)
        or runtime_identity.runtime_id != COGVIDEOX_RUNTIME_ID
    ):
        return {
            "ready": False, "driver_id": COGVIDEOX_DRIVER_ID,
            "architecture": "cogvideox_t2v", "mode": COGVIDEOX_MODE,
            "package_ready": True, "runtime_ready": False,
            "reason_code": "VIDEO_RUNTIME_IDENTITY_UNAVAILABLE",
        }
    return {
        "ready": True, "driver_id": COGVIDEOX_DRIVER_ID,
        "architecture": "cogvideox_t2v", "mode": COGVIDEOX_MODE,
        "package_ready": True, "runtime_ready": True,
        "runtime_id": runtime_identity.runtime_id,
        "runtime_version": runtime_identity.version,
        "model_fingerprint": model_resolution.manifest_fingerprint,
        "runtime_fingerprint": runtime_identity.candidate_fingerprint,
        "driver_preflight": {
            "title": "CogVideoX T2V",
            "mode": COGVIDEOX_MODE,
            "summary": (
                "Prompt-only text-to-video. Linux x86_64 generic CUDA and the exact "
                "active signed Diffusers Runtime are required. Output is MP4."
            ),
            "parameters": list(COGVIDEOX_PARAMETER_SCHEMA),
        },
        "reason_code": None,
    }


    driver_registry = getattr(
        request.app.state, "video_generation_execution_registry", None
    )
    if driver_id is None:
        return {
            "ready": False, "driver_id": None,
            "package_ready": False, "runtime_ready": False,
            "reason_code": "VIDEO_DRIVER_UNAVAILABLE",
        }
    if not isinstance(driver_registry, VideoGenerationExecutionRegistry):
        return {
            "ready": False, "driver_id": driver_id,
            "package_ready": False, "runtime_ready": False,
            "reason_code": "VIDEO_DRIVER_REGISTRY_UNAVAILABLE",
        }
    return await driver_registry.resolve_readiness(driver_id, model)


@router.post("/providers", status_code=201)
async def add_video_provider(payload: AddVideoProviderPayload, request: Request):
    storage = _storage()
    model = next((
        item for item in await (
            _comfyui_inventory_models()
            if payload.driver_id == COMFYUI_VIDEO_DRIVER_ID
            else _inventory_models()
        )
        if item.get("model_id") == payload.model_id
    ), None)
    if model is None:
        raise _error(404, "VIDEO_MODEL_NOT_FOUND", "This video model is not in the local inventory.")

    if payload.driver_id == COMFYUI_VIDEO_DRIVER_ID:
        driver_registry = getattr(
            request.app.state, "video_generation_execution_registry", None
        )
        descriptor = (
            driver_registry.descriptor(COMFYUI_VIDEO_DRIVER_ID)
            if isinstance(driver_registry, VideoGenerationExecutionRegistry)
            else None
        )
        factory = getattr(request.app.state, "comfyui_video_request_factory", None)
        readiness_resolver = getattr(
            request.app.state, "comfyui_video_readiness_resolver", None
        )
        architecture = model.get("architecture")
        model_format = model.get("format")
        if (
            descriptor is None
            or not callable(factory)
            or not callable(readiness_resolver)
            or not isinstance(architecture, str) or not architecture.strip()
            or not isinstance(model_format, str) or not model_format.strip()
            or model.get("task") != "video_generation"
        ):
            raise _error(
                409, "COMFYUI_VIDEO_MODEL_NOT_ADMITTED",
                "The model lacks an exact video capability declaration or the ComfyUI model, Runtime and readiness resolvers are unavailable.",
            )
        driver_id = COMFYUI_VIDEO_DRIVER_ID
        display_name = str(model.get("display_name") or model["model_id"])
    elif payload.driver_id is not None:
        raise _error(
            409, "VIDEO_PROVIDER_DRIVER_UNSUPPORTED",
            "The requested application-owned video Driver is not available for Provider registration.",
        )
    else:
        driver_registry = getattr(
            request.app.state, "video_generation_execution_registry", None
        )
        candidate_driver_ids = (
            driver_registry.inventory_candidate_driver_ids(model)
            if isinstance(driver_registry, VideoGenerationExecutionRegistry)
            else ()
        )
        if len(candidate_driver_ids) == 1:
            # Adding a Provider records user intent and a Driver candidate only.
            # Exact package/component and Runtime readiness are resolved separately.
            driver_id = candidate_driver_ids[0]
            display_name = str(
                model.get("display_name")
                or payload.model_id.rsplit(":", 1)[-1].removesuffix(".gguf")
            )
        elif len(candidate_driver_ids) > 1:
            raise _error(
                409, "VIDEO_DRIVER_AMBIGUOUS",
                "More than one registered Driver recognizes this model metadata; "
                "Provider registration is blocked until the candidate is unambiguous.",
            )
        elif "video-generation" in model.get("detected_capabilities", []):
            # Unsupported or unrecognized video models remain visible as blocked
            # Providers; a null Driver is never an execution candidate.
            driver_id = None
            display_name = str(model.get("display_name") or payload.model_id)
        else:
            raise _error(
                409, "VIDEO_MODEL_UNSUPPORTED",
                "The selected inventory model does not declare video-generation capability.",
            )

    try:
        return _store(storage).add(
            payload.model_id, display_name, driver_id=driver_id
        )
    except VideoGenerationProviderError as exc:
        raise _error(503, str(exc).upper(), "Could not save the video Provider.") from exc


@router.patch("/providers/{provider_id}")
async def set_video_provider_enabled(provider_id: str, payload: EnableVideoProviderPayload):
    provider = _store(_storage()).set_enabled(provider_id, payload.enabled)
    if provider is None:
        raise _error(404, "VIDEO_PROVIDER_NOT_FOUND", "Video Provider not found.")
    return provider


@router.delete("/providers/{provider_id}", status_code=204)
async def remove_video_provider(provider_id: str):
    if not _store(_storage()).remove(provider_id):
        raise _error(404, "VIDEO_PROVIDER_NOT_FOUND", "Video Provider not found.")
    return Response(status_code=204)
