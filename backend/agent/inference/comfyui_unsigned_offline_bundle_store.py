"""Private content-addressed storage for unsigned ComfyUI offline bundles."""
from __future__ import annotations

import hashlib
import os
import re
import stat
import threading
import uuid
from pathlib import Path

from agent.inference.comfyui_unsigned_offline_bundle import (
    ComfyUIUnsignedBundleError,
    VerifiedComfyUIUnsignedBundle,
    verify_comfyui_unsigned_offline_bundle,
)

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_MAX_ARCHIVE_BYTES = 12 * 1024**3
_MAX_STORED_BUNDLES = 4
_MAX_STORED_BYTES = 24 * 1024**3
_LOCK = threading.RLock()


class ComfyUIUnsignedBundleStoreError(RuntimeError):
    """An unsigned ComfyUI archive could not be safely stored or retrieved."""


class ComfyUIUnsignedBundleStore:
    """Persist archives privately by SHA-256 and reverify them on every read."""

    _DIRECTORY = "comfyui-unsigned-bundles"

    def __init__(self, app_state_root: str | os.PathLike[str]) -> None:
        root = Path(app_state_root)
        if not root.is_absolute() or root.is_symlink() or not root.is_dir():
            raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_store_root_unsafe")
        self._root = root / self._DIRECTORY

    def _ensure_root(self) -> None:
        try:
            if not self._root.exists() and not self._root.is_symlink():
                self._root.mkdir(mode=0o700)
            info = self._root.lstat()
            if (
                not stat.S_ISDIR(info.st_mode)
                or stat.S_ISLNK(info.st_mode)
                or (os.name != "nt" and stat.S_IMODE(info.st_mode) & 0o077)
            ):
                raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_store_permissions_rejected")
        except ComfyUIUnsignedBundleStoreError:
            raise
        except OSError as exc:
            raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_store_unavailable") from exc

    def _path(self, digest: str) -> Path:
        if not isinstance(digest, str) or not _DIGEST.fullmatch(digest):
            raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_archive_digest_invalid")
        try:
            root_info = self._root.lstat()
            info = (self._root / f"{digest}.zip").lstat()
        except FileNotFoundError as exc:
            raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_not_found") from exc
        except OSError as exc:
            raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_store_unavailable") from exc
        if (
            not stat.S_ISDIR(root_info.st_mode)
            or stat.S_ISLNK(root_info.st_mode)
            or (os.name != "nt" and stat.S_IMODE(root_info.st_mode) & 0o077)
        ):
            raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_store_permissions_rejected")
        if (
            not stat.S_ISREG(info.st_mode)
            or stat.S_ISLNK(info.st_mode)
            or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600
            or not 1 <= info.st_size <= _MAX_ARCHIVE_BYTES
        ):
            raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_stored_archive_invalid")
        return self._root / f"{digest}.zip"

    def verify(self, digest: str) -> VerifiedComfyUIUnsignedBundle:
        path = self._path(digest)
        try:
            return verify_comfyui_unsigned_offline_bundle(path, expected_archive_sha256=digest)
        except (ComfyUIUnsignedBundleError, OSError, ValueError) as exc:
            raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_stored_verification_failed") from exc

    def import_bundle(
        self,
        source_path: str | os.PathLike[str],
        *,
        expected_archive_sha256: str,
    ) -> VerifiedComfyUIUnsignedBundle:
        """Copy, hash and verify an explicitly selected archive before publication."""
        if not isinstance(expected_archive_sha256, str) or not _DIGEST.fullmatch(expected_archive_sha256):
            raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_archive_digest_invalid")
        source = Path(source_path).expanduser()
        if not source.is_absolute() or source.is_symlink():
            raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_archive_path_unsafe")
        with _LOCK:
            self._ensure_root()
            destination = self._root / f"{expected_archive_sha256}.zip"
            temporary = self._root / f".import-{uuid.uuid4().hex}.tmp"
            source_fd = target_fd = -1
            try:
                source_fd = os.open(source, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
                before = os.fstat(source_fd)
                if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or not 1 <= before.st_size <= _MAX_ARCHIVE_BYTES:
                    raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_archive_file_invalid")
                target_fd = os.open(
                    temporary,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                    0o600,
                )
                digest = hashlib.sha256()
                received = 0
                with os.fdopen(source_fd, "rb") as src:
                    source_fd = -1
                    with os.fdopen(target_fd, "wb") as dst:
                        target_fd = -1
                        while chunk := src.read(1024 * 1024):
                            received += len(chunk)
                            if received > before.st_size or received > _MAX_ARCHIVE_BYTES:
                                raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_archive_size_changed")
                            digest.update(chunk)
                            dst.write(chunk)
                        dst.flush()
                        os.fsync(dst.fileno())
                after = os.stat(source, follow_symlinks=False)
                if received != before.st_size or (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) != (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns):
                    raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_archive_size_changed")
                if digest.hexdigest() != expected_archive_sha256:
                    raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_archive_digest_mismatch")
                if destination.exists() or destination.is_symlink():
                    temporary.unlink()
                    temporary = None
                    return self.verify(expected_archive_sha256)
                count = total = 0
                for item in self._root.iterdir():
                    if item == temporary:
                        continue
                    count += 1
                    info = item.lstat()
                    if not stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode) or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600 or not _DIGEST.fullmatch(item.stem) or item.suffix != ".zip":
                        raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_store_inventory_invalid")
                    total += info.st_size
                if count >= _MAX_STORED_BUNDLES or total + received > _MAX_STORED_BYTES:
                    raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_store_capacity_exceeded")
                try:
                    os.link(temporary, destination, follow_symlinks=False)
                except FileExistsError:
                    pass
                temporary.unlink()
                temporary = None
                return self.verify(expected_archive_sha256)
            except ComfyUIUnsignedBundleStoreError:
                raise
            except OSError as exc:
                raise ComfyUIUnsignedBundleStoreError("comfyui_bundle_store_write_failed") from exc
            finally:
                if source_fd >= 0:
                    os.close(source_fd)
                if target_fd >= 0:
                    os.close(target_fd)
                if temporary is not None:
                    try:
                        temporary.unlink()
                    except OSError:
                        pass
