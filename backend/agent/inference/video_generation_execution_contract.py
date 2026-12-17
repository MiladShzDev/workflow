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
    if not isinstance(value, str) or value != value.strip() or not _TOKEN.fullmatch(value):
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
        if not isinstance(self.fingerprint, str) or not _SHA256.fullmatch(self.fingerprint):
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
            not isinstance(self.path, Path) or not self.path.is_absolute()
            or self.path.is_symlink() or type(self.size_bytes) is not int
            or self.size_bytes <= 0 or not isinstance(self.sha256, str)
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
            not isinstance(self.prompt, str) or not self.prompt.strip()
            or "\x00" in self.prompt or len(self.prompt) > 12_000
            or type(self.timeout_seconds) is not int
            or not 1 <= self.timeout_seconds <= 6 * 60 * 60
            or not isinstance(self.artifacts, tuple) or not self.artifacts
            or any(not isinstance(item, VideoModelArtifact) for item in self.artifacts)
            or len({item.role for item in self.artifacts}) != len(self.artifacts)
            or len({
                item.package_root for item in self.artifacts
                if item.package_root is not None
            }) > 1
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
                    or self.runtime_identity.target.architecture != self.host_target.architecture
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
            not isinstance(key, str) or not _TOKEN.fullmatch(key)
            or type(value) not in (str, int, float, bool, type(None))
            for key, value in parameters.items()
        ):
            raise ValueError("video_execution_parameters_invalid")
        try:
            encoded = json.dumps(
                parameters, ensure_ascii=False, allow_nan=False,
                separators=(",", ":"), sort_keys=True,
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
        encoded = json.dumps(canonical, separators=(",", ":"), sort_keys=True).encode("utf-8")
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
            or self.runtime_identity.target.architecture != self.host_target.architecture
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
            not isinstance(self.media_type, str) or not _MEDIA_TYPE.fullmatch(self.media_type)
            or not isinstance(self.data, bytes)
            or not 16 <= len(self.data) <= _MAX_OUTPUT_BYTES
            or type(self.width) is not int or not 1 <= self.width <= 16_384
            or type(self.height) is not int or not 1 <= self.height <= 16_384
            or type(self.frame_count) is not int or not 1 <= self.frame_count <= 1_000_000
            or type(self.fps) not in (int, float)
            or not math.isfinite(float(self.fps)) or not 0 < self.fps <= 240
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
            "architectures", "tasks", "modes", "artifact_formats",
            "artifact_roles", "parameter_names",
        ):
            values = getattr(self, field_name)
            wildcard_fields = {
                "architectures", "modes", "artifact_formats",
                "artifact_roles", "parameter_names",
            }
            has_wildcard = (
                isinstance(values, tuple) and "*" in values
            )
            if (
                not isinstance(values, tuple)
                or (field_name != "parameter_names" and not values)
                or any(
                    not isinstance(item, str)
                    or (
                        item != "*"
                        and not _TOKEN.fullmatch(item)
                    )
                    for item in values
                )
                or (has_wildcard and (
                    field_name not in wildcard_fields or values != ("*",)
                ))
                or len(set(values)) != len(values)
            ):
                raise ValueError(f"video_execution_driver_{field_name}_invalid")
        if (
            not isinstance(self.host_targets, tuple) or not self.host_targets
            or any(not isinstance(item, RuntimeInferenceHostTarget) for item in self.host_targets)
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
            and ("*" in self.architectures or request.model.architecture in self.architectures)
            and request.model.task in self.tasks
            and ("*" in self.modes or request.mode in self.modes)
            and ("*" in self.artifact_formats or request.model.artifact_format in self.artifact_formats)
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
            not isinstance(self.prompt, str) or not self.prompt.strip()
            or not isinstance(self.model, VideoModelIdentity)
            or not isinstance(self.artifacts, tuple) or not self.artifacts
            or any(not isinstance(item, VideoModelArtifact) for item in self.artifacts)
            or not isinstance(self.parameters, Mapping)
            or type(self.timeout_seconds) is not int
            or not 1 <= self.timeout_seconds <= 6 * 60 * 60
            or not isinstance(self.runtime_identity, VideoRuntimeIdentity)
            or (self.progress_callback is not None and not callable(self.progress_callback))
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
            not isinstance(self.data, bytes) or not 16 <= len(self.data) <= _MAX_OUTPUT_BYTES
            or not isinstance(self.media_type, str) or not _MEDIA_TYPE.fullmatch(self.media_type)
            or type(self.width) is not int or self.width < 1
            or type(self.height) is not int or self.height < 1
            or type(self.frame_count) is not int or self.frame_count < 1
            or type(self.fps) not in (int, float)
            or not math.isfinite(float(self.fps)) or not 0 < self.fps <= 240
            or type(self.duration_seconds) not in (int, float)
            or not math.isfinite(float(self.duration_seconds)) or self.duration_seconds <= 0
            or not isinstance(self.generation_profile, Mapping)
            or not isinstance(self.diagnostics, Mapping)
        ):
            raise ValueError("video_generation_product_result_invalid")
        object.__setattr__(self, "generation_profile", MappingProxyType(dict(self.generation_profile)))
        object.__setattr__(self, "diagnostics", MappingProxyType(dict(self.diagnostics)))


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
            or self.execution_result.artifact_fingerprint != self.request.artifact_fingerprint
            or self.execution_result.runtime_identity != self.request.runtime_identity
            or self.product_result.data != self.execution_result.data
            or self.product_result.media_type != self.execution_result.media_type
        ):
            raise ValueError("video_generation_product_execution_invalid")


