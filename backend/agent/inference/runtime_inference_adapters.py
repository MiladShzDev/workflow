"""Application-owned dispatch boundary for already-active managed runtimes."""
from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Protocol


@dataclass(frozen=True, slots=True)
class RuntimeInferenceHostTarget:
    """One exact, verified native host target supported by an adapter."""

    os_name: str
    architecture: str
    abi: str
    backend: str

    def __post_init__(self) -> None:
        for field_name in ("os_name", "architecture", "abi", "backend"):
            value = getattr(self, field_name)
            if (
                not isinstance(value, str)
                or value != value.strip()
                or value != value.lower()
                or re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", value) is None
            ):
                raise ValueError("runtime_inference_host_target_invalid")


@dataclass(frozen=True, slots=True)
class RuntimeInferenceAdapterDescriptor:
    """Declarative execution capabilities contributed by one app-owned adapter."""

    runtime_id: str
    supported_formats: tuple[str, ...]
    supported_tasks: tuple[str, ...]
    capabilities: tuple[str, ...]
    supported_host_targets: tuple[RuntimeInferenceHostTarget, ...] = ()
    source_repository: str | None = None
    declared_formats: tuple[str, ...] = ()
    declared_tasks: tuple[str, ...] = ()
    adapter_state: str = "implemented"
    deferred_reason: str | None = None
    execution_state: str = "ready"


class RuntimeInferenceFailureCode(str, Enum):
    """Stable transport-independent failure categories for native inference."""

    ADAPTER_NOT_REGISTERED = "ADAPTER_NOT_REGISTERED"
    DRIVER_AMBIGUOUS = "DRIVER_AMBIGUOUS"
    ADAPTER_NOT_EXECUTABLE = "ADAPTER_NOT_EXECUTABLE"
    ADAPTER_NOT_IMPLEMENTED = "ADAPTER_NOT_IMPLEMENTED"
    MODEL_FORMAT_UNSUPPORTED = "MODEL_FORMAT_UNSUPPORTED"
    TASK_UNSUPPORTED = "TASK_UNSUPPORTED"
    HOST_TARGET_UNSUPPORTED = "HOST_TARGET_UNSUPPORTED"
    RUNTIME_UNAVAILABLE = "RUNTIME_UNAVAILABLE"
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"
    RESOURCE_EXHAUSTED = "RESOURCE_EXHAUSTED"
    DEADLINE_EXCEEDED = "DEADLINE_EXCEEDED"
    CANCELLED = "CANCELLED"
    EXECUTION_FAILED = "EXECUTION_FAILED"
    RESPONSE_INVALID = "RESPONSE_INVALID"
    HEALTH_CHECK_UNSUPPORTED = "HEALTH_CHECK_UNSUPPORTED"
    HEALTH_CHECK_FAILED = "HEALTH_CHECK_FAILED"


class RuntimeInferenceError(RuntimeError):
    """A stable native-inference failure with an optional retry hint."""

    def __init__(
        self,
        code: RuntimeInferenceFailureCode,
        *,
        retryable: bool = False,
        reason_code: str | None = None,
    ) -> None:
        if reason_code is not None and (
            not isinstance(reason_code, str)
            or not reason_code
            or reason_code != reason_code.strip()
            or len(reason_code) > 128
        ):
            raise ValueError("runtime_inference_reason_code_invalid")
        self.code = code.value
        self.reason_code = reason_code or self.code
        self.retryable = retryable
        super().__init__(self.code)


@dataclass(frozen=True, slots=True)
class RuntimeInferenceHealth:
    """Runtime process/executable health, not model-specific readiness."""

    runtime_id: str
    healthy: bool | None
    ready: bool
    reason_code: str


@dataclass(frozen=True, slots=True)
class RuntimeInferenceReadiness:
    """Keep runtime readiness separate from model-specific readiness."""

    runtime_id: str
    runtime_ready: bool
    model_ready: bool | None
    reason_code: str

    @property
    def ready(self) -> bool:
        return self.runtime_ready and self.model_ready is True


