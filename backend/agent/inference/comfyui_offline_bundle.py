"""Signed, source-local ComfyUI Runtime v2 bundle verification and download."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_MAX_ARCHIVE_BYTES = 12 * 1024**3
_MAX_MANIFEST_BYTES = 2 * 1024 * 1024
_MAX_ENVELOPE_BYTES = 64 * 1024
_MAX_PACKAGES = 128
_CHUNK_BYTES = 1024 * 1024
_MANIFEST_MEMBER = "manifest.json"
_ENVELOPE_MEMBER = "manifest-envelope.json"
_ARTIFACT_PREFIX = "artifacts/"


class ComfyUIOfflineBundleError(ValueError):
    """A selected ComfyUI bundle violates its signed offline contract."""


@dataclass(frozen=True, slots=True)
class VerifiedComfyUIOfflineBundle:
    archive_path: Path
    archive_sha256: str
    archive_size_bytes: int
    bundle_fingerprint: str
    trusted_manifest: Any
    candidate: Any
    artifact_members: tuple[tuple[str, str, int], ...]


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ComfyUIOfflineBundleError("comfyui_offline_bundle_duplicate_json_key")
        result[key] = value
    return result


def _strict_json(data: bytes, *, maximum_bytes: int, code: str) -> Any:
    if not data or len(data) > maximum_bytes:
        raise ComfyUIOfflineBundleError(code)
    try:
        return json.loads(
            data.decode("utf-8", errors="strict"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                ComfyUIOfflineBundleError(code)
            ),
        )
    except ComfyUIOfflineBundleError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, RecursionError) as exc:
        raise ComfyUIOfflineBundleError(code) from exc


def _archive_digest(path: Path, expected_digest: str | None) -> tuple[int, str]:
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ComfyUIOfflineBundleError("comfyui_offline_bundle_archive_unavailable") from exc
    try:
        before = os.fstat(descriptor)
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_nlink != 1
            or not 1 <= before.st_size <= _MAX_ARCHIVE_BYTES
        ):
            raise ComfyUIOfflineBundleError("comfyui_offline_bundle_archive_invalid")
        digest = hashlib.sha256()
        offset = 0
        while offset < before.st_size:
            chunk = os.pread(
                descriptor,
                min(_CHUNK_BYTES, before.st_size - offset),
                offset,
            )
            if not chunk:
                raise ComfyUIOfflineBundleError(
                    "comfyui_offline_bundle_archive_read_failed"
                )
            digest.update(chunk)
            offset += len(chunk)
        after = os.fstat(descriptor)
        actual = digest.hexdigest()
        if (
            before.st_dev != after.st_dev
            or before.st_ino != after.st_ino
            or before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns
            or before.st_ctime_ns != after.st_ctime_ns
            or (expected_digest is not None and actual != expected_digest)
        ):
            raise ComfyUIOfflineBundleError(
                "comfyui_offline_bundle_archive_changed"
            )
        return before.st_size, actual
    except OSError as exc:
        raise ComfyUIOfflineBundleError(
            "comfyui_offline_bundle_archive_read_failed"
        ) from exc
    finally:
        os.close(descriptor)


def _safe_zip_members(archive: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    members: dict[str, zipfile.ZipInfo] = {}
    total_size = 0
    try:
        infos = archive.infolist()
    except (OSError, zipfile.BadZipFile) as exc:
        raise ComfyUIOfflineBundleError("comfyui_offline_bundle_zip_invalid") from exc
    if not 2 <= len(infos) <= _MAX_PACKAGES + 2:
        raise ComfyUIOfflineBundleError("comfyui_offline_bundle_member_count_invalid")
    for info in infos:
        name = info.filename
        parts = name.split("/")
        mode = (info.external_attr >> 16) & 0xFFFF
        if (
            not name
            or name.startswith("/")
            or "\\" in name
            or any(part in {"", ".", ".."} for part in parts)
            or name.endswith("/")
            or info.is_dir()
            or (info.flag_bits & 0x1)
            or info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
            or (stat.S_IFMT(mode) not in {0, stat.S_IFREG})
            or name in members
            or info.file_size < 0
            or info.file_size > _MAX_ARCHIVE_BYTES
        ):
            raise ComfyUIOfflineBundleError("comfyui_offline_bundle_member_invalid")
        members[name] = info
        total_size += info.file_size
        if total_size > _MAX_ARCHIVE_BYTES:
            raise ComfyUIOfflineBundleError(
                "comfyui_offline_bundle_expanded_size_exceeded"
            )
    if _MANIFEST_MEMBER not in members or _ENVELOPE_MEMBER not in members:
        raise ComfyUIOfflineBundleError("comfyui_offline_bundle_metadata_missing")
    if members[_MANIFEST_MEMBER].file_size > _MAX_MANIFEST_BYTES:
        raise ComfyUIOfflineBundleError("comfyui_offline_bundle_manifest_too_large")
    if members[_ENVELOPE_MEMBER].file_size > _MAX_ENVELOPE_BYTES:
        raise ComfyUIOfflineBundleError("comfyui_offline_bundle_envelope_too_large")
    return members


def _read_member(
    archive: zipfile.ZipFile,
    info: zipfile.ZipInfo,
    *,
    maximum_bytes: int,
    code: str,
) -> bytes:
    try:
        with archive.open(info, "r") as stream:
            data = stream.read(maximum_bytes + 1)
    except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
        raise ComfyUIOfflineBundleError(code) from exc
    if len(data) != info.file_size or len(data) > maximum_bytes:
        raise ComfyUIOfflineBundleError(code)
    return data


def verify_comfyui_offline_bundle(
    archive_path: str | os.PathLike[str],
    *,
    expected_archive_sha256: str | None,
    loader,
    target: tuple[str, str, str, str],
    app_version: str,
    capabilities: tuple[str, ...],
    candidate_installable: Callable[[Any], bool],
) -> VerifiedComfyUIOfflineBundle:
    """Verify signatures, exact closure inventory, and bytes without extraction."""
    path = Path(archive_path)
    if (
        not path.is_absolute()
        or path.is_symlink()
        or (expected_archive_sha256 is not None
            and not _DIGEST.fullmatch(expected_archive_sha256))
        or target != ("darwin", "arm64", "metal", "macos-arm64")
        or not isinstance(app_version, str)
        or not app_version
        or not isinstance(capabilities, tuple)
        or not callable(candidate_installable)
    ):
        raise ComfyUIOfflineBundleError("comfyui_offline_bundle_request_invalid")
    archive_size, archive_sha256 = _archive_digest(path, expected_archive_sha256)
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(descriptor, "rb") as source, zipfile.ZipFile(source) as archive:
            members = _safe_zip_members(archive)
            manifest_payload = _strict_json(
                _read_member(
                    archive,
                    members[_MANIFEST_MEMBER],
                    maximum_bytes=_MAX_MANIFEST_BYTES,
                    code="comfyui_offline_bundle_manifest_invalid",
                ),
                maximum_bytes=_MAX_MANIFEST_BYTES,
                code="comfyui_offline_bundle_manifest_invalid",
            )
            envelope = _strict_json(
                _read_member(
                    archive,
                    members[_ENVELOPE_MEMBER],
                    maximum_bytes=_MAX_ENVELOPE_BYTES,
                    code="comfyui_offline_bundle_envelope_invalid",
                ),
                maximum_bytes=_MAX_ENVELOPE_BYTES,
                code="comfyui_offline_bundle_envelope_invalid",
            )
            if not isinstance(manifest_payload, dict) or not isinstance(envelope, dict):
                raise ComfyUIOfflineBundleError(
                    "comfyui_offline_bundle_metadata_invalid"
                )
            trusted_manifest = loader.load_and_verify(
                json.dumps(
                    manifest_payload,
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=True,
                ).encode("ascii"),
                envelope,
            )
            from agent.inference.runtime_catalog import TrustedRuntimeCatalogResolver

            resolution = TrustedRuntimeCatalogResolver().resolve(
                trusted_manifest,
                target=target,
                app_version=app_version,
                capabilities=capabilities,
            )
            candidates = [
                candidate
                for candidate in resolution.candidates
                if candidate.runtime_id == "comfyui"
                and candidate.target == target
                and candidate.package.python_environment is not None
                and candidate.package.python_environment.implementation == "cpython"
                and candidate.package.python_environment.version == "3.13"
                and candidate_installable(candidate)
            ]
            if len(candidates) != 1:
                raise ComfyUIOfflineBundleError(
                    "comfyui_offline_bundle_candidate_unavailable"
                )
            candidate = candidates[0]
            packages = candidate.dependency_closure
            if not 1 <= len(packages) <= _MAX_PACKAGES:
                raise ComfyUIOfflineBundleError(
                    "comfyui_offline_bundle_closure_invalid"
                )
            expected_members: dict[str, tuple[str, int]] = {}
            for package in packages:
                digest = package.archive.sha256
                size = package.archive.size_bytes
                if (
                    not isinstance(digest, str)
                    or not _DIGEST.fullmatch(digest)
                    or type(size) is not int
                    or not 1 <= size <= _MAX_ARCHIVE_BYTES
                ):
                    raise ComfyUIOfflineBundleError(
                        "comfyui_offline_bundle_artifact_identity_invalid"
                    )
                member_name = f"{_ARTIFACT_PREFIX}{digest}.archive"
                if member_name in expected_members and expected_members[member_name] != (
                    digest,
                    size,
                ):
                    raise ComfyUIOfflineBundleError(
                        "comfyui_offline_bundle_closure_invalid"
                    )
                expected_members[member_name] = (digest, size)
            if set(members) != {
                _MANIFEST_MEMBER,
                _ENVELOPE_MEMBER,
                *expected_members,
            }:
                raise ComfyUIOfflineBundleError(
                    "comfyui_offline_bundle_inventory_mismatch"
                )

            artifact_members: list[tuple[str, str, int]] = []
            for name, (digest, size) in sorted(expected_members.items()):
                info = members[name]
                if info.file_size != size:
                    raise ComfyUIOfflineBundleError(
                        "comfyui_offline_bundle_artifact_size_mismatch"
                    )
                actual = hashlib.sha256()
                received = 0
                with archive.open(info, "r") as artifact:
                    while chunk := artifact.read(_CHUNK_BYTES):
                        received += len(chunk)
                        if received > size:
                            raise ComfyUIOfflineBundleError(
                                "comfyui_offline_bundle_artifact_size_mismatch"
                            )
                        actual.update(chunk)
                if received != size or actual.hexdigest() != digest:
                    raise ComfyUIOfflineBundleError(
                        "comfyui_offline_bundle_artifact_digest_mismatch"
                    )
                artifact_members.append((digest, name, size))
    except ComfyUIOfflineBundleError:
        raise
    except (OSError, RuntimeError, zipfile.BadZipFile, ValueError, TypeError) as exc:
        raise ComfyUIOfflineBundleError(
            "comfyui_offline_bundle_verification_failed"
        ) from exc

    fingerprint = hashlib.sha256(
        (
            "myagent.comfyui-bundled-runtime-installation.v1\0"
            f"{candidate.candidate_fingerprint}\0{archive_sha256}"
        ).encode("ascii")
    ).hexdigest()
    return VerifiedComfyUIOfflineBundle(
        archive_path=path,
        archive_sha256=archive_sha256,
        archive_size_bytes=archive_size,
        bundle_fingerprint=fingerprint,
        trusted_manifest=trusted_manifest,
        candidate=candidate,
        artifact_members=tuple(artifact_members),
    )


class ComfyUIOfflineBundleDownloader:
    """Materialize only signed-manifest artifacts embedded in a verified bundle."""

    def __init__(self, bundle: VerifiedComfyUIOfflineBundle) -> None:
        if not isinstance(bundle, VerifiedComfyUIOfflineBundle):
            raise ComfyUIOfflineBundleError("comfyui_offline_verified_bundle_required")
        self._bundle = bundle
        self._members = {
            digest: (name, size)
            for digest, name, size in bundle.artifact_members
        }

    def download(
        self,
        package,
        destination: str | os.PathLike[str],
        *,
        checkpoint: Callable[[], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> Path:
        if not callable(checkpoint) and checkpoint is not None:
            raise ComfyUIOfflineBundleError("comfyui_offline_checkpoint_invalid")
        if not callable(cancelled) and cancelled is not None:
            raise ComfyUIOfflineBundleError("comfyui_offline_cancellation_invalid")
        member = self._members.get(package.archive.sha256)
        if member is None or member[1] != package.archive.size_bytes:
            raise ComfyUIOfflineBundleError(
                "comfyui_offline_bundle_artifact_not_declared"
            )
        path = self._bundle.archive_path
        archive_size, archive_digest = _archive_digest(
            path,
            self._bundle.archive_sha256,
        )
        if archive_size != self._bundle.archive_size_bytes:
            raise ComfyUIOfflineBundleError("comfyui_offline_bundle_archive_changed")
        target = Path(destination)
        if not target.is_absolute() or target.exists() or target.is_symlink():
            raise ComfyUIOfflineBundleError(
                "comfyui_offline_artifact_destination_invalid"
            )
        parent = target.parent
        if parent.is_symlink() or not parent.is_dir():
            raise ComfyUIOfflineBundleError(
                "comfyui_offline_artifact_parent_invalid"
            )
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            before = os.fstat(descriptor)
            with os.fdopen(descriptor, "rb") as source, zipfile.ZipFile(source) as archive:
                try:
                    info = archive.getinfo(member[0])
                except KeyError as exc:
                    raise ComfyUIOfflineBundleError(
                        "comfyui_offline_bundle_artifact_missing"
                    ) from exc
                if info.file_size != member[1]:
                    raise ComfyUIOfflineBundleError(
                        "comfyui_offline_bundle_artifact_size_mismatch"
                    )
                out_fd = os.open(
                    target,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL
                    | getattr(os, "O_NOFOLLOW", 0),
                    0o600,
                )
                digest = hashlib.sha256()
                received = 0
                try:
                    with archive.open(info, "r") as artifact, os.fdopen(out_fd, "wb") as output:
                        while chunk := artifact.read(_CHUNK_BYTES):
                            if cancelled is not None and cancelled():
                                raise ComfyUIOfflineBundleError(
                                    "comfyui_offline_install_cancelled"
                                )
                            if checkpoint is not None:
                                checkpoint()
                            received += len(chunk)
                            if received > member[1]:
                                raise ComfyUIOfflineBundleError(
                                    "comfyui_offline_bundle_artifact_size_mismatch"
                                )
                            digest.update(chunk)
                            output.write(chunk)
                        output.flush()
                        os.fsync(output.fileno())
                except BaseException:
                    if target.exists() and not target.is_symlink():
                        target.unlink()
                    raise
                after = os.fstat(source.fileno())
                if (
                    before.st_dev != after.st_dev
                    or before.st_ino != after.st_ino
                    or before.st_size != after.st_size
                    or archive_digest != self._bundle.archive_sha256
                    or received != member[1]
                    or digest.hexdigest() != package.archive.sha256
                ):
                    target.unlink()
                    raise ComfyUIOfflineBundleError(
                        "comfyui_offline_bundle_artifact_changed"
                    )
        except ComfyUIOfflineBundleError:
            raise
        except (OSError, RuntimeError, zipfile.BadZipFile, ValueError) as exc:
            if target.exists() and not target.is_symlink():
                target.unlink()
            raise ComfyUIOfflineBundleError(
                "comfyui_offline_bundle_artifact_read_failed"
            ) from exc
        return target
