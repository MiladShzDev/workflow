"""Trusted API bridge for catalog-driven ComfyUI video requests."""
from __future__ import annotations

import inspect
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
)

from agent.inference.video_generation_execution_contract import VideoExecutionRequest

COMFYUI_VIDEO_DRIVER_ID = "comfyui-universal-video"


class ComfyUIVideoApiError(ValueError):
    """Stable failure at the application-owned ComfyUI API bridge."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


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


async def build_comfyui_video_request(
    factory: Callable[..., Any],
    *,
    model_record: Mapping[str, Any],
    request_id: str,
    mode: str,
    prompt: str,
    parameters: Mapping[str, str | int | float | bool | None],
    progress_callback: Callable[[int, str], None],
    expected_model_fingerprint: str,
    expected_runtime_fingerprint: str,
) -> VideoExecutionRequest:
    """Resolve an exact request using a release-owned inventory/runtime factory.

    The factory is trusted Backend composition. It must resolve exact managed
    model artifacts and Runtime identity; the API never accepts filesystem paths,
    workflow graphs, Runtime identities or artifact digests from the caller.
    """
    if not callable(factory) or not isinstance(model_record, Mapping):
        raise ComfyUIVideoApiError("COMFYUI_VIDEO_REQUEST_FACTORY_UNAVAILABLE")
    try:
        request = factory(
            model_record,
            request_id=request_id,
            mode=mode,
            prompt=prompt,
            parameters=dict(parameters),
            progress_callback=progress_callback,
        )
        if inspect.isawaitable(request):
            request = await request
    except ComfyUIVideoApiError:
        raise
    except Exception as exc:
        raise ComfyUIVideoApiError(
            "COMFYUI_VIDEO_MODEL_RUNTIME_RESOLUTION_FAILED"
        ) from exc
    if (
        not isinstance(request, VideoExecutionRequest)
        or request.request_id != request_id
        or request.model.model_id != model_record.get("model_id")
        or request.model.task != "video_generation"
        or request.mode != mode
        or request.prompt != prompt
        or dict(request.parameters) != dict(parameters)
        or request.runtime_identity is None
        or request.runtime_identity.runtime_id != request.runtime_id
        or request.model.fingerprint != expected_model_fingerprint
        or request.runtime_identity.candidate_fingerprint != expected_runtime_fingerprint
        or not request.artifacts
        or any(item.package_root is None for item in request.artifacts)
        or sum(item.role == "primary_model" for item in request.artifacts) != 1
        or request.progress_callback is not progress_callback
    ):
        raise ComfyUIVideoApiError("COMFYUI_VIDEO_REQUEST_IDENTITY_INVALID")
    architecture = model_record.get("architecture")
    model_format = model_record.get("format")
    primary_artifact = next(
        (item for item in request.artifacts if item.role == "primary_model"),
        None,
    )
    inventory_path = model_record.get("path")
    inventory_revision = model_record.get("revision")
    path_matches = False
    if isinstance(inventory_path, str) and primary_artifact is not None:
        try:
            path_matches = (
                Path(inventory_path).resolve(strict=True) == primary_artifact.path
                and Path(inventory_path).stat().st_size == primary_artifact.size_bytes
            )
        except (OSError, RuntimeError, ValueError):
            path_matches = False
    if (
        not isinstance(architecture, str) or not architecture.strip()
        or not isinstance(model_format, str) or not model_format.strip()
        or request.model.architecture != architecture
        or request.model.artifact_format != model_format
        or not path_matches
        or (
            isinstance(inventory_revision, str)
            and request.model.revision != inventory_revision
        )
    ):
        raise ComfyUIVideoApiError("COMFYUI_VIDEO_INVENTORY_CAPABILITY_MISMATCH")
    return request
