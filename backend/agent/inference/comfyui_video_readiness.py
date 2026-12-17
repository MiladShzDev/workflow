"""Fail-closed validation of a ComfyUI video readiness claim."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agent.inference.comfyui_video_api import COMFYUI_VIDEO_DRIVER_ID


def validate_comfyui_video_readiness(
    readiness: Any, descriptor: Any, model: Mapping[str, Any],
) -> dict[str, Any]:
    """Return the allowlisted readiness fields, or a stable blocked response."""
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
