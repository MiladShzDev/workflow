"""Read-only status endpoint for the native inference runtime."""

import platform

from fastapi import APIRouter, Depends

from agent.inference.models import ModelFormat, ModelInspection
from agent.inference.runtime import RuntimeRegistry
from agent.inference.system_profiler import SystemProfiler
from api.native_inference_dependencies import get_native_runtime_registry

router = APIRouter(prefix="/api/v1/native-inference", tags=["native-inference"])


@router.get("/status")
async def native_inference_status(
    registry: RuntimeRegistry = Depends(get_native_runtime_registry),
):
    profile = SystemProfiler().profile_system()
    probe = ModelInspection(
        path="",
        format=ModelFormat.GGUF,
        size_bytes=1,
        supported_for_inspection=True,
        runnable_candidate=True,
        reason_code="STATUS_PROBE",
        reason="Runtime availability probe only.",
    )
    resolution = registry.resolve_runtime(probe, platform.system())
    return {
        "runtime": {
            "supported": resolution.supported,
            "runtime_id": resolution.runtime_id,
            "reason_code": resolution.reason_code,
            "reason": resolution.reason,
            "platform": resolution.platform,
        },
        "system": {
            "os_name": profile.os_name,
            "architecture": profile.architecture,
            "total_ram_bytes": profile.total_ram_bytes,
            "available_ram_bytes": profile.available_ram_bytes,
            "accelerator": profile.accelerator,
            "available_device_memory_bytes": profile.available_device_memory_bytes,
        },
        "generation_enabled": False,
        "runtime_acquisition_enabled": False,
    }
