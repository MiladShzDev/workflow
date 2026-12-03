from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import signal
import stat
import subprocess
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any


_APP_GROUP_ENV = "MYAGENT_OFFLINE_RUNTIME_APP_GROUP_PATH"


_APP_GROUP_ENV = "MYAGENT_OFFLINE_RUNTIME_APP_GROUP_PATH"
_CLIENT_PATH_ENV = "MYAGENT_OFFLINE_RUNTIME_CLIENT_PATH"
_APP_BUNDLE_ENV = "MYAGENT_APP_BUNDLE_PATH"
_TEAM_ID_ENV = "MYAGENT_EXPECTED_TEAM_IDENTIFIER"
_TRANSFER_DIRECTORY = "offline-runtime-transfer"
_MAX_REQUEST_BYTES = 64 * 1024
_MAX_WHEEL_COUNT = 128
_MAX_WHEEL_SIZE = 2 * 1024 * 1024 * 1024
_COPY_CHUNK_BYTES = 1024 * 1024
_IDENTIFIER_RE = re.compile(r"^[0-9a-f]{32}$")
_FINGERPRINT_RE = re.compile(r"^[0-9a-f]{64}$")
_TEAM_ID_RE = re.compile(r"^[A-Z0-9]{10}$")
_WHEEL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,250}\.whl$")


class OfflineRuntimeXPCStageError(RuntimeError):
    """Fail-closed error while transferring an offline wheel inventory to XPC."""


@dataclass(frozen=True)
class OfflineRuntimeXPCStageResult:
    request_id: str
    stage_id: str
    bundle_fingerprint: str
    wheels: tuple[dict[str, Any], ...]
    request_data: bytes


@dataclass(frozen=True)
class _WheelSource:
    path: Path
    filename: str
    size_bytes: int
    sha256: str
    device: int
    inode: int


