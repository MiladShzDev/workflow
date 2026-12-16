"""Explicit, fail-closed runtime capability resolution."""

import json
import os
from pathlib import Path, PurePosixPath
from typing import ClassVar

from agent.inference.models import ModelFormat, ModelInspection, RuntimeResolution


class RuntimeRegistry:
    """Resolve an explicit executable or a validated updater-managed active runtime."""

    SUPPORTED_PLATFORMS: ClassVar[set[str]] = {"windows", "darwin"}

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
        """Resolve the updater's atomic JSON pointer, with legacy pointer support."""
        root = Path(value).expanduser()
        if not root.is_absolute() or root.is_symlink():
            return None
        try:
            resolved_root = root.resolve(strict=True)
            if not resolved_root.is_dir():
                return None

            # Runtime Manifest v2 activation writes this pointer only after every
            # package in the dependency closure passes digest, extraction and
            # health checks. Treat its contents as untrusted filesystem input.
            pointer = resolved_root / "active-runtime.json"
            if pointer.is_symlink():
                return None
            if pointer.is_file():
                if pointer.stat().st_size > 64 * 1024:
                    return None
                raw = pointer.read_text(encoding="utf-8")
                if not raw.endswith("\n"):
                    return None

                def reject_duplicate_keys(pairs):
                    document = {}
                    for key, item in pairs:
                        if key in document:
                            raise ValueError("duplicate_active_runtime_pointer_key")
                        document[key] = item
                    return document

                document = json.loads(raw, object_pairs_hook=reject_duplicate_keys)
                if (
                    not isinstance(document, dict)
                    or document.get("schema_version") != 1
                    or isinstance(document.get("schema_version"), bool)
                    or document.get("runtime_id") != "llama.cpp-cli"
                    or not isinstance(document.get("version"), str)
                    or not document["version"]
                    or isinstance(document.get("manifest_sequence"), bool)
                    or not isinstance(document.get("manifest_sequence"), int)
                    or document["manifest_sequence"] < 1
                    or not isinstance(document.get("manifest_sha256"), str)
                    or len(document["manifest_sha256"]) != 64
                    or any(ch not in "0123456789abcdef" for ch in document["manifest_sha256"])
                    or not isinstance(document.get("packages"), dict)
                    or not isinstance(document.get("entrypoints"), dict)
                ):
                    return None
                runtime_id = document["runtime_id"]
                package_dir = document["packages"].get(runtime_id)
                entrypoint = document["entrypoints"].get(runtime_id)
                if not isinstance(package_dir, str) or not isinstance(entrypoint, str):
                    return None
                package_relative = PurePosixPath(package_dir)
                entrypoint_relative = PurePosixPath(entrypoint)
                for relative in (package_relative, entrypoint_relative):
                    if (
                        not relative.parts
                        or (relative is package_relative and len(relative.parts) != 1)
                        or relative.is_absolute()
                        or "\\" in str(relative)
                        or any(part in ("", ".", "..") for part in relative.parts)
                    ):
                        return None
                package_root = resolved_root.joinpath(*package_relative.parts).resolve(strict=True)
                candidate = package_root.joinpath(*entrypoint_relative.parts).resolve(strict=True)
                if (
                    not package_root.is_relative_to(resolved_root)
                    or not candidate.is_relative_to(package_root)
                    or not candidate.is_file()
                    or not os.access(candidate, os.X_OK)
                ):
                    return None
                return candidate

            # Keep compatibility with installations created by the older updater.
            legacy = resolved_root / "active-runtime.txt"
            if legacy.is_symlink() or not legacy.is_file():
                return None
            raw = legacy.read_text(encoding="utf-8")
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
            candidate = resolved_root.joinpath(*relative.parts, "bin", "llama-cli").resolve(strict=True)
            if (
                not candidate.is_relative_to(resolved_root)
                or not candidate.is_file()
                or not os.access(candidate, os.X_OK)
            ):
                return None
            return candidate
        except (OSError, RuntimeError, ValueError, TypeError, json.JSONDecodeError):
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
