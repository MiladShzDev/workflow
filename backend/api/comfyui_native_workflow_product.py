"""Catalog-neutral Product API for user-selected native ComfyUI workflows."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import math
import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
)

from agent.inference.chat_asset_manager import (
    ChatAssetError,
    ChatAssetManager,
    get_shared_chat_asset_manager,
)
from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetError,
    ChatVideoAssetManager,
)
from agent.inference.comfyui_execution_api import ComfyUIExecutionApiClient
from agent.inference.comfyui_native_workflow_product import (
    ComfyUINativeWorkflowProductError,
    ComfyUINativeWorkflowProductService,
)
from agent.inference.comfyui_user_process_binding import (
    ComfyUIUserProcessBinding,
    ComfyUIUserProcessBindingError,
)
from api.local_client_auth import require_local_desktop_client

IDEMPOTENCY_RESPONSE_TTL_SECONDS = min(
    ChatAssetManager.TRANSIENT_TTL_SECONDS,
    ChatVideoAssetManager.TTL_SECONDS,
)
MAX_NATIVE_WORKFLOW_REQUEST_BYTES = (
    ComfyUIExecutionApiClient.MAX_PROMPT_BYTES + 64 * 1024
)
logger = logging.getLogger(__name__)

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


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"invalid_json_constant:{value}")


async def _read_native_workflow_payload(
    request: Request,
) -> ExecuteNativeWorkflowPayload:
    """Read and validate a native workflow envelope under a strict body bound."""
    content_type = (
        request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    )
    if content_type != "application/json":
        raise HTTPException(
            status_code=415,
            detail={"code": "COMFYUI_NATIVE_WORKFLOW_JSON_REQUIRED"},
        )

    declared_length = request.headers.get("content-length")
    if declared_length is not None:
        if not declared_length.isascii() or not declared_length.isdecimal():
            raise HTTPException(
                status_code=400,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_CONTENT_LENGTH_INVALID"},
            )
        try:
            declared_size = int(declared_length)
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_CONTENT_LENGTH_INVALID"},
            ) from exc
        if declared_size > MAX_NATIVE_WORKFLOW_REQUEST_BYTES:
            raise HTTPException(
                status_code=413,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_TOO_LARGE"},
            )

    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_NATIVE_WORKFLOW_REQUEST_BYTES:
            raise HTTPException(
                status_code=413,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_TOO_LARGE"},
            )
        body.extend(chunk)

    if not body:
        raise HTTPException(
            status_code=422,
            detail={"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_INVALID"},
        )

    try:
        decoded = json.loads(
            bytes(body).decode("utf-8"),
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_json_constant,
        )
        return ExecuteNativeWorkflowPayload.model_validate(decoded)
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        ValueError,
        RecursionError,
        ValidationError,
    ) as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_INVALID"},
        ) from exc


class AttachUserComfyUIProcessPayload(BaseModel):
    """Explicit local-process selection and Trusted Local consent."""

    model_config = ConfigDict(extra="forbid", strict=True)

    process_id: StrictInt = Field(gt=1, le=2_147_483_647)
    port: StrictInt = Field(ge=1024, le=65535)
    trusted_local_acknowledged: StrictBool


def _has_running_native_workflow(progress: Any) -> bool:
    return isinstance(progress, dict) and any(
        isinstance(record, dict) and record.get("status") == "running"
        for record in progress.values()
    )


def _attachment_lock(request: Request) -> asyncio.Lock:
    lock = getattr(request.app.state, "comfyui_native_workflow_attachment_lock", None)
    if not isinstance(lock, asyncio.Lock):
        lock = asyncio.Lock()
        request.app.state.comfyui_native_workflow_attachment_lock = lock
    return lock


async def _update_native_workflow_progress(
    request: Request,
    record: dict[str, Any],
    **updates: Any,
) -> None:
    """Publish one request-state transition under the shared admission lock."""
    async with _attachment_lock(request):
        progress = getattr(
            request.app.state, "comfyui_native_workflow_progress", None
        )
        request_id = record.get("request_id")
        if isinstance(progress, dict) and progress.get(request_id) is record:
            record.update(updates)


@router.post("/attach", status_code=200)
async def attach_user_comfyui_process(
    payload: AttachUserComfyUIProcessPayload,
    request: Request,
) -> dict[str, Any]:
    """Attach to one selected same-user ComfyUI process in Trusted Local mode."""
    if payload.trusted_local_acknowledged is not True:
        raise HTTPException(
            status_code=400,
            detail={"code": "COMFYUI_TRUSTED_LOCAL_ACKNOWLEDGEMENT_REQUIRED"},
        )

    async with _attachment_lock(request):
        progress = getattr(request.app.state, "comfyui_native_workflow_progress", {})
        if _has_running_native_workflow(progress):
            raise HTTPException(
                status_code=409,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_EXECUTION_IN_PROGRESS"},
            )

        current = getattr(
            request.app.state, "comfyui_native_workflow_product_service", None
        )
        if isinstance(current, ComfyUINativeWorkflowProductService):
            current_binding = getattr(
                request.app.state, "comfyui_native_workflow_process_binding", None
            )
            binding_check = getattr(current_binding, "is_bound", None)
            current_mode = getattr(
                request.app.state, "comfyui_native_workflow_execution_mode", None
            )
            if current_mode != "user_owned_trusted_local" or not callable(
                binding_check
            ):
                raise HTTPException(
                    status_code=409,
                    detail={"code": "COMFYUI_NATIVE_WORKFLOW_PROCESS_ALREADY_ATTACHED"},
                )
            try:
                current_binding_is_bound = (
                    await asyncio.to_thread(binding_check) is True
                )
            except ComfyUIUserProcessBindingError:
                current_binding_is_bound = False
            if current_binding_is_bound:
                raise HTTPException(
                    status_code=409,
                    detail={"code": "COMFYUI_NATIVE_WORKFLOW_PROCESS_ALREADY_ATTACHED"},
                )
            try:
                await current.close()
            except Exception as exc:
                raise HTTPException(
                    status_code=503,
                    detail={"code": "COMFYUI_NATIVE_WORKFLOW_DETACH_FAILED"},
                ) from exc
            request.app.state.comfyui_native_workflow_product_service = None
            request.app.state.comfyui_native_workflow_process_binding = None
            request.app.state.comfyui_native_workflow_execution_mode = "unavailable"

        try:
            binding = await asyncio.to_thread(
                ComfyUIUserProcessBinding.attach,
                process_id=payload.process_id,
                port=payload.port,
            )
            await binding.verify_comfyui_api()
        except ComfyUIUserProcessBindingError as exc:
            status_code = (
                503
                if exc.code.endswith("_UNAVAILABLE")
                or exc.code.endswith("_FAILED")
                or exc.code.endswith("_UNSUPPORTED")
                else 422
            )
            raise HTTPException(
                status_code=status_code,
                detail={"code": exc.code},
            ) from exc

        execution_client = ComfyUIExecutionApiClient(
            binding.endpoint,
            process_binding_check=binding.is_bound,
            execution_lease=asyncio.Lock(),
        )
        service = ComfyUINativeWorkflowProductService(execution_client=execution_client)
        request.app.state.comfyui_native_workflow_product_service = service
        request.app.state.comfyui_native_workflow_process_binding = binding
        request.app.state.comfyui_native_workflow_execution_mode = (
            "user_owned_trusted_local"
        )

    return {
        "available": True,
        "execution_mode": "user_owned_trusted_local",
        "process_lifecycle": "user_owned_not_managed",
        "supported_tasks": ["image", "video"],
    }


@router.post("/detach", status_code=200)
async def detach_user_comfyui_process(request: Request) -> dict[str, Any]:
    """Release MYAGENT's binding without stopping the user-owned ComfyUI process."""
    async with _attachment_lock(request):
        progress = getattr(request.app.state, "comfyui_native_workflow_progress", {})
        if isinstance(progress, dict) and any(
            isinstance(record, dict) and record.get("status") == "running"
            for record in progress.values()
        ):
            raise HTTPException(
                status_code=409,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_EXECUTION_IN_PROGRESS"},
            )

        service = getattr(
            request.app.state, "comfyui_native_workflow_product_service", None
        )
        binding = getattr(
            request.app.state, "comfyui_native_workflow_process_binding", None
        )
        if service is None and binding is None:
            request.app.state.comfyui_native_workflow_execution_mode = "unavailable"
            return {
                "detached": True,
                "available": False,
                "execution_mode": "unavailable",
                "process_lifecycle": "user_owned_not_managed",
            }
        if (
            not isinstance(service, ComfyUINativeWorkflowProductService)
            or binding is None
            or getattr(
                request.app.state, "comfyui_native_workflow_execution_mode", None
            )
            != "user_owned_trusted_local"
        ):
            raise HTTPException(
                status_code=409,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_USER_PROCESS_NOT_ATTACHED"},
            )

        try:
            await service.close()
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_DETACH_FAILED"},
            ) from exc

        request.app.state.comfyui_native_workflow_product_service = None
        request.app.state.comfyui_native_workflow_process_binding = None
        request.app.state.comfyui_native_workflow_execution_mode = "unavailable"

    return {
        "detached": True,
        "available": False,
        "execution_mode": "unavailable",
        "process_lifecycle": "user_owned_not_managed",
    }


