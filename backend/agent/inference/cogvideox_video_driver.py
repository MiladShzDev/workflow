"""CogVideoX / Diffusers Driver for the universal video execution contract.

Only local, manifest-resolved CogVideoX T2V packages on Linux x86_64 CUDA
are declared. Runtime installation and activation remain UMRMP-owned.
"""
from __future__ import annotations

import asyncio
import inspect
import os
import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr

from agent.inference.diffusers_video_runtime_adapter import (
    DiffusersVideoGenerationAdapter,
    DiffusersVideoRuntimeError,
)
from agent.inference.managed_storage import ManagedInferenceStorage
from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistry,
    ManagedRuntimeRegistryError,
)
from agent.inference.video_driver_readiness import resolve_video_driver_readiness
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoExecutionResult,
    VideoGenerationDriverDescriptor,
    VideoGenerationProductResult,
    VideoGenerationRequestBuildContext,
    VideoRuntimeIdentity,
)

COGVIDEOX_DRIVER_ID = "cogvideox-diffusers"
COGVIDEOX_RUNTIME_ID = "diffusers"
COGVIDEOX_ARCHITECTURE = "cogvideox_t2v"
COGVIDEOX_MODE = "text_to_video"
COGVIDEOX_PARAMETER_DEFAULTS = {
    "num_frames": 49,
    "num_inference_steps": 25,
    "guidance_scale": 6.0,
    "fps": 8,
    "seed": 0,
}
COGVIDEOX_PARAMETER_SCHEMA = (
    {"name": "num_frames", "label": "Frame count", "type": "integer", "default": 49, "minimum": 9, "maximum": 49, "step": 4},
    {"name": "num_inference_steps", "label": "Inference steps", "type": "integer", "default": 25, "minimum": 1, "maximum": 50, "step": 1},
    {"name": "guidance_scale", "label": "Guidance scale", "type": "number", "default": 6.0, "minimum": 1.0, "maximum": 10.0, "step": 0.1},
    {"name": "fps", "label": "Frames per second", "type": "integer", "default": 8, "minimum": 1, "maximum": 16, "step": 1},
    {"name": "seed", "label": "Seed", "type": "integer", "default": 0, "minimum": 0, "maximum": 2147483647, "step": 1},
)

class GenerateCogVideoXPayload(BaseModel):
    """Strict CogVideoX Product request schema owned by its Driver."""

    model_config = ConfigDict(extra="forbid", strict=True)

    provider_id: StrictStr = Field(min_length=1, max_length=128)
    model_id: StrictStr = Field(min_length=1, max_length=512)
    prompt: StrictStr = Field(
        min_length=1, max_length=DiffusersVideoGenerationAdapter.MAX_PROMPT_CHARS
    )
    request_id: StrictStr = Field(min_length=1, max_length=128)
    conversation_id: StrictStr = Field(min_length=1, max_length=128)
    expected_model_fingerprint: StrictStr = Field(
        min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$"
    )
    expected_runtime_fingerprint: StrictStr = Field(
        min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$"
    )
    num_frames: StrictInt = Field(
        default=COGVIDEOX_PARAMETER_DEFAULTS["num_frames"], ge=9, le=49
    )
    num_inference_steps: StrictInt = Field(
        default=COGVIDEOX_PARAMETER_DEFAULTS["num_inference_steps"], ge=1, le=50
    )
    guidance_scale: float = Field(
        default=COGVIDEOX_PARAMETER_DEFAULTS["guidance_scale"],
        ge=1.0, le=10.0, allow_inf_nan=False,
    )
    fps: StrictInt = Field(default=COGVIDEOX_PARAMETER_DEFAULTS["fps"], ge=1, le=16)
    seed: StrictInt = Field(
        default=COGVIDEOX_PARAMETER_DEFAULTS["seed"], ge=0, le=2**31 - 1
    )

    def contract_violation(self) -> tuple[str, str] | None:
        """Cross-field rule that field bounds cannot express."""
        if (self.num_frames - 1) % 4:
            return (
                "INVALID_COGVIDEOX_FRAME_COUNT",
                "CogVideoX frame count must be 9..49 and satisfy (frames - 1) % 4 == 0.",
            )
        return None


