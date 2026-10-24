"""Explicitly provisioned, private per-user storage for native inference artifacts."""
from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path


class ManagedInferenceStorageError(RuntimeError):
    """The application-owned storage root is missing or unsafe."""


@dataclass(frozen=True, slots=True)
class ManagedInferenceStorage:
    app_state_root: Path
    runtime_root: Path
    model_root: Path

    @classmethod
    def from_environment(cls, environ: dict[str, str] | None = None) -> "ManagedInferenceStorage":
        env = os.environ if environ is None else environ
        raw = env.get("MYAGENT_APP_STATE_ROOT")
        if not isinstance(raw, str) or not raw.strip():
            raise ManagedInferenceStorageError("application_state_root_unavailable")
        candidate = Path(raw).expanduser()
        if not candidate.is_absolute() or candidate.is_symlink():
            raise ManagedInferenceStorageError("unsafe_application_state_root")
        try:
            # lstat checks the configured root itself without following a final
            # symlink. Parent components may legitimately be symlinked on macOS
            # (for example /var -> /private/var), so use the canonical root after
            # verifying that the configured root is an actual directory.
            candidate_info = candidate.lstat()
            resolved = candidate.resolve(strict=True)
            info = resolved.stat()
        except (OSError, RuntimeError, ValueError) as exc:
            raise ManagedInferenceStorageError("application_state_root_unavailable") from exc
        if (
            not stat.S_ISDIR(candidate_info.st_mode)
            or stat.S_ISLNK(candidate_info.st_mode)
            or not resolved.is_dir()
            or stat.S_ISLNK(info.st_mode)
        ):
            raise ManagedInferenceStorageError("unsafe_application_state_root")
        return cls(
            app_state_root=resolved,
            runtime_root=resolved / "runtimes",
            model_root=resolved / "models",
        )

    def status(self) -> dict[str, object]:
        """Read-only readiness query. Never creates directories."""
        runtime_ready = self._safe_existing_directory(self.runtime_root)
        model_ready = self._safe_existing_directory(self.model_root)
        return {
            "storage_configured": True,
            "runtime_root_ready": runtime_ready,
            "model_root_ready": model_ready,
            "runtime_root": str(self.runtime_root),
            "model_root": str(self.model_root),
            "setup_required": not (runtime_ready and model_ready),
        }

    def provision(self) -> dict[str, object]:
        """Create only app-owned child directories after an explicit user action."""
        self._ensure_private_directory(self.app_state_root)
        self._ensure_private_directory(self.runtime_root)
        self._ensure_private_directory(self.model_root)
        return self.status()

    @staticmethod
    def _safe_existing_directory(path: Path) -> bool:
        try:
            if path.is_symlink():
                return False
            resolved = path.resolve(strict=True)
            return resolved == path and resolved.is_dir()
        except (OSError, RuntimeError, ValueError):
            return False

    @classmethod
    def _ensure_private_directory(cls, path: Path) -> None:
        if path.is_symlink():
            raise ManagedInferenceStorageError("unsafe_managed_storage_directory")
        try:
            if not path.exists():
                path.mkdir(mode=0o700)
            info = path.lstat()
        except OSError as exc:
            raise ManagedInferenceStorageError("managed_storage_setup_failed") from exc
        if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
            raise ManagedInferenceStorageError("unsafe_managed_storage_directory")
        if os.name != "nt":
            try:
                os.chmod(path, 0o700)
            except OSError as exc:
                raise ManagedInferenceStorageError("managed_storage_permissions_failed") from exc
        if not cls._safe_existing_directory(path):
            raise ManagedInferenceStorageError("unsafe_managed_storage_directory")
