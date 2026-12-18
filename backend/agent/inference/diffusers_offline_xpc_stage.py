from __future__ import annotations

import hashlib
import json
import os
import plistlib
import re
import secrets
import shutil
import signal
import stat
import struct
import subprocess
import tempfile
import threading
import time
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_APP_GROUP_ENV = "MYAGENT_OFFLINE_RUNTIME_APP_GROUP_PATH"
_CLIENT_PATH_ENV = "MYAGENT_OFFLINE_RUNTIME_CLIENT_PATH"
_APP_BUNDLE_ENV = "MYAGENT_APP_BUNDLE_PATH"
_TEAM_ID_ENV = "MYAGENT_EXPECTED_TEAM_IDENTIFIER"
_TRANSFER_DIRECTORY = "offline-runtime-transfer"
_OUTPUT_DIRECTORY = "offline-runtime-output"
_OUTPUT_OWNER_NAME = ".owner"
_OUTPUT_MANIFEST_NAME = "manifest.json"
_MAX_OUTPUT_ENTRIES = 50_000
_MAX_OUTPUT_BYTES = 8 * 1024 * 1024 * 1024
_MAX_OUTPUT_MANIFEST_BYTES = 8 * 1024 * 1024
_MAX_OUTPUT_DEPTH = 64
_MAX_REQUEST_BYTES = 64 * 1024
_MAX_WHEEL_COUNT = 128
_MAX_WHEEL_SIZE = 2 * 1024 * 1024 * 1024
_MAX_WHEELHOUSE_BYTES = 2 * 1024 * 1024 * 1024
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
class OfflineRuntimeXPCOutputResult:
    request_id: str
    stage_id: str
    bundle_fingerprint: str
    manifest_sha256: str
    entry_count: int
    total_bytes: int
    manifest_entries: tuple[tuple[str, str, int, int, str], ...]
    runtime_path: Path


@dataclass(frozen=True)
class OfflineRuntimeXPCInstallResult:
    stage: OfflineRuntimeXPCStageResult
    runtime_output: OfflineRuntimeXPCOutputResult


@dataclass(frozen=True)
class _WheelSource:
    path: Path
    filename: str
    size_bytes: int
    sha256: str
    device: int
    inode: int


