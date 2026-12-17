"""Wan 2.2 TI2V Driver for the canonical video execution contract.

The Driver deliberately supports only text-to-video on the exact macOS arm64
CPU target. Model identity and sidecar provenance are resolved from completed,
digest-verified local package records; filenames alone never qualify artifacts.
"""
from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import os
import re
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path, PurePosixPath
from threading import Lock
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.stable_diffusion_cpp_video_adapter import (
    StableDiffusionCppVideoAdapter,
    StableDiffusionCppVideoError,
)
from agent.inference.video_driver_readiness import resolve_video_driver_readiness
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoExecutionResult,
    VideoGenerationDriverDescriptor,
    VideoGenerationProductResult,
    VideoGenerationRequestBuildContext,
    VideoRuntimeIdentity,
)
from agent.inference.video_generation_profile import PROFILE_SCHEMA_VERSION
from agent.inference.video_generation_scheduler import (
    VideoGenerationAdmissionError,
    VideoGenerationScheduler,
    VideoResourceProfile,
)
from agent.inference.video_model_resolution import (
    VideoModelPackageResolver,
    VideoModelResolution,
)
from agent.inference.video_resource_planner import (
    VideoComputeBackend,
    VideoPipelineStage,
    VideoStageRequirement,
)

WAN_REPOSITORY = "off-grid-ai/Wan2.2-TI2V-5B-GGUF"
WAN_VAE_FILENAME = "wan2.2_vae.safetensors"
WAN_VAE_SOURCE = "wan2.2_vae.safetensors"
UMT5_REPOSITORY = "off-grid-ai/Video-Companions-GGUF"
UMT5_FILENAME = "umt5-xxl-encoder-Q4_K_M.gguf"
UMT5_SOURCE = UMT5_FILENAME
VIDEO_COMPONENT_DIRECTORY = "video-components"
VIDEO_COMPONENT_PROVENANCE = ".myagent-component-provenance.json"
_PROVENANCE_LOCK = Lock()
WAN_DRIVER_ID = "wan22-stable-diffusion-cpp"
WAN_RUNTIME_ID = "stable-diffusion.cpp"
WAN_MODE = "text_to_video"
WAN_HOST_TARGET = RuntimeInferenceHostTarget(
    "darwin", "arm64", "macos-arm64", "cpu"
)
WAN_PLATFORM_TARGET = PlatformTarget(
    "darwin", "arm64", "cpu", "macos-arm64"
)
_REVISION = re.compile(r"[0-9a-f]{40}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_WAN_FILE = re.compile(
    r"Wan2\.2-TI2V-5B-[A-Za-z0-9._-]+\.gguf\Z", re.IGNORECASE
)
_UMT5_FILE = re.compile(
    r"umt5-xxl-encoder-[A-Za-z0-9._-]+\.gguf\Z", re.IGNORECASE
)
_STAGE_REQUIREMENTS = (
    VideoStageRequirement(VideoPipelineStage.MODEL_LOAD, (VideoComputeBackend.CPU,), None, 512),
    VideoStageRequirement(VideoPipelineStage.TEXT_ENCODING, (VideoComputeBackend.CPU,), None, 512),
    VideoStageRequirement(VideoPipelineStage.LATENT_INITIALIZATION, (VideoComputeBackend.CPU,), None, 512),
    VideoStageRequirement(VideoPipelineStage.DENOISING, (VideoComputeBackend.CPU,), None, 512),
    VideoStageRequirement(VideoPipelineStage.FRAME_DECODE, (VideoComputeBackend.CPU,), None, 512),
    VideoStageRequirement(VideoPipelineStage.VIDEO_ENCODING, (VideoComputeBackend.CPU,), None, 512),
)


class GenerateVideoPayload(BaseModel):
    """Strict Wan Product request schema owned by the Wan Driver."""

    model_config = ConfigDict(extra="forbid", strict=True)

    provider_id: StrictStr = Field(min_length=1, max_length=128)
    model_id: StrictStr = Field(min_length=1, max_length=512)
    prompt: StrictStr = Field(
        min_length=1, max_length=StableDiffusionCppVideoAdapter.MAX_PROMPT_CHARS
    )
    request_id: StrictStr = Field(min_length=1, max_length=128)
    conversation_id: StrictStr = Field(min_length=1, max_length=128)
    expected_model_fingerprint: StrictStr | None = Field(
        default=None, min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$"
    )
    expected_runtime_fingerprint: StrictStr | None = Field(
        default=None, min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$"
    )
    profile_version: StrictInt = PROFILE_SCHEMA_VERSION
    resolution_preset: StrictStr = "480p"
    aspect_ratio: StrictStr = "9:16"
    duration_frames: StrictInt = Field(default=33, ge=5, le=121)
    fps: StrictInt = Field(default=16, ge=1, le=24)
    detail_preset: StrictStr = "standard"
    cfg_scale: float = Field(default=6.0, ge=1.0, le=10.0, allow_inf_nan=False)
    seed: StrictInt = Field(default=42, ge=0, le=2**31 - 1)
    negative_prompt: StrictStr = Field(default="", max_length=1000)
    resource_profile: Literal["balanced", "performance", "quiet"] = "balanced"
    output_container: Literal["mp4", "avi"] = "mp4"
    output_codec: Literal["h264", "h265_main10", "mjpeg"] = "h264"


