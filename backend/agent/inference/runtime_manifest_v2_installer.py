"""Install verified Runtime Manifest v2 packages without activating them."""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import stat
from collections.abc import Callable
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path

from agent.inference.runtime_catalog import (
    RuntimeCatalogCandidate,
    TrustedRuntimeCatalogResolver,
)
from agent.inference.runtime_file_lock import (
    managed_runtime_file_lock,
    managed_runtime_install_lock,
)
from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2
from agent.inference.runtime_manifest_v2_update import (
    RuntimeManifestV2UpdateCoordinator,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistry,
    ManagedRuntimeRegistryError,
    RuntimeRecord,
)


class RuntimeV2InstallError(RuntimeError):
    """A trusted runtime dependency closure could not be installed safely."""


_STAGING_OWNER_SUFFIX = ".owner"
_STAGING_OWNER_CONTENT = b"myagent-runtime-staging-v1\n"
_PUBLICATION_OWNER_NAME = ".myagent-runtime-install-owner"
_PUBLICATION_OWNER_PREFIX = b"myagent-runtime-publication-v1\n"
_PUBLICATION_RECOVERY_MAX_ENTRIES = 8192
_STAGING_RECOVERY_MAX_ENTRIES = 8192
_PUBLICATION_MARKER_MAX_BYTES = 4096


