"""Model-agnostic, fail-closed execution contract for local video runtimes."""

from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import logging
import math
import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any, Protocol

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_runtime_observability import (
    VideoRuntimeEventObserver,
    emit_video_runtime_event,
    normalize_video_progress_stage,
)

logger = logging.getLogger(__name__)

_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/+-]{0,255}")
_CAPABILITY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_MEDIA_TYPE = re.compile(r"video/[a-z0-9.+-]{1,64}")
_MAX_PARAMETERS_BYTES = 64 * 1024
_MAX_OUTPUT_BYTES = 512 * 1024 * 1024


def _token(value: object, field: str) -> None:
    if (
        not isinstance(value, str)
        or value != value.strip()
        or not _TOKEN.fullmatch(value)
    ):
        raise ValueError(f"video_execution_{field}_invalid")


@dataclass(frozen=True, slots=True)
class VideoModelIdentity:
    """Canonical model identity resolved by trusted application inventory."""

    model_id: str
    revision: str
    architecture: str
    task: str
    artifact_format: str
    fingerprint: str

    def __post_init__(self) -> None:
        for name in ("model_id", "revision", "architecture", "task", "artifact_format"):
            _token(getattr(self, name), name)
        if not isinstance(self.fingerprint, str) or not _SHA256.fullmatch(
            self.fingerprint
        ):
            raise ValueError("video_execution_model_fingerprint_invalid")