def classify_runtime_inference_failure(
    error: BaseException,
) -> RuntimeInferenceFailureCode:
    """Normalize adapter-specific failures into the shared stable taxonomy."""
    if isinstance(error, asyncio.CancelledError):
        return RuntimeInferenceFailureCode.CANCELLED
    if isinstance(error, (TimeoutError, asyncio.TimeoutError)):
        return RuntimeInferenceFailureCode.DEADLINE_EXCEEDED
    raw_code = getattr(error, "code", None)
    if isinstance(raw_code, str):
        try:
            return RuntimeInferenceFailureCode(raw_code)
        except ValueError:
            pass
    detail = str(error).lower()
    if "timeout" in detail:
        return RuntimeInferenceFailureCode.DEADLINE_EXCEEDED
    if "adapter_not_registered" in detail:
        return RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED
    if "adapter_not_executable" in detail:
        return RuntimeInferenceFailureCode.ADAPTER_NOT_EXECUTABLE
    if "model_format_unsupported" in detail:
        return RuntimeInferenceFailureCode.MODEL_FORMAT_UNSUPPORTED
    if "task_unsupported" in detail or "unsupported_task" in detail:
        return RuntimeInferenceFailureCode.TASK_UNSUPPORTED
    if "host_target_unsupported" in detail or "host_unsupported" in detail:
        return RuntimeInferenceFailureCode.HOST_TARGET_UNSUPPORTED
    if any(
        token in detail
        for token in (
            "invalid_response", "invalid_ollama_response",
            "response_invalid", "response_too_large",
        )
    ):
        return RuntimeInferenceFailureCode.RESPONSE_INVALID
    if any(
        token in detail
        for token in (
            "capacity", "out_of_memory", "insufficient_memory",
            "resource_exhausted",
        )
    ):
        return RuntimeInferenceFailureCode.RESOURCE_EXHAUSTED
    if any(
        token in detail
        for token in ("model_not_installed", "model_unavailable", "model_not_found")
    ):
        return RuntimeInferenceFailureCode.MODEL_UNAVAILABLE
    if any(
        token in detail
        for token in (
            "runtime_unavailable", "executable_unavailable",
            "process_start_failed", "service_not_started",
        )
    ):
        return RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE
    return RuntimeInferenceFailureCode.EXECUTION_FAILED


async def run_with_deadline(operation, *, timeout_seconds: float):
    """Bound an operation and preserve caller cancellation for adapter cleanup."""
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or not 1 <= timeout_seconds <= 1800
    ):
        raise ValueError("runtime_inference_deadline_invalid")
    try:
        return await asyncio.wait_for(
            operation, timeout=float(timeout_seconds)
        )
    except TimeoutError as exc:
        raise RuntimeInferenceError(
            RuntimeInferenceFailureCode.DEADLINE_EXCEEDED, retryable=True
        ) from exc


class ManagedRuntimeInferenceAdapter(Protocol):
    """Trusted adapter for one runtime identity and its model execution contract."""

    runtime_id: str
    runtime_capabilities: tuple[str, ...]

    def supports(self, *, model_format: str, task: str) -> bool: ...

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]: ...


class RuntimeInferenceHealthProbe(Protocol):
    """Optional extension implemented by adapters with a verifiable health probe."""

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth: ...