class RuntimeManifestV2Installer:
    """Download, verify, extract and atomically register a candidate dependency closure.

    Installation creates immutable version directories and publishes the complete
    inactive inventory in one atomic registry write. It never changes active state,
    writes an active pointer, executes a package, or performs a health check.
    """

    def __init__(
        self,
        *,
        app_state_root: str | os.PathLike[str],
        runtime_root: str | os.PathLike[str],
        app_version: str,
        capabilities: tuple[str, ...],
        max_total_download_bytes: int = 16 * 1024**3,
        max_total_unpacked_bytes: int = 16 * 1024**3,
    ) -> None:
        requested_state_root = Path(app_state_root).expanduser()
        requested_runtime_root = Path(runtime_root).expanduser()
        if (
            not requested_state_root.is_absolute()
            or requested_state_root.is_symlink()
            or not requested_state_root.is_dir()
            or not requested_runtime_root.is_absolute()
            or requested_runtime_root.is_symlink()
            or not requested_runtime_root.parent.is_dir()
        ):
            raise ValueError("unsafe_runtime_storage_roots")
        try:
            # Canonicalize existing ancestors instead of requiring their input
            # spelling to be canonical (macOS commonly exposes /var via /private/var).
            self.app_state_root = requested_state_root.resolve(strict=True)
            canonical_runtime_parent = requested_runtime_root.parent.resolve(strict=True)
            if requested_runtime_root.exists():
                if not requested_runtime_root.is_dir():
                    raise ValueError("unsafe_runtime_storage_roots")
                self.runtime_root = requested_runtime_root.resolve(strict=True)
                if self.runtime_root.parent != canonical_runtime_parent:
                    raise ValueError("unsafe_runtime_storage_roots")
            else:
                self.runtime_root = canonical_runtime_parent / requested_runtime_root.name
        except (OSError, RuntimeError) as exc:
            raise ValueError("unsafe_runtime_storage_roots") from exc
        if not isinstance(app_version, str) or not app_version.strip():
            raise ValueError("runtime_app_version_required")
        if (
            not isinstance(capabilities, tuple)
            or not capabilities
            or any(not isinstance(value, str) or not value for value in capabilities)
            or len(set(capabilities)) != len(capabilities)
        ):
            raise ValueError("runtime_capabilities_required")
        if (
            isinstance(max_total_download_bytes, bool)
            or not isinstance(max_total_download_bytes, int)
            or not 1 <= max_total_download_bytes <= 16 * 1024**3
            or isinstance(max_total_unpacked_bytes, bool)
            or not isinstance(max_total_unpacked_bytes, int)
            or not 1 <= max_total_unpacked_bytes <= 16 * 1024**3
        ):
            raise ValueError("invalid_runtime_install_limits")
        self.app_version = app_version
        self.capabilities = capabilities
        self.max_total_download_bytes = max_total_download_bytes
        self.max_total_unpacked_bytes = max_total_unpacked_bytes

    @classmethod
    def recover_abandoned_installations(
        cls,
        *,
        app_state_root: str | os.PathLike[str],
        runtime_root: str | os.PathLike[str],
    ) -> None:
        """Recover only installer-owned staging/publication artifacts at startup.

        This operation never creates storage, never touches unknown directories,
        and uses the same lock order as installation (install lock, then registry
        transaction lock). A missing runtime root is a clean no-op.
        """
        state_root = Path(app_state_root).expanduser()
        managed_root = Path(runtime_root).expanduser()
        if (
            not state_root.is_absolute()
            or state_root.is_symlink()
            or not state_root.is_dir()
            or not managed_root.is_absolute()
            or managed_root.is_symlink()
            or not managed_root.parent.is_dir()
            or (managed_root.exists() and not managed_root.is_dir())
        ):
            raise RuntimeV2InstallError("unsafe_runtime_recovery_roots")
        try:
            # Match installer initialization: normalize filesystem aliases in
            # existing ancestors while still rejecting a symlink at the root.
            state_root = state_root.resolve(strict=True)
            managed_root = managed_root.parent.resolve(strict=True) / managed_root.name
        except (OSError, RuntimeError) as exc:
            raise RuntimeV2InstallError("unsafe_runtime_recovery_roots") from exc
        if not managed_root.exists():
            return
        if not managed_root.is_dir():
            raise RuntimeV2InstallError("unsafe_runtime_recovery_roots")
        if os.name != "nt" and managed_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_install_root_permissions_rejected")

        staging_root = managed_root / ".staging"
        if staging_root.is_symlink() or (
            staging_root.exists() and not staging_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_staging_root_symlink_rejected")
        if (
            staging_root.exists()
            and os.name != "nt"
            and staging_root.stat().st_mode & 0o077
        ):
            raise RuntimeV2InstallError("runtime_staging_root_permissions_rejected")

        registry = ManagedRuntimeRegistry(state_root)
        try:
            with managed_runtime_install_lock(state_root):
                with managed_runtime_file_lock(state_root):
                    cls._recover_abandoned_publications(managed_root, registry)
                if staging_root.exists():
                    cls._recover_abandoned_staging(staging_root)
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError(
                "runtime_installation_recovery_failed"
            ) from exc

    def install(
        self,
        *,
        candidate: RuntimeCatalogCandidate,
        trusted_manifest: TrustedRuntimeManifestV2,
        downloader,
        checkpoint: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        try:
            with managed_runtime_install_lock(self.app_state_root):
                return self._install_locked(
                    candidate=candidate,
                    trusted_manifest=trusted_manifest,
                    downloader=downloader,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError("runtime_install_lock_unavailable") from exc

    def _install_locked(
        self,
        *,
        candidate: RuntimeCatalogCandidate,
        trusted_manifest: TrustedRuntimeManifestV2,
        downloader,
        checkpoint: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        if not isinstance(candidate, RuntimeCatalogCandidate) or not isinstance(
            trusted_manifest, TrustedRuntimeManifestV2
        ):
            raise RuntimeV2InstallError("trusted_runtime_candidate_and_manifest_required")
        try:
            resolved = TrustedRuntimeCatalogResolver().resolve(
                trusted_manifest,
                target=candidate.target,
                app_version=self.app_version,
                capabilities=self.capabilities,
            )
        except Exception as exc:
            raise RuntimeV2InstallError("runtime_candidate_revalidation_failed") from exc
        current = next(
            (
                item for item in resolved.candidates
                if item.runtime_id == candidate.runtime_id
                and item.version == candidate.version
                and item.target == candidate.target
            ),
            None,
        )
        if current is None or current != candidate or not current.review_metadata_complete:
            raise RuntimeV2InstallError("runtime_candidate_changed_before_install")
        closure = current.dependency_closure
        download_total = sum(item.archive.size_bytes for item in closure)
        unpacked_total = sum(item.archive.unpacked_size_bytes for item in closure)
        if download_total > self.max_total_download_bytes:
            raise RuntimeV2InstallError("runtime_download_resource_limit")
        if unpacked_total > self.max_total_unpacked_bytes:
            raise RuntimeV2InstallError("runtime_unpacked_resource_limit")

        def emit(stage: str, completed: int, total: int, package=None) -> None:
            if cancelled is not None:
                try:
                    if cancelled() is True:
                        raise RuntimeV2InstallError("runtime_install_cancelled")
                except RuntimeV2InstallError:
                    raise
                except Exception as exc:
                    raise RuntimeV2InstallError("runtime_cancellation_check_failed") from exc
            if checkpoint is not None:
                event: dict[str, object] = {
                    "stage": stage,
                    "completed": completed,
                    "total": total,
                }
                if package is not None:
                    event["runtime_id"] = package.runtime_id
                    event["version"] = package.version
                checkpoint(event)

        download_root = self.app_state_root / "runtime-downloads"
        if download_root.is_symlink() or (download_root.exists() and not download_root.is_dir()):
            raise RuntimeV2InstallError("runtime_download_root_symlink_rejected")
        if not download_root.exists():
            download_root.mkdir(mode=0o700)
        elif os.name != "nt" and download_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_download_root_permissions_rejected")

        archives: list[tuple[object, Path]] = []
        emit("downloading", 0, len(closure))
        for index, package in enumerate(closure, start=1):
            emit("downloading", index - 1, len(closure), package)
            safe_name = RuntimeManifestV2UpdateCoordinator._version_dir(package)
            archive_path = download_root / f"{safe_name}.archive"
            try:
                downloaded = downloader.download(
                    package,
                    archive_path,
                    checkpoint=lambda current_index=index, current_package=package: emit(
                        "downloading",
                        current_index - 1,
                        len(closure),
                        current_package,
                    ),
                    cancelled=cancelled,
                )
            except Exception as exc:
                if isinstance(exc, RuntimeV2InstallError):
                    raise
                raise RuntimeV2InstallError("runtime_artifact_download_failed") from exc
            if downloaded != archive_path or archive_path.is_symlink() or not archive_path.is_file():
                raise RuntimeV2InstallError("runtime_artifact_path_invalid")
            if archive_path.stat().st_size != package.archive.size_bytes:
                raise RuntimeV2InstallError("runtime_artifact_size_mismatch")
            digest = hashlib.sha256()
            with archive_path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            if digest.hexdigest() != package.archive.sha256:
                raise RuntimeV2InstallError("runtime_artifact_digest_mismatch")
            archives.append((package, archive_path))
            emit("downloading", index, len(closure), package)

        if self.runtime_root.is_symlink() or (self.runtime_root.exists() and not self.runtime_root.is_dir()):
            raise RuntimeV2InstallError("runtime_install_root_unsafe")
        if self.runtime_root.exists() and os.name != "nt" and self.runtime_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_install_root_permissions_rejected")
        if not self.runtime_root.exists():
            self.runtime_root.mkdir(mode=0o700, parents=False)

        staging_root = self.runtime_root / ".staging"
        if staging_root.is_symlink() or (staging_root.exists() and not staging_root.is_dir()):
            raise RuntimeV2InstallError("runtime_staging_root_symlink_rejected")
        if not staging_root.exists():
            staging_root.mkdir(mode=0o700)
        elif os.name != "nt" and staging_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_staging_root_permissions_rejected")
        registry = ManagedRuntimeRegistry(self.app_state_root)
        try:
            with managed_runtime_file_lock(self.app_state_root):
                self._recover_abandoned_publications(self.runtime_root, registry)
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError(
                "runtime_publication_recovery_failed"
            ) from exc
        self._recover_abandoned_staging(staging_root)
        helper = RuntimeManifestV2UpdateCoordinator(
            install_root=self.runtime_root,
            runtime_id=current.runtime_id,
            target=current.target,
            max_total_unpacked_bytes=self.max_total_unpacked_bytes,
        )
        staged: list[tuple[object, Path, Path, RuntimeRecord]] = []
        staging_paths: list[Path] = []
        committed: list[Path] = []
        target = PlatformTarget(*current.target)
        now = datetime.now(UTC).isoformat()
        try:
            emit("staging", 0, len(archives))
            for index, (package, archive_path) in enumerate(archives, start=1):
                emit("staging", index - 1, len(archives), package)
                final_dir = self.runtime_root / helper._version_dir(package)
                if final_dir.is_symlink():
                    raise RuntimeV2InstallError("existing_runtime_version_symlink_rejected")
                try:
                    stage = self._create_owned_staging(staging_root)
                except OSError as exc:
                    raise RuntimeV2InstallError(
                        "runtime_staging_ownership_marker_failed"
                    ) from exc
                staging_paths.append(stage)
                try:
                    helper._extract(package, archive_path, stage)
                    entrypoint = helper._validate_entrypoint(stage, package)
                    expected = RuntimeRecord(
                        runtime_id=package.runtime_id,
                        version=package.version,
                        target=target,
                        package_sha256=package.archive.sha256,
                        manifest_sequence=trusted_manifest.verified.manifest_sequence,
                        manifest_sha256=trusted_manifest.verified.payload_sha256,
                        candidate_fingerprint=current.candidate_fingerprint,
                        package_directory=helper._version_dir(package),
                        entrypoint=package.entrypoint.path,
                        installed_at=now,
                        active=False,
                    )
                    if final_dir.exists():
                        if not final_dir.is_dir() or not helper._tree_matches(final_dir, stage):
                            raise RuntimeV2InstallError("existing_runtime_content_mismatch")
                        shutil.rmtree(stage)
                        staged.append((package, final_dir, entrypoint, expected))
                    else:
                        try:
                            self._mark_publication_owned(stage, expected)
                            self._fsync_package_tree(stage)
                        except OSError as exc:
                            raise RuntimeV2InstallError(
                                "runtime_package_staging_sync_failed"
                            ) from exc
                        staged.append((package, stage, entrypoint, expected))
                except Exception:
                    if stage.exists() and not stage.is_symlink():
                        shutil.rmtree(stage, ignore_errors=True)
                    raise
                emit("staging", index, len(archives), package)

            emit("installing", 0, len(staged))
            with managed_runtime_file_lock(self.app_state_root):
                try:
                    for package, source_dir, _entrypoint, _expected in staged:
                        final_dir = self.runtime_root / helper._version_dir(package)
                        if source_dir != final_dir:
                            if final_dir.exists() or final_dir.is_symlink():
                                raise RuntimeV2InstallError("runtime_install_destination_conflict")
                            # The package tree is flushed before rename. Flush both
                            # sides of the rename so a successful publication has a
                            # durable final name on POSIX filesystems.
                            os.replace(source_dir, final_dir)
                            committed.append(final_dir)
                            try:
                                self._fsync_directory(staging_root)
                                self._fsync_directory(self.runtime_root)
                            except OSError as exc:
                                # The rename may already be durable. Keep the ownership
                                # marker and directory for explicit-install reconciliation.
                                committed.clear()
                                raise RuntimeV2InstallError(
                                    "runtime_package_publication_sync_failed"
                                ) from exc

                    to_register: list[RuntimeRecord] = []
                    published_records: list[RuntimeRecord] = []
                    for _package, _source_dir, _entrypoint, expected in staged:
                        existing = registry.get(
                            expected.runtime_id, expected.version, expected.target
                        )
                        if existing is not None:
                            if (
                                existing.package_sha256 != expected.package_sha256
                                or existing.manifest_sha256 != expected.manifest_sha256
                                or existing.candidate_fingerprint != expected.candidate_fingerprint
                                or existing.package_directory != expected.package_directory
                                or existing.entrypoint != expected.entrypoint
                            ):
                                raise RuntimeV2InstallError("runtime_registry_identity_conflict")
                            published_records.append(existing)
                        else:
                            to_register.append(expected)
                            published_records.append(expected)
                    if to_register:
                        registry.register_many(to_register)
                    published_result = tuple(published_records)
                    # Registry publication is atomic. If the process stops before
                    # marker removal, the next install reconciles against this record.
                    for final_dir in committed:
                        with suppress(Exception):
                            self._remove_publication_marker(final_dir)

                except ManagedRuntimeRegistryError as exc:
                    if str(exc) == "runtime_registry_commit_recovery_failed":
                        # The registry may durably reference these directories
                        # after a crash. Keep the ownership markers so the next
                        # explicit install can reconcile the ambiguous outcome.
                        committed.clear()
                    else:
                        self._cleanup([], committed)
                        committed.clear()
                    raise
                except Exception:
                    self._cleanup([], committed)
                    committed.clear()
                    raise
            with suppress(Exception):
                emit("complete", len(staged), len(staged))
            return published_result
        except RuntimeV2InstallError:
            self._cleanup(staging_paths, committed)
            raise
        except Exception as exc:
            self._cleanup(staging_paths, committed)
            raise RuntimeV2InstallError("runtime_install_failed") from exc
        finally:
            for stage_path in staging_paths:
                self._cleanup_owned_staging(stage_path)

    @staticmethod
    def _create_owned_staging(staging_root: Path) -> Path:
        """Claim a unique staging name durably before creating its directory."""
        for _attempt in range(10):
            stage = staging_root / f"runtime-v2-{secrets.token_hex(16)}"
            marker = stage.with_name(f"{stage.name}{_STAGING_OWNER_SUFFIX}")
            try:
                descriptor = os.open(
                    marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
                )
            except FileExistsError:
                continue
            try:
                with os.fdopen(descriptor, "wb", closefd=False) as stream:
                    stream.write(_STAGING_OWNER_CONTENT)
                    stream.flush()
                    os.fsync(stream.fileno())
                stage.mkdir(mode=0o700)
                return stage
            except OSError:
                with suppress(OSError):
                    metadata = marker.stat(follow_symlinks=False)
                    if stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1:
                        marker.unlink()
                raise
            finally:
                os.close(descriptor)
        raise FileExistsError("unable to allocate a unique runtime staging name")

    @staticmethod
    def _publication_marker_payload(record: RuntimeRecord) -> bytes:
        payload = json.dumps(
            record.to_dict(),
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        return _PUBLICATION_OWNER_PREFIX + payload + b"\n"

    @classmethod
    def _mark_publication_owned(cls, stage: Path, record: RuntimeRecord) -> None:
        marker = stage / _PUBLICATION_OWNER_NAME
        descriptor = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(descriptor, "wb", closefd=False) as stream:
                stream.write(cls._publication_marker_payload(record))
                stream.flush()
                os.fsync(stream.fileno())
        finally:
            os.close(descriptor)

    @staticmethod
    def _fsync_regular_file(path: Path) -> None:
        """Flush one extracted regular file without following a final symlink."""
        descriptor = os.open(
            path,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
        )
        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                raise OSError("runtime_package_file_type_or_link_count_invalid")
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        """Flush one directory entry set on POSIX; Windows is not claimed here."""
        if os.name == "nt":
            return
        descriptor = os.open(
            path,
            os.O_RDONLY
            | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_NOFOLLOW", 0),
        )
        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISDIR(metadata.st_mode):
                raise OSError("runtime_package_directory_type_invalid")
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    @classmethod
    def _fsync_package_tree(cls, package_root: Path) -> None:
        """Flush extracted regular files, then directories from leaves to root.

        The extraction contract rejects links and special files. Re-checking the
        tree here ensures publication never treats an unexpected filesystem node
        as durable package content. Windows directory durability is not asserted.
        """
        if os.name == "nt":
            return
        if package_root.is_symlink() or not package_root.is_dir():
            raise OSError("runtime_package_root_invalid")
        directories: list[Path] = []

        def raise_walk_error(error: OSError) -> None:
            raise error

        for current, directory_names, file_names in os.walk(
            package_root,
            topdown=True,
            onerror=raise_walk_error,
            followlinks=False,
        ):
            current_path = Path(current)
            if current_path.is_symlink():
                raise OSError("runtime_package_directory_symlink_rejected")
            directories.append(current_path)
            for name in directory_names:
                child = current_path / name
                metadata = child.lstat()
                if not stat.S_ISDIR(metadata.st_mode):
                    raise OSError("runtime_package_directory_type_invalid")
            for name in file_names:
                child = current_path / name
                metadata = child.lstat()
                if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                    raise OSError("runtime_package_file_type_or_link_count_invalid")
                cls._fsync_regular_file(child)
        for directory in reversed(directories):
            cls._fsync_directory(directory)

    @classmethod
    def _recover_abandoned_publications(
        cls, runtime_root: Path, registry: ManagedRuntimeRegistry
    ) -> None:
        """Reconcile only installer-owned final directories against atomic registry state."""
        try:
            directories: list[Path] = []
            for index, directory in enumerate(runtime_root.iterdir()):
                if index >= _PUBLICATION_RECOVERY_MAX_ENTRIES:
                    raise RuntimeV2InstallError(
                        "runtime_publication_recovery_capacity_exceeded"
                    )
                directories.append(directory)
            records = registry.list()
        except RuntimeV2InstallError:
            raise
        except (OSError, ManagedRuntimeRegistryError) as exc:
            raise RuntimeV2InstallError(
                "runtime_publication_recovery_failed"
            ) from exc

        for directory in directories:
            if (
                directory.name == ".staging"
                or directory.is_symlink()
                or not directory.is_dir()
            ):
                continue
            marker = directory / _PUBLICATION_OWNER_NAME
            try:
                metadata = marker.stat(follow_symlinks=False)
                if (
                    not stat.S_ISREG(metadata.st_mode)
                    or metadata.st_nlink != 1
                    or metadata.st_size > _PUBLICATION_MARKER_MAX_BYTES
                ):
                    continue
                raw = marker.read_bytes()
                if not raw.startswith(_PUBLICATION_OWNER_PREFIX):
                    continue
                payload = json.loads(
                    raw[len(_PUBLICATION_OWNER_PREFIX):-1].decode("utf-8")
                )
                record = RuntimeRecord.from_dict(payload)
                if (
                    raw != cls._publication_marker_payload(record)
                    or record.active
                    or record.package_directory != directory.name
                ):
                    continue
            except (
                OSError, UnicodeError, ValueError, TypeError, KeyError,
                RecursionError, ManagedRuntimeRegistryError,
            ):
                # Unknown or malformed ownership evidence is never destructive.
                continue

            identity_records = [item for item in records if item.identity == record.identity]
            path_records = [
                item for item in records if item.package_directory == directory.name
            ]
            if identity_records:
                registered = identity_records[0]
                registered_payload = registered.to_dict()
                marker_payload = record.to_dict()
                registered_payload["active"] = False
                registered_payload["installed_at"] = marker_payload["installed_at"]
                if (
                    registered_payload != marker_payload
                    or len(identity_records) != 1
                    or any(item.identity != record.identity for item in path_records)
                ):
                    raise RuntimeV2InstallError(
                        "runtime_publication_recovery_conflict"
                    )
                cls._remove_publication_marker(directory)
                continue
            if path_records:
                raise RuntimeV2InstallError("runtime_publication_recovery_conflict")
            try:
                shutil.rmtree(directory)
            except OSError as exc:
                raise RuntimeV2InstallError(
                    "runtime_publication_recovery_failed"
                ) from exc

    @staticmethod
    def _remove_publication_marker(directory: Path) -> None:
        marker = directory / _PUBLICATION_OWNER_NAME
        try:
            metadata = marker.stat(follow_symlinks=False)
            if (
                stat.S_ISREG(metadata.st_mode)
                and metadata.st_nlink == 1
                and marker.read_bytes().startswith(_PUBLICATION_OWNER_PREFIX)
            ):
                marker.unlink()
        except FileNotFoundError:
            return
        except OSError:
            # A committed registry record makes a leftover marker recoverable.
            return

    @staticmethod
    def _recover_abandoned_staging(staging_root: Path) -> None:
        """Reconcile exact ownership sidecars, including claims created before mkdir.

        The installer lock is held by the caller, so no cooperating installer can
        own one of these claims concurrently. Unknown entries are preserved.
        """
        try:
            entries: list[Path] = []
            for index, entry in enumerate(staging_root.iterdir()):
                if index >= _STAGING_RECOVERY_MAX_ENTRIES:
                    raise RuntimeV2InstallError(
                        "runtime_staging_recovery_capacity_exceeded"
                    )
                entries.append(entry)
        except RuntimeV2InstallError:
            raise
        except OSError as exc:
            raise RuntimeV2InstallError("runtime_staging_recovery_failed") from exc
        for marker in entries:
            if not marker.name.startswith("runtime-v2-") or not marker.name.endswith(
                _STAGING_OWNER_SUFFIX
            ):
                continue
            stage = marker.with_name(marker.name[:-len(_STAGING_OWNER_SUFFIX)])
            try:
                metadata = marker.stat(follow_symlinks=False)
                if (
                    not stat.S_ISREG(metadata.st_mode)
                    or metadata.st_nlink != 1
                    or metadata.st_size != len(_STAGING_OWNER_CONTENT)
                    or marker.read_bytes() != _STAGING_OWNER_CONTENT
                ):
                    continue
                if stage.is_symlink():
                    continue
                if stage.exists():
                    stage_metadata = stage.stat(follow_symlinks=False)
                    if not stat.S_ISDIR(stage_metadata.st_mode):
                        continue
                    shutil.rmtree(stage)
                marker.unlink()
            except OSError as exc:
                raise RuntimeV2InstallError("runtime_staging_recovery_failed") from exc

    @staticmethod
    def _cleanup_owned_staging(stage: Path) -> None:
        marker = stage.with_name(f"{stage.name}{_STAGING_OWNER_SUFFIX}")
        if stage.exists() and stage.is_dir() and not stage.is_symlink():
            shutil.rmtree(stage, ignore_errors=True)
        if marker.exists() and marker.is_file() and not marker.is_symlink():
            with suppress(OSError):
                if (
                    marker.stat().st_nlink == 1
                    and marker.read_bytes() == _STAGING_OWNER_CONTENT
                ):
                    marker.unlink()

    @classmethod
    def _cleanup(cls, staging_paths: list[Path], committed: list[Path]) -> None:
        for path in reversed(committed):
            if path.exists() and path.is_dir() and not path.is_symlink():
                shutil.rmtree(path, ignore_errors=True)
        for path in reversed(staging_paths):
            cls._cleanup_owned_staging(path)