class _WanProductParameters(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    profile_version: StrictInt = PROFILE_SCHEMA_VERSION
    resolution_preset: StrictStr = "480p"
    aspect_ratio: StrictStr = "9:16"
    duration_frames: StrictInt = Field(default=33, ge=5, le=121)
    fps: StrictInt = Field(default=16, ge=1, le=24)
    detail_preset: StrictStr = "standard"
    cfg_scale: float = Field(default=6.0, ge=1.0, le=10.0, allow_inf_nan=False)
    seed: StrictInt = Field(default=42, ge=0, le=2**31 - 1)
    negative_prompt: StrictStr = Field(default="", max_length=1000)
    resource_profile: Literal["balanced", "performance", "quiet"] = "balanced"
    output_container: Literal["mp4", "avi"] = "mp4"
    output_codec: Literal["h264", "h265_main10", "mjpeg"] = "h264"


class WanVideoPackageError(ValueError):
    """Stable failure while resolving a completed Wan package and its sidecars."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def is_supported_wan_model_id(model_id: object) -> bool:
    """Wan-only model identity predicate; never used by common Provider/core code."""
    if not isinstance(model_id, str) or model_id.count(":") != 1:
        return False
    repository, artifact = model_id.split(":", 1)
    return repository == WAN_REPOSITORY and _WAN_FILE.fullmatch(
        PurePosixPath(artifact).name
    ) is not None and "/" not in artifact and "\\" not in artifact


def _read_json(path: Path, *, limit: int = 1024 * 1024) -> dict[str, Any]:
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
            raise WanVideoPackageError("WAN_PACKAGE_METADATA_UNAVAILABLE")
        value = json.loads(path.read_text(encoding="utf-8"))
    except WanVideoPackageError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise WanVideoPackageError("WAN_PACKAGE_METADATA_INVALID") from exc
    if not isinstance(value, dict):
        raise WanVideoPackageError("WAN_PACKAGE_METADATA_INVALID")
    return value


def _file_records(value: object) -> dict[str, dict[str, Any]]:
    if not isinstance(value, list):
        raise WanVideoPackageError("WAN_PACKAGE_FILE_MANIFEST_INVALID")
    records: dict[str, dict[str, Any]] = {}
    for item in value:
        if not isinstance(item, dict):
            raise WanVideoPackageError("WAN_PACKAGE_FILE_MANIFEST_INVALID")
        name = item.get("filename")
        digest = item.get("sha256")
        size = item.get("size_bytes")
        if (
            not isinstance(name, str) or not name or name in records
            or "\\" in name
            or PurePosixPath(name).is_absolute()
            or any(part in {"", ".", ".."} for part in PurePosixPath(name).parts)
            or not isinstance(digest, str) or not _SHA256.fullmatch(digest)
            or type(size) is not int or size <= 0
        ):
            raise WanVideoPackageError("WAN_PACKAGE_FILE_MANIFEST_INVALID")
        records[name] = item
    return records


def _package_root(model_root: Path, model_path: Path) -> Path:
    root = model_root.resolve(strict=True)
    candidate = model_path.resolve(strict=True)
    if not candidate.is_relative_to(root) or candidate == root or not candidate.is_file():
        raise WanVideoPackageError("WAN_MODEL_PATH_OUTSIDE_MANAGED_STORE")
    matches = []
    cursor = candidate.parent
    while cursor != root and root in cursor.parents:
        if (cursor / ".myagent-package.json").is_file() and (
            cursor / ".myagent-package-complete.json"
        ).is_file():
            matches.append(cursor)
        cursor = cursor.parent
    if len(matches) != 1:
        raise WanVideoPackageError("WAN_COMPLETED_MODEL_PACKAGE_REQUIRED")
    return matches[0]


def _load_component_provenance(model_root: Path) -> list[dict[str, Any]]:
    path = model_root / VIDEO_COMPONENT_DIRECTORY / VIDEO_COMPONENT_PROVENANCE
    if not path.exists():
        return []
    value = _read_json(path, limit=256 * 1024)
    if set(value) != {"schema_version", "artifacts"} or value.get("schema_version") != 1:
        raise WanVideoPackageError("WAN_COMPONENT_PROVENANCE_INVALID")
    artifacts = value.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) > 32:
        raise WanVideoPackageError("WAN_COMPONENT_PROVENANCE_INVALID")
    return artifacts


def _provenance_artifact(
    model_root: Path,
    entries: list[dict[str, Any]],
    *,
    role: str,
    repository: str,
    revision: str,
    filename: str,
) -> dict[str, Any]:
    matches = [
        item for item in entries
        if isinstance(item, dict)
        and item.get("role") == role
        and item.get("repo_id") == repository
        and item.get("revision") == revision
        and item.get("filename") == filename
    ]
    if len(matches) != 1:
        raise WanVideoPackageError("WAN_COMPONENT_PROVENANCE_MISSING")
    item = matches[0]
    relative = item.get("relative_path")
    digest = item.get("sha256")
    size = item.get("size_bytes")
    source_path = item.get("source_path")
    source_relative = PurePosixPath(source_path) if isinstance(source_path, str) else None
    if (
        not isinstance(revision, str) or not _REVISION.fullmatch(revision)
        or not isinstance(relative, str) or not relative or "\\" in relative
        or PurePosixPath(relative).is_absolute()
        or any(part in {"", ".", ".."} for part in PurePosixPath(relative).parts)
        or source_relative is None or source_relative.is_absolute() or "\\\\" in source_path
        or any(part in {"", ".", ".."} for part in source_relative.parts)
        or source_relative.name != filename
        or not isinstance(digest, str) or not _SHA256.fullmatch(digest)
        or type(size) is not int or size <= 0
    ):
        raise WanVideoPackageError("WAN_COMPONENT_PROVENANCE_INVALID")
    path = model_root.joinpath(*PurePosixPath(relative).parts)
    if path.is_symlink() or not path.is_file():
        raise WanVideoPackageError("WAN_COMPONENT_ARTIFACT_UNAVAILABLE")
    try:
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(model_root.resolve(strict=True)):
            raise WanVideoPackageError("WAN_COMPONENT_ARTIFACT_PATH_INVALID")
        if resolved.stat().st_size != size:
            raise WanVideoPackageError("WAN_COMPONENT_ARTIFACT_SIZE_MISMATCH")
    except (OSError, RuntimeError, ValueError) as exc:
        if isinstance(exc, WanVideoPackageError):
            raise
        raise WanVideoPackageError("WAN_COMPONENT_ARTIFACT_UNAVAILABLE") from exc
    return {
        "role": role,
        "relative_path": PurePosixPath(relative).as_posix(),
        "size_bytes": size,
        "sha256": digest,
        "required": True,
    }


def record_wan_component_provenance(
    model_root: Path,
    task_record: Mapping[str, Any],
) -> None:
    """Persist source-pinned evidence only after the downloader confirms its digest."""
    if not isinstance(task_record, Mapping):
        raise TypeError("video_component_download_record_invalid")
    repository = task_record.get("repo_id")
    revision = task_record.get("revision")
    filename = task_record.get("filename")
    source_path = task_record.get("source_path")
    expected = task_record.get("expected_sha256")
    result = task_record.get("result")
    if (
        not isinstance(repository, str)
        or not isinstance(revision, str) or not _REVISION.fullmatch(revision)
        or not isinstance(filename, str)
        or not isinstance(source_path, str)
        or not isinstance(expected, str) or not _SHA256.fullmatch(expected)
        or not isinstance(result, dict)
        or result.get("status") != "downloaded_and_digest_verified"
        or result.get("model_id") != repository
        or result.get("revision") != revision
        or result.get("artifact_filename") != filename
        or result.get("sha256") != expected
    ):
        raise ValueError("video_component_download_provenance_mismatch")
    if repository == WAN_REPOSITORY and filename == WAN_VAE_FILENAME and source_path.endswith(WAN_VAE_SOURCE):
        role = "vae"
    elif (
        repository == UMT5_REPOSITORY
        and _UMT5_FILE.fullmatch(filename) is not None
        and PurePosixPath(source_path).name == filename
    ):
        role = "text_encoder"
    else:
        raise ValueError("video_component_source_not_allowlisted")

    root = Path(model_root).resolve(strict=True)
    component_root = root / VIDEO_COMPONENT_DIRECTORY
    if component_root.is_symlink() or not component_root.is_dir():
        raise ValueError("video_component_store_unavailable")
    downloaded = Path(result.get("path", ""))
    if not downloaded.is_absolute() or downloaded.is_symlink():
        raise ValueError("video_component_download_path_invalid")
    resolved = downloaded.resolve(strict=True)
    if (
        not resolved.is_relative_to(component_root.resolve(strict=True))
        or not resolved.is_file()
        or resolved.stat().st_size != result.get("size_bytes")
    ):
        raise ValueError("video_component_download_path_invalid")
    digest = hashlib.sha256()
    with resolved.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError("video_component_download_digest_mismatch")

    relative = resolved.relative_to(root).as_posix()
    record = {
        "role": role,
        "repo_id": repository,
        "revision": revision,
        "filename": filename,
        "source_path": source_path,
        "relative_path": relative,
        "size_bytes": result["size_bytes"],
        "sha256": expected,
    }
    manifest_path = component_root / VIDEO_COMPONENT_PROVENANCE
    with _PROVENANCE_LOCK:
        existing = _load_component_provenance(root)
        retained = [
            item for item in existing
            if not (
                isinstance(item, dict)
                and item.get("role") == role
                and item.get("repo_id") == repository
                and item.get("filename") == filename
            )
        ]
        retained.append(record)
        retained = retained[-32:]
        fd, temporary = tempfile.mkstemp(
            prefix=".wan-component-provenance-", dir=component_root
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(
                    {"schema_version": 1, "artifacts": retained},
                    stream,
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                )
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, manifest_path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)


def has_verified_wan_component(model_root: Path, role: str, candidate: Path) -> bool:
    """Cheap UI readiness check; dispatch still performs full SHA-256 verification."""
    try:
        root = Path(model_root).resolve(strict=True)
        path = Path(candidate)
        if path.is_symlink() or not path.is_file():
            return False
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(root):
            return False
        if role == "vae":
            cursor = resolved.parent
            while cursor != root and root in cursor.parents:
                marker = cursor / ".myagent-package-complete.json"
                if marker.is_file() and not marker.is_symlink():
                    completion = _read_json(marker)
                    records = _file_records(completion.get("files"))
                    relative = resolved.relative_to(cursor).as_posix()
                    record = records.get(relative)
                    if record is not None and record.get("size_bytes") == resolved.stat().st_size:
                        return True
                cursor = cursor.parent
        entries = _load_component_provenance(root)
        for item in entries:
            if not isinstance(item, dict) or item.get("role") != role:
                continue
            if item.get("relative_path") != resolved.relative_to(root).as_posix():
                continue
            if item.get("size_bytes") == resolved.stat().st_size:
                return True
        return False
    except (OSError, RuntimeError, TypeError, ValueError):
        return False


def find_verified_wan_component(model_root: Path, role: str) -> Path | None:
    """Find a source-provenanced component, not merely a filename match."""
    try:
        root = Path(model_root).resolve(strict=True)
        if role not in {"vae", "text_encoder"}:
            return None
        search_roots = [root / VIDEO_COMPONENT_DIRECTORY]
        for child in root.iterdir():
            if (
                child.is_dir() and not child.is_symlink()
                and (child / ".myagent-package-complete.json").is_file()
            ):
                search_roots.append(child)
        candidates = []
        for folder in search_roots:
            if folder.is_dir() and not folder.is_symlink():
                candidates.extend(
                    item for item in folder.rglob("*")
                    if (
                        (
                            item.name == WAN_VAE_FILENAME
                            if role == "vae"
                            else _UMT5_FILE.fullmatch(item.name) is not None
                        )
                        and not item.is_symlink()
                    )
                )
        for candidate in sorted(set(candidates), key=lambda item: item.as_posix()):
            if has_verified_wan_component(root, role, candidate):
                return candidate.resolve(strict=True)
    except (OSError, RuntimeError, TypeError, ValueError):
        return None
    return None


def has_exact_wan_component_source(
    model_root: Path,
    source: Mapping[str, Any],
) -> bool:
    """Check that an installed sidecar matches the exact pinned dependency plan."""
    try:
        root = Path(model_root).resolve(strict=True)
        if not isinstance(source, Mapping):
            return False
        role = source.get("role")
        repository = source.get("repo_id")
        revision = source.get("revision")
        filename = source.get("filename")
        source_path = source.get("source_path")
        digest = source.get("sha256")
        size = source.get("size_bytes")
        allowed = (
            role == "vae" and repository == WAN_REPOSITORY
            and filename == WAN_VAE_FILENAME
        ) or (
            role == "text_encoder" and repository == UMT5_REPOSITORY
            and isinstance(filename, str) and _UMT5_FILE.fullmatch(filename) is not None
        )
        source_relative = PurePosixPath(source_path) if isinstance(source_path, str) else None
        if (
            not allowed
            or not isinstance(revision, str) or not _REVISION.fullmatch(revision)
            or source_relative is None or source_relative.is_absolute()
            or "\\\\" in source_path
            or any(part in {"", ".", ".."} for part in source_relative.parts)
            or source_relative.name != filename
            or not isinstance(digest, str) or not _SHA256.fullmatch(digest)
            or type(size) is not int or size <= 0
        ):
            return False

        for item in _load_component_provenance(root):
            if (
                isinstance(item, dict)
                and item.get("role") == role
                and item.get("repo_id") == repository
                and item.get("revision") == revision
                and item.get("filename") == filename
                and item.get("source_path") == source_path
                and item.get("sha256") == digest
                and item.get("size_bytes") == size
            ):
                relative = item.get("relative_path")
                if not isinstance(relative, str) or "\\" in relative:
                    continue
                candidate = root.joinpath(*PurePosixPath(relative).parts)
                if (
                    not candidate.is_symlink() and candidate.is_file()
                    and candidate.resolve(strict=True).is_relative_to(root)
                    and candidate.stat().st_size == size
                ):
                    return True

        if role == "vae":
            for package in root.iterdir():
                if (
                    not package.is_dir() or package.is_symlink()
                    or not (package / ".myagent-package.json").is_file()
                    or not (package / ".myagent-package-complete.json").is_file()
                ):
                    continue
                manifest = _read_json(package / ".myagent-package.json")
                completion = _read_json(package / ".myagent-package-complete.json")
                if (
                    manifest.get("repo_id") != repository
                    or manifest.get("revision") != revision
                    or manifest.get("package_type") != "gguf"
                    or completion.get("repo_id") != repository
                    or completion.get("revision") != revision
                    or completion.get("package_type") != "gguf"
                    or completion.get("status") != "downloaded_digest_verified_and_gguf_validated"
                    or completion.get("package_complete") is not True
                ):
                    continue
                records = _file_records(completion.get("files"))
                source_records = manifest.get("files")
                if not isinstance(source_records, list):
                    continue
                for relative, record in records.items():
                    if (
                        PurePosixPath(relative) != source_relative
                        or record.get("sha256") != digest
                        or record.get("size_bytes") != size
                    ):
                        continue
                    source_record = next((
                        item for item in source_records
                        if isinstance(item, dict) and item.get("filename") == relative
                    ), None)
                    if source_record is None or source_record.get("size_bytes") != size:
                        continue
                    if (
                        isinstance(source_record.get("sha256"), str)
                        and source_record["sha256"] != digest
                    ):
                        continue
                    candidate = package.joinpath(*PurePosixPath(relative).parts)
                    if (
                        not candidate.is_symlink() and candidate.is_file()
                        and candidate.resolve(strict=True).is_relative_to(root)
                        and candidate.stat().st_size == size
                    ):
                        return True
    except (OSError, RuntimeError, TypeError, ValueError):
        return False
    return False


def resolve_wan_video_model(
    model_entry: Mapping[str, Any],
    model_root: Path,
) -> VideoModelResolution:
    """Resolve the exact Wan GGUF package and its VAE/UMT5 sidecars."""
    if not isinstance(model_entry, Mapping):
        raise WanVideoPackageError("WAN_MODEL_INVENTORY_ENTRY_INVALID")
    model_id = model_entry.get("model_id")
    source = model_entry.get("source")
    model_path = model_entry.get("path")
    if (
        not is_supported_wan_model_id(model_id)
        or not isinstance(source, dict)
        or source.get("kind") != "hugging_face"
        or source.get("model_id") != WAN_REPOSITORY
        or not isinstance(source.get("revision"), str)
        or not _REVISION.fullmatch(source["revision"])
        or not isinstance(source.get("artifact_id"), str)
        or not isinstance(model_path, str)
    ):
        raise WanVideoPackageError("WAN_MODEL_IDENTITY_UNVERIFIED")
    revision = source["revision"]
    artifact_id = source["artifact_id"]
    if (
        PurePosixPath(artifact_id).is_absolute()
        or any(part in {"", ".", ".."} for part in PurePosixPath(artifact_id).parts)
        or PurePosixPath(artifact_id).name != model_id.split(":", 1)[1]
    ):
        raise WanVideoPackageError("WAN_MODEL_ARTIFACT_IDENTITY_MISMATCH")

    root = Path(model_root).resolve(strict=True)
    resolved_model = Path(model_path)
    if not resolved_model.is_absolute() or resolved_model.is_symlink():
        raise WanVideoPackageError("WAN_MODEL_PATH_INVALID")
    resolved_model = resolved_model.resolve(strict=True)
    package_root = _package_root(root, resolved_model)
    package_manifest = _read_json(package_root / ".myagent-package.json")
    completion = _read_json(package_root / ".myagent-package-complete.json")
    for metadata in (package_manifest, completion):
        if (
            metadata.get("repo_id") != WAN_REPOSITORY
            or metadata.get("revision") != revision
            or metadata.get("package_type") != "gguf"
        ):
            raise WanVideoPackageError("WAN_MODEL_PACKAGE_IDENTITY_MISMATCH")
    if (
        completion.get("status") != "downloaded_digest_verified_and_gguf_validated"
        or completion.get("package_complete") is not True
    ):
        raise WanVideoPackageError("WAN_MODEL_PACKAGE_INCOMPLETE")

    source_files = package_manifest.get("files")
    completed_files = _file_records(completion.get("files"))
    if not isinstance(source_files, list):
        raise WanVideoPackageError("WAN_PACKAGE_FILE_MANIFEST_INVALID")
    source_by_name = {
        item.get("filename"): item for item in source_files if isinstance(item, dict)
    }
    primary = completed_files.get(artifact_id)
    if primary is None or artifact_id not in source_by_name:
        raise WanVideoPackageError("WAN_PRIMARY_MODEL_NOT_IN_PACKAGE")
    source_primary = source_by_name[artifact_id]
    if (
        source_primary.get("size_bytes") != primary.get("size_bytes")
        or (
            isinstance(source_primary.get("sha256"), str)
            and source_primary["sha256"] != primary["sha256"]
        )
        or (
            isinstance(source_primary.get("git_sha1"), str)
            and source_primary["git_sha1"] != primary.get("git_sha1")
        )
    ):
        raise WanVideoPackageError("WAN_PRIMARY_MODEL_SOURCE_MANIFEST_MISMATCH")
    if resolved_model != (package_root / artifact_id).resolve(strict=True):
        raise WanVideoPackageError("WAN_PRIMARY_MODEL_PATH_MISMATCH")

    vae_candidates = [
        name for name in completed_files
        if PurePosixPath(name).name == WAN_VAE_FILENAME
    ]
    artifacts = [
        {
            "role": "primary_model",
            "relative_path": resolved_model.relative_to(root).as_posix(),
            "size_bytes": primary["size_bytes"],
            "sha256": primary["sha256"],
            "required": True,
        }
    ]
    if len(vae_candidates) == 1:
        vae_name = vae_candidates[0]
        vae_record = completed_files[vae_name]
        source_vae = source_by_name.get(vae_name)
        if (
            source_vae is None
            or source_vae.get("size_bytes") != vae_record["size_bytes"]
            or (
                isinstance(source_vae.get("sha256"), str)
                and source_vae["sha256"] != vae_record["sha256"]
            )
            or (
                isinstance(source_vae.get("git_sha1"), str)
                and source_vae["git_sha1"] != vae_record.get("git_sha1")
            )
        ):
            raise WanVideoPackageError("WAN_VAE_SOURCE_MANIFEST_MISMATCH")
        artifacts.append({
            "role": "vae",
            "relative_path": (package_root / vae_name).resolve(strict=True).relative_to(root).as_posix(),
            "size_bytes": vae_record["size_bytes"],
            "sha256": vae_record["sha256"],
            "required": True,
        })
    elif not vae_candidates:
        provenance = _load_component_provenance(root)
        artifacts.append(_provenance_artifact(
            root, provenance, role="vae", repository=WAN_REPOSITORY,
            revision=revision, filename=WAN_VAE_FILENAME,
        ))
    else:
        raise WanVideoPackageError("WAN_VAE_ARTIFACT_AMBIGUOUS")

    provenance = _load_component_provenance(root)
    encoder_records = [
        item for item in provenance
        if isinstance(item, dict)
        and item.get("role") == "text_encoder"
        and item.get("repo_id") == UMT5_REPOSITORY
        and isinstance(item.get("filename"), str)
        and _UMT5_FILE.fullmatch(item["filename"]) is not None
    ]
    if len(encoder_records) != 1:
        raise WanVideoPackageError(
            "WAN_COMPONENT_PROVENANCE_MISSING"
            if not encoder_records else "WAN_COMPONENT_PROVENANCE_AMBIGUOUS"
        )
    encoder_revision = encoder_records[0].get("revision")
    encoder_filename = encoder_records[0]["filename"]
    encoder = _provenance_artifact(
        root, provenance, role="text_encoder", repository=UMT5_REPOSITORY,
        revision=encoder_revision, filename=encoder_filename,
    )
    artifacts.append(encoder)

    vae_artifact = next(item for item in artifacts if item["role"] == "vae")
    encoder_artifact = next(
        item for item in artifacts if item["role"] == "text_encoder"
    )
    identity_payload = {
        "repository": WAN_REPOSITORY,
        "revision": revision,
        "primary": {
            "filename": artifact_id,
            "size_bytes": primary["size_bytes"],
            "sha256": primary["sha256"],
        },
        "sidecars": [
            {
                "role": "vae",
                "repository": WAN_REPOSITORY,
                "revision": revision,
                "filename": WAN_VAE_FILENAME,
                "relative_path": vae_artifact["relative_path"],
                "size_bytes": vae_artifact["size_bytes"],
                "sha256": vae_artifact["sha256"],
            },
            {
                "role": "text_encoder",
                "repository": UMT5_REPOSITORY,
                "revision": encoder_revision,
                "filename": encoder_filename,
                "relative_path": encoder_artifact["relative_path"],
                "size_bytes": encoder_artifact["size_bytes"],
                "sha256": encoder_artifact["sha256"],
            },
        ],
    }
    fingerprint = hashlib.sha256(json.dumps(
        identity_payload, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")).hexdigest()
    from agent.inference.video_generation_execution_contract import VideoModelIdentity

    identity = VideoModelIdentity(
        model_id=model_id,
        revision=revision,
        architecture="wan22_ti2v",
        task="video_generation",
        artifact_format="gguf",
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
        "artifacts": artifacts,
        "capabilities": {
            "schema_version": 1,
            "state": "known",
            "modes": [WAN_MODE],
            "input_requirements": ["text_prompt"],
            "parameters": [
                {
                    "name": "steps", "value_type": "integer", "required": True,
                    "minimum": 1, "maximum": 50, "allowed_values": [],
                },
                {
                    "name": "cfg_scale", "value_type": "number", "required": True,
                    "minimum": 1.0, "maximum": 10.0, "allowed_values": [],
                },
                {
                    "name": "seed", "value_type": "integer", "required": True,
                    "minimum": 0, "maximum": 2**31 - 1, "allowed_values": [],
                },
                {
                    "name": "negative_prompt", "value_type": "string", "required": False,
                    "minimum": None, "maximum": None, "allowed_values": [],
                },
            ],
            "width": {"minimum": 256, "maximum": 1280, "step": 32},
            "height": {"minimum": 256, "maximum": 1280, "step": 32},
            "frame_count": {"minimum": 5, "maximum": 121, "step": 4},
            "fps": {"minimum": 1, "maximum": 24, "step": 1},
            "output_formats": ["avi", "mp4"],
            "optional_features": [],
        },
    }
    result = VideoModelPackageResolver().resolve(
        expected_model=identity,
        manifest=manifest,
        package_root=root,
        required_artifact_roles=("primary_model", "vae", "text_encoder"),
        mode=WAN_MODE,
    )
    if not result.ready:
        raise WanVideoPackageError(result.reason_code or "WAN_MODEL_PACKAGE_NOT_READY")
    return result


class WanStableDiffusionCppVideoDriver:
    """Application-owned Wan Driver; only exact T2V / macOS arm64 CPU is declared."""

    runtime_id = WAN_RUNTIME_ID
    MAX_PROMPT_CHARS = StableDiffusionCppVideoAdapter.MAX_PROMPT_CHARS
    MAX_TIMEOUT_SECONDS = 6 * 60 * 60
    # Public Product fields are intentionally distinct from the normalized
    # low-level execution parameters declared by the Driver descriptor.
    product_parameter_names = (
        "profile_version", "resolution_preset", "aspect_ratio",
        "duration_frames", "fps", "detail_preset", "cfg_scale", "seed",
        "negative_prompt", "resource_profile", "output_container", "output_codec",
    )

    def __init__(
        self,
        *,
        adapter: StableDiffusionCppVideoAdapter | None = None,
        scheduler: VideoGenerationScheduler | None = None,
        runtime_executable_resolver: Callable[[VideoRuntimeIdentity], Path] | None = None,
        model_resolver: Callable[[Mapping[str, Any]], Any] | None = None,
        runtime_resolver_provider: Callable[[], Any] | None = None,
    ) -> None:
        self.descriptor = VideoGenerationDriverDescriptor(
            driver_id=WAN_DRIVER_ID,
            runtime_id=WAN_RUNTIME_ID,
            architectures=("wan22_ti2v",),
            tasks=("video_generation",),
            modes=(WAN_MODE,),
            artifact_formats=("gguf",),
            artifact_roles=("primary_model", "vae", "text_encoder"),
            host_targets=(WAN_HOST_TARGET,),
            parameter_names=(
                "width", "height", "num_frames", "steps", "cfg_scale", "fps",
                "seed", "negative_prompt", "resource_profile",
            ),
            required_runtime_capabilities=("runtime.video",),
            required_compute_capabilities=("video.backend.cpu",),
        )
        if (
            runtime_executable_resolver is not None
            and not callable(runtime_executable_resolver)
        ):
            raise TypeError("wan_runtime_executable_resolver_invalid")
        self._adapter = adapter or StableDiffusionCppVideoAdapter()
        self._scheduler = scheduler
        self._runtime_executable_resolver = runtime_executable_resolver
        if model_resolver is not None and not callable(model_resolver):
            raise TypeError("wan_model_resolver_invalid")
        if (
            runtime_resolver_provider is not None
            and not callable(runtime_resolver_provider)
        ):
            raise TypeError("wan_runtime_resolver_provider_invalid")
        self._model_resolver = model_resolver
        self._runtime_resolver_provider = runtime_resolver_provider

    def build_product_payload(
        self,
        common: Mapping[str, Any],
        parameters: Mapping[str, Any],
    ) -> GenerateVideoPayload:
        """Validate and construct the strict Wan Product request owned by this Driver."""
        if not isinstance(common, Mapping) or not isinstance(parameters, Mapping):
            raise TypeError("wan_product_request_context_invalid")
        if set(common).intersection(parameters):
            raise ValueError("wan_product_request_context_collision")
        return GenerateVideoPayload.model_validate({**common, **parameters})

    async def execute_product(
        self, payload: GenerateVideoPayload, request_context: Any,
    ) -> Mapping[str, Any]:
        """Run the Wan Product lifecycle through this registered Driver instance."""
        from agent.inference.video_generation_product_orchestration import (
            VideoGenerationProductError,
            VideoGenerationProductRequestContext,
        )
        from agent.inference.wan_video_product import (
            execute_wan_product_generation,
        )

        if (
            not isinstance(request_context, VideoGenerationProductRequestContext)
            or request_context.product_dependencies is None
        ):
            raise VideoGenerationProductError(
                503,
                "VIDEO_PRODUCT_DEPENDENCIES_UNAVAILABLE",
                "The application-owned video Product dependencies are unavailable.",
            )
        return await execute_wan_product_generation(
            payload,
            request_context,
            dependencies=request_context.product_dependencies,
        )

    async def resolve_product_model(self, inventory_model: Mapping[str, Any]):
        """Resolve this Driver's exact verified package for managed Product execution."""
        if not isinstance(inventory_model, Mapping):
            raise TypeError("wan_product_model_inventory_invalid")
        if not callable(self._model_resolver):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.MODEL_UNAVAILABLE,
                reason_code="WAN_MODEL_RESOLVER_UNAVAILABLE",
            )
        return await asyncio.to_thread(self._model_resolver, inventory_model)

    async def resolve_product_runtime(self, model_resolution: Any):
        """Resolve this Driver's exact signed Runtime and host readiness."""
        if not getattr(model_resolution, "ready", False):
            raise ValueError("wan_product_model_not_ready")
        if not callable(self._runtime_resolver_provider):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
            )
        runtime_resolver = self._runtime_resolver_provider()
        resolve = getattr(runtime_resolver, "resolve", None)
        if not callable(resolve):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
            )
        result = resolve(
            model=model_resolution,
            driver_id=self.descriptor.driver_id,
            mode=self.descriptor.modes[0],
            host_target=WAN_PLATFORM_TARGET,
        )
        if inspect.isawaitable(result):
            result = await result
        return result

    async def resolve_readiness(
        self, inventory_model: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        """Resolve exact Wan package and signed Runtime readiness for Provider preflight."""
        return await resolve_video_driver_readiness(
            driver_id=WAN_DRIVER_ID,
            runtime_id=WAN_RUNTIME_ID,
            architecture="wan22_ti2v",
            mode=WAN_MODE,
            platform_target=WAN_PLATFORM_TARGET,
            inventory_model=inventory_model,
            model_resolver=self._model_resolver,
            runtime_resolver_provider=self._runtime_resolver_provider,
            preflight={
                "title": "Wan T2V",
                "mode": WAN_MODE,
                "summary": (
                    "Prompt-only text-to-video. macOS arm64 CPU and the exact "
                    "active signed stable-diffusion.cpp Runtime are required."
                ),
                "parameters": [],
                # Parameters come from the versioned Backend profile schema.
                "profile_schema": "video_generation_profile_v1",
                "output_formats": ["mp4", "avi"],
            },
        )

    def matches_inventory_model(self, inventory_model: Mapping[str, Any]) -> bool:
        """Recognize only Wan inventory records with an explicit video capability."""
        return (
            isinstance(inventory_model, Mapping)
            and is_supported_wan_model_id(inventory_model.get("model_id"))
            and isinstance(inventory_model.get("detected_capabilities"), (list, tuple, set))
            and "video-generation" in inventory_model["detected_capabilities"]
        )

    def normalize_product_parameters(
        self, parameters: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        if not isinstance(parameters, Mapping):
            raise TypeError("wan_product_parameters_invalid")
        try:
            validated = _WanProductParameters.model_validate(dict(parameters))
        except (TypeError, ValueError) as exc:
            raise ValueError("wan_product_parameters_invalid") from exc
        if (
            (validated.output_container == "avi" and validated.output_codec != "mjpeg")
            or (validated.output_container == "mp4" and validated.output_codec == "mjpeg")
        ):
            raise ValueError("wan_product_output_format_codec_mismatch")
        return validated.model_dump()

    def build_execution_request(
        self, context: VideoGenerationRequestBuildContext,
    ) -> VideoExecutionRequest:
        if not isinstance(context, VideoGenerationRequestBuildContext):
            raise TypeError("wan_product_request_context_invalid")
        return VideoExecutionRequest(
            request_id=context.request_id,
            runtime_id=self.descriptor.runtime_id,
            host_target=self.descriptor.host_targets[0],
            model=context.model,
            mode=self.descriptor.modes[0],
            prompt=context.prompt,
            parameters=context.parameters,
            artifacts=context.artifacts,
            timeout_seconds=context.timeout_seconds,
            runtime_identity=context.runtime_identity,
            progress_callback=context.progress_callback,
        )

    def finalize_product_result(
        self, request: VideoExecutionRequest, result: VideoExecutionResult,
        generation_profile: Mapping[str, Any],
    ) -> VideoGenerationProductResult:
        if not self.supports(request) or result.driver_id != self.descriptor.driver_id:
            raise ValueError("wan_product_result_provenance_invalid")
        profile = dict(generation_profile)
        profile.update({
            "native_width": result.width,
            "native_height": result.height,
            "fps": int(result.fps),
            "frame_count": result.frame_count,
            "duration_seconds": result.frame_count / result.fps,
        })
        return VideoGenerationProductResult(
            data=result.data, media_type=result.media_type,
            width=result.width, height=result.height, frame_count=result.frame_count,
            fps=result.fps, duration_seconds=result.frame_count / result.fps,
            generation_profile=profile,
            diagnostics=dict(result.diagnostics or {}),
        )

    def supports(self, request: VideoExecutionRequest) -> bool:
        if not (
            isinstance(request, VideoExecutionRequest)
            and request.runtime_id == WAN_RUNTIME_ID
            and request.model.architecture == "wan22_ti2v"
            and request.model.task == "video_generation"
            and request.model.artifact_format == "gguf"
            and is_supported_wan_model_id(request.model.model_id)
            and _REVISION.fullmatch(request.model.revision) is not None
            and request.mode == WAN_MODE
            and request.host_target == WAN_HOST_TARGET
            and request.runtime_identity is not None
            and request.runtime_identity.target == WAN_PLATFORM_TARGET
            and callable(self._runtime_executable_resolver)
            and set(request.parameters).issubset(self.descriptor.parameter_names)
            and {
                "width", "height", "num_frames", "steps", "cfg_scale",
                "fps", "seed", "resource_profile",
            }.issubset(request.parameters)
            and tuple(sorted(item.role for item in request.artifacts))
            == tuple(sorted(self.descriptor.artifact_roles))
        ):
            return False
        parameters = dict(request.parameters)
        resource_profile = parameters.pop("resource_profile")
        options = {
            key: value for key, value in parameters.items()
            if key in {
                "width", "height", "num_frames", "steps", "cfg_scale",
                "fps", "seed", "negative_prompt",
            }
        }
        try:
            StableDiffusionCppVideoAdapter._validate_options(request.prompt, options)
            VideoResourceProfile(resource_profile)
        except (RuntimeInferenceError, TypeError, ValueError):
            return False
        return True

    async def execute(self, request: VideoExecutionRequest) -> VideoExecutionResult:
        if not self.supports(request):
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.TASK_UNSUPPORTED)
        if request.runtime_identity is None or self._runtime_executable_resolver is None:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="VIDEO_RUNTIME_IDENTITY_UNAVAILABLE",
            )
        executable = self._runtime_executable_resolver(request.runtime_identity)
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.is_symlink()
            or not executable.is_file()
            or not os.access(executable, os.X_OK)
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="VIDEO_RUNTIME_EXECUTABLE_UNAVAILABLE",
            )
        artifacts = {item.role: item.path for item in request.artifacts}
        parameters = dict(request.parameters)
        resource_profile = parameters.pop("resource_profile", "balanced")
        options = {
            key: parameters[key]
            for key in (
                "width", "height", "num_frames", "steps", "cfg_scale",
                "fps", "seed", "negative_prompt",
            )
            if key in parameters
        }

        async def run_generation(
            deadline_seconds: int,
            process_priority: str,
            cpu_threads: int,
            stage_plan,
        ):
            return await self._adapter.generate_video(
                executable=executable,
                diffusion_model=artifacts["primary_model"],
                vae=artifacts["vae"],
                text_encoder=artifacts["text_encoder"],
                prompt=request.prompt,
                options=options,
                timeout_seconds=deadline_seconds,
                process_priority=process_priority,
                cpu_threads=cpu_threads,
                resource_profile=resource_profile,
                stage_plan=stage_plan,
                progress_callback=request.progress_callback,
            )

        try:
            if self._scheduler is None:
                self._scheduler = VideoGenerationScheduler()
            generated = await self._scheduler.execute(
                request_id=request.request_id,
                profile=VideoResourceProfile(resource_profile),
                operation=run_generation,
                stage_requirements=_STAGE_REQUIREMENTS,
            )
        except VideoGenerationAdmissionError as exc:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESOURCE_EXHAUSTED,
                reason_code=exc.code,
            ) from exc
        except StableDiffusionCppVideoError as exc:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.EXECUTION_FAILED,
                reason_code=exc.code,
            ) from exc

        return VideoExecutionResult(
            runtime_id=request.runtime_id,
            model=request.model,
            media_type=generated["media_type"],
            data=generated["bytes"],
            width=generated["width"],
            height=generated["height"],
            frame_count=generated["frame_count"],
            fps=generated["fps"],
            driver_id=self.descriptor.driver_id,
            host_target=request.host_target,
            artifact_fingerprint=request.artifact_fingerprint,
            diagnostics=generated["diagnostics"],
            runtime_identity=request.runtime_identity,
        )
