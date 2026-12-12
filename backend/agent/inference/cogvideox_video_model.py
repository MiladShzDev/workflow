"""Strict resolution of completed, pinned CogVideoX Diffusers model packages.

This module accepts only generic managed model packages whose pinned source
metadata and completed file records independently identify one CogVideoX T2V
Diffusers pipeline with a single Safetensors primary artifact. It does not
download, provision, activate or qualify a Runtime.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import Any

from agent.inference.video_generation_execution_contract import VideoModelIdentity
from agent.inference.video_model_package import VideoModelPackageError
from agent.inference.video_model_resolution import (
    VideoModelPackageResolver,
    VideoModelResolution,
)

_REVISION = re.compile(r"[0-9a-f]{40}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_MAX_FILES = 20_000
_MAX_PACKAGE_BYTES = 80 * 1024 * 1024 * 1024
_MARKERS = frozenset({
    ".myagent-package.json",
    ".myagent-package-complete.json",
})


class CogVideoXModelPackageError(ValueError):
    """Stable failure while resolving a completed CogVideoX model package."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _read_marker(path: Path) -> dict[str, Any]:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_MARKER_INVALID")
    try:
        value = json.loads(path.read_text("utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise CogVideoXModelPackageError(
            "COGVIDEOX_MODEL_PACKAGE_MARKER_INVALID"
        ) from exc
    if not isinstance(value, dict):
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_MARKER_INVALID")
    return value


def _safe_relative(value: object) -> PurePosixPath:
    if (
        not isinstance(value, str) or not value or value != value.strip()
        or "\\" in value or "\x00" in value
    ):
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_PATH_INVALID")
    relative = PurePosixPath(value)
    if (
        relative.is_absolute() or relative.as_posix() != value
        or not relative.parts
        or any(part in {"", ".", ".."} for part in relative.parts)
    ):
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_PATH_INVALID")
    return relative


def _file_records(value: object, *, completed: bool) -> dict[str, dict[str, Any]]:
    if not isinstance(value, list) or not 1 <= len(value) <= _MAX_FILES:
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_FILE_LIST_INVALID")
    result: dict[str, dict[str, Any]] = {}
    total = 0
    for item in value:
        if not isinstance(item, dict):
            raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_FILE_LIST_INVALID")
        expected_keys = (
            {"filename", "path", "size_bytes", "sha256", "git_sha1"}
            if completed else {"filename", "size_bytes", "sha256", "git_sha1"}
        )
        if set(item) != expected_keys:
            raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_FILE_LIST_INVALID")
        name = _safe_relative(item.get("filename")).as_posix()
        size = item.get("size_bytes")
        digest = item.get("sha256")
        git_sha1 = item.get("git_sha1")
        if (
            name in result or type(size) is not int or size <= 0
            or (digest is not None and (
                not isinstance(digest, str) or not _SHA256.fullmatch(digest)
            ))
            or (git_sha1 is not None and (
                not isinstance(git_sha1, str)
                or re.fullmatch(r"[0-9a-f]{40}", git_sha1) is None
            ))
            or (completed and (not isinstance(digest, str) or not _SHA256.fullmatch(digest)))
            or (not completed and digest is None and git_sha1 is None)
        ):
            raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_FILE_LIST_INVALID")
        total += size
        if total > _MAX_PACKAGE_BYTES:
            raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_TOO_LARGE")
        result[name] = item
    return result


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_cogvideox_video_model(
    model_entry: Mapping[str, Any],
    model_root: Path,
) -> VideoModelResolution:
    """Resolve and re-hash one exact, completed CogVideoX T2V package."""
    if not isinstance(model_entry, Mapping) or not isinstance(model_root, Path):
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_INVENTORY_ENTRY_INVALID")
    model_id = model_entry.get("model_id")
    source = model_entry.get("source")
    package_id = model_entry.get("package_id")
    primary_name = model_entry.get("primary_artifact")
    model_path = model_entry.get("path")
    if (
        not isinstance(model_id, str)
        or not isinstance(source, Mapping)
        or source.get("kind") != "hugging_face"
        or not isinstance(source.get("model_id"), str)
        or not isinstance(source.get("revision"), str)
        or not _REVISION.fullmatch(source["revision"])
        or model_id != f"{source['model_id']}@{source['revision']}"
        or not isinstance(package_id, str) or not package_id
        or not isinstance(primary_name, str)
        or source.get("artifact_id") != primary_name
        or not isinstance(model_path, str)
        or model_entry.get("format") != "safetensors"
    ):
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_IDENTITY_UNVERIFIED")

    if not model_root.is_absolute() or model_root.is_symlink():
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_ROOT_INVALID")
    try:
        root = model_root.resolve(strict=True)
        package = root / package_id
        if (
            package.is_symlink() or not package.is_dir()
            or package.resolve(strict=True).parent != root
        ):
            raise ValueError
        package = package.resolve(strict=True)
        primary_relative = _safe_relative(primary_name)
        primary = package.joinpath(*primary_relative.parts)
        inventory_path = Path(model_path)
        if (
            not inventory_path.is_absolute() or inventory_path.is_symlink()
            or primary.is_symlink() or not primary.is_file()
            or primary.resolve(strict=True) != inventory_path.resolve(strict=True)
            or not primary.resolve(strict=True).is_relative_to(package)
            or primary.suffix.lower() != ".safetensors"
        ):
            raise ValueError
    except (OSError, RuntimeError, ValueError) as exc:
        raise CogVideoXModelPackageError(
            "COGVIDEOX_MODEL_PACKAGE_PATH_INVALID"
        ) from exc

    source_manifest = _read_marker(package / ".myagent-package.json")
    completion = _read_marker(package / ".myagent-package-complete.json")
    repo_id = source["model_id"]
    revision = source["revision"]
    for marker in (source_manifest, completion):
        if (
            marker.get("repo_id") != repo_id
            or marker.get("revision") != revision
            or marker.get("package_type") != "model_package"
        ):
            raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_IDENTITY_MISMATCH")
    if (
        completion.get("status") != "downloaded_and_digest_verified"
        or completion.get("package_complete") is not True
        or source_manifest.get("model_metadata") != completion.get("model_metadata")
    ):
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_INCOMPLETE")

    metadata = completion.get("model_metadata")
    if (
        not isinstance(metadata, dict)
        or metadata.get("metadata_source") != "hugging_face_pinned_revision"
        or metadata.get("pipeline_tag") not in {"text-to-video", "text_to_video"}
        or metadata.get("library_name") != "diffusers"
        or not isinstance(metadata.get("architectures"), list)
        or "CogVideoXTransformer3DModel" not in metadata["architectures"]
    ):
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_ARCHITECTURE_UNVERIFIED")

    source_files = _file_records(source_manifest.get("files"), completed=False)
    completed_files = _file_records(completion.get("files"), completed=True)
    if (
        set(source_files) != set(completed_files)
        or primary_relative.as_posix() not in completed_files
        or "model_index.json" not in completed_files
    ):
        raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_FILE_LIST_MISMATCH")
    safetensors = [
        name for name in completed_files
        if PurePosixPath(name).suffix.lower() == ".safetensors"
    ]
    if safetensors != [primary_relative.as_posix()]:
        raise CogVideoXModelPackageError("COGVIDEOX_PRIMARY_ARTIFACT_AMBIGUOUS")

    # Reject unlisted files and symlinked directories; every byte visible to
    # Diffusers must belong to the completed, digest-verified download set.
    discovered: set[str] = set()
    for current, directories, filenames in os.walk(package, topdown=True, followlinks=False):
        current_path = Path(current)
        for directory in tuple(directories):
            child = current_path / directory
            if child.is_symlink():
                raise CogVideoXModelPackageError(
                    "COGVIDEOX_MODEL_PACKAGE_SYMLINK_REJECTED"
                )
        for filename in filenames:
            candidate = current_path / filename
            if candidate.is_symlink():
                raise CogVideoXModelPackageError(
                    "COGVIDEOX_MODEL_PACKAGE_SYMLINK_REJECTED"
                )
            relative = candidate.relative_to(package).as_posix()
            if relative not in _MARKERS:
                discovered.add(relative)
    if discovered != set(completed_files):
        raise CogVideoXModelPackageError(
            "COGVIDEOX_MODEL_PACKAGE_FILE_SET_MISMATCH"
        )

    canonical_files = []
    total_bytes = 0
    for name in sorted(completed_files):
        expected = completed_files[name]
        declared = source_files[name]
        if (
            declared.get("size_bytes") != expected.get("size_bytes")
            or (
                declared.get("sha256") is not None
                and declared.get("sha256") != expected.get("sha256")
            )
            or (
                declared.get("git_sha1") is not None
                and declared.get("git_sha1") != expected.get("git_sha1")
            )
        ):
            raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_SOURCE_MISMATCH")
        relative = _safe_relative(name)
        candidate = package.joinpath(*relative.parts)
        try:
            if candidate.is_symlink() or not candidate.is_file():
                raise ValueError
            resolved = candidate.resolve(strict=True)
            if not resolved.is_relative_to(package):
                raise ValueError
            info = resolved.stat()
            recorded_path_value = expected.get("path")
            if not isinstance(recorded_path_value, str):
                raise CogVideoXModelPackageError(
                    "COGVIDEOX_MODEL_PACKAGE_FILE_INVALID"
                )
            recorded_path = Path(recorded_path_value)
            if (
                not recorded_path.is_absolute()
                or recorded_path.is_symlink()
                or not recorded_path.is_file()
                or recorded_path.resolve(strict=True) != resolved
            ):
                raise CogVideoXModelPackageError(
                    "COGVIDEOX_MODEL_PACKAGE_FILE_INVALID"
                )
            if (
                info.st_size != expected["size_bytes"]
                or _sha256(resolved) != expected["sha256"]
            ):
                raise CogVideoXModelPackageError("COGVIDEOX_MODEL_PACKAGE_DIGEST_MISMATCH")
        except CogVideoXModelPackageError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise CogVideoXModelPackageError(
                "COGVIDEOX_MODEL_PACKAGE_FILE_INVALID"
            ) from exc
        total_bytes += info.st_size
        canonical_files.append({
            "filename": name,
            "size_bytes": info.st_size,
            "sha256": expected["sha256"],
        })

    # The Diffusers pipeline metadata is required to remain inside the exact
    # package root; the adapter performs its own bounded model_index validation.
    model_index = package / "model_index.json"
    if (
        model_index.is_symlink() or not model_index.is_file()
        or model_index.stat().st_size > 1024 * 1024
    ):
        raise CogVideoXModelPackageError("COGVIDEOX_DIFFUSERS_PIPELINE_INDEX_MISSING")
    try:
        index = json.loads(model_index.read_text("utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise CogVideoXModelPackageError(
            "COGVIDEOX_DIFFUSERS_PIPELINE_INDEX_INVALID"
        ) from exc
    if not isinstance(index, dict) or index.get("_class_name") != "CogVideoXPipeline":
        raise CogVideoXModelPackageError("COGVIDEOX_DIFFUSERS_PIPELINE_UNSUPPORTED")

    fingerprint_payload = {
        "repo_id": repo_id,
        "revision": revision,
        "model_metadata": metadata,
        "files": canonical_files,
    }
    fingerprint = hashlib.sha256(json.dumps(
        fingerprint_payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()
    identity = VideoModelIdentity(
        model_id=model_id,
        revision=revision,
        architecture="cogvideox_t2v",
        task="video_generation",
        artifact_format="safetensors",
        fingerprint=fingerprint,
    )
    manifest = {
        "schema_version": 1,
        "model": {
            "model_id": identity.model_id,
            "revision": identity.revision,
            "architecture": identity.architecture,
            "task": identity.task,
            "artifact_format": identity.artifact_format,
            "fingerprint": identity.fingerprint,
        },
        "artifacts": [{
            "role": "primary_model",
            "relative_path": primary_relative.as_posix(),
            "size_bytes": completed_files[primary_relative.as_posix()]["size_bytes"],
            "sha256": completed_files[primary_relative.as_posix()]["sha256"],
            "required": True,
        }],
        "capabilities": {
            "schema_version": 1,
            "state": "known",
            "modes": ["text_to_video"],
            "input_requirements": ["text_prompt"],
            "parameters": [
                {"name": "num_frames", "value_type": "integer", "required": False,
                 "minimum": 9, "maximum": 49, "allowed_values": []},
                {"name": "num_inference_steps", "value_type": "integer", "required": False,
                 "minimum": 1, "maximum": 50, "allowed_values": []},
                {"name": "guidance_scale", "value_type": "number", "required": False,
                 "minimum": 1.0, "maximum": 10.0, "allowed_values": []},
                {"name": "fps", "value_type": "integer", "required": False,
                 "minimum": 1, "maximum": 16, "allowed_values": []},
                {"name": "seed", "value_type": "integer", "required": False,
                 "minimum": 0, "maximum": 2147483647, "allowed_values": []},
            ],
            "width": None, "height": None,
            "frame_count": {"minimum": 9, "maximum": 49, "step": 4},
            "fps": {"minimum": 1, "maximum": 16, "step": 1},
            "output_formats": ["mp4"],
            "optional_features": [],
        },
    }
    try:
        resolution = VideoModelPackageResolver().resolve(
            expected_model=identity,
            manifest=manifest,
            package_root=package,
            required_artifact_roles=("primary_model",),
            mode="text_to_video",
        )
    except (VideoModelPackageError, TypeError, ValueError) as exc:
        raise CogVideoXModelPackageError(
            "COGVIDEOX_MODEL_PACKAGE_MANIFEST_INVALID"
        ) from exc
    if not resolution.ready:
        raise CogVideoXModelPackageError(
            resolution.reason_code or "COGVIDEOX_MODEL_PACKAGE_NOT_READY"
        )
    return resolution
