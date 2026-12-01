"""Create and independently verify a contract-compliant Diffusers offline bundle.

This module only reads wheel and lock bytes and writes a ZIP archive. It never
installs, imports, or otherwise executes package-controlled code.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from pathlib import Path
from typing import Any
from zipfile import ZIP_STORED, BadZipFile, ZipFile, ZipInfo

from packaging.utils import canonicalize_name, parse_wheel_filename

from .diffusers_offline_bundle_contract import (
    DiffusersOfflineBundleContractError,
    DiffusersOfflineReleaseManifest,
    MAX_OFFLINE_BUNDLE_TOTAL_BYTES,
    MAX_OFFLINE_BUNDLE_WHEEL_BYTES,
    MAX_OFFLINE_BUNDLE_WHEELS,
    MAX_OFFLINE_LOCK_BYTES,
)

MAX_MANIFEST_BYTES = 2 * 1024 * 1024
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class DiffusersOfflineBundleBuildError(ValueError):
    """A release bundle could not be produced or verified safely."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_member(archive: ZipFile, name: str, source: Path | bytes) -> None:
    info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = ZIP_STORED
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | 0o600) << 16
    with archive.open(info, "w", force_zip64=True) as target:
        if isinstance(source, bytes):
            target.write(source)
        else:
            with source.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    target.write(chunk)


def _read_member_digest(archive: ZipFile, info: ZipInfo) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with archive.open(info, "r") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    return size, digest.hexdigest()


def _canonical_lock(packages: list[dict[str, Any]]) -> bytes:
    lines = [
        f"{item['project']}=={item['version']} --hash=sha256:{item['sha256']}"
        for item in sorted(packages, key=lambda item: str(item.get("project", "")))
    ]
    return ("\n".join(lines) + "\n").encode("utf-8")


def _manifest_wheels(
    wheelhouse: Path,
    packages: list[dict[str, Any]],
) -> list[dict[str, object]]:
    if wheelhouse.is_symlink() or not wheelhouse.is_dir():
        raise DiffusersOfflineBundleBuildError("diffusers_offline_wheelhouse_invalid")
    if not 1 <= len(packages) <= MAX_OFFLINE_BUNDLE_WHEELS:
        raise DiffusersOfflineBundleBuildError("diffusers_offline_wheel_count_invalid")

    expected_names: set[str] = set()
    wheels: list[dict[str, object]] = []
    total_bytes = 0
    seen_projects: set[str] = set()
    for item in packages:
        if not isinstance(item, dict):
            raise DiffusersOfflineBundleBuildError("diffusers_offline_package_record_invalid")
        project = item.get("project")
        version = item.get("version")
        filename = item.get("filename")
        expected_digest = item.get("sha256")
        requires_python = item.get("requires_python")
        requires_dist = item.get("requires_dist")
        if (
            not isinstance(project, str)
            or not project
            or canonicalize_name(project) != project
            or project in seen_projects
            or not isinstance(version, str)
            or not version
            or not isinstance(filename, str)
            or not filename
            or Path(filename).name != filename
            or not isinstance(expected_digest, str)
            or not _SHA256.fullmatch(expected_digest)
            or (
                requires_python is not None
                and not isinstance(requires_python, str)
            )
            or not isinstance(requires_dist, list)
            or any(not isinstance(value, str) for value in requires_dist)
        ):
            raise DiffusersOfflineBundleBuildError("diffusers_offline_package_record_invalid")
        try:
            wheel_name, wheel_version, _build, parsed_tags = parse_wheel_filename(filename)
        except (TypeError, ValueError) as exc:
            raise DiffusersOfflineBundleBuildError(
                "diffusers_offline_wheel_filename_invalid"
            ) from exc
        if (
            canonicalize_name(str(wheel_name)) != project
            or str(wheel_version) != version
        ):
            raise DiffusersOfflineBundleBuildError("diffusers_offline_wheel_identity_mismatch")

        wheel_path = wheelhouse / filename
        try:
            metadata = wheel_path.lstat()
        except OSError as exc:
            raise DiffusersOfflineBundleBuildError(
                "diffusers_offline_wheel_missing"
            ) from exc
        if not stat.S_ISREG(metadata.st_mode) or wheel_path.is_symlink():
            raise DiffusersOfflineBundleBuildError("diffusers_offline_wheel_not_regular")
        size = metadata.st_size
        if not 1 <= size <= MAX_OFFLINE_BUNDLE_WHEEL_BYTES:
            raise DiffusersOfflineBundleBuildError("diffusers_offline_wheel_size_limit")
        digest = _sha256_file(wheel_path)
        if digest != expected_digest:
            raise DiffusersOfflineBundleBuildError("diffusers_offline_wheel_digest_mismatch")
        total_bytes += size
        if total_bytes > MAX_OFFLINE_BUNDLE_TOTAL_BYTES:
            raise DiffusersOfflineBundleBuildError("diffusers_offline_wheelhouse_size_limit")

        expected_names.add(filename)
        seen_projects.add(project)
        wheels.append({
            "project": project,
            "version": version,
            "filename": filename,
            "size_bytes": size,
            "sha256": digest,
            "tags": sorted(str(tag) for tag in parsed_tags),
            "requires_python": requires_python,
            "requires_dist": requires_dist,
        })

    try:
        actual_entries = list(wheelhouse.iterdir())
    except OSError as exc:
        raise DiffusersOfflineBundleBuildError(
            "diffusers_offline_wheelhouse_unreadable"
        ) from exc
    actual_names = {entry.name for entry in actual_entries}
    if (
        actual_names != expected_names
        or any(entry.is_symlink() or not entry.is_file() for entry in actual_entries)
    ):
        raise DiffusersOfflineBundleBuildError(
            "diffusers_offline_wheel_inventory_mismatch"
        )
    return sorted(wheels, key=lambda item: str(item["project"]))