def _request_fingerprint(payload: ExecuteNativeWorkflowPayload) -> str:
    """Bind one request ID to its exact graph, task, outputs and conversation."""
    try:
        encoded = json.dumps(
            {
                "conversation_id": payload.conversation_id,
                "graph": payload.graph,
                "output_node_ids": payload.output_node_ids,
                "task": payload.task,
                "timeout_seconds": payload.timeout_seconds,
            },
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_INVALID"},
        ) from exc
    return hashlib.sha256(encoded).hexdigest()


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


def _rollback_native_workflow_assets(
    registered_assets: list[tuple[Any, str]],
    *,
    request_id: str,
    conversation_id: str,
) -> None:
    """Release only assets created by this incomplete execution."""
    for manager, asset_id in reversed(registered_assets):
        try:
            manager.delete_transient(
                asset_id,
                request_id=request_id,
                conversation_id=conversation_id,
            )
        except Exception:
            logger.exception("Failed to roll back native ComfyUI output asset")


@router.get("/progress/{request_id}")
async def native_workflow_progress(
    request_id: str,
    conversation_id: str,
    request: Request,
) -> dict[str, Any]:
    """Return a read-only, conversation-bound execution phase projection."""
    if (
        not request_id.strip()
        or len(request_id) > 128
        or not conversation_id.strip()
        or len(conversation_id) > 128
    ):
        raise HTTPException(
            status_code=422,
            detail={"code": "COMFYUI_NATIVE_WORKFLOW_PROGRESS_REQUEST_INVALID"},
        )

    async with _attachment_lock(request):
        progress = getattr(request.app.state, "comfyui_native_workflow_progress", None)
        record = progress.get(request_id) if isinstance(progress, dict) else None
        if (
            not isinstance(record, dict)
            or record.get("conversation_id") != conversation_id
        ):
            raise HTTPException(
                status_code=404,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_PROGRESS_NOT_FOUND"},
            )
        status = record.get("status")
        stage = record.get("stage")
        task = record.get("task")
        if (
            not isinstance(status, str)
            or status not in {"running", "completed", "failed", "cancelled"}
            or not isinstance(stage, str)
            or not stage
            or len(stage) > 128
            or not isinstance(task, str)
            or task not in {"image", "video"}
        ):
            raise HTTPException(
                status_code=503,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_PROGRESS_UNAVAILABLE"},
            )
        return {
            "request_id": request_id,
            "conversation_id": conversation_id,
            "task": task,
            "status": status,
            "stage": stage,
        }