class DiffusersOfflineXPCStageClient:
    """Copies a verified wheelhouse into App Group staging and invokes the signed XPC helper."""

    def __init__(
        self,
        *,
        helper_path: str | os.PathLike[str],
        app_group_path: str | os.PathLike[str],
        expected_team_identifier: str,
        app_bundle_path: str | os.PathLike[str] | None = None,
        timeout_seconds: int = 900,
        process_factory: Callable[..., subprocess.Popen[bytes]] = subprocess.Popen,
    ) -> None:
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 1800:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_timeout")
        self._helper_path = Path(helper_path)
        self._app_group_path = Path(app_group_path)
        self._expected_team_identifier = expected_team_identifier
        self._app_bundle_path = Path(app_bundle_path) if app_bundle_path else None
        self._timeout_seconds = timeout_seconds
        self._process_factory = process_factory

    @classmethod
    def from_environment(cls) -> DiffusersOfflineXPCStageClient:
        helper_path = os.environ.get(_CLIENT_PATH_ENV)
        app_group_path = os.environ.get(_APP_GROUP_ENV)
        team_identifier = os.environ.get(_TEAM_ID_ENV)
        app_bundle_path = os.environ.get(_APP_BUNDLE_ENV)
        if not helper_path or not app_group_path or not team_identifier or not app_bundle_path:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_environment_unavailable")
        return cls(
            helper_path=helper_path,
            app_group_path=app_group_path,
            expected_team_identifier=team_identifier,
            app_bundle_path=app_bundle_path,
        )

    def transfer_wheelhouse(
        self,
        wheel_paths: Sequence[str | os.PathLike[str]],
        *,
        bundle_fingerprint: str,
        request_id: str | None = None,
        stage_id: str | None = None,
        timeout_seconds: int = 900,
        cancelled: Callable[[], bool] | None = None,
    ) -> OfflineRuntimeXPCStageResult:
        if not _FINGERPRINT_RE.fullmatch(bundle_fingerprint):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_bundle_fingerprint")
        request_id = request_id or secrets.token_hex(16)
        stage_id = stage_id or secrets.token_hex(16)
        if not _IDENTIFIER_RE.fullmatch(request_id) or not _IDENTIFIER_RE.fullmatch(stage_id):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_identifier")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 1800:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_timeout")
        if cancelled is not None and not callable(cancelled):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_cancellation_callback")

        self._validate_helper()
        root_fd = self._open_app_group_root()
        transfer_fd = -1
        stage_fd = -1
        request_data = b""
        source_stage_created = False
        try:
            sources = self._inspect_wheels(wheel_paths, cancelled=cancelled)
            request = {
                "schema_version": 1,
                "request_id": request_id,
                "command": "install_wheels",
                "stage_id": stage_id,
                "bundle_fingerprint": bundle_fingerprint,
                "timeout_seconds": timeout_seconds,
                "wheels": [
                    {
                        "filename": item.filename,
                        "size_bytes": item.size_bytes,
                        "sha256": item.sha256,
                    }
                    for item in sources
                ],
            }
            request_data = json.dumps(
                request, sort_keys=True, separators=(",", ":"), ensure_ascii=True
            ).encode("ascii")
            if not request_data or len(request_data) > _MAX_REQUEST_BYTES:
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_request_too_large")

            transfer_fd = self._open_or_create_private_directory(root_fd, _TRANSFER_DIRECTORY)
            os.mkdir(stage_id, mode=0o700, dir_fd=transfer_fd)
            source_stage_created = True
            stage_fd = os.open(
                stage_id,
                os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=transfer_fd,
            )
            self._validate_private_directory_fd(stage_fd)
            for source in sources:
                if cancelled is not None:
                    self._check_cancelled(cancelled)
                self._copy_wheel(source, stage_fd, cancelled=cancelled)
            os.fsync(stage_fd)
            os.fsync(transfer_fd)
            os.fsync(root_fd)

            result = self._invoke_helper(
                "--transfer-wheelhouse",
                stage_id,
                request_data,
                timeout_seconds=timeout_seconds,
                cancelled=cancelled,
            )
            self._validate_helper_response(result, stage_id, "verified")
            return OfflineRuntimeXPCStageResult(
                request_id=request_id,
                stage_id=stage_id,
                bundle_fingerprint=bundle_fingerprint,
                wheels=tuple(request["wheels"]),
                request_data=request_data,
            )
        except Exception as exc:
            if request_data and source_stage_created:
                try:
                    self._invoke_helper(
                        "--discard-stage",
                        stage_id,
                        request_data,
                        timeout_seconds=60,
                    )
                except OfflineRuntimeXPCStageError as cleanup_error:
                    exc.add_note(
                        f"offline_runtime_xpc_stage_discard_failed: {cleanup_error}"
                    )
            if isinstance(exc, OfflineRuntimeXPCStageError):
                raise
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_stage_transfer_failed") from exc
        finally:
            if stage_fd >= 0:
                os.close(stage_fd)
            if transfer_fd >= 0:
                if source_stage_created:
                    self._remove_source_stage_at(transfer_fd, stage_id)
                os.close(transfer_fd)
            os.close(root_fd)

    def discard_stage(self, request_data: bytes, stage_id: str) -> None:
        if not _IDENTIFIER_RE.fullmatch(stage_id):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_identifier")
        result = self._invoke_helper(
            "--discard-stage",
            stage_id,
            request_data,
            timeout_seconds=60,
        )
        self._validate_helper_response(result, stage_id, "discarded")

    @staticmethod
    def _check_cancelled(cancelled: Callable[[], bool]) -> None:
        try:
            should_cancel = cancelled()
        except Exception as exc:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_cancellation_check_failed"
            ) from exc
        if should_cancel is True:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_cancelled")

    def _validate_helper(self) -> None:
        if (
            not self._helper_path.is_absolute()
            or not self._app_group_path.is_absolute()
            or (self._app_bundle_path is not None and not self._app_bundle_path.is_absolute())
        ):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_path")
        if not _TEAM_ID_RE.fullmatch(self._expected_team_identifier):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_team_identifier")
        if self._app_bundle_path is not None:
            expected = self._app_bundle_path / "Contents" / "MacOS" / "OfflineRuntimeClient"
            if self._helper_path != expected:
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_path_mismatch")
        try:
            metadata = os.lstat(self._helper_path)
        except OSError as exc:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_unavailable") from exc
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_uid != os.geteuid()
            or metadata.st_nlink != 1
            or (metadata.st_mode & 0o022)
            or not os.access(self._helper_path, os.X_OK)
        ):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_untrusted")

    def _open_app_group_root(self) -> int:
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            before = os.lstat(self._app_group_path)
            if not stat.S_ISDIR(before.st_mode) or before.st_uid != os.geteuid():
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_app_group_unavailable")
            if (stat.S_IMODE(before.st_mode) & 0o700) != 0o700 or (before.st_mode & 0o022):
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_app_group_permissions")
            fd = os.open(self._app_group_path, flags)
            after = os.fstat(fd)
            if (
                not stat.S_ISDIR(after.st_mode)
                or after.st_dev != before.st_dev
                or after.st_ino != before.st_ino
                or after.st_uid != os.geteuid()
                or (stat.S_IMODE(after.st_mode) & 0o700) != 0o700
                or (after.st_mode & 0o022)
            ):
                os.close(fd)
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_app_group_changed")
            return fd
        except OfflineRuntimeXPCStageError:
            raise
        except OSError as exc:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_app_group_unavailable") from exc

    @staticmethod
    def _validate_private_directory_fd(fd: int) -> None:
        metadata = os.fstat(fd)
        if (
            not stat.S_ISDIR(metadata.st_mode)
            or metadata.st_uid != os.geteuid()
            or stat.S_IMODE(metadata.st_mode) != 0o700
        ):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_stage_permissions")

    def _open_or_create_private_directory(self, parent_fd: int, name: str) -> int:
        try:
            os.mkdir(name, mode=0o700, dir_fd=parent_fd)
        except FileExistsError:
            pass
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(name, flags, dir_fd=parent_fd)
        except OSError as exc:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_transfer_root_unavailable") from exc
        try:
            self._validate_private_directory_fd(fd)
            return fd
        except Exception:
            os.close(fd)
            raise

    def _inspect_wheels(
        self,
        wheel_paths: Sequence[str | os.PathLike[str]],
        *,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[_WheelSource, ...]:
        if not wheel_paths or len(wheel_paths) > _MAX_WHEEL_COUNT:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_wheel_count")
        sources: list[_WheelSource] = []
        seen: set[str] = set()
        for raw_path in wheel_paths:
            if cancelled is not None:
                self._check_cancelled(cancelled)
            path = Path(raw_path)
            if not path.is_absolute():
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_wheel_path")
            filename = path.name
            if (
                not _WHEEL_NAME_RE.fullmatch(filename)
                or ".." in filename
                or "/" in filename
                or "\\" in filename
                or filename in seen
            ):
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_wheel_name")
            seen.add(filename)
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            try:
                fd = os.open(path, flags)
            except OSError as exc:
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheel_unavailable") from exc
            try:
                metadata = os.fstat(fd)
                if (
                    not stat.S_ISREG(metadata.st_mode)
                    or metadata.st_uid != os.geteuid()
                    or metadata.st_nlink != 1
                    or metadata.st_size <= 0
                    or metadata.st_size > _MAX_WHEEL_SIZE
                ):
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_wheel_file")
                digest = self._digest_fd(fd, metadata.st_size, cancelled=cancelled)
                sources.append(
                    _WheelSource(
                        path=path,
                        filename=filename,
                        size_bytes=metadata.st_size,
                        sha256=digest,
                        device=metadata.st_dev,
                        inode=metadata.st_ino,
                    )
                )
            finally:
                os.close(fd)
        sources.sort(key=lambda item: item.filename)
        return tuple(sources)

    @staticmethod
    def _digest_fd(
        fd: int,
        size_bytes: int,
        *,
        cancelled: Callable[[], bool] | None = None,
    ) -> str:
        digest = hashlib.sha256()
        offset = 0
        while offset < size_bytes:
            if cancelled is not None:
                DiffusersOfflineXPCStageClient._check_cancelled(cancelled)
            chunk = os.pread(fd, min(_COPY_CHUNK_BYTES, size_bytes - offset), offset)
            if not chunk:
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheel_read_failed")
            digest.update(chunk)
            offset += len(chunk)
        return digest.hexdigest()

    def _copy_wheel(
        self,
        source: _WheelSource,
        stage_fd: int,
        *,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
        source_fd = os.open(
            source.path,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
        )
        destination_fd = -1
        try:
            source_metadata = os.fstat(source_fd)
            if (
                not stat.S_ISREG(source_metadata.st_mode)
                or source_metadata.st_uid != os.geteuid()
                or source_metadata.st_nlink != 1
                or source_metadata.st_dev != source.device
                or source_metadata.st_ino != source.inode
                or source_metadata.st_size != source.size_bytes
            ):
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheel_changed")
            destination_fd = os.open(
                source.filename,
                os.O_WRONLY
                | os.O_CREAT
                | os.O_EXCL
                | getattr(os, "O_NOFOLLOW", 0),
                0o600,
                dir_fd=stage_fd,
            )
            os.fchmod(destination_fd, 0o600)
            digest = hashlib.sha256()
            offset = 0
            while offset < source.size_bytes:
                if cancelled is not None:
                    self._check_cancelled(cancelled)
                chunk = os.pread(
                    source_fd,
                    min(_COPY_CHUNK_BYTES, source.size_bytes - offset),
                    offset,
                )
                if not chunk:
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheel_read_failed")
                digest.update(chunk)
                view = memoryview(chunk)
                while view:
                    written = os.write(destination_fd, view)
                    if written <= 0:
                        raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheel_write_failed")
                    view = view[written:]
                offset += len(chunk)
            if digest.hexdigest() != source.sha256:
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheel_changed")
            os.fsync(destination_fd)
            metadata = os.fstat(destination_fd)
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_uid != os.geteuid()
                or metadata.st_nlink != 1
                or stat.S_IMODE(metadata.st_mode) != 0o600
                or metadata.st_size != source.size_bytes
            ):
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheel_copy_invalid")
        finally:
            if destination_fd >= 0:
                os.close(destination_fd)
            os.close(source_fd)

    def _invoke_helper(
        self,
        command: str,
        stage_id: str,
        request_data: bytes,
        *,
        timeout_seconds: int,
        cancelled: Callable[[], bool] | None = None,
    ) -> subprocess.CompletedProcess[bytes]:
        env = {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "HOME": os.path.expanduser("~"),
            _TEAM_ID_ENV: self._expected_team_identifier,
        }
        if self._app_bundle_path is not None:
            env[_APP_BUNDLE_ENV] = str(self._app_bundle_path)
        args = [str(self._helper_path), command, stage_id]
        try:
            process = self._process_factory(
                args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                close_fds=True,
                env=env,
                start_new_session=True,
            )
        except OSError as exc:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_launch_failed") from exc

        deadline = time.monotonic() + timeout_seconds
        input_pending = True
        while True:
            if cancelled is not None:
                try:
                    self._check_cancelled(cancelled)
                except OfflineRuntimeXPCStageError:
                    self._terminate_process_group(process)
                    raise
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self._terminate_process_group(process)
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_timeout")
            try:
                stdout, stderr = process.communicate(
                    input=request_data if input_pending else None,
                    timeout=min(0.1, remaining),
                )
                break
            except subprocess.TimeoutExpired:
                input_pending = False
                continue
            except Exception as exc:
                self._terminate_process_group(process)
                raise OfflineRuntimeXPCStageError(
                    "offline_runtime_xpc_helper_communication_failed"
                ) from exc

        if len(stdout or b"") > 1024 or len(stderr or b"") > 4096:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_output_too_large")
        return subprocess.CompletedProcess(args, process.returncode, stdout, stderr)

    @staticmethod
    def _terminate_process_group(process: subprocess.Popen[bytes]) -> None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        except OSError:
            try:
                process.terminate()
            except ProcessLookupError:
                pass
        try:
            process.communicate(timeout=1)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            except OSError:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass
            process.communicate()

    @staticmethod
    def _validate_helper_response(
        result: subprocess.CompletedProcess[bytes], stage_id: str, expected_status: str
    ) -> None:
        if result.returncode != 0:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_rejected")
        try:
            payload = json.loads(result.stdout.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_invalid_response") from exc
        if (
            not isinstance(payload, dict)
            or set(payload) != {"schema_version", "stage_id", "status"}
            or type(payload.get("schema_version")) is not int
            or payload.get("schema_version") != 1
            or payload.get("stage_id") != stage_id
            or payload.get("status") != expected_status
        ):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_invalid_response")

    @staticmethod
    def _remove_source_stage_at(transfer_fd: int, stage_id: str) -> None:
        try:
            stage_fd = os.open(
                stage_id,
                os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=transfer_fd,
            )
        except OSError:
            return

        entries_seen = 0

        def clear_directory(directory_fd: int, depth: int) -> None:
            nonlocal entries_seen
            if depth > 8:
                raise OSError("transfer cleanup depth limit")
            for name in os.listdir(directory_fd):
                if name in (".", ".."):
                    continue
                entries_seen += 1
                if entries_seen > 4096:
                    raise OSError("transfer cleanup entry limit")
                metadata = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
                if stat.S_ISDIR(metadata.st_mode):
                    child_fd = os.open(
                        name,
                        os.O_RDONLY
                        | getattr(os, "O_DIRECTORY", 0)
                        | getattr(os, "O_NOFOLLOW", 0),
                        dir_fd=directory_fd,
                    )
                    try:
                        opened = os.fstat(child_fd)
                        if (
                            opened.st_dev != metadata.st_dev
                            or opened.st_ino != metadata.st_ino
                            or opened.st_uid != os.geteuid()
                        ):
                            raise OSError("transfer cleanup directory changed")
                        clear_directory(child_fd, depth + 1)
                    finally:
                        os.close(child_fd)
                    os.rmdir(name, dir_fd=directory_fd)
                else:
                    os.unlink(name, dir_fd=directory_fd)

        try:
            metadata = os.fstat(stage_fd)
            if (
                stat.S_ISDIR(metadata.st_mode)
                and metadata.st_uid == os.geteuid()
                and stat.S_IMODE(metadata.st_mode) == 0o700
            ):
                try:
                    clear_directory(stage_fd, 0)
                    os.rmdir(stage_id, dir_fd=transfer_fd)
                except OSError:
                    pass
        finally:
            os.close(stage_fd)