def _verify_archive(
    archive_path: Path,
    manifest: DiffusersOfflineReleaseManifest,
    expected_manifest_bytes: bytes,
    expected_lock_bytes: bytes,
) -> None:
    expected = {
        "manifest.json",
        "requirements.lock.txt",
        *(f"wheels/{wheel.filename}" for wheel in manifest.wheels),
    }
    try:
        with ZipFile(archive_path, "r") as archive:
            infos = archive.infolist()
            names = [info.filename for info in infos]
            if len(names) != len(set(names)) or set(names) != expected:
                raise DiffusersOfflineBundleBuildError(
                    "diffusers_offline_archive_member_set_mismatch"
                )
            by_name = {info.filename: info for info in infos}
            for info in infos:
                mode = info.external_attr >> 16
                file_type = stat.S_IFMT(mode)
                if (
                    info.is_dir()
                    or info.compress_type != ZIP_STORED
                    or info.flag_bits & 0x1
                    or file_type not in (0, stat.S_IFREG)
                    or info.file_size < 0
                ):
                    raise DiffusersOfflineBundleBuildError(
                        "diffusers_offline_archive_member_type_invalid"
                    )

            manifest_info = by_name["manifest.json"]
            if manifest_info.file_size > MAX_MANIFEST_BYTES:
                raise DiffusersOfflineBundleBuildError(
                    "diffusers_offline_manifest_size_invalid"
                )
            manifest_bytes = archive.read(manifest_info)
            parsed = DiffusersOfflineReleaseManifest.from_json(manifest_bytes)
            if (
                manifest_bytes != expected_manifest_bytes
                or parsed.bundle_fingerprint != manifest.bundle_fingerprint
            ):
                raise DiffusersOfflineBundleBuildError(
                    "diffusers_offline_archive_manifest_mismatch"
                )

            lock_info = by_name["requirements.lock.txt"]
            if lock_info.file_size > MAX_OFFLINE_LOCK_BYTES:
                raise DiffusersOfflineBundleBuildError(
                    "diffusers_offline_lock_size_limit"
                )
            lock_bytes = archive.read(lock_info)
            if (
                lock_bytes != expected_lock_bytes
                or len(lock_bytes) != manifest.lock_size_bytes
                or hashlib.sha256(lock_bytes).hexdigest() != manifest.lock_sha256
            ):
                raise DiffusersOfflineBundleBuildError(
                    "diffusers_offline_archive_lock_mismatch"
                )

            for wheel in manifest.wheels:
                info = by_name[f"wheels/{wheel.filename}"]
                size, digest = _read_member_digest(archive, info)
                if size != wheel.size_bytes or digest != wheel.sha256:
                    raise DiffusersOfflineBundleBuildError(
                        "diffusers_offline_archive_wheel_digest_mismatch"
                    )
    except DiffusersOfflineBundleBuildError:
        raise
    except (BadZipFile, OSError, RuntimeError, ValueError, EOFError) as exc:
        raise DiffusersOfflineBundleBuildError(
            "diffusers_offline_archive_verification_failed"
        ) from exc


