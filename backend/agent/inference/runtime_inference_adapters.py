"""Application-owned dispatch boundary for already-active managed runtimes."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


@dataclass(frozen=True, slots=True)
class RuntimeInferenceAdapterDescriptor:
    """Declarative execution capabilities contributed by one app-owned adapter."""

    runtime_id: str
    supported_formats: tuple[str, ...]
    supported_tasks: tuple[str, ...]
    capabilities: tuple[str, ...]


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

    def register(self, adapter: ManagedRuntimeInferenceAdapter) -> None:
        runtime_id = getattr(adapter, "runtime_id", None)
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
            formats = getattr(adapter, "supported_formats", None)
            tasks = getattr(adapter, "supported_tasks", None)
            if (
                not isinstance(formats, tuple)
                or not formats
                or not isinstance(tasks, tuple)
                or not tasks
            ):
                continue
            descriptors.append(RuntimeInferenceAdapterDescriptor(
                runtime_id=adapter.runtime_id,
                supported_formats=formats,
                supported_tasks=tasks,
                capabilities=adapter.runtime_capabilities,
            ))
        return tuple(sorted(descriptors, key=lambda item: item.runtime_id))

    def resolve(
        self,
        runtime_id: str,
        *,
        model_format: str,
        task: str,
    ) -> ManagedRuntimeInferenceAdapter | None:
        adapter = self._adapters.get(runtime_id)
        if adapter is None or adapter.supports(model_format=model_format, task=task) is not True:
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
