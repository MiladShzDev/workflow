"""Explicit, fail-closed runtime capability resolution."""

import os
from pathlib import Path, PurePosixPath

from agent.inference.models import ModelFormat, ModelInspection, RuntimeResolution


class RuntimeRegistry:
    """Resolve an explicit executable or a validated updater-managed active runtime."""

    SUPPORTED_PLATFORMS = {"windows", "darwin"}

    def __init__(
        self,
        llama_cpp_executable: str | Path | None = None,
        *,
        managed_runtime_root: str | Path | None = None,
    ):
        self._executable: Path | None = self._resolve_explicit(llama_cpp_executable)
        if self._executable is None and managed_runtime_root is not None:
            self._executable = self._resolve_managed(managed_runtime_root)

    @staticmethod
    def _resolve_explicit(value: str | Path | None) -> Path | None:
        if value is None:
            return None
        candidate = Path(value).expanduser()
        if not candidate.is_absolute():
            return None
        try:
            resolved = candidate.resolve(strict=True)
            if resolved.is_file() and os.access(resolved, os.X_OK):
                return resolved
        except (OSError, RuntimeError):
            pass
        return None

    @staticmethod
    def _resolve_managed(value: str | Path) -> Path | None:
        """Read the updater's relative active pointer without trusting its contents."""
        root = Path(value).expanduser()
        if not root.is_absolute() or root.is_symlink():
            return None
        try:
            resolved_root = root.resolve(strict=True)
            if not resolved_root.is_dir():
                return None
            pointer = resolved_root / "active-runtime.txt"
            if pointer.is_symlink() or not pointer.is_file():
                return None
            raw = pointer.read_text(encoding="utf-8")
            if len(raw) > 1024 or not raw.endswith("\n") or raw.count("\n") != 1:
                return None
            relative_text = raw[:-1]
            relative = PurePosixPath(relative_text)
            if (
                not relative_text
                or relative.is_absolute()
                or "\\" in relative_text
                or any(part in ("", ".", "..") for part in relative.parts)
            ):
                return None
            candidate = resolved_root.joinpath(*relative.parts, "bin", "llama-cli")
            resolved = candidate.resolve(strict=True)
            if (
                not resolved.is_relative_to(resolved_root)
                or not resolved.is_file()
                or not os.access(resolved, os.X_OK)
            ):
                return None
            return resolved
        except (OSError, RuntimeError, ValueError):
            return None

    @property
    def executable_path(self) -> Path | None:
        """Return the already-resolved executable; never discover or install one here."""
        return self._executable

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
                                     "Configure an executable llama.cpp CLI or install a verified managed runtime.", normalized)
        return RuntimeResolution(True, "llama.cpp-cli", "RUNTIME_AVAILABLE",
                                 "An executable llama.cpp CLI was found; model compatibility is not yet proven.", normalized)
