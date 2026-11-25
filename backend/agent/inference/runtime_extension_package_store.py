"""Immutable, bounded, content-addressed storage for signed Runtime Extension archives."""
from __future__ import annotations

import hashlib
import os
import re
import stat
import tempfile
from pathlib import Path

from agent.inference.runtime_extension_package import MAX_EXTENSION_ARCHIVE_BYTES
from agent.inference.runtime_file_lock import managed_runtime_file_lock

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_STORE_NAME = "runtime-extension-store"
_MAX_OBJECTS = 128
_MAX_TOTAL_BYTES = 256 * 1024 * 1024


class RuntimeExtensionPackageStoreError(RuntimeError):
    """Package object storage is unsafe, corrupt or over capacity."""


class RuntimeExtensionPackageStore:
    """Private immutable archive store rooted in the existing application state root.

    The archive digest is its only lookup key. Stored bytes are not authorization:
    callers must re-check durable consent, revocation, publisher signature and
    module integrity before every binding or dispatch.
    """

    def __init__(self, app_state_root: str | os.PathLike[str]) -> None:
        root = Path(app_state_root).expanduser()
        if not root.is_absolute() or root.is_symlink() or not root.is_dir():
            raise RuntimeExtensionPackageStoreError("unsafe_application_state_root")
        self._root = root.resolve(strict=True)
        self._store_root = self._root / _STORE_NAME

    @staticmethod
    def _ensure_private_directory(path: Path) -> None:
        if path.is_symlink():
            raise RuntimeExtensionPackageStoreError("unsafe_extension_package_store")
        try:
            path.mkdir(mode=0o700, parents=False, exist_ok=True)
            info = path.lstat()
        except OSError as exc:
            raise RuntimeExtensionPackageStoreError("extension_package_store_unavailable") from exc
        if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
            raise RuntimeExtensionPackageStoreError("unsafe_extension_package_store")
        if os.name != "nt":
            try:
                os.chmod(path, 0o700)
            except OSError as exc:
                raise RuntimeExtensionPackageStoreError("extension_package_store_unavailable") from exc

    def _prepare_parent(self, digest: str) -> Path:
        self._ensure_private_directory(self._store_root)
        sha_root = self._store_root / "sha256"
        self._ensure_private_directory(sha_root)
        prefix = sha_root / digest[:2]
        self._ensure_private_directory(prefix)
        return prefix

    def _measure_store(self) -> tuple[int, int]:
        if not self._store_root.exists():
            return 0, 0
        count = 0
        total = 0
        for current, dirs, files in os.walk(self._store_root, followlinks=False):
            current_path = Path(current)
            for name in dirs:
                path = current_path / name
                info = path.lstat()
                if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
                    raise RuntimeExtensionPackageStoreError("unsafe_extension_package_store")
            for name in files:
                path = current_path / name
                info = path.lstat()
                if not stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode):
                    raise RuntimeExtensionPackageStoreError("unsafe_extension_package_store")
                if not name.endswith(".zip") or info.st_nlink != 1:
                    raise RuntimeExtensionPackageStoreError("unsafe_extension_package_store")
                count += 1
                total += info.st_size
        return count, total

    def put(self, package_bytes: bytes) -> str:
        if (
            not isinstance(package_bytes, bytes)
            or not 1 <= len(package_bytes) <= MAX_EXTENSION_ARCHIVE_BYTES
        ):
            raise RuntimeExtensionPackageStoreError("extension_package_size_invalid")
        digest = hashlib.sha256(package_bytes).hexdigest()
        try:
            with managed_runtime_file_lock(self._root):
                parent = self._prepare_parent(digest)
                destination = parent / f"{digest}.zip"
                if destination.is_symlink():
                    raise RuntimeExtensionPackageStoreError("unsafe_extension_package_object")
                if destination.exists():
                    existing = self._read_verified(destination, digest)
                    if existing != package_bytes:
                        raise RuntimeExtensionPackageStoreError("extension_package_digest_conflict")
                    return digest
                count, total = self._measure_store()
                if count >= _MAX_OBJECTS or total + len(package_bytes) > _MAX_TOTAL_BYTES:
                    raise RuntimeExtensionPackageStoreError("extension_package_store_capacity_exceeded")
                descriptor, temporary_name = tempfile.mkstemp(
                    prefix=".extension-package-", dir=parent
                )
                try:
                    if os.name != "nt":
                        os.fchmod(descriptor, 0o600)
                    with os.fdopen(descriptor, "wb") as stream:
                        stream.write(package_bytes)
                        stream.flush()
                        os.fsync(stream.fileno())
                    temporary_path = Path(temporary_name)
                    try:
                        os.link(temporary_path, destination)
                    except FileExistsError:
                        existing = self._read_verified(destination, digest)
                        if existing != package_bytes:
                            raise RuntimeExtensionPackageStoreError("extension_package_digest_conflict")
                    finally:
                        temporary_path.unlink(missing_ok=True)
                    if os.name != "nt":
                        directory = os.open(parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
                        try:
                            os.fsync(directory)
                        finally:
                            os.close(directory)
                except RuntimeExtensionPackageStoreError:
                    raise
                except OSError as exc:
                    raise RuntimeExtensionPackageStoreError("extension_package_store_write_failed") from exc
                return digest
        except RuntimeExtensionPackageStoreError:
            raise
        except (OSError, RuntimeError) as exc:
            raise RuntimeExtensionPackageStoreError("extension_package_store_unavailable") from exc

    @staticmethod
    def _read_verified(path: Path, digest: str) -> bytes:
        descriptor = None
        try:
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            descriptor = os.open(path, flags)
            info = os.fstat(descriptor)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_nlink != 1
                or not 1 <= info.st_size <= MAX_EXTENSION_ARCHIVE_BYTES
            ):
                raise RuntimeExtensionPackageStoreError("unsafe_extension_package_object")
            with os.fdopen(descriptor, "rb") as stream:
                descriptor = None
                payload = stream.read(MAX_EXTENSION_ARCHIVE_BYTES + 1)
        except RuntimeExtensionPackageStoreError:
            raise
        except OSError as exc:
            raise RuntimeExtensionPackageStoreError("extension_package_store_read_failed") from exc
        finally:
            if descriptor is not None:
                os.close(descriptor)
        if len(payload) != info.st_size or hashlib.sha256(payload).hexdigest() != digest:
            raise RuntimeExtensionPackageStoreError("extension_package_object_corrupt")
        return payload

    def get(self, digest: object) -> bytes:
        if not isinstance(digest, str) or not _DIGEST.fullmatch(digest):
            raise RuntimeExtensionPackageStoreError("extension_package_digest_invalid")
        try:
            with managed_runtime_file_lock(self._root):
                sha_root = self._store_root / "sha256"
                parent = sha_root / digest[:2]
                for directory in (self._store_root, sha_root, parent):
                    try:
                        info = directory.lstat()
                    except FileNotFoundError as exc:
                        raise RuntimeExtensionPackageStoreError("extension_package_not_found") from exc
                    if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
                        raise RuntimeExtensionPackageStoreError("unsafe_extension_package_store")
                path = parent / f"{digest}.zip"
                try:
                    path.lstat()
                except FileNotFoundError as exc:
                    raise RuntimeExtensionPackageStoreError("extension_package_not_found") from exc
                return self._read_verified(path, digest)
        except RuntimeExtensionPackageStoreError:
            raise
        except (OSError, RuntimeError) as exc:
            raise RuntimeExtensionPackageStoreError("extension_package_store_unavailable") from exc


