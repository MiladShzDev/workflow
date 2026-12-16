"""Versioned, bounded wire encoding for a compiled ComfyUI Host launch plan.

This module serializes only compiler-owned process identity and argv. It never
accepts caller-supplied workflow JSON, shell text, URLs, or executable metadata.
"""
from __future__ import annotations

import base64
import json
import re

from agent.inference.comfyui_process_launch_plan import ComfyUIProcessLaunchPlan
from agent.inference.comfyui_process_supervisor import ComfyUIProcessError

_MAX_REQUEST_BYTES = 128 * 1024
_MAX_ARGUMENTS = 64
_MAX_ARGUMENT_BYTES = 4096
_REQUEST_ID = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


def encode_comfyui_host_launch_request(
    plan: ComfyUIProcessLaunchPlan,
    *,
    request_id: str,
) -> bytes:
    """Encode one immutable launch plan for the native XPC Host protocol."""
    if not isinstance(plan, ComfyUIProcessLaunchPlan):
        raise ComfyUIProcessError("COMFYUI_HOST_LAUNCH_PLAN_INVALID")
    if (
        not isinstance(request_id, str)
        or _REQUEST_ID.fullmatch(request_id) is None
        or len(plan.arguments) > _MAX_ARGUMENTS
        or any(
            len(argument.encode("utf-8")) > _MAX_ARGUMENT_BYTES
            for argument in plan.arguments
        )
    ):
        raise ComfyUIProcessError("COMFYUI_HOST_LAUNCH_REQUEST_INVALID")

    config = plan.extra_model_paths_config
    payload = {
        "schema_version": 2,
        "request_id": request_id,
        "executable": str(plan.executable),
        "arguments": list(plan.arguments),
        "working_directory": str(plan.working_directory),
        "endpoint": plan.endpoint,
        "data_root": str(plan.comfyui_data_root),
        "runtime_version": plan.runtime_version,
        "runtime_fingerprint": plan.runtime_fingerprint,
        "node_set_fingerprint": plan.package_set_fingerprint,
        "filesystem_scope_fingerprint": plan.filesystem_scope_fingerprint,
        "execution_mode": plan.execution_mode,
        "package_ids": list(plan.package_ids),
        "extra_model_paths_config_base64": (
            base64.b64encode(config).decode("ascii") if config is not None else None
        ),
    }
    try:
        encoded = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ComfyUIProcessError("COMFYUI_HOST_LAUNCH_REQUEST_INVALID") from exc
    if len(encoded) > _MAX_REQUEST_BYTES:
        raise ComfyUIProcessError("COMFYUI_HOST_LAUNCH_REQUEST_TOO_LARGE")
    return encoded
