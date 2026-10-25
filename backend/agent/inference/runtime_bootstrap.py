"""Environment-based composition for the native inference runtime registry.

This module only resolves already-installed executables. It performs no network
requests, downloads, installation, or user-consent decisions.
"""
from __future__ import annotations

import os
from collections.abc import Mapping

from agent.inference.runtime import RuntimeRegistry

EXECUTABLE_ENV = "MYAGENT_LLAMA_CPP_EXECUTABLE"
MANAGED_ROOT_ENV = "MYAGENT_MANAGED_RUNTIME_ROOT"


def build_runtime_registry(
    environ: Mapping[str, str] | None = None,
) -> RuntimeRegistry:
    """Build the registry from explicit deployment configuration.

    Explicit executable configuration takes precedence inside RuntimeRegistry.
    Empty or whitespace-only environment values are treated as unset.
    """
    values = os.environ if environ is None else environ
    executable = values.get(EXECUTABLE_ENV, "").strip() or None
    managed_root = values.get(MANAGED_ROOT_ENV, "").strip() or None
    if managed_root is None:
        # The desktop launcher owns this root. Resolve an already-installed
        # runtime from it without creating directories or touching the network.
        app_state_root = values.get("MYAGENT_APP_STATE_ROOT", "").strip()
        if app_state_root:
            from pathlib import Path

            candidate = Path(app_state_root).expanduser()
            if candidate.is_absolute() and not candidate.is_symlink():
                managed_root = str(candidate / "runtimes")
    return RuntimeRegistry(
        llama_cpp_executable=executable,
        managed_runtime_root=managed_root,
    )