class DiffusersOfflineXPCStageClient:
    """Streams verified wheel sources and XPC Runtime Output through the signed Runner relay."""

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
        self._runner_path = self._resolve_runner_path(self._app_bundle_path)
        self._timeout_seconds = timeout_seconds
        self._process_factory = process_factory

    @staticmethod
    def _resolve_runner_path(app_bundle_path: Path | None) -> Path | None:
        if app_bundle_path is None:
            return None
        try:
            with (app_bundle_path / "Contents" / "Info.plist").open("rb") as stream:
                info = plistlib.load(stream)
        except (OSError, plistlib.InvalidFileException, ValueError) as exc:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_runner_bundle_unavailable"
            ) from exc
        executable = info.get("CFBundleExecutable") if isinstance(info, dict) else None
        if (
            not isinstance(executable, str)
            or re.fullmatch(r"[A-Za-z0-9._-]{1,128}", executable) is None
        ):
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_runner_bundle_invalid"
            )
        return app_bundle_path / "Contents" / "MacOS" / executable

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
        self, wheel_paths: Sequence[str | os.PathLike[str]], *, bundle_fingerprint: str,
        runtime_id: str = "diffusers", python_version: str = "3.14",
        request_id: str | None = None, stage_id: str | None = None,
        timeout_seconds: int = 900, cancelled: Callable[[], bool] | None = None,
    ) -> OfflineRuntimeXPCStageResult:
        if not _FINGERPRINT_RE.fullmatch(bundle_fingerprint):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_bundle_fingerprint")
        if (runtime_id, python_version) not in {
            ("diffusers", "3.14"),
            ("comfyui", "3.13"),
        }:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_runtime_interpreter_mismatch"
            )
        request_id = request_id or secrets.token_hex(16)
        stage_id = stage_id or secrets.token_hex(16)
        if not _IDENTIFIER_RE.fullmatch(request_id) or not _IDENTIFIER_RE.fullmatch(stage_id):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_identifier")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 1800:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_timeout")
        if cancelled is not None and not callable(cancelled):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_cancellation_callback")
        self._validate_helper()
        sources = self._inspect_wheels(wheel_paths, cancelled=cancelled)
        aggregate_size = sum(source.size_bytes for source in sources)
        if aggregate_size > _MAX_WHEELHOUSE_BYTES:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheelhouse_too_large")
        request = {
            "schema_version": 1, "request_id": request_id, "command": "install_wheels",
            "stage_id": stage_id, "bundle_fingerprint": bundle_fingerprint,
            "runtime_id": runtime_id, "python_version": python_version,
            "timeout_seconds": timeout_seconds,
            "wheels": [{"filename": w.filename, "size_bytes": w.size_bytes, "sha256": w.sha256} for w in sources],
        }
        request_data = json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
        if not request_data or len(request_data) > _MAX_REQUEST_BYTES:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_request_too_large")
        try:
            result = self._invoke_helper(
                "--transfer-wheelhouse", stage_id, request_data, timeout_seconds=timeout_seconds,
                cancelled=cancelled, input_chunks=self._wheel_payload_chunks(sources, cancelled=cancelled),
            )
            self._validate_helper_response(result, stage_id, "verified")
            return OfflineRuntimeXPCStageResult(
                request_id=request_id, stage_id=stage_id, bundle_fingerprint=bundle_fingerprint,
                wheels=tuple(request["wheels"]), request_data=request_data,
            )
        except Exception as exc:
            try:
                self._invoke_helper("--discard-stage", stage_id, request_data, timeout_seconds=60)
            except OfflineRuntimeXPCStageError as cleanup_error:
                exc.add_note(f"offline_runtime_xpc_stage_discard_failed: {cleanup_error}")
            if isinstance(exc, OfflineRuntimeXPCStageError):
                raise
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_stage_transfer_failed") from exc

    @staticmethod
    def _wheel_payload_chunks(sources: tuple[_WheelSource, ...], *, cancelled=None):
        for source in sources:
            fd = os.open(source.path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            try:
                before = os.fstat(fd)
                if (not stat.S_ISREG(before.st_mode) or before.st_uid != os.geteuid()
                    or before.st_nlink != 1 or before.st_dev != source.device
                    or before.st_ino != source.inode or before.st_size != source.size_bytes):
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheel_changed")
                digest = hashlib.sha256()
                offset = 0
                while offset < source.size_bytes:
                    if cancelled is not None:
                        DiffusersOfflineXPCStageClient._check_cancelled(cancelled)
                    chunk = os.pread(fd, min(256 * 1024, source.size_bytes - offset), offset)
                    if not chunk:
                        raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheel_read_failed")
                    digest.update(chunk)
                    offset += len(chunk)
                    yield chunk
                after = os.fstat(fd)
                if (before.st_dev != after.st_dev or before.st_ino != after.st_ino
                    or before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns
                    or before.st_ctime_ns != after.st_ctime_ns or digest.hexdigest() != source.sha256):
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_wheel_changed")
            finally:
                os.close(fd)


    def execute_verified_bundle(
        self,
        bundle,
        *,
        timeout_seconds: int = 900,
        cancelled: Callable[[], bool] | None = None,
    ) -> OfflineRuntimeXPCInstallResult:
        """Transfer verified wheels, run the fixed Worker sequence, and collect its venv."""
        from agent.inference.diffusers_offline_bundle_verifier import (
            VerifiedDiffusersOfflineBundle,
        )

        if (
            not isinstance(bundle, VerifiedDiffusersOfflineBundle)
            or type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= 1800
            or (cancelled is not None and not callable(cancelled))
        ):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_verified_bundle_invalid")
        archive_path = getattr(bundle, "archive_path", None)
        archive_size = getattr(bundle, "archive_size_bytes", None)
        archive_digest = getattr(bundle, "archive_sha256", None)
        fingerprint = getattr(bundle, "bundle_fingerprint", None)
        manifest = getattr(bundle, "manifest", None)
        wheels = getattr(manifest, "wheels", None)
        if (
            not isinstance(archive_path, Path)
            or not archive_path.is_absolute()
            or type(archive_size) is not int
            or archive_size <= 0
            or not isinstance(archive_digest, str)
            or not _FINGERPRINT_RE.fullmatch(archive_digest)
            or not isinstance(fingerprint, str)
            or not _FINGERPRINT_RE.fullmatch(fingerprint)
            or not isinstance(wheels, tuple)
            or not 1 <= len(wheels) <= _MAX_WHEEL_COUNT
        ):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_verified_bundle_invalid")

        with tempfile.TemporaryDirectory(prefix="myagent-diffusers-xpc-") as temporary:
            wheel_root = Path(temporary)
            os.chmod(wheel_root, 0o700)
            wheel_paths = self._extract_verified_bundle_wheels(
                archive_path,
                archive_size=archive_size,
                archive_sha256=archive_digest,
                wheels=wheels,
                destination=wheel_root,
                cancelled=cancelled,
            )
            return self.execute_install_sequence(
                wheel_paths,
                bundle_fingerprint=fingerprint,
                expected_wheels=tuple({
                    "filename": wheel.filename,
                    "size_bytes": wheel.size_bytes,
                    "sha256": wheel.sha256,
                } for wheel in wheels),
                timeout_seconds=timeout_seconds,
                cancelled=cancelled,
            )

    @classmethod
    def _extract_verified_bundle_wheels(
        cls,
        archive_path: Path,
        *,
        archive_size: int,
        archive_sha256: str,
        wheels: tuple[Any, ...],
        destination: Path,
        cancelled: Callable[[], bool] | None,
    ) -> tuple[Path, ...]:
        """Re-hash one no-follow archive descriptor and extract only declared wheels."""
        descriptor = os.open(
            archive_path,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
        )
        try:
            before = os.fstat(descriptor)
            if (
                not stat.S_ISREG(before.st_mode)
                or before.st_nlink != 1
                or before.st_size != archive_size
                or cls._digest_fd(descriptor, archive_size, cancelled=cancelled)
                != archive_sha256
            ):
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_bundle_changed")
            os.lseek(descriptor, 0, os.SEEK_SET)
            extracted: list[Path] = []
            seen: set[str] = set()
            with (
                os.fdopen(os.dup(descriptor), "rb") as archive_stream,
                zipfile.ZipFile(archive_stream, "r") as archive,
            ):
                    names = set(archive.namelist())
                    for wheel in sorted(wheels, key=lambda item: item.filename):
                        filename = getattr(wheel, "filename", None)
                        size_bytes = getattr(wheel, "size_bytes", None)
                        expected_digest = getattr(wheel, "sha256", None)
                        if (
                            not isinstance(filename, str)
                            or not _WHEEL_NAME_RE.fullmatch(filename)
                            or filename in seen
                            or type(size_bytes) is not int
                            or not 0 < size_bytes <= _MAX_WHEEL_SIZE
                            or not isinstance(expected_digest, str)
                            or not _FINGERPRINT_RE.fullmatch(expected_digest)
                            or f"wheels/{filename}" not in names
                        ):
                            raise OfflineRuntimeXPCStageError(
                                "offline_runtime_xpc_bundle_wheel_invalid"
                            )
                        seen.add(filename)
                        target = destination / filename
                        target_fd = os.open(
                            target,
                            os.O_WRONLY | os.O_CREAT | os.O_EXCL
                            | getattr(os, "O_NOFOLLOW", 0),
                            0o600,
                        )
                        digest = hashlib.sha256()
                        written = 0
                        try:
                            with archive.open(f"wheels/{filename}", "r") as source:
                                while chunk := source.read(_COPY_CHUNK_BYTES):
                                    if cancelled is not None:
                                        cls._check_cancelled(cancelled)
                                    written += len(chunk)
                                    if written > size_bytes:
                                        raise OfflineRuntimeXPCStageError(
                                            "offline_runtime_xpc_bundle_wheel_size_mismatch"
                                        )
                                    digest.update(chunk)
                                    view = memoryview(chunk)
                                    while view:
                                        count = os.write(target_fd, view)
                                        if count <= 0:
                                            raise OSError("wheel_extract_short_write")
                                        view = view[count:]
                            if written != size_bytes or digest.hexdigest() != expected_digest:
                                raise OfflineRuntimeXPCStageError(
                                    "offline_runtime_xpc_bundle_wheel_digest_mismatch"
                                )
                            os.fchmod(target_fd, 0o600)
                            os.fsync(target_fd)
                        finally:
                            os.close(target_fd)
                        extracted.append(target)
            after = os.fstat(descriptor)
            if (
                before.st_dev != after.st_dev
                or before.st_ino != after.st_ino
                or before.st_size != after.st_size
                or before.st_mtime_ns != after.st_mtime_ns
                or before.st_ctime_ns != after.st_ctime_ns
            ):
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_bundle_changed")
            directory_fd = os.open(
                destination,
                os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                | getattr(os, "O_NOFOLLOW", 0),
            )
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
            return tuple(extracted)
        finally:
            os.close(descriptor)

    def execute_install_sequence(
        self,
        wheel_paths: Sequence[str | os.PathLike[str]],
        *,
        bundle_fingerprint: str,
        runtime_id: str = "diffusers",
        python_version: str = "3.14",
        expected_wheels: Sequence[dict[str, Any]] | None = None,
        timeout_seconds: int = 900,
        cancelled: Callable[[], bool] | None = None,
    ) -> OfflineRuntimeXPCInstallResult:
        """Run fixed commands only after copied wheel bytes match reviewed digests."""
        expected_inventory = None
        if expected_wheels is not None:
            if (
                not isinstance(expected_wheels, Sequence)
                or isinstance(expected_wheels, (str, bytes))
                or not 1 <= len(expected_wheels) <= _MAX_WHEEL_COUNT
            ):
                raise OfflineRuntimeXPCStageError(
                    "offline_runtime_xpc_expected_wheel_inventory_invalid"
                )
            normalized: list[dict[str, Any]] = []
            seen: set[str] = set()
            for item in expected_wheels:
                if (
                    not isinstance(item, dict)
                    or set(item) != {"filename", "size_bytes", "sha256"}
                    or not isinstance(item.get("filename"), str)
                    or not _WHEEL_NAME_RE.fullmatch(item["filename"])
                    or item["filename"] in seen
                    or type(item.get("size_bytes")) is not int
                    or not 1 <= item["size_bytes"] <= _MAX_WHEEL_SIZE
                    or not isinstance(item.get("sha256"), str)
                    or not _FINGERPRINT_RE.fullmatch(item["sha256"])
                ):
                    raise OfflineRuntimeXPCStageError(
                        "offline_runtime_xpc_expected_wheel_inventory_invalid"
                    )
                seen.add(item["filename"])
                normalized.append({
                    "filename": item["filename"],
                    "size_bytes": item["size_bytes"],
                    "sha256": item["sha256"],
                })
            expected_inventory = tuple(normalized)

        stage = self.transfer_wheelhouse(
            wheel_paths,
            bundle_fingerprint=bundle_fingerprint,
            runtime_id=runtime_id,
            python_version=python_version,
            timeout_seconds=timeout_seconds,
            cancelled=cancelled,
        )
        if expected_inventory is not None and stage.wheels != expected_inventory:
            try:
                self.discard_stage(stage.request_data, stage.stage_id)
            except (
                OfflineRuntimeXPCStageError,
                OSError,
                subprocess.SubprocessError,
                ValueError,
            ) as cleanup_error:
                raise OfflineRuntimeXPCStageError(
                    "offline_runtime_xpc_wheel_inventory_mismatch_cleanup_failed"
                ) from cleanup_error
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_wheel_inventory_mismatch"
            )
        output: OfflineRuntimeXPCOutputResult | None = None
        try:
            install_request = json.loads(stage.request_data.decode("ascii"))
            for command in ("create_environment", "install_wheels", "validate_environment"):
                request = dict(install_request)
                request["command"] = command
                if command != "install_wheels":
                    request["wheels"] = []
                request_data = json.dumps(
                    request, sort_keys=True, separators=(",", ":"), ensure_ascii=True
                ).encode("ascii")
                self.execute_command(
                    request_data,
                    stage_id=stage.stage_id,
                    timeout_seconds=timeout_seconds,
                    cancelled=cancelled,
                )
            validate_data = self._output_request_data(stage)
            output = self.collect_runtime_output(
                validate_data,
                request_id=stage.request_id,
                stage_id=stage.stage_id,
                bundle_fingerprint=stage.bundle_fingerprint,
                timeout_seconds=timeout_seconds,
                cancelled=cancelled,
            )
            return OfflineRuntimeXPCInstallResult(stage=stage, runtime_output=output)
        except Exception as install_error:
            if output is not None:
                try:
                    self.discard_runtime_output(
                        self._output_request_data(stage), stage.stage_id
                    )
                except (
                    OfflineRuntimeXPCStageError,
                    OSError,
                    subprocess.SubprocessError,
                    ValueError,
                ) as cleanup_error:
                    install_error.add_note(
                        "offline_runtime_xpc_output_cleanup_failed: "
                        f"{cleanup_error}"
                    )
            try:
                self.discard_stage(stage.request_data, stage.stage_id)
            except (
                OfflineRuntimeXPCStageError,
                OSError,
                subprocess.SubprocessError,
                ValueError,
            ) as cleanup_error:
                install_error.add_note(
                    "offline_runtime_xpc_stage_cleanup_failed: "
                    f"{cleanup_error}"
                )
            raise

    @staticmethod
    def _output_request_data(stage: OfflineRuntimeXPCStageResult) -> bytes:
        request = json.loads(stage.request_data.decode("ascii"))
        request["command"] = "validate_environment"
        request["wheels"] = []
        return json.dumps(
            request, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("ascii")

    def execute_command(
        self,
        request_data: bytes,
        *,
        stage_id: str,
        timeout_seconds: int,
        cancelled: Callable[[], bool] | None = None,
    ) -> dict[str, Any]:
        try:
            request = json.loads(
                request_data.decode("ascii"),
                object_pairs_hook=self._unique_json_object,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError) as exc:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_command_request_invalid"
            ) from exc
        if (
            not isinstance(request, dict)
            or set(request) != {
                "schema_version", "request_id", "command", "stage_id",
                "bundle_fingerprint", "runtime_id", "python_version",
                "timeout_seconds", "wheels",
            }
            or type(request.get("schema_version")) is not int
            or request["schema_version"] != 1
            or request.get("stage_id") != stage_id
            or not _IDENTIFIER_RE.fullmatch(stage_id)
            or not isinstance(request.get("request_id"), str)
            or not _IDENTIFIER_RE.fullmatch(request["request_id"])
            or not isinstance(request.get("bundle_fingerprint"), str)
            or not _FINGERPRINT_RE.fullmatch(request["bundle_fingerprint"])
            or (request.get("runtime_id"), request.get("python_version"))
            not in {("diffusers", "3.14"), ("comfyui", "3.13")}
            or request.get("command") not in {
                "create_environment", "install_wheels", "validate_environment",
            }
            or not isinstance(request.get("wheels"), list)
            or (request["command"] == "install_wheels" and not request["wheels"])
            or (request["command"] != "install_wheels" and request["wheels"])
            or type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= 1800
            or request.get("timeout_seconds") != timeout_seconds
            or len(request_data) > _MAX_REQUEST_BYTES
        ):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_command_request_invalid")
        self._validate_helper()
        result = self._invoke_helper(
            "--execute-command", stage_id, request_data,
            timeout_seconds=timeout_seconds, cancelled=cancelled,
        )
        try:
            payload = json.loads(result.stdout.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            if result.returncode != 0:
                diagnostic = self._safe_helper_stderr_diagnostic_code(result.stderr)
                if diagnostic is not None:
                    raise OfflineRuntimeXPCStageError(diagnostic) from exc
                raise OfflineRuntimeXPCStageError(
                    "offline_runtime_xpc_worker_command_transport_failed"
                ) from exc
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_worker_response_invalid"
            ) from exc
        response_shape_valid = (
            isinstance(payload, dict)
            and set(payload) == {
                "schema_version", "request_id", "worker", "command",
                "status", "error_code", "elapsed_ms",
            }
            and type(payload.get("schema_version")) is int
            and payload["schema_version"] == 1
            and payload.get("request_id") == request["request_id"]
            and payload.get("worker") == "managed-offline-runtime-worker"
            and payload.get("command") == request["command"]
            and payload.get("status") in {"succeeded", "failed", "cancelled"}
            and (payload.get("error_code") is None or (
                isinstance(payload.get("error_code"), str)
                and re.fullmatch(r"[a-z0-9_]{1,64}", payload["error_code"])
            ))
            and type(payload.get("elapsed_ms")) is int
            and payload["elapsed_ms"] >= 0
        )
        if not response_shape_valid:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_worker_command_failed"
            )
        if result.returncode != 0 or payload["status"] != "succeeded":
            command = request["command"]
            error_code = payload.get("error_code") or "worker_command_failed"
            if payload["status"] == "cancelled":
                error_code = "worker_cancelled"
            raise OfflineRuntimeXPCStageError(
                f"offline_runtime_xpc_worker_{command}_{error_code}"
            )
        if payload.get("error_code") is not None:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_worker_command_response_invalid"
            )
        return payload

    def discard_install_result(self, result: OfflineRuntimeXPCInstallResult) -> None:
        errors: list[Exception] = []
        try:
            self.discard_runtime_output(
                self._output_request_data(result.stage), result.stage.stage_id
            )
        except (
            OfflineRuntimeXPCStageError,
            OSError,
            subprocess.SubprocessError,
            ValueError,
        ) as exc:
            errors.append(exc)
        try:
            self.discard_stage(result.stage.request_data, result.stage.stage_id)
        except (
            OfflineRuntimeXPCStageError,
            OSError,
            subprocess.SubprocessError,
            ValueError,
        ) as exc:
            errors.append(exc)
        if errors:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_install_cleanup_failed"
            ) from errors[0]

    def collect_runtime_output(
        self, request_data: bytes, *, request_id: str, stage_id: str,
        bundle_fingerprint: str, timeout_seconds: int = 900,
        cancelled: Callable[[], bool] | None = None,
    ) -> OfflineRuntimeXPCOutputResult:
        request = self._decode_validate_request(
            request_data, request_id=request_id, stage_id=stage_id,
            bundle_fingerprint=bundle_fingerprint,
        )
        if (type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 1800
            or timeout_seconds != request["timeout_seconds"]):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_timeout")
        self._validate_helper()
        output_root = Path(tempfile.gettempdir()) / f"myagent-offline-runtime-output-{request_id}"
        try:
            os.mkdir(output_root, 0o700)
        except FileExistsError as exc:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_root_exists") from exc
        try:
            os.chmod(output_root, 0o700)
            owner = {
                "schema_version": 1, "request_id": request_id,
                "stage_id": stage_id, "bundle_fingerprint": bundle_fingerprint,
            }
            owner_data = json.dumps(owner, sort_keys=True, separators=(",", ":")).encode("ascii")
            owner_fd = os.open(
                output_root / _OUTPUT_OWNER_NAME,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600,
            )
            try:
                view = memoryview(owner_data)
                while view:
                    written = os.write(owner_fd, view)
                    if written <= 0:
                        raise OSError("owner marker write failed")
                    view = view[written:]
                os.fsync(owner_fd)
            finally:
                os.close(owner_fd)
        except Exception as exc:
            try:
                shutil.rmtree(output_root)
            except OSError:
                pass
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_root_setup_failed") from exc

        try:
            with tempfile.TemporaryFile(mode="w+b") as spool:
                result = self._invoke_helper(
                    "--collect-runtime-output", stage_id, request_data,
                    timeout_seconds=timeout_seconds, cancelled=cancelled,
                    stdout_sink=spool,
                    stdout_limit=_MAX_OUTPUT_BYTES + _MAX_OUTPUT_MANIFEST_BYTES + 4,
                )
                if result.returncode != 0:
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_rejected")
                spool.seek(0)
                prefix = spool.read(4)
                if len(prefix) != 4:
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_frame_truncated")
                manifest_length = struct.unpack(">I", prefix)[0]
                if not 1 <= manifest_length <= _MAX_OUTPUT_MANIFEST_BYTES:
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_manifest_too_large")
                manifest_data = spool.read(manifest_length)
                if len(manifest_data) != manifest_length:
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_manifest_truncated")
                try:
                    raw_manifest = json.loads(
                        manifest_data.decode("utf-8"), object_pairs_hook=self._unique_json_object,
                    )
                except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError) as exc:
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_manifest_invalid") from exc
                if not isinstance(raw_manifest, dict) or not isinstance(raw_manifest.get("entries"), list):
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_manifest_invalid")
                response = {
                    "entry_count": len(raw_manifest["entries"]),
                    "total_bytes": raw_manifest.get("total_bytes"),
                }
                manifest = self._decode_output_manifest(manifest_data, request=request, response=response)
                manifest_digest = hashlib.sha256(manifest_data).hexdigest()
                manifest_path = output_root / _OUTPUT_MANIFEST_NAME
                manifest_fd = os.open(
                    manifest_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600,
                )
                try:
                    os.write(manifest_fd, manifest_data)
                    os.fsync(manifest_fd)
                finally:
                    os.close(manifest_fd)

                output_directory = output_root / _OUTPUT_DIRECTORY
                os.mkdir(output_directory, 0o700)
                stage_directory = output_directory / stage_id
                os.mkdir(stage_directory, 0o700)
                runtime_path = stage_directory / "venv"
                os.mkdir(runtime_path, 0o700)
                root_fd = os.open(
                    runtime_path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                )
                try:
                    dirs = sorted(
                        (e for e in manifest["entries"] if e["type"] == "directory"),
                        key=lambda e: (e["path"].count("/"), e["path"]),
                    )
                    files = (e for e in manifest["entries"] if e["type"] == "file")
                    for entry in dirs:
                        self._create_output_directory(root_fd, entry["path"])
                    for entry in files:
                        self._write_streamed_output_file(root_fd, entry, spool, cancelled=cancelled)
                    for entry in reversed(dirs):
                        parent_fd, name = self._open_output_parent(root_fd, entry["path"], create=False)
                        try:
                            fd = os.open(
                                name, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                                dir_fd=parent_fd,
                            )
                            try:
                                os.fchmod(fd, entry["mode"])
                                os.fsync(fd)
                            finally:
                                os.close(fd)
                        finally:
                            os.close(parent_fd)
                    os.fsync(root_fd)
                finally:
                    os.close(root_fd)
                if spool.read(1):
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_trailing_bytes")
                return OfflineRuntimeXPCOutputResult(
                    request_id=request_id, stage_id=stage_id,
                    bundle_fingerprint=bundle_fingerprint, manifest_sha256=manifest_digest,
                    entry_count=len(manifest["entries"]), total_bytes=manifest["total_bytes"],
                    manifest_entries=tuple(
                        (e["path"], e["type"], e["mode"], e["size_bytes"], e["sha256"])
                        for e in manifest["entries"]
                    ),
                    runtime_path=runtime_path,
                )
        except Exception as exc:
            self._remove_backend_output_root(output_root, request_id, stage_id, bundle_fingerprint)
            if isinstance(exc, OfflineRuntimeXPCStageError):
                raise
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_collection_failed") from exc

    @classmethod
    def _open_output_parent(cls, root_fd: int, relative_path: str, *, create: bool) -> tuple[int, str]:
        parts = relative_path.split("/")
        parent_fd = os.dup(root_fd)
        try:
            for part in parts[:-1]:
                if create:
                    try:
                        os.mkdir(part, 0o700, dir_fd=parent_fd)
                    except FileExistsError:
                        pass
                child_fd = os.open(
                    part, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                    dir_fd=parent_fd,
                )
                meta = os.fstat(child_fd)
                if not stat.S_ISDIR(meta.st_mode) or meta.st_uid != os.geteuid():
                    os.close(child_fd)
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_directory_untrusted")
                os.close(parent_fd)
                parent_fd = child_fd
            return parent_fd, parts[-1]
        except Exception:
            os.close(parent_fd)
            raise

    @classmethod
    def _create_output_directory(cls, root_fd: int, relative_path: str) -> None:
        parent_fd, name = cls._open_output_parent(root_fd, relative_path, create=True)
        try:
            try:
                os.mkdir(name, 0o700, dir_fd=parent_fd)
            except FileExistsError:
                meta = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
                if not stat.S_ISDIR(meta.st_mode):
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_entry_type_mismatch")
        finally:
            os.close(parent_fd)

    @classmethod
    def _write_streamed_output_file(cls, root_fd: int, entry: dict[str, Any], spool, *, cancelled=None) -> None:
        parent_fd, name = cls._open_output_parent(root_fd, entry["path"], create=False)
        fd = -1
        try:
            fd = os.open(
                name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                0o600, dir_fd=parent_fd,
            )
            digest = hashlib.sha256()
            remaining = entry["size_bytes"]
            while remaining:
                if cancelled is not None:
                    cls._check_cancelled(cancelled)
                chunk = spool.read(min(_COPY_CHUNK_BYTES, remaining))
                if not chunk:
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_file_truncated")
                digest.update(chunk)
                view = memoryview(chunk)
                while view:
                    written = os.write(fd, view)
                    if written <= 0:
                        raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_file_write_failed")
                    view = view[written:]
                remaining -= len(chunk)
            if digest.hexdigest() != entry["sha256"]:
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_entry_digest_mismatch")
            os.fchmod(fd, entry["mode"])
            os.fsync(fd)
            meta = os.fstat(fd)
            if (not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.geteuid()
                or meta.st_nlink != 1 or meta.st_size != entry["size_bytes"]
                or stat.S_IMODE(meta.st_mode) != entry["mode"]):
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_output_entry_untrusted")
        finally:
            if fd >= 0:
                os.close(fd)
            os.close(parent_fd)

    @staticmethod
    def _remove_backend_output_root(root: Path, request_id: str, stage_id: str, fingerprint: str) -> None:
        parent_fd = root_fd = marker_fd = -1
        try:
            before = os.lstat(root)
            if (
                not stat.S_ISDIR(before.st_mode)
                or before.st_uid != os.geteuid()
                or stat.S_IMODE(before.st_mode) != 0o700
            ):
                return
            parent_fd = os.open(
                root.parent,
                os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
            )
            root_fd = os.open(
                root.name,
                os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=parent_fd,
            )
            opened = os.fstat(root_fd)
            if (
                opened.st_dev != before.st_dev
                or opened.st_ino != before.st_ino
                or opened.st_uid != os.geteuid()
                or stat.S_IMODE(opened.st_mode) != 0o700
            ):
                return
            marker_fd = os.open(
                _OUTPUT_OWNER_NAME,
                os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
                dir_fd=root_fd,
            )
            marker_meta = os.fstat(marker_fd)
            if (
                not stat.S_ISREG(marker_meta.st_mode)
                or marker_meta.st_uid != os.geteuid()
                or marker_meta.st_nlink != 1
                or stat.S_IMODE(marker_meta.st_mode) != 0o600
                or marker_meta.st_size > 4096
            ):
                return
            owner_data = os.read(marker_fd, 4097)
            owner = json.loads(
                owner_data.decode("utf-8"),
                object_pairs_hook=DiffusersOfflineXPCStageClient._unique_json_object,
            )
            if owner != {
                "schema_version": 1,
                "request_id": request_id,
                "stage_id": stage_id,
                "bundle_fingerprint": fingerprint,
            }:
                return

            seen = 0

            def clear(directory_fd: int, depth: int) -> None:
                nonlocal seen
                if depth > _MAX_OUTPUT_DEPTH + 4:
                    raise OSError("backend_output_cleanup_depth_limit")
                for name in os.listdir(directory_fd):
                    seen += 1
                    if seen > _MAX_OUTPUT_ENTRIES + 4:
                        raise OSError("backend_output_cleanup_entry_limit")
                    metadata = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
                    if stat.S_ISDIR(metadata.st_mode):
                        child_fd = os.open(
                            name,
                            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                            dir_fd=directory_fd,
                        )
                        try:
                            child_meta = os.fstat(child_fd)
                            if (
                                child_meta.st_dev != metadata.st_dev
                                or child_meta.st_ino != metadata.st_ino
                                or child_meta.st_uid != os.geteuid()
                            ):
                                raise OSError("backend_output_cleanup_directory_changed")
                            os.fchmod(child_fd, 0o700)
                            clear(child_fd, depth + 1)
                        finally:
                            os.close(child_fd)
                        os.rmdir(name, dir_fd=directory_fd)
                    else:
                        os.unlink(name, dir_fd=directory_fd)

            os.fchmod(root_fd, 0o700)
            clear(root_fd, 0)
            os.rmdir(root.name, dir_fd=parent_fd)
        except (OSError, ValueError, UnicodeDecodeError, json.JSONDecodeError):
            return
        finally:
            if marker_fd >= 0:
                os.close(marker_fd)
            if root_fd >= 0:
                os.close(root_fd)
            if parent_fd >= 0:
                os.close(parent_fd)

    def discard_runtime_output(self, request_data: bytes, stage_id: str) -> None:
        request = self._decode_validate_request(
            request_data, request_id=None, stage_id=stage_id, bundle_fingerprint=None,
        )
        root = Path(tempfile.gettempdir()) / f"myagent-offline-runtime-output-{request['request_id']}"
        self._remove_backend_output_root(
            root, request["request_id"], stage_id, request["bundle_fingerprint"],
        )

    @staticmethod
    def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate_json_key")
            result[key] = value
        return result

    @classmethod
    def _decode_validate_request(
        cls,
        request_data: bytes,
        *,
        request_id: str | None,
        stage_id: str,
        bundle_fingerprint: str | None,
    ) -> dict[str, Any]:
        try:
            payload = json.loads(
                request_data.decode("ascii"),
                object_pairs_hook=cls._unique_json_object,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError) as exc:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_output_request_invalid"
            ) from exc
        if (
            not isinstance(payload, dict)
            or set(payload) != {
                "schema_version", "request_id", "command", "stage_id",
                "bundle_fingerprint", "runtime_id", "python_version",
                "timeout_seconds", "wheels",
            }
            or type(payload.get("schema_version")) is not int
            or payload["schema_version"] != 1
            or payload.get("command") != "validate_environment"
            or payload.get("stage_id") != stage_id
            or not _IDENTIFIER_RE.fullmatch(stage_id)
            or (request_id is not None and payload.get("request_id") != request_id)
            or not isinstance(payload.get("request_id"), str)
            or not _IDENTIFIER_RE.fullmatch(payload["request_id"])
            or (
                bundle_fingerprint is not None
                and payload.get("bundle_fingerprint") != bundle_fingerprint
            )
            or not isinstance(payload.get("bundle_fingerprint"), str)
            or not _FINGERPRINT_RE.fullmatch(payload["bundle_fingerprint"])
            or (payload.get("runtime_id"), payload.get("python_version"))
            not in {("diffusers", "3.14"), ("comfyui", "3.13")}
            or type(payload.get("timeout_seconds")) is not int
            or not 1 <= payload["timeout_seconds"] <= 1800
            or payload.get("wheels") != []
            or len(request_data) > _MAX_REQUEST_BYTES
        ):
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_output_request_invalid"
            )
        return payload

    @staticmethod
    def _decode_output_helper_response(
        result: subprocess.CompletedProcess[bytes],
        *,
        request_id: str,
        stage_id: str,
    ) -> dict[str, Any]:
        if result.returncode != 0:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_rejected")
        try:
            payload = json.loads(
                result.stdout.decode("utf-8"),
                object_pairs_hook=DiffusersOfflineXPCStageClient._unique_json_object,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError) as exc:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_helper_invalid_response"
            ) from exc
        if (
            not isinstance(payload, dict)
            or set(payload) != {
                "schema_version", "request_id", "stage_id", "status",
                "manifest_sha256", "entry_count", "total_bytes",
            }
            or type(payload.get("schema_version")) is not int
            or payload["schema_version"] != 1
            or payload.get("request_id") != request_id
            or payload.get("stage_id") != stage_id
            or payload.get("status") != "collected"
            or not isinstance(payload.get("manifest_sha256"), str)
            or not _FINGERPRINT_RE.fullmatch(payload["manifest_sha256"])
            or type(payload.get("entry_count")) is not int
            or not 1 <= payload["entry_count"] <= _MAX_OUTPUT_ENTRIES
            or type(payload.get("total_bytes")) is not int
            or not 0 <= payload["total_bytes"] <= _MAX_OUTPUT_BYTES
        ):
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_helper_invalid_response"
            )
        return payload

    @classmethod
    def _decode_output_manifest(
        cls,
        manifest_data: bytes,
        *,
        request: dict[str, Any],
        response: dict[str, Any],
    ) -> dict[str, Any]:
        try:
            payload = json.loads(
                manifest_data.decode("utf-8"),
                object_pairs_hook=cls._unique_json_object,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError) as exc:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_output_manifest_invalid"
            ) from exc
        if (
            not isinstance(payload, dict)
            or set(payload) != {
                "schema_version", "request_id", "stage_id", "bundle_fingerprint",
                "entries", "total_bytes",
            }
            or type(payload.get("schema_version")) is not int
            or payload["schema_version"] != 2
            or payload.get("request_id") != request["request_id"]
            or payload.get("stage_id") != request["stage_id"]
            or payload.get("bundle_fingerprint") != request["bundle_fingerprint"]
            or type(payload.get("total_bytes")) is not int
            or payload["total_bytes"] != response["total_bytes"]
            or not isinstance(payload.get("entries"), list)
            or len(payload["entries"]) != response["entry_count"]
            or not 1 <= len(payload["entries"]) <= _MAX_OUTPUT_ENTRIES
        ):
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_output_manifest_invalid"
            )

        entry_map: dict[str, dict[str, Any]] = {}
        total_bytes = 0
        for entry in payload["entries"]:
            if (
                not isinstance(entry, dict)
                or set(entry) != {"path", "type", "mode", "size_bytes", "sha256"}
                or not isinstance(entry.get("path"), str)
                or not cls._is_safe_output_path(entry["path"])
                or entry["path"] in entry_map
                or not isinstance(entry.get("type"), str)
                or entry.get("type") not in {"directory", "file"}
                or type(entry.get("mode")) is not int
                or not 0 <= entry["mode"] <= 0o777
                or entry["mode"] & 0o7022
                or not entry["mode"] & 0o400
                or type(entry.get("size_bytes")) is not int
                or entry["size_bytes"] < 0
                or not isinstance(entry.get("sha256"), str)
            ):
                raise OfflineRuntimeXPCStageError(
                    "offline_runtime_xpc_output_manifest_invalid"
                )
            if entry["type"] == "directory":
                if (
                    entry["mode"] & 0o500 != 0o500
                    or entry["size_bytes"] != 0
                    or entry["sha256"] != ""
                ):
                    raise OfflineRuntimeXPCStageError(
                        "offline_runtime_xpc_output_manifest_invalid"
                    )
            else:
                size = entry["size_bytes"]
                digest = entry["sha256"]
                if (
                    not re.fullmatch(r"[0-9a-f]{64}", digest)
                    or size > _MAX_OUTPUT_BYTES
                    or total_bytes > _MAX_OUTPUT_BYTES - size
                ):
                    raise OfflineRuntimeXPCStageError(
                        "offline_runtime_xpc_output_manifest_invalid"
                    )
                total_bytes += size
            entry_map[entry["path"]] = entry

        for path in entry_map:
            parent = path.rpartition("/")[0]
            if parent and (
                parent not in entry_map or entry_map[parent]["type"] != "directory"
            ):
                raise OfflineRuntimeXPCStageError(
                    "offline_runtime_xpc_output_manifest_invalid"
                )
        if total_bytes != payload["total_bytes"]:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_output_manifest_invalid"
            )
        return payload

    @staticmethod
    def _is_safe_output_path(path: str) -> bool:
        if (
            not path
            or len(path.encode("utf-8")) > 4096
            or path.startswith("/")
            or "\\" in path
            or "\x00" in path
        ):
            return False
        components = path.split("/")
        return (
            1 <= len(components) <= _MAX_OUTPUT_DEPTH
            and all(
                component not in {"", ".", ".."}
                and len(component.encode("utf-8")) <= 255
                for component in components
            )
        )

    @staticmethod
    def _open_private_directory_at(parent_fd: int, name: str) -> int:
        try:
            fd = os.open(
                name,
                os.O_RDONLY
                | getattr(os, "O_DIRECTORY", 0)
                | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=parent_fd,
            )
            metadata = os.fstat(fd)
            if (
                not stat.S_ISDIR(metadata.st_mode)
                or metadata.st_uid != os.geteuid()
                or stat.S_IMODE(metadata.st_mode) != 0o700
            ):
                os.close(fd)
                raise OfflineRuntimeXPCStageError(
                    "offline_runtime_xpc_output_directory_untrusted"
                )
            return fd
        except OfflineRuntimeXPCStageError:
            raise
        except OSError as exc:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_output_directory_unavailable"
            ) from exc

    @staticmethod
    def _read_output_regular_file(
        parent_fd: int,
        name: str,
        *,
        maximum_bytes: int,
        expected_mode: int,
    ) -> bytes:
        try:
            fd = os.open(
                name,
                os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
                dir_fd=parent_fd,
            )
        except OSError as exc:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_output_file_unavailable"
            ) from exc
        try:
            before = os.fstat(fd)
            if (
                not stat.S_ISREG(before.st_mode)
                or before.st_uid != os.geteuid()
                or before.st_nlink != 1
                or stat.S_IMODE(before.st_mode) != expected_mode
                or before.st_size < 0
                or before.st_size > maximum_bytes
            ):
                raise OfflineRuntimeXPCStageError(
                    "offline_runtime_xpc_output_file_untrusted"
                )
            chunks: list[bytes] = []
            remaining = before.st_size
            while remaining:
                chunk = os.read(fd, min(_COPY_CHUNK_BYTES, remaining))
                if not chunk:
                    raise OfflineRuntimeXPCStageError(
                        "offline_runtime_xpc_output_file_truncated"
                    )
                chunks.append(chunk)
                remaining -= len(chunk)
            after = os.fstat(fd)
            if (
                before.st_dev != after.st_dev
                or before.st_ino != after.st_ino
                or before.st_mode != after.st_mode
                or before.st_size != after.st_size
                or before.st_mtime_ns != after.st_mtime_ns
                or before.st_ctime_ns != after.st_ctime_ns
            ):
                raise OfflineRuntimeXPCStageError(
                    "offline_runtime_xpc_output_file_changed"
                )
            return b"".join(chunks)
        finally:
            os.close(fd)

    @classmethod
    def _verify_output_inventory(
        cls,
        stage_fd: int,
        manifest: dict[str, Any],
    ) -> None:
        expected_top = {_OUTPUT_OWNER_NAME, _OUTPUT_MANIFEST_NAME, "venv"}
        if set(os.listdir(stage_fd)) != expected_top:
            raise OfflineRuntimeXPCStageError(
                "offline_runtime_xpc_output_inventory_mismatch"
            )
        venv_fd = cls._open_private_directory_at(stage_fd, "venv")
        try:
            entries = {entry["path"]: entry for entry in manifest["entries"]}

            def walk(directory_fd: int, prefix: str) -> None:
                expected_names = {
                    path[len(prefix) + 1:] if prefix else path
                    for path in entries
                    if (path.rpartition("/")[0] == prefix)
                }
                actual_names = set(os.listdir(directory_fd))
                if actual_names != expected_names:
                    raise OfflineRuntimeXPCStageError(
                        "offline_runtime_xpc_output_inventory_mismatch"
                    )
                for name in sorted(actual_names):
                    path = f"{prefix}/{name}" if prefix else name
                    entry = entries[path]
                    before = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
                    mode = stat.S_IMODE(before.st_mode)
                    if before.st_uid != os.geteuid() or mode != entry["mode"]:
                        raise OfflineRuntimeXPCStageError(
                            "offline_runtime_xpc_output_entry_untrusted"
                        )
                    if entry["type"] == "directory":
                        if not stat.S_ISDIR(before.st_mode):
                            raise OfflineRuntimeXPCStageError(
                                "offline_runtime_xpc_output_entry_type_mismatch"
                            )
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
                                opened.st_dev != before.st_dev
                                or opened.st_ino != before.st_ino
                                or opened.st_mode != before.st_mode
                            ):
                                raise OfflineRuntimeXPCStageError(
                                    "offline_runtime_xpc_output_entry_changed"
                                )
                            walk(child_fd, path)
                            after = os.fstat(child_fd)
                            if (
                                opened.st_dev != after.st_dev
                                or opened.st_ino != after.st_ino
                                or opened.st_mtime_ns != after.st_mtime_ns
                                or opened.st_ctime_ns != after.st_ctime_ns
                            ):
                                raise OfflineRuntimeXPCStageError(
                                    "offline_runtime_xpc_output_entry_changed"
                                )
                        finally:
                            os.close(child_fd)
                    else:
                        if (
                            not stat.S_ISREG(before.st_mode)
                            or before.st_nlink != 1
                            or before.st_size != entry["size_bytes"]
                        ):
                            raise OfflineRuntimeXPCStageError(
                                "offline_runtime_xpc_output_entry_type_mismatch"
                            )
                        fd = os.open(
                            name,
                            os.O_RDONLY
                            | getattr(os, "O_NOFOLLOW", 0)
                            | getattr(os, "O_NONBLOCK", 0),
                            dir_fd=directory_fd,
                        )
                        try:
                            opened = os.fstat(fd)
                            if (
                                opened.st_dev != before.st_dev
                                or opened.st_ino != before.st_ino
                                or opened.st_mode != before.st_mode
                                or opened.st_nlink != 1
                                or opened.st_size != entry["size_bytes"]
                            ):
                                raise OfflineRuntimeXPCStageError(
                                    "offline_runtime_xpc_output_entry_changed"
                                )
                            digest = hashlib.sha256()
                            offset = 0
                            while offset < entry["size_bytes"]:
                                chunk = os.pread(
                                    fd,
                                    min(_COPY_CHUNK_BYTES, entry["size_bytes"] - offset),
                                    offset,
                                )
                                if not chunk:
                                    raise OfflineRuntimeXPCStageError(
                                        "offline_runtime_xpc_output_entry_truncated"
                                    )
                                digest.update(chunk)
                                offset += len(chunk)
                            after = os.fstat(fd)
                            if (
                                opened.st_dev != after.st_dev
                                or opened.st_ino != after.st_ino
                                or opened.st_mode != after.st_mode
                                or opened.st_nlink != after.st_nlink
                                or opened.st_size != after.st_size
                                or opened.st_mtime_ns != after.st_mtime_ns
                                or opened.st_ctime_ns != after.st_ctime_ns
                                or digest.hexdigest() != entry["sha256"]
                            ):
                                raise OfflineRuntimeXPCStageError(
                                    "offline_runtime_xpc_output_entry_digest_mismatch"
                                )
                        finally:
                            os.close(fd)

            walk(venv_fd, "")
        finally:
            os.close(venv_fd)

    @classmethod
    def _remove_output_stage_for_request(
        cls,
        transfer_fd: int,
        stage_id: str,
        request_data: bytes,
    ) -> None:
        try:
            stage_fd = cls._open_private_directory_at(transfer_fd, stage_id)
        except OfflineRuntimeXPCStageError:
            return
        try:
            owner_data = cls._read_output_regular_file(
                stage_fd,
                _OUTPUT_OWNER_NAME,
                maximum_bytes=4096,
                expected_mode=0o600,
            )
            request = cls._decode_validate_request(
                request_data,
                request_id=None,
                stage_id=stage_id,
                bundle_fingerprint=None,
            )
            owner = json.loads(
                owner_data.decode("utf-8"),
                object_pairs_hook=cls._unique_json_object,
            )
            if (
                not isinstance(owner, dict)
                or set(owner) != {
                    "schema_version", "request_id", "stage_id", "bundle_fingerprint",
                }
                or type(owner.get("schema_version")) is not int
                or owner["schema_version"] != 1
                or owner.get("request_id") != request["request_id"]
                or owner.get("stage_id") != stage_id
                or owner.get("bundle_fingerprint") != request["bundle_fingerprint"]
            ):
                return

            seen = 0

            def clear(directory_fd: int, depth: int) -> None:
                nonlocal seen
                if depth > _MAX_OUTPUT_DEPTH:
                    raise OSError("output_cleanup_depth_exceeded")
                for name in os.listdir(directory_fd):
                    seen += 1
                    if seen > _MAX_OUTPUT_ENTRIES + 2:
                        raise OSError("output_cleanup_capacity_exceeded")
                    metadata = os.stat(
                        name,
                        dir_fd=directory_fd,
                        follow_symlinks=False,
                    )
                    if metadata.st_uid != os.geteuid():
                        raise OSError("output_cleanup_owner_mismatch")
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
                            ):
                                raise OSError("output_cleanup_directory_changed")
                            clear(child_fd, depth + 1)
                        finally:
                            os.close(child_fd)
                        os.rmdir(name, dir_fd=directory_fd)
                    elif stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1:
                        os.unlink(name, dir_fd=directory_fd)
                    else:
                        raise OSError("output_cleanup_special_entry_rejected")

            clear(stage_fd, 0)
        except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
            return
        finally:
            os.close(stage_fd)
        try:
            os.rmdir(stage_id, dir_fd=transfer_fd)
            os.fsync(transfer_fd)
        except OSError:
            return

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
            or self._app_bundle_path is None
            or not self._app_bundle_path.is_absolute()
            or self._runner_path is None
            or not self._runner_path.is_absolute()
        ):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_path")
        if not _TEAM_ID_RE.fullmatch(self._expected_team_identifier):
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_invalid_team_identifier")
        if self._app_bundle_path is not None:
            expected = self._app_bundle_path / "Contents" / "MacOS" / "OfflineRuntimeClient"
            if self._helper_path != expected:
                raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_path_mismatch")
        for path, unavailable_code, untrusted_code in (
            (self._helper_path, "offline_runtime_xpc_helper_unavailable",
             "offline_runtime_xpc_helper_untrusted"),
            (self._runner_path, "offline_runtime_xpc_runner_unavailable",
             "offline_runtime_xpc_runner_untrusted"),
        ):
            try:
                metadata = os.lstat(path)
            except OSError as exc:
                raise OfflineRuntimeXPCStageError(unavailable_code) from exc
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_uid != os.geteuid()
                or metadata.st_nlink != 1
                or (metadata.st_mode & 0o022)
                or not os.access(path, os.X_OK)
            ):
                raise OfflineRuntimeXPCStageError(untrusted_code)

    def execution_diagnostic_code(self) -> str:
        """Return one bounded readiness code from the signed XPC capability probe."""
        try:
            self._validate_helper()
            env = {
                "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
                "HOME": os.path.expanduser("~"),
                _TEAM_ID_ENV: self._expected_team_identifier,
                _APP_GROUP_ENV: str(self._app_group_path),
            }
            if self._app_bundle_path is not None:
                env[_APP_BUNDLE_ENV] = str(self._app_bundle_path)
            process = self._process_factory(
                [str(self._runner_path), "--offline-runtime-capabilities"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                close_fds=True,
                env=env,
                start_new_session=True,
            )
            try:
                stdout, stderr = process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                self._terminate_process_group(process)
                return "worker_capability_probe_timeout"
            if (
                not isinstance(stdout, bytes)
                or len(stdout) > 4 * 1024
                or not isinstance(stderr, bytes)
                or len(stderr) > 4 * 1024
            ):
                return "worker_capability_response_invalid"
            if process.returncode != 0:
                try:
                    helper_reason = stderr.decode("utf-8").strip()
                except UnicodeDecodeError:
                    helper_reason = ""
                runner_failure = re.fullmatch(
                    r"xpc_capability_probe_failed:([a-z][a-z0-9_]{0,95})",
                    helper_reason,
                )
                if runner_failure is not None:
                    return f"xpc_capability_probe_{runner_failure.group(1)}"
                if re.fullmatch(
                    r"xpc_capability_probe_[a-z][a-z0-9_]{0,95}",
                    helper_reason,
                ):
                    return helper_reason
                return "worker_capability_helper_failed"
            try:
                capability_output = stdout.decode("utf-8")
            except UnicodeDecodeError:
                return "worker_capability_response_invalid"
            # Flutter Debug builds may emit the VM-service banner before the
            # Runner's machine-readable capability JSON. Accept only this exact,
            # bounded localhost diagnostic line; reject all other stdout noise.
            lines = capability_output.splitlines()
            if lines and re.fullmatch(
                r"flutter: The Dart VM service is listening on "
                r"http://127\.0\.0\.1:[0-9]{1,5}/[A-Za-z0-9_=-]+/",
                lines[0],
            ):
                lines = lines[1:]
            if len(lines) != 1 or not lines[0]:
                return "worker_capability_response_invalid"
            payload = json.loads(
                lines[0],
                object_pairs_hook=self._unique_json_object,
            )
            if (
                not isinstance(payload, dict)
                or set(payload) != {
                    "schema_version", "staging_available", "worker_ready",
                    "execution_enabled", "status", "diagnostics",
                }
                or type(payload.get("schema_version")) is not int
                or payload["schema_version"] != 1
                or type(payload.get("staging_available")) is not bool
                or type(payload.get("worker_ready")) is not bool
                or type(payload.get("execution_enabled")) is not bool
                or not isinstance(payload.get("status"), str)
            ):
                return "worker_capability_response_invalid"
            diagnostics = payload.get("diagnostics")
            expected = {
                "failure_code", "process_launch_succeeded", "process_timed_out",
                "process_exit_status", "worker_response_received",
                "worker_response_valid", "entitlement_probe_available",
                "sandbox_enabled", "sandbox_inherited", "network_client_enabled",
                "managed_python_bundle_valid", "managed_python_probe_status",
            }
            if not isinstance(diagnostics, dict) or set(diagnostics) != expected:
                return "worker_capability_diagnostics_invalid"
            failure_code = diagnostics.get("failure_code")
            if (
                not isinstance(failure_code, str)
                or re.fullmatch(r"[a-z][a-z0-9_]{0,63}", failure_code) is None
            ):
                return "worker_capability_diagnostics_invalid"
            if failure_code != "none":
                return failure_code
            status_code = {
                "worker_signature_invalid": "worker_signature_invalid",
                "worker_runtime_probe_failed": "worker_runtime_probe_failed",
                "worker_verified_execution_disabled": "worker_execution_disabled",
            }.get(payload["status"])
            if status_code is not None:
                return status_code
            checks = (
                (payload["staging_available"], "worker_staging_unavailable"),
                (payload["worker_ready"], "worker_not_ready"),
                (diagnostics.get("process_launch_succeeded") is True, "worker_process_launch_failed"),
                (diagnostics.get("process_timed_out") is False, "worker_process_timed_out"),
                (diagnostics.get("process_exit_status") == 0, "worker_process_failed"),
                (diagnostics.get("worker_response_received") is True, "worker_response_missing"),
                (diagnostics.get("worker_response_valid") is True, "worker_response_invalid"),
                (diagnostics.get("entitlement_probe_available") is True, "worker_entitlement_probe_unavailable"),
                (diagnostics.get("sandbox_enabled") is True, "worker_sandbox_disabled"),
                (diagnostics.get("sandbox_inherited") is True, "worker_sandbox_inheritance_missing"),
                (diagnostics.get("network_client_enabled") is False, "worker_network_entitlement_enabled"),
                (diagnostics.get("managed_python_bundle_valid") is True, "managed_python_bundle_invalid"),
                (diagnostics.get("managed_python_probe_status") == "ready", "managed_python_not_ready"),
                (payload["execution_enabled"] is True, "worker_execution_disabled"),
                (payload["status"] == "worker_verified_debug_execution_enabled", "worker_execution_disabled"),
            )
            for passed, code in checks:
                if not passed:
                    return code
            return "none"
        except OfflineRuntimeXPCStageError as exc:
            code = str(exc)
            return code if re.fullmatch(r"offline_runtime_xpc_[a-z0-9_]{1,72}", code) else "worker_helper_unavailable"
        except subprocess.SubprocessError:
            return "worker_capability_helper_failed"
        except OSError:
            return "worker_capability_helper_unavailable"
        except (RuntimeError, TypeError, ValueError, UnicodeDecodeError):
            return "worker_capability_response_invalid"

    def execution_available(self) -> bool:
        """Return true only when the signed, sandbox-inherited XPC peer enables Debug execution."""
        return self.execution_diagnostic_code() == "none"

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
        self, command: str, stage_id: str, request_data: bytes, *,
        timeout_seconds: int, cancelled: Callable[[], bool] | None = None,
        input_chunks=None, stdout_sink=None, stdout_limit: int = 1024,
    ) -> subprocess.CompletedProcess[bytes]:
        if not request_data or len(request_data) > _MAX_REQUEST_BYTES:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_request_too_large")
        env = {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": os.path.expanduser("~"),
            _TEAM_ID_ENV: self._expected_team_identifier, _APP_GROUP_ENV: str(self._app_group_path),
        }
        if self._app_bundle_path is not None:
            env[_APP_BUNDLE_ENV] = str(self._app_bundle_path)
        args = [str(self._runner_path), "--offline-runtime-helper", command, stage_id]
        try:
            process = self._process_factory(
                args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                close_fds=True, env=env, start_new_session=True,
            )
        except OSError as exc:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_launch_failed") from exc

        frame = struct.pack(">I", len(request_data)) + request_data
        writer_errors: list[Exception] = []
        reader_errors: list[Exception] = []
        stdout_parts: list[bytes] = []
        stdout_size = 0
        stdout_overflow = False
        stderr_size = 0
        stderr_capture = bytearray()

        def write_input() -> None:
            try:
                process.stdin.write(frame)
                process.stdin.flush()
                if input_chunks is not None:
                    for chunk in input_chunks:
                        if not isinstance(chunk, bytes) or not chunk:
                            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_stream_chunk_invalid")
                        process.stdin.write(chunk)
                process.stdin.flush()
            except (OSError, OfflineRuntimeXPCStageError) as exc:
                writer_errors.append(exc)
            finally:
                try:
                    process.stdin.close()
                except OSError:
                    pass

        def read_stdout() -> None:
            nonlocal stdout_size, stdout_overflow
            try:
                while True:
                    chunk = process.stdout.read(64 * 1024)
                    if not chunk:
                        break
                    stdout_size += len(chunk)
                    if stdout_size > stdout_limit:
                        stdout_overflow = True
                        continue
                    if stdout_sink is not None:
                        stdout_sink.write(chunk)
                    else:
                        stdout_parts.append(chunk)
            except OSError as exc:
                reader_errors.append(exc)
            finally:
                process.stdout.close()

        def read_stderr() -> None:
            nonlocal stderr_size
            try:
                while True:
                    chunk = process.stderr.read(4096)
                    if not chunk:
                        break
                    stderr_size += len(chunk)
                    if len(stderr_capture) < 4096:
                        stderr_capture.extend(chunk[:4096 - len(stderr_capture)])
            except OSError as exc:
                reader_errors.append(exc)
            finally:
                process.stderr.close()

        threads = [
            threading.Thread(target=write_input, daemon=True),
            threading.Thread(target=read_stdout, daemon=True),
            threading.Thread(target=read_stderr, daemon=True),
        ]
        for thread in threads:
            thread.start()
        deadline = time.monotonic() + timeout_seconds
        try:
            while process.poll() is None:
                if cancelled is not None:
                    self._check_cancelled(cancelled)
                if time.monotonic() >= deadline:
                    raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_timeout")
                if reader_errors:
                    raise reader_errors[0]
                time.sleep(0.025)
        except Exception:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except (ProcessLookupError, OSError):
                pass
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except (ProcessLookupError, OSError):
                    pass
                process.wait()
            for thread in threads:
                thread.join(timeout=2)
            raise
        for thread in threads:
            thread.join(timeout=2)
        if any(thread.is_alive() for thread in threads):
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(process.pid, sig)
                except (ProcessLookupError, OSError):
                    pass
            for stream in (process.stdin, process.stdout, process.stderr):
                try:
                    stream.close()
                except OSError:
                    pass
            for thread in threads:
                thread.join(timeout=1)
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_stream_stalled")
        if stderr_size > 4096:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_stderr_too_large")
        if stdout_overflow:
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_output_too_large")
        if reader_errors:
            error = reader_errors[0]
            if isinstance(error, OfflineRuntimeXPCStageError):
                raise error
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_stream_read_failed") from error
        if writer_errors:
            error = writer_errors[0]
            if isinstance(error, OfflineRuntimeXPCStageError):
                raise error
            diagnostic = self._safe_helper_stderr_diagnostic_code(bytes(stderr_capture))
            if diagnostic is not None:
                raise OfflineRuntimeXPCStageError(diagnostic) from error
            raise OfflineRuntimeXPCStageError("offline_runtime_xpc_helper_stream_write_failed") from error
        if stdout_sink is not None:
            stdout_sink.flush()
        return subprocess.CompletedProcess(args, process.returncode, b"".join(stdout_parts), bytes(stderr_capture))

    @staticmethod
    def _safe_helper_stderr_diagnostic_code(stderr: bytes) -> str | None:
        """Return only a fixed, non-sensitive diagnostic token emitted by Runner/Helper."""
        if not isinstance(stderr, bytes) or len(stderr) > 4096:
            return None
        for raw_line in stderr.decode("ascii", errors="ignore").splitlines():
            line = raw_line.strip()
            if re.fullmatch(r"offline_runtime_runner_[a-z0-9_]{1,80}", line):
                return "offline_runtime_xpc_" + line.removeprefix("offline_runtime_runner_")
            if re.fullmatch(r"xpc_execute_[a-z0-9_]{1,80}", line):
                return (
                    "offline_runtime_xpc_worker_execute_"
                    + line.removeprefix("xpc_execute_")
                )
            if line == "xpc_stage_transfer_failed":
                return "offline_runtime_xpc_worker_stage_transfer_failed"
        return None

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

        def invalid(reason: str) -> OfflineRuntimeXPCStageError:
            # Fixed, non-sensitive diagnostic suffix: step (verified/discarded) + reason.
            return OfflineRuntimeXPCStageError(
                f"offline_runtime_xpc_helper_invalid_response_{expected_status}_{reason}"
            )

        try:
            payload = json.loads(result.stdout.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raw = result.stdout
            if not raw.strip():
                raise invalid("empty") from exc
            kind = (
                "utf8" if isinstance(exc, UnicodeDecodeError)
                else "extra" if exc.msg.startswith("Extra data") else "expecting"
            )
            # Only the byte length and first byte (hex) are exposed, never content.
            raise invalid(f"json_{kind}_len{len(raw)}_b{raw[0]:02x}") from exc
        if not isinstance(payload, dict) or set(payload) != {"schema_version", "stage_id", "status"}:
            raise invalid("shape")
        if type(payload.get("schema_version")) is not int or payload.get("schema_version") != 1:
            raise invalid("schema")
        if payload.get("stage_id") != stage_id:
            raise invalid("stage")
        if payload.get("status") != expected_status:
            raise invalid("status")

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