class ManagedRuntimeInferenceAdapterRegistry:
    """Explicit app-composition registry; model metadata cannot register adapters."""

    def __init__(self) -> None:
        self._adapters: dict[str, ManagedRuntimeInferenceAdapter] = {}
        self._protocol_dispatchers: dict[str, object] = {}

    def register(self, adapter: ManagedRuntimeInferenceAdapter) -> None:
        runtime_id = getattr(adapter, "runtime_id", None)
        host_targets = getattr(adapter, "supported_host_targets", ())
        execution_ready = getattr(adapter, "execution_ready", True)
        deferred_reason = getattr(adapter, "deferred_reason", None)
        capabilities = getattr(adapter, "runtime_capabilities", None)
        supported_formats = getattr(adapter, "supported_formats", ())
        supported_tasks = getattr(adapter, "supported_tasks", ())
        declared_formats = getattr(adapter, "declared_formats", supported_formats)
        declared_tasks = getattr(adapter, "declared_tasks", supported_tasks)

        def valid_tokens(values: object) -> bool:
            return (
                isinstance(values, tuple)
                and all(
                    isinstance(value, str)
                    and re.fullmatch(r"[a-z][a-z0-9._-]{0,63}", value) is not None
                    for value in values
                )
                and len(set(values)) == len(values)
            )

        if (
            not isinstance(runtime_id, str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,127}", runtime_id)
            or not callable(getattr(adapter, "supports", None))
            or not callable(getattr(adapter, "generate", None))
            or not isinstance(capabilities, tuple)
            or any(
                not isinstance(value, str)
                or not re.fullmatch(r"[a-z][a-z0-9._-]{0,127}", value)
                for value in capabilities
            )
            or len(set(capabilities)) != len(capabilities)
            or not valid_tokens(supported_formats)
            or not valid_tokens(supported_tasks)
            or not valid_tokens(declared_formats)
            or not valid_tokens(declared_tasks)
            or type(execution_ready) is not bool
            or (
                execution_ready
                and deferred_reason is not None
            )
            or (
                not execution_ready
                and (
                    not isinstance(deferred_reason, str)
                    or re.fullmatch(r"[a-z][a-z0-9_]{0,127}", deferred_reason) is None
                    or supported_formats
                    or supported_tasks
                    or host_targets
                )
            )
            or not isinstance(host_targets, tuple)
            or any(not isinstance(target, RuntimeInferenceHostTarget) for target in host_targets)
            or len(set(host_targets)) != len(host_targets)
            or runtime_id in self._adapters
        ):
            raise ValueError("managed_runtime_inference_adapter_invalid_or_duplicate")
        self._adapters[runtime_id] = adapter

    @property
    def runtime_capabilities(self) -> tuple[str, ...]:
        return tuple(sorted({
            capability
            for adapter in self._adapters.values()
            for capability in getattr(adapter, "runtime_capabilities", ())
        }))

    @property
    def descriptors(self) -> tuple[RuntimeInferenceAdapterDescriptor, ...]:
        """Separate implemented support from traceable project metadata declarations."""
        descriptors = []
        for adapter in self._adapters.values():
            formats = getattr(adapter, "supported_formats", ())
            tasks = getattr(adapter, "supported_tasks", ())
            descriptors.append(RuntimeInferenceAdapterDescriptor(
                runtime_id=adapter.runtime_id,
                supported_formats=formats,
                supported_tasks=tasks,
                capabilities=adapter.runtime_capabilities,
                supported_host_targets=getattr(adapter, "supported_host_targets", ()),
                source_repository=getattr(adapter, "source_repository", None),
                declared_formats=getattr(adapter, "declared_formats", formats),
                declared_tasks=getattr(adapter, "declared_tasks", tasks),
                adapter_state=(
                    "implemented" if getattr(adapter, "execution_ready", True) is True
                    else "deferred"
                ),
                deferred_reason=getattr(adapter, "deferred_reason", None),
                # Compatibility field: this reports adapter implementation only,
                # never Runtime installation or activation state.
                execution_state=(
                    "ready" if getattr(adapter, "execution_ready", True) is True
                    else "adapter_not_implemented"
                ),
            ))
        return tuple(sorted(descriptors, key=lambda item: item.runtime_id))

    def register_protocol_dispatcher(self, protocol_id: str, dispatcher: object) -> None:
        """Register a trusted application-composed dispatcher for a non-core protocol.

        This is composition-only. Model metadata and Runtime descriptors cannot
        inject dispatcher objects or executable behavior.
        """
        if (
            not isinstance(protocol_id, str)
            or not re.fullmatch(r"[a-z][a-z0-9._-]{0,63}", protocol_id)
            or not callable(getattr(dispatcher, "dispatch", None))
            or protocol_id in self._protocol_dispatchers
        ):
            raise ValueError("runtime_protocol_dispatcher_invalid_or_duplicate")
        self._protocol_dispatchers[protocol_id] = dispatcher

    @property
    def protocol_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._protocol_dispatchers))

    async def dispatch_protocol(self, dispatcher_id: str, **kwargs: Any) -> bytes:
        """Route a protocol call through its trusted dispatcher.

        The dispatcher owns exact Runtime identity, active-state, consent,
        revocation, signature and module-integrity checks.
        """
        if not isinstance(dispatcher_id, str):
            raise TypeError("runtime_protocol_id_invalid")
        dispatcher = self._protocol_dispatchers.get(dispatcher_id)
        if dispatcher is None:
            raise LookupError("runtime_protocol_dispatcher_not_registered")
        result = await dispatcher.dispatch(**kwargs)
        if not isinstance(result, bytes):
            raise TypeError("runtime_protocol_dispatch_result_invalid")
        return result

    def resolve_with_reason(self, runtime_id: str, *, model_format: str, task: str):
        """Resolve an executable adapter and retain a stable rejection reason."""
        adapter = self._adapters.get(runtime_id)
        if adapter is None:
            return None, RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED.value
        if getattr(adapter, "execution_ready", True) is not True:
            return None, RuntimeInferenceFailureCode.ADAPTER_NOT_IMPLEMENTED.value
        if adapter.supports(model_format=model_format, task=task) is not True:
            if model_format not in getattr(adapter, "supported_formats", ()):
                return None, RuntimeInferenceFailureCode.MODEL_FORMAT_UNSUPPORTED.value
            if task not in getattr(adapter, "supported_tasks", ()):
                return None, RuntimeInferenceFailureCode.TASK_UNSUPPORTED.value
            return None, RuntimeInferenceFailureCode.EXECUTION_FAILED.value
        return adapter, None

    def resolve(self, runtime_id: str, *, model_format: str, task: str):
        adapter, _ = self.resolve_with_reason(
            runtime_id, model_format=model_format, task=task
        )
        return adapter

    def resolve_for_host_with_reason(
        self, runtime_id: str, *, model_format: str, task: str,
        os_name: str, architecture: str, abi: str, backend: str,
    ):
        """Resolve only against an exact, explicitly declared host tuple."""
        adapter, reason = self.resolve_with_reason(
            runtime_id, model_format=model_format, task=task
        )
        if adapter is None:
            return None, reason
        try:
            target = RuntimeInferenceHostTarget(os_name, architecture, abi, backend)
        except ValueError:
            return None, RuntimeInferenceFailureCode.HOST_TARGET_UNSUPPORTED.value
        if target not in getattr(adapter, "supported_host_targets", ()):
            return None, RuntimeInferenceFailureCode.HOST_TARGET_UNSUPPORTED.value
        return adapter, None

    def resolve_for_host(
        self, runtime_id: str, *, model_format: str, task: str,
        os_name: str, architecture: str, abi: str, backend: str,
    ):
        adapter, _ = self.resolve_for_host_with_reason(
            runtime_id, model_format=model_format, task=task,
            os_name=os_name, architecture=architecture, abi=abi, backend=backend,
        )
        return adapter

    async def health_check(
        self, runtime_id: str, *, executable: Path | None,
        timeout_seconds: float = 5.0,
    ) -> RuntimeInferenceHealth:
        """Run an adapter-owned bounded probe; registration alone never proves health."""
        adapter = self._adapters.get(runtime_id)
        if adapter is None:
            return RuntimeInferenceHealth(
                runtime_id, None, False,
                RuntimeInferenceFailureCode.ADAPTER_NOT_REGISTERED.value,
            )
        probe = getattr(adapter, "health_check", None)
        if not callable(probe):
            return RuntimeInferenceHealth(
                runtime_id, None, False,
                RuntimeInferenceFailureCode.HEALTH_CHECK_UNSUPPORTED.value,
            )
        try:
            result = await run_with_deadline(
                probe(executable=executable), timeout_seconds=timeout_seconds
            )
        except asyncio.CancelledError:
            raise
        except RuntimeInferenceError as exc:
            return RuntimeInferenceHealth(runtime_id, False, False, exc.code)
        except (OSError, RuntimeError, ValueError, TypeError, asyncio.SubprocessError):
            return RuntimeInferenceHealth(
                runtime_id, False, False,
                RuntimeInferenceFailureCode.HEALTH_CHECK_FAILED.value,
            )
        if not isinstance(result, RuntimeInferenceHealth) or result.runtime_id != runtime_id:
            return RuntimeInferenceHealth(
                runtime_id, False, False,
                RuntimeInferenceFailureCode.HEALTH_CHECK_FAILED.value,
            )
        return result

    async def readiness_for_host(
        self, runtime_id: str, *, model_format: str, task: str,
        os_name: str, architecture: str, abi: str, backend: str,
        executable: Path | None, health_timeout_seconds: float = 5.0,
    ) -> RuntimeInferenceReadiness:
        """Report runtime readiness without claiming model-specific readiness."""
        adapter, reason = self.resolve_for_host_with_reason(
            runtime_id, model_format=model_format, task=task,
            os_name=os_name, architecture=architecture, abi=abi, backend=backend,
        )
        if adapter is None:
            return RuntimeInferenceReadiness(
                runtime_id, False, None, reason or "ADAPTER_UNAVAILABLE"
            )
        health = await self.health_check(
            runtime_id,
            executable=executable,
            timeout_seconds=health_timeout_seconds,
        )
        if not health.ready:
            return RuntimeInferenceReadiness(
                runtime_id, False, None, health.reason_code
            )
        return RuntimeInferenceReadiness(
            runtime_id, True, None, "MODEL_READINESS_REQUIRES_MODEL_PROBE"
        )


