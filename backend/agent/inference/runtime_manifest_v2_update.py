"""Consent-gated installation lifecycle for trusted Runtime Manifest v2 contracts.

All required artifacts are downloaded and verified before staging. Packages are
extracted into private version directories and health-checked before a single
atomic active-runtime.json pointer is replaced. This module never fetches a
manifest itself; callers must supply a trust-verified loader result and a fresh
trust-verified result for post-consent revalidation.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import tarfile
import tempfile
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

from agent.inference.runtime_manifest_contract import RuntimeContractPackage
from agent.inference.runtime_manifest_v2_dependencies import (
    RuntimeDependencyResolutionError,
    resolve_required_dependency_closure,
)
from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2


class RuntimeManifestV2UpdateError(RuntimeError):
    """A v2 runtime install was rejected or could not safely complete."""


class RuntimeManifestV2UpdateCoordinator:
    """Install a trusted v2 dependency closure with candidate-bound consent."""

    def __init__(
        self,
        *,
        install_root: str | Path,
        runtime_id: str,
        target: tuple[str, str, str, str],
        max_archive_entries: int = 20_000,
        max_total_unpacked_bytes: int = 8 * 1024**3,
    ) -> None:
        requested = Path(install_root).expanduser()
        if requested.is_symlink():
            raise ValueError("unsafe_runtime_install_root")
        self.install_root = requested.resolve()
        if self.install_root.exists() and (
            not self.install_root.is_dir() or self._unsafe_permissions(self.install_root)
        ):
            raise ValueError("unsafe_runtime_install_root")
        if not runtime_id or len(runtime_id) > 128:
            raise ValueError("invalid_runtime_id")
        if len(target) != 4 or any(not isinstance(part, str) or not part for part in target):
            raise ValueError("invalid_runtime_target")
        if max_archive_entries < 1 or max_total_unpacked_bytes < 1:
            raise ValueError("invalid_archive_limits")
        self.runtime_id = runtime_id
        self.target = target
        self.max_archive_entries = max_archive_entries
        self.max_total_unpacked_bytes = max_total_unpacked_bytes

    def update(
        self,
        *,
        trusted_manifest: TrustedRuntimeManifestV2,
        consent: Callable[[dict[str, object]], bool],
        refresh_trusted_manifest: Callable[[], TrustedRuntimeManifestV2],
        download: Callable[[RuntimeContractPackage, int], bytes],
        health_check: Callable[[Path], bool],
        cancelled: Callable[[], bool] | None = None,
        progress: Callable[[dict[str, object]], None] | None = None,
        download_to_file: Callable[[RuntimeContractPackage, int, Path, Callable[[], None]], None] | None = None,
    ) -> Path | None:
        if not isinstance(trusted_manifest, TrustedRuntimeManifestV2):
            raise RuntimeManifestV2UpdateError("trusted_v2_manifest_required")

        def checkpoint(stage: str, completed: int, total: int, package: RuntimeContractPackage | None = None) -> None:
            if cancelled is not None:
                try:
                    if cancelled() is True:
                        raise RuntimeManifestV2UpdateError("runtime_install_cancelled")
                except RuntimeManifestV2UpdateError:
                    raise
                except Exception as exc:
                    raise RuntimeManifestV2UpdateError("runtime_cancellation_check_failed") from exc
            if progress is not None:
                event: dict[str, object] = {"stage": stage, "completed": completed, "total": total}
                if package is not None:
                    event["runtime_id"] = package.runtime_id
                    event["version"] = package.version
                try:
                    progress(event)
                except Exception as exc:
                    raise RuntimeManifestV2UpdateError("runtime_progress_callback_failed") from exc

        checkpoint("validating", 0, 1)
        closure = self._closure(trusted_manifest)
        request = self._consent_request(trusted_manifest, closure)
        try:
            approved = consent(dict(request))
        except Exception as exc:
            raise RuntimeManifestV2UpdateError("runtime_consent_callback_failed") from exc
        if approved is not True:
            return None

        try:
            refreshed = refresh_trusted_manifest()
            refreshed_closure = self._closure(refreshed)
            refreshed_request = self._consent_request(refreshed, refreshed_closure)
        except Exception as exc:
            raise RuntimeManifestV2UpdateError("runtime_manifest_revalidation_failed") from exc
        if request["candidate_fingerprint"] != refreshed_request["candidate_fingerprint"]:
            raise RuntimeManifestV2UpdateError("runtime_candidate_changed_after_consent")
        closure = refreshed_closure

        # Fetch and verify the whole closure before creating installation directories.
        total_download_bytes = sum(package.archive.size_bytes for package in closure)
        total_unpacked_bytes = sum(package.archive.unpacked_size_bytes for package in closure)
        if total_download_bytes > sum(package.resources.download_bytes for package in closure):
            raise RuntimeManifestV2UpdateError("runtime_download_resource_limit")
        if total_unpacked_bytes > self.max_total_unpacked_bytes:
            raise RuntimeManifestV2UpdateError("runtime_closure_unpacked_size_limit")

        # Store verified archives on disk rather than retaining the closure in RAM.
        with tempfile.TemporaryDirectory(prefix="myagent-runtime-download-") as download_dir_raw:
            download_dir = Path(download_dir_raw)
            archives: list[tuple[RuntimeContractPackage, Path]] = []
            checkpoint("downloading", 0, len(closure))
            for index, package in enumerate(closure, start=1):
                checkpoint("downloading", index - 1, len(closure), package)
                archive_path = download_dir / f"artifact-{index}.archive"
                digest = hashlib.sha256()
                written = 0
                try:
                    if download_to_file is not None:
                        def on_chunk(
                            current_index: int = index,
                            current_package: RuntimeContractPackage = package,
                        ) -> None:
                            checkpoint(
                                "downloading",
                                current_index - 1,
                                len(closure),
                                current_package,
                            )
                        download_to_file(package, package.archive.size_bytes, archive_path, on_chunk)
                        if not archive_path.is_file() or archive_path.is_symlink():
                            raise RuntimeManifestV2UpdateError("runtime_package_file_missing")
                        with archive_path.open("rb") as stream:
                            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                                checkpoint("downloading", index - 1, len(closure), package)
                                written += len(chunk)
                                if written > package.archive.size_bytes:
                                    raise RuntimeManifestV2UpdateError("runtime_package_size_mismatch")
                                digest.update(chunk)
                    else:
                        payload = download(package, package.archive.size_bytes)
                        if not isinstance(payload, bytes):
                            raise RuntimeManifestV2UpdateError("runtime_package_size_mismatch")
                        written = len(payload)
                        if written != package.archive.size_bytes:
                            raise RuntimeManifestV2UpdateError("runtime_package_size_mismatch")
                        with archive_path.open("xb") as stream:
                            stream.write(payload)
                        digest.update(payload)
                except RuntimeManifestV2UpdateError:
                    raise
                except Exception as exc:
                    raise RuntimeManifestV2UpdateError("runtime_download_failed") from exc
                if written != package.archive.size_bytes:
                    raise RuntimeManifestV2UpdateError("runtime_package_size_mismatch")
                if digest.hexdigest() != package.archive.sha256:
                    raise RuntimeManifestV2UpdateError("runtime_package_digest_mismatch")
                archives.append((package, archive_path))
                checkpoint("downloading", index, len(closure), package)

            self.install_root.mkdir(mode=0o700, parents=True, exist_ok=True)
            if self.install_root.is_symlink() or self._unsafe_permissions(self.install_root):
                raise RuntimeManifestV2UpdateError("runtime_install_root_permissions_rejected")
            staging_root = self.install_root / ".staging"
            if staging_root.is_symlink():
                raise RuntimeManifestV2UpdateError("runtime_staging_symlink_rejected")
            staging_root.mkdir(mode=0o700, exist_ok=True)
            if self._unsafe_permissions(staging_root):
                raise RuntimeManifestV2UpdateError("runtime_staging_permissions_rejected")

            staged: list[tuple[RuntimeContractPackage, Path, Path]] = []
            committed_dirs: list[Path] = []
            try:
                checkpoint("staging", 0, len(archives))
                for index, (package, archive_path) in enumerate(archives, start=1):
                    checkpoint("staging", index - 1, len(archives), package)
                    version_dir = self.install_root / self._version_dir(package)
                    if version_dir.is_symlink():
                        raise RuntimeManifestV2UpdateError("existing_runtime_version_symlink_rejected")
                    stage = Path(tempfile.mkdtemp(prefix="v2-runtime-", dir=staging_root))
                    self._extract(package, archive_path, stage)
                    executable = self._validate_entrypoint(stage, package)
                    if not self._healthy(health_check, executable):
                        raise RuntimeManifestV2UpdateError("runtime_health_check_failed")
                    if version_dir.exists():
                        if not version_dir.is_dir() or not self._tree_matches(version_dir, stage):
                            raise RuntimeManifestV2UpdateError("existing_runtime_content_mismatch")
                        shutil.rmtree(stage)
                        staged.append((package, version_dir, executable))
                    else:
                        staged.append((package, stage, executable))
                    checkpoint("staging", index, len(archives), package)

                # Commit immutable version directories first; active pointer is still unchanged.
                checkpoint("activating", 0, len(staged))
                final_entries: dict[str, str] = {}
                for package, path, _ in staged:
                    version_dir = self.install_root / self._version_dir(package)
                    if path != version_dir:
                        os.replace(path, version_dir)
                        committed_dirs.append(version_dir)
                    final_entries[package.runtime_id] = version_dir.name

                root_package = next(p for p in closure if p.runtime_id == self.runtime_id)
                active_document = {
                    "schema_version": 1,
                    "runtime_id": self.runtime_id,
                    "version": root_package.version,
                    "manifest_sequence": refreshed.verified.manifest_sequence,
                    "manifest_sha256": refreshed.verified.payload_sha256,
                    "packages": final_entries,
                    "entrypoints": {
                        package.runtime_id: package.entrypoint.path
                        for package in closure
                    },
                }
                root_dir = self.install_root / final_entries[self.runtime_id]
                activated_executable = self._validate_entrypoint(root_dir, root_package)
                # Check cancellation immediately before the irreversible active-pointer commit.
                checkpoint("activating", len(staged), len(staged), root_package)
                # Do every fallible validation before the active-pointer commit point.
                self._atomic_write_active(active_document)
                if progress is not None:
                    with suppress(Exception):
                        progress(
                            {
                                "stage": "complete",
                                "completed": len(staged),
                                "total": len(staged),
                            }
                        )
                return activated_executable
            except RuntimeManifestV2UpdateError:
                self._remove_staging_and_unactivated(staging_root, committed_dirs)
                raise
            except (OSError, ValueError, BadZipFile, tarfile.TarError) as exc:
                self._remove_staging_and_unactivated(staging_root, committed_dirs)
                raise RuntimeManifestV2UpdateError("runtime_package_rejected") from exc
            finally:
                if staging_root.exists() and not staging_root.is_symlink():
                    for child in staging_root.iterdir():
                        if child.is_dir() and not child.is_symlink():
                            shutil.rmtree(child, ignore_errors=True)
                        else:
                            child.unlink(missing_ok=True)

    def _closure(self, manifest: TrustedRuntimeManifestV2) -> tuple[RuntimeContractPackage, ...]:
        if not isinstance(manifest, TrustedRuntimeManifestV2):
            raise RuntimeManifestV2UpdateError("trusted_v2_manifest_required")
        try:
            return resolve_required_dependency_closure(
                manifest.contract,
                runtime_id=self.runtime_id,
                target=self.target,
            )
        except RuntimeDependencyResolutionError as exc:
            raise RuntimeManifestV2UpdateError(str(exc)) from exc

    @staticmethod
    def _consent_request(
        manifest: TrustedRuntimeManifestV2,
        closure: tuple[RuntimeContractPackage, ...],
    ) -> dict[str, object]:
        identity = {
            "manifest_sequence": manifest.verified.manifest_sequence,
            "manifest_sha256": manifest.verified.payload_sha256,
            "packages": [
                {
                    "runtime_id": p.runtime_id,
                    "version": p.version,
                    "target": p.target,
                    "release_id": p.release_id,
                    "artifact_url": p.artifact_url,
                    "size_bytes": p.archive.size_bytes,
                    "sha256": p.archive.sha256,
                }
                for p in closure
            ],
        }
        fingerprint = hashlib.sha256(
            json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return {**identity, "candidate_fingerprint": fingerprint}

    @staticmethod
    def _version_dir(package: RuntimeContractPackage) -> str:
        identity = "\0".join((*package.target, package.runtime_id, package.version,
                                package.release_id, package.archive.sha256)).encode()
        safe_id = "".join(c if c.isalnum() or c in "._-" else "_" for c in package.runtime_id)
        safe_version = "".join(c if c.isalnum() or c in "._-" else "_" for c in package.version)
        return f"{safe_id}-{safe_version}-{hashlib.sha256(identity).hexdigest()[:16]}"

    @staticmethod
    def _unsafe_permissions(path: Path) -> bool:
        if os.name == "nt":
            return False  # Windows ACLs require a platform-specific verifier.
        try:
            mode = path.stat(follow_symlinks=False).st_mode
        except OSError:
            return True
        return not stat.S_ISDIR(mode) or bool(mode & (stat.S_IWGRP | stat.S_IWOTH))

    def _extract(self, package: RuntimeContractPackage, archive_path: Path, destination: Path) -> None:
        if package.archive.format == "zip":
            self._extract_zip(package, archive_path, destination)
        elif package.archive.format == "tar.gz":
            self._extract_tar_gz(package, archive_path, destination)
        else:
            raise RuntimeManifestV2UpdateError("runtime_archive_format_unsupported")
        actual = self._tree_size(destination)
        if actual > min(package.archive.unpacked_size_bytes, package.resources.unpacked_bytes,
                        self.max_total_unpacked_bytes):
            raise RuntimeManifestV2UpdateError("runtime_archive_size_limit")

    def _extract_zip(self, package: RuntimeContractPackage, archive_path: Path, destination: Path) -> None:
        with ZipFile(archive_path) as archive:
            entries = archive.infolist()
            if not entries or len(entries) > min(package.archive.max_entries, self.max_archive_entries):
                raise RuntimeManifestV2UpdateError("runtime_archive_entry_limit")
            total_unpacked = 0
            unpacked_limit = min(
                package.archive.unpacked_size_bytes,
                package.resources.unpacked_bytes,
                self.max_total_unpacked_bytes,
            )
            for item in entries:
                name = item.filename
                relative = self._safe_archive_path(name, is_dir=item.is_dir())
                mode = item.external_attr >> 16
                if stat.S_ISLNK(mode) or (stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)):
                    raise RuntimeManifestV2UpdateError("runtime_archive_special_file_rejected")
                if item.flag_bits & 1:
                    raise RuntimeManifestV2UpdateError("runtime_archive_encrypted")
                if item.file_size < 0:
                    raise RuntimeManifestV2UpdateError("runtime_archive_size_limit")
                target = destination.joinpath(*relative.parts)
                if item.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                total_unpacked += item.file_size
                if total_unpacked > unpacked_limit:
                    raise RuntimeManifestV2UpdateError("runtime_archive_size_limit")
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(item) as source, target.open("xb") as output:
                    remaining = item.file_size
                    while remaining:
                        chunk = source.read(min(1024 * 1024, remaining))
                        if not chunk:
                            raise RuntimeManifestV2UpdateError("runtime_archive_entry_size_mismatch")
                        output.write(chunk)
                        remaining -= len(chunk)
                if target.stat().st_size != item.file_size:
                    raise RuntimeManifestV2UpdateError("runtime_archive_entry_size_mismatch")

    def _extract_tar_gz(self, package: RuntimeContractPackage, archive_path: Path, destination: Path) -> None:
        with tarfile.open(name=str(archive_path), mode="r:gz") as archive:
            members = archive.getmembers()
            if not members or len(members) > min(package.archive.max_entries, self.max_archive_entries):
                raise RuntimeManifestV2UpdateError("runtime_archive_entry_limit")
            total_unpacked = 0
            unpacked_limit = min(
                package.archive.unpacked_size_bytes,
                package.resources.unpacked_bytes,
                self.max_total_unpacked_bytes,
            )
            for member in members:
                relative = self._safe_archive_path(member.name, is_dir=member.isdir())
                target = destination.joinpath(*relative.parts)
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    if member.size < 0:
                        raise RuntimeManifestV2UpdateError("runtime_archive_size_limit")
                    total_unpacked += member.size
                    if total_unpacked > unpacked_limit:
                        raise RuntimeManifestV2UpdateError("runtime_archive_size_limit")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    source = archive.extractfile(member)
                    if source is None:
                        raise RuntimeManifestV2UpdateError("runtime_archive_entry_invalid")
                    with source, target.open("xb") as output:
                        remaining = member.size
                        while remaining:
                            chunk = source.read(min(1024 * 1024, remaining))
                            if not chunk:
                                raise RuntimeManifestV2UpdateError("runtime_archive_entry_size_mismatch")
                            output.write(chunk)
                            remaining -= len(chunk)
                    if target.stat().st_size != member.size:
                        raise RuntimeManifestV2UpdateError("runtime_archive_entry_size_mismatch")
                else:
                    raise RuntimeManifestV2UpdateError("runtime_archive_special_file_rejected")

    @staticmethod
    def _safe_archive_path(name: str, *, is_dir: bool = False) -> PurePosixPath:
        raw = name[:-1] if is_dir and name.endswith("/") else name
        path = PurePosixPath(raw)
        if (not raw or "\\" in raw or "\0" in raw or path.is_absolute()
                or any(part in ("", ".", "..") for part in raw.split("/"))):
            raise RuntimeManifestV2UpdateError("runtime_archive_path_rejected")
        return path

    @staticmethod
    def _tree_size(root: Path) -> int:
        total = 0
        for current, directories, filenames in os.walk(root, followlinks=False):
            for name in directories + filenames:
                path = Path(current) / name
                if path.is_symlink():
                    raise RuntimeManifestV2UpdateError("runtime_archive_symlink_rejected")
                if path.is_file():
                    total += path.stat().st_size
        return total

    @staticmethod
    def _tree_matches(left: Path, right: Path) -> bool:
        def snapshot(root: Path) -> dict[str, tuple[str, int | str]]:
            result: dict[str, tuple[str, int | str]] = {}
            for current, directories, filenames in os.walk(root, followlinks=False):
                for name in directories:
                    path = Path(current) / name
                    if path.is_symlink() or not path.is_dir():
                        raise RuntimeManifestV2UpdateError("existing_runtime_content_invalid")
                    result[path.relative_to(root).as_posix() + "/"] = ("directory", 0)
                for name in filenames:
                    path = Path(current) / name
                    if path.is_symlink() or not path.is_file():
                        raise RuntimeManifestV2UpdateError("existing_runtime_content_invalid")
                    digest = hashlib.sha256()
                    with path.open("rb") as stream:
                        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                            digest.update(chunk)
                    result[path.relative_to(root).as_posix()] = ("file", digest.hexdigest())
            return result
        return snapshot(left) == snapshot(right)

    @staticmethod
    def _validate_entrypoint(root: Path, package: RuntimeContractPackage) -> Path:
        try:
            resolved_root = root.resolve(strict=True)
            relative = PurePosixPath(package.entrypoint.path)
            executable = root.joinpath(*relative.parts).resolve(strict=True)
            if not executable.is_relative_to(resolved_root) or not executable.is_file():
                raise RuntimeManifestV2UpdateError("runtime_entrypoint_invalid")
            if package.entrypoint.kind == "native_executable":
                if os.name != "nt":
                    executable.chmod(executable.stat().st_mode | stat.S_IXUSR)
                    if not os.access(executable, os.X_OK):
                        raise RuntimeManifestV2UpdateError("runtime_entrypoint_not_executable")
            elif package.entrypoint.kind != "platform_launcher":
                raise RuntimeManifestV2UpdateError("runtime_entrypoint_kind_unsupported")
            return executable
        except (OSError, RuntimeError) as exc:
            raise RuntimeManifestV2UpdateError("runtime_entrypoint_invalid") from exc

    @staticmethod
    def _healthy(check: Callable[[Path], bool], executable: Path) -> bool:
        with suppress(Exception):
            return check(executable) is True
        return False

    def _atomic_write_active(self, document: dict[str, object]) -> None:
        temporary: Path | None = None
        try:
            fd, raw = tempfile.mkstemp(prefix=".active-runtime-v2-", dir=self.install_root)
            temporary = Path(raw)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(document, stream, sort_keys=True, separators=(",", ":"))
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.install_root / "active-runtime.json")
            # The pointer replacement is the commit point. A directory fsync failure
            # after that point must not trigger cleanup of directories now referenced
            # by the active pointer; treat it as durability uncertainty, not rollback.
            if os.name != "nt":
                try:
                    directory_fd = os.open(self.install_root, os.O_RDONLY)
                    try:
                        os.fsync(directory_fd)
                    finally:
                        os.close(directory_fd)
                except OSError:
                    pass
        except (OSError, ValueError) as exc:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
            raise RuntimeManifestV2UpdateError("runtime_activation_failed") from exc

    @staticmethod
    def _remove_staging_and_unactivated(staging_root: Path, committed_dirs: list[Path]) -> None:
        for path in reversed(committed_dirs):
            if path.exists() and path.is_dir() and not path.is_symlink():
                shutil.rmtree(path, ignore_errors=True)
        if staging_root.exists() and not staging_root.is_symlink():
            for child in staging_root.iterdir():
                if child.is_dir() and not child.is_symlink():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
