"""Explicitly provisioned, private per-user storage for native inference artifacts."""
from __future__ import annotations

import os
import json
import tempfile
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

    @staticmethod
    def _default_app_state_root(env: dict[str, str]) -> Path:
        home = env.get("USERPROFILE") if os.name == "nt" else env.get("HOME")
        if not isinstance(home, str) or not home.strip():
            raise ManagedInferenceStorageError("application_state_root_unavailable")
        home_path = Path(home).expanduser()
        if not home_path.is_absolute():
            raise ManagedInferenceStorageError("unsafe_application_state_root")
        if os.name == "nt":
            base = env.get("LOCALAPPDATA")
            return (Path(base) if isinstance(base, str) and base.strip()
                    else home_path / "AppData" / "Local") / "MYAGENT"
        return home_path / ".myagent"

    @staticmethod
    def _storage_config_path(env: dict[str, str]) -> Path:
        home = env.get("USERPROFILE") if os.name == "nt" else env.get("HOME")
        if not isinstance(home, str) or not home.strip():
            raise ManagedInferenceStorageError("application_state_root_unavailable")
        home_path = Path(home).expanduser()
        if os.name == "nt":
            base = env.get("APPDATA")
            config_root = Path(base).expanduser() if isinstance(base, str) and base.strip() else home_path / "AppData" / "Roaming"
            return config_root / "MYAGENT" / "storage.json"
        if sys.platform == "darwin":
            return home_path / "Library" / "Application Support" / "MYAGENT" / "storage.json"
        xdg = env.get("XDG_CONFIG_HOME")
        config_root = Path(xdg).expanduser() if isinstance(xdg, str) and xdg.strip() else home_path / ".config"
        if not config_root.is_absolute():
            raise ManagedInferenceStorageError("unsafe_storage_config_root")
        return config_root / "myagent" / "storage.json"

    @classmethod
    def configure_app_state_root(cls, raw_path: object, environ: dict[str, str] | None = None) -> dict[str, object]:
        env = os.environ if environ is None else environ
        if isinstance(env.get("MYAGENT_APP_STATE_ROOT"), str) and env["MYAGENT_APP_STATE_ROOT"].strip():
            raise ManagedInferenceStorageError("storage_path_environment_override")
        if not isinstance(raw_path, str) or not raw_path.strip() or len(raw_path) > 4096:
            raise ManagedInferenceStorageError("invalid_storage_path")
        requested = Path(raw_path).expanduser()
        if not requested.is_absolute() or ".." in requested.parts or requested.is_symlink():
            raise ManagedInferenceStorageError("unsafe_storage_path")
        try:
            resolved = requested.resolve(strict=True)
            if not resolved.is_dir() or resolved != Path(os.path.abspath(requested)):
                raise ManagedInferenceStorageError("unsafe_storage_path")
            if not os.access(resolved, os.W_OK | os.X_OK):
                raise ManagedInferenceStorageError("storage_path_not_writable")
            for child_name in ("models", "runtimes"):
                child = resolved / child_name
                if child.is_symlink() or (child.exists() and not child.is_dir()):
                    raise ManagedInferenceStorageError("unsafe_managed_storage_directory")
            with tempfile.NamedTemporaryFile(prefix=".myagent-write-check-", dir=resolved, delete=True):
                pass
        except ManagedInferenceStorageError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise ManagedInferenceStorageError("storage_path_not_writable") from exc

        config_path = cls._storage_config_path(env)
        try:
            config_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            if config_path.parent.is_symlink() or not config_path.parent.is_dir():
                raise ManagedInferenceStorageError("unsafe_storage_config_root")
            if config_path.is_symlink():
                raise ManagedInferenceStorageError("unsafe_storage_config_file")
            fd, temporary_name = tempfile.mkstemp(prefix=".storage-", dir=config_path.parent)
            try:
                if os.name != "nt":
                    os.fchmod(fd, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump({"app_state_root": str(resolved)}, stream)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary_name, config_path)
            except Exception:
                try:
                    os.close(fd)
                except OSError:
                    pass
                try:
                    os.unlink(temporary_name)
                except OSError:
                    pass
                raise
        except ManagedInferenceStorageError:
            raise
        except OSError as exc:
            raise ManagedInferenceStorageError("storage_configuration_write_failed") from exc
        return {"app_state_root": str(resolved)}

    @classmethod
    def from_environment(cls, environ: dict[str, str] | None = None) -> "ManagedInferenceStorage":
        env = os.environ if environ is None else environ
        raw = env.get("MYAGENT_APP_STATE_ROOT")
        if isinstance(raw, str) and raw.strip():
            candidate = Path(raw).expanduser()
        else:
            candidate = cls._default_app_state_root(env)
            config_path = cls._storage_config_path(env)
            try:
                if config_path.exists() or config_path.is_symlink():
                    if config_path.is_symlink() or not config_path.is_file() or config_path.stat().st_size > 4096:
                        raise ManagedInferenceStorageError("unsafe_storage_config_file")
                    config = json.loads(config_path.read_text(encoding="utf-8"))
                    if (not isinstance(config, dict) or set(config) != {"app_state_root"}
                            or not isinstance(config["app_state_root"], str)
                            or not config["app_state_root"].strip()):
                        raise ManagedInferenceStorageError("invalid_storage_configuration")
                    candidate = Path(config["app_state_root"]).expanduser()
            except ManagedInferenceStorageError:
                raise
            except (OSError, RuntimeError, ValueError, TypeError) as exc:
                raise ManagedInferenceStorageError("invalid_storage_configuration") from exc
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
            "app_state_root": str(self.app_state_root),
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
