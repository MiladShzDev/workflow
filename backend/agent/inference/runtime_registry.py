"""Persistent inventory of installed native runtimes.

This registry is metadata-only. It does not discover executables, create storage,
download packages, install runtimes, or change the inference runtime resolver.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path, PurePosixPath
from threading import RLock
from typing import Any

from agent.inference.runtime_file_lock import managed_runtime_file_lock
from agent.inference.runtime_packages import PlatformTarget


class ManagedRuntimeRegistryError(RuntimeError):
    """The managed runtime inventory is invalid or unsafe."""


_RUNTIME_ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,127}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_MAX_REGISTRY_BYTES = 2 * 1024 * 1024
_MAX_RECORDS = 256


def _validate_relative_path(value: Any, field: str, *, max_length: int = 1024) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > max_length
        or value != value.strip()
        or "\x00" in value
        or "\\" in value
    ):
        raise ManagedRuntimeRegistryError(f"invalid_runtime_{field}")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or not path.parts
        or any(part in ("", ".", "..") for part in value.split("/"))
        or str(path) != value
    ):
        raise ManagedRuntimeRegistryError(f"invalid_runtime_{field}")
    return value

@dataclass(frozen=True, slots=True)
class RuntimeRecord:
    """Exact installed runtime identity and its managed-root-relative entrypoint."""

    runtime_id: str
    version: str
    target: PlatformTarget
    package_sha256: str | None
    manifest_sequence: int | None
    manifest_sha256: str | None
    candidate_fingerprint: str
    package_directory: str
    entrypoint: str
    installed_at: str
    active: bool = False
    installed_packages: tuple[tuple[str, str], ...] = ()
    source_kind: str = "signed_manifest_v2"
    upstream_source: str | None = None
    wheelhouse_fingerprint: str | None = None
    python_version: str | None = None
    release_repository: str | None = None
    release_tag: str | None = None
    asset_name: str | None = None
    asset_url: str | None = None
    asset_size_bytes: int | None = None
    asset_sha256: str | None = None
    publisher_sha256: str | None = None
    publisher_digest_status: str | None = None
    bundle_fingerprint: str | None = None
    bundle_sha256: str | None = None
    bundle_size_bytes: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.runtime_id, str) or not _RUNTIME_ID.fullmatch(self.runtime_id):
            raise ManagedRuntimeRegistryError("invalid_runtime_id")
        if (
            not isinstance(self.version, str)
            or not self.version
            or self.version != self.version.strip()
            or len(self.version) > 128
            or any(ord(char) < 32 for char in self.version)
        ):
            raise ManagedRuntimeRegistryError("invalid_runtime_version")
        if not isinstance(self.target, PlatformTarget):
            raise ManagedRuntimeRegistryError("invalid_runtime_target")
        if not isinstance(self.candidate_fingerprint, str) or not _SHA256.fullmatch(self.candidate_fingerprint):
            raise ManagedRuntimeRegistryError("invalid_runtime_candidate_fingerprint")
        if self.source_kind == "signed_manifest_v2":
            for field_name in ("package_sha256", "manifest_sha256"):
                value = getattr(self, field_name)
                if not isinstance(value, str) or not _SHA256.fullmatch(value):
                    raise ManagedRuntimeRegistryError(f"invalid_runtime_{field_name}")
            if (
                isinstance(self.manifest_sequence, bool)
                or not isinstance(self.manifest_sequence, int)
                or self.manifest_sequence < 1
                or any(value is not None for value in (
                    self.upstream_source, self.wheelhouse_fingerprint, self.python_version,
                    self.release_repository, self.release_tag, self.asset_name,
                    self.asset_url, self.asset_size_bytes, self.asset_sha256,
                    self.publisher_sha256, self.publisher_digest_status,
                    self.bundle_fingerprint, self.bundle_sha256, self.bundle_size_bytes,
                ))
            ):
                raise ManagedRuntimeRegistryError("invalid_runtime_manifest_sequence")
        elif self.source_kind == "direct_upstream_pypi":
            allowed_targets = {
                "openvino": PlatformTarget("darwin", "arm64", "cpu", "macos-arm64"),
                "mlx-lm": PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
                "diffusers": PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
            }
            if (
                self.runtime_id not in allowed_targets
                or self.target != allowed_targets.get(self.runtime_id)
                or self.package_sha256 is not None
                or self.manifest_sequence is not None
                or self.manifest_sha256 is not None
                or self.upstream_source != "https://pypi.org"
                or not isinstance(self.wheelhouse_fingerprint, str)
                or not _SHA256.fullmatch(self.wheelhouse_fingerprint)
                or self.python_version not in {"3.11", "3.12", "3.13", "3.14"}
                or any(value is not None for value in (
                    self.release_repository, self.release_tag, self.asset_name,
                    self.asset_url, self.asset_size_bytes, self.asset_sha256,
                    self.publisher_sha256, self.publisher_digest_status,
                    self.bundle_fingerprint, self.bundle_sha256, self.bundle_size_bytes,
                ))
            ):
                raise ManagedRuntimeRegistryError("invalid_runtime_direct_upstream_provenance")
        elif self.source_kind == "offline_bundle":
            if (
                self.runtime_id != "diffusers"
                or self.target != PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
                or self.package_sha256 is not None
                or self.manifest_sequence is not None
                or self.manifest_sha256 is not None
                or self.upstream_source is not None
                or self.wheelhouse_fingerprint is not None
                or self.python_version != "3.14"
                or not isinstance(self.bundle_fingerprint, str)
                or not _SHA256.fullmatch(self.bundle_fingerprint)
                or not isinstance(self.bundle_sha256, str)
                or not _SHA256.fullmatch(self.bundle_sha256)
                or isinstance(self.bundle_size_bytes, bool)
                or not isinstance(self.bundle_size_bytes, int)
                or not 1 <= self.bundle_size_bytes <= 2 * 1024**3
                or any(value is not None for value in (
                    self.release_repository, self.release_tag, self.asset_name,
                    self.asset_url, self.asset_size_bytes, self.asset_sha256,
                    self.publisher_sha256, self.publisher_digest_status,
                ))
            ):
                raise ManagedRuntimeRegistryError("invalid_runtime_offline_bundle_provenance")
        elif self.source_kind == "comfyui_offline_bundle":
            if (
                self.runtime_id != "comfyui"
                or self.target != PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
                or self.package_sha256 is not None
                or self.manifest_sequence is not None
                or self.manifest_sha256 is not None
                or self.upstream_source is not None
                or self.wheelhouse_fingerprint is not None
                or self.python_version != "3.13"
                or not isinstance(self.bundle_fingerprint, str)
                or not _SHA256.fullmatch(self.bundle_fingerprint)
                or not isinstance(self.bundle_sha256, str)
                or not _SHA256.fullmatch(self.bundle_sha256)
                or isinstance(self.bundle_size_bytes, bool)
                or not isinstance(self.bundle_size_bytes, int)
                or not 1 <= self.bundle_size_bytes <= 12 * 1024**3
                or any(value is not None for value in (
                    self.release_repository, self.release_tag, self.asset_name,
                    self.asset_url, self.asset_size_bytes, self.asset_sha256,
                    self.publisher_sha256, self.publisher_digest_status,
                ))
            ):
                raise ManagedRuntimeRegistryError("invalid_runtime_comfyui_offline_bundle_provenance")
        elif self.source_kind == "direct_upstream_release":
            if (
                (self.runtime_id, self.target) not in {
                    ("llama.cpp-cli", PlatformTarget("darwin", "arm64", "metal", "macos-arm64")),
                    ("stable-diffusion.cpp", PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")),
                }
                or self.package_sha256 is not None
                or self.manifest_sequence is not None
                or self.manifest_sha256 is not None
                or self.upstream_source != (
                    "https://github.com/ggml-org/llama.cpp"
                    if self.runtime_id == "llama.cpp-cli"
                    else "https://github.com/leejet/stable-diffusion.cpp"
                )
                or self.wheelhouse_fingerprint is not None
                or self.python_version is not None
                or self.release_repository != (
                    "ggml-org/llama.cpp"
                    if self.runtime_id == "llama.cpp-cli"
                    else "leejet/stable-diffusion.cpp"
                )
                or not isinstance(self.release_tag, str)
                or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", self.release_tag)
                or self.release_tag != self.version
                or not isinstance(self.asset_name, str)
                or not re.fullmatch(r"[A-Za-z0-9._-]{1,256}", self.asset_name)
                or not self.asset_name.lower().endswith((".tar.gz", ".zip"))
                or not isinstance(self.asset_url, str)
                or self.asset_url != (
                    f"https://github.com/{self.release_repository}/releases/download/"
                    f"{self.release_tag}/{self.asset_name}"
                )
                or isinstance(self.asset_size_bytes, bool)
                or not isinstance(self.asset_size_bytes, int)
                or not 1 <= self.asset_size_bytes <= 2 * 1024**3
                or re.search(
                    r"(?:macos|darwin).*(?:arm64|aarch64)|(?:arm64|aarch64).*(?:macos|darwin)",
                    self.asset_name,
                    re.IGNORECASE,
                ) is None
                or not isinstance(self.asset_sha256, str)
                or not _SHA256.fullmatch(self.asset_sha256)
                or (
                    self.publisher_sha256 is not None
                    and (
                        not isinstance(self.publisher_sha256, str)
                        or not _SHA256.fullmatch(self.publisher_sha256)
                        or self.publisher_sha256 != self.asset_sha256
                    )
                )
                or self.publisher_digest_status != (
                    "verified" if self.publisher_sha256 is not None else "not_provided"
                )
                or any(value is not None for value in (
                    self.bundle_fingerprint, self.bundle_sha256, self.bundle_size_bytes,
                ))
            ):
                raise ManagedRuntimeRegistryError("invalid_runtime_direct_upstream_release_provenance")
        else:
            raise ManagedRuntimeRegistryError("invalid_runtime_source_kind")
        _validate_relative_path(self.package_directory, "package_directory")
        _validate_relative_path(self.entrypoint, "entrypoint")
        if not isinstance(self.installed_at, str) or not self.installed_at or len(self.installed_at) > 64:
            raise ManagedRuntimeRegistryError("invalid_runtime_installed_at")
        try:
            parsed = datetime.fromisoformat(self.installed_at)
        except ValueError as exc:
            raise ManagedRuntimeRegistryError("invalid_runtime_installed_at") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ManagedRuntimeRegistryError("invalid_runtime_installed_at")
        if type(self.active) is not bool:
            raise ManagedRuntimeRegistryError("invalid_runtime_active")
        if not isinstance(self.installed_packages, tuple) or len(self.installed_packages) > 128:
            raise ManagedRuntimeRegistryError("invalid_runtime_installed_packages")
        package_names: list[str] = []
        for item in self.installed_packages:
            if (
                not isinstance(item, tuple) or len(item) != 2
                or not isinstance(item[0], str)
                or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item[0])
                or not isinstance(item[1], str)
                or not item[1] or item[1] != item[1].strip()
                or len(item[1]) > 128
                or any(ord(char) < 33 for char in item[1])
            ):
                raise ManagedRuntimeRegistryError("invalid_runtime_installed_packages")
            package_names.append(item[0])
        if package_names != sorted(set(package_names)):
            raise ManagedRuntimeRegistryError("invalid_runtime_installed_packages")
        if self.installed_packages:
            package_roots = {
                "openvino": (
                    {"openvino", "openvino-genai", "openvino-tokenizers"},
                    PlatformTarget("darwin", "arm64", "cpu", "macos-arm64"),
                ),
                "mlx-lm": (
                    {"mlx-lm"},
                    PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
                ),
                "diffusers": (
                    {"torch", "diffusers", "transformers", "accelerate"},
                    PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
                ),
                "comfyui": (
                    {"comfyui", "torch"},
                    PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
                ),
            }
            root_contract = package_roots.get(self.runtime_id)
            if (
                root_contract is None
                or not root_contract[0].issubset(package_names)
                or dict(self.installed_packages).get(self.runtime_id) != self.version
                or self.target != root_contract[1]
            ):
                raise ManagedRuntimeRegistryError("invalid_runtime_installed_packages")
        if self.source_kind == "offline_bundle":
            required_roots = {"torch", "diffusers", "transformers", "accelerate"}
            if (
                not required_roots.issubset(package_names)
                or dict(self.installed_packages).get("diffusers") != self.version
            ):
                raise ManagedRuntimeRegistryError("invalid_runtime_installed_packages")
        if self.source_kind == "comfyui_offline_bundle":
            required_roots = {"comfyui", "torch"}
            if (
                not required_roots.issubset(package_names)
                or dict(self.installed_packages).get("comfyui") != self.version
            ):
                raise ManagedRuntimeRegistryError("invalid_runtime_installed_packages")
        if self.source_kind == "direct_upstream_pypi":
            package_roots = {
                "openvino": {"openvino", "openvino-genai", "openvino-tokenizers"},
                "mlx-lm": {"mlx-lm"},
                "diffusers": {"torch", "diffusers", "transformers", "accelerate"},
            }
            required_roots = package_roots.get(self.runtime_id)
            if required_roots is None or not required_roots.issubset(package_names):
                raise ManagedRuntimeRegistryError("invalid_runtime_installed_packages")

    @property
    def identity(self) -> tuple[str, str, PlatformTarget]:
        return (self.runtime_id, self.version, self.target)

    def to_dict(self) -> dict[str, Any]:
        return {
            "runtime_id": self.runtime_id,
            "version": self.version,
            "target": {
                "os_name": self.target.os_name,
                "architecture": self.target.architecture,
                "backend": self.target.backend,
                "abi": self.target.abi,
            },
            "candidate_fingerprint": self.candidate_fingerprint,
            "package_directory": self.package_directory,
            "entrypoint": self.entrypoint,
            "installed_at": self.installed_at,
            "active": self.active,
            "installed_packages": dict(self.installed_packages),
            **(
                {
                    "package_sha256": self.package_sha256,
                    "manifest_sequence": self.manifest_sequence,
                    "manifest_sha256": self.manifest_sha256,
                }
                if self.source_kind == "signed_manifest_v2"
                else (
                    {
                        "source_kind": self.source_kind,
                        "upstream_source": self.upstream_source,
                        "wheelhouse_fingerprint": self.wheelhouse_fingerprint,
                        "python_version": self.python_version,
                    }
                    if self.source_kind == "direct_upstream_pypi"
                    else (
                        {
                            "source_kind": self.source_kind,
                            "bundle_fingerprint": self.bundle_fingerprint,
                            "bundle_sha256": self.bundle_sha256,
                            "bundle_size_bytes": self.bundle_size_bytes,
                            "python_version": self.python_version,
                        }
                        if self.source_kind in {"offline_bundle", "comfyui_offline_bundle"}
                        else {
                            "source_kind": self.source_kind,
                            "upstream_source": self.upstream_source,
                            "release_repository": self.release_repository,
                            "release_tag": self.release_tag,
                            "asset_name": self.asset_name,
                            "asset_url": self.asset_url,
                            "asset_size_bytes": self.asset_size_bytes,
                            "asset_sha256": self.asset_sha256,
                            "publisher_sha256": self.publisher_sha256,
                            "publisher_digest_status": self.publisher_digest_status,
                        }
                    )
                )
            ),
        }

    @classmethod
    def from_dict(cls, payload: Any) -> RuntimeRecord:
        signed_fields = {
            "runtime_id", "version", "target", "package_sha256",
            "manifest_sequence", "manifest_sha256", "candidate_fingerprint",
            "package_directory", "entrypoint", "installed_at", "active",
        }
        direct_fields = {
            "runtime_id", "version", "target", "candidate_fingerprint",
            "package_directory", "entrypoint", "installed_at", "active",
            "source_kind", "upstream_source", "wheelhouse_fingerprint", "python_version",
        }
        release_fields = {
            "runtime_id", "version", "target", "candidate_fingerprint",
            "package_directory", "entrypoint", "installed_at", "active",
            "source_kind", "upstream_source", "release_repository", "release_tag",
            "asset_name", "asset_url", "asset_size_bytes", "asset_sha256", "publisher_sha256", "publisher_digest_status",
        }
        offline_fields = {
            "runtime_id", "version", "target", "candidate_fingerprint",
            "package_directory", "entrypoint", "installed_at", "active",
            "source_kind", "bundle_fingerprint", "bundle_sha256", "bundle_size_bytes",
            "python_version",
        }
        if not isinstance(payload, dict):
            raise ManagedRuntimeRegistryError("invalid_runtime_record")
        source_kind = payload.get("source_kind")
        allowed_fields = (
            direct_fields if source_kind == "direct_upstream_pypi"
            else offline_fields if source_kind in {"offline_bundle", "comfyui_offline_bundle"}
            else release_fields if source_kind == "direct_upstream_release"
            else signed_fields
        )
        if set(payload) not in (allowed_fields, allowed_fields | {"installed_packages"}):
            raise ManagedRuntimeRegistryError("invalid_runtime_record")
        raw_installed_packages = payload.get("installed_packages", {})
        if (
            not isinstance(raw_installed_packages, dict)
            or any(not isinstance(name, str) for name in raw_installed_packages)
        ):
            raise ManagedRuntimeRegistryError("invalid_runtime_installed_packages")
        installed_packages = tuple(sorted(raw_installed_packages.items()))
        target = payload["target"]
        if (
            not isinstance(target, dict)
            or set(target) != {"os_name", "architecture", "backend", "abi"}
            or any(not isinstance(target[key], str) for key in target)
        ):
            raise ManagedRuntimeRegistryError("invalid_runtime_target")
        try:
            platform_target = PlatformTarget(
                target["os_name"], target["architecture"], target["backend"], target["abi"]
            )
        except (TypeError, ValueError) as exc:
            raise ManagedRuntimeRegistryError("invalid_runtime_target") from exc
        return cls(
            runtime_id=payload["runtime_id"],
            version=payload["version"],
            target=platform_target,
            package_sha256=payload.get("package_sha256"),
            manifest_sequence=payload.get("manifest_sequence"),
            manifest_sha256=payload.get("manifest_sha256"),
            candidate_fingerprint=payload["candidate_fingerprint"],
            package_directory=payload["package_directory"],
            entrypoint=payload["entrypoint"],
            installed_at=payload["installed_at"],
            active=payload["active"],
            installed_packages=installed_packages,
            source_kind=payload.get("source_kind", "signed_manifest_v2"),
            upstream_source=payload.get("upstream_source"),
            wheelhouse_fingerprint=payload.get("wheelhouse_fingerprint"),
            python_version=payload.get("python_version"),
            release_repository=payload.get("release_repository"),
            release_tag=payload.get("release_tag"),
            asset_name=payload.get("asset_name"),
            asset_url=payload.get("asset_url"),
            asset_size_bytes=payload.get("asset_size_bytes"),
            asset_sha256=payload.get("asset_sha256"),
            publisher_sha256=payload.get("publisher_sha256"),
            publisher_digest_status=payload.get("publisher_digest_status"),
            bundle_fingerprint=payload.get("bundle_fingerprint"),
            bundle_sha256=payload.get("bundle_sha256"),
            bundle_size_bytes=payload.get("bundle_size_bytes"),
        )


class ManagedRuntimeRegistry:
    """Atomic, private JSON inventory for installed runtime records.

    The caller must provide an existing application state root. Construction and
    reads never create directories or provision missing registry state.
    """

    FILE_NAME = "managed-runtimes.json"

    def __init__(self, app_state_root: str | Path) -> None:
        root = Path(app_state_root).expanduser()
        if not root.is_absolute() or root.is_symlink() or not root.is_dir():
            raise ManagedRuntimeRegistryError("unsafe_application_state_root")
        self._root = root.resolve(strict=True)
        self._path = self._root / self.FILE_NAME
        self._lock = RLock()

    @staticmethod
    def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ManagedRuntimeRegistryError("duplicate_runtime_registry_key")
            result[key] = value
        return result

    def list(self) -> list[RuntimeRecord]:
        with self._lock:
            if self._path.is_symlink():
                raise ManagedRuntimeRegistryError("unsafe_runtime_registry")
            if not self._path.exists():
                return []
            if (
                not self._path.is_file()
                or self._path.stat().st_size > _MAX_REGISTRY_BYTES
            ):
                raise ManagedRuntimeRegistryError("unsafe_runtime_registry")
            try:
                payload = json.loads(
                    self._path.read_text(encoding="utf-8"),
                    object_pairs_hook=self._reject_duplicate_keys,
                )
            except (OSError, UnicodeError, ValueError, RecursionError) as exc:
                raise ManagedRuntimeRegistryError("invalid_runtime_registry") from exc
            if (
                not isinstance(payload, dict)
                or set(payload) != {"schema_version", "runtimes"}
                or type(payload.get("schema_version")) is not int
                or payload["schema_version"] != 1
                or not isinstance(payload["runtimes"], list)
                or len(payload["runtimes"]) > _MAX_RECORDS
            ):
                raise ManagedRuntimeRegistryError("invalid_runtime_registry")
            records = [RuntimeRecord.from_dict(item) for item in payload["runtimes"]]
            identities = [record.identity for record in records]
            if len(identities) != len(set(identities)):
                raise ManagedRuntimeRegistryError("duplicate_runtime_identity")
            active_keys = [
                (record.runtime_id, record.target)
                for record in records if record.active
            ]
            if len(active_keys) != len(set(active_keys)):
                raise ManagedRuntimeRegistryError("multiple_active_runtime_versions")
            return records

    def _save(self, records: list[RuntimeRecord]) -> None:
        if len(records) > _MAX_RECORDS:
            raise ManagedRuntimeRegistryError("runtime_registry_capacity_exceeded")
        identities = [record.identity for record in records]
        if len(identities) != len(set(identities)):
            raise ManagedRuntimeRegistryError("duplicate_runtime_identity")
        active_keys = [
            (record.runtime_id, record.target) for record in records if record.active
        ]
        if len(active_keys) != len(set(active_keys)):
            raise ManagedRuntimeRegistryError("multiple_active_runtime_versions")
        payload = json.dumps(
            {"schema_version": 1, "runtimes": [record.to_dict() for record in records]},
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        previous_payload = self._read_current_payload()
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=".managed-runtimes-", dir=self._root
        )
        try:
            if os.name != "nt":
                os.fchmod(descriptor, 0o600)
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            if self._path.is_symlink():
                raise ManagedRuntimeRegistryError("unsafe_runtime_registry")
            os.replace(temporary_path, self._path)
            if os.name != "nt":
                try:
                    self._fsync_root_directory()
                except OSError as exc:
                    try:
                        self._restore_previous_payload(payload, previous_payload)
                    except Exception as recovery_error:
                        raise ManagedRuntimeRegistryError(
                            "runtime_registry_commit_recovery_failed"
                        ) from recovery_error
                    raise ManagedRuntimeRegistryError(
                        "runtime_registry_commit_failed"
                    ) from exc
        finally:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass

    def _read_current_payload(self) -> bytes | None:
        if self._path.is_symlink():
            raise ManagedRuntimeRegistryError("unsafe_runtime_registry")
        if not self._path.exists():
            return None
        if not self._path.is_file() or self._path.stat().st_size > _MAX_REGISTRY_BYTES:
            raise ManagedRuntimeRegistryError("unsafe_runtime_registry")
        try:
            return self._path.read_bytes()
        except OSError as exc:
            raise ManagedRuntimeRegistryError("runtime_registry_read_failed") from exc

    def _restore_previous_payload(
        self,
        published_payload: bytes,
        previous_payload: bytes | None,
    ) -> None:
        if self._path.is_symlink():
            raise ManagedRuntimeRegistryError("unsafe_runtime_registry")
        current_payload = self._read_current_payload()
        if current_payload != published_payload:
            raise ManagedRuntimeRegistryError("runtime_registry_commit_state_changed")

        if previous_payload is None:
            self._path.unlink()
        else:
            descriptor, temporary_path = tempfile.mkstemp(
                prefix=".managed-runtimes-restore-", dir=self._root
            )
            try:
                if os.name != "nt":
                    os.fchmod(descriptor, 0o600)
                with os.fdopen(descriptor, "wb") as stream:
                    stream.write(previous_payload)
                    stream.flush()
                    os.fsync(stream.fileno())
                if self._path.is_symlink() or self._read_current_payload() != published_payload:
                    raise ManagedRuntimeRegistryError(
                        "runtime_registry_commit_state_changed"
                    )
                os.replace(temporary_path, self._path)
            finally:
                try:
                    os.unlink(temporary_path)
                except FileNotFoundError:
                    pass

        self._fsync_root_directory()

    def _fsync_root_directory(self) -> None:
        descriptor = os.open(
            self._root,
            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0),
        )
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def get(
        self, runtime_id: str, version: str, target: PlatformTarget
    ) -> RuntimeRecord | None:
        if not isinstance(target, PlatformTarget):
            raise ManagedRuntimeRegistryError("invalid_runtime_target")
        return next(
            (
                record for record in self.list()
                if record.runtime_id == runtime_id
                and record.version == version
                and record.target == target
            ),
            None,
        )

    def register(self, record: RuntimeRecord) -> RuntimeRecord:
        if not isinstance(record, RuntimeRecord):
            raise ManagedRuntimeRegistryError("invalid_runtime_record")
        with managed_runtime_file_lock(self._root), self._lock:
            records = self.list()
            for existing in records:
                if existing.identity == record.identity:
                    if existing != record:
                        raise ManagedRuntimeRegistryError("runtime_record_conflict")
                    return existing
            records.append(record)
            self._save(records)
            return record

    def register_many(self, records: list[RuntimeRecord]) -> list[RuntimeRecord]:
        """Atomically publish a complete dependency closure as inactive inventory."""
        if not isinstance(records, list) or not records or any(
            not isinstance(record, RuntimeRecord) or record.active for record in records
        ):
            raise ManagedRuntimeRegistryError("invalid_runtime_records")
        with managed_runtime_file_lock(self._root), self._lock:
            existing = self.list()
            by_identity = {record.identity: record for record in existing}
            additions: list[RuntimeRecord] = []
            for record in records:
                current = by_identity.get(record.identity)
                if current is not None:
                    if current != record:
                        raise ManagedRuntimeRegistryError("runtime_record_conflict")
                    continue
                if any(item.identity == record.identity for item in additions):
                    raise ManagedRuntimeRegistryError("duplicate_runtime_identity")
                additions.append(record)
            if not additions:
                return records
            self._save(existing + additions)
            return records

    def register_and_activate(self, record: RuntimeRecord) -> RuntimeRecord:
        """Atomically register one validated install and activate its exact identity."""
        if not isinstance(record, RuntimeRecord) or record.active:
            raise ManagedRuntimeRegistryError("invalid_runtime_activation_record")
        with managed_runtime_file_lock(self._root), self._lock:
            records = self.list()
            selected = next(
                (item for item in records if item.identity == record.identity),
                None,
            )
            if selected is not None and replace(selected, active=False) != record:
                raise ManagedRuntimeRegistryError("runtime_record_conflict")
            if selected is None:
                records.append(record)

            updated = [
                replace(
                    item,
                    active=(item.identity == record.identity),
                )
                if item.runtime_id == record.runtime_id and item.target == record.target
                else item
                for item in records
            ]
            self._save(updated)
            return next(item for item in updated if item.identity == record.identity)

    def set_active(
        self, runtime_id: str, version: str, target: PlatformTarget, active: bool
    ) -> RuntimeRecord:
        if (
            not isinstance(runtime_id, str)
            or not isinstance(version, str)
            or not isinstance(target, PlatformTarget)
            or type(active) is not bool
        ):
            raise ManagedRuntimeRegistryError("invalid_runtime_activation_update")
        with managed_runtime_file_lock(self._root), self._lock:
            records = self.list()
            selected_index = next(
                (
                    index for index, record in enumerate(records)
                    if record.runtime_id == runtime_id
                    and record.version == version
                    and record.target == target
                ),
                None,
            )
            if selected_index is None:
                raise KeyError("runtime_not_registered")
            selected = records[selected_index]
            if active:
                records = [
                    replace(item, active=(index == selected_index))
                    if item.runtime_id == runtime_id and item.target == target
                    else item
                    for index, item in enumerate(records)
                ]
            else:
                records[selected_index] = replace(selected, active=False)
            self._save(records)
            return records[selected_index]

    def synchronize_active(
        self,
        active_records: list[RuntimeRecord] | tuple[RuntimeRecord, ...],
        *,
        clear_all: bool = False,
        active: bool = True,
    ) -> list[RuntimeRecord]:
        """Atomically reconcile active flags for one activation closure.

        Every selected record must already exist with identical immutable
        installation metadata. The complete set of active-flag changes is
        published with one registry replacement, so a process crash cannot
        expose a partially synchronized dependency closure.
        """
        if (
            not isinstance(active_records, (list, tuple))
            or type(clear_all) is not bool
            or type(active) is not bool
            or (not active_records and not clear_all)
            or (clear_all and bool(active_records))
            or any(not isinstance(record, RuntimeRecord) for record in active_records)
        ):
            raise ManagedRuntimeRegistryError("invalid_runtime_activation_sync")
        identities = [record.identity for record in active_records]
        if len(identities) != len(set(identities)):
            raise ManagedRuntimeRegistryError("duplicate_runtime_activation_identity")
        selected = set(identities)
        scoped_targets = {
            (record.runtime_id, record.target) for record in active_records
        }

        with managed_runtime_file_lock(self._root), self._lock:
            records = self.list()
            by_identity = {record.identity: record for record in records}
            for requested in active_records:
                installed = by_identity.get(requested.identity)
                if installed is None:
                    raise KeyError("runtime_not_registered")
                if replace(requested, active=installed.active) != installed:
                    raise ManagedRuntimeRegistryError("runtime_record_conflict")

            updated: list[RuntimeRecord] = []
            for existing in records:
                in_scope = clear_all or (
                    (existing.runtime_id, existing.target) in scoped_targets
                )
                should_be_active = in_scope and active and existing.identity in selected
                if existing.active == should_be_active:
                    updated.append(existing)
                    continue
                updated.append(replace(existing, active=should_be_active))

            if updated != records:
                self._save(updated)
            return updated

    def active(self, runtime_id: str, target: PlatformTarget) -> RuntimeRecord | None:
        if not isinstance(target, PlatformTarget):
            raise ManagedRuntimeRegistryError("invalid_runtime_target")
        return next(
            (
                record for record in self.list()
                if record.runtime_id == runtime_id
                and record.target == target
                and record.active
            ),
            None,
        )


