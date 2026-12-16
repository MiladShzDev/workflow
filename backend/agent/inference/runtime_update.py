"""Consent-gated staging for trusted native runtime packages.

This is an explicit lifecycle primitive, not a startup downloader. The caller must
supply metadata accepted by TrustedRuntimePackageManifestLoader and a health check.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tempfile
from typing import Callable
from zipfile import BadZipFile, ZipFile

from agent.inference.runtime_packages import PlatformTarget, RuntimePackage
from agent.inference.runtime_manifest_loader import TrustedRuntimePackageManifest
from agent.inference.runtime_consent import (
    RuntimeCandidateConsent,
    RuntimeCandidateConsentRequest,
    RuntimeConsentError,
)


class RuntimeUpdateError(RuntimeError):
    """A runtime update was rejected or could not complete safely."""


class RuntimeUpdateCoordinator:
    """Stage and verify one exact candidate, health-check it, then atomically activate."""

    def __init__(
        self, *, install_root: str | Path, runtime_id: str, target: PlatformTarget,
        executable_relative_path: str, max_archive_entries: int = 20_000,
        max_unpacked_bytes: int = 4 * 1024**3,
    ) -> None:
        requested_install_root = Path(install_root).expanduser()
        # Check the caller-supplied leaf before resolve(), which would erase
        # evidence that the configured install root itself is a symlink.
        if requested_install_root.is_symlink():
            raise ValueError("unsafe_runtime_install_root")
        self.install_root = requested_install_root.resolve()
        if self.install_root.exists() and not self.install_root.is_dir():
            raise ValueError("unsafe_runtime_install_root")
        if self.install_root.exists() and self._is_group_or_world_writable(self.install_root):
            raise ValueError("unsafe_runtime_install_root")
        if not runtime_id or len(runtime_id) > 128:
            raise ValueError("invalid_runtime_id")
        relative = PurePosixPath(executable_relative_path)
        if (relative.is_absolute() or not relative.parts
                or any(p in ("", ".", "..") for p in relative.parts)
                or "\\" in executable_relative_path):
            raise ValueError("invalid_executable_relative_path")
        if max_archive_entries < 1 or max_unpacked_bytes < 1:
            raise ValueError("invalid_archive_limits")
        self.runtime_id, self.target, self.executable_relative_path = runtime_id, target, relative
        self.max_archive_entries, self.max_unpacked_bytes = max_archive_entries, max_unpacked_bytes

    def update(
        self, *, trusted_manifest: TrustedRuntimePackageManifest,
        consent: Callable[[RuntimeCandidateConsentRequest], RuntimeCandidateConsent],
        refresh_trusted_manifest: Callable[[], TrustedRuntimePackageManifest],
        download: Callable[[RuntimePackage, int], bytes],
        health_check: Callable[[Path], bool],
    ) -> Path | None:
        """Return activated executable; return None if no candidate or consent declined."""
        if not isinstance(trusted_manifest, TrustedRuntimePackageManifest):
            raise RuntimeUpdateError("trusted_manifest_required")
        package = trusted_manifest.packages.select(self.runtime_id, self.target)
        if package is None:
            return None
        try:
            consent_request = RuntimeCandidateConsentRequest.from_trusted_manifest(
                trusted_manifest, package
            )
            decision = consent(consent_request)
        except RuntimeConsentError as exc:
            raise RuntimeUpdateError(str(exc)) from exc
        except Exception as exc:
            raise RuntimeUpdateError("runtime_consent_callback_failed") from exc
        if not isinstance(decision, RuntimeCandidateConsent) or not decision.matches(consent_request):
            raise RuntimeUpdateError("runtime_consent_candidate_mismatch")
        if decision.approved is not True:
            return None

        # Consent may outlive a catalog check. The caller must fetch and verify
        # the latest signed manifest again here, using the configured trust store
        # and durable replay checkpoint. Never download from the pre-consent object.
        try:
            refreshed_manifest = refresh_trusted_manifest()
        except Exception as exc:
            raise RuntimeUpdateError("runtime_manifest_revalidation_failed") from exc
        if not isinstance(refreshed_manifest, TrustedRuntimePackageManifest):
            raise RuntimeUpdateError("runtime_manifest_revalidation_failed")
        refreshed_package = refreshed_manifest.packages.select(self.runtime_id, self.target)
        if refreshed_package is None:
            raise RuntimeUpdateError("runtime_candidate_no_longer_available")
        try:
            refreshed_request = RuntimeCandidateConsentRequest.from_trusted_manifest(
                refreshed_manifest, refreshed_package
            )
        except RuntimeConsentError as exc:
            raise RuntimeUpdateError("runtime_candidate_revalidation_rejected") from exc
        if not consent_request.candidate_fingerprint == refreshed_request.candidate_fingerprint:
            raise RuntimeUpdateError("runtime_candidate_changed_after_consent")
        package = refreshed_package
        try:
            archive_bytes = download(package, package.size_bytes)
        except Exception as exc:
            raise RuntimeUpdateError("runtime_download_failed") from exc
        if not isinstance(archive_bytes, bytes) or len(archive_bytes) != package.size_bytes:
            raise RuntimeUpdateError("runtime_package_size_mismatch")
        if hashlib.sha256(archive_bytes).hexdigest() != package.sha256:
            raise RuntimeUpdateError("runtime_package_digest_mismatch")

        self.install_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self._is_group_or_world_writable(self.install_root):
            raise RuntimeUpdateError("runtime_install_root_permissions_rejected")
        version_dir = self.install_root / self._version_dir(package)
        if version_dir.is_symlink():
            raise RuntimeUpdateError("existing_runtime_version_symlink_rejected")
        if version_dir.exists():
            if not version_dir.is_dir():
                raise RuntimeUpdateError("existing_runtime_version_invalid")
            if not self._existing_version_matches_archive(version_dir, archive_bytes):
                raise RuntimeUpdateError("existing_runtime_content_mismatch")
            executable = self._validate_executable(version_dir)
            if not self._healthy(health_check, executable):
                raise RuntimeUpdateError("existing_version_health_check_failed")
            self._activate(version_dir)
            return executable

        staging_root = self.install_root / ".staging"
        if staging_root.is_symlink():
            raise RuntimeUpdateError("runtime_staging_symlink_rejected")
        staging_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self._is_group_or_world_writable(staging_root):
            raise RuntimeUpdateError("runtime_staging_permissions_rejected")
        try:
            if not staging_root.resolve(strict=True).is_relative_to(self.install_root):
                raise RuntimeUpdateError("runtime_staging_path_rejected")
            if not staging_root.is_dir():
                raise RuntimeUpdateError("runtime_staging_path_rejected")
        except OSError as exc:
            raise RuntimeUpdateError("runtime_staging_path_rejected") from exc
        staging = Path(tempfile.mkdtemp(prefix="runtime-", dir=staging_root))
        try:
            self._extract(archive_bytes, staging)
            executable = self._validate_executable(staging)
            if not self._healthy(health_check, executable):
                raise RuntimeUpdateError("runtime_health_check_failed")
            os.replace(staging, version_dir)
            self._activate(version_dir)
            return self._validate_executable(version_dir)
        except RuntimeUpdateError:
            raise
        except (OSError, BadZipFile, ValueError) as exc:
            raise RuntimeUpdateError("runtime_package_rejected") from exc
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)

    @staticmethod
    def _is_group_or_world_writable(path: Path) -> bool:
        """Fail closed for directories writable by other local users on POSIX."""
        if os.name == "nt":
            # POSIX mode bits do not faithfully represent Windows ACLs.
            return False
        try:
            mode = path.stat(follow_symlinks=False).st_mode
        except OSError:
            return True
        return not stat.S_ISDIR(mode) or bool(mode & (stat.S_IWGRP | stat.S_IWOTH))

    @staticmethod
    def _version_dir(package: RuntimePackage) -> str:
        identity = "\0".join((package.runtime_id, package.version, package.os_name,
            package.architecture, package.backend, package.abi, package.sha256)).encode()
        version = "".join(c if c.isalnum() or c in "._-" else "_" for c in package.version)
        return f"{package.runtime_id}-{version}-{hashlib.sha256(identity).hexdigest()[:16]}"

    def _existing_version_matches_archive(self, version_dir: Path, archive_bytes: bytes) -> bool:
        """Reuse an existing version only when its regular-file contents match the verified archive."""
        try:
            with tempfile.TemporaryDirectory(prefix=".runtime-verify-", dir=self.install_root) as raw:
                candidate = Path(raw)
                self._extract(archive_bytes, candidate)
                expected = self._regular_file_digests(candidate)
                actual = self._regular_file_digests(version_dir)
                return actual == expected
        except (OSError, BadZipFile, RuntimeUpdateError, ValueError):
            return False

    @staticmethod
    def _regular_file_digests(root: Path) -> dict[str, str]:
        """Hash regular files without following symlinks or accepting special files."""
        result: dict[str, str] = {}
        for current, directories, filenames in os.walk(root, followlinks=False):
            current_path = Path(current)
            for name in directories:
                path = current_path / name
                if path.is_symlink() or not path.is_dir():
                    raise RuntimeUpdateError("existing_runtime_content_invalid")
                # Empty directories are part of the installed tree too: ignoring
                # them would allow an altered version directory to be reused.
                result[path.relative_to(root).as_posix() + "/"] = "directory"
            for name in filenames:
                path = current_path / name
                if path.is_symlink() or not path.is_file():
                    raise RuntimeUpdateError("existing_runtime_content_invalid")
                relative = path.relative_to(root).as_posix()
                digest = hashlib.sha256()
                with path.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                result[relative] = digest.hexdigest()
        return result

    def _extract(self, payload: bytes, destination: Path) -> None:
        total = 0
        with tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024) as spool:
            spool.write(payload)
            spool.seek(0)
            with ZipFile(spool) as archive:
                entries = archive.infolist()
                if not entries or len(entries) > self.max_archive_entries:
                    raise RuntimeUpdateError("runtime_archive_entry_limit")
                for item in entries:
                    name, path = item.filename, PurePosixPath(item.filename)
                    if (not name or path.is_absolute() or any(p in ("", ".", "..") for p in path.parts)
                            or "\\" in name or "\0" in name):
                        raise RuntimeUpdateError("runtime_archive_path_rejected")
                    mode = item.external_attr >> 16
                    if stat.S_ISLNK(mode):
                        raise RuntimeUpdateError("runtime_archive_symlink_rejected")
                    if item.flag_bits & 1:
                        raise RuntimeUpdateError("runtime_archive_encrypted")
                    total += item.file_size
                    if total > self.max_unpacked_bytes:
                        raise RuntimeUpdateError("runtime_archive_size_limit")
                    target = destination.joinpath(*path.parts)
                    if not target.parent.resolve().is_relative_to(destination.resolve()):
                        raise RuntimeUpdateError("runtime_archive_path_rejected")
                    if item.is_dir():
                        target.mkdir(parents=True, exist_ok=True)
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(item) as src, target.open("xb") as dst:
                        shutil.copyfileobj(src, dst, length=1024 * 1024)
                    if target.stat().st_size != item.file_size:
                        raise RuntimeUpdateError("runtime_archive_entry_size_mismatch")

    def _validate_executable(self, root: Path) -> Path:
        try:
            resolved_root = root.resolve(strict=True)
            executable = root.joinpath(*self.executable_relative_path.parts).resolve(strict=True)
            if not executable.is_relative_to(resolved_root) or not executable.is_file():
                raise RuntimeUpdateError("runtime_executable_invalid")
            if os.name != "nt":
                executable.chmod(executable.stat().st_mode | stat.S_IXUSR)
                if not os.access(executable, os.X_OK):
                    raise RuntimeUpdateError("runtime_executable_not_executable")
            return executable
        except (OSError, RuntimeError) as exc:
            raise RuntimeUpdateError("runtime_executable_invalid") from exc

    @staticmethod
    def _healthy(check: Callable[[Path], bool], executable: Path) -> bool:
        try:
            return check(executable) is True
        except Exception:
            return False

    def _activate(self, version_dir: Path) -> None:
        """Atomically replace active pointer; keep every prior version for rollback."""
        temp: Path | None = None
        try:
            relative = version_dir.relative_to(self.install_root)
            fd, raw = tempfile.mkstemp(prefix=".active-", dir=self.install_root)
            temp = Path(raw)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(relative.as_posix() + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, self.install_root / "active-runtime.txt")
        except (OSError, ValueError) as exc:
            if temp is not None:
                temp.unlink(missing_ok=True)
            raise RuntimeUpdateError("runtime_activation_failed") from exc