class _CogVideoXProductParameters(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    num_frames: StrictInt = Field(
        default=COGVIDEOX_PARAMETER_DEFAULTS["num_frames"], ge=9, le=49
    )
    num_inference_steps: StrictInt = Field(
        default=COGVIDEOX_PARAMETER_DEFAULTS["num_inference_steps"], ge=1, le=50
    )
    guidance_scale: float = Field(
        default=COGVIDEOX_PARAMETER_DEFAULTS["guidance_scale"],
        ge=1.0, le=10.0, allow_inf_nan=False,
    )
    fps: StrictInt = Field(default=COGVIDEOX_PARAMETER_DEFAULTS["fps"], ge=1, le=16)
    seed: StrictInt = Field(
        default=COGVIDEOX_PARAMETER_DEFAULTS["seed"], ge=0, le=2**31 - 1
    )


COGVIDEOX_HOST_TARGET = RuntimeInferenceHostTarget(
    "linux", "x86_64", "generic", "cuda"
)
COGVIDEOX_PLATFORM_TARGET = PlatformTarget(
    "linux", "x86_64", "cuda", "generic"
)
_REVISION = re.compile(r"[0-9a-f]{40}\Z")


def resolve_cogvideox_runtime_executable(
    storage: ManagedInferenceStorage,
    expected_runtime: VideoRuntimeIdentity,
) -> Path:
    """Resolve the exact active Diffusers Python entrypoint from managed state."""
    if (
        not isinstance(storage, ManagedInferenceStorage)
        or not isinstance(expected_runtime, VideoRuntimeIdentity)
        or expected_runtime.runtime_id != COGVIDEOX_RUNTIME_ID
        or expected_runtime.target != COGVIDEOX_PLATFORM_TARGET
    ):
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="COGVIDEOX_RUNTIME_IDENTITY_INVALID",
        )
    try:
        records = ManagedRuntimeRegistry(storage.app_state_root).list()
    except (ManagedRuntimeRegistryError, OSError, ValueError) as exc:
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="RUNTIME_REGISTRY_UNAVAILABLE",
        ) from exc
    record = next((
        item for item in records
        if item.runtime_id == COGVIDEOX_RUNTIME_ID
        and item.active
        and item.target == COGVIDEOX_PLATFORM_TARGET
    ), None)
    if record is None:
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="COGVIDEOX_RUNTIME_NOT_ACTIVE",
        )
    if (
        record.version != expected_runtime.version
        or record.target != expected_runtime.target
        or record.candidate_fingerprint != expected_runtime.candidate_fingerprint
        or record.package_sha256 != expected_runtime.package_sha256
        or record.manifest_sequence != expected_runtime.manifest_sequence
        or record.manifest_sha256 != expected_runtime.manifest_sha256
    ):
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="COGVIDEOX_RUNTIME_IDENTITY_CHANGED",
        )
    relative = f"{record.package_directory}/{record.entrypoint}"
    parts = relative.split("/")
    if (
        not relative
        or relative.startswith("/")
        or "\\\\" in relative
        or any(part in {"", ".", ".."} for part in parts)
    ):
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="COGVIDEOX_RUNTIME_PATH_INVALID",
        )
    candidate = storage.runtime_root.joinpath(*parts)
    cursor = storage.runtime_root
    for part in parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="COGVIDEOX_RUNTIME_PATH_INVALID",
            )
    try:
        resolved = candidate.resolve(strict=True)
        root = storage.runtime_root.resolve(strict=True)
        if (
            not resolved.is_relative_to(root)
            or not resolved.is_file()
            or not os.access(resolved, os.X_OK)
        ):
            raise OSError("runtime_entrypoint_invalid")
    except (OSError, RuntimeError, ValueError) as exc:
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
            reason_code="COGVIDEOX_RUNTIME_UNAVAILABLE",
        ) from exc
    return resolved