@dataclass(frozen=True, slots=True)
class VideoRuntimeIdentity:
    """Immutable installed Runtime identity bound to its signed package closure."""

    runtime_id: str
    version: str
    target: PlatformTarget
    candidate_fingerprint: str
    package_sha256: str
    manifest_sequence: int
    manifest_sha256: str

    def __post_init__(self) -> None:
        _token(self.runtime_id, "runtime_id")
        if (
            not isinstance(self.version, str)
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
class VideoModelArtifact:
    """Verified local artifact reference, optionally bound to its approved package root."""

    role: str
    path: Path
    size_bytes: int
    sha256: str
    package_root: Path | None = None

    def __post_init__(self) -> None:
        _token(self.role, "artifact_role")
        if (
            not isinstance(self.path, Path)
            or not self.path.is_absolute()
            or self.path.is_symlink()
            or type(self.size_bytes) is not int
            or self.size_bytes <= 0
            or not isinstance(self.sha256, str)
            or not _SHA256.fullmatch(self.sha256)
        ):
            raise ValueError("video_execution_artifact_invalid")
        if self.package_root is not None:
            if (
                not isinstance(self.package_root, Path)
                or not self.package_root.is_absolute()
                or self.package_root.is_symlink()
                or not self.package_root.is_dir()
            ):
                raise ValueError("video_execution_artifact_root_invalid")
            try:
                root = self.package_root.resolve(strict=True)
                artifact = self.path.resolve(strict=True)
            except (OSError, RuntimeError) as exc:
                raise ValueError("video_execution_artifact_invalid") from exc
            if (
                not artifact.is_relative_to(root)
                or artifact == root
                or not artifact.is_file()
                or self.path.is_symlink()
            ):
                raise ValueError("video_execution_artifact_invalid")
            object.__setattr__(self, "package_root", root)
            object.__setattr__(self, "path", artifact)


@dataclass(frozen=True, slots=True)
class VideoExecutionRequest:
    """Engine-neutral request after trusted model/runtime/host resolution."""

    request_id: str
    runtime_id: str
    host_target: RuntimeInferenceHostTarget
    model: VideoModelIdentity
    mode: str
    prompt: str
    parameters: Mapping[str, Any]
    artifacts: tuple[VideoModelArtifact, ...]
    timeout_seconds: int
    runtime_identity: VideoRuntimeIdentity | None = None
    progress_callback: Callable[[int, str], None] | None = None

    def __post_init__(self) -> None:
        _token(self.request_id, "request_id")
        _token(self.runtime_id, "runtime_id")
        _token(self.mode, "mode")
        if not isinstance(self.host_target, RuntimeInferenceHostTarget):
            raise TypeError("video_execution_host_target_invalid")
        if not isinstance(self.model, VideoModelIdentity):
            raise TypeError("video_execution_model_invalid")
        if self.model.task != "video_generation":
            raise ValueError("video_execution_task_unsupported")
        if (
            not isinstance(self.prompt, str)
            or not self.prompt.strip()
            or "\x00" in self.prompt
            or len(self.prompt) > 12_000
            or type(self.timeout_seconds) is not int
            or not 1 <= self.timeout_seconds <= 6 * 60 * 60
            or not isinstance(self.artifacts, tuple)
            or not self.artifacts
            or any(not isinstance(item, VideoModelArtifact) for item in self.artifacts)
            or len({item.role for item in self.artifacts}) != len(self.artifacts)
            or len(
                {
                    item.package_root
                    for item in self.artifacts
                    if item.package_root is not None
                }
            )
            > 1
            or (
                any(item.package_root is not None for item in self.artifacts)
                and any(item.package_root is None for item in self.artifacts)
            )
            or not isinstance(self.parameters, Mapping)
            or (
                self.runtime_identity is not None
                and (
                    not isinstance(self.runtime_identity, VideoRuntimeIdentity)
                    or self.runtime_identity.runtime_id != self.runtime_id
                    or self.runtime_identity.target.os_name != self.host_target.os_name
                    or self.runtime_identity.target.architecture
                    != self.host_target.architecture
                    or self.runtime_identity.target.abi != self.host_target.abi
                    or self.runtime_identity.target.backend != self.host_target.backend
                )
            )
            or (
                self.progress_callback is not None
                and not callable(self.progress_callback)
            )
        ):
            raise ValueError("video_execution_request_invalid")
        parameters = dict(self.parameters)
        if any(
            not isinstance(key, str)
            or not _TOKEN.fullmatch(key)
            or type(value) not in (str, int, float, bool, type(None))
            for key, value in parameters.items()
        ):
            raise ValueError("video_execution_parameters_invalid")
        try:
            encoded = json.dumps(
                parameters,
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ValueError("video_execution_parameters_invalid") from exc
        if len(encoded) > _MAX_PARAMETERS_BYTES:
            raise ValueError("video_execution_parameters_too_large")
        object.__setattr__(self, "parameters", MappingProxyType(parameters))

    @property
    def artifact_fingerprint(self) -> str:
        canonical = [
            {"role": item.role, "size_bytes": item.size_bytes, "sha256": item.sha256}
            for item in sorted(self.artifacts, key=lambda artifact: artifact.role)
        ]
        encoded = json.dumps(canonical, separators=(",", ":"), sort_keys=True).encode(
            "utf-8"
        )
        return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class VideoExecutionResult:
    """Bounded media payload with exact Runtime/model provenance."""

    runtime_id: str
    model: VideoModelIdentity
    media_type: str
    data: bytes
    width: int
    height: int
    frame_count: int
    fps: float
    driver_id: str | None = None
    host_target: RuntimeInferenceHostTarget | None = None
    artifact_fingerprint: str | None = None
    diagnostics: Mapping[str, Any] | None = None
    runtime_identity: VideoRuntimeIdentity | None = None

    def __post_init__(self) -> None:
        _token(self.runtime_id, "result_runtime_id")
        if self.driver_id is not None:
            _token(self.driver_id, "result_driver_id")
        if self.host_target is not None and not isinstance(
            self.host_target, RuntimeInferenceHostTarget
        ):
            raise ValueError("video_execution_result_host_target_invalid")
        if self.runtime_identity is not None and (
            not isinstance(self.runtime_identity, VideoRuntimeIdentity)
            or self.runtime_identity.runtime_id != self.runtime_id
            or self.host_target is None
            or self.runtime_identity.target.os_name != self.host_target.os_name
            or self.runtime_identity.target.architecture
            != self.host_target.architecture
            or self.runtime_identity.target.abi != self.host_target.abi
            or self.runtime_identity.target.backend != self.host_target.backend
        ):
            raise ValueError("video_execution_result_runtime_identity_invalid")
        if self.artifact_fingerprint is not None and (
            not isinstance(self.artifact_fingerprint, str)
            or not _SHA256.fullmatch(self.artifact_fingerprint)
        ):
            raise ValueError("video_execution_result_artifact_fingerprint_invalid")
        if not isinstance(self.model, VideoModelIdentity):
            raise TypeError("video_execution_result_model_invalid")
        if (
            not isinstance(self.media_type, str)
            or not _MEDIA_TYPE.fullmatch(self.media_type)
            or not isinstance(self.data, bytes)
            or not 16 <= len(self.data) <= _MAX_OUTPUT_BYTES
            or type(self.width) is not int
            or not 1 <= self.width <= 16_384
            or type(self.height) is not int
            or not 1 <= self.height <= 16_384
            or type(self.frame_count) is not int
            or not 1 <= self.frame_count <= 1_000_000
            or type(self.fps) not in (int, float)
            or not math.isfinite(float(self.fps))
            or not 0 < self.fps <= 240
            or (
                self.diagnostics is not None
                and not isinstance(self.diagnostics, Mapping)
            )
        ):
            raise ValueError("video_execution_result_invalid")
        if self.diagnostics is not None:
            try:
                encoded_diagnostics = json.dumps(
                    dict(self.diagnostics),
                    ensure_ascii=False,
                    allow_nan=False,
                    separators=(",", ":"),
                    sort_keys=True,
                ).encode("utf-8")
            except (TypeError, ValueError) as exc:
                raise ValueError("video_execution_result_diagnostics_invalid") from exc
            if len(encoded_diagnostics) > 64 * 1024:
                raise ValueError("video_execution_result_diagnostics_too_large")
            object.__setattr__(
                self, "diagnostics", MappingProxyType(dict(self.diagnostics))
            )

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.data).hexdigest()


@dataclass(frozen=True, slots=True)
class VideoGenerationDriverDescriptor:
    """Immutable application-owned declaration used for deterministic pre-dispatch matching."""

    driver_id: str
    runtime_id: str
    architectures: tuple[str, ...]
    tasks: tuple[str, ...]
    modes: tuple[str, ...]
    artifact_formats: tuple[str, ...]
    artifact_roles: tuple[str, ...]
    host_targets: tuple[RuntimeInferenceHostTarget, ...]
    parameter_names: tuple[str, ...]
    required_runtime_capabilities: tuple[str, ...] = ()
    required_compute_capabilities: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _token(self.driver_id, "driver_id")
        _token(self.runtime_id, "driver_runtime_id")
        for field_name in (
            "architectures",
            "tasks",
            "modes",
            "artifact_formats",
            "artifact_roles",
            "parameter_names",
        ):
            values = getattr(self, field_name)
            wildcard_fields = {
                "architectures",
                "modes",
                "artifact_formats",
                "artifact_roles",
                "parameter_names",
            }
            has_wildcard = isinstance(values, tuple) and "*" in values
            if (
                not isinstance(values, tuple)
                or (field_name != "parameter_names" and not values)
                or any(
                    not isinstance(item, str)
                    or (item != "*" and not _TOKEN.fullmatch(item))
                    for item in values
                )
                or (
                    has_wildcard
                    and (field_name not in wildcard_fields or values != ("*",))
                )
                or len(set(values)) != len(values)
            ):
                raise ValueError(f"video_execution_driver_{field_name}_invalid")
        if (
            not isinstance(self.host_targets, tuple)
            or not self.host_targets
            or any(
                not isinstance(item, RuntimeInferenceHostTarget)
                for item in self.host_targets
            )
            or len(set(self.host_targets)) != len(self.host_targets)
        ):
            raise ValueError("video_execution_driver_host_targets_invalid")
        if (
            not isinstance(self.required_runtime_capabilities, tuple)
            or any(
                not isinstance(item, str) or not _CAPABILITY.fullmatch(item)
                for item in self.required_runtime_capabilities
            )
            or len(set(self.required_runtime_capabilities))
            != len(self.required_runtime_capabilities)
        ):
            raise ValueError("video_execution_driver_runtime_capabilities_invalid")
        if (
            not isinstance(self.required_compute_capabilities, tuple)
            or any(
                not isinstance(item, str) or not _CAPABILITY.fullmatch(item)
                for item in self.required_compute_capabilities
            )
            or len(set(self.required_compute_capabilities))
            != len(self.required_compute_capabilities)
        ):
            raise ValueError("video_execution_driver_compute_capabilities_invalid")

    def matches(self, request: VideoExecutionRequest) -> bool:
        return (
            request.runtime_id == self.runtime_id
            and (
                "*" in self.architectures
                or request.model.architecture in self.architectures
            )
            and request.model.task in self.tasks
            and ("*" in self.modes or request.mode in self.modes)
            and (
                "*" in self.artifact_formats
                or request.model.artifact_format in self.artifact_formats
            )
            and (
                self.artifact_roles == ("*",)
                or tuple(sorted(item.role for item in request.artifacts))
                == tuple(sorted(self.artifact_roles))
            )
            and request.host_target in self.host_targets
            and (
                self.parameter_names == ("*",)
                or set(request.parameters).issubset(self.parameter_names)
            )
        )


@dataclass(frozen=True, slots=True)
class VideoGenerationRequestBuildContext:
    """Trusted, already-resolved inputs a Driver uses to build its engine request."""

    request_id: str
    prompt: str
    model: VideoModelIdentity
    artifacts: tuple[VideoModelArtifact, ...]
    parameters: Mapping[str, Any]
    timeout_seconds: int
    runtime_identity: VideoRuntimeIdentity
    progress_callback: Callable[[int, str], None] | None = None

    def __post_init__(self) -> None:
        _token(self.request_id, "request_id")
        if (
            not isinstance(self.prompt, str)
            or not self.prompt.strip()
            or not isinstance(self.model, VideoModelIdentity)
            or not isinstance(self.artifacts, tuple)
            or not self.artifacts
            or any(not isinstance(item, VideoModelArtifact) for item in self.artifacts)
            or not isinstance(self.parameters, Mapping)
            or type(self.timeout_seconds) is not int
            or not 1 <= self.timeout_seconds <= 6 * 60 * 60
            or not isinstance(self.runtime_identity, VideoRuntimeIdentity)
            or (
                self.progress_callback is not None
                and not callable(self.progress_callback)
            )
        ):
            raise ValueError("video_generation_request_build_context_invalid")
        object.__setattr__(self, "parameters", MappingProxyType(dict(self.parameters)))


@dataclass(frozen=True, slots=True)
class VideoGenerationProductResult:
    """Driver-finalized, engine-neutral output projection for Product integration."""

    data: bytes
    media_type: str
    width: int
    height: int
    frame_count: int
    fps: float
    duration_seconds: float
    generation_profile: Mapping[str, Any]
    diagnostics: Mapping[str, Any]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.data, bytes)
            or not 16 <= len(self.data) <= _MAX_OUTPUT_BYTES
            or not isinstance(self.media_type, str)
            or not _MEDIA_TYPE.fullmatch(self.media_type)
            or type(self.width) is not int
            or self.width < 1
            or type(self.height) is not int
            or self.height < 1
            or type(self.frame_count) is not int
            or self.frame_count < 1
            or type(self.fps) not in (int, float)
            or not math.isfinite(float(self.fps))
            or not 0 < self.fps <= 240
            or type(self.duration_seconds) not in (int, float)
            or not math.isfinite(float(self.duration_seconds))
            or self.duration_seconds <= 0
            or not isinstance(self.generation_profile, Mapping)
            or not isinstance(self.diagnostics, Mapping)
        ):
            raise ValueError("video_generation_product_result_invalid")
        object.__setattr__(
            self, "generation_profile", MappingProxyType(dict(self.generation_profile))
        )
        object.__setattr__(
            self, "diagnostics", MappingProxyType(dict(self.diagnostics))
        )


