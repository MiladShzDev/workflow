"""Deterministic, shell-free ComfyUI process launch plan compilation.

This module translates the reviewed process identity into the fixed upstream
ComfyUI CLI contract. It does not spawn a process or attest OS isolation.
"""
from __future__ import annotations

import json
import os
import stat
from dataclasses import dataclass
from pathlib import Path

from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessError,
    ComfyUIProcessLaunchSpec,
)

_SHA256 = frozenset("0123456789abcdef")


@dataclass(frozen=True, slots=True)
class ComfyUIProcessLaunchPlan:
    """Immutable argv/cwd/endpoint plan consumed by a future native Host."""

    executable: Path
    arguments: tuple[str, ...]
    working_directory: Path
    comfyui_data_root: Path
    endpoint: str
    runtime_version: str
    runtime_fingerprint: str
    package_set_fingerprint: str
    filesystem_scope_fingerprint: str
    execution_mode: str
    package_ids: tuple[str, ...]
    extra_model_paths_config_path: Path | None
    extra_model_paths_config: bytes | None

    def __post_init__(self) -> None:
        endpoint_prefix = "http://127.0.0.1:"
        port_text = self.endpoint[len(endpoint_prefix):] if (
            isinstance(self.endpoint, str) and self.endpoint.startswith(endpoint_prefix)
        ) else ""
        valid_port = (
            len(port_text) <= 5
            and port_text.isascii()
            and port_text.isdigit()
            and not port_text.startswith("0")
            and 1024 <= int(port_text) <= 65535
            if port_text else False
        )
        if (
            not isinstance(self.executable, Path)
            or not self.executable.is_absolute()
            or not isinstance(self.working_directory, Path)
            or not self.working_directory.is_absolute()
            or not isinstance(self.comfyui_data_root, Path)
            or not self.comfyui_data_root.is_absolute()
            or not isinstance(self.arguments, tuple)
            or not 1 <= len(self.arguments) <= 64
            or any(
                not isinstance(item, str)
                or not item
                or len(item) > 4096
                or chr(0) in item
                for item in self.arguments
            )
            or not valid_port
            or any(
                not isinstance(value, str)
                or len(value) != 64
                or any(char not in _SHA256 for char in value)
                for value in (
                    self.runtime_fingerprint,
                    self.package_set_fingerprint,
                    self.filesystem_scope_fingerprint,
                )
            )
            or not isinstance(self.execution_mode, str)
            or self.execution_mode not in {"sandboxed", "trusted_local"}
            or (
                (self.extra_model_paths_config_path is None)
                != (self.extra_model_paths_config is None)
            )
            or (
                self.extra_model_paths_config_path is not None
                and (
                    not isinstance(self.extra_model_paths_config_path, Path)
                    or not self.extra_model_paths_config_path.is_absolute()
                    or not isinstance(self.extra_model_paths_config, bytes)
                    or len(self.extra_model_paths_config) > 64 * 1024
                )
            )
        ):
            raise ComfyUIProcessError("COMFYUI_PROCESS_LAUNCH_PLAN_INVALID")


def build_comfyui_process_launch_plan(
    spec: ComfyUIProcessLaunchSpec,
    *,
    port: int,
) -> ComfyUIProcessLaunchPlan:
    """Compile one fixed local-server invocation from a reviewed launch spec.

    Custom Nodes remain rejected until the reviewed inert package closure has
    a separately verified activation/materialization path into ComfyUI's
    custom_nodes namespace. No caller-supplied arguments or shell are accepted.
    """
    if (
        not isinstance(spec, ComfyUIProcessLaunchSpec)
        or isinstance(port, bool)
        or not isinstance(port, int)
        or not 1024 <= port <= 65535
    ):
        raise ComfyUIProcessError("COMFYUI_PROCESS_LAUNCH_PLAN_INPUT_INVALID")

    if spec.enable_custom_nodes:
        raise ComfyUIProcessError("COMFYUI_PROCESS_CUSTOM_NODE_ACTIVATION_UNAVAILABLE")

    executable = spec.executable
    runtime_root = spec.runtime_root
    entrypoint = runtime_root / "main.py"
    data_root = spec.comfyui_data_root
    try:
        executable_info = executable.lstat()
        entrypoint_info = entrypoint.lstat()
        if (
            not stat.S_ISREG(executable_info.st_mode)
            or not os.access(executable, os.X_OK)
            or stat.S_ISLNK(entrypoint_info.st_mode)
            or not stat.S_ISREG(entrypoint_info.st_mode)
            or not runtime_root.is_dir()
            or runtime_root.is_symlink()
            or not data_root.is_dir()
            or data_root.is_symlink()
        ):
            raise ComfyUIProcessError("COMFYUI_PROCESS_LAUNCH_ARTIFACT_INVALID")
        for namespace in ("models", "input", "output"):
            path = data_root / namespace
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise ComfyUIProcessError("COMFYUI_PROCESS_DATA_NAMESPACE_INVALID")
        for root in spec.model_roots:
            info = root.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise ComfyUIProcessError("COMFYUI_PROCESS_MODEL_ROOT_INVALID")
    except ComfyUIProcessError:
        raise
    except OSError as exc:
        raise ComfyUIProcessError("COMFYUI_PROCESS_LAUNCH_ARTIFACT_INVALID") from exc

    arguments = [
        str(entrypoint),
        "--base-directory",
        str(data_root),
        "--input-directory",
        str(data_root / "input"),
        "--output-directory",
        str(data_root / "output"),
        "--listen",
        "127.0.0.1",
        "--port",
        str(port),
        "--disable-auto-launch",
        "--offline",
        "--disable-all-custom-nodes",
    ]

    extra_roots = tuple(
        root for root in spec.model_roots
        if root != (data_root / "models")
    )
    config_path: Path | None = None
    config_bytes: bytes | None = None
    if extra_roots:
        config_path = data_root / "myagent-extra-model-paths.yaml"
        model_categories = (
            "checkpoints", "diffusion_models", "unet", "text_encoders",
            "clip", "vae", "loras", "controlnet", "upscale_models", "embeddings",
        )
        config = {
            f"myagent_model_root_{index}": {
                "base_path": str(root),
                **{category: category for category in model_categories},
            }
            for index, root in enumerate(extra_roots)
        }
        # JSON is a strict YAML subset; serializing as JSON avoids YAML scalar
        # injection and preserves spaces/non-ASCII path characters exactly.
        config_bytes = json.dumps(
            config, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        arguments.extend(["--extra-model-paths-config", str(config_path)])

    return ComfyUIProcessLaunchPlan(
        executable=executable,
        arguments=tuple(arguments),
        working_directory=runtime_root,
        comfyui_data_root=data_root,
        endpoint=f"http://127.0.0.1:{port}",
        runtime_version=spec.runtime_version,
        runtime_fingerprint=spec.runtime_fingerprint,
        package_set_fingerprint=spec.package_set_fingerprint,
        filesystem_scope_fingerprint=spec.filesystem_scope_fingerprint,
        execution_mode=spec.execution_mode,
        package_ids=spec.package_ids,
        extra_model_paths_config_path=config_path,
        extra_model_paths_config=config_bytes,
    )
