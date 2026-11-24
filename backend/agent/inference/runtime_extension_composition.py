"""Explicit FastAPI composition for durable Runtime Extension dispatch."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from agent.inference.runtime_extension_host import RuntimeExtensionHost
from agent.inference.runtime_extension_runtime import (
    RuntimeExtensionProtocolDispatcher,
    RuntimeExtensionStateStore,
)
from agent.inference.runtime_inference_adapters import (
    ManagedRuntimeInferenceAdapterRegistry,
)
from agent.inference.runtime_registry import ManagedRuntimeRegistry


def configure_runtime_extension_dispatcher(
    app: Any,
    *,
    app_state_root: str | Path,
    extension_host: RuntimeExtensionHost,
) -> RuntimeExtensionProtocolDispatcher:
    """Compose Extension dispatch from release-owned trust and existing app state.

    The caller must supply an already constructed Host whose trust policy comes
    from release-owned Extension trust configuration. This function never
    provisions trust roots, creates the Application State Root, or starts a
    Runtime lifecycle.
    """
    state = getattr(app, "state", None)
    if state is None:
        raise TypeError("fastapi_application_state_required")
    if getattr(state, "runtime_activation_lifecycle_started", False):
        raise RuntimeError("runtime_extension_composition_after_startup_forbidden")
    if getattr(state, "runtime_extension_protocol_dispatcher", None) is not None:
        raise RuntimeError("runtime_extension_dispatcher_already_configured")
    if not isinstance(extension_host, RuntimeExtensionHost):
        raise TypeError("runtime_extension_host_required")
    adapters = getattr(state, "managed_runtime_inference_adapters", None)
    if not isinstance(adapters, ManagedRuntimeInferenceAdapterRegistry):
        raise TypeError("managed_runtime_inference_adapter_registry_required")

    root = Path(app_state_root).expanduser()
    if not root.is_absolute() or root.is_symlink() or not root.is_dir():
        raise ValueError("unsafe_runtime_extension_application_state_root")
    root = root.resolve(strict=True)
    runtime_registry = ManagedRuntimeRegistry(root)
    state_store = RuntimeExtensionStateStore(root)
    dispatcher = RuntimeExtensionProtocolDispatcher(
        runtime_registry=runtime_registry,
        state_store=state_store,
        extension_host=extension_host,
    )
    adapters.register_protocol_dispatcher("extension", dispatcher)
    state.runtime_extension_state_store = state_store
    state.runtime_extension_protocol_dispatcher = dispatcher
    return dispatcher