@dataclass(frozen=True, slots=True)
class VideoGenerationProductExecution:
    """Atomic result of the registry-owned Product execution lifecycle."""

    request: VideoExecutionRequest
    execution_result: VideoExecutionResult
    product_result: VideoGenerationProductResult

    def __post_init__(self) -> None:
        if (
            not isinstance(self.request, VideoExecutionRequest)
            or not isinstance(self.execution_result, VideoExecutionResult)
            or not isinstance(self.product_result, VideoGenerationProductResult)
            or self.execution_result.driver_id is None
            or self.execution_result.runtime_id != self.request.runtime_id
            or self.execution_result.model != self.request.model
            or self.execution_result.host_target != self.request.host_target
            or self.execution_result.artifact_fingerprint
            != self.request.artifact_fingerprint
            or self.execution_result.runtime_identity != self.request.runtime_identity
            or self.product_result.data != self.execution_result.data
            or self.product_result.media_type != self.execution_result.media_type
        ):
            raise ValueError("video_generation_product_execution_invalid")


class VideoGenerationProductDriver(Protocol):
    """Optional extension for Driver-owned Product request/result adaptation."""

    def normalize_product_parameters(
        self,
        parameters: Mapping[str, Any],
    ) -> Mapping[str, Any]: ...

    def build_product_payload(
        self,
        common: Mapping[str, Any],
        parameters: Mapping[str, Any],
    ) -> Any: ...

    async def execute_product(
        self,
        payload: Any,
        request_context: Any,
    ) -> Mapping[str, Any]: ...

    def build_execution_request(
        self,
        context: VideoGenerationRequestBuildContext,
    ) -> VideoExecutionRequest: ...

    def finalize_product_result(
        self,
        request: VideoExecutionRequest,
        result: VideoExecutionResult,
        generation_profile: Mapping[str, Any],
    ) -> VideoGenerationProductResult: ...


class VideoGenerationDriver(Protocol):
    """Trusted, application-registered engine adapter with a declarative descriptor."""

    descriptor: VideoGenerationDriverDescriptor
    runtime_id: str

    def supports(self, request: VideoExecutionRequest) -> bool: ...
    async def execute(self, request: VideoExecutionRequest) -> VideoExecutionResult: ...


class VideoGenerationReadinessDriver(Protocol):
    """Optional Driver-owned, side-effect-free Provider readiness projection."""

    async def resolve_readiness(
        self,
        inventory_model: Mapping[str, Any],
    ) -> Mapping[str, Any]: ...


