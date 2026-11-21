"""Cross-process serialization for managed runtime installation and activation writes.

Named lock files live in the already-existing application state root. Merely
constructing or reading a registry does not create either lock file.
"""
from __future__ import annotations

import os
import stat
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

_LOCKS_GUARD = threading.Lock()
_THREAD_LOCKS: dict[str, threading.RLock] = {}
_LOCAL = threading.local()
_LOCK_FILE_NAME = ".managed-runtime.lock"
_INSTALL_LOCK_FILE_NAME = ".managed-runtime-install.lock"


def _thread_lock(key: str) -> threading.RLock:
    with _LOCKS_GUARD:
        lock = _THREAD_LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _THREAD_LOCKS[key] = lock
        return lock


def _open_lock_file(path: Path) -> int:
    if path.is_symlink():
        raise RuntimeError("managed_runtime_lock_symlink_rejected")
    flags = os.O_CREAT | os.O_RDWR
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    try:
        descriptor = os.open(path, flags, 0o600)
    except OSError as exc:
        raise RuntimeError("managed_runtime_process_lock_unavailable") from exc
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
            raise RuntimeError("managed_runtime_lock_file_invalid")
        if path.is_symlink():
            raise RuntimeError("managed_runtime_lock_symlink_rejected")
        if os.name != "nt":
            os.fchmod(descriptor, 0o600)
        if metadata.st_size == 0:
            os.write(descriptor, b"\0")
            os.fsync(descriptor)
        elif metadata.st_size != 1:
            raise RuntimeError("managed_runtime_lock_file_invalid")
        return descriptor
    except Exception:
        os.close(descriptor)
        raise


def _acquire_os_lock(descriptor: int) -> None:
    try:
        if os.name == "nt":
            import msvcrt

            os.lseek(descriptor, 0, os.SEEK_SET)
            msvcrt.locking(descriptor, msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(descriptor, fcntl.LOCK_EX)
    except OSError as exc:
        raise RuntimeError("managed_runtime_process_lock_unavailable") from exc


def _release_os_lock(descriptor: int) -> None:
    if os.name == "nt":
        import msvcrt

        os.lseek(descriptor, 0, os.SEEK_SET)
        msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(descriptor, fcntl.LOCK_UN)


@contextmanager
def _managed_runtime_named_lock(
    app_state_root: str | os.PathLike[str],
    lock_file_name: str,
    *,
    allow_reentrancy: bool = True,
) -> Iterator[None]:
    """Serialize cooperating processes using one named lock under the state root."""
    root = Path(app_state_root).expanduser()
    if not root.is_absolute() or root.is_symlink() or not root.is_dir():
        raise RuntimeError("unsafe_managed_runtime_lock_root")
    root = root.resolve(strict=True)
    key = f"{root}\0{lock_file_name}"
    lock_path = root / lock_file_name

    with _thread_lock(key):
        held: dict[str, list[int]] = getattr(_LOCAL, "held", {})
        current = held.get(key)
        if current is not None:
            if not allow_reentrancy:
                raise RuntimeError("managed_runtime_install_reentrancy_rejected")
            current[1] += 1
            try:
                yield
            finally:
                current[1] -= 1
            return

        descriptor = _open_lock_file(lock_path)
        try:
            _acquire_os_lock(descriptor)
        except Exception:
            os.close(descriptor)
            raise

        if not hasattr(_LOCAL, "held"):
            _LOCAL.held = {}
        _LOCAL.held[key] = [descriptor, 1]
        try:
            yield
        finally:
            del _LOCAL.held[key]
            try:
                _release_os_lock(descriptor)
            finally:
                os.close(descriptor)


@contextmanager
def managed_runtime_file_lock(app_state_root: str | os.PathLike[str]) -> Iterator[None]:
    """Serialize registry and activation transactions across cooperating processes."""
    with _managed_runtime_named_lock(app_state_root, _LOCK_FILE_NAME):
        yield


@contextmanager
def managed_runtime_install_lock(app_state_root: str | os.PathLike[str]) -> Iterator[None]:
    """Serialize installer lifecycles without blocking activation during downloads."""
    with _managed_runtime_named_lock(
        app_state_root,
        _INSTALL_LOCK_FILE_NAME,
        allow_reentrancy=False,
    ):
        yield