class GGUFManagedRuntimeInferenceAdapter:
    """Managed llama.cpp adapter for GGUF text generation."""

    runtime_id = "llama.cpp-cli"
    runtime_capabilities = ("gguf-inference",)
    supported_formats = ("gguf",)
    supported_tasks = ("text_generation",)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "gguf" and task == "text_generation"

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth:
        """Verify the trusted llama.cpp executable with a bounded version probe."""
        import os
        import subprocess
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.is_symlink()
        ):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE"
            )
        process = None
        try:
            resolved = executable.resolve(strict=True)
            if (
                not resolved.is_file()
                or (os.name == "nt" and resolved.suffix.lower() != ".exe")
                or (os.name != "nt" and not os.access(resolved, os.X_OK))
            ):
                raise OSError("runtime_executable_invalid")
            creation_options = (
                {"creationflags": subprocess.CREATE_NO_WINDOW}
                if os.name == "nt" else {}
            )
            process = await asyncio.create_subprocess_exec(
                str(resolved), "--version",
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, cwd=str(resolved.parent),
                env={**os.environ, "NO_COLOR": "1"},
                **creation_options,
            )
            status = await asyncio.wait_for(process.wait(), timeout=5.0)
            if status != 0:
                return RuntimeInferenceHealth(
                    self.runtime_id, False, False, "RUNTIME_HEALTH_PROBE_FAILED"
                )
        except TimeoutError:
            if process is not None and process.returncode is None:
                process.kill()
                await process.wait()
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_HEALTH_PROBE_TIMEOUT"
            )
        except asyncio.CancelledError:
            if process is not None and process.returncode is None:
                process.kill()
                await process.wait()
            raise
        except (OSError, RuntimeError, ValueError):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE"
            )
        return RuntimeInferenceHealth(self.runtime_id, True, True, "RUNTIME_HEALTHY")

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        from agent.inference.gguf_inference import GGUFInferenceService
        from agent.inference.runtime import RuntimeRegistry

        return await GGUFInferenceService(
            RuntimeRegistry(executable), timeout_seconds=1800
        ).generate(
            model_path=str(model_path),
            prompt=prompt,
            max_tokens=options.get("max_tokens", 512),
            threads=options.get("threads", 4),
            gpu_layers=options.get("gpu_layers", 0),
            context_size=options.get("context_size", 4096),
        )
