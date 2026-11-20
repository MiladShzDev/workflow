"""Read-only discovery and MLX-Gen activation for manually managed model folders.

A folder is only a candidate until the pinned MLX-Gen runtime explicitly reports
text-to-image support. No model files are moved, rewritten, or downloaded here.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from pathlib import Path
from typing import Any

from agent.inference.image_generation_mlx import (
    MlxGenError,
    MlxGenImageGenerationAdapter,
)

_FOLDER_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._ -]{0,127}$")
_MAX_FILES = 20_000
_RESERVED_FOLDERS = {"local-packages"}


def _folder_identity(folder_id: str) -> tuple[str, str]:
    if (
        not isinstance(folder_id, str)
        or not _FOLDER_ID.fullmatch(folder_id)
        or folder_id.startswith(".")
        or folder_id in _RESERVED_FOLDERS
        or folder_id in {".", ".."}
    ):
        raise MlxGenError("INVALID_IMAGE_MODEL_SELECTION")
    repo_id = "local-folder:" + folder_id
    revision = hashlib.sha1(folder_id.encode("utf-8")).hexdigest()
    return repo_id, revision


def _inventory_folder(
    model_root: Path,
    folder_id: str,
) -> tuple[Path, dict[str, Any], str, str]:
    _folder_identity(folder_id)
    if model_root.is_symlink() or not model_root.is_absolute() or not model_root.is_dir():
        raise MlxGenError("MODEL_STORE_NOT_READY")
    try:
        root = model_root.resolve(strict=True)
        folder = root / folder_id
        if folder.is_symlink() or not folder.is_dir():
            raise MlxGenError("IMAGE_MODEL_NOT_DOWNLOADED")
        resolved_folder = folder.resolve(strict=True)
        if resolved_folder.parent != root:
            raise MlxGenError("IMAGE_MODEL_FOLDER_UNSAFE")

        entries: list[dict[str, Any]] = []
        stat_entries: list[tuple[str, int, int, int, int]] = []
        has_config = False
        has_weights = False
        total_bytes = 0
        def fail_walk(error: OSError) -> None:
            raise error

        for current, directories, filenames in os.walk(
            resolved_folder, topdown=True, onerror=fail_walk, followlinks=False,
        ):
            current_path = Path(current)
            safe_directories: list[str] = []
            for name in directories:
                child = current_path / name
                if child.is_symlink():
                    raise MlxGenError("IMAGE_MODEL_FOLDER_UNSAFE")
                info = child.stat(follow_symlinks=False)
                if not stat.S_ISDIR(info.st_mode):
                    raise MlxGenError("IMAGE_MODEL_FOLDER_UNSAFE")
                safe_directories.append(name)
            directories[:] = safe_directories
            for name in filenames:
                artifact = current_path / name
                if artifact.is_symlink():
                    raise MlxGenError("IMAGE_MODEL_FOLDER_UNSAFE")
                info = artifact.stat(follow_symlinks=False)
                if not stat.S_ISREG(info.st_mode):
                    raise MlxGenError("IMAGE_MODEL_FOLDER_UNSAFE")
                relative = artifact.relative_to(resolved_folder).as_posix()
                resolved_artifact = artifact.resolve(strict=True)
                resolved_artifact.relative_to(resolved_folder)
                if len(entries) >= _MAX_FILES:
                    raise MlxGenError("IMAGE_MODEL_FOLDER_TOO_LARGE")
                entry = {
                    "filename": relative,
                    "size_bytes": info.st_size,
                    "mtime_ns": info.st_mtime_ns,
                    "ctime_ns": info.st_ctime_ns,
                    "inode": info.st_ino,
                }
                entries.append(entry)
                stat_entries.append((relative, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino))
                total_bytes += info.st_size
                has_config = has_config or relative == "config.json"
                has_weights = has_weights or relative.lower().endswith(".safetensors")
        if not has_config or not has_weights or not entries:
            raise MlxGenError("IMAGE_MODEL_FOLDER_INCOMPLETE")
        config_path = resolved_folder / "config.json"
        diffusers_index_path = resolved_folder / "model_index.json"
        diffusers_transformer_config_path = resolved_folder / "transformer" / "config.json"

        def read_config(path: Path, *, max_bytes: int) -> dict[str, Any]:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > max_bytes:
                raise MlxGenError("IMAGE_MODEL_FOLDER_INVALID")
            try:
                value = json.loads(path.read_text("utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise MlxGenError("IMAGE_MODEL_FOLDER_INVALID") from exc
            if not isinstance(value, dict):
                raise MlxGenError("IMAGE_MODEL_FOLDER_INVALID")
            return value

        has_root_config = any(entry["filename"] == "config.json" for entry in entries)
        has_diffusers_flux2_layout = (
            any(entry["filename"] == "model_index.json" for entry in entries)
            and any(entry["filename"] == "transformer/config.json" for entry in entries)
        )
        if has_root_config:
            read_config(config_path, max_bytes=4 * 1024 * 1024)
        elif has_diffusers_flux2_layout:
            pipeline_config = read_config(diffusers_index_path, max_bytes=1024 * 1024)
            transformer_config = read_config(
                diffusers_transformer_config_path, max_bytes=4 * 1024 * 1024,
            )
            if (
                pipeline_config.get("_class_name") != "Flux2KleinPipeline"
                or transformer_config.get("_class_name") != "Flux2Transformer2DModel"
            ):
                raise MlxGenError("IMAGE_MODEL_FOLDER_INCOMPLETE")
        else:
            raise MlxGenError("IMAGE_MODEL_FOLDER_INCOMPLETE")

        if not any(
            entry["filename"].lower().endswith(".safetensors") and entry["size_bytes"] > 0
            for entry in entries
        ):
            raise MlxGenError("IMAGE_MODEL_FOLDER_INCOMPLETE")
        entries.sort(key=lambda item: item["filename"])
        stat_entries.sort(key=lambda item: item[0])
        stat_fingerprint = hashlib.sha256(
            json.dumps(stat_entries, separators=(",", ":")).encode("utf-8"),
        ).hexdigest()
        repo_id, revision = _folder_identity(folder_id)
        model_id = hashlib.sha256(f"{repo_id}@{revision}".encode()).hexdigest()[:32]
        manifest = {
            "repo_id": repo_id,
            "revision": revision,
            "package_type": "mlx_image_local_folder",
            "files": entries,
            "size_bytes": total_bytes,
        }
        return resolved_folder, manifest, model_id, stat_fingerprint
    except MlxGenError:
        raise
    except (OSError, RuntimeError, ValueError) as exc:
        raise MlxGenError("IMAGE_MODEL_FOLDER_INVALID") from exc


def discover_local_image_folders(model_root: Path) -> list[dict[str, Any]]:
    """Return metadata-only candidates; runtime capability is not inferred."""
    if model_root.is_symlink() or not model_root.is_absolute() or not model_root.is_dir():
        return []
    try:
        root = model_root.resolve(strict=True)
        candidates: list[dict[str, Any]] = []
        for folder in sorted(root.iterdir(), key=lambda item: item.name.casefold()):
            if (
                folder.name.startswith(".")
                or folder.name in _RESERVED_FOLDERS
                or folder.is_symlink()
                or not folder.is_dir()
                or (folder / ".myagent-package-complete.json").is_file()
            ):
                continue
            try:
                _path, manifest, model_id, _fingerprint = _inventory_folder(root, folder.name)
                repo_id, revision = _folder_identity(folder.name)
            except MlxGenError:
                continue
            candidates.append({
                "model_id": model_id,
                "repo_id": repo_id,
                "revision": revision,
                "folder_id": folder.name,
                "display_name": folder.name,
                "path": str(_path),
                "format": "MLX local folder",
                "artifact_type": "local_image_folder",
                "source_kind": "managed_model_folder",
                "size_bytes": manifest["size_bytes"],
                "downloaded": True,
                "activated": False,
                "generation_enabled": False,
                "runtime_id": MlxGenImageGenerationAdapter.RUNTIME_ID,
                "status": "discovered_unverified",
                "runtime_verified": False,
            })
        return candidates
    except (OSError, RuntimeError, ValueError):
        return []


class ManagedFolderMlxGenImageGenerationAdapter(MlxGenImageGenerationAdapter):
    """MLX-Gen adapter that also resolves direct managed-root model folders."""

    def _resolve_model(
        self,
        repo_id: str,
        revision: str,
        *,
        verify_hashes: bool = True,
    ) -> tuple[Path, dict[str, Any], str, str]:
        if not isinstance(repo_id, str) or not repo_id.startswith("local-folder:"):
            return super()._resolve_model(
                repo_id, revision, verify_hashes=verify_hashes,
            )
        folder_id = repo_id.removeprefix("local-folder:")
        expected_repo, expected_revision = _folder_identity(folder_id)
        if repo_id != expected_repo or revision != expected_revision:
            raise MlxGenError("INVALID_IMAGE_MODEL_SELECTION")
        return _inventory_folder(self._storage.model_root, folder_id)
