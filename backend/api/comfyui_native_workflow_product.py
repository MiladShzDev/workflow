"""Catalog-neutral Product API for user-selected native ComfyUI workflows."""
from __future__ import annotations

import asyncio
import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr

from agent.inference.chat_asset_manager import (
    ChatAssetError,
    ChatAssetManager,
    get_shared_chat_asset_manager,
)
from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetError,
    ChatVideoAssetManager,
)
from agent.inference.comfyui_native_workflow_product import (
    ComfyUINativeWorkflowProductError,
    ComfyUINativeWorkflowProductService,
)
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/comfyui-workflows",
    tags=["comfyui-workflows"],
    dependencies=[Depends(require_local_desktop_client)],
)


class ExecuteNativeWorkflowPayload(BaseModel):
    """Strict transport envelope; the graph itself remains ComfyUI-native."""

    model_config = ConfigDict(extra="forbid", strict=True)

    task: StrictStr = Field(pattern=r"^(image|video)$")
    graph: dict[StrictStr, Any]
    output_node_ids: list[StrictStr] = Field(min_length=1, max_length=64)
    request_id: StrictStr = Field(min_length=1, max_length=128)
    conversation_id: StrictStr = Field(min_length=1, max_length=128)
    timeout_seconds: StrictInt = Field(default=900, ge=1, le=1800)


def _service(request: Request) -> ComfyUINativeWorkflowProductService:
    service = getattr(
        request.app.state, "comfyui_native_workflow_product_service", None
    )
    if not isinstance(service, ComfyUINativeWorkflowProductService):
        raise HTTPException(
            status_code=503,
            detail={"code": "COMFYUI_NATIVE_WORKFLOW_PRODUCT_UNAVAILABLE"},
        )
    return service


def _image_assets(request: Request) -> ChatAssetManager:
    manager = getattr(request.app.state, "chat_asset_manager", None)
    if isinstance(manager, ChatAssetManager):
        return manager
    try:
        manager = get_shared_chat_asset_manager()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "CHAT_IMAGE_ASSET_STORE_UNAVAILABLE"},
        ) from exc
    request.app.state.chat_asset_manager = manager
    return manager


def _video_assets(request: Request) -> ChatVideoAssetManager:
    manager = getattr(request.app.state, "chat_video_asset_manager", None)
    if not isinstance(manager, ChatVideoAssetManager):
        manager = ChatVideoAssetManager()
        request.app.state.chat_video_asset_manager = manager
    return manager


@router.get("/status")
async def native_workflow_status(request: Request) -> dict[str, Any]:
    """Expose Product availability and the active Trusted Local disclosure."""
    service = getattr(
        request.app.state, "comfyui_native_workflow_product_service", None
    )
    available = isinstance(service, ComfyUINativeWorkflowProductService)
    configured_mode = getattr(
        request.app.state, "comfyui_native_workflow_execution_mode", None
    )
    execution_mode = (
        configured_mode
        if available and configured_mode not in {None, "unavailable"}
        else ("injected_process" if available else "unavailable")
    )
    trusted_local = execution_mode == "user_owned_trusted_local"
    return {
        "available": available,
        "supported_tasks": ["image", "video"],
        "execution_mode": execution_mode,
        "process_lifecycle": (
            "user_owned_not_managed" if trusted_local else "not_reported"
        ),
        "custom_nodes_disclosure": (
            "Selected ComfyUI Custom Nodes are arbitrary third-party code running "
            "with the current user's local privileges. MYAGENT provides no OS "
            "sandbox, network-egress denial, or filesystem confinement."
            if trusted_local else None
        ),
    }