@router.get("/status")
async def native_workflow_status(request: Request) -> dict[str, Any]:
    """Expose Product availability only while its user-owned process is bound."""
    async with _attachment_lock(request):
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
        binding_state = "not_applicable"
        trusted_local = execution_mode == "user_owned_trusted_local"
        if available and trusted_local:
            binding = getattr(
                request.app.state, "comfyui_native_workflow_process_binding", None
            )
            binding_check = getattr(binding, "is_bound", None)
            try:
                is_bound = (
                    callable(binding_check)
                    and await asyncio.to_thread(binding_check) is True
                )
            except ComfyUIUserProcessBindingError:
                is_bound = False
            binding_state = "verified" if is_bound else "lost"
            available = is_bound

        return {
            "available": available,
            "supported_tasks": ["image", "video"],
            "execution_mode": execution_mode,
            "binding_state": binding_state,
            "process_lifecycle": (
                "user_owned_not_managed" if trusted_local else "not_reported"
            ),
            "custom_nodes_disclosure": (
                "Selected ComfyUI Custom Nodes are arbitrary third-party code running "
                "with the current user's local privileges. MYAGENT provides no OS "
                "sandbox, network-egress denial, or filesystem confinement."
                if trusted_local
                else None
            ),
        }


@router.post("/execute", status_code=201)
async def execute_native_workflow(request: Request) -> dict[str, Any]:
    """Execute the exact user-supplied graph and register bounded transient assets."""
    payload = await _read_native_workflow_payload(request)
    if (
        not payload.request_id.strip()
        or not payload.conversation_id.strip()
        or len(set(payload.output_node_ids)) != len(payload.output_node_ids)
    ):
        raise HTTPException(
            status_code=422,
            detail={"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_INVALID"},
        )

    request_fingerprint = _request_fingerprint(payload)
    async with _attachment_lock(request):
        service = _service(request)
        progress = getattr(request.app.state, "comfyui_native_workflow_progress", None)
        if not isinstance(progress, dict):
            progress = {}
            request.app.state.comfyui_native_workflow_progress = progress
        now = time.monotonic()
        for old_id, old_record in list(progress.items()):
            updated_at = (
                old_record.get("updated_at") if isinstance(old_record, dict) else None
            )
            if (
                isinstance(updated_at, bool)
                or not isinstance(updated_at, (int, float))
                or (isinstance(updated_at, float) and not math.isfinite(updated_at))
                or updated_at < now - 6 * 60 * 60
            ):
                progress.pop(old_id, None)
        existing = progress.get(payload.request_id)
        if isinstance(existing, dict):
            stored_fingerprint = existing.get("request_fingerprint")
            if (
                stored_fingerprint is not None
                and stored_fingerprint != request_fingerprint
            ):
                raise HTTPException(
                    status_code=409,
                    detail={"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_ID_CONFLICT"},
                )
            if existing.get("status") == "completed":
                cached_response = existing.get("response")
                response_expires_at = existing.get("response_expires_at", 0)
                if (
                    not isinstance(cached_response, dict)
                    or not isinstance(response_expires_at, (int, float))
                    or isinstance(response_expires_at, bool)
                    or (
                        isinstance(response_expires_at, float)
                        and not math.isfinite(response_expires_at)
                    )
                    or now >= response_expires_at
                ):
                    raise HTTPException(
                        status_code=409,
                        detail={
                            "code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_RESULT_EXPIRED"
                        },
                    )
                return JSONResponse(
                    status_code=200,
                    content=jsonable_encoder(cached_response),
                )
            if existing.get("status") == "running":
                raise HTTPException(
                    status_code=409,
                    detail={"code": "DUPLICATE_COMFYUI_NATIVE_WORKFLOW_REQUEST"},
                )
            raise HTTPException(
                status_code=409,
                detail={"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_ALREADY_TERMINAL"},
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
            "request_fingerprint": request_fingerprint,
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
    registered_assets: list[tuple[Any, str]] = []
    try:
        while not execution_task.done():
            if await request.is_disconnected():
                execution_task.cancel()
                try:
                    await execution_task
                except asyncio.CancelledError:
                    pass
                await _update_native_workflow_progress(
                    request,
                    record,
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
        await _update_native_workflow_progress(
            request,
            record,
            stage="registering_output_assets",
            updated_at=time.monotonic(),
        )

        asset_registration_started_at = time.monotonic()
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
                registered_assets.append((manager, metadata["asset_id"]))
                assets.append(
                    {
                        "asset": metadata,
                        "output_node_id": artifact.node_id,
                    }
                )
        else:
            if len(result.artifacts) > ChatVideoAssetManager.MAX_ENTRIES or any(
                len(item.data) > ChatVideoAssetManager.MAX_ASSET_BYTES
                for item in result.artifacts
            ):
                raise HTTPException(
                    status_code=413,
                    detail={"code": "COMFYUI_NATIVE_VIDEO_OUTPUT_BATCH_TOO_LARGE"},
                )
            manager = _video_assets(request)
            for artifact, inspection in zip(
                result.artifacts, result.video_output_inspections, strict=True
            ):
                fps = float(inspection.fps)
                if (
                    not math.isfinite(fps)
                    or not 0 < fps <= ChatVideoAssetManager.MAX_FPS
                    or not 1 <= inspection.width <= ChatVideoAssetManager.MAX_DIMENSION
                    or not 1 <= inspection.height <= ChatVideoAssetManager.MAX_DIMENSION
                    or not 1
                    <= inspection.frame_count
                    <= ChatVideoAssetManager.MAX_FRAME_COUNT
                    or not 0
                    < inspection.duration_seconds
                    <= ChatVideoAssetManager.MAX_DURATION_SECONDS
                ):
                    raise HTTPException(
                        status_code=422,
                        detail={
                            "code": "COMFYUI_NATIVE_VIDEO_OUTPUT_OUTSIDE_CHAT_BOUNDS"
                        },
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
                registered_assets.append((manager, metadata["asset_id"]))
                assets.append(
                    {
                        "asset": metadata,
                        "output_node_id": artifact.node_id,
                    }
                )

        response_payload = {
            "status": "completed",
            "task": result.task,
            "workflow_fingerprint": result.graph_fingerprint,
            "assets": assets,
            "saved": False,
        }
        await _update_native_workflow_progress(
            request,
            record,
            status="completed",
            stage="assets_registered",
            response=response_payload,
            response_expires_at=(
                asset_registration_started_at + IDEMPOTENCY_RESPONSE_TTL_SECONDS
            ),
            updated_at=time.monotonic(),
        )
        return response_payload
    except asyncio.CancelledError:
        if not execution_task.done():
            execution_task.cancel()
        await asyncio.gather(execution_task, return_exceptions=True)
        await _update_native_workflow_progress(
            request,
            record,
            status="cancelled",
            stage="api_task_cancelled",
            updated_at=time.monotonic(),
        )
        raise
    except HTTPException as exc:
        if record.get("status") == "running":
            await _update_native_workflow_progress(
                request,
                record,
                status="cancelled" if exc.status_code == 499 else "failed",
                stage="request_rejected",
                updated_at=time.monotonic(),
            )
        raise
    except ComfyUINativeWorkflowProductError as exc:
        await _update_native_workflow_progress(
            request,
            record,
            status="failed",
            stage=exc.code,
            updated_at=time.monotonic(),
        )
        raise HTTPException(
            status_code=422,
            detail={"code": exc.code},
        ) from exc
    except (ChatAssetError, ChatVideoAssetError) as exc:
        await _update_native_workflow_progress(
            request,
            record,
            status="failed",
            stage="asset_registration_failed",
            updated_at=time.monotonic(),
        )
        raise HTTPException(
            status_code=422,
            detail={"code": str(exc)},
        ) from exc
    except Exception:
        await _update_native_workflow_progress(
            request,
            record,
            status="failed",
            stage="internal_error",
            updated_at=time.monotonic(),
        )
        raise
    finally:
        if record.get("status") != "completed" and registered_assets:
            _rollback_native_workflow_assets(
                registered_assets,
                request_id=payload.request_id,
                conversation_id=payload.conversation_id,
            )