def build_offline_release_bundle(
    wheelhouse: Path,
    lock_path: Path,
    packages: list[dict[str, Any]],
    archive_path: Path,
) -> dict[str, object]:
    """Build a deterministic v1 release ZIP and verify every archived byte."""
    if archive_path.exists() or archive_path.is_symlink():
        raise DiffusersOfflineBundleBuildError(
            "diffusers_offline_archive_destination_must_not_exist"
        )
    try:
        lock_info = lock_path.lstat()
        if (
            not stat.S_ISREG(lock_info.st_mode)
            or lock_path.is_symlink()
            or not 1 <= lock_info.st_size <= MAX_OFFLINE_LOCK_BYTES
        ):
            raise DiffusersOfflineBundleBuildError(
                "diffusers_offline_lock_file_invalid"
            )
        lock_bytes = lock_path.read_bytes()
    except DiffusersOfflineBundleBuildError:
        raise
    except OSError as exc:
        raise DiffusersOfflineBundleBuildError(
            "diffusers_offline_lock_file_invalid"
        ) from exc

    expected_lock = _canonical_lock(packages)
    if lock_bytes != expected_lock:
        raise DiffusersOfflineBundleBuildError(
            "diffusers_offline_lock_inventory_mismatch"
        )
    wheels = _manifest_wheels(wheelhouse, packages)
    mapping = DiffusersOfflineReleaseManifest.build_mapping(
        wheels=wheels,
        lock_size_bytes=len(lock_bytes),
        lock_sha256=hashlib.sha256(lock_bytes).hexdigest(),
    )
    try:
        manifest = DiffusersOfflineReleaseManifest.from_mapping(mapping)
        manifest_bytes = (
            json.dumps(
                mapping,
                sort_keys=True,
                indent=2,
                ensure_ascii=True,
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(
            archive_path,
            "w",
            compression=ZIP_STORED,
            allowZip64=True,
        ) as archive:
            _write_member(archive, "manifest.json", manifest_bytes)
            _write_member(archive, "requirements.lock.txt", lock_bytes)
            for wheel in manifest.wheels:
                _write_member(
                    archive,
                    f"wheels/{wheel.filename}",
                    wheelhouse / wheel.filename,
                )
        _verify_archive(archive_path, manifest, manifest_bytes, lock_bytes)
        archive_size = archive_path.stat().st_size
        archive_digest = _sha256_file(archive_path)
    except DiffusersOfflineBundleBuildError:
        raise
    except DiffusersOfflineBundleContractError as exc:
        raise DiffusersOfflineBundleBuildError(str(exc)) from exc
    except (OSError, ValueError, TypeError, BadZipFile) as exc:
        raise DiffusersOfflineBundleBuildError(
            "diffusers_offline_bundle_build_failed"
        ) from exc

    return {
        "filename": archive_path.name,
        "size_bytes": archive_size,
        "sha256": archive_digest,
        "bundle_fingerprint": manifest.bundle_fingerprint,
        "package_count": len(manifest.wheels),
        "wheelhouse_size_bytes": sum(wheel.size_bytes for wheel in manifest.wheels),
        "verification": "archive_round_trip_verified",
        "manifest_schema": "myagent.diffusers-offline-release.v1",
        "installable": False,
        "publisher_identity_verified": False,
        "signed": False,
        "security_approved": False,
    }
