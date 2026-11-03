"""Crash-safe ownership and conservative recovery for private temporary artifacts.

Each process owns a private run directory and holds an advisory OS lock for
its lifetime. A later process may remove only known, TTL-expired regular files
from a run directory whose lock can be acquired. Unknown entries and active
owners are always left untouched.
"""
from __future__ import annotations

import errno
import logging
import os
import re
import stat
import tempfile
import time
from pathlib import Path
from typing import Iterable

try:  # POSIX (macOS/Linux); recovery fails closed where advisory locks are absent.
    import fcntl
except ImportError:  # pragma: no cover - exercised on non-POSIX hosts
    fcntl = None


_logger = logging.getLogger(__name__)
_LOCK_NAME = ".owner.lock"
_RUN_PREFIX = "run-"
_SAFE_SUFFIXES = frozenset({".payload", ".png", ".jpg", ".gif", ".pdf", ".txt", ".md", ".json", ".csv"})


class ManagedTempArtifactRoot:
    """A private per-process directory below a stable, app-owned temp root."""

    def __init__(
        self,
        base_dir: str | os.PathLike[str],
        *,
        ttl_seconds: int,
        allowed_suffixes: Iterable[str],
        clock=time.time,
    ) -> None:
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 900:
            raise ValueError("ttl_seconds must be between 1 and 900")
        suffixes = frozenset(allowed_suffixes)
        if not suffixes or not suffixes.issubset(_SAFE_SUFFIXES):
            raise ValueError("unsupported temporary artifact suffix")
        self._ttl_seconds = ttl_seconds
        self._suffixes = suffixes
        self._clock = clock
        self._lock_fd: int | None = None
        self._base = Path(base_dir)
        self._ensure_private_directory(self._base)
        self.recovered_files = self._recover_expired_orphans()
        self.path = Path(tempfile.mkdtemp(prefix=_RUN_PREFIX, dir=self._base))
        self.path.chmod(0o700)
        lock_path = self.path / _LOCK_NAME
        flags = os.O_CREAT | os.O_EXCL | os.O_RDWR
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        self._lock_fd = os.open(lock_path, flags, 0o600)
        if fcntl is not None:
            try:
                fcntl.flock(self._lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                os.close(self._lock_fd)
                self._lock_fd = None
                raise
        if hasattr(os, "fchmod"):
            os.fchmod(self._lock_fd, 0o600)

    @staticmethod
    def _ensure_private_directory(path: Path) -> None:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("temporary artifact root must be a real directory")
        if hasattr(os, "getuid") and info.st_uid != os.getuid():
            raise PermissionError("temporary artifact root is not owned by this user")
        path.chmod(0o700)

    def _is_known_artifact(self, name: str) -> bool:
        match = re.fullmatch(r"[0-9a-f]{64}(\.[a-z]+)", name)
        return bool(match and match.group(1) in self._suffixes)

    def _recover_expired_orphans(self) -> int:
        # Without a cross-process lock primitive, never attempt orphan deletion.
        if fcntl is None:
            return 0
        removed = 0
        now = self._clock()
        try:
            candidates = list(self._base.iterdir())
        except OSError:
            _logger.warning("COMPUTER_USE_TEMP_ROOT_SCAN_FAILED", exc_info=True)
            return 0
        for candidate in candidates:
            try:
                info = candidate.lstat()
                if (
                    not candidate.name.startswith(_RUN_PREFIX)
                    or stat.S_ISLNK(info.st_mode)
                    or not stat.S_ISDIR(info.st_mode)
                    or (hasattr(os, "getuid") and info.st_uid != os.getuid())
                    or (stat.S_IMODE(info.st_mode) & 0o077)
                ):
                    continue
                lock_path = candidate / _LOCK_NAME
                flags = os.O_RDWR
                if hasattr(os, "O_NOFOLLOW"):
                    flags |= os.O_NOFOLLOW
                fd = os.open(lock_path, flags)
                try:
                    lock_info = os.fstat(fd)
                    if (
                        not stat.S_ISREG(lock_info.st_mode)
                        or (hasattr(os, "getuid") and lock_info.st_uid != os.getuid())
                        or (stat.S_IMODE(lock_info.st_mode) & 0o077)
                        or lock_info.st_mtime > now
                        or now - lock_info.st_mtime < self._ttl_seconds
                    ):
                        # A freshly created lock file may belong to a process
                        # between directory creation and flock acquisition.
                        # Wait one full TTL before considering it orphaned.
                        continue
                    try:
                        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except OSError as exc:
                        if exc.errno in (errno.EACCES, errno.EAGAIN):
                            continue
                        raise

                    entries = list(candidate.iterdir())
                    artifacts: list[Path] = []
                    safe = True
                    for entry in entries:
                        if entry.name == _LOCK_NAME:
                            continue
                        item_info = entry.lstat()
                        if (
                            not self._is_known_artifact(entry.name)
                            or not stat.S_ISREG(item_info.st_mode)
                            or (hasattr(os, "getuid") and item_info.st_uid != os.getuid())
                            or (stat.S_IMODE(item_info.st_mode) & 0o077)
                            or item_info.st_mtime > now
                            or now - item_info.st_mtime < self._ttl_seconds
                        ):
                            safe = False
                            break
                        artifacts.append(entry)
                    # Empty run directories are removable only after the same
                    # TTL, using the directory's persisted filesystem timestamp.
                    if not artifacts and now - info.st_mtime < self._ttl_seconds:
                        safe = False
                    if not safe:
                        continue
                    for artifact in artifacts:
                        artifact.unlink()
                        removed += 1
                    lock_path.unlink()
                    candidate.rmdir()
                except OSError:
                    _logger.warning(
                        "COMPUTER_USE_TEMP_ORPHAN_CLEANUP_FAILED",
                        exc_info=True,
                    )
                finally:
                    try:
                        fcntl.flock(fd, fcntl.LOCK_UN)
                    except OSError:
                        pass
                    os.close(fd)
            except FileNotFoundError:
                continue
            except OSError:
                _logger.warning("COMPUTER_USE_TEMP_ORPHAN_INSPECTION_FAILED", exc_info=True)
        return removed

    def close(self) -> bool:
        """Remove an empty owned run directory; retain its lock if artifacts remain."""
        if self._lock_fd is None:
            return not self.path.exists()
        lock_path = self.path / _LOCK_NAME
        try:
            remaining = [item for item in self.path.iterdir() if item.name != _LOCK_NAME]
            if remaining:
                return False
            lock_path.unlink(missing_ok=True)
            self.path.rmdir()
        except OSError:
            return False
        fd = self._lock_fd
        self._lock_fd = None
        if fcntl is not None:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        os.close(fd)
        return True
