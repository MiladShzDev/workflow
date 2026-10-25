"""Explicitly provisioned, private per-user storage for native inference artifacts."""
from __future__ import annotations

import os
import stat
import sys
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
        if isinstance(raw, str) and raw.strip():
            candidate = Path(raw).expanduser()
        else:
            # Packaged/Desktop use must not require users to configure an
            # environment variable. Keep all artifacts under a per-user root.
            home = env.get("USERPROFILE") if os.name == "nt" else env.get("HOME")
            if not isinstance(home, str) or not home.strip():
                raise ManagedInferenceStorageError("application_state_root_unavailable")
            home_path = Path(home).expanduser()
            if not home_path.is_absolute():
                raise ManagedInferenceStorageError("unsafe_application_state_root")
            if os.name == "nt":
                base = env.get("LOCALAPPDATA")
                candidate = (Path(base) if isinstance(base, str) and base.strip()
                             else home_path / "AppData" / "Local") / "MYAGENT"
            elif sys.platform == "darwin":
                candidate = home_path / "Library" / "Application Support" / "MYAGENT"
            else:
                candidate = home_path / ".myagent"
        if not candidate.is_absolute() or candidate.is_symlink():
            raise ManagedInferenceStorageError("unsafe_application_state_root")
        try:
            # The final app-owned root may not exist until the user confirms
            # setup. Validate its existing parent now; never follow a final
            # symlink if a root already exists.
            parent = candidate.parent.resolve(strict=True)
            if not parent.is_dir():
                raise ManagedInferenceStorageError("unsafe_application_state_root")
            if candidate.exists():
                candidate_info = candidate.lstat()
                resolved = candidate.resolve(strict=True)
                info = resolved.stat()
                if (
                    not stat.S_ISDIR(candidate_info.st_mode)
                    or stat.S_ISLNK(candidate_info.st_mode)
                    or not resolved.is_dir()
                    or stat.S_ISLNK(info.st_mode)
                ):
                    raise ManagedInferenceStorageError("unsafe_application_state_root")
            else:
                resolved = parent / candidate.name
        except ManagedInferenceStorageError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise ManagedInferenceStorageError("application_state_root_unavailable") from exc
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
        # Platform base directories (for example ~/Library/Application Support)
        # are not guaranteed to exist on a fresh account. Create the standard
        # parent path only after explicit user setup, then lock down app-owned dirs.
        try:
            self.app_state_root.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ManagedInferenceStorageError("managed_storage_setup_failed") from exc
        if self.app_state_root.parent.is_symlink() or not self.app_state_root.parent.is_dir():
            raise ManagedInferenceStorageError("unsafe_managed_storage_directory")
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
