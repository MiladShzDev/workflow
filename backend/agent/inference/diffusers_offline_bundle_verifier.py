"""Read-only integrity verification for transferred Diffusers offline bundles."""
from __future__ import annotations

import hashlib
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from agent.inference.diffusers_offline_bundle_contract import (
    MAX_OFFLINE_BUNDLE_TOTAL_BYTES,
    DiffusersOfflineBundleContractError,
    DiffusersOfflineReleaseManifest,
)

_MAX_ARCHIVE_BYTES = MAX_OFFLINE_BUNDLE_TOTAL_BYTES + 16 * 1024 * 1024
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class DiffusersOfflineBundleVerificationError(ValueError):
    """A transferred offline bundle failed bounded integrity verification."""


@dataclass(frozen=True, slots=True)
class VerifiedDiffusersOfflineBundle:
    """Verified archive identity; verification does not imply trust or installability."""

    archive_path: Path
    archive_size_bytes: int
    archive_sha256: str
    manifest: DiffusersOfflineReleaseManifest
    verified_member_count: int

    @property
    def bundle_fingerprint(self) -> str:
        return self.manifest.bundle_fingerprint

    @property
    def installable(self) -> bool:
        return False


def _digest_stream(stream, expected_size: int, maximum: int) -> str:
    digest = hashlib.sha256()
    received = 0
    while chunk := stream.read(1024 * 1024):
        received += len(chunk)
        if received > expected_size or received > maximum:
            raise DiffusersOfflineBundleVerificationError(
                "diffusers_offline_member_size_mismatch"
            )
        digest.update(chunk)
    if received != expected_size:
        raise DiffusersOfflineBundleVerificationError(
            "diffusers_offline_member_size_mismatch"
        )
    return digest.hexdigest()


def verify_diffusers_offline_bundle(
    archive_path: str | os.PathLike[str],
    *,
    expected_archive_sha256: str,
) -> VerifiedDiffusersOfflineBundle:
    """Verify archive checksum, exact member set, manifest, lock and wheel bytes.

    This function does not extract files or execute package-controlled code.
    The detached checksum is integrity evidence, not publisher authentication.
    """
    if not isinstance(expected_archive_sha256, str) or not _SHA256.fullmatch(
        expected_archive_sha256
    ):
        raise DiffusersOfflineBundleVerificationError(
            "diffusers_offline_archive_digest_invalid"
        )
    path = Path(archive_path).expanduser()
    if not path.is_absolute() or path.is_symlink():
        raise DiffusersOfflineBundleVerificationError(
            "diffusers_offline_archive_path_unsafe"
        )
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(descriptor, "rb") as stream:
            metadata = os.fstat(stream.fileno())
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_nlink != 1
                or not 1 <= metadata.st_size <= _MAX_ARCHIVE_BYTES
            ):
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_archive_file_invalid"
                )
            archive_digest = _digest_stream(stream, metadata.st_size, _MAX_ARCHIVE_BYTES)
    except DiffusersOfflineBundleVerificationError:
        raise
    except OSError as exc:
        raise DiffusersOfflineBundleVerificationError(
            "diffusers_offline_archive_unavailable"
        ) from exc
    if archive_digest != expected_archive_sha256:
        raise DiffusersOfflineBundleVerificationError(
            "diffusers_offline_archive_digest_mismatch"
        )

    try:
        with ZipFile(path, "r") as archive:
            infos = archive.infolist()
            if not 3 <= len(infos) <= 130:
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_archive_member_count_invalid"
                )
            names = [item.filename for item in infos]
            if len(names) != len(set(names)):
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_archive_duplicate_member"
                )
            if any(
                not name or name.startswith("/") or "\\" in name
                or name.endswith("/")
                or any(part in {"", ".", ".."} for part in name.split("/"))
                for name in names
            ):
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_archive_member_path_invalid"
                )
            if not {"manifest.json", "requirements.lock.txt"}.issubset(names):
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_archive_member_missing"
                )
            if any(
                name not in {"manifest.json", "requirements.lock.txt"}
                and not name.startswith("wheels/")
                for name in names
            ):
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_archive_member_unexpected"
                )
            manifest_info = archive.getinfo("manifest.json")
            manifest_mode = manifest_info.external_attr >> 16
            if (
                stat.S_IFMT(manifest_mode) not in {0, stat.S_IFREG}
                or manifest_info.is_dir()
            ):
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_archive_member_type_or_size_invalid"
                )
            if not 1 <= manifest_info.file_size <= 2 * 1024 * 1024:
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_manifest_size_invalid"
                )
            manifest = DiffusersOfflineReleaseManifest.from_json(
                archive.read(manifest_info)
            )
            expected_names = {
                "manifest.json",
                manifest.lock_filename,
                *(f"wheels/{wheel.filename}" for wheel in manifest.wheels),
            }
            if set(names) != expected_names:
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_archive_inventory_mismatch"
                )
            expanded_size = manifest.lock_size_bytes + sum(
                wheel.size_bytes for wheel in manifest.wheels
            )
            if expanded_size > MAX_OFFLINE_BUNDLE_TOTAL_BYTES:
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_archive_expanded_size_limit"
                )
            members = [
                (manifest.lock_filename, manifest.lock_size_bytes, manifest.lock_sha256,
                 8 * 1024 * 1024),
                *[
                    (f"wheels/{wheel.filename}", wheel.size_bytes, wheel.sha256,
                     256 * 1024 * 1024)
                    for wheel in manifest.wheels
                ],
            ]
            for name, size, digest, maximum in members:
                info = archive.getinfo(name)
                mode = info.external_attr >> 16
                if (
                    stat.S_IFMT(mode) not in {0, stat.S_IFREG}
                    or info.is_dir()
                    or info.file_size != size
                    or info.file_size > maximum
                ):
                    raise DiffusersOfflineBundleVerificationError(
                        "diffusers_offline_archive_member_type_or_size_invalid"
                    )
                with archive.open(info, "r") as member:
                    actual = _digest_stream(member, size, maximum)
                if actual != digest:
                    raise DiffusersOfflineBundleVerificationError(
                        "diffusers_offline_member_digest_mismatch"
                    )
            if archive.testzip() is not None:
                raise DiffusersOfflineBundleVerificationError(
                    "diffusers_offline_archive_crc_invalid"
                )
    except DiffusersOfflineBundleVerificationError:
        raise
    except DiffusersOfflineBundleContractError as exc:
        raise DiffusersOfflineBundleVerificationError(str(exc)) from exc
    except (BadZipFile, OSError, RuntimeError, ValueError, KeyError) as exc:
        raise DiffusersOfflineBundleVerificationError(
            "diffusers_offline_archive_invalid"
        ) from exc

    return VerifiedDiffusersOfflineBundle(
        archive_path=path,
        archive_size_bytes=metadata.st_size,
        archive_sha256=archive_digest,
        manifest=manifest,
        verified_member_count=len(names),
    )
