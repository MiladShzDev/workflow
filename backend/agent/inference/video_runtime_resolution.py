"""Fail-closed resolution of exact managed video Runtime/host readiness.

This module composes the existing managed Runtime registry, trusted installed
closure resolver and exact-record-bound release probe callbacks. It does not
install or activate runtimes and never treats host/device enumeration as proof
of actual device execution.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Protocol

from agent.inference.runtime_activation import RuntimeActivationError
from agent.inference.runtime_activation_controller import ResolvedRuntimeActivation
from agent.inference.runtime_inference_adapters import RuntimeInferenceHostTarget
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_probe_callbacks import RuntimeProbePolicyError
from agent.inference.runtime_probe_runner import RuntimeProbeExecutionError
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistry,
    ManagedRuntimeRegistryError,
    RuntimeRecord,
)
from agent.inference.video_generation_execution_contract import (
    VideoGenerationDriverDescriptor,
    VideoGenerationExecutionRegistry,
)
from agent.inference.video_model_resolution import VideoModelResolution

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_CAPABILITY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/+-]{0,255}\Z")


class VideoRuntimeProbe(Protocol):
    """Release-composed exact-record probe callbacks."""

    registry: ManagedRuntimeRegistry

    def health_check(self, executable: Path) -> bool: ...

    def capability_probe(self, executable: Path) -> frozenset[str]: ...


class VideoRuntimeClosureResolver(Protocol):
    """Trusted bridge to the signed catalog and installed dependency closure."""

    registry: ManagedRuntimeRegistry

    def resolve(self, runtime_id: str, version: str) -> ResolvedRuntimeActivation: ...


@dataclass(frozen=True, slots=True)
class VideoRuntimeIdentity:
    """Immutable installed Runtime identity, including its signed package-closure fingerprint."""

    runtime_id: str
    version: str
    target: PlatformTarget
    candidate_fingerprint: str
    package_sha256: str
    manifest_sequence: int
    manifest_sha256: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.runtime_id, str)
            or not _TOKEN.fullmatch(self.runtime_id)
            or not isinstance(self.version, str)
            or not self.version
            or self.version != self.version.strip()
            or len(self.version) > 128
            or not isinstance(self.target, PlatformTarget)
            or not isinstance(self.candidate_fingerprint, str)
            or not _SHA256.fullmatch(self.candidate_fingerprint)
            or not isinstance(self.package_sha256, str)
            or not _SHA256.fullmatch(self.package_sha256)
            or type(self.manifest_sequence) is not int
            or self.manifest_sequence < 1
            or not isinstance(self.manifest_sha256, str)
            or not _SHA256.fullmatch(self.manifest_sha256)
        ):
            raise ValueError("video_runtime_identity_invalid")


@dataclass(frozen=True, slots=True)
class VideoRuntimeResolution:
    """Readiness projection separating host, Runtime build and Driver evidence."""

    state: str
    driver_id: str
    host_target: PlatformTarget
    runtime: VideoRuntimeIdentity | None
    runtime_capabilities: tuple[str, ...]
    required_runtime_capabilities: tuple[str, ...]
    missing_runtime_capabilities: tuple[str, ...]
    required_compute_capabilities: tuple[str, ...]
    missing_compute_capabilities: tuple[str, ...]
    actual_device_selection: str = "unverified"
    reason_code: str | None = None

    def __post_init__(self) -> None:
        if (
            self.state not in {"ready", "blocked"}
            or not isinstance(self.driver_id, str)
            or not _TOKEN.fullmatch(self.driver_id)
            or not isinstance(self.host_target, PlatformTarget)
            or (self.runtime is not None and not isinstance(self.runtime, VideoRuntimeIdentity))
            or any(
                not isinstance(values, tuple)
                or any(not isinstance(item, str) or not _CAPABILITY.fullmatch(item) for item in values)
                or len(set(values)) != len(values)
                for values in (
                    self.runtime_capabilities,
                    self.required_runtime_capabilities,
                    self.missing_runtime_capabilities,
                    self.required_compute_capabilities,
                    self.missing_compute_capabilities,
                )
            )
            or self.actual_device_selection != "unverified"
            or (self.state == "ready" and (self.runtime is None or self.reason_code is not None
                or self.missing_runtime_capabilities or self.missing_compute_capabilities))
            or (self.state == "blocked" and (
                not isinstance(self.reason_code, str) or not self.reason_code
            ))
        ):
            raise ValueError("video_runtime_resolution_invalid")

    @property
    def ready(self) -> bool:
        return self.state == "ready"

    def to_dict(self) -> dict[str, object]:
        """Return a bounded JSON-compatible readiness response."""
        runtime = self.runtime
        return {
            "state": self.state,
            "driver_id": self.driver_id,
            "host_target": {
                "os_name": self.host_target.os_name,
                "architecture": self.host_target.architecture,
                "backend": self.host_target.backend,
                "abi": self.host_target.abi,
            },
            "runtime": None if runtime is None else {
                "runtime_id": runtime.runtime_id,
                "version": runtime.version,
                "candidate_fingerprint": runtime.candidate_fingerprint,
                "package_sha256": runtime.package_sha256,
                "manifest_sequence": runtime.manifest_sequence,
                "manifest_sha256": runtime.manifest_sha256,
                "target": {
                    "os_name": runtime.target.os_name,
                    "architecture": runtime.target.architecture,
                    "backend": runtime.target.backend,
                    "abi": runtime.target.abi,
                },
            },
            "runtime_capabilities": list(self.runtime_capabilities),
            "runtime_build_capabilities": list(self.runtime_capabilities),
            "required_runtime_capabilities": list(self.required_runtime_capabilities),
            "driver_required_runtime_capabilities": list(self.required_runtime_capabilities),
            "missing_runtime_capabilities": list(self.missing_runtime_capabilities),
            "required_compute_capabilities": list(self.required_compute_capabilities),
            "driver_required_compute_capabilities": list(self.required_compute_capabilities),
            "missing_compute_capabilities": list(self.missing_compute_capabilities),
            "compute_backend": self.host_target.backend,
            "host_compute_backend": self.host_target.backend,
            "actual_device_selection": self.actual_device_selection,
            "reason_code": self.reason_code,
        }


class VideoRuntimeCompatibilityResolver:
    """Resolve one Driver against one exact active, signed and freshly probed Runtime.

    The supplied closure resolver must be the application-composed
    InstalledRuntimeClosureResolver backed by RuntimeConsentCandidateProvider's
    fresh signed-catalog lookup. Probe callbacks must be the existing
    RuntimeProbeCallbacks bound to the same ManagedRuntimeRegistry.
    """

    def __init__(
        self,
        *,
        registry: ManagedRuntimeRegistry,
        runtime_root: str | Path,
        closure_resolver: VideoRuntimeClosureResolver,
        probes: VideoRuntimeProbe,
        driver_registry: VideoGenerationExecutionRegistry,
    ) -> None:
        if not isinstance(registry, ManagedRuntimeRegistry):
            raise TypeError("managed_runtime_registry_required")
        root = Path(runtime_root)
        if (
            not root.is_absolute()
            or root.is_symlink()
            or not root.parent.is_dir()
            or root.parent.is_symlink()
            or (root.exists() and not root.is_dir())
        ):
            raise ValueError("video_runtime_root_invalid")
        if getattr(closure_resolver, "registry", None) is not registry:
            raise ValueError("video_runtime_closure_registry_mismatch")
        if not callable(getattr(closure_resolver, "resolve", None)):
            raise TypeError("trusted_video_runtime_closure_resolver_required")
        if not callable(getattr(probes, "health_check", None)) or not callable(
            getattr(probes, "capability_probe", None)
        ):
            raise TypeError("release_owned_video_runtime_probes_required")
        if getattr(probes, "registry", None) is not registry:
            raise ValueError("video_runtime_probe_registry_mismatch")
        if not isinstance(driver_registry, VideoGenerationExecutionRegistry):
            raise TypeError("trusted_video_generation_driver_registry_required")
        self._registry = registry
        self._runtime_root = root.parent.resolve(strict=True) / root.name
        self._closure_resolver = closure_resolver
        self._probes = probes
        self._drivers = driver_registry

    def resolve(
        self,
        *,
        model: VideoModelResolution,
        driver_id: str,
        mode: str,
        host_target: PlatformTarget,
    ) -> VideoRuntimeResolution:
        if not isinstance(model, VideoModelResolution):
            raise TypeError("video_runtime_model_resolution_required")
        if not isinstance(driver_id, str) or not _TOKEN.fullmatch(driver_id):
            raise ValueError("video_runtime_driver_id_invalid")
        if not isinstance(host_target, PlatformTarget):
            raise TypeError("video_runtime_host_target_required")
        if not isinstance(mode, str) or not _TOKEN.fullmatch(mode):
            raise ValueError("video_runtime_mode_invalid")

        driver = self._drivers.descriptor(driver_id)
        if driver is None:
            return VideoRuntimeResolution(
                state="blocked",
                driver_id=driver_id,
                host_target=host_target,
                runtime=None,
                runtime_capabilities=(),
                required_runtime_capabilities=(),
                missing_runtime_capabilities=(),
                required_compute_capabilities=(),
                missing_compute_capabilities=(),
                reason_code="VIDEO_DRIVER_NOT_REGISTERED",
            )
        required = tuple(driver.required_runtime_capabilities)
        required_compute = tuple(driver.required_compute_capabilities)
        if not model.ready:
            return self._blocked(
                driver, host_target, required,
                model.reason_code or "VIDEO_MODEL_NOT_READY",
            )
        capabilities = model.capabilities
        if (
            capabilities is None
            or model.model.task != "video_generation"
            or model.model.architecture not in driver.architectures
            or model.model.task not in driver.tasks
            or mode not in driver.modes
            or mode not in capabilities.modes
            or model.model.artifact_format not in driver.artifact_formats
            or tuple(sorted(item.role for item in model.artifacts))
            != tuple(sorted(driver.artifact_roles))
        ):
            return self._blocked(
                driver, host_target, required, "VIDEO_DRIVER_CAPABILITY_MISMATCH"
            )

        expected_host = RuntimeInferenceHostTarget(
            host_target.os_name,
            host_target.architecture,
            host_target.abi,
            host_target.backend,
        )
        if expected_host not in driver.host_targets:
            return self._blocked(
                driver, host_target, required, "VIDEO_HOST_INCOMPATIBLE"
            )
        if host_target.backend != "cpu" and not required_compute:
            return self._blocked(
                driver, host_target, required, "VIDEO_COMPUTE_BACKEND_UNQUALIFIED"
            )

        try:
            records = self._registry.list()
        except (ManagedRuntimeRegistryError, OSError, ValueError):
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_REGISTRY_UNAVAILABLE"
            )
        runtime_records = [item for item in records if item.runtime_id == driver.runtime_id]
        if not runtime_records:
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_NOT_FOUND"
            )
        target_records = [item for item in runtime_records if item.target == host_target]
        if not target_records:
            return self._blocked(
                driver, host_target, required, "VIDEO_HOST_INCOMPATIBLE"
            )
        active_records = [item for item in target_records if item.active]
        if not active_records:
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_INACTIVE"
            )
        if len(active_records) != 1:
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_IDENTITY_AMBIGUOUS"
            )

        active = active_records[0]
        if not self._runtime_root.is_dir() or self._runtime_root.is_symlink():
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_UNAVAILABLE",
                runtime=self._identity(active),
            )
        if (
            active.source_kind != "signed_manifest_v2"
            or active.package_sha256 is None
            or active.manifest_sequence is None
            or active.manifest_sha256 is None
        ):
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_UNTRUSTED"
            )

        try:
            closure = self._closure_resolver.resolve(active.runtime_id, active.version)
        except RuntimeActivationError:
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_CATALOG_UNAVAILABLE",
                runtime=self._identity(active),
            )
        try:
            closure_valid = (
                isinstance(closure, ResolvedRuntimeActivation)
                and isinstance(closure.records, tuple)
                and bool(closure.records)
                and all(isinstance(item, RuntimeRecord) for item in closure.records)
                and closure.records[-1].identity == active.identity
                and closure.records[-1] == active
                and all(
                    item.target == host_target
                    and item.active
                    and self._registry.get(item.runtime_id, item.version, item.target) == item
                    for item in closure.records
                )
                and isinstance(closure.required_capabilities, Mapping)
            )
        except (ManagedRuntimeRegistryError, OSError, ValueError):
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_REGISTRY_UNAVAILABLE",
                runtime=self._identity(active),
            )
        if not closure_valid:
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_IDENTITY_MISMATCH",
                runtime=self._identity(active),
            )

        root_capabilities: frozenset[str] | None = None
        try:
            for record in closure.records:
                executable = self._entrypoint(record)
                if self._probes.health_check(executable) is not True:
                    return self._blocked(
                        driver, host_target, required, "VIDEO_RUNTIME_PROBE_FAILED",
                        runtime=self._identity(active),
                    )
                probed = self._probes.capability_probe(executable)
                if (
                    not isinstance(probed, frozenset)
                    or any(not isinstance(item, str) or not _CAPABILITY.fullmatch(item) for item in probed)
                ):
                    return self._blocked(
                        driver, host_target, required, "VIDEO_RUNTIME_PROBE_FAILED",
                        runtime=self._identity(active),
                    )
                package_required = closure.required_capabilities.get(record.runtime_id, ())
                if (
                    not isinstance(package_required, tuple)
                    or any(
                        not isinstance(item, str) or not _CAPABILITY.fullmatch(item)
                        for item in package_required
                    )
                    or len(set(package_required)) != len(package_required)
                ):
                    return self._blocked(
                        driver, host_target, required, "VIDEO_RUNTIME_CATALOG_UNAVAILABLE",
                        runtime=self._identity(active),
                    )
                if not set(package_required).issubset(probed):
                    return self._blocked(
                        driver, host_target, required, "VIDEO_RUNTIME_CAPABILITY_MISSING",
                        runtime=self._identity(active),
                    )
                if record.identity == active.identity:
                    root_capabilities = probed
        except (
            ManagedRuntimeRegistryError,
            OSError,
            RuntimeProbeExecutionError,
            RuntimeProbePolicyError,
            ValueError,
        ):
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_PROBE_FAILED",
                runtime=self._identity(active),
            )

        if root_capabilities is None:
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_IDENTITY_MISMATCH",
                runtime=self._identity(active),
            )
        try:
            current_active = self._registry.active(driver.runtime_id, host_target)
        except (ManagedRuntimeRegistryError, OSError, ValueError):
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_REGISTRY_UNAVAILABLE",
                runtime=self._identity(active),
            )
        if current_active is None:
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_INACTIVE",
                runtime=self._identity(active),
            )
        if current_active != active:
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_IDENTITY_MISMATCH",
                runtime=self._identity(active),
            )
        try:
            closure_unchanged = all(
                self._registry.get(item.runtime_id, item.version, item.target) == item
                and item.active
                for item in closure.records
            )
        except (ManagedRuntimeRegistryError, OSError, ValueError):
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_REGISTRY_UNAVAILABLE",
                runtime=self._identity(active),
            )
        if not closure_unchanged:
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_IDENTITY_MISMATCH",
                runtime=self._identity(active),
            )
        missing = tuple(sorted(set(required) - set(root_capabilities)))
        if missing:
            return self._blocked(
                driver, host_target, required, "VIDEO_RUNTIME_CAPABILITY_MISSING",
                runtime=self._identity(active),
                capabilities=tuple(sorted(root_capabilities)),
                missing=missing,
            )
        missing_compute = tuple(
            sorted(set(required_compute) - set(root_capabilities))
        )
        if missing_compute:
            return self._blocked(
                driver, host_target, required, "VIDEO_COMPUTE_BACKEND_UNQUALIFIED",
                runtime=self._identity(active),
                capabilities=tuple(sorted(root_capabilities)),
                missing_compute=missing_compute,
            )

        return VideoRuntimeResolution(
            state="ready",
            driver_id=driver.driver_id,
            host_target=host_target,
            runtime=self._identity(active),
            runtime_capabilities=tuple(sorted(root_capabilities)),
            required_runtime_capabilities=required,
            missing_runtime_capabilities=(),
            required_compute_capabilities=required_compute,
            missing_compute_capabilities=(),
        )

    def _entrypoint(self, record: RuntimeRecord) -> Path:
        if not self._runtime_root.is_dir() or self._runtime_root.is_symlink():
            raise ValueError("video_runtime_root_unavailable")
        relative_parts = (
            *PurePosixPath(record.package_directory).parts,
            *PurePosixPath(record.entrypoint).parts,
        )
        if (
            not relative_parts
            or any(part in {"", ".", ".."} for part in relative_parts)
            or PurePosixPath(record.package_directory).is_absolute()
            or PurePosixPath(record.entrypoint).is_absolute()
        ):
            raise ValueError("video_runtime_entrypoint_invalid")
        cursor = self._runtime_root
        for part in relative_parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise ValueError("video_runtime_entrypoint_unsafe")
        try:
            resolved = cursor.resolve(strict=True)
        except (OSError, RuntimeError, ValueError) as exc:
            raise ValueError("video_runtime_entrypoint_unavailable") from exc
        if (
            not resolved.is_relative_to(self._runtime_root)
            or not resolved.is_file()
            or not os.access(resolved, os.X_OK)
        ):
            raise ValueError("video_runtime_entrypoint_unavailable")
        return resolved

    @staticmethod
    def _identity(record: RuntimeRecord) -> VideoRuntimeIdentity:
        if (
            record.source_kind != "signed_manifest_v2"
            or not isinstance(record.package_sha256, str)
            or not isinstance(record.manifest_sequence, int)
            or isinstance(record.manifest_sequence, bool)
            or not isinstance(record.manifest_sha256, str)
        ):
            raise ValueError("video_runtime_signed_identity_required")
        return VideoRuntimeIdentity(
            runtime_id=record.runtime_id,
            version=record.version,
            target=record.target,
            candidate_fingerprint=record.candidate_fingerprint,
            package_sha256=record.package_sha256,
            manifest_sequence=record.manifest_sequence,
            manifest_sha256=record.manifest_sha256,
        )

    @staticmethod
    def _blocked(
        driver: VideoGenerationDriverDescriptor,
        host_target: PlatformTarget,
        required: tuple[str, ...],
        reason_code: str,
        *,
        runtime: VideoRuntimeIdentity | None = None,
        capabilities: tuple[str, ...] = (),
        missing: tuple[str, ...] = (),
        missing_compute: tuple[str, ...] = (),
    ) -> VideoRuntimeResolution:
        return VideoRuntimeResolution(
            state="blocked",
            driver_id=driver.driver_id,
            host_target=host_target,
            runtime=runtime,
            runtime_capabilities=capabilities,
            required_runtime_capabilities=required,
            missing_runtime_capabilities=missing,
            required_compute_capabilities=tuple(driver.required_compute_capabilities),
            missing_compute_capabilities=missing_compute,
            reason_code=reason_code,
        )
