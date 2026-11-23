"""Environment-based composition for the native inference runtime registry.

This module only resolves already-installed executables. It performs no network
requests, downloads, installation, or user-consent decisions.
"""
from __future__ import annotations

import os
from collections.abc import Mapping

from agent.inference.managed_storage import (
    ManagedInferenceStorage,
    ManagedInferenceStorageError,
)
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
    executable = values.get(EXECUTABLE_ENV, "").strip() or None
    managed_root = values.get(MANAGED_ROOT_ENV, "").strip() or None
    if managed_root is None:
        # Storage configuration owns the independent Runtime root. Resolution is
        # read-only and does not create directories or touch the network.
        try:
            managed_root = str(ManagedInferenceStorage.from_environment(values).runtime_root)
        except ManagedInferenceStorageError:
            managed_root = None

    app_bundle = values.get(APP_BUNDLE_ENV, "").strip()
    if app_bundle:
        # Prefer the immutable bundled executable. The app-managed Runtime root
        # remains available as a fallback when the bundle has no usable binary.
        from pathlib import Path
        bundle = Path(app_bundle).expanduser()
        candidate = bundle / "Contents" / "Frameworks" / "InferenceEngines" / "llama-cli"
        if (
            bundle.is_absolute()
            and not bundle.is_symlink()
            and candidate.is_file()
            and not candidate.is_symlink()
        ):
            # A valid app-bundled engine has precedence over both explicit and
            # managed executables; managed Runtime remains the fallback if absent.
            executable = str(candidate)
    return RuntimeRegistry(
        llama_cpp_executable=executable,
        managed_runtime_root=managed_root,
    )
    return RuntimeRegistry(
        llama_cpp_executable=executable,
        managed_runtime_root=managed_root,
    )