class VideoGenerationExecutionRegistry:
    """Single explicit allowlist; descriptors are code-owned, never model supplied."""

    def __init__(self, *, observer: VideoRuntimeEventObserver | None = None) -> None:
        self._drivers: dict[
            str, tuple[VideoGenerationDriverDescriptor, VideoGenerationDriver]
        ] = {}
        self._observer = observer
        self._product_executors: dict[
            str, Callable[[Mapping[str, Any], Mapping[str, Any], Any], Any]
        ] = {}

    def _record_driver_resolution(
        self,
        descriptor: VideoGenerationDriverDescriptor,
        model_id: str,
        event_name: str,
        started_at: float,
        resolution_status: str,
        reason_code: str | None = None,
    ) -> None:
        if not isinstance(model_id, str) or not model_id or len(model_id) > 247:
            return
        emit_video_runtime_event(
            self._observer,
            request_id=f"resolve:{model_id}",
            runtime_id=descriptor.runtime_id,
            model_id=model_id,
            driver_id=descriptor.driver_id,
            component="driver",
            event_name=event_name,
            outcome="succeeded",
            reason_code=reason_code,
            duration_ms=(time.monotonic() - started_at) * 1000,
            attributes={"resolution_status": resolution_status},
        )

    def register(self, driver: VideoGenerationDriver) -> None:
        descriptor = getattr(driver, "descriptor", None)
        runtime_id = getattr(driver, "runtime_id", None)
        if (
            not isinstance(descriptor, VideoGenerationDriverDescriptor)
            or runtime_id != descriptor.runtime_id
            or not callable(getattr(driver, "supports", None))
            or not callable(getattr(driver, "execute", None))
            or descriptor.driver_id in self._drivers
        ):
            raise ValueError("video_execution_driver_registration_invalid")
        self._drivers[descriptor.driver_id] = (descriptor, driver)

    def register_product_executor(
        self,
        driver_id: str,
        executor: Callable[[Mapping[str, Any], Mapping[str, Any], Any], Any],
    ) -> None:
        """Bind one trusted Product adapter to an already registered Driver."""
        if (
            not isinstance(driver_id, str)
            or not driver_id.strip()
            or driver_id not in self._drivers
            or not callable(executor)
            or driver_id in self._product_executors
        ):
            raise ValueError("video_product_executor_registration_invalid")
        self._product_executors[driver_id] = executor

    async def execute_product(
        self,
        driver_id: str,
        common: Mapping[str, Any],
        parameters: Mapping[str, Any],
        request_context: Any,
    ) -> Mapping[str, Any]:
        """Dispatch a normalized Product request through its exact registered adapter."""
        if (
            not isinstance(driver_id, str)
            or not isinstance(common, Mapping)
            or not isinstance(parameters, Mapping)
            or len(common) > 32
            or len(parameters) > 128
            or bool(set(common).intersection(parameters))
        ):
            raise ValueError("video_product_execution_context_invalid")
        binding = self._drivers.get(driver_id)
        if binding is None:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED
            )
        descriptor, driver = binding
        if (
            getattr(driver, "descriptor", None) != descriptor
            or getattr(driver, "runtime_id", None) != descriptor.runtime_id
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_REGISTRATION_CHANGED",
            )
        executor = self._product_executors.get(driver_id)
        if executor is None:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.TASK_UNSUPPORTED,
                reason_code="VIDEO_DRIVER_PRODUCT_DISPATCH_UNAVAILABLE",
            )
        result = executor(
            MappingProxyType(dict(common)),
            MappingProxyType(dict(parameters)),
            request_context,
        )
        if not inspect.isawaitable(result):
            raise TypeError("video_product_executor_must_be_async")
        result = await result
        if (
            not isinstance(result, Mapping)
            or len(result) > 128
            or any(not isinstance(key, str) or not key for key in result)
            or ("driver_id" in result and result["driver_id"] != descriptor.driver_id)
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_PRODUCT_RESPONSE_INVALID",
            )
        response = dict(result)
        response["driver_id"] = descriptor.driver_id
        return response

    async def resolve_product_model(
        self,
        driver_id: str,
        inventory_model: Mapping[str, Any],
    ):
        """Resolve a verified model package through the exact registered Driver."""
        from agent.inference.video_model_resolution import VideoModelResolution

        if (
            not isinstance(driver_id, str)
            or not driver_id.strip()
            or not isinstance(inventory_model, Mapping)
        ):
            raise ValueError("video_product_model_request_invalid")
        binding = self._drivers.get(driver_id)
        if binding is None:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED
            )
        descriptor, driver = binding
        if (
            getattr(driver, "descriptor", None) != descriptor
            or getattr(driver, "runtime_id", None) != descriptor.runtime_id
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_REGISTRATION_CHANGED",
            )
        resolver = getattr(driver, "resolve_product_model", None)
        if not callable(resolver):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.MODEL_UNAVAILABLE,
                reason_code="VIDEO_DRIVER_MODEL_RESOLUTION_UNAVAILABLE",
            )
        started_at = time.monotonic()
        result = resolver(MappingProxyType(dict(inventory_model)))
        if inspect.isawaitable(result):
            result = await result
        if (
            not isinstance(result, VideoModelResolution)
            or result.model.task != "video_generation"
            or (
                descriptor.architectures != ("*",)
                and result.model.architecture not in descriptor.architectures
            )
            or (
                descriptor.artifact_formats != ("*",)
                and result.model.artifact_format not in descriptor.artifact_formats
            )
            or (
                descriptor.artifact_roles != ("*",)
                and not set(descriptor.artifact_roles).issubset(
                    {artifact.role for artifact in result.artifacts}
                )
                and result.ready
            )
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_MODEL_RESOLUTION_INVALID",
            )
        self._record_driver_resolution(
            descriptor,
            result.model.model_id,
            "driver_model_resolved",
            started_at,
            "ready" if result.ready else "blocked",
            getattr(result, "reason_code", None),
        )
        return result

    async def resolve_product_runtime(
        self,
        driver_id: str,
        model_resolution: Any,
    ):
        """Resolve signed Runtime readiness through the exact registered Driver."""
        from agent.inference.video_model_resolution import VideoModelResolution

        if (
            not isinstance(driver_id, str)
            or not driver_id.strip()
            or not isinstance(model_resolution, VideoModelResolution)
        ):
            raise ValueError("video_product_runtime_request_invalid")
        binding = self._drivers.get(driver_id)
        if binding is None:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED
            )
        descriptor, driver = binding
        if (
            getattr(driver, "descriptor", None) != descriptor
            or getattr(driver, "runtime_id", None) != descriptor.runtime_id
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_REGISTRATION_CHANGED",
            )
        capabilities = model_resolution.capabilities
        if (
            not model_resolution.ready
            or model_resolution.model.task not in descriptor.tasks
            or (
                descriptor.architectures != ("*",)
                and model_resolution.model.architecture not in descriptor.architectures
            )
            or (
                descriptor.artifact_formats != ("*",)
                and model_resolution.model.artifact_format
                not in descriptor.artifact_formats
            )
            or capabilities is None
            or descriptor.modes[0] not in capabilities.modes
            or (
                descriptor.artifact_roles != ("*",)
                and not set(descriptor.artifact_roles).issubset(
                    {artifact.role for artifact in model_resolution.artifacts}
                )
            )
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.MODEL_UNAVAILABLE,
                reason_code="VIDEO_DRIVER_MODEL_RESOLUTION_INVALID",
            )
        resolver = getattr(driver, "resolve_product_runtime", None)
        if not callable(resolver):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE,
                reason_code="VIDEO_RUNTIME_QUALIFICATION_UNAVAILABLE",
            )
        started_at = time.monotonic()
        result = resolver(model_resolution)
        if inspect.isawaitable(result):
            result = await result
        host_target = getattr(result, "host_target", None)
        host_matches = any(
            all(
                getattr(host_target, field, None) == getattr(target, field)
                for field in ("os_name", "architecture", "abi", "backend")
            )
            for target in descriptor.host_targets
        )
        if (
            type(getattr(result, "ready", None)) is not bool
            or getattr(result, "driver_id", None) != descriptor.driver_id
            or not host_matches
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_RUNTIME_RESOLUTION_INVALID",
            )
        if result.ready:
            runtime = getattr(result, "runtime", None)
            if (
                not isinstance(runtime, VideoRuntimeIdentity)
                or runtime.runtime_id != descriptor.runtime_id
                or any(
                    getattr(runtime.target, field) != getattr(host_target, field)
                    for field in ("os_name", "architecture", "abi", "backend")
                )
                or getattr(result, "reason_code", None) is not None
            ):
                raise RuntimeInferenceError(
                    RuntimeInferenceFailureCode.RESPONSE_INVALID,
                    reason_code="VIDEO_DRIVER_RUNTIME_RESOLUTION_INVALID",
                )
        elif (
            not isinstance(getattr(result, "reason_code", None), str)
            or not result.reason_code
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_RUNTIME_RESOLUTION_INVALID",
            )
        self._record_driver_resolution(
            descriptor,
            model_resolution.model.model_id,
            "driver_runtime_resolved",
            started_at,
            "ready" if result.ready else "blocked",
            getattr(result, "reason_code", None),
        )
        return result

    def descriptor(self, driver_id: str) -> VideoGenerationDriverDescriptor | None:
        """Return the immutable registration-time descriptor for one trusted Driver."""
        if not isinstance(driver_id, str):
            return None
        binding = self._drivers.get(driver_id)
        return binding[0] if binding is not None else None

    def is_registered_driver_method(self, driver_id: str, method: Any) -> bool:
        """Check that a callable is bound to the exact registered Driver instance."""
        if not isinstance(driver_id, str) or not callable(method):
            return False
        binding = self._drivers.get(driver_id)
        return binding is not None and getattr(method, "__self__", None) is binding[1]

    def product_parameter_names(self, driver_id: str) -> tuple[str, ...]:
        """Return the public Product payload parameter boundary for one Driver.

        Product request fields may differ from the lower-level execution
        parameter names in the immutable Driver descriptor. Drivers that do
        not expose a separate Product schema retain the descriptor defaults.
        """
        if not isinstance(driver_id, str) or not driver_id.strip():
            raise ValueError("video_driver_product_id_invalid")
        binding = self._drivers.get(driver_id)
        if binding is None:
            raise ValueError("video_driver_not_registered")
        descriptor, driver = binding
        if (
            getattr(driver, "descriptor", None) != descriptor
            or getattr(driver, "runtime_id", None) != descriptor.runtime_id
        ):
            raise ValueError("video_driver_registration_changed")
        names = getattr(driver, "product_parameter_names", descriptor.parameter_names)
        if (
            not isinstance(names, tuple)
            or len(names) > 128
            or any(
                not isinstance(name, str)
                or not name
                or name != name.strip()
                or len(name) > 128
                for name in names
            )
            or len(set(names)) != len(names)
        ):
            raise ValueError("video_driver_product_parameter_names_invalid")
        return names

    def normalize_product_parameters(
        self,
        driver_id: str,
        parameters: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        """Validate and normalize public Product parameters through the exact Driver."""
        if (
            not isinstance(driver_id, str)
            or not driver_id.strip()
            or not isinstance(parameters, Mapping)
            or len(parameters) > 128
        ):
            raise ValueError("video_driver_product_parameters_invalid")
        binding = self._drivers.get(driver_id)
        if binding is None:
            raise ValueError("video_driver_not_registered")
        descriptor, driver = binding
        if (
            getattr(driver, "descriptor", None) != descriptor
            or getattr(driver, "runtime_id", None) != descriptor.runtime_id
        ):
            raise ValueError("video_driver_registration_changed")
        normalizer = getattr(driver, "normalize_product_parameters", None)
        if not callable(normalizer):
            raise TypeError("video_driver_product_parameters_unsupported")
        try:
            normalized = normalizer(parameters)
        except Exception as exc:
            logger.exception(
                "Video Driver Product parameter normalization failed",
                extra={"driver_id": driver_id},
            )
            raise ValueError("video_driver_product_parameters_invalid") from exc
        if (
            not isinstance(normalized, Mapping)
            or len(normalized) > 128
            or any(
                not isinstance(key, str)
                or not key
                or key != key.strip()
                or len(key) > 128
                or type(value) not in (str, int, float, bool, type(None))
                or (isinstance(value, str) and len(value) > 4096)
                or (type(value) is float and not math.isfinite(value))
                for key, value in normalized.items()
            )
        ):
            raise ValueError("video_driver_product_parameters_invalid")
        try:
            encoded = json.dumps(
                dict(normalized),
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ValueError("video_driver_product_parameters_invalid") from exc
        if len(encoded) > _MAX_PARAMETERS_BYTES:
            raise ValueError("video_driver_product_parameters_invalid")
        return MappingProxyType(dict(normalized))

    def inventory_candidate_driver_ids(
        self,
        inventory_model: Mapping[str, Any],
    ) -> tuple[str, ...]:
        """Return trusted Drivers that recognize this inventory metadata as a candidate.

        Candidate recognition is a side-effect-free, Driver-owned metadata check.
        It does not resolve package completeness, Runtime readiness, or execution
        support. Drivers without this optional projection hook are not candidates.
        """
        if not isinstance(inventory_model, Mapping):
            return ()
        matches = []
        for driver_id, (_descriptor, driver) in self._drivers.items():
            matcher = getattr(driver, "matches_inventory_model", None)
            if not callable(matcher):
                continue
            try:
                if matcher(inventory_model) is True:
                    matches.append(driver_id)
            except (AttributeError, KeyError, RuntimeError, TypeError, ValueError):
                logger.warning(
                    "Video Driver inventory matcher failed; excluding candidate",
                    exc_info=True,
                    extra={"driver_id": driver_id},
                )
        return tuple(sorted(matches))

    async def resolve_readiness(
        self,
        driver_id: str,
        inventory_model: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Resolve and observe one registered Driver readiness projection."""
        started_at = time.monotonic()
        result = await self._resolve_readiness(driver_id, inventory_model)
        binding = self._drivers.get(driver_id) if isinstance(driver_id, str) else None
        model_id = (
            inventory_model.get("model_id")
            if isinstance(inventory_model, Mapping)
            else None
        )
        if (
            binding is not None
            and isinstance(model_id, str)
            and model_id == model_id.strip()
            and 1 <= len(model_id) <= 247
        ):
            descriptor, _driver = binding
            reason_code = result.get("reason_code")
            if not isinstance(reason_code, str) or not reason_code:
                reason_code = None
            elif (
                not reason_code.isascii()
                or len(reason_code) > 128
                or not reason_code.replace("_", "").isalnum()
            ):
                reason_code = "VIDEO_DRIVER_READINESS_BLOCKED"
            failed = reason_code in {
                "VIDEO_DRIVER_READINESS_FAILED",
                "VIDEO_DRIVER_READINESS_RESPONSE_INVALID",
            }
            emit_video_runtime_event(
                self._observer,
                request_id=f"readiness:{model_id}",
                runtime_id=descriptor.runtime_id,
                model_id=model_id,
                driver_id=descriptor.driver_id,
                component="driver",
                event_name="driver_readiness_resolved",
                outcome="failed" if failed else "succeeded",
                reason_code=reason_code,
                duration_ms=(time.monotonic() - started_at) * 1000,
                attributes={
                    "readiness_status": (
                        "ready" if result.get("ready") is True else "blocked"
                    )
                },
            )
        return result

    async def _resolve_readiness(
        self,
        driver_id: str,
        inventory_model: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Resolve one registered Driver's model-specific readiness without dispatch."""
        blocked = {
            "ready": False,
            "driver_id": driver_id if isinstance(driver_id, str) else None,
            "package_ready": False,
            "runtime_ready": False,
        }
        if (
            not isinstance(driver_id, str)
            or not driver_id.strip()
            or not isinstance(inventory_model, Mapping)
        ):
            return {**blocked, "reason_code": "VIDEO_DRIVER_READINESS_REQUEST_INVALID"}
        binding = self._drivers.get(driver_id)
        if binding is None:
            return {**blocked, "reason_code": "VIDEO_DRIVER_NOT_REGISTERED"}
        descriptor, driver = binding
        resolver = getattr(driver, "resolve_readiness", None)
        if not callable(resolver):
            return {**blocked, "reason_code": "VIDEO_DRIVER_READINESS_UNAVAILABLE"}
        try:
            result = resolver(inventory_model)
            if inspect.isawaitable(result):
                result = await result
        except Exception:
            logger.exception(
                "Video Driver readiness resolver failed",
                extra={"driver_id": driver_id},
            )
            return {**blocked, "reason_code": "VIDEO_DRIVER_READINESS_FAILED"}

        allowed = {
            "ready",
            "driver_id",
            "architecture",
            "mode",
            "modes",
            "package_ready",
            "runtime_ready",
            "runtime_id",
            "runtime_version",
            "model_fingerprint",
            "runtime_fingerprint",
            "driver_preflight",
            "reason_code",
        }
        if (
            not isinstance(result, Mapping)
            or set(result) - allowed
            or type(result.get("ready")) is not bool
            or result.get("driver_id") != driver_id
            or type(result.get("package_ready")) is not bool
            or type(result.get("runtime_ready")) is not bool
            or (
                result.get("runtime_ready") is True
                and result.get("package_ready") is not True
            )
            or (result.get("ready") is False and result.get("runtime_ready") is True)
            or (
                result.get("reason_code") is not None
                and (
                    not isinstance(result.get("reason_code"), str)
                    or not result["reason_code"]
                    or result["reason_code"] != result["reason_code"].strip()
                    or len(result["reason_code"]) > 128
                )
            )
        ):
            return {**blocked, "reason_code": "VIDEO_DRIVER_READINESS_RESPONSE_INVALID"}

        if result["ready"] is False:
            if not isinstance(result.get("reason_code"), str):
                return {
                    **blocked,
                    "reason_code": "VIDEO_DRIVER_READINESS_RESPONSE_INVALID",
                }
            return {key: value for key, value in result.items() if key in allowed}

        architecture = result.get("architecture")
        mode = result.get("mode")
        model_fingerprint = result.get("model_fingerprint")
        runtime_fingerprint = result.get("runtime_fingerprint")
        preflight = result.get("driver_preflight")
        parameters = (
            preflight.get("parameters") if isinstance(preflight, Mapping) else None
        )
        parameter_names = (
            [item.get("name") for item in parameters if isinstance(item, Mapping)]
            if isinstance(parameters, list)
            else []
        )
        modes = result.get("modes")
        modes_valid = modes is None or (
            isinstance(modes, list)
            and 1 <= len(modes) <= 32
            and all(
                isinstance(item, str)
                and item == item.strip()
                and bool(item)
                and (descriptor.modes == ("*",) or item in descriptor.modes)
                for item in modes
            )
            and mode in modes
        )
        preflight_valid = (
            isinstance(preflight, Mapping)
            and isinstance(preflight.get("title"), str)
            and bool(preflight["title"].strip())
            and isinstance(preflight.get("summary"), str)
            and bool(preflight["summary"].strip())
            and preflight.get("mode") == mode
            and isinstance(parameters, list)
            and len(parameters) <= 128
            and len(parameter_names) == len(parameters)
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
        if (
            result["package_ready"] is not True
            or result["runtime_ready"] is not True
            or result.get("runtime_id") != descriptor.runtime_id
            or not isinstance(architecture, str)
            or (
                descriptor.architectures != ("*",)
                and architecture not in descriptor.architectures
            )
            or not isinstance(mode, str)
            or (descriptor.modes != ("*",) and mode not in descriptor.modes)
            or not isinstance(model_fingerprint, str)
            or not _SHA256.fullmatch(model_fingerprint)
            or not isinstance(runtime_fingerprint, str)
            or not _SHA256.fullmatch(runtime_fingerprint)
            or not preflight_valid
            or not modes_valid
        ):
            return {**blocked, "reason_code": "VIDEO_DRIVER_READINESS_RESPONSE_INVALID"}
        return {key: value for key, value in result.items() if key in allowed}

    def _resolve_binding(
        self,
        request: VideoExecutionRequest,
    ) -> tuple[VideoGenerationDriverDescriptor, VideoGenerationDriver]:
        if not isinstance(request, VideoExecutionRequest):
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        runtime_drivers = [
            binding
            for binding in self._drivers.values()
            if binding[0].runtime_id == request.runtime_id
        ]
        candidates = [
            binding for binding in runtime_drivers if binding[0].matches(request)
        ]
        if not candidates:
            code = (
                RuntimeInferenceFailureCode.TASK_UNSUPPORTED
                if runtime_drivers
                else RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED
            )
            raise RuntimeInferenceError(code)
        if len(candidates) != 1:
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.DRIVER_AMBIGUOUS)
        descriptor, driver = candidates[0]
        try:
            supported = driver.supports(request)
        except Exception as exc:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.EXECUTION_FAILED
            ) from exc
        if supported is not True:
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.TASK_UNSUPPORTED)
        return descriptor, driver

    def build_execution_request(
        self,
        driver_id: str,
        context: VideoGenerationRequestBuildContext,
    ) -> VideoExecutionRequest:
        """Delegate engine-neutral request construction to one registered Driver."""
        if not isinstance(context, VideoGenerationRequestBuildContext):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_REQUEST_CONTEXT_INVALID",
            )
        binding = self._drivers.get(driver_id) if isinstance(driver_id, str) else None
        if binding is None:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED
            )
        descriptor, driver = binding
        builder = getattr(driver, "build_execution_request", None)
        if not callable(builder):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.TASK_UNSUPPORTED,
                reason_code="VIDEO_DRIVER_REQUEST_BUILDER_UNAVAILABLE",
            )
        try:
            request = builder(context)
            if inspect.isawaitable(request):
                raise TypeError("video_driver_request_builder_must_be_synchronous")
            supported = (
                driver.supports(request)
                if isinstance(request, VideoExecutionRequest)
                else False
            )
        except RuntimeInferenceError:
            raise
        except Exception as exc:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_REQUEST_BUILD_FAILED",
            ) from exc
        if (
            not isinstance(request, VideoExecutionRequest)
            or not descriptor.matches(request)
            or request.runtime_identity != context.runtime_identity
            or request.model != context.model
            or request.request_id != context.request_id
            or request.prompt != context.prompt
            or request.artifacts != context.artifacts
            or request.progress_callback is not context.progress_callback
            or request.timeout_seconds != context.timeout_seconds
            or supported is not True
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_REQUEST_BUILD_INVALID",
            )
        return request

    def finalize_product_result(
        self,
        driver_id: str,
        request: VideoExecutionRequest,
        result: VideoExecutionResult,
        generation_profile: Mapping[str, Any],
    ) -> VideoGenerationProductResult:
        """Delegate and observe Product output projection at the Driver boundary."""
        started = time.monotonic()
        context = None
        if isinstance(request, VideoExecutionRequest):
            context = {
                "request_id": request.request_id,
                "runtime_id": request.runtime_id,
                "model_id": request.model.model_id,
            }
            if isinstance(driver_id, str):
                context["driver_id"] = driver_id

        def record_finalization(
            outcome: str,
            *,
            reason_code: str | None = None,
            attributes: Mapping[str, str | int | float | bool | None] | None = None,
        ) -> None:
            if context is None:
                return
            emit_video_runtime_event(
                self._observer,
                **context,
                component="driver",
                event_name="driver_output_finalized",
                outcome=outcome,
                reason_code=reason_code,
                duration_ms=(time.monotonic() - started) * 1000,
                attributes=attributes,
            )

        binding = self._drivers.get(driver_id) if isinstance(driver_id, str) else None
        if binding is None:
            record_finalization(
                "failed",
                reason_code=RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED.value,
            )
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED
            )
        if (
            not isinstance(request, VideoExecutionRequest)
            or not isinstance(result, VideoExecutionResult)
            or not isinstance(generation_profile, Mapping)
        ):
            record_finalization(
                "failed",
                reason_code=RuntimeInferenceFailureCode.RESPONSE_INVALID.value,
            )
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        descriptor, driver = binding
        if (
            getattr(driver, "descriptor", None) != descriptor
            or getattr(driver, "runtime_id", None) != descriptor.runtime_id
        ):
            record_finalization(
                "failed",
                reason_code=RuntimeInferenceFailureCode.RESPONSE_INVALID.value,
            )
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_REGISTRATION_CHANGED",
            )
        if (
            request.runtime_id != descriptor.runtime_id
            or not descriptor.matches(request)
            or result.driver_id != descriptor.driver_id
            or result.runtime_id != request.runtime_id
            or result.model != request.model
            or result.host_target != request.host_target
            or result.artifact_fingerprint != request.artifact_fingerprint
            or result.runtime_identity != request.runtime_identity
        ):
            record_finalization(
                "failed",
                reason_code=RuntimeInferenceFailureCode.RESPONSE_INVALID.value,
            )
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        finalizer = getattr(driver, "finalize_product_result", None)
        if not callable(finalizer):
            record_finalization(
                "failed",
                reason_code=RuntimeInferenceFailureCode.TASK_UNSUPPORTED.value,
            )
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.TASK_UNSUPPORTED,
                reason_code="VIDEO_DRIVER_RESULT_FINALIZER_UNAVAILABLE",
            )
        try:
            finalized = finalizer(request, result, generation_profile)
            if inspect.isawaitable(finalized):
                raise TypeError("video_driver_result_finalizer_must_be_synchronous")
        except RuntimeInferenceError as exc:
            record_finalization("failed", reason_code=exc.code)
            raise
        except Exception as exc:
            record_finalization(
                "failed",
                reason_code=RuntimeInferenceFailureCode.EXECUTION_FAILED.value,
            )
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.EXECUTION_FAILED,
                reason_code="VIDEO_DRIVER_RESULT_FINALIZATION_FAILED",
            ) from exc
        if (
            not isinstance(finalized, VideoGenerationProductResult)
            or finalized.data != result.data
            or finalized.media_type != result.media_type
            or finalized.width != result.width
            or finalized.height != result.height
            or finalized.frame_count != result.frame_count
            or finalized.fps != result.fps
        ):
            record_finalization(
                "failed",
                reason_code=RuntimeInferenceFailureCode.RESPONSE_INVALID.value,
            )
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="VIDEO_DRIVER_RESULT_FINALIZATION_INVALID",
            )
        record_finalization(
            "succeeded",
            attributes={
                "output_bytes": len(finalized.data),
                "frame_count": finalized.frame_count,
                "width": finalized.width,
                "height": finalized.height,
                "fps": float(finalized.fps),
            },
        )
        inspection = result.diagnostics.get("output_inspection")
        if not isinstance(inspection, Mapping):
            inspection = result.diagnostics
        inspection_level = inspection.get("inspection_level")
        frame_decode_status = inspection.get("frame_decode_status")
        decoded_frame_count = inspection.get("decoded_frame_count")
        inspection_attributes = {
            "inspection_level": inspection_level,
            "frame_decode_status": frame_decode_status,
        }
        if type(decoded_frame_count) is int:
            inspection_attributes["decoded_frame_count"] = decoded_frame_count
        emit_video_runtime_event(
            self._observer,
            **context,
            component="driver",
            event_name="driver_output_inspected",
            outcome="succeeded",
            attributes=inspection_attributes,
        )
        return finalized

    async def execute_product_generation(
        self,
        driver_id: str,
        context: VideoGenerationRequestBuildContext,
        generation_profile: Mapping[str, Any],
    ) -> VideoGenerationProductExecution:
        """Run the complete engine-neutral Product lifecycle through one Driver.

        The API supplies already-resolved model/runtime identities and owns request
        monitoring/cancellation. The registry owns the invariant-preserving
        build -> execute -> finalize sequence and returns the bound artifacts.
        """
        if not isinstance(generation_profile, Mapping):
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        request = self.build_execution_request(driver_id, context)
        result = await self.execute(request)
        finalized = self.finalize_product_result(
            driver_id,
            request,
            result,
            generation_profile,
        )
        return VideoGenerationProductExecution(request, result, finalized)

    def resolve(self, request: VideoExecutionRequest) -> VideoGenerationDriver:
        """Return the selected Driver while retaining the registration-time descriptor."""
        return self._resolve_binding(request)[1]

    async def execute(self, request: VideoExecutionRequest) -> VideoExecutionResult:
        """Dispatch once; timeout/cancellation never retries or silently reroutes."""
        if not isinstance(request, VideoExecutionRequest):
            return self.resolve(request)
        started = time.monotonic()
        context = {
            "request_id": request.request_id,
            "runtime_id": request.runtime_id,
            "model_id": request.model.model_id,
        }
        from agent.inference.video_model_package import (
            VideoModelPackageError,
            revalidate_video_model_artifacts,
        )

        try:
            # Package-resolved artifacts carry their approved root. Re-hash those
            # exact files immediately before Driver selection/dispatch to detect
            # readiness-to-dispatch drift. Legacy callers without a package root
            # retain their existing contract until migrated to UVG resolution.
            revalidate_video_model_artifacts(request.artifacts)
            descriptor, driver = self._resolve_binding(request)
        except RuntimeInferenceError as exc:
            emit_video_runtime_event(
                self._observer,
                **context,
                event_name="driver_failed",
                outcome="failed",
                reason_code=exc.code,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise
        except VideoModelPackageError as exc:
            emit_video_runtime_event(
                self._observer,
                **context,
                event_name="driver_failed",
                outcome="failed",
                reason_code=RuntimeInferenceFailureCode.RESPONSE_INVALID.value,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID
            ) from exc
        context["driver_id"] = descriptor.driver_id
        emit_video_runtime_event(
            self._observer,
            **context,
            event_name="driver_dispatched",
            outcome="started",
            attributes={
                "timeout_seconds": request.timeout_seconds,
                "artifact_count": len(request.artifacts),
                "execution_mode": request.mode,
            },
        )
        if request.progress_callback is not None:
            progress_callback = request.progress_callback

            def observe_progress(progress_percent: int, stage: str) -> None:
                progress_callback(progress_percent, stage)
                if (
                    type(progress_percent) is not int
                    or not 0 <= progress_percent <= 100
                ):
                    return
                emit_video_runtime_event(
                    self._observer,
                    **context,
                    component="driver",
                    event_name="driver_progress",
                    outcome="progress",
                    attributes={
                        "progress_percent": progress_percent,
                        "progress_stage": normalize_video_progress_stage(stage),
                    },
                )

            request = replace(request, progress_callback=observe_progress)
        try:
            result = await asyncio.wait_for(
                driver.execute(request), timeout=request.timeout_seconds
            )
        except asyncio.CancelledError:
            emit_video_runtime_event(
                self._observer,
                **context,
                event_name="driver_cancelled",
                outcome="cancelled",
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise
        except TimeoutError as exc:
            emit_video_runtime_event(
                self._observer,
                **context,
                event_name="driver_failed",
                outcome="failed",
                reason_code=RuntimeInferenceFailureCode.DEADLINE_EXCEEDED.value,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.DEADLINE_EXCEEDED, retryable=False
            ) from exc
        except RuntimeInferenceError as exc:
            emit_video_runtime_event(
                self._observer,
                **context,
                event_name="driver_failed",
                outcome="failed",
                reason_code=exc.code,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise
        except Exception as exc:
            emit_video_runtime_event(
                self._observer,
                **context,
                event_name="driver_failed",
                outcome="failed",
                reason_code=RuntimeInferenceFailureCode.EXECUTION_FAILED.value,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.EXECUTION_FAILED
            ) from exc
        if (
            not isinstance(result, VideoExecutionResult)
            or result.runtime_id != request.runtime_id
            or result.model != request.model
            or result.driver_id != descriptor.driver_id
            or result.host_target != request.host_target
            or result.artifact_fingerprint != request.artifact_fingerprint
            or result.runtime_identity != request.runtime_identity
        ):
            emit_video_runtime_event(
                self._observer,
                **context,
                event_name="driver_failed",
                outcome="failed",
                reason_code=RuntimeInferenceFailureCode.RESPONSE_INVALID.value,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        emit_video_runtime_event(
            self._observer,
            **context,
            event_name="driver_completed",
            outcome="succeeded",
            duration_ms=(time.monotonic() - started) * 1000,
            attributes={
                "output_bytes": len(result.data),
                "frame_count": result.frame_count,
                "width": result.width,
                "height": result.height,
                "fps": float(result.fps),
            },
        )
        return result
