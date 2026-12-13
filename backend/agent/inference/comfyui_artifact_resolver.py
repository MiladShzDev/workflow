"""Filesystem-backed resolver for MYAGENT-owned ComfyUI artifacts.

Trusted inventory records are inputs, not a trust root. Files are opened beneath
fixed ComfyUI namespaces using no-follow directory and file descriptors.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from types import MappingProxyType

_REFERENCE_KINDS = frozenset({
    "model", "input_asset", "mask_asset", "video_asset", "output_prefix"
})
_MODEL_CATEGORIES = frozenset({
    "checkpoints", "diffusion_models", "unet", "text_encoders", "clip",
    "vae", "loras", "controlnet", "upscale_models", "embeddings",
})
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_OUTPUT_PREFIX = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
_MAX_REFERENCES = 256
_MAX_ARTIFACT_BYTES = 128 * 1024**3
_HASH_CHUNK_BYTES = 1024 * 1024


class ComfyUIArtifactError(ValueError):
    """Stable, non-sensitive error raised at the managed artifact boundary."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _reference_key(reference: ComfyUIManagedReference) -> str:
    return f"{reference.kind}:{reference.reference_id}"


def _safe_relative_path(value: object) -> tuple[str, ...]:
    if (
        not isinstance(value, str) or not value or value != value.strip()
        or len(value) > 512 or "\x00" in value or "\\" in value or ":" in value
    ):
        raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_PATH_INVALID")
    path = PurePosixPath(value)
    if (
        path.is_absolute() or path.as_posix() != value or not path.parts
        or any(part in {"", ".", ".."} for part in path.parts)
        or re.match(r"^[A-Za-z]:", path.parts[0]) is not None
    ):
        raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_PATH_INVALID")
    return path.parts


@dataclass(frozen=True, slots=True)
class ComfyUIManagedReference:
    """Opaque reference issued by an application-owned workflow/request layer."""

    kind: str
    reference_id: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.kind, str) or self.kind not in _REFERENCE_KINDS
            or not isinstance(self.reference_id, str)
            or not _TOKEN.fullmatch(self.reference_id)
        ):
            raise ComfyUIArtifactError("COMFYUI_MANAGED_REFERENCE_INVALID")


@dataclass(frozen=True, slots=True)
class ComfyUIManagedArtifactRecord:
    """Trusted inventory record for one exact managed reference."""

    reference: ComfyUIManagedReference
    relative_path: str
    size_bytes: int | None
    sha256: str | None
    model_category: str | None = None
    model_architecture: str | None = None
    artifact_format: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.reference, ComfyUIManagedReference):
            raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_RECORD_INVALID")
        parts = _safe_relative_path(self.relative_path)
        if self.reference.kind == "output_prefix":
            if (
                len(parts) != 1 or not _OUTPUT_PREFIX.fullmatch(self.relative_path)
                or self.size_bytes is not None or self.sha256 is not None
                or self.model_category is not None
                or self.model_architecture is not None
                or self.artifact_format is not None
            ):
                raise ComfyUIArtifactError("COMFYUI_OUTPUT_PREFIX_INVALID")
            return
        if (
            type(self.size_bytes) is not int or self.size_bytes <= 0
            or self.size_bytes > _MAX_ARTIFACT_BYTES
            or not isinstance(self.sha256, str) or not _SHA256.fullmatch(self.sha256)
        ):
            raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_METADATA_INVALID")
        if self.reference.kind == "model":
            if (
                not isinstance(self.model_category, str)
                or self.model_category not in _MODEL_CATEGORIES
            ):
                raise ComfyUIArtifactError("COMFYUI_MODEL_CATEGORY_UNSUPPORTED")
            if (
                (
                    self.model_architecture is not None
                    and (
                        not isinstance(self.model_architecture, str)
                        or not _TOKEN.fullmatch(self.model_architecture)
                    )
                )
                or (
                    self.artifact_format is not None
                    and (
                        not isinstance(self.artifact_format, str)
                        or not _TOKEN.fullmatch(self.artifact_format)
                    )
                )
                or (
                    (self.model_architecture is None)
                    is not (self.artifact_format is None)
                )
            ):
                raise ComfyUIArtifactError("COMFYUI_MODEL_CAPABILITY_INVALID")
        elif (
            self.model_category is not None
            or self.model_architecture is not None
            or self.artifact_format is not None
        ):
            raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_RECORD_INVALID")


@dataclass(frozen=True, slots=True)
class ComfyUIResolvedManagedReferences:
    """Immutable compiler input emitted only after filesystem verification."""

    paths: Mapping[str, str]
    fingerprint: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.paths, Mapping) or len(self.paths) > _MAX_REFERENCES
            or not isinstance(self.fingerprint, str) or not _SHA256.fullmatch(self.fingerprint)
        ):
            raise ComfyUIArtifactError("COMFYUI_RESOLVED_REFERENCES_INVALID")
        copied: dict[str, str] = {}
        for key, value in self.paths.items():
            if not isinstance(key, str) or ":" not in key:
                raise ComfyUIArtifactError("COMFYUI_RESOLVED_REFERENCES_INVALID")
            _safe_relative_path(value)
            copied[key] = value
        object.__setattr__(self, "paths", MappingProxyType(copied))