class CogVideoXDiffusersVideoDriver:
    """Application-owned, offline-only CogVideoX T2V Driver."""

    runtime_id = COGVIDEOX_RUNTIME_ID
    MAX_PROMPT_CHARS = DiffusersVideoGenerationAdapter.MAX_PROMPT_CHARS
    MAX_TIMEOUT_SECONDS = DiffusersVideoGenerationAdapter.MAX_TIMEOUT_SECONDS

    def __init__(
        self,
        *,
        adapter: DiffusersVideoGenerationAdapter | None = None,
        runtime_executable_resolver: Callable[[VideoRuntimeIdentity], Path] | None = None,
        model_resolver: Callable[[Mapping[str, Any]], Any] | None = None,
        runtime_resolver_provider: Callable[[], Any] | None = None,
    ) -> None:
        self.descriptor = VideoGenerationDriverDescriptor(
            driver_id=COGVIDEOX_DRIVER_ID,
            runtime_id=COGVIDEOX_RUNTIME_ID,
            architectures=(COGVIDEOX_ARCHITECTURE,),
            tasks=("video_generation",),
            modes=(COGVIDEOX_MODE,),
            artifact_formats=("safetensors",),
            artifact_roles=("primary_model",),
            host_targets=(COGVIDEOX_HOST_TARGET,),
            parameter_names=(
                "num_frames", "num_inference_steps", "guidance_scale", "fps", "seed",
            ),
            required_runtime_capabilities=("video_generation",),
            required_compute_capabilities=("video.backend.cuda",),
        )
        if runtime_executable_resolver is not None and not callable(
            runtime_executable_resolver
        ):
            raise TypeError("cogvideox_runtime_executable_resolver_invalid")
        self._adapter = adapter or DiffusersVideoGenerationAdapter()
        self._runtime_executable_resolver = runtime_executable_resolver
        if model_resolver is not None and not callable(model_resolver):
            raise TypeError("cogvideox_model_resolver_invalid")
        if (
            runtime_resolver_provider is not None
            and not callable(runtime_resolver_provider)
        ):
            raise TypeError("cogvideox_runtime_resolver_provider_invalid")
        self._model_resolver = model_resolver
        self._runtime_resolver_provider = runtime_resolver_provider

    def build_product_payload(
        self,
        common: Mapping[str, Any],
        parameters: Mapping[str, Any],
    ) -> GenerateCogVideoXPayload:
        """Validate and construct the strict CogVideoX Product request owned by this Driver."""
        if not isinstance(common, Mapping) or not isinstance(parameters, Mapping):
            raise TypeError("cogvideox_product_request_context_invalid")
        if set(common).intersection(parameters):
            raise ValueError("cogvideox_product_request_context_collision")
        return GenerateCogVideoXPayload.model_validate({**common, **parameters})

    async def execute_product(
        self, payload: GenerateCogVideoXPayload, request_context: Any,
    ) -> Mapping[str, Any]:
        """Run the CogVideoX Product lifecycle through this registered Driver instance."""
        from agent.inference.cogvideox_video_product import (
            execute_cogvideox_product_generation,
        )
        from agent.inference.video_generation_product_orchestration import (
            VideoGenerationProductError,
            VideoGenerationProductRequestContext,
        )

        if (
            not isinstance(request_context, VideoGenerationProductRequestContext)
            or request_context.product_dependencies is None
        ):
            raise VideoGenerationProductError(
                503,
                "VIDEO_PRODUCT_DEPENDENCIES_UNAVAILABLE",
                "The application-owned video Product dependencies are unavailable.",
            )
        return await execute_cogvideox_product_generation(
            payload,
            request_context,
            dependencies=request_context.product_dependencies,
        )

    async def resolve_product_model(self, inventory_model: Mapping[str, Any]):
        """Resolve this Driver's exact verified package for managed Product execution."""
        if not isinstance(inventory_model, Mapping):
            raise TypeError("cogvideox_product_model_inventory_invalid")
        if not callable(self._model_resolver):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.MODEL_UNAVAILABLE,
                reason_code="COGVIDEOX_MODEL_RESOLVER_UNAVAILABLE",
            )
        return await asyncio.to_thread(self._model_resolver, inventory_model)

    async def resolve_product_runtime(self, model_resolution: Any):
        """Resolve this Driver's exact signed Runtime and host readiness."""
        if not getattr(model_resolution, "ready", False):
            raise ValueError("cogvideox_product_model_not_ready")
        if not callable(self._runtime_resolver_provider):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
            )
        runtime_resolver = self._runtime_resolver_provider()
        resolve = getattr(runtime_resolver, "resolve", None)
        if not callable(resolve):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
            )
        result = resolve(
            model=model_resolution,
            driver_id=self.descriptor.driver_id,
            mode=self.descriptor.modes[0],
            host_target=COGVIDEOX_PLATFORM_TARGET,
        )
        if inspect.isawaitable(result):
            result = await result
        return result

    async def resolve_readiness(
        self, inventory_model: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        """Resolve CogVideoX package and signed Runtime readiness for Provider preflight."""
        return await resolve_video_driver_readiness(
            driver_id=COGVIDEOX_DRIVER_ID,
            runtime_id=COGVIDEOX_RUNTIME_ID,
            architecture=COGVIDEOX_ARCHITECTURE,
            mode=COGVIDEOX_MODE,
            platform_target=COGVIDEOX_PLATFORM_TARGET,
            inventory_model=inventory_model,
            model_resolver=self._model_resolver,
            runtime_resolver_provider=self._runtime_resolver_provider,
            preflight={
                "title": "CogVideoX T2V",
                "mode": COGVIDEOX_MODE,
                "summary": (
                    "Prompt-only text-to-video. Linux x86_64 generic CUDA and the exact "
                    "active signed Diffusers Runtime are required. Output is MP4."
                ),
                "parameters": list(COGVIDEOX_PARAMETER_SCHEMA),
                "output_formats": ["mp4"],
            },
        )

    @staticmethod
    def matches_inventory_model(model: Mapping[str, object]) -> bool:
        """Recognize a pinned CogVideoX T2V inventory candidate without package I/O."""
        if not isinstance(model, Mapping) or model.get("format") != "safetensors":
            return False
        metadata = model.get("model_metadata")
        if not isinstance(metadata, Mapping):
            return False
        architectures = metadata.get("architectures")
        pipeline_tag = metadata.get("pipeline_tag")
        model_id = model.get("model_id")
        return (
            isinstance(model_id, str)
            and "@" in model_id
            and _REVISION.fullmatch(model_id.rsplit("@", 1)[-1]) is not None
            and metadata.get("metadata_source") == "hugging_face_pinned_revision"
            and isinstance(architectures, list)
            and "CogVideoXTransformer3DModel" in architectures
            and isinstance(pipeline_tag, str)
            and pipeline_tag in {"text-to-video", "text_to_video"}
        )

    def normalize_product_parameters(
        self, parameters: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        if not isinstance(parameters, Mapping):
            raise TypeError("cogvideox_product_parameters_invalid")
        try:
            validated = _CogVideoXProductParameters.model_validate(dict(parameters))
        except (TypeError, ValueError) as exc:
            raise ValueError("cogvideox_product_parameters_invalid") from exc
        # Cross-field frame-sequence validation belongs to Product
        # orchestration so it can preserve the stable typed HTTP error contract.
        return validated.model_dump()

    def build_execution_request(
        self, context: VideoGenerationRequestBuildContext,
    ) -> VideoExecutionRequest:
        if not isinstance(context, VideoGenerationRequestBuildContext):
            raise TypeError("cogvideox_product_request_context_invalid")
        return VideoExecutionRequest(
            request_id=context.request_id,
            runtime_id=self.descriptor.runtime_id,
            host_target=self.descriptor.host_targets[0],
            model=context.model,
            mode=self.descriptor.modes[0],
            prompt=context.prompt,
            parameters=context.parameters,
            artifacts=context.artifacts,
            timeout_seconds=context.timeout_seconds,
            runtime_identity=context.runtime_identity,
            progress_callback=context.progress_callback,
        )

    def finalize_product_result(
        self, request: VideoExecutionRequest, result: VideoExecutionResult,
        generation_profile: Mapping[str, Any],
    ) -> VideoGenerationProductResult:
        if not self.supports(request) or result.driver_id != self.descriptor.driver_id:
            raise ValueError("cogvideox_product_result_provenance_invalid")
        profile = dict(generation_profile)
        profile.update({
            "native_width": result.width,
            "native_height": result.height,
            "fps": int(result.fps),
            "frame_count": result.frame_count,
            "duration_seconds": result.frame_count / result.fps,
        })
        return VideoGenerationProductResult(
            data=result.data, media_type=result.media_type,
            width=result.width, height=result.height, frame_count=result.frame_count,
            fps=result.fps, duration_seconds=result.frame_count / result.fps,
            generation_profile=profile,
            diagnostics=dict(result.diagnostics or {}),
        )

    def supports(self, request: VideoExecutionRequest) -> bool:
        if not isinstance(request, VideoExecutionRequest):
            return False
        if (
            request.runtime_id != COGVIDEOX_RUNTIME_ID
            or request.model.architecture != COGVIDEOX_ARCHITECTURE
            or request.model.task != "video_generation"
            or request.model.artifact_format != "safetensors"
            or not _REVISION.fullmatch(request.model.revision)
            or request.mode != COGVIDEOX_MODE
            or request.host_target != COGVIDEOX_HOST_TARGET
            or request.runtime_identity is None
            or request.runtime_identity.runtime_id != COGVIDEOX_RUNTIME_ID
            or request.runtime_identity.target != COGVIDEOX_PLATFORM_TARGET
            or self._runtime_executable_resolver is None
            or len(request.artifacts) != 1
            or request.artifacts[0].role != "primary_model"
            or request.artifacts[0].path.suffix != ".safetensors"
            or request.artifacts[0].package_root is None
            or not request.artifacts[0].package_root.is_dir()
            or set(request.parameters) - set(self.descriptor.parameter_names)
        ):
            return False
        try:
            DiffusersVideoGenerationAdapter._validate_options(
                request.prompt, dict(request.parameters)
            )
        except (DiffusersVideoRuntimeError, TypeError, ValueError):
            return False
        return True

    async def execute(self, request: VideoExecutionRequest) -> VideoExecutionResult:
        if not self.supports(request):
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.TASK_UNSUPPORTED)
        runtime_identity = request.runtime_identity
        if runtime_identity is None or self._runtime_executable_resolver is None:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="COGVIDEOX_RUNTIME_IDENTITY_UNAVAILABLE",
            )
        executable = self._runtime_executable_resolver(runtime_identity)
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.is_symlink()
            or not executable.is_file()
            or not os.access(executable, os.X_OK)
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="COGVIDEOX_RUNTIME_EXECUTABLE_UNAVAILABLE",
            )
        artifact = request.artifacts[0]
        if artifact.package_root is None:
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.MODEL_UNAVAILABLE)
        try:
            generated = await self._adapter.generate_video(
                executable=executable,
                model_path=artifact.package_root,
                prompt=request.prompt,
                options=dict(request.parameters),
                timeout_seconds=min(request.timeout_seconds, self.MAX_TIMEOUT_SECONDS),
            )
        except DiffusersVideoRuntimeError as exc:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.EXECUTION_FAILED,
                reason_code=exc.code,
            ) from exc
        return VideoExecutionResult(
            runtime_id=request.runtime_id,
            model=request.model,
            media_type=generated["media_type"],
            data=generated["bytes"],
            width=generated["width"],
            height=generated["height"],
            frame_count=generated["frame_count"],
            fps=generated["fps"],
            driver_id=self.descriptor.driver_id,
            host_target=request.host_target,
            artifact_fingerprint=request.artifact_fingerprint,
            diagnostics={
                "output_inspection": generated["inspection"],
                "duration_seconds": generated["duration_seconds"],
                "effective_settings": {
                    "num_frames": generated["frame_count"],
                    "num_inference_steps": request.parameters.get(
                        "num_inference_steps", 25
                    ),
                    "guidance_scale": request.parameters.get(
                        "guidance_scale", 6.0
                    ),
                    "fps": generated["fps"],
                    "seed": request.parameters.get("seed", 0),
                },
            },
            runtime_identity=runtime_identity,
        )
