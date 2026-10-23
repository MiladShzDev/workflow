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
    return RuntimeRegistry(
        llama_cpp_executable=executable,
        managed_runtime_root=managed_root,
    )