class ComfyUIManagedArtifactResolver:
    """Verify exact records inside one MYAGENT-owned ComfyUI base directory."""

    def __init__(
        self, base_directory: Path, *, max_artifact_bytes: int = _MAX_ARTIFACT_BYTES
    ) -> None:
        if (
            not isinstance(base_directory, Path) or not base_directory.is_absolute()
            or type(max_artifact_bytes) is not int
            or not 0 < max_artifact_bytes <= _MAX_ARTIFACT_BYTES
            or not getattr(os, "O_NOFOLLOW", 0) or not getattr(os, "O_DIRECTORY", 0)
        ):
            raise ComfyUIArtifactError("COMFYUI_ARTIFACT_RESOLVER_CONFIG_INVALID")
        try:
            if base_directory.is_symlink() or not base_directory.is_dir():
                raise ComfyUIArtifactError("COMFYUI_ARTIFACT_NAMESPACE_INVALID")
            self._root = base_directory.resolve(strict=True)
        except OSError as exc:
            raise ComfyUIArtifactError("COMFYUI_ARTIFACT_NAMESPACE_INVALID") from exc
        self._max_artifact_bytes = max_artifact_bytes

    def resolve(
        self, *, references: tuple[ComfyUIManagedReference, ...],
        records: Mapping[str, ComfyUIManagedArtifactRecord],
    ) -> ComfyUIResolvedManagedReferences:
        if (
            not isinstance(references, tuple) or len(references) > _MAX_REFERENCES
            or any(not isinstance(item, ComfyUIManagedReference) for item in references)
            or len({_reference_key(item) for item in references}) != len(references)
            or not isinstance(records, Mapping)
        ):
            raise ComfyUIArtifactError("COMFYUI_MANAGED_REFERENCE_SET_INVALID")

        expected_keys = {_reference_key(item) for item in references}
        inventory_keys = set(records)
        if not expected_keys.issubset(inventory_keys):
            raise ComfyUIArtifactError("COMFYUI_MANAGED_REFERENCE_UNRESOLVED")
        if inventory_keys != expected_keys:
            raise ComfyUIArtifactError("COMFYUI_MANAGED_REFERENCE_SET_INVALID")

        resolved: dict[str, str] = {}
        canonical_records: list[dict[str, object]] = []
        output_prefixes: set[str] = set()
        total_bytes = 0
        for reference in references:
            key = _reference_key(reference)
            record = records.get(key)
            if (
                not isinstance(record, ComfyUIManagedArtifactRecord)
                or record.reference != reference
            ):
                raise ComfyUIArtifactError("COMFYUI_MANAGED_REFERENCE_UNRESOLVED")
            if reference.kind == "output_prefix":
                if record.relative_path in output_prefixes:
                    raise ComfyUIArtifactError("COMFYUI_OUTPUT_PREFIX_DUPLICATE")
                output_prefixes.add(record.relative_path)
                self._verify_output_namespace()
                resolved[key] = record.relative_path
                canonical_records.append({
                    "key": key, "namespace": "output",
                    "relative_path": record.relative_path,
                })
                continue

            total_bytes += record.size_bytes or 0
            if (
                record.size_bytes is None or record.size_bytes > self._max_artifact_bytes
                or total_bytes > self._max_artifact_bytes * 4
            ):
                raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_SIZE_LIMIT")
            namespace = self._namespace_parts(reference, record)
            self._verify_file(namespace, record)
            resolved[key] = record.relative_path
            canonical_records.append({
                "key": key, "namespace": "/".join(namespace),
                "relative_path": record.relative_path,
                "size_bytes": record.size_bytes, "sha256": record.sha256,
                "model_category": record.model_category,
                "model_architecture": record.model_architecture,
                "artifact_format": record.artifact_format,
            })

        canonical = {
            "base_directory": str(self._root),
            "records": sorted(canonical_records, key=lambda item: str(item["key"])),
        }
        fingerprint = hashlib.sha256(json.dumps(
            canonical, ensure_ascii=False, allow_nan=False,
            separators=(",", ":"), sort_keys=True,
        ).encode("utf-8")).hexdigest()
        return ComfyUIResolvedManagedReferences(resolved, fingerprint)

    @staticmethod
    def _namespace_parts(
        reference: ComfyUIManagedReference, record: ComfyUIManagedArtifactRecord
    ) -> tuple[str, ...]:
        if reference.kind == "model":
            assert record.model_category is not None
            return ("models", record.model_category)
        return ("input",)

    def _verify_output_namespace(self) -> None:
        directory_fd = self._open_directory_chain(("output",))
        try:
            with os.scandir(directory_fd) as entries:
                if next(entries, None) is not None:
                    raise ComfyUIArtifactError("COMFYUI_OUTPUT_NAMESPACE_NOT_EMPTY")
        except OSError as exc:
            raise ComfyUIArtifactError("COMFYUI_OUTPUT_NAMESPACE_INVALID") from exc
        finally:
            os.close(directory_fd)

    def _verify_file(
        self, namespace: tuple[str, ...], record: ComfyUIManagedArtifactRecord
    ) -> None:
        directory_fd = self._open_directory_chain(namespace)
        file_fd: int | None = None
        try:
            parts = _safe_relative_path(record.relative_path)
            for part in parts[:-1]:
                next_fd = self._open_directory_at(directory_fd, part)
                os.close(directory_fd)
                directory_fd = next_fd
            self._raise_if_symlink(directory_fd, parts[-1])
            try:
                file_fd = os.open(
                    parts[-1],
                    os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
                    | getattr(os, "O_NONBLOCK", 0),
                    dir_fd=directory_fd,
                )
            except OSError as exc:
                self._raise_if_symlink(directory_fd, parts[-1])
                self._raise_file_error(exc)
            before = os.fstat(file_fd)
            if not stat.S_ISREG(before.st_mode):
                raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_NOT_REGULAR")
            if before.st_nlink != 1:
                raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_LINK_COUNT_INVALID")
            if before.st_size != record.size_bytes:
                raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_SIZE_MISMATCH")
            if before.st_size > self._max_artifact_bytes:
                raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_SIZE_LIMIT")
            digest = hashlib.sha256()
            with os.fdopen(os.dup(file_fd), "rb") as stream:
                for chunk in iter(lambda: stream.read(_HASH_CHUNK_BYTES), b""):
                    digest.update(chunk)
            after = os.fstat(file_fd)
            if (
                before.st_dev != after.st_dev or before.st_ino != after.st_ino
                or before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns
                or before.st_nlink != after.st_nlink
            ):
                raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_CHANGED")
            if digest.hexdigest() != record.sha256:
                raise ComfyUIArtifactError("COMFYUI_MANAGED_ARTIFACT_DIGEST_MISMATCH")
        except OSError as exc:
            self._raise_file_error(exc)
        finally:
            if file_fd is not None:
                os.close(file_fd)
            os.close(directory_fd)

    def _open_directory_chain(self, parts: tuple[str, ...]) -> int:
        flags = (
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            | getattr(os, "O_CLOEXEC", 0)
        )
        current_fd: int | None = None
        try:
            current_fd = os.open(self._root, flags)
            for part in parts:
                next_fd = self._open_directory_at(current_fd, part)
                os.close(current_fd)
                current_fd = next_fd
            result_fd = current_fd
            current_fd = None
            return result_fd
        except ComfyUIArtifactError:
            if current_fd is not None:
                os.close(current_fd)
            raise
        except OSError as exc:
            if current_fd is not None:
                os.close(current_fd)
            if exc.errno == errno.ELOOP:
                raise ComfyUIArtifactError(
                    "COMFYUI_MANAGED_ARTIFACT_SYMLINK_REJECTED"
                ) from exc
            raise ComfyUIArtifactError("COMFYUI_ARTIFACT_NAMESPACE_INVALID") from exc

    @staticmethod
    def _raise_if_symlink(parent_fd: int, name: str) -> None:
        """Classify symlinks portably before no-follow opens.

        Some platforms report ENOTDIR rather than ELOOP for O_NOFOLLOW combined
        with O_DIRECTORY. The descriptor-based open remains authoritative; this
        no-follow metadata check preserves the stable public error classification.
        """
        metadata = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        if stat.S_ISLNK(metadata.st_mode):
            raise ComfyUIArtifactError(
                "COMFYUI_MANAGED_ARTIFACT_SYMLINK_REJECTED"
            )

    @staticmethod
    def _open_directory_at(parent_fd: int, name: str) -> int:
        ComfyUIManagedArtifactResolver._raise_if_symlink(parent_fd, name)
        try:
            descriptor = os.open(
                name,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                | getattr(os, "O_CLOEXEC", 0),
                dir_fd=parent_fd,
            )
        except OSError as exc:
            ComfyUIManagedArtifactResolver._raise_if_symlink(parent_fd, name)
            if exc.errno == errno.ELOOP:
                raise ComfyUIArtifactError(
                    "COMFYUI_MANAGED_ARTIFACT_SYMLINK_REJECTED"
                ) from exc
            raise
        if not stat.S_ISDIR(os.fstat(descriptor).st_mode):
            os.close(descriptor)
            raise ComfyUIArtifactError("COMFYUI_ARTIFACT_NAMESPACE_INVALID")
        return descriptor

    @staticmethod
    def _raise_file_error(exc: OSError) -> None:
        if exc.errno == errno.ELOOP:
            code = "COMFYUI_MANAGED_ARTIFACT_SYMLINK_REJECTED"
        elif exc.errno == errno.ENOENT:
            code = "COMFYUI_MANAGED_ARTIFACT_MISSING"
        else:
            code = "COMFYUI_MANAGED_ARTIFACT_UNREADABLE"
        raise ComfyUIArtifactError(code) from exc
