"""Install verified managed Runtime packages with source-specific lifecycle policies."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path

from agent.inference.diffusers_install_host_policy import (
    DiffusersInstallHostPolicyError,
    validate_diffusers_install_host,
)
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

    def __init__(
        self,
        message: str,
        *,
        isolation_returncode: int | None = None,
        isolation_signal: str | None = None,
    ) -> None:
        super().__init__(message)
        self.isolation_returncode = isolation_returncode
        self.isolation_signal = isolation_signal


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
    inventory through atomic registry transactions. Most installer strategies remain
    inactive until their release-owned activation lifecycle is composed. The
    stable-diffusion.cpp native-release strategy is an explicit exception: it runs a
    bounded shell-free health and Wan-video capability probe before publication, then
    atomically activates the exact probed version. Python wheelhouse packages use
    bounded offline pip and metadata checks inside private staging before publication.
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

    def install_openvino_wheelhouse(
        self,
        *,
        candidate,
        release_set,
        wheelhouse_root: str | os.PathLike[str],
        checkpoint: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        """Install one exact OpenVINO PyPI wheelhouse into an inactive managed venv.

        This is a source-specific strategy inside the existing installer lifecycle:
        it reuses the install lock, private staging, publication marker, atomic
        directory rename, Registry transaction and crash recovery.
        """
        try:
            with managed_runtime_install_lock(self.app_state_root):
                return self._install_openvino_wheelhouse_locked(
                    candidate=candidate,
                    release_set=release_set,
                    wheelhouse_root=wheelhouse_root,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError("openvino_runtime_install_lock_unavailable") from exc

    def _install_openvino_wheelhouse_locked(
        self,
        *,
        candidate,
        release_set,
        wheelhouse_root: str | os.PathLike[str],
        checkpoint: Callable[[dict[str, object]], None] | None,
        cancelled: Callable[[], bool] | None,
    ) -> tuple[RuntimeRecord, ...]:
        from agent.inference.openvino_pypi_acquisition import OpenVinoPyPiReleaseSet
        from agent.inference.openvino_runtime_candidate import (
            OpenVinoDirectUpstreamCandidate,
            OpenVinoRuntimeCandidateError,
        )

        if (
            not isinstance(candidate, OpenVinoDirectUpstreamCandidate)
            or not isinstance(release_set, OpenVinoPyPiReleaseSet)
            or sys.implementation.name != "cpython"
            or f"{sys.version_info.major}.{sys.version_info.minor}" != candidate.python_version
            or candidate.python_version not in {"3.11", "3.12", "3.13", "3.14"}
        ):
            raise RuntimeV2InstallError("openvino_runtime_candidate_target_invalid")

        target = PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
        if (
            sys.platform != "darwin"
            or platform.machine().lower() not in {"arm64", "aarch64"}
        ):
            raise RuntimeV2InstallError("openvino_runtime_host_unsupported")

        wheelhouse = Path(wheelhouse_root).expanduser()
        if not wheelhouse.is_absolute() or wheelhouse.is_symlink() or not wheelhouse.is_dir():
            raise RuntimeV2InstallError("openvino_wheelhouse_root_unsafe")
        try:
            current = OpenVinoDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set,
                wheelhouse_root=wheelhouse,
                acquisition_result={
                    "wheelhouse_id": release_set.wheelhouse_fingerprint,
                    "byte_verification_status": "verified_against_pypi_release_metadata",
                    "trust_status": "pypi_release_metadata_only",
                    "publisher_identity_verified": False,
                    "signed_candidate_bound": False,
                    "installable": False,
                    "installation_status": "not_installed",
                },
            )
        except (OpenVinoRuntimeCandidateError, OSError, ValueError) as exc:
            raise RuntimeV2InstallError("openvino_wheelhouse_revalidation_failed") from exc
        if current != candidate or candidate.wheelhouse_id != release_set.wheelhouse_fingerprint:
            raise RuntimeV2InstallError("openvino_runtime_candidate_changed_before_install")

        required_roots = {"openvino", "openvino-genai", "openvino-tokenizers"}
        wheel_by_project = {wheel.project: wheel for wheel in release_set.wheels}
        if (
            len(wheel_by_project) != len(release_set.wheels)
            or not required_roots.issubset(wheel_by_project)
            or len(release_set.wheels) > 128
            or sum(wheel.size_bytes for wheel in release_set.wheels) > 1024 * 1024 * 1024
        ):
            raise RuntimeV2InstallError("openvino_wheelhouse_closure_invalid")

        def emit(stage: str, completed: int, total: int) -> None:
            if cancelled is not None:
                try:
                    if cancelled() is True:
                        raise RuntimeV2InstallError("runtime_install_cancelled")
                except RuntimeV2InstallError:
                    raise
                except Exception as exc:
                    raise RuntimeV2InstallError("runtime_cancellation_check_failed") from exc
            if checkpoint is not None:
                checkpoint({"stage": stage, "completed": completed, "total": total})

        if self.runtime_root.is_symlink() or (
            self.runtime_root.exists() and not self.runtime_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_install_root_unsafe")
        if not self.runtime_root.exists():
            self.runtime_root.mkdir(mode=0o700, parents=False)
        elif os.name != "nt" and self.runtime_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_install_root_permissions_rejected")

        staging_root = self.runtime_root / ".staging"
        if staging_root.is_symlink() or (
            staging_root.exists() and not staging_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_staging_root_symlink_rejected")
        if not staging_root.exists():
            staging_root.mkdir(mode=0o700)
        elif os.name != "nt" and staging_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_staging_root_permissions_rejected")

        registry = ManagedRuntimeRegistry(self.app_state_root)
        with managed_runtime_file_lock(self.app_state_root):
            self._recover_abandoned_publications(self.runtime_root, registry)
        self._recover_abandoned_staging(staging_root)
        existing = next(
            (
                record for record in registry.list()
                if record.runtime_id == "openvino"
                and record.target == target
                and record.version == wheel_by_project["openvino"].version
                and record.candidate_fingerprint == candidate.candidate_fingerprint
                and record.source_kind == "direct_upstream_pypi"
            ),
            None,
        )
        if existing is not None:
            installed_path = self.runtime_root / existing.package_directory
            if installed_path.is_dir() and not installed_path.is_symlink():
                return (existing,)
            raise RuntimeV2InstallError("openvino_registered_package_unavailable")

        stage = self._create_owned_staging(staging_root)
        committed = False
        final_dir: Path | None = None
        try:
            emit("staging", 0, len(release_set.wheels))
            wheel_paths: list[str] = []
            for index, wheel in enumerate(sorted(release_set.wheels, key=lambda item: item.project), start=1):
                emit("staging", index - 1, len(release_set.wheels))
                wheel_path = wheelhouse / release_set.wheelhouse_fingerprint / wheel.filename
                if wheel_path.is_symlink() or not wheel_path.is_file():
                    raise RuntimeV2InstallError("openvino_wheelhouse_artifact_unavailable")
                if wheel_path.stat().st_size != wheel.size_bytes:
                    raise RuntimeV2InstallError("openvino_wheelhouse_artifact_size_mismatch")
                digest = hashlib.sha256()
                with wheel_path.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                if digest.hexdigest() != wheel.sha256:
                    raise RuntimeV2InstallError("openvino_wheelhouse_artifact_digest_mismatch")
                wheel_paths.append(str(wheel_path))
                emit("staging", index, len(release_set.wheels))

            venv_root = stage / "venv"
            base_env = {
                "PATH": os.defpath,
                "HOME": str(stage),
                "TMPDIR": str(stage),
                "PIP_CONFIG_FILE": os.devnull,
                "PIP_NO_INDEX": "1",
                "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                "PYTHONNOUSERSITE": "1",
                "PYTHONPATH": "",
                "LC_ALL": "C",
            }
            self._run_openvino_command(
                [sys.executable, "-I", "-m", "venv", "--copies", str(venv_root)],
                env=base_env,
                timeout_seconds=180,
                cancelled=cancelled,
            )
            python_path = venv_root / "bin" / "python"
            if python_path.is_symlink() or not python_path.is_file():
                raise RuntimeV2InstallError("openvino_managed_python_unavailable")

            emit("installing", 0, len(wheel_paths))
            self._run_openvino_command(
                [
                    str(python_path), "-I", "-m", "pip", "install",
                    "--no-index", "--no-deps", "--only-binary=:all:",
                    "--no-cache-dir", "--disable-pip-version-check", "--no-input",
                    *wheel_paths,
                ],
                env={
                    **base_env,
                    "VIRTUAL_ENV": str(venv_root),
                    "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
                },
                timeout_seconds=600,
                cancelled=cancelled,
            )
            expected_versions = {
                wheel.project: wheel.version for wheel in release_set.wheels
            }
            self._run_openvino_command(
                [str(python_path), "-I", "-m", "pip", "check"],
                env={
                    **base_env,
                    "VIRTUAL_ENV": str(venv_root),
                    "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
                },
                timeout_seconds=60,
                cancelled=cancelled,
            )
            probe = (
                "import importlib.metadata as m; import openvino; import openvino_genai; "
                f"expected = {expected_versions!r}; "
                "actual = {name: m.version(name) for name in expected}; "
                "assert actual == expected, (actual, expected)"
            )
            emit("installing", len(wheel_paths), len(wheel_paths))
            self._run_openvino_command(
                [str(python_path), "-I", "-c", probe],
                env={
                    **base_env,
                    "VIRTUAL_ENV": str(venv_root),
                    "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
                },
                timeout_seconds=60,
                cancelled=cancelled,
            )

            total_bytes = 0
            entry_count = 0
            for root, directories, files in os.walk(stage, followlinks=False):
                for name in directories:
                    path = Path(root) / name
                    if path.is_symlink():
                        raise RuntimeV2InstallError("openvino_managed_environment_symlink_rejected")
                    entry_count += 1
                for name in files:
                    path = Path(root) / name
                    if path.is_symlink() or not path.is_file():
                        raise RuntimeV2InstallError("openvino_managed_environment_file_invalid")
                    total_bytes += path.stat().st_size
                    entry_count += 1
                    if total_bytes > 4 * 1024 * 1024 * 1024 or entry_count > 200000:
                        raise RuntimeV2InstallError("openvino_managed_environment_resource_limit")

            root_version = expected_versions["openvino"]
            package_directory = f"openvino-{root_version}-{candidate.candidate_fingerprint[:16]}"
            final_dir = self.runtime_root / package_directory
            record = RuntimeRecord(
                runtime_id="openvino",
                version=root_version,
                target=target,
                package_sha256=None,
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint=candidate.candidate_fingerprint,
                package_directory=package_directory,
                entrypoint="venv/bin/python",
                installed_at=datetime.now(UTC).isoformat(),
                active=False,
                installed_packages=tuple(sorted(expected_versions.items())),
                source_kind="direct_upstream_pypi",
                upstream_source="https://pypi.org",
                wheelhouse_fingerprint=candidate.wheelhouse_id,
                python_version=candidate.python_version,
            )
            if final_dir.exists() or final_dir.is_symlink():
                raise RuntimeV2InstallError("openvino_install_destination_conflict")
            self._mark_publication_owned(stage, record)
            self._fsync_package_tree(stage)
            emit("installing", 0, 1)
            os.replace(stage, final_dir)
            committed = True
            try:
                self._fsync_directory(self.runtime_root)
            except OSError as exc:
                raise RuntimeV2InstallError("openvino_package_publication_sync_failed") from exc

            with managed_runtime_file_lock(self.app_state_root):
                registry.register_many([record])
                self._remove_publication_marker(final_dir)
            with suppress(Exception):
                emit("complete", 1, 1)
            return (record,)
        except RuntimeV2InstallError:
            if (
                committed
                and final_dir is not None
                and not (final_dir / _PUBLICATION_OWNER_NAME).is_file()
            ):
                # A registry commit error can be ambiguous; the durable ownership
                # marker is intentionally retained for the next recovery pass.
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise
        except Exception as exc:
            if (
                committed
                and final_dir is not None
                and not (final_dir / _PUBLICATION_OWNER_NAME).is_file()
            ):
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise RuntimeV2InstallError("openvino_runtime_install_failed") from exc
        finally:
            if stage.exists() and not stage.is_symlink():
                with suppress(Exception):
                    shutil.rmtree(stage)

    def install_mlx_lm_wheelhouse(
        self,
        *,
        candidate,
        release_set,
        wheelhouse_root: str | os.PathLike[str],
        checkpoint: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        """Install one exact MLX-LM PyPI wheelhouse into an inactive managed venv.

        This is a source-specific strategy inside the existing installer lifecycle:
        it reuses the install lock, private staging, publication marker, atomic
        directory rename, Registry transaction and crash recovery.
        """
        try:
            with managed_runtime_install_lock(self.app_state_root):
                return self._install_mlx_lm_wheelhouse_locked(
                    candidate=candidate,
                    release_set=release_set,
                    wheelhouse_root=wheelhouse_root,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError("mlx_lm_runtime_install_lock_unavailable") from exc

    def _install_mlx_lm_wheelhouse_locked(
        self,
        *,
        candidate,
        release_set,
        wheelhouse_root: str | os.PathLike[str],
        checkpoint: Callable[[dict[str, object]], None] | None,
        cancelled: Callable[[], bool] | None,
    ) -> tuple[RuntimeRecord, ...]:
        from agent.inference.mlx_lm_pypi_acquisition import MlxLmPyPiReleaseSet
        from agent.inference.mlx_lm_runtime_candidate import (
            MlxLmDirectUpstreamCandidate,
            MlxLmRuntimeCandidateError,
        )

        if (
            not isinstance(candidate, MlxLmDirectUpstreamCandidate)
            or not isinstance(release_set, MlxLmPyPiReleaseSet)
            or sys.implementation.name != "cpython"
            or f"{sys.version_info.major}.{sys.version_info.minor}" != candidate.python_version
            or candidate.python_version not in {"3.11", "3.12", "3.13", "3.14"}
        ):
            raise RuntimeV2InstallError("mlx_lm_runtime_candidate_target_invalid")

        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        try:
            from packaging.version import Version
            mac_version = Version(platform.mac_ver()[0])
        except (TypeError, ValueError) as exc:
            raise RuntimeV2InstallError("mlx_lm_macos_version_unavailable") from exc
        from agent.inference.system_profiler import SystemProfiler
        if (
            sys.platform != "darwin"
            or platform.machine().lower() not in {"arm64", "aarch64"}
            or mac_version < Version("14.0")
            or not SystemProfiler._metal_support()
        ):
            raise RuntimeV2InstallError("mlx_lm_runtime_host_unsupported")

        wheelhouse = Path(wheelhouse_root).expanduser()
        if not wheelhouse.is_absolute() or wheelhouse.is_symlink() or not wheelhouse.is_dir():
            raise RuntimeV2InstallError("mlx_lm_wheelhouse_root_unsafe")
        try:
            current = MlxLmDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set,
                wheelhouse_root=wheelhouse,
                acquisition_result={
                    "wheelhouse_id": release_set.wheelhouse_fingerprint,
                    "byte_verification_status": "verified_against_pypi_release_metadata",
                    "trust_status": "pypi_release_metadata_only",
                    "publisher_identity_verified": False,
                    "signed_candidate_bound": False,
                    "installable": False,
                    "installation_status": "not_installed",
                },
            )
        except (MlxLmRuntimeCandidateError, OSError, ValueError) as exc:
            raise RuntimeV2InstallError("mlx_lm_wheelhouse_revalidation_failed") from exc
        if current != candidate or candidate.wheelhouse_id != release_set.wheelhouse_fingerprint:
            raise RuntimeV2InstallError("mlx_lm_runtime_candidate_changed_before_install")

        required_roots = {"mlx-lm"}
        wheel_by_project = {wheel.project: wheel for wheel in release_set.wheels}
        if (
            len(wheel_by_project) != len(release_set.wheels)
            or not required_roots.issubset(wheel_by_project)
            or len(release_set.wheels) > 128
            or sum(wheel.size_bytes for wheel in release_set.wheels) > 1024 * 1024 * 1024
        ):
            raise RuntimeV2InstallError("mlx_lm_wheelhouse_closure_invalid")

        def emit(stage: str, completed: int, total: int) -> None:
            if cancelled is not None:
                try:
                    if cancelled() is True:
                        raise RuntimeV2InstallError("runtime_install_cancelled")
                except RuntimeV2InstallError:
                    raise
                except Exception as exc:
                    raise RuntimeV2InstallError("runtime_cancellation_check_failed") from exc
            if checkpoint is not None:
                checkpoint({"stage": stage, "completed": completed, "total": total})

        if self.runtime_root.is_symlink() or (
            self.runtime_root.exists() and not self.runtime_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_install_root_unsafe")
        if not self.runtime_root.exists():
            self.runtime_root.mkdir(mode=0o700, parents=False)
        elif os.name != "nt" and self.runtime_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_install_root_permissions_rejected")

        staging_root = self.runtime_root / ".staging"
        if staging_root.is_symlink() or (
            staging_root.exists() and not staging_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_staging_root_symlink_rejected")
        if not staging_root.exists():
            staging_root.mkdir(mode=0o700)
        elif os.name != "nt" and staging_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_staging_root_permissions_rejected")

        registry = ManagedRuntimeRegistry(self.app_state_root)
        with managed_runtime_file_lock(self.app_state_root):
            self._recover_abandoned_publications(self.runtime_root, registry)
        self._recover_abandoned_staging(staging_root)
        existing = next(
            (
                record for record in registry.list()
                if record.runtime_id == "mlx-lm"
                and record.target == target
                and record.version == wheel_by_project["mlx-lm"].version
                and record.candidate_fingerprint == candidate.candidate_fingerprint
                and record.source_kind == "direct_upstream_pypi"
            ),
            None,
        )
        if existing is not None:
            installed_path = self.runtime_root / existing.package_directory
            if installed_path.is_dir() and not installed_path.is_symlink():
                return (existing,)

        stage = self._create_owned_staging(staging_root)
        committed = False
        final_dir: Path | None = None
        try:
            emit("staging", 0, len(release_set.wheels))
            wheel_paths: list[str] = []
            for index, wheel in enumerate(sorted(release_set.wheels, key=lambda item: item.project), start=1):
                emit("staging", index - 1, len(release_set.wheels))
                wheel_path = wheelhouse / release_set.wheelhouse_fingerprint / wheel.filename
                if wheel_path.is_symlink() or not wheel_path.is_file():
                    raise RuntimeV2InstallError("mlx_lm_wheelhouse_artifact_unavailable")
                if wheel_path.stat().st_size != wheel.size_bytes:
                    raise RuntimeV2InstallError("mlx_lm_wheelhouse_artifact_size_mismatch")
                digest = hashlib.sha256()
                with wheel_path.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                if digest.hexdigest() != wheel.sha256:
                    raise RuntimeV2InstallError("mlx_lm_wheelhouse_artifact_digest_mismatch")
                wheel_paths.append(str(wheel_path))
                emit("staging", index, len(release_set.wheels))

            venv_root = stage / "venv"
            base_env = {
                "PATH": os.defpath,
                "HOME": str(stage),
                "TMPDIR": str(stage),
                "PIP_CONFIG_FILE": os.devnull,
                "PIP_NO_INDEX": "1",
                "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                "PYTHONNOUSERSITE": "1",
                "PYTHONPATH": "",
                "LC_ALL": "C",
            }
            self._run_mlx_lm_command(
                [sys.executable, "-I", "-m", "venv", "--copies", str(venv_root)],
                env=base_env,
                timeout_seconds=180,
                cancelled=cancelled,
            )
            python_path = venv_root / "bin" / "python"
            if python_path.is_symlink() or not python_path.is_file():
                raise RuntimeV2InstallError("mlx_lm_managed_python_unavailable")

            emit("installing", 0, len(wheel_paths))
            self._run_mlx_lm_command(
                [
                    str(python_path), "-I", "-m", "pip", "install",
                    "--no-index", "--no-deps", "--only-binary=:all:",
                    "--no-cache-dir", "--disable-pip-version-check", "--no-input",
                    *wheel_paths,
                ],
                env={
                    **base_env,
                    "VIRTUAL_ENV": str(venv_root),
                    "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
                },
                timeout_seconds=600,
                cancelled=cancelled,
            )
            expected_versions = {
                wheel.project: wheel.version for wheel in release_set.wheels
            }
            self._run_mlx_lm_command(
                [str(python_path), "-I", "-m", "pip", "check"],
                env={
                    **base_env,
                    "VIRTUAL_ENV": str(venv_root),
                    "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
                },
                timeout_seconds=60,
                cancelled=cancelled,
            )
            probe = (
                "import importlib.metadata as m; import mlx; import mlx_lm; "
                f"expected = {expected_versions!r}; "
                "actual = {name: m.version(name) for name in expected}; "
                "assert actual == expected, (actual, expected)"
            )
            emit("installing", len(wheel_paths), len(wheel_paths))
            self._run_mlx_lm_command(
                [str(python_path), "-I", "-c", probe],
                env={
                    **base_env,
                    "VIRTUAL_ENV": str(venv_root),
                    "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
                },
                timeout_seconds=60,
                cancelled=cancelled,
            )

            total_bytes = 0
            entry_count = 0
            for root, directories, files in os.walk(stage, followlinks=False):
                for name in directories:
                    path = Path(root) / name
                    if path.is_symlink():
                        raise RuntimeV2InstallError("mlx_lm_managed_environment_symlink_rejected")
                    entry_count += 1
                for name in files:
                    path = Path(root) / name
                    if path.is_symlink() or not path.is_file():
                        raise RuntimeV2InstallError("mlx_lm_managed_environment_file_invalid")
                    total_bytes += path.stat().st_size
                    entry_count += 1
                    if total_bytes > 4 * 1024 * 1024 * 1024 or entry_count > 200000:
                        raise RuntimeV2InstallError("mlx_lm_managed_environment_resource_limit")

            root_version = expected_versions["mlx-lm"]
            package_directory = f"mlx-lm-{root_version}-{candidate.candidate_fingerprint[:16]}"
            final_dir = self.runtime_root / package_directory
            record = RuntimeRecord(
                runtime_id="mlx-lm",
                version=root_version,
                target=target,
                package_sha256=None,
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint=candidate.candidate_fingerprint,
                package_directory=package_directory,
                entrypoint="venv/bin/python",
                installed_at=datetime.now(UTC).isoformat(),
                active=False,
                installed_packages=tuple(sorted(expected_versions.items())),
                source_kind="direct_upstream_pypi",
                upstream_source="https://pypi.org",
                wheelhouse_fingerprint=candidate.wheelhouse_id,
                python_version=candidate.python_version,
            )
            if final_dir.exists() or final_dir.is_symlink():
                raise RuntimeV2InstallError("mlx_lm_install_destination_conflict")
            self._mark_publication_owned(stage, record)
            self._fsync_package_tree(stage)
            emit("installing", 0, 1)
            os.replace(stage, final_dir)
            committed = True
            try:
                self._fsync_directory(self.runtime_root)
            except OSError as exc:
                raise RuntimeV2InstallError("mlx_lm_package_publication_sync_failed") from exc

            with managed_runtime_file_lock(self.app_state_root):
                registry.register_many([record])
                self._remove_publication_marker(final_dir)
            with suppress(Exception):
                emit("complete", 1, 1)
            return (record,)
        except RuntimeV2InstallError:
            if (
                committed
                and final_dir is not None
                and not (final_dir / _PUBLICATION_OWNER_NAME).is_file()
            ):
                # A registry commit error can be ambiguous; the durable ownership
                # marker is intentionally retained for the next recovery pass.
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise
        except Exception as exc:
            if (
                committed
                and final_dir is not None
                and not (final_dir / _PUBLICATION_OWNER_NAME).is_file()
            ):
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise RuntimeV2InstallError("mlx_lm_runtime_install_failed") from exc
        finally:
            if stage.exists() and not stage.is_symlink():
                with suppress(Exception):
                    shutil.rmtree(stage)


    @staticmethod
    def _check_diffusers_install_cancelled(
        cancelled: Callable[[], bool] | None,
    ) -> None:
        """Check cancellation during long offline archive I/O without emitting progress."""
        if cancelled is None:
            return
        try:
            if cancelled() is True:
                raise RuntimeV2InstallError("runtime_install_cancelled")
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError(
                "runtime_cancellation_check_failed"
            ) from exc

    def install_diffusers_offline_bundle(
        self,
        *,
        candidate,
        archive_path: str | os.PathLike[str],
        checkpoint: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        """Install a transferred Diffusers ZIP through the managed inactive Runtime lifecycle."""
        try:
            with managed_runtime_install_lock(self.app_state_root):
                return self._install_diffusers_offline_bundle_locked(
                    candidate=candidate,
                    archive_path=archive_path,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_install_lock_unavailable"
            ) from exc

    def install_diffusers_offline_runtime_output(
        self,
        *,
        candidate,
        archive_path: str | os.PathLike[str],
        runtime_output,
        checkpoint: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        """Publish a validated Worker-built venv through the existing inactive Runtime transaction.

        The Worker has already run the fixed create/install/validate sequence in its
        inherited sandbox. This method does not execute package code: it re-verifies
        the source bundle, copies the exact manifest-bound output into Installer-owned
        private staging, fsyncs it, and uses the same atomic publication/Registry path.
        """
        try:
            with managed_runtime_install_lock(self.app_state_root):
                return self._install_diffusers_offline_runtime_output_locked(
                    candidate=candidate,
                    archive_path=archive_path,
                    runtime_output=runtime_output,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_output_install_lock_unavailable"
            ) from exc

    def install_diffusers_wheelhouse_runtime_output(
        self,
        *,
        candidate,
        release_set,
        wheelhouse_root: str | os.PathLike[str],
        runtime_output,
        checkpoint: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        """Publish a PyPI wheelhouse installed by the confined XPC Worker."""
        try:
            with managed_runtime_install_lock(self.app_state_root):
                return self._install_diffusers_wheelhouse_runtime_output_locked(
                    candidate=candidate,
                    release_set=release_set,
                    wheelhouse_root=wheelhouse_root,
                    runtime_output=runtime_output,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError(
                "diffusers_wheelhouse_runtime_output_install_lock_unavailable"
            ) from exc

    def _install_diffusers_wheelhouse_runtime_output_locked(
        self,
        *,
        candidate,
        release_set,
        wheelhouse_root: str | os.PathLike[str],
        runtime_output,
        checkpoint: Callable[[dict[str, object]], None] | None,
        cancelled: Callable[[], bool] | None,
    ) -> tuple[RuntimeRecord, ...]:
        from agent.inference.diffusers_offline_xpc_stage import (
            OfflineRuntimeXPCOutputResult,
        )
        from agent.inference.diffusers_pypi_acquisition import DiffusersPyPiReleaseSet
        from agent.inference.diffusers_runtime_candidate import (
            DiffusersDirectUpstreamCandidate,
            DiffusersRuntimeCandidateError,
        )
        from agent.inference.runtime_packages import PlatformTarget
        from agent.inference.runtime_registry import ManagedRuntimeRegistry
        from agent.inference.system_profiler import SystemProfiler

        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        if (
            not isinstance(candidate, DiffusersDirectUpstreamCandidate)
            or not isinstance(release_set, DiffusersPyPiReleaseSet)
            or not isinstance(runtime_output, OfflineRuntimeXPCOutputResult)
            or candidate.python_version != "3.14"
            or sys.implementation.name != "cpython"
            or f"{sys.version_info.major}.{sys.version_info.minor}" != candidate.python_version
            or sys.platform != "darwin"
            or platform.machine().lower() not in {"arm64", "aarch64"}
        ):
            raise RuntimeV2InstallError(
                "diffusers_wheelhouse_runtime_output_host_or_type_invalid"
            )
        if (
            runtime_output.bundle_fingerprint != candidate.wheelhouse_id
            or not isinstance(runtime_output.request_id, str)
            or not re.fullmatch(r"[0-9a-f]{32}", runtime_output.request_id)
            or not isinstance(runtime_output.stage_id, str)
            or not re.fullmatch(r"[0-9a-f]{32}", runtime_output.stage_id)
            or not isinstance(runtime_output.manifest_sha256, str)
            or not re.fullmatch(r"[0-9a-f]{64}", runtime_output.manifest_sha256)
            or type(runtime_output.entry_count) is not int
            or not 1 <= runtime_output.entry_count <= 50_000
            or type(runtime_output.total_bytes) is not int
            or not 0 <= runtime_output.total_bytes <= 8 * 1024**3
            or not isinstance(runtime_output.manifest_entries, tuple)
            or len(runtime_output.manifest_entries) != runtime_output.entry_count
        ):
            raise RuntimeV2InstallError(
                "diffusers_wheelhouse_runtime_output_identity_invalid"
            )
        try:
            from packaging.version import Version
            mac_version = Version(platform.mac_ver()[0])
        except (TypeError, ValueError) as exc:
            raise RuntimeV2InstallError(
                "diffusers_wheelhouse_runtime_output_host_unsupported"
            ) from exc
        if mac_version < Version("15.0") or not SystemProfiler._metal_support():
            raise RuntimeV2InstallError(
                "diffusers_wheelhouse_runtime_output_host_unsupported"
            )

        wheelhouse = Path(wheelhouse_root).expanduser()
        try:
            current = DiffusersDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set,
                wheelhouse_root=wheelhouse,
                acquisition_result={
                    "wheelhouse_id": release_set.wheelhouse_fingerprint,
                    "byte_verification_status": "verified_against_pypi_release_metadata",
                    "trust_status": "pypi_release_metadata_only",
                    "publisher_identity_verified": False,
                    "signed_candidate_bound": False,
                    "installable": False,
                    "installation_status": "not_installed",
                },
            )
        except (DiffusersRuntimeCandidateError, OSError, ValueError) as exc:
            raise RuntimeV2InstallError(
                "diffusers_wheelhouse_revalidation_failed"
            ) from exc
        if (
            current != candidate
            or candidate.wheelhouse_id != release_set.wheelhouse_fingerprint
        ):
            raise RuntimeV2InstallError(
                "diffusers_wheelhouse_candidate_changed_before_publication"
            )

        wheel_by_project = {wheel.project: wheel for wheel in release_set.wheels}
        required_roots = {"torch", "diffusers", "transformers", "accelerate"}
        if (
            len(wheel_by_project) != len(release_set.wheels)
            or not required_roots.issubset(wheel_by_project)
            or not 1 <= len(release_set.wheels) <= 128
            or sum(wheel.size_bytes for wheel in release_set.wheels) > 1024 * 1024 * 1024
        ):
            raise RuntimeV2InstallError("diffusers_wheelhouse_closure_invalid")
        expected_versions = {
            wheel.project: wheel.version for wheel in release_set.wheels
        }

        def emit(stage_name: str, completed: int, total: int) -> None:
            self._check_diffusers_install_cancelled(cancelled)
            if checkpoint is not None:
                checkpoint(
                    {"stage": stage_name, "completed": completed, "total": total}
                )

        source_root = runtime_output.runtime_path
        if (
            not isinstance(source_root, Path)
            or not source_root.is_absolute()
            or source_root.name != "venv"
            or source_root.parent.name != runtime_output.stage_id
            or source_root.parent.parent.name != "offline-runtime-output"
        ):
            raise RuntimeV2InstallError(
                "diffusers_wheelhouse_runtime_output_path_invalid"
            )

        if self.runtime_root.is_symlink() or (
            self.runtime_root.exists() and not self.runtime_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_install_root_unsafe")
        if not self.runtime_root.exists():
            self.runtime_root.mkdir(mode=0o700, parents=False)
        elif os.name != "nt" and self.runtime_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_install_root_permissions_rejected")

        staging_root = self.runtime_root / ".staging"
        if staging_root.is_symlink() or (
            staging_root.exists() and not staging_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_staging_root_symlink_rejected")
        if not staging_root.exists():
            staging_root.mkdir(mode=0o700)
        elif os.name != "nt" and staging_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_staging_root_permissions_rejected")

        registry = ManagedRuntimeRegistry(self.app_state_root)
        with managed_runtime_file_lock(self.app_state_root):
            self._recover_abandoned_publications(self.runtime_root, registry)
        self._recover_abandoned_staging(staging_root)
        existing = next(
            (
                record for record in registry.list()
                if record.runtime_id == "diffusers"
                and record.target == target
                and record.version == wheel_by_project["diffusers"].version
                and record.candidate_fingerprint == candidate.candidate_fingerprint
                and record.source_kind == "direct_upstream_pypi"
                and record.wheelhouse_fingerprint == candidate.wheelhouse_id
            ),
            None,
        )
        if existing is not None:
            installed_path = self.runtime_root / existing.package_directory
            if installed_path.is_dir() and not installed_path.is_symlink():
                return (existing,)

        stage = self._create_owned_staging(staging_root)
        try:
            emit("staging", 0, runtime_output.entry_count)
            venv_root = stage / "venv"
            self._copy_verified_worker_runtime_output(
                source_root,
                venv_root,
                runtime_output.manifest_entries,
                expected_entry_count=runtime_output.entry_count,
                expected_total_bytes=runtime_output.total_bytes,
                cancelled=cancelled,
            )
            python_path = venv_root / "bin" / "python"
            if python_path.is_symlink() or not python_path.is_file():
                raise RuntimeV2InstallError(
                    "diffusers_offline_managed_python_unavailable"
                )
            python_metadata = python_path.stat(follow_symlinks=False)
            if (
                not stat.S_ISREG(python_metadata.st_mode)
                or python_metadata.st_uid != os.geteuid()
                or python_metadata.st_nlink != 1
                or not stat.S_IMODE(python_metadata.st_mode) & 0o100
            ):
                raise RuntimeV2InstallError(
                    "diffusers_offline_managed_python_unavailable"
                )
            emit("staging", runtime_output.entry_count, runtime_output.entry_count)
            return self._publish_diffusers_runtime_stage(
                stage=stage,
                candidate=candidate,
                expected_versions=expected_versions,
                emit=emit,
                source_kind="direct_upstream_pypi",
                wheelhouse_fingerprint=candidate.wheelhouse_id,
                python_version=candidate.python_version,
            )
        except RuntimeV2InstallError:
            raise
        except (OSError, ValueError, TypeError) as exc:
            raise RuntimeV2InstallError(
                "diffusers_wheelhouse_runtime_output_copy_failed"
            ) from exc
        finally:
            self._cleanup_owned_staging(stage)

    def _install_diffusers_offline_runtime_output_locked(
        self,
        *,
        candidate,
        archive_path: str | os.PathLike[str],
        runtime_output,
        checkpoint: Callable[[dict[str, object]], None] | None,
        cancelled: Callable[[], bool] | None,
    ) -> tuple[RuntimeRecord, ...]:
        from agent.inference.diffusers_offline_bundle_candidate import (
            DiffusersOfflineRuntimeCandidate,
            DiffusersOfflineRuntimeCandidateError,
        )
        from agent.inference.diffusers_offline_bundle_verifier import (
            DiffusersOfflineBundleVerificationError,
            verify_diffusers_offline_bundle,
        )
        from agent.inference.diffusers_offline_xpc_stage import (
            OfflineRuntimeXPCOutputResult,
        )
        from agent.inference.system_profiler import SystemProfiler

        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        if (
            not isinstance(candidate, DiffusersOfflineRuntimeCandidate)
            or not isinstance(runtime_output, OfflineRuntimeXPCOutputResult)
            or sys.implementation.name != "cpython"
            or f"{sys.version_info.major}.{sys.version_info.minor}" != "3.14"
            or sys.platform != "darwin"
            or platform.machine().lower() not in {"arm64", "aarch64"}
        ):
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_output_host_or_type_invalid"
            )
        if (
            not isinstance(runtime_output.request_id, str)
            or not re.fullmatch(r"[0-9a-f]{32}", runtime_output.request_id)
            or not isinstance(runtime_output.stage_id, str)
            or not re.fullmatch(r"[0-9a-f]{32}", runtime_output.stage_id)
            or runtime_output.bundle_fingerprint != candidate.bundle_fingerprint
            or not re.fullmatch(r"[0-9a-f]{64}", runtime_output.manifest_sha256)
            or type(runtime_output.entry_count) is not int
            or type(runtime_output.total_bytes) is not int
            or not 1 <= runtime_output.entry_count <= 50_000
            or not 0 <= runtime_output.total_bytes <= 8 * 1024**3
            or not isinstance(runtime_output.manifest_entries, tuple)
            or len(runtime_output.manifest_entries) != runtime_output.entry_count
        ):
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_output_identity_invalid"
            )
        try:
            from packaging.version import Version
            mac_version = Version(platform.mac_ver()[0])
        except (TypeError, ValueError) as exc:
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_output_host_unsupported"
            ) from exc
        if mac_version < Version("15.0") or not SystemProfiler._metal_support():
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_output_host_unsupported"
            )

        try:
            verified = verify_diffusers_offline_bundle(
                archive_path,
                expected_archive_sha256=candidate.archive_sha256,
            )
            current = DiffusersOfflineRuntimeCandidate.from_verified_bundle(verified)
        except (
            DiffusersOfflineBundleVerificationError,
            DiffusersOfflineRuntimeCandidateError,
            OSError,
            ValueError,
        ) as exc:
            raise RuntimeV2InstallError(
                "diffusers_offline_bundle_revalidation_failed"
            ) from exc
        if (
            current != candidate
            or verified.archive_size_bytes != candidate.archive_size_bytes
            or verified.bundle_fingerprint != runtime_output.bundle_fingerprint
        ):
            raise RuntimeV2InstallError(
                "diffusers_offline_candidate_changed_before_install"
            )

        wheel_by_project = {wheel.project: wheel for wheel in verified.manifest.wheels}
        required_roots = {"torch", "diffusers", "transformers", "accelerate"}
        if (
            len(wheel_by_project) != len(verified.manifest.wheels)
            or not required_roots.issubset(wheel_by_project)
            or len(wheel_by_project) > 128
            or sum(wheel.size_bytes for wheel in verified.manifest.wheels)
            > 1024 * 1024 * 1024
        ):
            raise RuntimeV2InstallError("diffusers_offline_bundle_closure_invalid")

        expected_versions = {
            wheel.project: wheel.version for wheel in verified.manifest.wheels
        }

        def emit(stage_name: str, completed: int, total: int) -> None:
            self._check_diffusers_install_cancelled(cancelled)
            if checkpoint is not None:
                checkpoint(
                    {"stage": stage_name, "completed": completed, "total": total}
                )

        source_root = runtime_output.runtime_path
        if (
            not isinstance(source_root, Path)
            or not source_root.is_absolute()
            or source_root.name != "venv"
            or source_root.parent.name != runtime_output.stage_id
            or source_root.parent.parent.name != "offline-runtime-output"
        ):
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_output_path_invalid"
            )

        if self.runtime_root.is_symlink() or (
            self.runtime_root.exists() and not self.runtime_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_install_root_unsafe")
        if not self.runtime_root.exists():
            self.runtime_root.mkdir(mode=0o700, parents=False)
        elif os.name != "nt" and self.runtime_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_install_root_permissions_rejected")

        staging_root = self.runtime_root / ".staging"
        if staging_root.is_symlink() or (
            staging_root.exists() and not staging_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_staging_root_symlink_rejected")
        if not staging_root.exists():
            staging_root.mkdir(mode=0o700)
        elif os.name != "nt" and staging_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_staging_root_permissions_rejected")

        registry = ManagedRuntimeRegistry(self.app_state_root)
        with managed_runtime_file_lock(self.app_state_root):
            self._recover_abandoned_publications(self.runtime_root, registry)
        self._recover_abandoned_staging(staging_root)
        existing = next(
            (
                record for record in registry.list()
                if record.runtime_id == "diffusers"
                and record.target == target
                and record.version == wheel_by_project["diffusers"].version
                and record.candidate_fingerprint == candidate.candidate_fingerprint
                and record.source_kind == "offline_bundle"
                and record.bundle_sha256 == candidate.archive_sha256
            ),
            None,
        )
        if existing is not None:
            installed_path = self.runtime_root / existing.package_directory
            if installed_path.is_dir() and not installed_path.is_symlink():
                return (existing,)

        stage = self._create_owned_staging(staging_root)
        try:
            emit("staging", 0, runtime_output.entry_count)
            venv_root = stage / "venv"
            self._copy_verified_worker_runtime_output(
                source_root,
                venv_root,
                runtime_output.manifest_entries,
                expected_entry_count=runtime_output.entry_count,
                expected_total_bytes=runtime_output.total_bytes,
                cancelled=cancelled,
            )
            python_path = venv_root / "bin" / "python"
            if python_path.is_symlink() or not python_path.is_file():
                raise RuntimeV2InstallError(
                    "diffusers_offline_managed_python_unavailable"
                )
            python_metadata = python_path.stat(follow_symlinks=False)
            if (
                not stat.S_ISREG(python_metadata.st_mode)
                or python_metadata.st_uid != os.geteuid()
                or python_metadata.st_nlink != 1
                or not stat.S_IMODE(python_metadata.st_mode) & 0o100
            ):
                raise RuntimeV2InstallError(
                    "diffusers_offline_managed_python_unavailable"
                )
            emit("staging", runtime_output.entry_count, runtime_output.entry_count)
            return self._publish_diffusers_runtime_stage(
                stage=stage,
                candidate=candidate,
                expected_versions=expected_versions,
                emit=emit,
            )
        except RuntimeV2InstallError:
            raise
        except (OSError, ValueError, TypeError) as exc:
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_output_copy_failed"
            ) from exc
        finally:
            self._cleanup_owned_staging(stage)

    @classmethod
    def _copy_verified_worker_runtime_output(
        cls,
        source_root: Path,
        destination_root: Path,
        manifest_entries: tuple[tuple[str, str, int, int, str], ...],
        *,
        expected_entry_count: int,
        expected_total_bytes: int,
        cancelled: Callable[[], bool] | None,
    ) -> None:
        """Copy the exact manifest inventory using descriptor-relative no-follow I/O."""
        entries: dict[str, tuple[str, int, int, str]] = {}
        total_bytes = 0
        for item in manifest_entries:
            if not isinstance(item, tuple) or len(item) != 5:
                raise RuntimeV2InstallError(
                    "diffusers_offline_runtime_output_manifest_invalid"
                )
            path, kind, mode, size_bytes, digest = item
            if (
                not isinstance(path, str)
                or not path
                or path.startswith("/")
                or "\\" in path
                or len(path) > 1024
                or len(path.split("/")) > 64
                or any(
                    not part
                    or part in {".", ".."}
                    or len(part.encode("utf-8")) > 255
                    for part in path.split("/")
                )
                or kind not in {"directory", "file"}
                or type(mode) is not int
                or not 0 <= mode <= 0o777
                or mode & 0o7022
                or not mode & 0o400
                or type(size_bytes) is not int
                or size_bytes < 0
                or not isinstance(digest, str)
            ):
                raise RuntimeV2InstallError(
                    "diffusers_offline_runtime_output_manifest_invalid"
                )
            if kind == "directory":
                if size_bytes != 0 or digest != "" or mode & 0o500 != 0o500:
                    raise RuntimeV2InstallError(
                        "diffusers_offline_runtime_output_manifest_invalid"
                    )
            else:
                if (
                    not re.fullmatch(r"[0-9a-f]{64}", digest)
                    or size_bytes > 8 * 1024**3
                ):
                    raise RuntimeV2InstallError(
                        "diffusers_offline_runtime_output_manifest_invalid"
                    )
                total_bytes += size_bytes
            if path in entries:
                raise RuntimeV2InstallError(
                    "diffusers_offline_runtime_output_manifest_invalid"
                )
            entries[path] = (kind, mode, size_bytes, digest)
        if (
            len(entries) != expected_entry_count
            or total_bytes != expected_total_bytes
            or total_bytes > 8 * 1024**3
        ):
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_output_manifest_invalid"
            )
        for path, (kind, _mode, _size, _digest) in entries.items():
            parent = path.rpartition("/")[0]
            if parent and (
                parent not in entries or entries[parent][0] != "directory"
            ):
                raise RuntimeV2InstallError(
                    "diffusers_offline_runtime_output_manifest_invalid"
                )
        python_entry = entries.get("bin/python")
        if python_entry is None or python_entry[0] != "file" or not python_entry[1] & 0o100:
            raise RuntimeV2InstallError(
                "diffusers_offline_managed_python_unavailable"
            )

        source_root = Path(source_root)
        for directory in (source_root.parent.parent, source_root.parent, source_root):
            metadata = directory.stat(follow_symlinks=False)
            if (
                not stat.S_ISDIR(metadata.st_mode)
                or metadata.st_uid != os.geteuid()
                or stat.S_IMODE(metadata.st_mode) != 0o700
            ):
                raise RuntimeV2InstallError(
                    "diffusers_offline_runtime_output_directory_invalid"
                )

        directory_flag = getattr(os, "O_DIRECTORY", 0)
        nofollow_flag = getattr(os, "O_NOFOLLOW", 0)
        root_path_metadata = source_root.stat(follow_symlinks=False)
        source_fd = os.open(source_root, os.O_RDONLY | directory_flag | nofollow_flag)
        try:
            root_metadata = os.fstat(source_fd)
            if (
                not stat.S_ISDIR(root_path_metadata.st_mode)
                or root_path_metadata.st_uid != os.geteuid()
                or stat.S_IMODE(root_path_metadata.st_mode) != 0o700
                or root_metadata.st_dev != root_path_metadata.st_dev
                or root_metadata.st_ino != root_path_metadata.st_ino
                or root_metadata.st_mode != root_path_metadata.st_mode
                or root_metadata.st_uid != os.geteuid()
            ):
                raise RuntimeV2InstallError(
                    "diffusers_offline_runtime_output_directory_invalid"
                )
            destination_root.mkdir(mode=0o700)
            destination_fd = os.open(
                destination_root,
                os.O_RDONLY | directory_flag | nofollow_flag,
            )
            try:
                def copy_directory(
                    relative: str,
                    current_source_fd: int,
                    current_destination_fd: int,
                ) -> None:
                    before = os.fstat(current_source_fd)
                    prefix = f"{relative}/" if relative else ""
                    expected_children = {
                        path[len(prefix):].split("/", 1)[0]
                        for path in entries
                        if path.startswith(prefix)
                    }
                    actual_children = set(os.listdir(current_source_fd))
                    if actual_children != expected_children:
                        raise RuntimeV2InstallError(
                            "diffusers_offline_runtime_output_inventory_mismatch"
                        )
                    for name in sorted(expected_children):
                        child_path = f"{prefix}{name}"
                        kind, mode, size_bytes, digest = entries[child_path]
                        source_metadata = os.stat(
                            name,
                            dir_fd=current_source_fd,
                            follow_symlinks=False,
                        )
                        if (
                            source_metadata.st_uid != os.geteuid()
                            or stat.S_IMODE(source_metadata.st_mode) != mode
                        ):
                            raise RuntimeV2InstallError(
                                "diffusers_offline_runtime_output_metadata_mismatch"
                            )
                        if kind == "directory":
                            if not stat.S_ISDIR(source_metadata.st_mode):
                                raise RuntimeV2InstallError(
                                    "diffusers_offline_runtime_output_file_type_invalid"
                                )
                            child_source_fd = os.open(
                                name,
                                os.O_RDONLY | directory_flag | nofollow_flag,
                                dir_fd=current_source_fd,
                            )
                            child_opened_metadata = os.fstat(child_source_fd)
                            if (
                                child_opened_metadata.st_dev != source_metadata.st_dev
                                or child_opened_metadata.st_ino != source_metadata.st_ino
                                or child_opened_metadata.st_mode != source_metadata.st_mode
                                or child_opened_metadata.st_uid != source_metadata.st_uid
                            ):
                                os.close(child_source_fd)
                                raise RuntimeV2InstallError(
                                    "diffusers_offline_runtime_output_directory_changed"
                                )
                            os.mkdir(name, mode=0o700, dir_fd=current_destination_fd)
                            child_destination_fd = os.open(
                                name,
                                os.O_RDONLY | directory_flag | nofollow_flag,
                                dir_fd=current_destination_fd,
                            )
                            try:
                                copy_directory(
                                    child_path,
                                    child_source_fd,
                                    child_destination_fd,
                                )
                                os.fchmod(child_destination_fd, mode)
                                os.fsync(child_destination_fd)
                            finally:
                                os.close(child_destination_fd)
                                os.close(child_source_fd)
                        else:
                            if (
                                not stat.S_ISREG(source_metadata.st_mode)
                                or source_metadata.st_nlink != 1
                                or source_metadata.st_size != size_bytes
                            ):
                                raise RuntimeV2InstallError(
                                    "diffusers_offline_runtime_output_file_invalid"
                                )
                            source_file_fd = os.open(
                                name,
                                os.O_RDONLY | nofollow_flag,
                                dir_fd=current_source_fd,
                            )
                            destination_file_fd = -1
                            try:
                                opened_metadata = os.fstat(source_file_fd)
                                if (
                                    opened_metadata.st_dev != source_metadata.st_dev
                                    or opened_metadata.st_ino != source_metadata.st_ino
                                    or opened_metadata.st_size != size_bytes
                                    or opened_metadata.st_nlink != 1
                                    or opened_metadata.st_uid != os.geteuid()
                                    or opened_metadata.st_mode != source_metadata.st_mode
                                    or opened_metadata.st_mtime_ns != source_metadata.st_mtime_ns
                                    or opened_metadata.st_ctime_ns != source_metadata.st_ctime_ns
                                ):
                                    raise RuntimeV2InstallError(
                                        "diffusers_offline_runtime_output_file_changed"
                                    )
                                destination_file_fd = os.open(
                                    name,
                                    os.O_CREAT | os.O_EXCL | os.O_WRONLY | nofollow_flag,
                                    0o600,
                                    dir_fd=current_destination_fd,
                                )
                                digest_state = hashlib.sha256()
                                copied = 0
                                while chunk := os.read(source_file_fd, 1024 * 1024):
                                    cls._check_diffusers_install_cancelled(cancelled)
                                    copied += len(chunk)
                                    if copied > size_bytes:
                                        raise RuntimeV2InstallError(
                                            "diffusers_offline_runtime_output_file_size_mismatch"
                                        )
                                    digest_state.update(chunk)
                                    view = memoryview(chunk)
                                    while view:
                                        written = os.write(destination_file_fd, view)
                                        if written <= 0:
                                            raise OSError("runtime_output_short_write")
                                        view = view[written:]
                                after = os.fstat(source_file_fd)
                                if (
                                    copied != size_bytes
                                    or digest_state.hexdigest() != digest
                                    or after.st_dev != opened_metadata.st_dev
                                    or after.st_ino != opened_metadata.st_ino
                                    or after.st_size != opened_metadata.st_size
                                    or after.st_nlink != 1
                                    or after.st_uid != opened_metadata.st_uid
                                    or after.st_mode != opened_metadata.st_mode
                                    or after.st_mtime_ns != opened_metadata.st_mtime_ns
                                    or after.st_ctime_ns != opened_metadata.st_ctime_ns
                                ):
                                    raise RuntimeV2InstallError(
                                        "diffusers_offline_runtime_output_file_digest_mismatch"
                                    )
                                os.fchmod(destination_file_fd, mode)
                                os.fsync(destination_file_fd)
                            finally:
                                if destination_file_fd >= 0:
                                    os.close(destination_file_fd)
                                os.close(source_file_fd)
                    after = os.fstat(current_source_fd)
                    if (
                        after.st_dev != before.st_dev
                        or after.st_ino != before.st_ino
                        or after.st_mtime_ns != before.st_mtime_ns
                        or after.st_ctime_ns != before.st_ctime_ns
                    ):
                        raise RuntimeV2InstallError(
                            "diffusers_offline_runtime_output_directory_changed"
                        )
                    os.fsync(current_destination_fd)

                copy_directory("", source_fd, destination_fd)
                os.fchmod(destination_fd, 0o700)
                os.fsync(destination_fd)
            finally:
                os.close(destination_fd)
        finally:
            os.close(source_fd)

    def _publish_diffusers_runtime_stage(
        self,
        *,
        stage: Path,
        candidate,
        expected_versions: dict[str, str],
        emit: Callable[[str, int, int], None],
        source_kind: str = "offline_bundle",
        wheelhouse_fingerprint: str | None = None,
        python_version: str | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        root_version = expected_versions["diffusers"]
        package_directory = (
            f"diffusers-{root_version}-{candidate.candidate_fingerprint[:16]}"
        )
        final_dir = self.runtime_root / package_directory
        if source_kind == "offline_bundle":
            source_fields = {
                "bundle_fingerprint": candidate.bundle_fingerprint,
                "bundle_sha256": candidate.archive_sha256,
                "bundle_size_bytes": candidate.archive_size_bytes,
                "python_version": candidate.python_version,
            }
        elif source_kind == "direct_upstream_pypi":
            if (
                not isinstance(wheelhouse_fingerprint, str)
                or not re.fullmatch(r"[0-9a-f]{64}", wheelhouse_fingerprint)
                or not isinstance(python_version, str)
                or python_version != "3.14"
            ):
                raise RuntimeV2InstallError(
                    "diffusers_wheelhouse_runtime_output_provenance_invalid"
                )
            source_fields = {
                "upstream_source": "https://pypi.org",
                "wheelhouse_fingerprint": wheelhouse_fingerprint,
                "python_version": python_version,
            }
        else:
            raise RuntimeV2InstallError(
                "diffusers_runtime_publication_source_invalid"
            )
        record = RuntimeRecord(
            runtime_id="diffusers",
            version=root_version,
            target=target,
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=candidate.candidate_fingerprint,
            package_directory=package_directory,
            entrypoint="venv/bin/python",
            installed_at=datetime.now(UTC).isoformat(),
            active=False,
            installed_packages=tuple(sorted(expected_versions.items())),
            source_kind=source_kind,
            **source_fields,
        )
        if final_dir.exists() or final_dir.is_symlink():
            raise RuntimeV2InstallError(
                "diffusers_offline_install_destination_conflict"
            )
        committed = False
        try:
            self._mark_publication_owned(stage, record)
            self._fsync_package_tree(stage)
            emit("installing", 0, 1)
            os.replace(stage, final_dir)
            committed = True
            try:
                self._fsync_directory(self.runtime_root)
            except OSError as exc:
                raise RuntimeV2InstallError(
                    "diffusers_offline_package_publication_sync_failed"
                ) from exc
            with managed_runtime_file_lock(self.app_state_root):
                ManagedRuntimeRegistry(self.app_state_root).register_many([record])
                self._remove_publication_marker(final_dir)
            with suppress(Exception):
                emit("complete", 1, 1)
            return (record,)
        except RuntimeV2InstallError:
            if (
                committed
                and final_dir is not None
                and not (final_dir / _PUBLICATION_OWNER_NAME).is_file()
            ):
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise
        except Exception as exc:
            if (
                committed
                and final_dir is not None
                and not (final_dir / _PUBLICATION_OWNER_NAME).is_file()
            ):
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_install_failed"
            ) from exc

    def _install_diffusers_offline_bundle_locked(
        self,
        *,
        candidate,
        archive_path: str | os.PathLike[str],
        checkpoint: Callable[[dict[str, object]], None] | None,
        cancelled: Callable[[], bool] | None,
    ) -> tuple[RuntimeRecord, ...]:
        import zipfile

        from agent.inference.diffusers_offline_bundle_candidate import (
            DiffusersOfflineRuntimeCandidate,
            DiffusersOfflineRuntimeCandidateError,
        )
        from agent.inference.diffusers_offline_bundle_verifier import (
            DiffusersOfflineBundleVerificationError,
            verify_diffusers_offline_bundle,
        )
        from agent.inference.diffusers_offline_sandbox import (
            DiffusersOfflineIsolationError,
            DiffusersOfflineSandboxRunner,
        )
        from agent.inference.system_profiler import SystemProfiler

        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        if (
            not isinstance(candidate, DiffusersOfflineRuntimeCandidate)
            or sys.implementation.name != "cpython"
            or f"{sys.version_info.major}.{sys.version_info.minor}" != "3.14"
            or sys.platform != "darwin"
            or platform.machine().lower() not in {"arm64", "aarch64"}
        ):
            raise RuntimeV2InstallError("diffusers_offline_runtime_host_unsupported")
        try:
            from packaging.version import Version
            mac_version = Version(platform.mac_ver()[0])
        except (TypeError, ValueError) as exc:
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_macos_version_unavailable"
            ) from exc
        if mac_version < Version("15.0") or not SystemProfiler._metal_support():
            raise RuntimeV2InstallError("diffusers_offline_runtime_host_unsupported")

        try:
            verified = verify_diffusers_offline_bundle(
                archive_path,
                expected_archive_sha256=candidate.archive_sha256,
            )
            current = DiffusersOfflineRuntimeCandidate.from_verified_bundle(verified)
        except (
            DiffusersOfflineBundleVerificationError,
            DiffusersOfflineRuntimeCandidateError,
            OSError,
            ValueError,
        ) as exc:
            raise RuntimeV2InstallError(
                "diffusers_offline_bundle_revalidation_failed"
            ) from exc
        if current != candidate or verified.archive_size_bytes != candidate.archive_size_bytes:
            raise RuntimeV2InstallError(
                "diffusers_offline_candidate_changed_before_install"
            )

        wheel_by_project = {wheel.project: wheel for wheel in verified.manifest.wheels}
        required_roots = {"torch", "diffusers", "transformers", "accelerate"}
        if (
            len(wheel_by_project) != len(verified.manifest.wheels)
            or not required_roots.issubset(wheel_by_project)
            or len(wheel_by_project) > 128
            or sum(wheel.size_bytes for wheel in verified.manifest.wheels)
            > 1024 * 1024 * 1024
        ):
            raise RuntimeV2InstallError("diffusers_offline_bundle_closure_invalid")

        def emit(stage_name: str, completed: int, total: int) -> None:
            self._check_diffusers_install_cancelled(cancelled)
            if checkpoint is not None:
                checkpoint(
                    {"stage": stage_name, "completed": completed, "total": total}
                )

        if self.runtime_root.is_symlink() or (
            self.runtime_root.exists() and not self.runtime_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_install_root_unsafe")
        if not self.runtime_root.exists():
            self.runtime_root.mkdir(mode=0o700, parents=False)
        elif os.name != "nt" and self.runtime_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_install_root_permissions_rejected")

        staging_root = self.runtime_root / ".staging"
        if staging_root.is_symlink() or (
            staging_root.exists() and not staging_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_staging_root_symlink_rejected")
        if not staging_root.exists():
            staging_root.mkdir(mode=0o700)
        elif os.name != "nt" and staging_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_staging_root_permissions_rejected")

        registry = ManagedRuntimeRegistry(self.app_state_root)
        with managed_runtime_file_lock(self.app_state_root):
            self._recover_abandoned_publications(self.runtime_root, registry)
        self._recover_abandoned_staging(staging_root)
        existing = next(
            (
                record for record in registry.list()
                if record.runtime_id == "diffusers"
                and record.target == target
                and record.version == wheel_by_project["diffusers"].version
                and record.candidate_fingerprint == candidate.candidate_fingerprint
                and record.source_kind == "offline_bundle"
                and record.bundle_sha256 == candidate.archive_sha256
            ),
            None,
        )
        if existing is not None:
            installed_path = self.runtime_root / existing.package_directory
            if installed_path.is_dir() and not installed_path.is_symlink():
                return (existing,)

        stage = self._create_owned_staging(staging_root)
        try:
            emit("staging", 0, len(verified.manifest.wheels))
            # The preflight executes only a system-owned no-op. No wheel bytes are
            # extracted and no package-controlled code runs before it succeeds.
            try:
                DiffusersOfflineSandboxRunner.preflight(stage)
            except DiffusersOfflineIsolationError as exc:
                raise RuntimeV2InstallError(
                    str(exc),
                    isolation_returncode=exc.returncode,
                    isolation_signal=exc.signal_name,
                ) from exc

            wheel_root = stage / "wheels"
            wheel_root.mkdir(mode=0o700)
            archive_file = Path(archive_path).expanduser()
            try:
                descriptor = os.open(
                    archive_file,
                    os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
                )
            except OSError as exc:
                raise RuntimeV2InstallError(
                    "diffusers_offline_archive_open_failed"
                ) from exc
            try:
                with os.fdopen(descriptor, "rb") as archive_stream:
                    archive_metadata = os.fstat(archive_stream.fileno())
                    if (
                        not stat.S_ISREG(archive_metadata.st_mode)
                        or archive_metadata.st_nlink != 1
                        or archive_metadata.st_size != candidate.archive_size_bytes
                    ):
                        raise RuntimeV2InstallError(
                            "diffusers_offline_archive_identity_changed"
                        )
                    archive_digest = hashlib.sha256()
                    for chunk in iter(
                        lambda: archive_stream.read(1024 * 1024), b""
                    ):
                        self._check_diffusers_install_cancelled(cancelled)
                        archive_digest.update(chunk)
                    if archive_digest.hexdigest() != candidate.archive_sha256:
                        raise RuntimeV2InstallError(
                            "diffusers_offline_archive_identity_changed"
                        )
                    archive_stream.seek(0)
                    try:
                        with zipfile.ZipFile(archive_stream, "r") as archive:
                            wheel_paths: list[str] = []
                            for index, wheel in enumerate(
                                sorted(
                                    verified.manifest.wheels,
                                    key=lambda item: item.project,
                                ),
                                start=1,
                            ):
                                emit("staging", index - 1, len(verified.manifest.wheels))
                                destination = wheel_root / wheel.filename
                                try:
                                    wheel_fd = os.open(
                                        destination,
                                        os.O_CREAT
                                        | os.O_EXCL
                                        | os.O_WRONLY
                                        | getattr(os, "O_NOFOLLOW", 0),
                                        0o600,
                                    )
                                except OSError as exc:
                                    raise RuntimeV2InstallError(
                                        "diffusers_offline_wheel_staging_failed"
                                    ) from exc
                                digest = hashlib.sha256()
                                written = 0
                                try:
                                    with os.fdopen(wheel_fd, "wb") as output:
                                        with archive.open(
                                            f"wheels/{wheel.filename}", "r"
                                        ) as source:
                                            while chunk := source.read(1024 * 1024):
                                                self._check_diffusers_install_cancelled(cancelled)
                                                written += len(chunk)
                                                if written > wheel.size_bytes:
                                                    raise RuntimeV2InstallError(
                                                        "diffusers_offline_wheel_size_mismatch"
                                                    )
                                                digest.update(chunk)
                                                output.write(chunk)
                                        output.flush()
                                        os.fsync(output.fileno())
                                except RuntimeV2InstallError:
                                    raise
                                except (OSError, KeyError, zipfile.BadZipFile) as exc:
                                    raise RuntimeV2InstallError(
                                        "diffusers_offline_wheel_extract_failed"
                                    ) from exc
                                if (
                                    written != wheel.size_bytes
                                    or digest.hexdigest() != wheel.sha256
                                ):
                                    raise RuntimeV2InstallError(
                                        "diffusers_offline_wheel_digest_mismatch"
                                    )
                                wheel_paths.append(str(destination))
                                emit("staging", index, len(verified.manifest.wheels))
                    except (OSError, zipfile.BadZipFile) as exc:
                        raise RuntimeV2InstallError(
                            "diffusers_offline_archive_read_failed"
                        ) from exc
            finally:
                # fdopen owns and closes the descriptor after it is created.
                pass

            venv_root = stage / "venv"
            base_env = {
                "PATH": os.defpath,
                "HOME": str(stage),
                "TMPDIR": str(stage),
                "PIP_CONFIG_FILE": os.devnull,
                "PIP_NO_INDEX": "1",
                "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                "PYTHONNOUSERSITE": "1",
                "PYTHONPATH": "",
                "LC_ALL": "C",
            }

            def run_sandboxed(
                command: list[str],
                *,
                environment: dict[str, str],
                timeout_seconds: int,
            ) -> None:
                try:
                    DiffusersOfflineSandboxRunner.run(
                        command,
                        stage_root=stage,
                        env=environment,
                        timeout_seconds=timeout_seconds,
                        cancelled=cancelled,
                    )
                except DiffusersOfflineIsolationError as exc:
                    reason = str(exc)
                    if reason == "diffusers_offline_isolation_cancelled":
                        raise RuntimeV2InstallError("runtime_install_cancelled") from exc
                    if reason == "diffusers_offline_isolation_cancellation_check_failed":
                        raise RuntimeV2InstallError(
                            "runtime_cancellation_check_failed"
                        ) from exc
                    raise RuntimeV2InstallError(
                        reason,
                        isolation_returncode=exc.returncode,
                        isolation_signal=exc.signal_name,
                    ) from exc

            base_python = self._diffusers_base_python()
            run_sandboxed(
                [str(base_python), "-I", "-m", "venv", "--copies", str(venv_root)],
                environment=base_env,
                timeout_seconds=180,
            )
            python_path = venv_root / "bin" / "python"
            if python_path.is_symlink() or not python_path.is_file():
                raise RuntimeV2InstallError(
                    "diffusers_offline_managed_python_unavailable"
                )

            install_env = {
                **base_env,
                "VIRTUAL_ENV": str(venv_root),
                "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
            }
            run_sandboxed(
                [
                    str(python_path), "-I", "-m", "pip", "install",
                    "--no-index", "--no-deps", "--only-binary=:all:",
                    "--no-cache-dir", "--disable-pip-version-check", "--no-input",
                    *wheel_paths,
                ],
                environment=install_env,
                timeout_seconds=600,
            )
            expected_versions = {
                wheel.project: wheel.version for wheel in verified.manifest.wheels
            }
            run_sandboxed(
                [str(python_path), "-I", "-m", "pip", "check"],
                environment=install_env,
                timeout_seconds=120,
            )
            probe = (
                "import importlib.metadata as metadata; "
                "import torch, diffusers, transformers, accelerate; "
                "from diffusers import CogVideoXPipeline; "
                "from diffusers.utils import export_to_video; "
                f"expected = {expected_versions!r}; "
                "actual = {name: metadata.version(name) for name in expected}; "
                "assert actual == expected, (actual, expected); "
                "assert torch.backends.mps.is_built(); "
                "assert torch.backends.mps.is_available(); "
                "assert CogVideoXPipeline is not None and callable(export_to_video)"
            )
            emit("installing", len(wheel_paths), len(wheel_paths))
            run_sandboxed(
                [str(python_path), "-I", "-c", probe],
                environment=install_env,
                timeout_seconds=180,
            )

            total_bytes = 0
            entry_count = 0
            for root, directories, files in os.walk(stage, followlinks=False):
                for name in directories:
                    path = Path(root) / name
                    if path.is_symlink():
                        raise RuntimeV2InstallError(
                            "diffusers_offline_environment_symlink_rejected"
                        )
                    entry_count += 1
                for name in files:
                    path = Path(root) / name
                    if path.is_symlink() or not path.is_file():
                        raise RuntimeV2InstallError(
                            "diffusers_offline_environment_file_invalid"
                        )
                    total_bytes += path.stat().st_size
                    entry_count += 1
                    if total_bytes > 4 * 1024**3 or entry_count > 200_000:
                        raise RuntimeV2InstallError(
                            "diffusers_offline_environment_resource_limit"
                        )

            return self._publish_diffusers_runtime_stage(
                stage=stage,
                candidate=candidate,
                expected_versions=expected_versions,
                emit=emit,
            )
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError(
                "diffusers_offline_runtime_install_failed"
            ) from exc
        finally:
            self._cleanup_owned_staging(stage)

    def install_diffusers_wheelhouse(
        self,
        *,
        candidate,
        release_set,
        wheelhouse_root: str | os.PathLike[str],
        checkpoint: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        """Install one exact Diffusers PyPI wheelhouse into an inactive managed venv.

        This is a source-specific strategy inside the existing installer lifecycle:
        it reuses the install lock, private staging, publication marker, atomic
        directory rename, Registry transaction and crash recovery.
        """
        try:
            with managed_runtime_install_lock(self.app_state_root):
                return self._install_diffusers_wheelhouse_locked(
                    candidate=candidate,
                    release_set=release_set,
                    wheelhouse_root=wheelhouse_root,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError("diffusers_runtime_install_lock_unavailable") from exc

    def _install_diffusers_wheelhouse_locked(
        self,
        *,
        candidate,
        release_set,
        wheelhouse_root: str | os.PathLike[str],
        checkpoint: Callable[[dict[str, object]], None] | None,
        cancelled: Callable[[], bool] | None,
    ) -> tuple[RuntimeRecord, ...]:
        from agent.inference.diffusers_pypi_acquisition import DiffusersPyPiReleaseSet
        from agent.inference.diffusers_runtime_candidate import (
            DiffusersDirectUpstreamCandidate,
            DiffusersRuntimeCandidateError,
        )

        if (
            not isinstance(candidate, DiffusersDirectUpstreamCandidate)
            or not isinstance(release_set, DiffusersPyPiReleaseSet)
            or sys.implementation.name != "cpython"
            or f"{sys.version_info.major}.{sys.version_info.minor}" != candidate.python_version
            or candidate.python_version not in {"3.11", "3.12", "3.13", "3.14"}
        ):
            raise RuntimeV2InstallError("diffusers_runtime_candidate_target_invalid")

        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        try:
            from packaging.version import Version
            mac_version = Version(platform.mac_ver()[0])
        except (TypeError, ValueError) as exc:
            raise RuntimeV2InstallError("diffusers_macos_version_unavailable") from exc
        from agent.inference.system_profiler import SystemProfiler
        if (
            sys.platform != "darwin"
            or platform.machine().lower() not in {"arm64", "aarch64"}
            or mac_version < Version("15.0")
            or not SystemProfiler._metal_support()
        ):
            raise RuntimeV2InstallError("diffusers_runtime_host_unsupported")

        wheelhouse = Path(wheelhouse_root).expanduser()
        if not wheelhouse.is_absolute() or wheelhouse.is_symlink() or not wheelhouse.is_dir():
            raise RuntimeV2InstallError("diffusers_wheelhouse_root_unsafe")
        try:
            current = DiffusersDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set,
                wheelhouse_root=wheelhouse,
                acquisition_result={
                    "wheelhouse_id": release_set.wheelhouse_fingerprint,
                    "byte_verification_status": "verified_against_pypi_release_metadata",
                    "trust_status": "pypi_release_metadata_only",
                    "publisher_identity_verified": False,
                    "signed_candidate_bound": False,
                    "installable": False,
                    "installation_status": "not_installed",
                },
            )
        except (DiffusersRuntimeCandidateError, OSError, ValueError) as exc:
            raise RuntimeV2InstallError("diffusers_wheelhouse_revalidation_failed") from exc
        if current != candidate or candidate.wheelhouse_id != release_set.wheelhouse_fingerprint:
            raise RuntimeV2InstallError("diffusers_runtime_candidate_changed_before_install")

        required_roots = {"torch", "diffusers", "transformers", "accelerate"}
        wheel_by_project = {wheel.project: wheel for wheel in release_set.wheels}
        if (
            len(wheel_by_project) != len(release_set.wheels)
            or not required_roots.issubset(wheel_by_project)
            or len(release_set.wheels) > 128
            or sum(wheel.size_bytes for wheel in release_set.wheels) > 1024 * 1024 * 1024
        ):
            raise RuntimeV2InstallError("diffusers_wheelhouse_closure_invalid")

        def emit(stage: str, completed: int, total: int) -> None:
            if cancelled is not None:
                try:
                    if cancelled() is True:
                        raise RuntimeV2InstallError("runtime_install_cancelled")
                except RuntimeV2InstallError:
                    raise
                except Exception as exc:
                    raise RuntimeV2InstallError("runtime_cancellation_check_failed") from exc
            if checkpoint is not None:
                checkpoint({"stage": stage, "completed": completed, "total": total})

        if self.runtime_root.is_symlink() or (
            self.runtime_root.exists() and not self.runtime_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_install_root_unsafe")
        if not self.runtime_root.exists():
            self.runtime_root.mkdir(mode=0o700, parents=False)
        elif os.name != "nt" and self.runtime_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_install_root_permissions_rejected")

        staging_root = self.runtime_root / ".staging"
        if staging_root.is_symlink() or (
            staging_root.exists() and not staging_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_staging_root_symlink_rejected")
        if not staging_root.exists():
            staging_root.mkdir(mode=0o700)
        elif os.name != "nt" and staging_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_staging_root_permissions_rejected")

        registry = ManagedRuntimeRegistry(self.app_state_root)
        with managed_runtime_file_lock(self.app_state_root):
            self._recover_abandoned_publications(self.runtime_root, registry)
        self._recover_abandoned_staging(staging_root)
        existing = next(
            (
                record for record in registry.list()
                if record.runtime_id == "diffusers"
                and record.target == target
                and record.version == wheel_by_project["diffusers"].version
                and record.candidate_fingerprint == candidate.candidate_fingerprint
                and record.source_kind == "direct_upstream_pypi"
            ),
            None,
        )
        if existing is not None:
            installed_path = self.runtime_root / existing.package_directory
            if installed_path.is_dir() and not installed_path.is_symlink():
                return (existing,)

        stage = self._create_owned_staging(staging_root)
        committed = False
        final_dir: Path | None = None
        try:
            emit("staging", 0, len(release_set.wheels))
            wheel_paths: list[str] = []
            for index, wheel in enumerate(sorted(release_set.wheels, key=lambda item: item.project), start=1):
                emit("staging", index - 1, len(release_set.wheels))
                wheel_path = wheelhouse / release_set.wheelhouse_fingerprint / wheel.filename
                if wheel_path.is_symlink() or not wheel_path.is_file():
                    raise RuntimeV2InstallError("diffusers_wheelhouse_artifact_unavailable")
                if wheel_path.stat().st_size != wheel.size_bytes:
                    raise RuntimeV2InstallError("diffusers_wheelhouse_artifact_size_mismatch")
                digest = hashlib.sha256()
                with wheel_path.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                if digest.hexdigest() != wheel.sha256:
                    raise RuntimeV2InstallError("diffusers_wheelhouse_artifact_digest_mismatch")
                wheel_paths.append(str(wheel_path))
                emit("staging", index, len(release_set.wheels))

            venv_root = stage / "venv"
            base_env = {
                "PATH": os.defpath,
                "HOME": str(stage),
                "TMPDIR": str(stage),
                "PIP_CONFIG_FILE": os.devnull,
                "PIP_NO_INDEX": "1",
                "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                "PYTHONNOUSERSITE": "1",
                "PYTHONPATH": "",
                "LC_ALL": "C",
            }
            self._run_diffusers_command(
                [sys.executable, "-I", "-m", "venv", "--copies", str(venv_root)],
                env=base_env,
                timeout_seconds=180,
                cancelled=cancelled,
            )
            python_path = venv_root / "bin" / "python"
            if python_path.is_symlink() or not python_path.is_file():
                raise RuntimeV2InstallError("diffusers_managed_python_unavailable")

            emit("installing", 0, len(wheel_paths))
            self._run_diffusers_command(
                [
                    str(python_path), "-I", "-m", "pip", "install",
                    "--no-index", "--no-deps", "--only-binary=:all:",
                    "--no-cache-dir", "--disable-pip-version-check", "--no-input",
                    *wheel_paths,
                ],
                env={
                    **base_env,
                    "VIRTUAL_ENV": str(venv_root),
                    "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
                },
                timeout_seconds=600,
                cancelled=cancelled,
            )
            expected_versions = {
                wheel.project: wheel.version for wheel in release_set.wheels
            }
            self._run_diffusers_command(
                [str(python_path), "-I", "-m", "pip", "check"],
                env={
                    **base_env,
                    "VIRTUAL_ENV": str(venv_root),
                    "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
                },
                timeout_seconds=60,
                cancelled=cancelled,
            )
            probe = (
                "import importlib.metadata as m; "
                "import torch, diffusers, transformers, accelerate; "
                "from diffusers import CogVideoXPipeline; "
                "from diffusers.utils import export_to_video; "
                f"expected = {expected_versions!r}; "
                "actual = {name: m.version(name) for name in expected}; "
                "assert actual == expected, (actual, expected); "
                "assert torch.backends.mps.is_available(); "
                "assert callable(export_to_video) and CogVideoXPipeline is not None"
            )
            emit("installing", len(wheel_paths), len(wheel_paths))
            self._run_diffusers_command(
                [str(python_path), "-I", "-c", probe],
                env={
                    **base_env,
                    "VIRTUAL_ENV": str(venv_root),
                    "PATH": str(venv_root / "bin") + os.pathsep + os.defpath,
                },
                timeout_seconds=60,
                cancelled=cancelled,
            )

            total_bytes = 0
            entry_count = 0
            for root, directories, files in os.walk(stage, followlinks=False):
                for name in directories:
                    path = Path(root) / name
                    if path.is_symlink():
                        raise RuntimeV2InstallError("diffusers_managed_environment_symlink_rejected")
                    entry_count += 1
                for name in files:
                    path = Path(root) / name
                    if path.is_symlink() or not path.is_file():
                        raise RuntimeV2InstallError("diffusers_managed_environment_file_invalid")
                    total_bytes += path.stat().st_size
                    entry_count += 1
                    if total_bytes > 4 * 1024 * 1024 * 1024 or entry_count > 200000:
                        raise RuntimeV2InstallError("diffusers_managed_environment_resource_limit")

            root_version = expected_versions["diffusers"]
            package_directory = f"diffusers-{root_version}-{candidate.candidate_fingerprint[:16]}"
            final_dir = self.runtime_root / package_directory
            record = RuntimeRecord(
                runtime_id="diffusers",
                version=root_version,
                target=target,
                package_sha256=None,
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint=candidate.candidate_fingerprint,
                package_directory=package_directory,
                entrypoint="venv/bin/python",
                installed_at=datetime.now(UTC).isoformat(),
                active=False,
                installed_packages=tuple(sorted(expected_versions.items())),
                source_kind="direct_upstream_pypi",
                upstream_source="https://pypi.org",
                wheelhouse_fingerprint=candidate.wheelhouse_id,
                python_version=candidate.python_version,
            )
            if final_dir.exists() or final_dir.is_symlink():
                raise RuntimeV2InstallError("diffusers_install_destination_conflict")
            self._mark_publication_owned(stage, record)
            self._fsync_package_tree(stage)
            emit("installing", 0, 1)
            os.replace(stage, final_dir)
            committed = True
            try:
                self._fsync_directory(self.runtime_root)
            except OSError as exc:
                raise RuntimeV2InstallError("diffusers_package_publication_sync_failed") from exc

            with managed_runtime_file_lock(self.app_state_root):
                registry.register_many([record])
                self._remove_publication_marker(final_dir)
            with suppress(Exception):
                emit("complete", 1, 1)
            return (record,)
        except RuntimeV2InstallError:
            if (
                committed
                and final_dir is not None
                and not (final_dir / _PUBLICATION_OWNER_NAME).is_file()
            ):
                # A registry commit error can be ambiguous; the durable ownership
                # marker is intentionally retained for the next recovery pass.
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise
        except Exception as exc:
            if (
                committed
                and final_dir is not None
                and not (final_dir / _PUBLICATION_OWNER_NAME).is_file()
            ):
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise RuntimeV2InstallError("diffusers_runtime_install_failed") from exc
        finally:
            if stage.exists() and not stage.is_symlink():
                with suppress(Exception):
                    shutil.rmtree(stage)


    def install_llama_cpp_release(
        self,
        *,
        review,
        asset,
        download_result: dict[str, object],
        checkpoint: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        """Install, probe and automatically activate one approved video Runtime.

        Publication remains transactional. The Runtime is not registered or
        activated unless its exact executable passes the bounded, shell-free
        health and Wan video capability probe.
        """
        try:
            with managed_runtime_install_lock(self.app_state_root):
                return self._install_llama_cpp_release_locked(
                    review=review,
                    asset=asset,
                    download_result=download_result,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError("llama_cpp_runtime_install_lock_unavailable") from exc

    def _install_llama_cpp_release_locked(
        self,
        *,
        review,
        asset,
        download_result: dict[str, object],
        checkpoint: Callable[[dict[str, object]], None] | None,
        cancelled: Callable[[], bool] | None,
    ) -> tuple[RuntimeRecord, ...]:
        import platform as host_platform
        import sys

        from agent.inference.llama_cpp_archive import (
            LlamaCppArchiveError,
            extract_llama_cpp_archive,
        )
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
            UpstreamRuntimeProvenance,
            UpstreamRuntimeProvenanceError,
        )
        from agent.inference.system_profiler import SystemProfiler

        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        if (
            not isinstance(review, OfficialRuntimeReleaseReview)
            or not isinstance(asset, OfficialReleaseAsset)
            or review.asset != asset
            or asset.repository != "ggml-org/llama.cpp"
            or (asset.target_os, asset.target_architecture) != ("darwin", "arm64")
            or sys.platform != "darwin"
            or host_platform.machine().lower() not in {"arm64", "aarch64"}
            or not SystemProfiler._metal_support()
        ):
            raise RuntimeV2InstallError("llama_cpp_runtime_target_or_review_invalid")
        try:
            provenance = UpstreamRuntimeProvenance.from_download(asset, download_result)
        except (UpstreamRuntimeProvenanceError, OSError, ValueError) as exc:
            raise RuntimeV2InstallError("llama_cpp_release_provenance_invalid") from exc

        def emit(stage_name: str, completed: int, total: int) -> None:
            if callable(cancelled):
                try:
                    if cancelled() is True:
                        raise RuntimeV2InstallError("runtime_install_cancelled")
                except RuntimeV2InstallError:
                    raise
                except Exception as exc:
                    raise RuntimeV2InstallError("runtime_cancellation_check_failed") from exc
            if callable(checkpoint):
                checkpoint({"stage": stage_name, "completed": completed, "total": total})

        if self.runtime_root.is_symlink() or (
            self.runtime_root.exists() and not self.runtime_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_install_root_unsafe")
        if not self.runtime_root.exists():
            self.runtime_root.mkdir(mode=0o700, parents=False)
        elif os.name != "nt" and self.runtime_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_install_root_permissions_rejected")

        staging_root = self.runtime_root / ".staging"
        if staging_root.is_symlink() or (
            staging_root.exists() and not staging_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_staging_root_symlink_rejected")
        if not staging_root.exists():
            staging_root.mkdir(mode=0o700)
        elif os.name != "nt" and staging_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_staging_root_permissions_rejected")

        registry = ManagedRuntimeRegistry(self.app_state_root)
        with managed_runtime_file_lock(self.app_state_root):
            self._recover_abandoned_publications(self.runtime_root, registry)
        self._recover_abandoned_staging(staging_root)

        fingerprint = review.review_fingerprint
        existing = next(
            (
                item for item in registry.list()
                if item.runtime_id == "llama.cpp-cli"
                and item.version == asset.tag_name
                and item.target == target
            ),
            None,
        )
        if existing is not None:
            if existing.candidate_fingerprint != fingerprint:
                raise RuntimeV2InstallError("llama_cpp_runtime_registry_identity_conflict")
            installed_path = self.runtime_root / existing.package_directory
            if installed_path.is_dir() and not installed_path.is_symlink():
                return (existing,)

        def safe_component(value: str) -> str:
            return "".join(char if char.isalnum() or char in "._-" else "_" for char in value)

        package_directory = (
            f"llama.cpp-cli-{safe_component(asset.tag_name)}-{fingerprint[:16]}"
        )
        final_dir = self.runtime_root / package_directory
        if final_dir.exists() or final_dir.is_symlink():
            raise RuntimeV2InstallError("llama_cpp_install_destination_conflict")

        stage = self._create_owned_staging(staging_root)
        committed = False
        try:
            emit("extracting", 0, 1)
            try:
                entrypoint = extract_llama_cpp_archive(download_result["path"], stage)
            except (LlamaCppArchiveError, KeyError, TypeError, ValueError, OSError) as exc:
                if isinstance(exc, LlamaCppArchiveError):
                    reason_code = str(exc).strip().lower()
                    if (
                        reason_code.startswith("llama_cpp_archive_")
                        and len(reason_code) <= 96
                        and reason_code.isascii()
                        and reason_code.replace("_", "").isalnum()
                    ):
                        raise RuntimeV2InstallError(reason_code) from exc
                raise RuntimeV2InstallError("llama_cpp_archive_validation_failed") from exc
            emit("extracting", 1, 1)
            record = RuntimeRecord(
                runtime_id="llama.cpp-cli",
                version=asset.tag_name,
                target=target,
                package_sha256=None,
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint=fingerprint,
                package_directory=package_directory,
                entrypoint=entrypoint,
                installed_at=datetime.now(UTC).isoformat(),
                active=False,
                source_kind="direct_upstream_release",
                upstream_source="https://github.com/ggml-org/llama.cpp",
                release_repository=asset.repository,
                release_tag=asset.tag_name,
                asset_name=asset.name,
                asset_url=asset.download_url,
                asset_size_bytes=asset.size_bytes,
                asset_sha256=provenance.artifact_sha256,
                publisher_sha256=provenance.publisher_sha256,
                publisher_digest_status=provenance.publisher_digest_status,
            )
            self._mark_publication_owned(stage, record)
            self._fsync_package_tree(stage)
            emit("publishing", 0, 1)
            os.replace(stage, final_dir)
            committed = True
            try:
                self._fsync_directory(self.runtime_root)
            except OSError as exc:
                raise RuntimeV2InstallError("llama_cpp_package_publication_sync_failed") from exc
            with managed_runtime_file_lock(self.app_state_root):
                registry.register_many([record])
                self._remove_publication_marker(final_dir)
            with suppress(Exception):
                emit("complete", 1, 1)
            return (record,)
        except RuntimeV2InstallError:
            if committed and final_dir is not None and not (
                final_dir / _PUBLICATION_OWNER_NAME
            ).is_file():
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise
        except Exception as exc:
            if committed and final_dir is not None and not (
                final_dir / _PUBLICATION_OWNER_NAME
            ).is_file():
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise RuntimeV2InstallError("llama_cpp_runtime_install_failed") from exc
        finally:
            if stage.exists() and not stage.is_symlink():
                with suppress(Exception):
                    shutil.rmtree(stage)

    @staticmethod
    def _probe_stable_diffusion_cpp_runtime(
        executable: Path,
        package_root: Path,
    ) -> None:
        """Verify the exact Wan video CLI surface before publishing it as active."""
        from agent.inference.runtime_probe_runner import (
            RuntimeProbeExecutionError,
            RuntimeProbeRunner,
        )

        try:
            with tempfile.TemporaryDirectory(prefix="myagent-sdcpp-probe-") as probe_temp:
                result = RuntimeProbeRunner().run(
                    executable=executable,
                    arguments=["--help"],
                    package_root=package_root,
                    timeout_seconds=10.0,
                    environment={
                        "HOME": probe_temp,
                        "LANG": "C",
                        "PATH": "/usr/bin:/bin",
                        "TMPDIR": probe_temp,
                    },
                )
        except RuntimeProbeExecutionError as exc:
            raise RuntimeV2InstallError(
                "stable_diffusion_cpp_runtime_health_probe_failed"
            ) from exc

        output = (result.stdout + result.stderr).decode("utf-8", errors="replace")
        required_video_options = (
            "--diffusion-model",
            "--vae",
            "--t5xxl",
            "--video-frames",
            "--cfg-scale",
            "--threads",
            "--backend",
            "--params-backend",
        )
        if result.return_code != 0 or any(
            option not in output for option in required_video_options
        ):
            raise RuntimeV2InstallError(
                "stable_diffusion_cpp_video_capability_probe_failed"
            )

    @classmethod
    def reconcile_stable_diffusion_cpp_at_startup(
        cls,
        *,
        app_state_root: str | os.PathLike[str],
        runtime_root: str | os.PathLike[str],
    ) -> str:
        """Re-probe one exact registered upstream install and activate it without downloading.

        Startup reconciliation is intentionally limited to the official macOS arm64
        stable-diffusion.cpp release record. It never discovers arbitrary executables,
        provisions storage, resolves a new release, or chooses between multiple versions.
        """
        import platform as host_platform

        if (
            sys.platform != "darwin"
            or host_platform.machine().lower() not in {"arm64", "aarch64"}
        ):
            return "unsupported_host"

        state_root = Path(app_state_root).expanduser()
        managed_root = Path(runtime_root).expanduser()
        if (
            not state_root.is_absolute()
            or state_root.is_symlink()
            or not state_root.is_dir()
            or not managed_root.is_absolute()
            or managed_root.is_symlink()
            or not managed_root.is_dir()
        ):
            raise RuntimeV2InstallError("stable_diffusion_cpp_startup_roots_unsafe")
        try:
            state_root = state_root.resolve(strict=True)
            managed_root = managed_root.resolve(strict=True)
            if os.name != "nt" and managed_root.stat().st_mode & 0o077:
                raise RuntimeV2InstallError(
                    "runtime_install_root_permissions_rejected"
                )
        except RuntimeV2InstallError:
            raise
        except (OSError, RuntimeError) as exc:
            raise RuntimeV2InstallError(
                "stable_diffusion_cpp_startup_roots_unsafe"
            ) from exc

        target = PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
        registry = ManagedRuntimeRegistry(state_root)
        with managed_runtime_install_lock(state_root):
            candidates = [
                record for record in registry.list()
                if record.runtime_id == "stable-diffusion.cpp"
                and record.target == target
            ]
            if not candidates:
                return "not_installed"
            if len(candidates) != 1:
                return "ambiguous_installations"

            record = candidates[0]

            def deactivate_if_active(status: str) -> str:
                if record.active:
                    registry.set_active(
                        record.runtime_id, record.version, record.target, False
                    )
                return status

            if (
                record.source_kind != "direct_upstream_release"
                or record.release_repository != "leejet/stable-diffusion.cpp"
                or record.upstream_source
                != "https://github.com/leejet/stable-diffusion.cpp"
                or record.release_tag != record.version
                or record.entrypoint != "sd-cli"
                or not isinstance(record.asset_sha256, str)
                or re.fullmatch(r"[0-9a-f]{64}", record.asset_sha256) is None
                or isinstance(record.asset_size_bytes, bool)
                or not isinstance(record.asset_size_bytes, int)
                or record.asset_size_bytes <= 0
                or not isinstance(record.release_tag, str)
                or re.fullmatch(r"[A-Za-z0-9._-]{1,128}", record.release_tag) is None
                or not isinstance(record.asset_name, str)
                or re.fullmatch(
                    r"sd-[A-Za-z0-9._-]+-bin-Darwin-macOS-[A-Za-z0-9._-]+-arm64\.zip",
                    record.asset_name,
                ) is None
                or record.asset_url
                != (
                    "https://github.com/leejet/stable-diffusion.cpp/releases/download/"
                    f"{record.release_tag}/{record.asset_name}"
                )
                or record.publisher_digest_status not in {"verified", "not_provided"}
                or (
                    record.publisher_digest_status == "verified"
                    and not record.publisher_sha256
                )
                or (
                    record.publisher_digest_status == "not_provided"
                    and record.publisher_sha256 is not None
                )
            ):
                return deactivate_if_active("invalid_install_record")

            safe_tag = "".join(
                char if char.isalnum() or char in "._-" else "_"
                for char in record.release_tag
            )
            expected_directory = (
                f"stable-diffusion.cpp-{safe_tag}-"
                f"{record.candidate_fingerprint[:16]}"
            )
            if record.package_directory != expected_directory:
                return deactivate_if_active("invalid_install_record")

            package_root = managed_root / expected_directory
            executable = package_root / "sd-cli"
            try:
                package_metadata = package_root.lstat()
                executable_metadata = executable.lstat()
                if (
                    not stat.S_ISDIR(package_metadata.st_mode)
                    or stat.S_ISLNK(package_metadata.st_mode)
                    or not stat.S_ISREG(executable_metadata.st_mode)
                    or stat.S_ISLNK(executable_metadata.st_mode)
                    or not executable_metadata.st_mode & 0o111
                    or package_root.resolve(strict=True).parent != managed_root
                ):
                    return deactivate_if_active("installed_executable_unavailable")
            except OSError:
                return deactivate_if_active("installed_executable_unavailable")

            try:
                cls._probe_stable_diffusion_cpp_runtime(executable, package_root)
            except RuntimeV2InstallError:
                return deactivate_if_active("probe_failed")

            registry.set_active(
                record.runtime_id, record.version, record.target, True
            )
            return "active"

    def install_stable_diffusion_cpp_release(
        self,
        *,
        review,
        asset,
        download_result: dict[str, object],
        checkpoint: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[RuntimeRecord, ...]:
        """Install, probe and activate one consent-reviewed stable-diffusion.cpp archive.

        This native-archive strategy shares the managed install lock, private
        staging, publication marker, atomic rename, Registry transaction and
        recovery lifecycle; it does not reuse the Python wheelhouse installer.
        The exact staged executable must pass the bounded Wan CLI capability
        probe before its Registry record can be published as active.
        """
        try:
            with managed_runtime_install_lock(self.app_state_root):
                return self._install_stable_diffusion_cpp_release_locked(
                    review=review,
                    asset=asset,
                    download_result=download_result,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except RuntimeV2InstallError:
            raise
        except Exception as exc:
            raise RuntimeV2InstallError("stable_diffusion_cpp_runtime_install_lock_unavailable") from exc

    def _install_stable_diffusion_cpp_release_locked(
        self,
        *,
        review,
        asset,
        download_result: dict[str, object],
        checkpoint: Callable[[dict[str, object]], None] | None,
        cancelled: Callable[[], bool] | None,
    ) -> tuple[RuntimeRecord, ...]:
        import platform as host_platform
        import sys

        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
            UpstreamRuntimeProvenance,
            UpstreamRuntimeProvenanceError,
        )
        from agent.inference.stable_diffusion_cpp_archive import (
            StableDiffusionCppArchiveError,
            extract_stable_diffusion_cpp_archive,
        )

        target = PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
        if (
            not isinstance(review, OfficialRuntimeReleaseReview)
            or not isinstance(asset, OfficialReleaseAsset)
            or review.asset != asset
            or asset.repository != "leejet/stable-diffusion.cpp"
            or (asset.target_os, asset.target_architecture) != ("darwin", "arm64")
            or sys.platform != "darwin"
            or host_platform.machine().lower() not in {"arm64", "aarch64"}
        ):
            raise RuntimeV2InstallError("stable_diffusion_cpp_runtime_target_or_review_invalid")
        try:
            provenance = UpstreamRuntimeProvenance.from_download(asset, download_result)
        except (UpstreamRuntimeProvenanceError, OSError, ValueError) as exc:
            raise RuntimeV2InstallError("stable_diffusion_cpp_release_provenance_invalid") from exc

        def emit(stage_name: str, completed: int, total: int) -> None:
            if callable(cancelled):
                try:
                    if cancelled() is True:
                        raise RuntimeV2InstallError("runtime_install_cancelled")
                except RuntimeV2InstallError:
                    raise
                except Exception as exc:
                    raise RuntimeV2InstallError("runtime_cancellation_check_failed") from exc
            if callable(checkpoint):
                checkpoint({"stage": stage_name, "completed": completed, "total": total})

        if self.runtime_root.is_symlink() or (
            self.runtime_root.exists() and not self.runtime_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_install_root_unsafe")
        if not self.runtime_root.exists():
            self.runtime_root.mkdir(mode=0o700, parents=False)
        elif os.name != "nt" and self.runtime_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_install_root_permissions_rejected")

        staging_root = self.runtime_root / ".staging"
        if staging_root.is_symlink() or (
            staging_root.exists() and not staging_root.is_dir()
        ):
            raise RuntimeV2InstallError("runtime_staging_root_symlink_rejected")
        if not staging_root.exists():
            staging_root.mkdir(mode=0o700)
        elif os.name != "nt" and staging_root.stat().st_mode & 0o077:
            raise RuntimeV2InstallError("runtime_staging_root_permissions_rejected")

        registry = ManagedRuntimeRegistry(self.app_state_root)
        with managed_runtime_file_lock(self.app_state_root):
            self._recover_abandoned_publications(self.runtime_root, registry)
        self._recover_abandoned_staging(staging_root)

        fingerprint = review.review_fingerprint
        existing = next(
            (
                item for item in registry.list()
                if item.runtime_id == "stable-diffusion.cpp"
                and item.version == asset.tag_name
                and item.target == target
            ),
            None,
        )
        if existing is not None:
            if existing.candidate_fingerprint != fingerprint:
                raise RuntimeV2InstallError("stable_diffusion_cpp_runtime_registry_identity_conflict")
            installed_path = self.runtime_root / existing.package_directory
            if installed_path.is_dir() and not installed_path.is_symlink():
                try:
                    self._probe_stable_diffusion_cpp_runtime(
                        installed_path.joinpath(*existing.entrypoint.split("/")),
                        installed_path,
                    )
                except RuntimeV2InstallError:
                    if existing.active:
                        registry.set_active(
                            existing.runtime_id, existing.version, existing.target, False
                        )
                    raise
                return (
                    registry.set_active(
                        existing.runtime_id, existing.version, existing.target, True
                    ),
                )
            raise RuntimeV2InstallError("stable_diffusion_cpp_registered_package_unavailable")

        def safe_component(value: str) -> str:
            return "".join(char if char.isalnum() or char in "._-" else "_" for char in value)

        package_directory = (
            f"stable-diffusion.cpp-{safe_component(asset.tag_name)}-{fingerprint[:16]}"
        )
        final_dir = self.runtime_root / package_directory
        if final_dir.exists() or final_dir.is_symlink():
            raise RuntimeV2InstallError("stable_diffusion_cpp_install_destination_conflict")

        stage = self._create_owned_staging(staging_root)
        committed = False
        try:
            emit("extracting", 0, 1)
            try:
                entrypoint = extract_stable_diffusion_cpp_archive(download_result["path"], stage)
            except (StableDiffusionCppArchiveError, KeyError, TypeError, ValueError, OSError) as exc:
                if isinstance(exc, StableDiffusionCppArchiveError):
                    reason_code = str(exc).strip().lower()
                    if (
                        reason_code.startswith("stable_diffusion_cpp_archive_")
                        and len(reason_code) <= 96
                        and reason_code.isascii()
                        and reason_code.replace("_", "").isalnum()
                    ):
                        raise RuntimeV2InstallError(reason_code) from exc
                raise RuntimeV2InstallError("stable_diffusion_cpp_archive_validation_failed") from exc
            emit("extracting", 1, 1)
            record = RuntimeRecord(
                runtime_id="stable-diffusion.cpp",
                version=asset.tag_name,
                target=target,
                package_sha256=None,
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint=fingerprint,
                package_directory=package_directory,
                entrypoint=entrypoint,
                installed_at=datetime.now(UTC).isoformat(),
                active=False,
                source_kind="direct_upstream_release",
                upstream_source="https://github.com/leejet/stable-diffusion.cpp",
                release_repository=asset.repository,
                release_tag=asset.tag_name,
                asset_name=asset.name,
                asset_url=asset.download_url,
                asset_size_bytes=asset.size_bytes,
                asset_sha256=provenance.artifact_sha256,
                publisher_sha256=provenance.publisher_sha256,
                publisher_digest_status=provenance.publisher_digest_status,
            )
            emit("validating_runtime", 0, 1)
            self._probe_stable_diffusion_cpp_runtime(
                stage.joinpath(*entrypoint.split("/")),
                stage,
            )
            emit("validating_runtime", 1, 1)
            self._mark_publication_owned(stage, record)
            self._fsync_package_tree(stage)
            emit("publishing", 0, 1)
            os.replace(stage, final_dir)
            committed = True
            try:
                self._fsync_directory(self.runtime_root)
            except OSError as exc:
                raise RuntimeV2InstallError("stable_diffusion_cpp_package_publication_sync_failed") from exc
            emit("activating_runtime", 0, 1)
            with managed_runtime_file_lock(self.app_state_root):
                active_record = registry.register_and_activate(record)
                self._remove_publication_marker(final_dir)
            with suppress(Exception):
                emit("activating_runtime", 1, 1)
                emit("complete", 1, 1)
            return (active_record,)
        except RuntimeV2InstallError:
            if committed and final_dir is not None and not (
                final_dir / _PUBLICATION_OWNER_NAME
            ).is_file():
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise
        except Exception as exc:
            if committed and final_dir is not None and not (
                final_dir / _PUBLICATION_OWNER_NAME
            ).is_file():
                with suppress(Exception):
                    shutil.rmtree(final_dir)
            raise RuntimeV2InstallError("stable_diffusion_cpp_runtime_install_failed") from exc
        finally:
            if stage.exists() and not stage.is_symlink():
                with suppress(Exception):
                    shutil.rmtree(stage)

    @staticmethod
    def _run_openvino_command(
        command: list[str],
        *,
        env: dict[str, str],
        timeout_seconds: int,
        cancelled: Callable[[], bool] | None,
    ) -> None:
        """Run one bounded, non-interactive offline provisioning subprocess."""
        if (
            not isinstance(command, list)
            or not command
            or any(not isinstance(item, str) or not item for item in command)
            or isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, int)
            or not 1 <= timeout_seconds <= 600
        ):
            raise RuntimeV2InstallError("openvino_install_command_invalid")
        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
                shell=False,
                start_new_session=True,
            )
        except OSError as exc:
            raise RuntimeV2InstallError("openvino_install_process_start_failed") from exc
        deadline = time.monotonic() + timeout_seconds
        while process.poll() is None:
            if cancelled is not None:
                try:
                    should_cancel = cancelled() is True
                except Exception as exc:
                    RuntimeManifestV2Installer._kill_openvino_process(process)
                    raise RuntimeV2InstallError("runtime_cancellation_check_failed") from exc
                if should_cancel:
                    RuntimeManifestV2Installer._kill_openvino_process(process)
                    raise RuntimeV2InstallError("runtime_install_cancelled")
            if time.monotonic() >= deadline:
                RuntimeManifestV2Installer._kill_openvino_process(process)
                raise RuntimeV2InstallError("openvino_install_command_timeout")
            time.sleep(0.1)
        if process.returncode != 0:
            raise RuntimeV2InstallError("openvino_install_command_failed")

    @staticmethod
    def _run_mlx_lm_command(
        command: list[str],
        *,
        env: dict[str, str],
        timeout_seconds: int,
        cancelled: Callable[[], bool] | None,
    ) -> None:
        """Run one bounded Diffusers provisioning command using the shared process guard."""
        try:
            RuntimeManifestV2Installer._run_openvino_command(
                command,
                env=env,
                timeout_seconds=timeout_seconds,
                cancelled=cancelled,
            )
        except RuntimeV2InstallError as exc:
            code = str(exc)
            if code in {
                "runtime_install_cancelled",
                "runtime_cancellation_check_failed",
            }:
                raise
            if code == "openvino_install_command_timeout":
                raise RuntimeV2InstallError(
                    "mlx_lm_install_command_timeout"
                ) from exc
            if code == "openvino_install_command_invalid":
                raise RuntimeV2InstallError(
                    "mlx_lm_install_command_invalid"
                ) from exc
            raise RuntimeV2InstallError(
                "mlx_lm_install_command_failed"
            ) from exc

    @staticmethod
    def _diffusers_base_python() -> Path:
        """Resolve the dedicated CPython in a frozen macOS app, never PyInstaller."""
        if not getattr(sys, "frozen", False):
            return Path(sys.executable)

        extraction_path = getattr(sys, "_MEIPASS", None)
        if not isinstance(extraction_path, str) or not extraction_path:
            raise RuntimeV2InstallError(
                "diffusers_offline_managed_cpython_unavailable"
            )
        extraction_root = Path(extraction_path)
        if (
            not extraction_root.is_absolute()
            or extraction_root.is_symlink()
            or not extraction_root.is_dir()
        ):
            raise RuntimeV2InstallError(
                "diffusers_offline_managed_cpython_unavailable"
            )

        resources_root = next(
            (
                ancestor
                for ancestor in (extraction_root, *list(extraction_root.parents)[:4])
                if ancestor.name == "Resources"
                and ancestor.parent.name == "Contents"
            ),
            None,
        )
        if resources_root is None or resources_root.is_symlink():
            raise RuntimeV2InstallError(
                "diffusers_offline_managed_cpython_unavailable"
            )
        managed_root = resources_root / "managed-cpython"
        provenance_path = managed_root / "PROVENANCE.json"
        interpreter_path = managed_root / "python" / "bin" / "python3.14"
        try:
            if (
                managed_root.is_symlink()
                or provenance_path.is_symlink()
                or interpreter_path.is_symlink()
            ):
                raise RuntimeV2InstallError(
                    "diffusers_offline_managed_cpython_unavailable"
                )
            managed_root_resolved = managed_root.resolve(strict=True)
            interpreter_resolved = interpreter_path.resolve(strict=True)
            provenance_metadata = provenance_path.lstat()
            interpreter_metadata = interpreter_path.lstat()
            if (
                not interpreter_resolved.is_relative_to(managed_root_resolved)
                or not stat.S_ISREG(interpreter_metadata.st_mode)
                or not (interpreter_metadata.st_mode & 0o111)
                or not stat.S_ISREG(provenance_metadata.st_mode)
            ):
                raise RuntimeV2InstallError(
                    "diffusers_offline_managed_cpython_unavailable"
                )
            provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        except RuntimeV2InstallError:
            raise
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            raise RuntimeV2InstallError(
                "diffusers_offline_managed_cpython_unavailable"
            ) from exc

        expected_provenance = {
            "schema_version": 1,
            "upstream": "astral-sh/python-build-standalone",
            "release": "20261124",
            "asset": (
                "cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz"
            ),
            "asset_id": "788331023",
            "asset_size_bytes": 27090882,
            "asset_sha256": (
                "4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420"
            ),
            "python_version": "3.14.10",
            "target": "macos-arm64",
            "gil_enabled": True,
            "verification": "sha256_verified_before_extraction",
        }
        if provenance != expected_provenance:
            raise RuntimeV2InstallError(
                "diffusers_offline_managed_cpython_provenance_invalid"
            )
        return interpreter_resolved

    @staticmethod
    def _run_diffusers_command(
        command: list[str],
        *,
        env: dict[str, str],
        timeout_seconds: int,
        cancelled: Callable[[], bool] | None,
    ) -> None:
        """Run one bounded Diffusers provisioning command using the shared process guard."""
        try:
            RuntimeManifestV2Installer._run_openvino_command(
                command,
                env=env,
                timeout_seconds=timeout_seconds,
                cancelled=cancelled,
            )
        except RuntimeV2InstallError as exc:
            code = str(exc)
            if code in {
                "runtime_install_cancelled",
                "runtime_cancellation_check_failed",
            }:
                raise
            if code == "openvino_install_command_timeout":
                raise RuntimeV2InstallError(
                    "diffusers_install_command_timeout"
                ) from exc
            if code == "openvino_install_command_invalid":
                raise RuntimeV2InstallError(
                    "diffusers_install_command_invalid"
                ) from exc
            raise RuntimeV2InstallError(
                "diffusers_install_command_failed"
            ) from exc

    def _install_signed_python_environment(
        self,
        stage: Path,
        package,
        *,
        candidate_fingerprint: str | None = None,
        cancelled: Callable[[], bool] | None,
        checkpoint: Callable[[dict[str, object]], None] | None,
    ) -> Path:
        """Provision one signed, complete CPython wheel set into private staging."""
        environment = package.python_environment
        if environment is None:
            raise RuntimeV2InstallError("runtime_python_environment_missing")
        host_os = {"darwin": "darwin", "linux": "linux", "win32": "windows"}.get(
            sys.platform
        )
        if os.name == "nt" or host_os != package.os_name:
            raise RuntimeV2InstallError("runtime_python_environment_host_unsupported")
        comfyui_managed_python = package.runtime_id == "comfyui"
        if comfyui_managed_python:
            if (
                environment.implementation != "cpython"
                or environment.version != "3.13"
                or package.target != ("darwin", "arm64", "metal", "macos-arm64")
                or sys.platform != "darwin"
                or platform.machine().lower() not in {"arm64", "aarch64"}
            ):
                raise RuntimeV2InstallError(
                    "comfyui_python_environment_host_or_interpreter_incompatible"
                )
            from agent.inference.system_profiler import SystemProfiler

            try:
                from packaging.version import Version

                mac_version = Version(platform.mac_ver()[0])
            except (TypeError, ValueError) as exc:
                raise RuntimeV2InstallError(
                    "comfyui_python_environment_host_unsupported"
                ) from exc
            if mac_version < Version("15.0") or not SystemProfiler._metal_support():
                raise RuntimeV2InstallError(
                    "comfyui_python_environment_host_unsupported"
                )
        elif (
            sys.implementation.name != environment.implementation
            or f"{sys.version_info.major}.{sys.version_info.minor}" != environment.version
        ):
            raise RuntimeV2InstallError("runtime_python_interpreter_incompatible")

        stage_root = stage.resolve(strict=True)
        wheelhouse = stage.joinpath(*environment.wheelhouse_path.split("/"))
        if wheelhouse.is_symlink() or not wheelhouse.is_dir():
            raise RuntimeV2InstallError("runtime_python_wheelhouse_unavailable")
        try:
            if not wheelhouse.resolve(strict=True).is_relative_to(stage_root):
                raise RuntimeV2InstallError("runtime_python_wheelhouse_path_unsafe")
        except (OSError, RuntimeError) as exc:
            raise RuntimeV2InstallError("runtime_python_wheelhouse_path_unsafe") from exc

        try:
            from packaging.tags import (
                compatible_tags,
                cpython_tags,
                mac_platforms,
                sys_tags,
            )
            from packaging.utils import canonicalize_name, parse_wheel_filename
        except ImportError as exc:
            raise RuntimeV2InstallError(
                "runtime_python_wheel_filename_parser_unavailable"
            ) from exc

        wheel_paths: list[str] = []
        expected_versions: dict[str, str] = {}
        if comfyui_managed_python:
            macos_tags = tuple(mac_platforms(version=(15, 0), arch="arm64"))
            supported_tags = set(
                cpython_tags((3, 13), platforms=macos_tags)
            ) | set(
                compatible_tags(
                    (3, 13),
                    interpreter="cp313",
                    platforms=macos_tags,
                )
            )
            if len(environment.wheels) > 128:
                raise RuntimeV2InstallError(
                    "comfyui_python_wheel_inventory_limit_exceeded"
                )
        else:
            supported_tags = set(sys_tags())
        for index, wheel in enumerate(environment.wheels, start=1):
            try:
                parsed_project, parsed_version, _build, wheel_tags = parse_wheel_filename(
                    wheel.filename
                )
            except (TypeError, ValueError) as exc:
                raise RuntimeV2InstallError(
                    "runtime_python_wheel_filename_invalid"
                ) from exc
            if (
                canonicalize_name(parsed_project) != wheel.project
                or str(parsed_version) != wheel.version
                or wheel.project == "pip"
            ):
                raise RuntimeV2InstallError("runtime_python_wheel_identity_mismatch")
            if not wheel_tags.intersection(supported_tags):
                raise RuntimeV2InstallError("runtime_python_wheel_target_incompatible")
            wheel_path = wheelhouse / wheel.filename
            digest = hashlib.sha256()
            try:
                descriptor = os.open(
                    wheel_path,
                    os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
                )
            except OSError as exc:
                raise RuntimeV2InstallError("runtime_python_wheel_artifact_unavailable") from exc
            try:
                with os.fdopen(descriptor, "rb") as stream:
                    metadata = os.fstat(stream.fileno())
                    if (
                        not stat.S_ISREG(metadata.st_mode)
                        or metadata.st_nlink != 1
                        or metadata.st_size != wheel.size_bytes
                    ):
                        raise RuntimeV2InstallError(
                            "runtime_python_wheel_artifact_size_or_type_invalid"
                        )
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
            except RuntimeV2InstallError:
                raise
            except OSError as exc:
                raise RuntimeV2InstallError(
                    "runtime_python_wheel_artifact_read_failed"
                ) from exc
            if digest.hexdigest() != wheel.sha256:
                raise RuntimeV2InstallError("runtime_python_wheel_artifact_digest_mismatch")
            wheel_paths.append(str(wheel_path))
            expected_versions[wheel.project] = wheel.version
            if checkpoint is not None:
                checkpoint(
                    {"stage": "staging", "completed": index, "total": len(environment.wheels)}
                )

        venv_root = stage.joinpath(*environment.venv_path.split("/"))
        if venv_root.exists() or venv_root.is_symlink():
            raise RuntimeV2InstallError("runtime_python_venv_destination_conflict")
        try:
            venv_root.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            if venv_root.parent.is_symlink():
                raise RuntimeV2InstallError("runtime_python_venv_parent_unsafe")
            if not venv_root.parent.resolve(strict=True).is_relative_to(stage_root):
                raise RuntimeV2InstallError("runtime_python_venv_path_unsafe")
        except (OSError, RuntimeError) as exc:
            raise RuntimeV2InstallError("runtime_python_venv_path_unsafe") from exc

        if comfyui_managed_python:
            from agent.inference.diffusers_offline_xpc_stage import (
                DiffusersOfflineXPCStageClient,
                OfflineRuntimeXPCStageError,
            )

            if (
                not isinstance(candidate_fingerprint, str)
                or not re.fullmatch(r"[0-9a-f]{64}", candidate_fingerprint)
            ):
                raise RuntimeV2InstallError(
                    "comfyui_python_environment_candidate_fingerprint_invalid"
                )
            client = DiffusersOfflineXPCStageClient.from_environment()
            expected_wheels = tuple(
                {
                    "filename": wheel.filename,
                    "size_bytes": wheel.size_bytes,
                    "sha256": wheel.sha256,
                }
                for wheel in sorted(environment.wheels, key=lambda item: item.filename)
            )
            try:
                result = client.execute_install_sequence(
                    tuple(sorted(wheel_paths)),
                    bundle_fingerprint=candidate_fingerprint,
                    runtime_id="comfyui",
                    python_version="3.13",
                    expected_wheels=expected_wheels,
                    timeout_seconds=1800,
                    cancelled=cancelled,
                )
            except OfflineRuntimeXPCStageError as exc:
                raise RuntimeV2InstallError(
                    "comfyui_offline_python_worker_install_failed"
                ) from exc

            runtime_output = result.runtime_output
            if (
                result.stage.bundle_fingerprint != candidate_fingerprint
                or runtime_output.bundle_fingerprint != candidate_fingerprint
                or runtime_output.runtime_path.name != "venv"
            ):
                try:
                    client.discard_install_result(result)
                except (OfflineRuntimeXPCStageError, OSError, ValueError) as cleanup_error:
                    raise RuntimeV2InstallError(
                        "comfyui_offline_python_worker_output_cleanup_failed"
                    ) from cleanup_error
                raise RuntimeV2InstallError(
                    "comfyui_offline_python_worker_output_identity_invalid"
                )
            try:
                self._copy_verified_worker_runtime_output(
                    runtime_output.runtime_path,
                    venv_root,
                    runtime_output.manifest_entries,
                    expected_entry_count=runtime_output.entry_count,
                    expected_total_bytes=runtime_output.total_bytes,
                    cancelled=cancelled,
                )
            finally:
                client.discard_install_result(result)
            python_path = venv_root / "bin" / "python"
            if python_path.is_symlink() or not python_path.is_file():
                raise RuntimeV2InstallError(
                    "comfyui_offline_managed_python_unavailable"
                )
            installed_bytes = 0
            entry_count = 0
            for current, directories, files in os.walk(venv_root, followlinks=False):
                current_path = Path(current)
                if current_path.is_symlink():
                    raise RuntimeV2InstallError(
                        "runtime_python_environment_symlink_rejected"
                    )
                for name in directories + files:
                    path = current_path / name
                    metadata = path.lstat()
                    entry_count += 1
                    if entry_count > 200_000 or stat.S_ISLNK(metadata.st_mode):
                        raise RuntimeV2InstallError(
                            "runtime_python_environment_entry_limit"
                        )
                    if stat.S_ISREG(metadata.st_mode):
                        installed_bytes += metadata.st_size
                    elif not stat.S_ISDIR(metadata.st_mode):
                        raise RuntimeV2InstallError(
                            "runtime_python_environment_special_file_rejected"
                        )
                    if installed_bytes > environment.max_installed_bytes:
                        raise RuntimeV2InstallError(
                            "runtime_python_environment_size_limit"
                        )
            if checkpoint is not None:
                checkpoint({"stage": "installing", "completed": 5, "total": 5})
            return python_path

        base_env = {
            "PATH": os.defpath,
            "HOME": str(stage),
            "TMPDIR": str(stage),
            "PIP_CONFIG_FILE": os.devnull,
            "PIP_NO_INDEX": "1",
            "PIP_DISABLE_PIP_VERSION_CHECK": "1",
            "PYTHONNOUSERSITE": "1",
            "PYTHONPATH": "",
            "LC_ALL": "C",
        }

        def run(
            command: list[str],
            timeout_seconds: int,
            *,
            environment: dict[str, str] | None = None,
        ) -> None:
            try:
                self._run_openvino_command(
                    command,
                    env=environment or base_env,
                    timeout_seconds=timeout_seconds,
                    cancelled=cancelled,
                )
            except RuntimeV2InstallError as exc:
                reason = str(exc)
                if reason in {
                    "runtime_install_cancelled",
                    "runtime_cancellation_check_failed",
                }:
                    raise
                if reason == "openvino_install_command_timeout":
                    raise RuntimeV2InstallError(
                        "runtime_python_environment_command_timeout"
                    ) from exc
                raise RuntimeV2InstallError(
                    "runtime_python_environment_command_failed"
                ) from exc

        if checkpoint is not None:
            checkpoint({"stage": "installing", "completed": 0, "total": 5})
        run(
            [
                sys.executable,
                "-I",
                "-m",
                "venv",
                "--copies",
                str(venv_root),
            ],
            180,
        )
        python_path = (
            venv_root / "Scripts" / "python.exe"
            if package.os_name == "windows"
            else venv_root / "bin" / "python"
        )
        if python_path.is_symlink() or not python_path.is_file():
            raise RuntimeV2InstallError("runtime_python_venv_interpreter_unavailable")

        install_env = {
            **base_env,
            "VIRTUAL_ENV": str(venv_root),
            "PATH": str(python_path.parent) + os.pathsep + os.defpath,
        }
        run(
            [
                str(python_path),
                "-I",
                "-m",
                "pip",
                "install",
                "--force-reinstall",
                "--no-index",
                "--no-deps",
                "--only-binary=:all:",
                "--no-cache-dir",
                "--disable-pip-version-check",
                "--no-input",
                *wheel_paths,
            ],
            600,
            environment=install_env,
        )
        if checkpoint is not None:
            checkpoint({"stage": "installing", "completed": 1, "total": 5})

        run(
            [str(python_path), "-I", "-m", "pip", "check"],
            60,
            environment=install_env,
        )
        if checkpoint is not None:
            checkpoint({"stage": "installing", "completed": 2, "total": 5})

        probe = (
            "import importlib.metadata as metadata; "
            f"expected = {expected_versions!r}; "
            "actual = {name: metadata.version(name) for name in expected}; "
            "assert actual == expected, (actual, expected)"
        )
        run(
            [str(python_path), "-I", "-c", probe],
            60,
            environment=install_env,
        )
        if checkpoint is not None:
            checkpoint({"stage": "installing", "completed": 3, "total": 5})

        if package.runtime_id == "diffusers":
            self._run_diffusers_install_smoke(
                python_path,
                stage,
                package.os_name,
                cancelled=cancelled,
                checkpoint=checkpoint,
            )
        elif checkpoint is not None:
            checkpoint({"stage": "installing", "completed": 4, "total": 5})

        installed_bytes = 0
        entry_count = 0
        for current, directories, files in os.walk(venv_root, followlinks=False):
            current_path = Path(current)
            if current_path.is_symlink():
                raise RuntimeV2InstallError("runtime_python_environment_symlink_rejected")
            for name in directories + files:
                path = current_path / name
                metadata = path.lstat()
                entry_count += 1
                if entry_count > 200_000:
                    raise RuntimeV2InstallError("runtime_python_environment_entry_limit")
                if stat.S_ISLNK(metadata.st_mode):
                    raise RuntimeV2InstallError("runtime_python_environment_symlink_rejected")
                if stat.S_ISREG(metadata.st_mode):
                    installed_bytes += metadata.st_size
                elif not stat.S_ISDIR(metadata.st_mode):
                    raise RuntimeV2InstallError(
                    "runtime_python_environment_special_file_rejected"
                )
                if installed_bytes > environment.max_installed_bytes:
                    raise RuntimeV2InstallError("runtime_python_environment_size_limit")

        if checkpoint is not None:
            checkpoint({"stage": "installing", "completed": 5, "total": 5})
        return python_path

    def _run_diffusers_install_smoke(
        self,
        python_path: Path,
        stage: Path,
        host_os: str,
        *,
        cancelled: Callable[[], bool] | None,
        checkpoint: Callable[[dict[str, object]], None] | None,
    ) -> None:
        """Smoke-test the installed Diffusers stack without fetching model weights."""
        if host_os == "darwin":
            accelerator_assertion = (
                "assert torch.backends.mps.is_built(); "
                "assert torch.backends.mps.is_available()"
            )
        elif host_os == "linux":
            accelerator_assertion = "assert torch.cuda.is_available()"
        else:
            raise RuntimeV2InstallError("diffusers_install_smoke_host_unsupported")

        base_env = {
            "PATH": os.defpath,
            "HOME": str(stage),
            "TMPDIR": str(stage),
            "PIP_CONFIG_FILE": os.devnull,
            "PIP_NO_INDEX": "1",
            "PIP_DISABLE_PIP_VERSION_CHECK": "1",
            "PYTHONNOUSERSITE": "1",
            "PYTHONPATH": "",
            "LC_ALL": "C",
        }
        import_script = (
            "import torch, diffusers, transformers, accelerate; "
            "from diffusers import CogVideoXPipeline; "
            + accelerator_assertion
        )
        output = stage / "diffusers-install-video-export-smoke.mp4"
        try:
            self._run_openvino_command(
                [str(python_path), "-I", "-c", import_script],
                env=base_env,
                timeout_seconds=180,
                cancelled=cancelled,
            )
            if checkpoint is not None:
                checkpoint({"stage": "installing", "completed": 4, "total": 5})

            if output.exists() or output.is_symlink():
                raise RuntimeV2InstallError("diffusers_install_smoke_output_conflict")
            export_script = (
                "import sys; "
                "from PIL import Image; "
                "from diffusers.utils import export_to_video; "
                "frames = [Image.new('RGB', (16, 16), (0, 0, 0)) for _ in range(2)]; "
                "export_to_video(frames, sys.argv[1], fps=2)"
            )
            self._run_openvino_command(
                [str(python_path), "-I", "-c", export_script, str(output)],
                env=base_env,
                timeout_seconds=180,
                cancelled=cancelled,
            )
            metadata = output.lstat()
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_nlink != 1
                or not 16 <= metadata.st_size <= 16 * 1024 * 1024
            ):
                raise RuntimeV2InstallError("diffusers_install_smoke_video_invalid")
            with output.open("rb") as stream:
                header = stream.read(12)
            if len(header) < 12 or header[4:8] != b"ftyp":
                raise RuntimeV2InstallError("diffusers_install_smoke_video_invalid")
        except RuntimeV2InstallError as exc:
            if str(exc) in {
                "runtime_install_cancelled",
                "runtime_cancellation_check_failed",
                "diffusers_install_smoke_output_conflict",
                "diffusers_install_smoke_video_invalid",
            }:
                raise
            raise RuntimeV2InstallError("diffusers_install_smoke_failed") from exc
        except OSError as exc:
            raise RuntimeV2InstallError("diffusers_install_smoke_video_invalid") from exc
        finally:
            if output.exists() and not output.is_symlink():
                with suppress(OSError):
                    output.unlink()

    @staticmethod
    def _kill_openvino_process(process: subprocess.Popen) -> None:
        """Terminate the owned command process group, including local child processes."""
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except OSError:
            with suppress(ProcessLookupError):
                process.kill()
        process.wait()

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
        if current.runtime_id == "diffusers":
            try:
                validate_diffusers_install_host(current.target)
            except DiffusersInstallHostPolicyError as exc:
                raise RuntimeV2InstallError(
                    "diffusers_runtime_host_target_unverified"
                ) from exc
        closure = current.dependency_closure
        python_environment_packages = [
            item for item in closure if item.python_environment is not None
        ]
        if python_environment_packages and (
            len(python_environment_packages) != 1
            or python_environment_packages[0] != current.package
        ):
            raise RuntimeV2InstallError("runtime_python_environment_must_be_root_package")
        download_total = sum(item.archive.size_bytes for item in closure)
        unpacked_total = sum(
            item.archive.unpacked_size_bytes
            + (
                item.python_environment.max_installed_bytes
                if item.python_environment is not None
                else 0
            )
            for item in closure
        )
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
                    if package.python_environment is not None:
                        self._install_signed_python_environment(
                            stage,
                            package,
                            candidate_fingerprint=current.candidate_fingerprint,
                            cancelled=cancelled,
                            checkpoint=lambda event, current_package=package: emit(
                                str(event["stage"]),
                                int(event["completed"]),
                                int(event["total"]),
                                current_package,
                            ),
                        )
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