class VideoGenerationProductDriver(Protocol):
    """Optional extension for Driver-owned Product request/result adaptation."""

    def normalize_product_parameters(
        self, parameters: Mapping[str, Any],
    ) -> Mapping[str, Any]: ...

    def build_product_payload(
        self, common: Mapping[str, Any], parameters: Mapping[str, Any],
    ) -> Any: ...

    async def execute_product(
        self, payload: Any, request_context: Any,
    ) -> Mapping[str, Any]: ...

    def build_execution_request(
        self, context: VideoGenerationRequestBuildContext,
    ) -> VideoExecutionRequest: ...

    def finalize_product_result(
        self, driver_id: str, request: VideoExecutionRequest,
        result: VideoExecutionResult, generation_profile: Mapping[str, Any],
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
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED)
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
            driver_id, request, result, generation_profile,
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
                self._observer, **context, event_name="driver_failed",
                outcome="failed", reason_code=exc.code,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise
        except VideoModelPackageError as exc:
            emit_video_runtime_event(
                self._observer, **context, event_name="driver_failed",
                outcome="failed",
                reason_code=RuntimeInferenceFailureCode.RESPONSE_INVALID.value,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID
            ) from exc
        context["driver_id"] = descriptor.driver_id
        emit_video_runtime_event(
            self._observer, **context, event_name="driver_dispatched",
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
                self._observer, **context, event_name="driver_cancelled",
                outcome="cancelled", duration_ms=(time.monotonic() - started) * 1000,
            )
            raise
        except TimeoutError as exc:
            emit_video_runtime_event(
                self._observer, **context, event_name="driver_failed",
                outcome="failed",
                reason_code=RuntimeInferenceFailureCode.DEADLINE_EXCEEDED.value,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.DEADLINE_EXCEEDED, retryable=False
            ) from exc
        except RuntimeInferenceError as exc:
            emit_video_runtime_event(
                self._observer, **context, event_name="driver_failed",
                outcome="failed", reason_code=exc.code,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise
        except Exception as exc:
            emit_video_runtime_event(
                self._observer, **context, event_name="driver_failed",
                outcome="failed",
                reason_code=RuntimeInferenceFailureCode.EXECUTION_FAILED.value,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.EXECUTION_FAILED) from exc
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
                self._observer, **context, event_name="driver_failed",
                outcome="failed",
                reason_code=RuntimeInferenceFailureCode.RESPONSE_INVALID.value,
                duration_ms=(time.monotonic() - started) * 1000,
            )
            raise RuntimeInferenceError(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        emit_video_runtime_event(
            self._observer, **context, event_name="driver_completed",
            outcome="succeeded", duration_ms=(time.monotonic() - started) * 1000,
            attributes={
                "output_bytes": len(result.data), "frame_count": result.frame_count,
                "width": result.width, "height": result.height, "fps": float(result.fps),
            },
        )
        return result