"""Fail-closed local API for the managed runtime activation lifecycle.

The release composition layer must inject a controller that resolves installed
closures and supplies reviewed bounded probes. The HTTP client never supplies
filesystem paths, capability policy, executable arguments or probe callbacks.
"""
from __future__ import annotations

import asyncio
from collections.abc import Mapping

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictStr

from agent.inference.runtime_activation import RuntimeActivationError
from agent.inference.managed_storage import (
    ManagedInferenceStorage,
    ManagedInferenceStorageError,
)
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistry,
    ManagedRuntimeRegistryError,
)
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/native-inference/runtime-activation",
    tags=["native-inference-runtime-activation"],
    dependencies=[Depends(require_local_desktop_client)],
)


class RuntimeActivationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    runtime_id: StrictStr = Field(min_length=1, max_length=128)
    version: StrictStr = Field(min_length=1, max_length=128)


def _controller(request: Request):
    if getattr(request.app.state, "runtime_activation_recovery_error", None) is not None:
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_ACTIVATION_RECOVERY_UNAVAILABLE"},
        )
    controller = getattr(request.app.state, "runtime_activation_controller", None)
    if controller is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_ACTIVATION_UNAVAILABLE"},
        )
    recovery_status = getattr(
        request.app.state,
        "runtime_activation_recovery_status",
        None,
    )
    if recovery_status not in {"active", "rolled_back", "deactivated"}:
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_ACTIVATION_RECOVERY_UNAVAILABLE"},
        )
    return controller


async def _invoke(controller, method_name: str, **kwargs):
    method = getattr(controller, method_name, None)
    if not callable(method):
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_ACTIVATION_UNAVAILABLE"},
        )
    try:
        result = await asyncio.to_thread(method, **kwargs)
    except RuntimeActivationError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": str(exc).upper()},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_ACTIVATION_OPERATION_FAILED"},
        ) from exc
    if not isinstance(result, Mapping):
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_ACTIVATION_RESPONSE_INVALID"},
        )
    return dict(result)


def _active_runtime(value):
    if value is None:
        return None
    if (
        not isinstance(value, Mapping)
        or set(value) != {"runtime_id", "version"}
        or not isinstance(value.get("runtime_id"), str)
        or not value["runtime_id"]
        or not isinstance(value.get("version"), str)
        or not value["version"]
    ):
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_ACTIVATION_RESPONSE_INVALID"},
        )
    return {"runtime_id": value["runtime_id"], "version": value["version"]}


@router.get("/inventory")
async def get_managed_runtime_inventory():
    """Return the durable installed inventory without requiring activation trust/probes."""
    try:
        storage = ManagedInferenceStorage.from_environment()
        if not storage.app_state_root.exists():
            records = []
        else:
            records = await asyncio.to_thread(
                ManagedRuntimeRegistry(storage.app_state_root).list
            )
    except (
        ManagedInferenceStorageError,
        ManagedRuntimeRegistryError,
        OSError,
        RuntimeError,
        ValueError,
    ) as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "MANAGED_RUNTIME_INVENTORY_UNAVAILABLE"},
        ) from exc

    if len(records) > 256:
        raise HTTPException(
            status_code=503,
            detail={"code": "MANAGED_RUNTIME_INVENTORY_INVALID"},
        )
    return {
        "installed_runtimes": [
            {"runtime_id": item.runtime_id, "version": item.version}
            for item in records
        ]
    }


@router.get("/status")
async def get_runtime_activation_status(request: Request):
    result = await _invoke(_controller(request), "status")
    if (
        set(result) != {
            "active_runtime", "installed_runtimes", "rollback_available", "recovery_status"
        }
        or not isinstance(result.get("installed_runtimes"), (list, tuple))
        or len(result["installed_runtimes"]) > 256
        or type(result.get("rollback_available")) is not bool
        or not isinstance(result.get("recovery_status"), str)
        or result["recovery_status"] not in {"active", "rolled_back", "deactivated"}
    ):
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_ACTIVATION_RESPONSE_INVALID"},
        )
    installed: list[dict[str, str]] = []
    identities: set[tuple[str, str]] = set()
    for item in result["installed_runtimes"]:
        if (
            not isinstance(item, Mapping)
            or set(item) != {"runtime_id", "version"}
            or not isinstance(item.get("runtime_id"), str)
            or not item["runtime_id"].strip()
            or len(item["runtime_id"]) > 128
            or not isinstance(item.get("version"), str)
            or not item["version"].strip()
            or len(item["version"]) > 128
        ):
            raise HTTPException(
                status_code=503,
                detail={"code": "RUNTIME_ACTIVATION_RESPONSE_INVALID"},
            )
        identity = (item["runtime_id"], item["version"])
        if identity in identities:
            raise HTTPException(
                status_code=503,
                detail={"code": "RUNTIME_ACTIVATION_RESPONSE_INVALID"},
            )
        identities.add(identity)
        installed.append({"runtime_id": identity[0], "version": identity[1]})
    return {
        "active_runtime": _active_runtime(result["active_runtime"]),
        "installed_runtimes": installed,
        "rollback_available": result["rollback_available"],
        "recovery_status": result["recovery_status"],
    }


@router.post("/activate")
async def activate_managed_runtime(payload: RuntimeActivationPayload, request: Request):
    if not payload.runtime_id.strip() or not payload.version.strip():
        raise HTTPException(status_code=422, detail={"code": "RUNTIME_IDENTITY_REQUIRED"})
    result = await _invoke(
        _controller(request),
        "activate",
        runtime_id=payload.runtime_id,
        version=payload.version,
    )
    if (
        set(result) != {"status", "runtime_id", "version"}
        or result.get("status") != "active"
        or result.get("runtime_id") != payload.runtime_id
        or result.get("version") != payload.version
    ):
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_ACTIVATION_RESPONSE_INVALID"},
        )
    return {**result, "activation_started": True}


@router.post("/rollback")
async def rollback_managed_runtime(request: Request):
    result = await _invoke(_controller(request), "rollback")
    if (
        set(result) != {"status", "active_runtime"}
        or not isinstance(result.get("status"), str)
        or result["status"] not in {"rolled_back", "deactivated"}
    ):
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_ACTIVATION_RESPONSE_INVALID"},
        )
    return {
        "status": result["status"],
        "active_runtime": _active_runtime(result["active_runtime"]),
    }
