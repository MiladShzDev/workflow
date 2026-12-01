"""Private durable storage for explicitly selected Diffusers offline bundles."""
from __future__ import annotations

import hashlib
import os
import re
import stat
import threading
import uuid
from pathlib import Path

from agent.inference.diffusers_offline_bundle_contract import (
    MAX_OFFLINE_BUNDLE_TOTAL_BYTES,
)
from agent.inference.diffusers_offline_bundle_verifier import (
    DiffusersOfflineBundleVerificationError,
    VerifiedDiffusersOfflineBundle,
    verify_diffusers_offline_bundle,
)

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_MAX_ARCHIVE_BYTES = MAX_OFFLINE_BUNDLE_TOTAL_BYTES + 16 * 1024 * 1024
_MAX_STORED_BUNDLES = 4
_MAX_STORED_BYTES = 2 * 1024**3
_MAX_STORE_ENTRIES = 8
_STORED_NAME = re.compile(r"^[0-9a-f]{64}\\.zip$")
_TEMP_NAME = re.compile(r"^\\.import-[0-9a-f]{32}\\.tmp$")
_STORE_LOCK = threading.RLock()


class DiffusersOfflineBundleStoreError(RuntimeError):
    """A selected offline bundle cannot be safely persisted or retrieved."""


class DiffusersOfflineBundleStore:
    """Copy selected archives into private app storage under their content digest."""

    _DIRECTORY = "diffusers-offline-bundles"

    def __init__(self, app_state_root: str | os.PathLike[str]) -> None:
        root = Path(app_state_root)
        if not root.is_absolute() or root.is_symlink() or not root.is_dir():
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_bundle_store_root_unsafe"
            )
        self._app_state_root = root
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
                raise DiffusersOfflineBundleStoreError(
                    "diffusers_offline_bundle_store_permissions_rejected"
                )
        except DiffusersOfflineBundleStoreError:
            raise
        except OSError as exc:
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_bundle_store_unavailable"
            ) from exc

    def _ensure_capacity(
        self,
        *,
        temporary: Path,
        additional_bytes: int,
    ) -> None:
        stored_bundles = 0
        stored_bytes = 0
        entries = 0
        try:
            for item in self._root.iterdir():
                if item == temporary:
                    continue
                entries += 1
                info = item.lstat()
                if (
                    not stat.S_ISREG(info.st_mode)
                    or stat.S_ISLNK(info.st_mode)
                    or info.st_nlink != 1
                    or stat.S_IMODE(info.st_mode) != 0o600
                ):
                    raise DiffusersOfflineBundleStoreError(
                        "diffusers_offline_bundle_store_inventory_invalid"
                    )
                if _STORED_NAME.fullmatch(item.name):
                    stored_bundles += 1
                elif not _TEMP_NAME.fullmatch(item.name):
                    raise DiffusersOfflineBundleStoreError(
                        "diffusers_offline_bundle_store_inventory_invalid"
                    )
                stored_bytes += info.st_size
        except DiffusersOfflineBundleStoreError:
            raise
        except OSError as exc:
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_bundle_store_unavailable"
            ) from exc
        if (
            entries >= _MAX_STORE_ENTRIES
            or stored_bundles >= _MAX_STORED_BUNDLES
            or stored_bytes + additional_bytes > _MAX_STORED_BYTES
        ):
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_bundle_store_capacity_exceeded"
            )

    def path_for_digest(self, archive_sha256: str) -> Path:
        if not isinstance(archive_sha256, str) or not _SHA256.fullmatch(archive_sha256):
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_archive_digest_invalid"
            )
        try:
            root_info = self._root.lstat()
        except FileNotFoundError as exc:
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_bundle_not_found"
            ) from exc
        except OSError as exc:
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_bundle_store_unavailable"
            ) from exc
        if (
            not stat.S_ISDIR(root_info.st_mode)
            or stat.S_ISLNK(root_info.st_mode)
            or (os.name != "nt" and stat.S_IMODE(root_info.st_mode) & 0o077)
        ):
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_bundle_store_permissions_rejected"
            )
        path = self._root / f"{archive_sha256}.zip"
        try:
            info = path.lstat()
        except FileNotFoundError as exc:
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_bundle_not_found"
            ) from exc
        except OSError as exc:
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_bundle_store_unavailable"
            ) from exc
        if (
            not stat.S_ISREG(info.st_mode)
            or stat.S_ISLNK(info.st_mode)
            or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600
            or not 1 <= info.st_size <= _MAX_ARCHIVE_BYTES
        ):
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_stored_bundle_invalid"
            )
        return path

    def verify(self, archive_sha256: str) -> VerifiedDiffusersOfflineBundle:
        path = self.path_for_digest(archive_sha256)
        try:
            return verify_diffusers_offline_bundle(
                path,
                expected_archive_sha256=archive_sha256,
            )
        except (DiffusersOfflineBundleVerificationError, OSError, ValueError) as exc:
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_stored_bundle_verification_failed"
            ) from exc

    def import_bundle(
        self,
        source_path: str | os.PathLike[str],
        *,
        expected_archive_sha256: str,
    ) -> VerifiedDiffusersOfflineBundle:
        """Persist a selected archive only after matching its detached SHA-256."""
        if not isinstance(expected_archive_sha256, str) or not _SHA256.fullmatch(
            expected_archive_sha256
        ):
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_archive_digest_invalid"
            )
        source = Path(source_path).expanduser()
        if not source.is_absolute() or source.is_symlink():
            raise DiffusersOfflineBundleStoreError(
                "diffusers_offline_archive_path_unsafe"
            )

        with _STORE_LOCK:
            self._ensure_root()
            destination = self._root / f"{expected_archive_sha256}.zip"
            temporary = self._root / f".import-{uuid.uuid4().hex}.tmp"
            source_fd = -1
            target_fd = -1
            try:
                source_fd = os.open(
                    source,
                    os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
                )
                source_info = os.fstat(source_fd)
                if (
                    not stat.S_ISREG(source_info.st_mode)
                    or source_info.st_nlink != 1
                    or not 1 <= source_info.st_size <= _MAX_ARCHIVE_BYTES
                ):
                    raise DiffusersOfflineBundleStoreError(
                        "diffusers_offline_archive_file_invalid"
                    )
                target_fd = os.open(
                    temporary,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL
                    | getattr(os, "O_NOFOLLOW", 0),
                    0o600,
                )
                os.fchmod(target_fd, 0o600)
                digest = hashlib.sha256()
                received = 0
                with os.fdopen(source_fd, "rb") as source_stream:
                    source_fd = -1
                    with os.fdopen(target_fd, "wb") as target_stream:
                        target_fd = -1
                        while chunk := source_stream.read(1024 * 1024):
                            received += len(chunk)
                            if received > source_info.st_size or received > _MAX_ARCHIVE_BYTES:
                                raise DiffusersOfflineBundleStoreError(
                                    "diffusers_offline_archive_size_changed"
                                )
                            digest.update(chunk)
                            target_stream.write(chunk)
                        target_stream.flush()
                        os.fsync(target_stream.fileno())
                if received != source_info.st_size:
                    raise DiffusersOfflineBundleStoreError(
                        "diffusers_offline_archive_size_changed"
                    )
                if digest.hexdigest() != expected_archive_sha256:
                    raise DiffusersOfflineBundleStoreError(
                        "diffusers_offline_archive_digest_mismatch"
                    )
                if destination.exists() or destination.is_symlink():
                    os.unlink(temporary)
                    temporary = None
                    return self.verify(expected_archive_sha256)
                self._ensure_capacity(
                    temporary=temporary,
                    additional_bytes=received,
                )
                try:
                    os.link(temporary, destination, follow_symlinks=False)
                except FileExistsError:
                    pass
                os.unlink(temporary)
                temporary = None
                try:
                    directory_fd = os.open(self._root, os.O_RDONLY)
                    try:
                        os.fsync(directory_fd)
                    finally:
                        os.close(directory_fd)
                except OSError:
                    pass
            except DiffusersOfflineBundleStoreError:
                raise
            except OSError as exc:
                raise DiffusersOfflineBundleStoreError(
                    "diffusers_offline_bundle_store_write_failed"
                ) from exc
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

            return self.verify(expected_archive_sha256)
