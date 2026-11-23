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
APP_BUNDLE_ENV = "MYAGENT_APP_BUNDLE_PATH"


def build_runtime_registry(
    environ: Mapping[str, str] | None = None,
) -> RuntimeRegistry:
    """Build the registry from explicit deployment configuration.

    Explicit executable configuration takes precedence inside RuntimeRegistry.
    Empty or whitespace-only environment values are treated as unset.
    """
    values = os.environ if environ is None else environ
    app_bundle = values.get(APP_BUNDLE_ENV, "").strip()
    if app_bundle:
        # Desktop-launched inference never falls back to PATH, shell overrides, or
        # a user-managed runtime; the API independently verifies this exact path.
        from pathlib import Path
        bundle = Path(app_bundle).expanduser()
        candidate = bundle / "Contents" / "Frameworks" / "InferenceEngines" / "llama-cli"
        executable = str(candidate) if bundle.is_absolute() and not bundle.is_symlink() and candidate.is_file() else None
        return RuntimeRegistry(llama_cpp_executable=executable, managed_runtime_root=None)

    executable = values.get(EXECUTABLE_ENV, "").strip() or None
    managed_root = values.get(MANAGED_ROOT_ENV, "").strip() or None
    if managed_root is None:
        # Storage configuration owns the independent Runtime root. Resolution is
        # read-only and does not create directories or touch the network.
        try:
            from agent.inference.managed_storage import ManagedInferenceStorage
            managed_root = str(ManagedInferenceStorage.from_environment(values).runtime_root)
        except Exception:
            managed_root = None
    return RuntimeRegistry(
        llama_cpp_executable=executable,
        managed_runtime_root=managed_root,
    )
