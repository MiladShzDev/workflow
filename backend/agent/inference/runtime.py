"""Explicit, fail-closed runtime capability resolution."""

import os
from pathlib import Path

from agent.inference.models import ModelFormat, ModelInspection, RuntimeResolution


class RuntimeRegistry:
    """Resolve only an explicitly configured llama.cpp CLI executable."""

    SUPPORTED_PLATFORMS = {"windows", "darwin"}

    def __init__(self, llama_cpp_executable: str | Path | None = None):
        self._executable: Path | None = None
        if llama_cpp_executable is not None:
            candidate = Path(llama_cpp_executable).expanduser()
            if candidate.is_absolute():
                try:
                    resolved = candidate.resolve(strict=True)
                    if resolved.is_file() and os.access(resolved, os.X_OK):
                        self._executable = resolved
                except (OSError, RuntimeError):
                    self._executable = None

    def resolve_runtime(self, model: ModelInspection, platform: str) -> RuntimeResolution:
        normalized = platform.strip().lower()
        if normalized not in self.SUPPORTED_PLATFORMS:
            return RuntimeResolution(False, None, "UNSUPPORTED_PLATFORM",
                                     "Native inference currently targets Windows and macOS.", normalized)
        if model.format is not ModelFormat.GGUF or not model.runnable_candidate:
            return RuntimeResolution(False, None, "UNSUPPORTED_MODEL_FORMAT",
                                     "No runtime adapter is available for this model format.", normalized)
        if self._executable is None:
            return RuntimeResolution(False, None, "RUNTIME_NOT_INSTALLED",
                                     "Configure an absolute path to an executable llama.cpp CLI binary.", normalized)
        return RuntimeResolution(True, "llama.cpp-cli", "RUNTIME_AVAILABLE",
                                 "An executable llama.cpp CLI was found; model compatibility is not yet proven.", normalized)
