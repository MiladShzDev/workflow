"""Explicitly provisioned, private per-user storage for native inference artifacts."""
from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


class ManagedInferenceStorageError(RuntimeError):
    """A managed storage location is missing or unsafe."""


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

    @staticmethod
    def _resolve_root(raw_path: object, *, allow_missing: bool) -> Path:
        if not isinstance(raw_path, str) or not raw_path.strip() or len(raw_path) > 4096:
            raise ManagedInferenceStorageError("invalid_storage_path")
        requested = Path(raw_path).expanduser()
        if not requested.is_absolute() or ".." in requested.parts or requested.is_symlink():
            raise ManagedInferenceStorageError("unsafe_storage_path")
        missing: list[str] = []
        existing = requested
        while not existing.exists():
            if not allow_missing:
                raise ManagedInferenceStorageError("storage_path_not_writable")
            if existing == existing.parent:
                raise ManagedInferenceStorageError("storage_path_not_writable")
            missing.append(existing.name)
            existing = existing.parent
        try:
            if existing.is_symlink() or not existing.is_dir():
                raise ManagedInferenceStorageError("unsafe_storage_path")
            resolved = existing.resolve(strict=True)
            if not resolved.is_dir():
                raise ManagedInferenceStorageError("unsafe_storage_path")
            result = resolved.joinpath(*reversed(missing))
            if requested.exists():
                info = requested.lstat()
                if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
                    raise ManagedInferenceStorageError("unsafe_storage_path")
            return result
        except ManagedInferenceStorageError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise ManagedInferenceStorageError("storage_path_not_writable") from exc

    @classmethod
    def _load_config(cls, env: dict[str, str]) -> dict[str, str]:
        try:
            config_path = cls._storage_config_path(env)
        except ManagedInferenceStorageError:
            # Explicit app-state-root test/development environments may not set HOME.
            if env.get("MYAGENT_APP_STATE_ROOT"):
                return {}
            raise
        try:
            if not config_path.exists() and not config_path.is_symlink():
                return {}
            if config_path.is_symlink() or not config_path.is_file() or config_path.stat().st_size > 4096:
                raise ManagedInferenceStorageError("unsafe_storage_config_file")
            document = json.loads(config_path.read_text(encoding="utf-8"))
            if (
                not isinstance(document, dict)
                or not set(document).issubset({"app_state_root", "model_root", "runtime_root"})
                or not document
                or any(not isinstance(value, str) or not value.strip() for value in document.values())
            ):
                raise ManagedInferenceStorageError("invalid_storage_configuration")
            return document
        except ManagedInferenceStorageError:
            raise
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            raise ManagedInferenceStorageError("invalid_storage_configuration") from exc

    @classmethod
    def _write_config(cls, env: dict[str, str], document: dict[str, str]) -> None:
        config_path = cls._storage_config_path(env)
        try:
            config_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            if config_path.parent.is_symlink() or not config_path.parent.is_dir() or config_path.is_symlink():
                raise ManagedInferenceStorageError("unsafe_storage_config_root")
            fd, temporary_name = tempfile.mkstemp(prefix=".storage-", dir=config_path.parent)
            try:
                if os.name != "nt":
                    os.fchmod(fd, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump(document, stream, sort_keys=True)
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

    @classmethod
    def configure_app_state_root(cls, raw_path: object, environ: dict[str, str] | None = None) -> dict[str, object]:
        env = os.environ if environ is None else environ
        if env.get("MYAGENT_APP_STATE_ROOT", "").strip():
            raise ManagedInferenceStorageError("storage_path_environment_override")
        resolved = cls._resolve_root(raw_path, allow_missing=False)
        if not os.access(resolved, os.W_OK | os.X_OK):
            raise ManagedInferenceStorageError("storage_path_not_writable")
        with tempfile.NamedTemporaryFile(prefix=".myagent-write-check-", dir=resolved, delete=True):
            pass
        config = cls._load_config(env)
        config["app_state_root"] = str(resolved)
        cls._write_config(env, config)
        return {"app_state_root": str(resolved)}

    @classmethod
    def configure_storage_root(
        cls,
        storage_kind: str,
        raw_path: object,
        environ: dict[str, str] | None = None,
    ) -> dict[str, object]:
        if storage_kind not in {"model_root", "runtime_root"}:
            raise ManagedInferenceStorageError("invalid_storage_kind")
        env = os.environ if environ is None else environ
        if storage_kind == "runtime_root" and env.get("MYAGENT_MANAGED_RUNTIME_ROOT", "").strip():
            raise ManagedInferenceStorageError("storage_path_environment_override")
        resolved = cls._resolve_root(raw_path, allow_missing=False)
        if not os.access(resolved, os.W_OK | os.X_OK):
            raise ManagedInferenceStorageError("storage_path_not_writable")
        try:
            with tempfile.NamedTemporaryFile(prefix=".myagent-write-check-", dir=resolved, delete=True):
                pass
        except OSError as exc:
            raise ManagedInferenceStorageError("storage_path_not_writable") from exc
        config = cls._load_config(env)
        config[storage_kind] = str(resolved)
        cls._write_config(env, config)
        return {storage_kind: str(resolved)}

    @classmethod
    def from_environment(cls, environ: dict[str, str] | None = None) -> ManagedInferenceStorage:
        env = os.environ if environ is None else environ
        config = cls._load_config(env)
        raw_state = env.get("MYAGENT_APP_STATE_ROOT", "").strip() or config.get("app_state_root")
        if raw_state:
            if Path(raw_state).expanduser().is_symlink():
                raise ManagedInferenceStorageError("unsafe_application_state_root")
            state_root = cls._resolve_root(raw_state, allow_missing=True)
        else:
            state_root = cls._resolve_root(str(cls._default_app_state_root(env)), allow_missing=True)
        raw_runtime = env.get("MYAGENT_MANAGED_RUNTIME_ROOT", "").strip() or config.get("runtime_root")
        runtime_root = (
            cls._resolve_root(raw_runtime, allow_missing=True)
            if raw_runtime else state_root / "runtimes"
        )
        model_root = (
            cls._resolve_root(config["model_root"], allow_missing=True)
            if "model_root" in config else state_root / "models"
        )
        return cls(app_state_root=state_root, runtime_root=runtime_root, model_root=model_root)

    def status(self) -> dict[str, object]:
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
        """Create only the configured roots after an explicit user action."""
        try:
            self.app_state_root.parent.mkdir(parents=True, exist_ok=True)
            self._ensure_private_directory(self.app_state_root)
            for root in (self.runtime_root, self.model_root):
                root.parent.mkdir(parents=True, exist_ok=True)
                if root.parent.is_symlink() or root.parent.resolve(strict=True) != root.parent:
                    raise ManagedInferenceStorageError("unsafe_managed_storage_directory")
                self._ensure_private_directory(root)
        except ManagedInferenceStorageError:
            raise
        except OSError as exc:
            raise ManagedInferenceStorageError("managed_storage_setup_failed") from exc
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
