"""Application-owned dispatch boundary for already-active managed runtimes."""
from __future__ import annotations

import re
from dataclasses import dataclass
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
    execution_state: str = "ready"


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


class ManagedRuntimeInferenceAdapterRegistry:
    """Explicit app-composition registry; model metadata cannot register adapters."""

    def __init__(self) -> None:
        self._adapters: dict[str, ManagedRuntimeInferenceAdapter] = {}
        self._protocol_dispatchers: dict[str, object] = {}

    def register(self, adapter: ManagedRuntimeInferenceAdapter) -> None:
        runtime_id = getattr(adapter, "runtime_id", None)
        host_targets = getattr(adapter, "supported_host_targets", ())
        if (
            not isinstance(runtime_id, str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,127}", runtime_id)
            or not callable(getattr(adapter, "supports", None))
            or not callable(getattr(adapter, "generate", None))
            or not isinstance(getattr(adapter, "runtime_capabilities", None), tuple)
            or any(
                not isinstance(value, str)
                or not re.fullmatch(r"[a-z][a-z0-9._-]{0,127}", value)
                for value in getattr(adapter, "runtime_capabilities", ())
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
        """Return only explicitly declared adapter capabilities, never catalog claims."""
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
                execution_state=(
                    "ready" if getattr(adapter, "execution_ready", True) is True
                    else "requires_installation_and_driver"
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

    def resolve(
        self,
        runtime_id: str,
        *,
        model_format: str,
        task: str,
    ) -> ManagedRuntimeInferenceAdapter | None:
        adapter = self._adapters.get(runtime_id)
        if (
            adapter is None
            or getattr(adapter, "execution_ready", True) is not True
            or adapter.supports(model_format=model_format, task=task) is not True
        ):
            return None
        return adapter

    def resolve_for_host(
        self,
        runtime_id: str,
        *,
        model_format: str,
        task: str,
        os_name: str,
        architecture: str,
        abi: str,
        backend: str,
    ) -> ManagedRuntimeInferenceAdapter | None:
        """Resolve only when model/task and the exact native host tuple are declared."""
        adapter = self.resolve(runtime_id, model_format=model_format, task=task)
        if adapter is None:
            return None
        target = RuntimeInferenceHostTarget(
            os_name=os_name,
            architecture=architecture,
            abi=abi,
            backend=backend,
        )
        supported_targets = getattr(adapter, "supported_host_targets", ())
        if not supported_targets or target not in supported_targets:
            return None
        return adapter


class GGUFManagedRuntimeInferenceAdapter:
    """Managed llama.cpp adapter for GGUF text generation."""

    runtime_id = "llama.cpp-cli"
    runtime_capabilities = ("gguf-inference",)
    supported_formats = ("gguf",)
    supported_tasks = ("text_generation",)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "gguf" and task == "text_generation"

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

        return await GGUFInferenceService(RuntimeRegistry(executable)).generate(
            model_path=str(model_path),
            prompt=prompt,
            max_tokens=options.get("max_tokens", 512),
            threads=options.get("threads", 4),
            gpu_layers=options.get("gpu_layers", 0),
            context_size=options.get("context_size", 4096),
        )