@router.post("/execute", status_code=201)
async def execute_native_workflow(
    payload: ExecuteNativeWorkflowPayload,
    request: Request,
) -> dict[str, Any]:
    """Execute the exact user-supplied graph and register bounded transient assets."""
    if (
        not payload.request_id.strip()
        or not payload.conversation_id.strip()
        or len(set(payload.output_node_ids)) != len(payload.output_node_ids)
    ):
        raise HTTPException(
            status_code=422,
            detail={"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_INVALID"},
        )

    service = _service(request)
    progress = getattr(request.app.state, "comfyui_native_workflow_progress", None)
    if not isinstance(progress, dict):
        progress = {}
        request.app.state.comfyui_native_workflow_progress = progress
    now = time.monotonic()
    for old_id, record in list(progress.items()):
        if now - record.get("updated_at", now) > 6 * 60 * 60:
            progress.pop(old_id, None)
    existing = progress.get(payload.request_id)
    if isinstance(existing, dict) and existing.get("status") == "running":
        raise HTTPException(
            status_code=409,
            detail={"code": "DUPLICATE_COMFYUI_NATIVE_WORKFLOW_REQUEST"},
        )
    if len(progress) >= 64:
        raise HTTPException(
            status_code=429,
            detail={"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_CAPACITY_REACHED"},
        )
    record = {
        "request_id": payload.request_id,
        "conversation_id": payload.conversation_id,
        "task": payload.task,
        "status": "running",
        "stage": "executing_user_workflow",
        "updated_at": now,
    }
    progress[payload.request_id] = record

    execution_task = asyncio.create_task(
        service.execute(
            graph=payload.graph,
            task=payload.task,
            output_node_ids=tuple(payload.output_node_ids),
            timeout_seconds=payload.timeout_seconds,
        )
    )
    try:
        while not execution_task.done():
            if await request.is_disconnected():
                execution_task.cancel()
                try:
                    await execution_task
                except asyncio.CancelledError:
                    pass
                record.update(
                    status="cancelled",
                    stage="client_disconnected",
                    updated_at=time.monotonic(),
                )
                raise HTTPException(
                    status_code=499,
                    detail={"code": "COMFYUI_NATIVE_WORKFLOW_CANCELLED"},
                )
            await asyncio.sleep(0.2)
        result = await execution_task

        assets: list[dict[str, Any]] = []
        if result.task == "image":
            if (
                sum(len(item.data) for item in result.artifacts)
                > ChatAssetManager.MAX_TRANSIENT_BYTES
            ):
                raise HTTPException(
                    status_code=413,
                    detail={"code": "COMFYUI_NATIVE_IMAGE_OUTPUT_BATCH_TOO_LARGE"},
                )
            manager = _image_assets(request)
            for artifact in result.artifacts:
                metadata = manager.create_transient(
                    artifact.data,
                    artifact.media_type,
                    purpose="generated",
                    request_id=payload.request_id,
                    conversation_id=payload.conversation_id,
                )
                assets.append(
                    {
                        "asset": metadata,
                        "output_node_id": artifact.node_id,
                    }
                )
        else:
            if (
                len(result.artifacts) > ChatVideoAssetManager.MAX_ENTRIES
                or any(
                    len(item.data) > ChatVideoAssetManager.MAX_ASSET_BYTES
                    for item in result.artifacts
                )
            ):
                raise HTTPException(
                    status_code=413,
                    detail={"code": "COMFYUI_NATIVE_VIDEO_OUTPUT_BATCH_TOO_LARGE"},
                )
            manager = _video_assets(request)
            for artifact, inspection in zip(
                result.artifacts, result.video_output_inspections, strict=True
            ):
                fps = int(inspection.fps)
                if (
                    not float(inspection.fps).is_integer()
                    or not 1 <= fps <= 24
                    or not 1 <= inspection.width <= 1280
                    or not 1 <= inspection.height <= 1280
                    or not 1 <= inspection.frame_count <= 121
                ):
                    raise HTTPException(
                        status_code=422,
                        detail={"code": "COMFYUI_NATIVE_VIDEO_OUTPUT_OUTSIDE_CHAT_BOUNDS"},
                    )
                duration = inspection.frame_count / fps
                # This identifier names the workflow execution class, not a model.
                # The exact graph identity is kept separately in the profile.
                profile = {
                    "schema_version": 1,
                    "architecture": "user_selected_comfyui_workflow",
                    "task": "video",
                    "mode": "native_workflow",
                    "workflow_fingerprint": result.graph_fingerprint,
                    "native_width": inspection.width,
                    "native_height": inspection.height,
                    "fps": fps,
                    "frame_count": inspection.frame_count,
                    "duration_seconds": duration,
                }
                metadata = manager.create_transient(
                    artifact.data,
                    artifact.media_type,
                    request_id=payload.request_id,
                    conversation_id=payload.conversation_id,
                    model_id="comfyui-native-workflow:" + result.graph_fingerprint,
                    duration_seconds=duration,
                    width=inspection.width,
                    height=inspection.height,
                    fps=fps,
                    frame_count=inspection.frame_count,
                    generation_profile=profile,
                    generation_diagnostics={
                        "workflow_fingerprint": result.graph_fingerprint,
                        "output_node_id": artifact.node_id,
                    },
                )
                assets.append(
                    {
                        "asset": metadata,
                        "output_node_id": artifact.node_id,
                    }
                )

        record.update(
            status="completed",
            stage="assets_registered",
            updated_at=time.monotonic(),
        )
        return {
            "status": "completed",
            "task": result.task,
            "workflow_fingerprint": result.graph_fingerprint,
            "assets": assets,
            "saved": False,
        }
    except HTTPException as exc:
        if record.get("status") == "running":
            record.update(
                status="cancelled" if exc.status_code == 499 else "failed",
                stage="request_rejected",
                updated_at=time.monotonic(),
            )
        raise
    except ComfyUINativeWorkflowProductError as exc:
        record.update(
            status="failed",
            stage=exc.code,
            updated_at=time.monotonic(),
        )
        raise HTTPException(
            status_code=422,
            detail={"code": exc.code},
        ) from exc
    except (ChatAssetError, ChatVideoAssetError) as exc:
        record.update(
            status="failed",
            stage="asset_registration_failed",
            updated_at=time.monotonic(),
        )
        raise HTTPException(
            status_code=422,
            detail={"code": str(exc)},
        ) from exc
    except Exception:
        record.update(
            status="failed",
            stage="internal_error",
            updated_at=time.monotonic(),
        )
        raise
