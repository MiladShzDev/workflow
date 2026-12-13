"""Atomic materialization of the generated ComfyUI model-path config."""
from __future__ import annotations

import json
import os
import secrets
import stat
from pathlib import Path

from agent.inference.comfyui_process_launch_plan import ComfyUIProcessLaunchPlan
from agent.inference.comfyui_process_supervisor import ComfyUIProcessError


_CONFIG_NAME = "myagent-extra-model-paths.yaml"
_MAX_CONFIG_BYTES = 64 * 1024


def materialize_extra_model_paths_config(
    plan: ComfyUIProcessLaunchPlan,
) -> Path | None:
    """Atomically persist only the compiler-owned config beneath data root.

    The destination is fixed, parent directory is opened without following a
    final-component symlink, and replacement is performed relative to that
    directory descriptor. Existing symlinks/non-regular files are rejected.
    """
    if not isinstance(plan, ComfyUIProcessLaunchPlan):
        raise ComfyUIProcessError("COMFYUI_PROCESS_CONFIG_PLAN_INVALID")
    path = plan.extra_model_paths_config_path
    content = plan.extra_model_paths_config
    if path is None and content is None:
        return None
    if (
        path is None
        or content is None
        or path != plan.comfyui_data_root / _CONFIG_NAME
        or not isinstance(content, bytes)
        or not 1 <= len(content) <= _MAX_CONFIG_BYTES
    ):
        raise ComfyUIProcessError("COMFYUI_PROCESS_CONFIG_PLAN_INVALID")
    try:
        decoded = json.loads(content.decode("utf-8"))
        if not isinstance(decoded, dict) or not decoded:
            raise ValueError("config must be a non-empty object")
    except (UnicodeDecodeError, ValueError, TypeError) as exc:
        raise ComfyUIProcessError("COMFYUI_PROCESS_CONFIG_CONTENT_INVALID") from exc

    root = plan.comfyui_data_root
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    root_fd = -1
    temporary_name: str | None = None
    file_fd = -1
    try:
        root_fd = os.open(root, flags)
        root_info = os.fstat(root_fd)
        if not stat.S_ISDIR(root_info.st_mode):
            raise ComfyUIProcessError("COMFYUI_PROCESS_DATA_ROOT_INVALID")
        for namespace in ("models", "input", "output"):
            namespace_info = os.stat(namespace, dir_fd=root_fd, follow_symlinks=False)
            if not stat.S_ISDIR(namespace_info.st_mode):
                raise ComfyUIProcessError("COMFYUI_PROCESS_DATA_NAMESPACE_INVALID")

        try:
            existing = os.stat(_CONFIG_NAME, dir_fd=root_fd, follow_symlinks=False)
        except FileNotFoundError:
            existing = None
        if existing is not None and not stat.S_ISREG(existing.st_mode):
            raise ComfyUIProcessError("COMFYUI_PROCESS_CONFIG_DESTINATION_INVALID")

        temporary_name = f".{_CONFIG_NAME}.{secrets.token_hex(16)}.tmp"
        create_flags = (
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | getattr(os, "O_NOFOLLOW", 0)
        )
        file_fd = os.open(
            temporary_name,
            create_flags,
            0o600,
            dir_fd=root_fd,
        )
        view = memoryview(content)
        while view:
            written = os.write(file_fd, view)
            if written <= 0:
                raise OSError("short write")
            view = view[written:]
        os.fsync(file_fd)
        os.close(file_fd)
        file_fd = -1
        os.rename(
            temporary_name,
            _CONFIG_NAME,
            src_dir_fd=root_fd,
            dst_dir_fd=root_fd,
        )
        temporary_name = None
        os.fsync(root_fd)
        return path
    except ComfyUIProcessError:
        raise
    except OSError as exc:
        raise ComfyUIProcessError("COMFYUI_PROCESS_CONFIG_MATERIALIZATION_FAILED") from exc
    finally:
        if file_fd >= 0:
            os.close(file_fd)
        if root_fd >= 0:
            if temporary_name is not None:
                try:
                    os.unlink(temporary_name, dir_fd=root_fd)
                except FileNotFoundError:
                    pass
                except OSError:
                    pass
            os.close(root_fd)
