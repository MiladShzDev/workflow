"""Shared fail-closed readiness projection used by registered video Drivers."""
from __future__ import annotations

import asyncio
import inspect
import logging
from collections.abc import Callable, Mapping
from typing import Any

from agent.inference.runtime_inference_adapters import RuntimeInferenceHostTarget
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_generation_execution_contract import VideoRuntimeIdentity

logger = logging.getLogger(__name__)


async def resolve_video_driver_readiness(
    *,
    driver_id: str,
    runtime_id: str,
    architecture: str,
    mode: str,
    platform_target: PlatformTarget,
    inventory_model: Mapping[str, Any],
    model_resolver: Callable[[Mapping[str, Any]], Any] | None,
    runtime_resolver_provider: Callable[[], Any] | None,
    preflight: Mapping[str, Any],
) -> dict[str, Any]:
    """Resolve exact package and signed Runtime state for one trusted Driver.

    Model/package resolution runs off the event loop. Runtime resolution is
    read-only and uses the application-composed signed-catalog/probe authority.
    """
    blocked = {
        "ready": False,
        "driver_id": driver_id,
        "package_ready": False,
        "runtime_ready": False,
    }
    if not isinstance(inventory_model, Mapping) or not callable(model_resolver):
        return {**blocked, "reason_code": "VIDEO_DRIVER_READINESS_UNAVAILABLE"}
    try:
        model_resolution = await asyncio.to_thread(model_resolver, inventory_model)
    except Exception as exc:
        logger.info(
            "Video Driver model package readiness blocked",
            exc_info=True,
            extra={"driver_id": driver_id},
        )
        return {
            **blocked,
            "reason_code": getattr(exc, "code", None)
            or f"{driver_id.upper().replace('-', '_')}_MODEL_PACKAGE_UNAVAILABLE",
        }
    if getattr(model_resolution, "ready", False) is not True:
        return {
            **blocked,
            "reason_code": getattr(model_resolution, "reason_code", None)
            or "VIDEO_MODEL_NOT_READY",
        }

    package_ready = {
        **blocked,
        "package_ready": True,
        "architecture": architecture,
        "mode": mode,
    }
    if not callable(runtime_resolver_provider):
        return {**package_ready, "reason_code": "VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE"}
    try:
        runtime_resolver = runtime_resolver_provider()
        resolve = getattr(runtime_resolver, "resolve", None)
        if not callable(resolve):
            return {
                **package_ready,
                "reason_code": "VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
            }
        runtime_resolution = resolve(
            model=model_resolution,
            driver_id=driver_id,
            mode=mode,
            host_target=platform_target,
        )
        if inspect.isawaitable(runtime_resolution):
            runtime_resolution = await runtime_resolution
    except Exception:
        logger.exception(
            "Video Driver signed Runtime readiness resolution failed",
            extra={"driver_id": driver_id},
        )
        return {**package_ready, "reason_code": "VIDEO_RUNTIME_RESOLUTION_FAILED"}

    if getattr(runtime_resolution, "ready", False) is not True:
        return {
            **package_ready,
            "reason_code": getattr(runtime_resolution, "reason_code", None)
            or "VIDEO_RUNTIME_NOT_QUALIFIED",
        }
    runtime_identity = getattr(runtime_resolution, "runtime", None)
    if (
        not isinstance(runtime_identity, VideoRuntimeIdentity)
        or runtime_identity.runtime_id != runtime_id
        or runtime_identity.target != platform_target
    ):
        return {
            **package_ready,
            "reason_code": "VIDEO_RUNTIME_IDENTITY_UNAVAILABLE",
        }
    fingerprint = getattr(model_resolution, "manifest_fingerprint", None)
    if (
        not isinstance(fingerprint, str)
        or len(fingerprint) != 64
        or any(char not in "0123456789abcdef" for char in fingerprint)
    ):
        return {
            **package_ready,
            "reason_code": "VIDEO_MODEL_FINGERPRINT_UNAVAILABLE",
        }
    return {
        "ready": True,
        "driver_id": driver_id,
        "architecture": architecture,
        "mode": mode,
        "modes": [mode],
        "package_ready": True,
        "runtime_ready": True,
        "runtime_id": runtime_identity.runtime_id,
        "runtime_version": runtime_identity.version,
        "model_fingerprint": fingerprint,
        "runtime_fingerprint": runtime_identity.candidate_fingerprint,
        "driver_preflight": dict(preflight),
        "reason_code": None,
    }
