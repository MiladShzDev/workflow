"""Release-configured UMRMP v2 candidate review and approval-gated installation.

Network, trust, replay, host-target and package-resolution work is performed only
on explicit review/decision requests. The provider never provisions trust or replay
state; installation consumes a fresh, exact, one-time approval.
"""
from __future__ import annotations

import asyncio
import json
import os
import platform
import re
import sys
import threading
from datetime import UTC, datetime

from packaging.tags import compatible_tags, cpython_tags, mac_platforms, sys_tags
from packaging.utils import parse_wheel_filename

from agent.inference.managed_storage import (
    ManagedInferenceStorage,
    ManagedInferenceStorageError,
)
from agent.inference.runtime_catalog import TrustedRuntimeCatalogResolver
from agent.inference.runtime_consent_workflow import (
    RuntimeConsentIdentity,
    RuntimeConsentReview,
)
from agent.inference.runtime_manifest_fetcher import (
    RuntimeAcquisitionConfig,
    RuntimeAcquisitionConfigError,
)
from agent.inference.runtime_manifest_trust import (
    RuntimeManifestReplayStateOwner,
    RuntimeManifestReplayStoreError,
    RuntimeManifestTrustStoreError,
)
from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2Loader
from agent.inference.runtime_packages import PlatformCapabilityDetector, PlatformTarget
from agent.inference.runtime_registry import ManagedRuntimeRegistry
from agent.inference.system_profiler import SystemProfiler

_RUNTIME_INSTALL_LOCK = threading.RLock()


class RuntimeConsentCandidateProviderError(RuntimeError):
    """The release-owned catalog cannot safely provide a consent review."""

    def __init__(self, reason_code: str) -> None:
        safe_code = (
            reason_code
            if isinstance(reason_code, str)
            and re.fullmatch(r"[a-z0-9_]{1,96}", reason_code)
            else "runtime_consent_candidate_provider_failed"
        )
        super().__init__(safe_code)
        self.operation_error_code = safe_code.upper()


def _safe_runtime_install_failure_code(error: BaseException) -> str:
    """Retain a stable internal reason code without exposing exception details."""
    allowed_prefixes = (
        "llama_cpp_",
        "stable_diffusion_cpp_",
        "diffusers_",
        "offline_runtime_",
        "runtime_upstream_",
        "runtime_install_",
        "runtime_operation_",
        "managed_runtime_",
        "runtime_registry_",
        "runtime_staging_",
        "runtime_publication_",
    )
    current: BaseException | None = error
    for _ in range(8):
        if current is None:
            break
        candidate = str(current).strip().lower()
        if (
            re.fullmatch(r"[a-z0-9_]{1,96}", candidate)
            and candidate.startswith(allowed_prefixes)
        ):
            return candidate
        current = current.__cause__ or current.__context__
    return "runtime_install_failed_after_approval_consumed"


class RuntimeConsentCandidateProvider:
    """Resolve exact v2 candidate reviews using the current signed release catalog."""

    @staticmethod
    def _candidate_installable(candidate) -> bool:
        """Require trusted probes and an installable host-matched Python closure."""
        closure = getattr(candidate, "dependency_closure", ())
        if (
            not bool(getattr(candidate, "review_metadata_complete", False))
            or not closure
            or not all(
                getattr(package, "probe_policy", None) is not None
                for package in closure
            )
        ):
            return False

        python_packages = [
            package for package in closure
            if getattr(package, "python_environment", None) is not None
        ]
        if python_packages:
            if (
                os.name == "nt"
                or len(python_packages) != 1
                or python_packages[0] != candidate.package
            ):
                return False
            environment = python_packages[0].python_environment
            if candidate.runtime_id == "comfyui":
                if (
                    environment.implementation != "cpython"
                    or environment.version != "3.13"
                    or candidate.target
                    != ("darwin", "arm64", "metal", "macos-arm64")
                    or sys.platform != "darwin"
                    or platform.machine().lower() not in {"arm64", "aarch64"}
                    or len(environment.wheels) > 128
                ):
                    return False
                try:
                    from packaging.version import Version

                    if (
                        Version(platform.mac_ver()[0]) < Version("15.0")
                        or not SystemProfiler._metal_support()
                    ):
                        return False
                except (TypeError, ValueError):
                    return False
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
            else:
                if (
                    environment.implementation != sys.implementation.name
                    or environment.version
                    != f"{sys.version_info.major}.{sys.version_info.minor}"
                ):
                    return False
                supported_tags = set(sys_tags())
            try:
                for wheel in environment.wheels:
                    _project, _version, _build, wheel_tags = parse_wheel_filename(
                        wheel.filename
                    )
                    if not wheel_tags.intersection(supported_tags):
                        return False
            except (AttributeError, TypeError, ValueError):
                return False

        if getattr(candidate, "runtime_id", None) == "diffusers":
            return (
                getattr(candidate, "target", None)
                in {
                    ("linux", "x86_64", "cuda", "generic"),
                    ("darwin", "arm64", "metal", "macos-arm64"),
                }
                and getattr(candidate.package, "python_environment", None) is not None
            )
        return True

    def __init__(
        self,
        *,
        app_version: str | None,
        capabilities: tuple[str, ...] = (),
        model_format_inspectors: tuple[object, ...] = (),
    ) -> None:
        if (
            not isinstance(capabilities, tuple)
            or any(
                not isinstance(value, str)
                or not re.fullmatch(r"[a-z][a-z0-9._-]{0,127}", value)
                for value in capabilities
            )
            or len(set(capabilities)) != len(capabilities)
        ):
            raise ValueError("runtime_capabilities_required")
        if not isinstance(model_format_inspectors, tuple):
            raise TypeError("model_format_inspectors_must_be_tuple")
        self._app_version = app_version
        self._capabilities = capabilities
        self._model_format_inspectors = model_format_inspectors
        self._lock = threading.RLock()
        self._config = None
        self._storage = None
        self._replay_store = None
        self._last_trusted_catalog = None

    def register_runtime_capabilities(self, capabilities: tuple[str, ...]) -> None:
        """Register capabilities contributed by trusted app-owned inference adapters."""
        if not isinstance(capabilities, tuple) or any(
            not isinstance(value, str)
            or not re.fullmatch(r"[a-z][a-z0-9._-]{0,127}", value)
            for value in capabilities
        ):
            raise RuntimeConsentCandidateProviderError("runtime_capabilities_invalid")
        with self._lock:
            self._capabilities = tuple(sorted(set(self._capabilities).union(capabilities)))

    def register_model_format_inspector(self, inspector: object) -> None:
        """Register one trusted application-owned format adapter.

        Registration is an application-composition operation, never an HTTP or
        model-metadata operation. Duplicate format identifiers are rejected.
        """
        format_id = getattr(inspector, "format_id", None)
        if (
            not isinstance(format_id, str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9._+-]{0,127}", format_id)
            or not callable(getattr(inspector, "inspect", None))
        ):
            raise RuntimeConsentCandidateProviderError("model_format_inspector_invalid")
        with self._lock:
            if any(
                getattr(item, "format_id", None) == format_id
                for item in self._model_format_inspectors
            ):
                raise RuntimeConsentCandidateProviderError("model_format_inspector_duplicate")
            self._model_format_inspectors = (*self._model_format_inspectors, inspector)

    async def list_reviews(self) -> tuple[RuntimeConsentReview, ...]:
        signed_error = None
        try:
            signed_reviews = await asyncio.to_thread(self._resolve_reviews)
        except RuntimeConsentCandidateProviderError as exc:
            signed_reviews = ()
            signed_error = exc

        direct_error = None
        try:
            direct_review = await self._resolve_openvino_direct_review()
        except RuntimeConsentCandidateProviderError as exc:
            direct_review = None
            direct_error = exc

        mlx_lm_error = None
        try:
            mlx_lm_review = await self._resolve_mlx_lm_direct_review()
        except RuntimeConsentCandidateProviderError as exc:
            mlx_lm_review = None
            mlx_lm_error = exc

        llama_cpp_error = None
        try:
            llama_cpp_review = await self._resolve_llama_cpp_direct_review()
        except RuntimeConsentCandidateProviderError as exc:
            llama_cpp_review = None
            llama_cpp_error = exc

        stable_diffusion_cpp_error = None
        try:
            stable_diffusion_cpp_review = (
                await self._resolve_stable_diffusion_cpp_direct_review()
            )
        except RuntimeConsentCandidateProviderError as exc:
            stable_diffusion_cpp_review = None
            stable_diffusion_cpp_error = exc

        if not signed_reviews and all(
            item is None for item in (
                direct_review, mlx_lm_review, llama_cpp_review,
                stable_diffusion_cpp_review,
            )
        ):
            for error in (
                signed_error, direct_error, mlx_lm_error, llama_cpp_error,
                stable_diffusion_cpp_error,
            ):
                if error is not None:
                    raise error
        return signed_reviews + tuple(
            item for item in (
                direct_review, mlx_lm_review, llama_cpp_review,
                stable_diffusion_cpp_review,
            )
            if item is not None
        )

    async def list_reviews_for_runtime(
        self, runtime_id: str
    ) -> tuple[RuntimeConsentReview, ...]:
        """Resolve only the requested engine family for a runtime-card review.

        The standalone Diffusers card may use its signed Manifest v2 candidate
        or the exact host-compatible official PyPI wheelhouse. It must not trigger
        unrelated OpenVINO, MLX-LM or GitHub release discovery. The llama.cpp card
        keeps its signed-catalog fallback alongside its official GitHub release lookup.
        ComfyUI uses only its signed package catalog and never fans out to other
        engines' direct upstream resolvers.
        """
        if runtime_id == "diffusers":
            try:
                signed = await asyncio.to_thread(self._resolve_reviews)
            except RuntimeConsentCandidateProviderError:
                signed = ()
            direct = await self._resolve_diffusers_direct_review()
            return tuple(
                review for review in signed
                if review.identity.runtime_id == "diffusers"
            ) + ((direct,) if direct is not None else ())

        if runtime_id == "comfyui":
            signed = await asyncio.to_thread(self._resolve_reviews)
            return tuple(
                review for review in signed
                if review.identity.runtime_id == runtime_id
            )

        if runtime_id not in {"llama.cpp-cli", "stable-diffusion.cpp"}:
            reviews = await self.list_reviews()
            return tuple(
                review for review in reviews
                if review.identity.runtime_id == runtime_id
            )

        async def signed_reviews() -> tuple[RuntimeConsentReview, ...]:
            try:
                return await asyncio.to_thread(self._resolve_reviews)
            except RuntimeConsentCandidateProviderError:
                return ()

        direct_resolver = (
            self._resolve_llama_cpp_direct_review
            if runtime_id == "llama.cpp-cli"
            else self._resolve_stable_diffusion_cpp_direct_review
        )
        signed, direct = await asyncio.gather(
            signed_reviews(), direct_resolver()
        )
        return signed + ((direct,) if direct is not None else ())

    async def review_diffusers_offline_bundle(
        self,
        archive_path: str,
        archive_sha256: str,
    ) -> RuntimeConsentReview:
        """Import and review one exact transferred archive in private app storage."""
        return await asyncio.to_thread(
            self._review_diffusers_offline_bundle,
            archive_path,
            archive_sha256,
        )

    def _assert_diffusers_offline_host(self, storage: ManagedInferenceStorage) -> None:
        import platform as host_platform

        from packaging.version import Version

        if (
            sys.implementation.name != "cpython"
            or f"{sys.version_info.major}.{sys.version_info.minor}" != "3.14"
        ):
            raise RuntimeConsentCandidateProviderError(
                "diffusers_offline_runtime_host_unsupported"
            )
        profile = SystemProfiler().profile_system(
            storage_path=storage.app_state_root.parent
        )
        target = PlatformCapabilityDetector.detect_profile(
            profile,
            metal_supported=SystemProfiler._metal_support(),
        )
        if (
            (target.os_name, target.architecture, target.backend, target.abi)
            != ("darwin", "arm64", "metal", "macos-arm64")
            or not SystemProfiler._metal_support()
        ):
            raise RuntimeConsentCandidateProviderError(
                "diffusers_offline_runtime_host_unsupported"
            )
        try:
            macos_version = Version(host_platform.mac_ver()[0])
        except (TypeError, ValueError) as exc:
            raise RuntimeConsentCandidateProviderError(
                "diffusers_offline_macos_version_unavailable"
            ) from exc
        if macos_version < Version("15.0"):
            raise RuntimeConsentCandidateProviderError(
                "diffusers_offline_runtime_host_unsupported"
            )

    @staticmethod
    def _diffusers_offline_installed_version(storage: ManagedInferenceStorage) -> str | None:
        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        records = ManagedRuntimeRegistry(storage.app_state_root).list()
        installed = [
            item for item in records
            if item.runtime_id == "diffusers" and item.target == target
        ]
        active = [item for item in installed if item.active]
        selected = active[0] if len(active) == 1 else (
            installed[0] if len(installed) == 1 else None
        )
        if installed and selected is None:
            raise RuntimeConsentCandidateProviderError(
                "diffusers_offline_installed_baseline_ambiguous"
            )
        return selected.version if selected is not None else None

    def _review_diffusers_offline_bundle(
        self,
        archive_path: str,
        archive_sha256: str,
    ) -> RuntimeConsentReview:
        from agent.inference.diffusers_offline_bundle_candidate import (
            DiffusersOfflineRuntimeCandidate,
        )
        from agent.inference.diffusers_offline_bundle_store import (
            DiffusersOfflineBundleStore,
            DiffusersOfflineBundleStoreError,
        )
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview

        try:
            storage = ManagedInferenceStorage.from_environment()
            self._assert_diffusers_offline_host(storage)
            bundle = DiffusersOfflineBundleStore(storage.app_state_root).import_bundle(
                archive_path,
                expected_archive_sha256=archive_sha256,
            )
            candidate = DiffusersOfflineRuntimeCandidate.from_verified_bundle(bundle)
            installed_version = self._diffusers_offline_installed_version(storage)
            return RuntimeConsentReview.from_diffusers_offline_candidate(
                candidate,
                installed_version=installed_version,
            )
        except RuntimeConsentCandidateProviderError:
            raise
        except (
            DiffusersOfflineBundleStoreError,
            ManagedInferenceStorageError,
            OSError,
            ValueError,
            RuntimeError,
        ) as exc:
            code = str(exc).strip().lower()
            if not (
                re.fullmatch(r"[a-z0-9_]{1,96}", code)
                and code.startswith("diffusers_offline_")
            ):
                code = "diffusers_offline_bundle_review_unavailable"
            raise RuntimeConsentCandidateProviderError(code) from exc

    def _resolve_offline_diffusers_review(
        self,
        identity: RuntimeConsentIdentity,
    ) -> RuntimeConsentReview | None:
        from agent.inference.diffusers_offline_bundle_candidate import (
            DiffusersOfflineRuntimeCandidate,
        )
        from agent.inference.diffusers_offline_bundle_store import (
            DiffusersOfflineBundleStore,
            DiffusersOfflineBundleStoreError,
        )
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview

        try:
            storage = ManagedInferenceStorage.from_environment()
            self._assert_diffusers_offline_host(storage)
            bundle = DiffusersOfflineBundleStore(storage.app_state_root).verify(
                identity.archive_sha256
            )
            candidate = DiffusersOfflineRuntimeCandidate.from_verified_bundle(bundle)
            installed_version = self._diffusers_offline_installed_version(storage)
            review = RuntimeConsentReview.from_diffusers_offline_candidate(
                candidate,
                installed_version=installed_version,
            )
            return review if review.identity == identity else None
        except RuntimeConsentCandidateProviderError:
            raise
        except (
            DiffusersOfflineBundleStoreError,
            ManagedInferenceStorageError,
            OSError,
            ValueError,
            RuntimeError,
        ) as exc:
            code = str(exc).strip().lower()
            if (
                code == "diffusers_offline_bundle_not_found"
                or code == "diffusers_offline_stored_bundle_verification_failed"
            ):
                return None
            if not (
                re.fullmatch(r"[a-z0-9_]{1,96}", code)
                and code.startswith("diffusers_offline_")
            ):
                code = "diffusers_offline_bundle_revalidation_failed"
            raise RuntimeConsentCandidateProviderError(code) from exc

    async def review_comfyui_unsigned_offline_bundle(
        self, archive_path: str, archive_sha256: str
    ) -> RuntimeConsentReview:
        return await asyncio.to_thread(
            self._review_comfyui_unsigned_offline_bundle, archive_path, archive_sha256
        )

    def _comfyui_unsigned_review_from_bundle(self, bundle):
        from agent.inference.comfyui_unsigned_offline_bundle_candidate import (
            ComfyUIUnsignedRuntimeCandidate,
        )
        candidate = ComfyUIUnsignedRuntimeCandidate.from_verified_bundle(bundle)
        identity = RuntimeConsentIdentity.from_comfyui_unsigned_candidate(candidate)
        installed = [
            item for item in ManagedRuntimeRegistry(
                ManagedInferenceStorage.from_environment().app_state_root
            ).list()
            if item.runtime_id == "comfyui"
            and item.target == PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        ]
        active = [item for item in installed if item.active]
        selected = active[0] if len(active) == 1 else (installed[0] if len(installed) == 1 else None)
        if installed and selected is None:
            raise RuntimeConsentCandidateProviderError("comfyui_offline_installed_baseline_ambiguous")
        return RuntimeConsentReview(
            identity=identity,
            package_size_bytes=candidate.archive_size_bytes,
            package_sha256=candidate.archive_sha256,
            artifact_url=None,
            license_id="NOASSERTION",
            source_url="https://github.com/comfyanonymous/ComfyUI",
            source_revision=candidate.upstream_commit,
            provenance_url=f"https://github.com/comfyanonymous/ComfyUI/commit/{candidate.upstream_commit}",
            dependency_ids=tuple(
                f"{name}@{version}" for _kind, name, version, _size, _digest in candidate.packages
            ),
            review_metadata_complete=False,
            is_update=selected is not None and selected.version != candidate.version,
            installed_version=selected.version if selected is not None else None,
            review_details=(
                "publisher_identity_unverified",
                "signed_candidate_binding_absent",
                "dependency_closure_not_proven",
                "license_and_sbom_review_required",
                "offline_execution_isolation_not_validated",
            ),
        )

    def _review_comfyui_unsigned_offline_bundle(self, archive_path: str, archive_sha256: str):
        from agent.inference.comfyui_unsigned_offline_bundle_store import (
            ComfyUIUnsignedBundleStore,
        )
        try:
            storage = ManagedInferenceStorage.from_environment()
            if (
                sys.implementation.name != "cpython"
                or f"{sys.version_info.major}.{sys.version_info.minor}" != "3.13"
                or sys.platform != "darwin"
                or platform.machine().lower() not in {"arm64", "aarch64"}
                or not SystemProfiler._metal_support()
            ):
                raise RuntimeConsentCandidateProviderError("comfyui_unsigned_runtime_host_unsupported")
            bundle = ComfyUIUnsignedBundleStore(storage.app_state_root).import_bundle(
                archive_path, expected_archive_sha256=archive_sha256
            )
            return self._comfyui_unsigned_review_from_bundle(bundle)
        except RuntimeConsentCandidateProviderError:
            raise
        except Exception as exc:
            code = str(exc).strip().lower()
            if not (re.fullmatch(r"[a-z0-9_]{1,96}", code) and code.startswith("comfyui_bundle_")):
                code = "comfyui_unsigned_bundle_review_unavailable"
            raise RuntimeConsentCandidateProviderError(code) from exc

    def _resolve_comfyui_unsigned_offline_review(self, identity: RuntimeConsentIdentity):
        from agent.inference.comfyui_unsigned_offline_bundle_store import (
            ComfyUIUnsignedBundleStore,
        )
        try:
            storage = ManagedInferenceStorage.from_environment()
            if (
                sys.implementation.name != "cpython"
                or f"{sys.version_info.major}.{sys.version_info.minor}" != "3.13"
                or sys.platform != "darwin"
                or platform.machine().lower() not in {"arm64", "aarch64"}
                or not SystemProfiler._metal_support()
            ):
                return None
            bundle = ComfyUIUnsignedBundleStore(storage.app_state_root).verify(identity.archive_sha256)
            review = self._comfyui_unsigned_review_from_bundle(bundle)
            return review if review.identity == identity else None
        except Exception as exc:
            if "not_found" in str(exc).lower():
                return None
            raise RuntimeConsentCandidateProviderError("comfyui_unsigned_bundle_revalidation_failed") from exc

    async def resolve_current(
        self, identity: RuntimeConsentIdentity
    ) -> RuntimeConsentReview | None:
        if not isinstance(identity, RuntimeConsentIdentity):
            raise RuntimeConsentCandidateProviderError("runtime_consent_identity_required")
        if identity.source_kind == "comfyui_offline_bundle":
            return await asyncio.to_thread(
                self._resolve_comfyui_unsigned_offline_review, identity
            )
        if identity.source_kind == "offline_bundle":
            return await asyncio.to_thread(
                self._resolve_offline_diffusers_review,
                identity,
            )
        if identity.source_kind == "direct_upstream_pypi":
            resolver = {
                "openvino": self._resolve_openvino_direct_review,
                "mlx-lm": self._resolve_mlx_lm_direct_review,
                "diffusers": self._resolve_diffusers_direct_review,
            }.get(identity.runtime_id)
            if resolver is None:
                return None
            review = await resolver()
            return review if review is not None and review.identity == identity else None
        if identity.source_kind == "direct_upstream_release":
            resolver = {
                "llama.cpp-cli": self._resolve_llama_cpp_direct_review,
                "stable-diffusion.cpp": self._resolve_stable_diffusion_cpp_direct_review,
            }.get(identity.runtime_id)
            if resolver is None:
                return None
            review = await resolver()
            return review if review is not None and review.identity == identity else None
        reviews = await self.list_reviews()
        return next((item for item in reviews if item.identity == identity), None)

    async def _resolve_openvino_direct_review(self) -> RuntimeConsentReview | None:
        """Re-resolve PyPI metadata and bind an existing verified wheelhouse to consent."""
        from agent.inference.openvino_pypi_acquisition import (
            OpenVinoPyPiReleaseResolver,
            OpenVinoPyPiResolutionError,
        )
        from agent.inference.openvino_runtime_candidate import (
            OpenVinoDirectUpstreamCandidate,
            OpenVinoRuntimeCandidateError,
        )

        try:
            storage = ManagedInferenceStorage.from_environment()
        except (ManagedInferenceStorageError, OSError, ValueError):
            return None

        wheelhouse_root = storage.app_state_root / "openvino-wheelhouses"
        if wheelhouse_root.is_symlink() or not wheelhouse_root.is_dir():
            return None
        try:
            if os.name != "nt" and wheelhouse_root.stat().st_mode & 0o077:
                raise RuntimeConsentCandidateProviderError(
                    "openvino_direct_upstream_storage_permissions_rejected"
                )
            profile = await asyncio.to_thread(
                SystemProfiler().profile_system,
                storage_path=storage.app_state_root.parent,
            )
            target = await asyncio.to_thread(
                PlatformCapabilityDetector.detect,
                system=profile.os_name,
                machine=profile.architecture,
            )
            python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
            release_set = await OpenVinoPyPiReleaseResolver().resolve(
                os_name=target.os_name,
                architecture=target.architecture,
                python_version=python_version,
                python_implementation=sys.implementation.name,
            )
            wheelhouse = wheelhouse_root / release_set.wheelhouse_fingerprint
            if wheelhouse.is_symlink() or not wheelhouse.is_dir():
                return None
            acquisition_result = {
                "wheelhouse_id": release_set.wheelhouse_fingerprint,
                "byte_verification_status": "verified_against_pypi_release_metadata",
                "trust_status": "pypi_release_metadata_only",
                "publisher_identity_verified": False,
                "signed_candidate_bound": False,
                "installable": False,
                "installation_status": "not_installed",
            }
            candidate = await asyncio.to_thread(
                OpenVinoDirectUpstreamCandidate.from_acquired_wheelhouse,
                release_set,
                wheelhouse_root=wheelhouse_root,
                acquisition_result=acquisition_result,
            )
            runtime_target = PlatformTarget(
                "darwin", "arm64", "cpu", "macos-arm64"
            )
            installed_records = await asyncio.to_thread(
                ManagedRuntimeRegistry(storage.app_state_root).list
            )
            installed = [
                item for item in installed_records
                if item.runtime_id == "openvino" and item.target == runtime_target
            ]
            active = [item for item in installed if item.active]
            selected = active[0] if len(active) == 1 else (
                installed[0] if len(installed) == 1 else None
            )
            if installed and selected is None:
                raise RuntimeConsentCandidateProviderError(
                    "openvino_direct_upstream_installed_baseline_ambiguous"
                )
            installed_version = None
            if selected is not None:
                package_versions = dict(getattr(selected, "installed_packages", ()))
                installed_version = package_versions.get("openvino")
                if not isinstance(installed_version, str) or not installed_version.strip():
                    raise RuntimeConsentCandidateProviderError(
                        "openvino_direct_upstream_installed_baseline_unknown"
                    )
            return RuntimeConsentReview.from_openvino_direct_candidate(
                candidate,
                release_set,
                installed_version=installed_version,
            )
        except RuntimeConsentCandidateProviderError:
            raise
        except (
            OpenVinoPyPiResolutionError,
            OpenVinoRuntimeCandidateError,
            ManagedInferenceStorageError,
            OSError,
            ValueError,
            RuntimeError,
        ) as exc:
            raise RuntimeConsentCandidateProviderError(
                "openvino_direct_upstream_review_unavailable"
            ) from exc

    async def _resolve_mlx_lm_direct_review(self) -> RuntimeConsentReview | None:
        """Re-resolve PyPI metadata and bind an existing verified wheelhouse to consent."""
        from agent.inference.mlx_lm_pypi_acquisition import (
            MlxLmPyPiReleaseResolver,
            MlxLmPyPiResolutionError,
        )
        from agent.inference.mlx_lm_runtime_candidate import (
            MlxLmDirectUpstreamCandidate,
            MlxLmRuntimeCandidateError,
        )

        try:
            storage = ManagedInferenceStorage.from_environment()
        except (ManagedInferenceStorageError, OSError, ValueError):
            return None

        wheelhouse_root = storage.app_state_root / "mlx-lm-wheelhouses"
        if wheelhouse_root.is_symlink() or not wheelhouse_root.is_dir():
            return None
        try:
            if os.name != "nt" and wheelhouse_root.stat().st_mode & 0o077:
                raise RuntimeConsentCandidateProviderError(
                    "mlx_lm_direct_upstream_storage_permissions_rejected"
                )
            profile = await asyncio.to_thread(
                SystemProfiler().profile_system,
                storage_path=storage.app_state_root.parent,
            )
            target = await asyncio.to_thread(
                PlatformCapabilityDetector.detect_profile,
                profile,
                metal_supported=SystemProfiler._metal_support(),
            )
            if target.backend != "metal":
                return None
            python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
            release_set = await MlxLmPyPiReleaseResolver().resolve(
                os_name=target.os_name,
                architecture=target.architecture,
                python_version=python_version,
                python_implementation=sys.implementation.name,
            )
            wheelhouse = wheelhouse_root / release_set.wheelhouse_fingerprint
            if wheelhouse.is_symlink() or not wheelhouse.is_dir():
                return None
            acquisition_result = {
                "wheelhouse_id": release_set.wheelhouse_fingerprint,
                "byte_verification_status": "verified_against_pypi_release_metadata",
                "trust_status": "pypi_release_metadata_only",
                "publisher_identity_verified": False,
                "signed_candidate_bound": False,
                "installable": False,
                "installation_status": "not_installed",
            }
            candidate = await asyncio.to_thread(
                MlxLmDirectUpstreamCandidate.from_acquired_wheelhouse,
                release_set,
                wheelhouse_root=wheelhouse_root,
                acquisition_result=acquisition_result,
            )
            runtime_target = PlatformTarget(
                "darwin", "arm64", "metal", "macos-arm64"
            )
            installed_records = await asyncio.to_thread(
                ManagedRuntimeRegistry(storage.app_state_root).list
            )
            installed = [
                item for item in installed_records
                if item.runtime_id == "mlx-lm" and item.target == runtime_target
            ]
            active = [item for item in installed if item.active]
            selected = active[0] if len(active) == 1 else (
                installed[0] if len(installed) == 1 else None
            )
            if installed and selected is None:
                raise RuntimeConsentCandidateProviderError(
                    "mlx_lm_direct_upstream_installed_baseline_ambiguous"
                )
            installed_version = None
            if selected is not None:
                package_versions = dict(getattr(selected, "installed_packages", ()))
                installed_version = package_versions.get("mlx-lm")
                if not isinstance(installed_version, str) or not installed_version.strip():
                    raise RuntimeConsentCandidateProviderError(
                        "mlx_lm_direct_upstream_installed_baseline_unknown"
                    )
            return RuntimeConsentReview.from_mlx_lm_direct_candidate(
                candidate,
                release_set,
                installed_version=installed_version,
            )
        except RuntimeConsentCandidateProviderError:
            raise
        except (
            MlxLmPyPiResolutionError,
            MlxLmRuntimeCandidateError,
            ManagedInferenceStorageError,
            OSError,
            ValueError,
            RuntimeError,
        ) as exc:
            raise RuntimeConsentCandidateProviderError(
                "mlx_lm_direct_upstream_review_unavailable"
            ) from exc


    async def _resolve_diffusers_direct_review(self) -> RuntimeConsentReview | None:
        """Resolve the pinned PyPI closure into a metadata-only consent candidate."""
        from agent.inference.diffusers_pypi_acquisition import (
            DiffusersPyPiReleaseResolver,
            DiffusersPyPiResolutionError,
        )
        from agent.inference.diffusers_runtime_candidate import (
            DiffusersDirectUpstreamCandidate,
            DiffusersRuntimeCandidateError,
        )

        try:
            storage = ManagedInferenceStorage.from_environment()
        except (ManagedInferenceStorageError, OSError, ValueError):
            return None

        try:
            profile = await asyncio.to_thread(
                SystemProfiler().profile_system,
                storage_path=storage.app_state_root.parent,
            )
            target = await asyncio.to_thread(
                PlatformCapabilityDetector.detect_profile,
                profile,
                metal_supported=SystemProfiler._metal_support(),
            )
            if target.backend != "metal":
                return None
            import platform as host_platform

            from packaging.version import Version

            try:
                macos_version = Version(host_platform.mac_ver()[0])
            except (TypeError, ValueError) as exc:
                raise RuntimeConsentCandidateProviderError(
                    "diffusers_macos_version_unavailable"
                ) from exc
            if macos_version < Version("15.0"):
                return None
            python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
            # The pinned macOS wheelhouse targets CPython 3.14. A frozen
            # executable is not a Python CLI and cannot bootstrap this venv.
            if (
                python_version != "3.14"
                or sys.implementation.name != "cpython"
                or getattr(sys, "frozen", False)
                or not sys.executable
                or not os.path.isfile(sys.executable)
            ):
                return None
            release_set = await DiffusersPyPiReleaseResolver().resolve(
                os_name=target.os_name,
                architecture=target.architecture,
                python_version=python_version,
                python_implementation=sys.implementation.name,
            )
            candidate = DiffusersDirectUpstreamCandidate.from_release_set(release_set)
            runtime_target = PlatformTarget(
                "darwin", "arm64", "metal", "macos-arm64"
            )
            installed_records = await asyncio.to_thread(
                ManagedRuntimeRegistry(storage.app_state_root).list
            )
            installed = [
                item for item in installed_records
                if item.runtime_id == "diffusers" and item.target == runtime_target
            ]
            active = [item for item in installed if item.active]
            selected = active[0] if len(active) == 1 else (
                installed[0] if len(installed) == 1 else None
            )
            if installed and selected is None:
                raise RuntimeConsentCandidateProviderError(
                    "diffusers_direct_upstream_installed_baseline_ambiguous"
                )
            installed_version = None
            if selected is not None:
                package_versions = dict(getattr(selected, "installed_packages", ()))
                installed_version = package_versions.get("diffusers")
                if not isinstance(installed_version, str) or not installed_version.strip():
                    raise RuntimeConsentCandidateProviderError(
                        "diffusers_direct_upstream_installed_baseline_unknown"
                    )
            # The installer executes with this already-running Backend's
            # CPython. No XPC helper, embedded Worker or Worker capability probe
            # participates in Direct PyPI Diffusers installation.
            return RuntimeConsentReview.from_diffusers_direct_candidate(
                candidate,
                release_set,
                installed_version=installed_version,
                backend_execution_available=True,
                backend_readiness_code="backend_local_python_available",
            )
        except RuntimeConsentCandidateProviderError:
            raise
        except (
            DiffusersPyPiResolutionError,
            DiffusersRuntimeCandidateError,
            ManagedInferenceStorageError,
            OSError,
            ValueError,
            RuntimeError,
        ) as exc:
            raise RuntimeConsentCandidateProviderError(
                "diffusers_direct_upstream_review_unavailable"
            ) from exc

    def resolve_trusted_candidate(self, runtime_id: str, version: str):
        """Return one exact candidate from a freshly verified release manifest.

        This synchronous adapter is intended for the activation controller's
        release-owned candidate_lookup boundary. It never provisions replay
        state and returns no candidate when the current trusted catalog does not
        contain the exact identity for this host and application version.
        """
        if (
            not isinstance(runtime_id, str)
            or not runtime_id.strip()
            or not isinstance(version, str)
            or not version.strip()
        ):
            raise RuntimeConsentCandidateProviderError("runtime_candidate_identity_invalid")
        with self._lock:
            try:
                _manifest, _target, resolution, _storage = self._load_trusted_catalog()
                candidate = next(
                    (
                        item for item in resolution.candidates
                        if item.runtime_id == runtime_id
                        and item.version == version
                        and self._candidate_installable(item)
                    ),
                    None,
                )
                if candidate is None:
                    raise RuntimeConsentCandidateProviderError(
                        "runtime_trusted_candidate_unavailable"
                    )
                return candidate
            except RuntimeConsentCandidateProviderError:
                raise
            except Exception as exc:
                raise RuntimeConsentCandidateProviderError(
                    "runtime_candidate_review_unavailable"
                ) from exc

    def resolve_extension_candidate(self, verified_descriptor, plan) -> RuntimeConsentReview:
        """Bind a signed Extension plan to the current trusted UMRMP v2 package candidate.

        The descriptor cannot supply missing Manifest v2 fields or authorize
        installation. The returned review is backed by the existing signed
        catalog, replay checkpoint, consent API and installer pipeline.
        """
        from agent.inference.runtime_extension_umrmp_bridge import (
            RuntimeExtensionUMRMPBridge,
            RuntimeExtensionUMRMPBridgeError,
        )

        with self._lock:
            try:
                manifest, target, _resolution, storage = self._load_trusted_catalog()
                candidate = RuntimeExtensionUMRMPBridge().resolve_candidate(
                    verified_descriptor=verified_descriptor,
                    plan=plan,
                    trusted_manifest=manifest,
                    target=(
                        target.os_name,
                        target.architecture,
                        target.backend,
                        target.abi,
                    ),
                    app_version=self._app_version,
                    capabilities=self._capabilities,
                )
                if not self._candidate_installable(candidate):
                    raise RuntimeConsentCandidateProviderError(
                        "runtime_extension_candidate_not_installable"
                    )
                active = ManagedRuntimeRegistry(storage.app_state_root).active(
                    candidate.runtime_id,
                    PlatformTarget(*candidate.target),
                )
                return RuntimeConsentReview.from_candidate(
                    candidate,
                    installed_version=active.version if active is not None else None,
                )
            except (RuntimeConsentCandidateProviderError, RuntimeExtensionUMRMPBridgeError):
                raise
            except Exception as exc:
                raise RuntimeConsentCandidateProviderError(
                    "runtime_extension_candidate_unavailable"
                ) from exc

    def resolve_trusted_probe_policy(self, record):
        """Resolve signed probe policy for one exact installed artifact identity.

        The policy is read only from a fresh trust-verified v2 manifest. The
        manifest sequence/digest and candidate fingerprint must match the
        installed record, including when the record is a dependency package.
        """
        required = (
            "runtime_id", "version", "target", "package_sha256",
            "manifest_sequence", "manifest_sha256", "candidate_fingerprint",
            "entrypoint",
        )
        if any(not hasattr(record, field) for field in required):
            raise RuntimeConsentCandidateProviderError("runtime_probe_record_invalid")
        target = (
            record.target.os_name,
            record.target.architecture,
            record.target.backend,
            record.target.abi,
        )
        with self._lock:
            try:
                cached = self._last_trusted_catalog
                if (
                    cached is not None
                    and cached[0].verified.expires_at > datetime.now(UTC)
                    and cached[0].verified.manifest_sequence == record.manifest_sequence
                    and cached[0].verified.payload_sha256 == record.manifest_sha256
                ):
                    _manifest, detected_target, resolution, _storage = cached
                else:
                    _manifest, detected_target, resolution, _storage = self._load_trusted_catalog()
                if target != (
                    detected_target.os_name,
                    detected_target.architecture,
                    detected_target.backend,
                    detected_target.abi,
                ):
                    raise RuntimeConsentCandidateProviderError("runtime_probe_target_mismatch")
                matches = []
                for candidate in resolution.candidates:
                    if (
                        candidate.manifest_sequence != record.manifest_sequence
                        or candidate.manifest_sha256 != record.manifest_sha256
                        or candidate.candidate_fingerprint != record.candidate_fingerprint
                    ):
                        continue
                    for package in candidate.dependency_closure:
                        if (
                            package.runtime_id == record.runtime_id
                            and package.version == record.version
                            and package.target == target
                            and package.archive.sha256 == record.package_sha256
                            and package.entrypoint.path == record.entrypoint
                        ):
                            matches.append(package)
                if len(matches) != 1:
                    raise RuntimeConsentCandidateProviderError(
                        "runtime_probe_signed_package_identity_unavailable"
                    )
                return matches[0].probe_policy
            except RuntimeConsentCandidateProviderError:
                raise
            except Exception as exc:
                raise RuntimeConsentCandidateProviderError(
                    "runtime_probe_policy_resolution_failed"
                ) from exc

    def activation_storage(self) -> ManagedInferenceStorage:
        """Return the validated app storage after opening the existing replay state.

        This is a local-only composition check: it does not fetch a manifest,
        create replay state, or provision managed directories.
        """
        with self._lock:
            _config, storage, _replay_store = self._ensure_acquisition_context()
            return storage

    def activation_target(self) -> PlatformTarget:
        """Resolve the exact local host target without fetching a manifest.

        This is used only by the release startup composition. Host accelerator
        selection follows the same explicit Metal capability check as catalog
        resolution; no backend or ABI is inferred from GPU identity alone.
        """
        with self._lock:
            _config, storage, _replay_store = self._ensure_acquisition_context()
            profile = SystemProfiler().profile_system(
                storage_path=storage.app_state_root.parent
            )
            return PlatformCapabilityDetector.detect_profile(
                profile,
                metal_supported=SystemProfiler._metal_support(),
            )

    def _ensure_acquisition_context(self):
        if self._config is None:
            if not isinstance(self._app_version, str) or not self._app_version.strip():
                raise RuntimeConsentCandidateProviderError("runtime_app_version_unavailable")
            raw_config = os.environ.get("MYAGENT_RUNTIME_ACQUISITION_CONFIG")
            if not isinstance(raw_config, str) or not raw_config.strip() or len(raw_config) > 65536:
                raise RuntimeConsentCandidateProviderError("runtime_acquisition_config_unavailable")
            config_document = json.loads(
                raw_config,
                object_pairs_hook=self._reject_duplicate_keys,
            )
            config = RuntimeAcquisitionConfig.from_mapping(config_document)
            if (
                os.environ.get("MYAGENT_RUNTIME_DEBUG_MODE") == "1"
                and not config.trust_store.trust_domain.startswith("myagent-debug-")
            ):
                raise RuntimeConsentCandidateProviderError(
                    "runtime_debug_trust_domain_not_isolated"
                )
            storage = ManagedInferenceStorage.from_environment()
            if storage.app_state_root.is_symlink() or not storage.app_state_root.is_dir():
                raise RuntimeConsentCandidateProviderError("app_state_root_unavailable")
            replay_owner = RuntimeManifestReplayStateOwner(
                storage.app_state_root,
                trust_domain=config.trust_store.trust_domain,
            )
            replay_store = replay_owner.open_existing()
            self._config = config
            self._storage = storage
            self._replay_store = replay_store
        return self._config, self._storage, self._replay_store

    def acquisition_status(self) -> dict[str, object]:
        """Report local acquisition prerequisites without fetching a manifest or mutating state."""
        with self._lock:
            try:
                config, _storage, _replay_store = self._ensure_acquisition_context()
            except (
                RuntimeConsentCandidateProviderError,
                RuntimeAcquisitionConfigError,
                ManagedInferenceStorageError,
                RuntimeManifestReplayStoreError,
                RuntimeManifestTrustStoreError,
                OSError,
                ValueError,
            ) as exc:
                code = str(exc)
                reason_code = (
                    code.upper()
                    if re.fullmatch(r"[a-z0-9_]{1,96}", code)
                    else "RUNTIME_ACQUISITION_NOT_CONFIGURED"
                )
                return {
                    "enabled": False,
                    "reason_code": reason_code,
                    "trust_domain": None,
                }
            return {
                "enabled": True,
                "reason_code": None,
                "trust_domain": config.trust_store.trust_domain,
            }

    def _load_trusted_catalog(self):
        """Fetch and verify the current catalog using the provider's shared replay owner."""
        config, storage, replay_store = self._ensure_acquisition_context()
        fetched = config.fetch_manifest()
        trusted_manifest = TrustedRuntimeManifestV2Loader(
            trust_store=config.trust_store,
            replay_store=replay_store,
            allowed_hosts=config.allowed_hosts,
        ).load_and_verify(fetched.payload, fetched.envelope)
        profile = SystemProfiler().profile_system(
            storage_path=storage.app_state_root.parent
        )
        target = PlatformCapabilityDetector.detect_profile(
            profile,
            metal_supported=SystemProfiler._metal_support(),
        )
        resolution = TrustedRuntimeCatalogResolver().resolve(
            trusted_manifest,
            target=(
                target.os_name,
                target.architecture,
                target.backend,
                target.abi,
            ),
            app_version=self._app_version,
            capabilities=self._capabilities,
        )
        result = (trusted_manifest, target, resolution, storage)
        self._last_trusted_catalog = result
        return result

    async def inspect_model_compatibility(
        self,
        model_path: str,
        *,
        task: str,
    ) -> dict[str, object]:
        """Inspect a managed model and match only profiles carried by the signed catalog."""
        return await asyncio.to_thread(
            self._inspect_model_compatibility,
            model_path,
            task=task,
        )

    def _inspect_model_compatibility(
        self,
        model_path: str,
        *,
        task: str,
    ) -> dict[str, object]:
        from agent.inference.inspector import ModelInspector
        from agent.inference.model_runtime_compatibility import (
            ModelRuntimeInspector,
            ModelTask,
            RuntimeCapabilityProfile,
            RuntimeCompatibilityResolver,
        )
        from agent.inference.models import ModelFormat

        if not isinstance(model_path, str) or not model_path.strip():
            raise RuntimeConsentCandidateProviderError("model_path_required")
        try:
            requested_task = ModelTask(task)
        except (TypeError, ValueError) as exc:
            raise RuntimeConsentCandidateProviderError("model_task_unsupported") from exc

        with self._lock:
            try:
                storage = ManagedInferenceStorage.from_environment()
                if storage.model_root.is_symlink() or not storage.model_root.is_dir():
                    raise RuntimeConsentCandidateProviderError("model_store_unavailable")
                model_inspector = ModelRuntimeInspector(
                    ModelInspector([storage.model_root]),
                    format_inspectors=self._model_format_inspectors,
                )
                inspected = model_inspector.inspect(model_path, task=requested_task)
                try:
                    _manifest, target, resolution, _trusted_storage = self._load_trusted_catalog()
                except Exception as exc:  # noqa: BLE001 - catalog failures are intentionally surfaced as unavailable.
                    code = str(exc)
                    reason_code = (
                        code.upper()
                        if re.fullmatch(r"[a-z0-9_]{1,96}", code)
                        else "TRUSTED_RUNTIME_CATALOG_UNAVAILABLE"
                    )
                    return {
                        "model": {
                            "format": inspected.inspection.format.value,
                            "architecture": inspected.metadata_architecture,
                            "task": requested_task.value,
                            "reason_code": inspected.reason_code,
                            "requirements_complete": inspected.requirements_complete,
                        },
                        "compatibility": "catalog_unavailable",
                        "reason_code": reason_code,
                        "candidates": [],
                        "installable": False,
                    }
                profiles = []
                candidate_by_profile = {}
                for candidate in resolution.candidates:
                    declared = candidate.package.model_compatibility
                    if declared is None:
                        continue
                    profile = RuntimeCapabilityProfile(
                        runtime_id=candidate.runtime_id,
                        target=PlatformTarget(*candidate.target),
                        supported_formats=frozenset(
                            ModelFormat(value) for value in declared.formats
                        ),
                        supported_architectures=frozenset(declared.architectures),
                        supported_tasks=frozenset(
                            ModelTask(value) for value in declared.tasks
                        ),
                        capabilities=frozenset(declared.capabilities),
                    )
                    profiles.append(profile)
                    candidate_by_profile[id(profile)] = candidate

                compatibility = RuntimeCompatibilityResolver().resolve(
                    inspected,
                    host_target=target,
                    runtime_profiles=profiles,
                )
                compatible_candidates = []
                for profile in compatibility.compatible_profiles:
                    candidate = candidate_by_profile.get(id(profile))
                    if candidate is None:
                        continue
                    # Compatibility is a model/host capability fact. Missing
                    # acquisition or probe inputs affect installability, not
                    # whether the compatible profile is returned to the caller.
                    installability_reasons = []
                    closure = getattr(candidate, "dependency_closure", ())
                    if not bool(getattr(candidate, "review_metadata_complete", False)):
                        installability_reasons.append(
                            "SIGNED_CANDIDATE_REVIEW_METADATA_INCOMPLETE"
                        )
                    if not closure:
                        installability_reasons.append("DEPENDENCY_CLOSURE_UNAVAILABLE")
                    elif any(
                        getattr(package, "probe_policy", None) is None
                        for package in closure
                    ):
                        installability_reasons.append("SIGNED_PROBE_POLICY_MISSING")
                    installable = not installability_reasons
                    compatible_candidates.append({
                        "runtime_id": candidate.runtime_id,
                        "version": candidate.version,
                        "target": list(candidate.target),
                        "manifest_sequence": candidate.manifest_sequence,
                        "manifest_sha256": candidate.manifest_sha256,
                        "candidate_fingerprint": candidate.candidate_fingerprint,
                        "compatible": True,
                        "installable": installable,
                        "installability_reason_codes": installability_reasons,
                        "installed": None,
                        "active": None,
                        "ready": False,
                    })
                return {
                    "model": {
                        "format": inspected.inspection.format.value,
                        "architecture": inspected.metadata_architecture,
                        "task": requested_task.value,
                        "reason_code": inspected.reason_code,
                        "requirements_complete": inspected.requirements_complete,
                    },
                    "compatibility": compatibility.status.value,
                    "reason_code": compatibility.reason_code,
                    "candidates": compatible_candidates,
                    "installable": any(
                        candidate["installable"] for candidate in compatible_candidates
                    ),
                    "manifest_sequence": resolution.manifest_sequence,
                    "manifest_sha256": resolution.manifest_sha256,
                }
            except RuntimeConsentCandidateProviderError:
                raise
            except Exception as exc:
                raise RuntimeConsentCandidateProviderError(
                    "model_runtime_compatibility_unavailable"
                ) from exc

    async def install_approved(
        self,
        decision_id: str,
        *,
        checkpoint=None,
        cancelled=None,
    ):
        """Consume one exact approval and install it with operation-owned progress/cancellation."""
        return await asyncio.to_thread(
            self._install_approved,
            decision_id,
            checkpoint=checkpoint,
            cancelled=cancelled,
        )

    def _install_approved(self, decision_id: str, *, checkpoint=None, cancelled=None):
        from agent.inference.runtime_consent_workflow import RuntimeConsentDecisionStore
        from agent.inference.runtime_manifest_v2_installer import (
            RuntimeManifestV2Installer,
        )
        from agent.inference.runtime_packages import PlatformTarget
        from agent.inference.runtime_registry import ManagedRuntimeRegistry
        from agent.inference.runtime_v2_downloader import RuntimeV2ResumableDownloader

        if not isinstance(decision_id, str) or len(decision_id) != 32:
            raise RuntimeConsentCandidateProviderError("runtime_approval_id_invalid")
        with self._lock:
            try:
                storage = ManagedInferenceStorage.from_environment()
            except (ManagedInferenceStorageError, OSError, ValueError) as exc:
                raise RuntimeConsentCandidateProviderError(
                    "runtime_install_storage_unavailable"
                ) from exc
            decision_store = RuntimeConsentDecisionStore(storage.app_state_root)
            decision = decision_store.get(decision_id)
            if (
                decision is None
                or decision.action != "approve"
                or decision.consumed
                or not decision.usable_approval
            ):
                raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")
            if decision.identity.source_kind == "offline_bundle":
                return self._install_diffusers_offline_approved(
                    decision_id,
                    decision_store=decision_store,
                    decision=decision,
                    storage=storage,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
            if decision.identity.source_kind == "direct_upstream_release":
                installer_method = {
                    "llama.cpp-cli": self._install_llama_cpp_approved,
                    "stable-diffusion.cpp": self._install_stable_diffusion_cpp_approved,
                }.get(decision.identity.runtime_id)
                if installer_method is None:
                    raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")
                return installer_method(
                    decision_id,
                    decision_store=decision_store,
                    decision=decision,
                    storage=storage,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
            if decision.identity.source_kind == "direct_upstream_pypi":
                installer_method = (
                    self._install_openvino_approved
                    if decision.identity.runtime_id == "openvino"
                    else self._install_mlx_lm_approved
                    if decision.identity.runtime_id == "mlx-lm"
                    else self._install_diffusers_approved
                    if decision.identity.runtime_id == "diffusers"
                    else None
                )
                if installer_method is None:
                    raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")
                return installer_method(
                    decision_id,
                    decision_store=decision_store,
                    decision=decision,
                    storage=storage,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
            if decision.identity.source_kind != "signed_manifest_v2":
                raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")
            config, storage, replay_store = self._ensure_acquisition_context()
            try:
                fetched = config.fetch_manifest()
                trusted_manifest = TrustedRuntimeManifestV2Loader(
                    trust_store=config.trust_store,
                    replay_store=replay_store,
                    allowed_hosts=config.allowed_hosts,
                ).load_and_verify(fetched.payload, fetched.envelope)
                profile = SystemProfiler().profile_system(
                    storage_path=storage.app_state_root.parent
                )
                detected = PlatformCapabilityDetector.detect_profile(
                    profile,
                    metal_supported=SystemProfiler._metal_support(),
                )
                target = (
                    detected.os_name,
                    detected.architecture,
                    detected.backend,
                    detected.abi,
                )
                if target != decision.identity.target:
                    raise RuntimeConsentCandidateProviderError("runtime_candidate_target_changed")
                resolution = TrustedRuntimeCatalogResolver().resolve(
                    trusted_manifest,
                    target=target,
                    app_version=self._app_version,
                    capabilities=self._capabilities,
                )
                candidate = next(
                    (
                        item for item in resolution.candidates
                        if item.runtime_id == decision.identity.runtime_id
                        and item.version == decision.identity.version
                        and item.target == decision.identity.target
                        and item.manifest_sequence == decision.identity.manifest_sequence
                        and item.manifest_sha256 == decision.identity.manifest_sha256
                        and item.candidate_fingerprint == decision.identity.candidate_fingerprint
                        and self._candidate_installable(item)
                    ),
                    None,
                )
                if candidate is None:
                    raise RuntimeConsentCandidateProviderError("runtime_candidate_changed_after_approval")
                active = ManagedRuntimeRegistry(storage.app_state_root).active(
                    candidate.runtime_id,
                    PlatformTarget(*candidate.target),
                )
                installed_version = active.version if active is not None else None
                if installed_version != decision.installed_version:
                    raise RuntimeConsentCandidateProviderError("runtime_installed_version_changed")
            except RuntimeConsentCandidateProviderError:
                raise
            except Exception as exc:
                raise RuntimeConsentCandidateProviderError(
                    "runtime_manifest_revalidation_failed"
                ) from exc

            consumed = decision_store.consume_approval(
                decision_id,
                identity=decision.identity,
                installed_version=decision.installed_version,
            )
            if consumed is None:
                raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")

        try:
            downloader = RuntimeV2ResumableDownloader(
                allowed_hosts=config.allowed_hosts,
            )
            installer = RuntimeManifestV2Installer(
                app_state_root=storage.app_state_root,
                runtime_root=storage.runtime_root,
                app_version=self._app_version,
                capabilities=self._capabilities,
            )
            with _RUNTIME_INSTALL_LOCK:
                return installer.install(
                    candidate=candidate,
                    trusted_manifest=trusted_manifest,
                    downloader=downloader,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except Exception as exc:
            if callable(cancelled):
                try:
                    if cancelled():
                        raise RuntimeConsentCandidateProviderError(
                            "runtime_install_cancelled"
                        ) from exc
                except RuntimeConsentCandidateProviderError:
                    raise
                except Exception:  # noqa: BLE001, S110 - preserve the original install failure if cancellation inspection itself fails.
                    pass
            raise RuntimeConsentCandidateProviderError(
                "runtime_install_failed_after_approval_consumed"
            ) from exc

    def _install_llama_cpp_approved(
        self,
        decision_id: str,
        *,
        decision_store,
        decision,
        storage: ManagedInferenceStorage,
        checkpoint=None,
        cancelled=None,
    ):
        """Re-resolve the exact approved GitHub asset, then install its native archive."""
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview
        from agent.inference.runtime_manifest_v2_installer import (
            RuntimeManifestV2Installer,
        )
        from agent.inference.runtime_upstream_acquisition import (
            OfficialGitHubRuntimeAcquirer,
        )
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        identity = decision.identity
        if (
            identity.source_kind != "direct_upstream_release"
            or identity.runtime_id != "llama.cpp-cli"
            or not isinstance(self._app_version, str)
            or not self._app_version.strip()
        ):
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")
        try:
            profile = SystemProfiler().profile_system(
                storage_path=storage.app_state_root.parent
            )
            detected = PlatformCapabilityDetector.detect_profile(
                profile,
                metal_supported=SystemProfiler._metal_support(),
            )
            if (
                (detected.os_name, detected.architecture, detected.backend, detected.abi)
                != identity.target
                or not SystemProfiler._metal_support()
            ):
                raise RuntimeConsentCandidateProviderError(
                    "llama_cpp_direct_upstream_target_changed"
                )
            acquirer = OfficialGitHubRuntimeAcquirer()
            asset = asyncio.run(
                acquirer.resolve_latest(
                    "ggml-org/llama.cpp",
                    os_name="darwin",
                    architecture="arm64",
                )
            )
            runtime_target = PlatformTarget(*identity.target)
            installed_records = ManagedRuntimeRegistry(storage.app_state_root).list()
            installed = [
                item for item in installed_records
                if item.runtime_id == "llama.cpp-cli" and item.target == runtime_target
            ]
            active = [item for item in installed if item.active]
            selected = active[0] if len(active) == 1 else (
                installed[0] if len(installed) == 1 else None
            )
            if installed and selected is None:
                raise RuntimeConsentCandidateProviderError(
                    "llama_cpp_direct_upstream_installed_baseline_ambiguous"
                )
            installed_version = selected.version if selected is not None else None
            current_review = RuntimeConsentReview.from_llama_cpp_release_review(
                OfficialRuntimeReleaseReview(asset),
                installed_version=installed_version,
            )
            expected_baseline = (
                current_review.installed_version if current_review.is_update else None
            )
            if (
                current_review.identity != identity
                or expected_baseline != decision.installed_version
            ):
                raise RuntimeConsentCandidateProviderError(
                    "runtime_candidate_changed_after_approval"
                )
            if not current_review.approval_ready:
                raise RuntimeConsentCandidateProviderError(
                    "diffusers_offline_security_review_required"
                )
        except RuntimeConsentCandidateProviderError:
            raise
        except Exception as exc:
            raise RuntimeConsentCandidateProviderError(
                "llama_cpp_direct_upstream_revalidation_failed"
            ) from exc

        consumed = decision_store.consume_approval(
            decision_id,
            identity=identity,
            installed_version=decision.installed_version,
        )
        if consumed is None:
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")

        download_result = None
        download_root = storage.app_state_root / "upstream-downloads"
        try:
            download_result = asyncio.run(
                acquirer.download(
                    asset,
                    destination_root=download_root,
                    consent=True,
                    progress=checkpoint,
                    cancelled=cancelled,
                )
            )
            installer = RuntimeManifestV2Installer(
                app_state_root=storage.app_state_root,
                runtime_root=storage.runtime_root,
                app_version=self._app_version,
                capabilities=self._capabilities or ("llama.cpp-inference",),
            )
            with _RUNTIME_INSTALL_LOCK:
                return installer.install_llama_cpp_release(
                    review=OfficialRuntimeReleaseReview(asset),
                    asset=asset,
                    download_result=download_result,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except Exception as exc:
            if callable(cancelled):
                try:
                    if cancelled():
                        raise RuntimeConsentCandidateProviderError(
                            "runtime_install_cancelled"
                        ) from exc
                except RuntimeConsentCandidateProviderError:
                    raise
                except Exception as cancellation_error:
                    raise RuntimeConsentCandidateProviderError(
                        "runtime_install_cancellation_check_failed"
                    ) from cancellation_error
            raise RuntimeConsentCandidateProviderError(
                _safe_runtime_install_failure_code(exc)
            ) from exc
        finally:
            if isinstance(download_result, dict):
                from pathlib import Path

                artifact_value = download_result.get("path")
                if isinstance(artifact_value, str):
                    artifact = Path(artifact_value)
                    try:
                        if (
                            artifact.parent == download_root
                            and not artifact.is_symlink()
                            and artifact.is_file()
                            and artifact.stat().st_nlink == 1
                        ):
                            artifact.unlink()
                    except OSError:
                        pass

    def _install_stable_diffusion_cpp_approved(
        self,
        decision_id: str,
        *,
        decision_store,
        decision,
        storage: ManagedInferenceStorage,
        checkpoint=None,
        cancelled=None,
    ):
        """Re-resolve the exact approved GitHub asset, then install its native archive."""
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview
        from agent.inference.runtime_manifest_v2_installer import (
            RuntimeManifestV2Installer,
        )
        from agent.inference.runtime_upstream_acquisition import (
            OfficialGitHubRuntimeAcquirer,
        )
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        identity = decision.identity
        if (
            identity.source_kind != "direct_upstream_release"
            or identity.runtime_id != "stable-diffusion.cpp"
            or not isinstance(self._app_version, str)
            or not self._app_version.strip()
        ):
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")
        try:
            profile = SystemProfiler().profile_system(
                storage_path=storage.app_state_root.parent
            )
            detected = PlatformCapabilityDetector.detect_profile(
                profile,
                metal_supported=SystemProfiler._metal_support(),
            )
            if (
                (detected.os_name, detected.architecture, detected.abi)
                != (identity.target[0], identity.target[1], identity.target[3])
                or identity.target[2] != "cpu"
            ):
                raise RuntimeConsentCandidateProviderError(
                    "stable_diffusion_cpp_direct_upstream_target_changed"
                )
            acquirer = OfficialGitHubRuntimeAcquirer()
            asset = asyncio.run(
                acquirer.resolve_latest(
                    "leejet/stable-diffusion.cpp",
                    os_name="darwin",
                    architecture="arm64",
                )
            )
            runtime_target = PlatformTarget(*identity.target)
            installed_records = ManagedRuntimeRegistry(storage.app_state_root).list()
            installed = [
                item for item in installed_records
                if item.runtime_id == "stable-diffusion.cpp" and item.target == runtime_target
            ]
            active = [item for item in installed if item.active]
            selected = active[0] if len(active) == 1 else (
                installed[0] if len(installed) == 1 else None
            )
            if installed and selected is None:
                raise RuntimeConsentCandidateProviderError(
                    "stable_diffusion_cpp_direct_upstream_installed_baseline_ambiguous"
                )
            installed_version = selected.version if selected is not None else None
            current_review = RuntimeConsentReview.from_stable_diffusion_cpp_release_review(
                OfficialRuntimeReleaseReview(asset),
                installed_version=installed_version,
            )
            expected_baseline = (
                current_review.installed_version if current_review.is_update else None
            )
            if (
                current_review.identity != identity
                or expected_baseline != decision.installed_version
            ):
                raise RuntimeConsentCandidateProviderError(
                    "runtime_candidate_changed_after_approval"
                )
            if not current_review.approval_ready:
                raise RuntimeConsentCandidateProviderError(
                    "stable_diffusion_cpp_release_review_not_approvable"
                )
        except RuntimeConsentCandidateProviderError:
            raise
        except Exception as exc:
            raise RuntimeConsentCandidateProviderError(
                "stable_diffusion_cpp_direct_upstream_revalidation_failed"
            ) from exc

        consumed = decision_store.consume_approval(
            decision_id,
            identity=identity,
            installed_version=decision.installed_version,
        )
        if consumed is None:
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")

        download_result = None
        download_root = storage.app_state_root / "upstream-downloads"
        try:
            download_result = asyncio.run(
                acquirer.download(
                    asset,
                    destination_root=download_root,
                    consent=True,
                    progress=checkpoint,
                    cancelled=cancelled,
                )
            )
            installer = RuntimeManifestV2Installer(
                app_state_root=storage.app_state_root,
                runtime_root=storage.runtime_root,
                app_version=self._app_version,
                capabilities=self._capabilities or ("stable-diffusion.cpp-inference",),
            )
            with _RUNTIME_INSTALL_LOCK:
                return installer.install_stable_diffusion_cpp_release(
                    review=OfficialRuntimeReleaseReview(asset),
                    asset=asset,
                    download_result=download_result,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except Exception as exc:
            if callable(cancelled):
                try:
                    if cancelled():
                        raise RuntimeConsentCandidateProviderError(
                            "runtime_install_cancelled"
                        ) from exc
                except RuntimeConsentCandidateProviderError:
                    raise
                except Exception as cancellation_error:
                    raise RuntimeConsentCandidateProviderError(
                        "runtime_install_cancellation_check_failed"
                    ) from cancellation_error
            raise RuntimeConsentCandidateProviderError(
                _safe_runtime_install_failure_code(exc)
            ) from exc
        finally:
            if isinstance(download_result, dict):
                from pathlib import Path

                artifact_value = download_result.get("path")
                if isinstance(artifact_value, str):
                    artifact = Path(artifact_value)
                    try:
                        if (
                            artifact.parent == download_root
                            and not artifact.is_symlink()
                            and artifact.is_file()
                            and artifact.stat().st_nlink == 1
                        ):
                            artifact.unlink()
                    except OSError:
                        pass

    def _install_openvino_approved(
        self,
        decision_id: str,
        *,
        decision_store,
        decision,
        storage: ManagedInferenceStorage,
        checkpoint=None,
        cancelled=None,
    ):
        """Re-resolve and install the exact approved PyPI wheelhouse offline."""
        from agent.inference.openvino_pypi_acquisition import (
            OpenVinoPyPiReleaseResolver,
        )
        from agent.inference.openvino_runtime_candidate import (
            OpenVinoDirectUpstreamCandidate,
        )
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview
        from agent.inference.runtime_manifest_v2_installer import (
            RuntimeManifestV2Installer,
        )
        from agent.inference.runtime_packages import PlatformTarget
        from agent.inference.runtime_registry import ManagedRuntimeRegistry

        identity = decision.identity
        if (
            not isinstance(self._app_version, str)
            or not self._app_version.strip()
            or identity.source_kind != "direct_upstream_pypi"
        ):
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")
        try:
            profile = SystemProfiler().profile_system(
                storage_path=storage.app_state_root.parent
            )
            target_tuple = ("darwin", "arm64", "cpu", "macos-arm64")
            python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
            if (
                not isinstance(profile.os_name, str)
                or profile.os_name.strip().lower() not in {"darwin", "macos"}
                or not isinstance(profile.architecture, str)
                or profile.architecture.strip().lower() not in {"arm64", "aarch64"}
                or target_tuple != identity.target
                or sys.implementation.name != "cpython"
                or getattr(sys, "frozen", False)
                or not sys.executable
                or not os.path.isfile(sys.executable)
                or python_version != identity.python_version
            ):
                raise RuntimeConsentCandidateProviderError(
                    "openvino_direct_upstream_target_changed"
                )
            release_set = asyncio.run(
                OpenVinoPyPiReleaseResolver().resolve(
                    os_name="darwin",
                    architecture="arm64",
                    python_version=python_version,
                    python_implementation=sys.implementation.name,
                )
            )
            wheelhouse_root = storage.app_state_root / "openvino-wheelhouses"
            acquisition_result = {
                "wheelhouse_id": release_set.wheelhouse_fingerprint,
                "byte_verification_status": "verified_against_pypi_release_metadata",
                "trust_status": "pypi_release_metadata_only",
                "publisher_identity_verified": False,
                "signed_candidate_bound": False,
                "installable": False,
                "installation_status": "not_installed",
            }
            candidate = OpenVinoDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set,
                wheelhouse_root=wheelhouse_root,
                acquisition_result=acquisition_result,
            )
            records = ManagedRuntimeRegistry(storage.app_state_root).list()
            runtime_target = PlatformTarget(*identity.target)
            installed = [
                item for item in records
                if item.runtime_id == "openvino" and item.target == runtime_target
            ]
            active = [item for item in installed if item.active]
            selected = active[0] if len(active) == 1 else (
                installed[0] if len(installed) == 1 else None
            )
            if installed and selected is None:
                raise RuntimeConsentCandidateProviderError(
                    "openvino_direct_upstream_installed_baseline_ambiguous"
                )
            installed_version = None
            if selected is not None:
                installed_version = dict(selected.installed_packages).get("openvino")
                if not isinstance(installed_version, str) or not installed_version.strip():
                    raise RuntimeConsentCandidateProviderError(
                        "openvino_direct_upstream_installed_baseline_unknown"
                    )
            current_review = RuntimeConsentReview.from_openvino_direct_candidate(
                candidate,
                release_set,
                installed_version=installed_version,
            )
            expected_baseline = (
                current_review.installed_version if current_review.is_update else None
            )
            if (
                current_review.identity != identity
                or not current_review.approval_ready
                or expected_baseline != decision.installed_version
            ):
                raise RuntimeConsentCandidateProviderError(
                    "runtime_candidate_changed_after_approval"
                )
        except RuntimeConsentCandidateProviderError:
            raise
        except Exception as exc:
            raise RuntimeConsentCandidateProviderError(
                "openvino_direct_upstream_revalidation_failed"
            ) from exc

        consumed = decision_store.consume_approval(
            decision_id,
            identity=identity,
            installed_version=decision.installed_version,
        )
        if consumed is None:
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")

        try:
            installer = RuntimeManifestV2Installer(
                app_state_root=storage.app_state_root,
                runtime_root=storage.runtime_root,
                app_version=self._app_version,
                capabilities=self._capabilities or ("openvino-inference",),
            )
            with _RUNTIME_INSTALL_LOCK:
                return installer.install_openvino_wheelhouse(
                    candidate=candidate,
                    release_set=release_set,
                    wheelhouse_root=wheelhouse_root,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except Exception as exc:
            if callable(cancelled):
                try:
                    if cancelled():
                        raise RuntimeConsentCandidateProviderError(
                            "runtime_install_cancelled"
                        ) from exc
                except RuntimeConsentCandidateProviderError:
                    raise
                except Exception as cancellation_error:
                    raise RuntimeConsentCandidateProviderError(
                        "runtime_install_cancellation_check_failed"
                    ) from cancellation_error
            raise RuntimeConsentCandidateProviderError(
                "runtime_install_failed_after_approval_consumed"
            ) from exc

    def _install_mlx_lm_approved(
        self,
        decision_id: str,
        *,
        decision_store,
        decision,
        storage: ManagedInferenceStorage,
        checkpoint=None,
        cancelled=None,
    ):
        """Re-resolve and install the exact approved PyPI wheelhouse offline."""
        from agent.inference.mlx_lm_pypi_acquisition import (
            MlxLmPyPiReleaseResolver,
        )
        from agent.inference.mlx_lm_runtime_candidate import (
            MlxLmDirectUpstreamCandidate,
        )
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview
        from agent.inference.runtime_manifest_v2_installer import (
            RuntimeManifestV2Installer,
        )
        from agent.inference.runtime_packages import PlatformTarget
        from agent.inference.runtime_registry import ManagedRuntimeRegistry

        identity = decision.identity
        if (
            not isinstance(self._app_version, str)
            or not self._app_version.strip()
            or identity.source_kind != "direct_upstream_pypi"
        ):
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")
        try:
            profile = SystemProfiler().profile_system(
                storage_path=storage.app_state_root.parent
            )
            target_tuple = ("darwin", "arm64", "metal", "macos-arm64")
            python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
            detected_target = PlatformCapabilityDetector.detect_profile(
                profile,
                metal_supported=SystemProfiler._metal_support(),
            )
            if (
                not isinstance(profile.os_name, str)
                or profile.os_name.strip().lower() not in {"darwin", "macos"}
                or not isinstance(profile.architecture, str)
                or profile.architecture.strip().lower() not in {"arm64", "aarch64"}
                or detected_target.backend != "metal"
                or (
                    detected_target.os_name,
                    detected_target.architecture,
                    detected_target.backend,
                    detected_target.abi,
                ) != target_tuple
                or target_tuple != identity.target
                or sys.implementation.name != "cpython"
                or python_version != identity.python_version
            ):
                raise RuntimeConsentCandidateProviderError(
                    "mlx_lm_direct_upstream_target_changed"
                )
            release_set = asyncio.run(
                MlxLmPyPiReleaseResolver().resolve(
                    os_name="darwin",
                    architecture="arm64",
                    python_version=python_version,
                    python_implementation=sys.implementation.name,
                )
            )
            wheelhouse_root = storage.app_state_root / "mlx-lm-wheelhouses"
            acquisition_result = {
                "wheelhouse_id": release_set.wheelhouse_fingerprint,
                "byte_verification_status": "verified_against_pypi_release_metadata",
                "trust_status": "pypi_release_metadata_only",
                "publisher_identity_verified": False,
                "signed_candidate_bound": False,
                "installable": False,
                "installation_status": "not_installed",
            }
            candidate = MlxLmDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set,
                wheelhouse_root=wheelhouse_root,
                acquisition_result=acquisition_result,
            )
            records = ManagedRuntimeRegistry(storage.app_state_root).list()
            runtime_target = PlatformTarget(*identity.target)
            installed = [
                item for item in records
                if item.runtime_id == "mlx-lm" and item.target == runtime_target
            ]
            active = [item for item in installed if item.active]
            selected = active[0] if len(active) == 1 else (
                installed[0] if len(installed) == 1 else None
            )
            if installed and selected is None:
                raise RuntimeConsentCandidateProviderError(
                    "mlx_lm_direct_upstream_installed_baseline_ambiguous"
                )
            installed_version = None
            if selected is not None:
                installed_version = dict(selected.installed_packages).get("mlx-lm")
                if not isinstance(installed_version, str) or not installed_version.strip():
                    raise RuntimeConsentCandidateProviderError(
                        "mlx_lm_direct_upstream_installed_baseline_unknown"
                    )
            current_review = RuntimeConsentReview.from_mlx_lm_direct_candidate(
                candidate,
                release_set,
                installed_version=installed_version,
            )
            expected_baseline = (
                current_review.installed_version if current_review.is_update else None
            )
            if (
                current_review.identity != identity
                or not current_review.approval_ready
                or expected_baseline != decision.installed_version
            ):
                raise RuntimeConsentCandidateProviderError(
                    "runtime_candidate_changed_after_approval"
                )
        except RuntimeConsentCandidateProviderError:
            raise
        except Exception as exc:
            raise RuntimeConsentCandidateProviderError(
                "mlx_lm_direct_upstream_revalidation_failed"
            ) from exc

        consumed = decision_store.consume_approval(
            decision_id,
            identity=identity,
            installed_version=decision.installed_version,
        )
        if consumed is None:
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")

        try:
            installer = RuntimeManifestV2Installer(
                app_state_root=storage.app_state_root,
                runtime_root=storage.runtime_root,
                app_version=self._app_version,
                capabilities=self._capabilities or ("mlx-lm-text-generation",),
            )
            with _RUNTIME_INSTALL_LOCK:
                return installer.install_mlx_lm_wheelhouse(
                    candidate=candidate,
                    release_set=release_set,
                    wheelhouse_root=wheelhouse_root,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except Exception as exc:
            if callable(cancelled):
                try:
                    if cancelled():
                        raise RuntimeConsentCandidateProviderError(
                            "runtime_install_cancelled"
                        ) from exc
                except RuntimeConsentCandidateProviderError:
                    raise
                except Exception as cancellation_error:
                    raise RuntimeConsentCandidateProviderError(
                        "runtime_install_cancellation_check_failed"
                    ) from cancellation_error
            raise RuntimeConsentCandidateProviderError(
                "runtime_install_failed_after_approval_consumed"
            ) from exc


    def _install_diffusers_offline_approved(
        self,
        decision_id: str,
        *,
        decision_store,
        decision,
        storage: ManagedInferenceStorage,
        checkpoint=None,
        cancelled=None,
    ):
        """Reverify and install the exact consented archive through the managed installer."""
        from agent.inference.diffusers_offline_bundle_candidate import (
            DiffusersOfflineRuntimeCandidate,
        )
        from agent.inference.diffusers_offline_bundle_store import (
            DiffusersOfflineBundleStore,
        )
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview
        from agent.inference.runtime_manifest_v2_installer import (
            RuntimeManifestV2Installer,
        )

        identity = decision.identity
        if (
            identity.source_kind != "offline_bundle"
            or identity.runtime_id != "diffusers"
            or not isinstance(self._app_version, str)
            or not self._app_version.strip()
        ):
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")
        try:
            self._assert_diffusers_offline_host(storage)
            bundle = DiffusersOfflineBundleStore(storage.app_state_root).verify(
                identity.archive_sha256
            )
            candidate = DiffusersOfflineRuntimeCandidate.from_verified_bundle(bundle)
            installed_version = self._diffusers_offline_installed_version(storage)
            current_review = RuntimeConsentReview.from_diffusers_offline_candidate(
                candidate,
                installed_version=installed_version,
            )
            expected_baseline = (
                current_review.installed_version if current_review.is_update else None
            )
            if (
                current_review.identity != identity
                or expected_baseline != decision.installed_version
            ):
                raise RuntimeConsentCandidateProviderError(
                    "runtime_candidate_changed_after_approval"
                )
            if not current_review.approval_ready:
                raise RuntimeConsentCandidateProviderError(
                    "diffusers_offline_security_review_required"
                )
        except RuntimeConsentCandidateProviderError:
            raise
        except Exception as exc:
            code = str(exc).strip().lower()
            if not (
                re.fullmatch(r"[a-z0-9_]{1,96}", code)
                and code.startswith("diffusers_offline_")
            ):
                code = "diffusers_offline_bundle_revalidation_failed"
            raise RuntimeConsentCandidateProviderError(code) from exc

        consumed = decision_store.consume_approval(
            decision_id,
            identity=identity,
            installed_version=decision.installed_version,
        )
        if consumed is None:
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")

        xpc_result = None
        xpc_client = None
        install_error = None
        try:
            from agent.inference.diffusers_offline_xpc_stage import (
                DiffusersOfflineXPCStageClient,
            )

            xpc_client = DiffusersOfflineXPCStageClient.from_environment()
            xpc_result = xpc_client.execute_verified_bundle(
                bundle,
                cancelled=cancelled,
            )
            installer = RuntimeManifestV2Installer(
                app_state_root=storage.app_state_root,
                runtime_root=storage.runtime_root,
                app_version=self._app_version,
                capabilities=self._capabilities or ("diffusers-runtime",),
            )
            with _RUNTIME_INSTALL_LOCK:
                return installer.install_diffusers_offline_runtime_output(
                    candidate=candidate,
                    archive_path=bundle.archive_path,
                    runtime_output=xpc_result.runtime_output,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except Exception as exc:
            install_error = exc
            if callable(cancelled):
                try:
                    if cancelled():
                        raise RuntimeConsentCandidateProviderError(
                            "runtime_install_cancelled"
                        ) from exc
                except RuntimeConsentCandidateProviderError:
                    raise
                except Exception as cancellation_error:
                    raise RuntimeConsentCandidateProviderError(
                        "runtime_install_cancellation_check_failed"
                    ) from cancellation_error
            code = str(exc).strip().lower()
            if not (
                re.fullmatch(r"[a-z0-9_]{1,96}", code)
                and code.startswith((
                    "diffusers_offline_", "runtime_install_", "offline_runtime_xpc_",
                ))
            ):
                code = "diffusers_offline_xpc_install_failed_after_approval_consumed"
            raise RuntimeConsentCandidateProviderError(code) from exc
        finally:
            if xpc_result is not None and xpc_client is not None:
                try:
                    xpc_client.discard_install_result(xpc_result)
                except Exception as cleanup_error:
                    if install_error is not None:
                        install_error.add_note(
                            f"offline_runtime_xpc_install_cleanup_failed: {cleanup_error}"
                        )
                    else:
                        raise RuntimeConsentCandidateProviderError(
                            "offline_runtime_xpc_install_cleanup_failed"
                        ) from cleanup_error

    def _install_diffusers_approved(
        self,
        decision_id: str,
        *,
        decision_store,
        decision,
        storage: ManagedInferenceStorage,
        checkpoint=None,
        cancelled=None,
    ):
        """Re-resolve and install the exact approved PyPI wheelhouse offline."""
        from agent.inference.diffusers_pypi_acquisition import (
            DiffusersPyPiReleaseResolver,
        )
        from agent.inference.diffusers_runtime_candidate import (
            DiffusersDirectUpstreamCandidate,
        )
        from agent.inference.runtime_consent_workflow import RuntimeConsentReview
        from agent.inference.runtime_manifest_v2_installer import (
            RuntimeManifestV2Installer,
        )
        from agent.inference.runtime_packages import PlatformTarget
        from agent.inference.runtime_registry import ManagedRuntimeRegistry

        identity = decision.identity
        if (
            not isinstance(self._app_version, str)
            or not self._app_version.strip()
            or identity.source_kind != "direct_upstream_pypi"
        ):
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")
        try:
            profile = SystemProfiler().profile_system(
                storage_path=storage.app_state_root.parent
            )
            target_tuple = ("darwin", "arm64", "metal", "macos-arm64")
            python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
            detected_target = PlatformCapabilityDetector.detect_profile(
                profile,
                metal_supported=SystemProfiler._metal_support(),
            )
            if (
                not isinstance(profile.os_name, str)
                or profile.os_name.strip().lower() not in {"darwin", "macos"}
                or not isinstance(profile.architecture, str)
                or profile.architecture.strip().lower() not in {"arm64", "aarch64"}
                or detected_target.backend != "metal"
                or (
                    detected_target.os_name,
                    detected_target.architecture,
                    detected_target.backend,
                    detected_target.abi,
                ) != target_tuple
                or target_tuple != identity.target
                or sys.implementation.name != "cpython"
                or python_version != identity.python_version
            ):
                raise RuntimeConsentCandidateProviderError(
                    "diffusers_direct_upstream_target_changed"
                )
            release_set = asyncio.run(
                DiffusersPyPiReleaseResolver().resolve(
                    os_name="darwin",
                    architecture="arm64",
                    python_version=python_version,
                    python_implementation=sys.implementation.name,
                )
            )
            wheelhouse_root = storage.app_state_root / "diffusers-wheelhouses"
            candidate = DiffusersDirectUpstreamCandidate.from_release_set(release_set)
            records = ManagedRuntimeRegistry(storage.app_state_root).list()
            runtime_target = PlatformTarget(*identity.target)
            installed = [
                item for item in records
                if item.runtime_id == "diffusers" and item.target == runtime_target
            ]
            active = [item for item in installed if item.active]
            selected = active[0] if len(active) == 1 else (
                installed[0] if len(installed) == 1 else None
            )
            if installed and selected is None:
                raise RuntimeConsentCandidateProviderError(
                    "diffusers_direct_upstream_installed_baseline_ambiguous"
                )
            installed_version = None
            if selected is not None:
                installed_version = dict(selected.installed_packages).get("diffusers")
                if not isinstance(installed_version, str) or not installed_version.strip():
                    raise RuntimeConsentCandidateProviderError(
                        "diffusers_direct_upstream_installed_baseline_unknown"
                    )
            current_review = RuntimeConsentReview.from_diffusers_direct_candidate(
                candidate,
                release_set,
                installed_version=installed_version,
                backend_execution_available=True,
                backend_readiness_code="backend_local_python_available",
            )
            expected_baseline = (
                current_review.installed_version if current_review.is_update else None
            )
            if (
                current_review.identity != identity
                or not current_review.approval_ready
                or expected_baseline != decision.installed_version
            ):
                raise RuntimeConsentCandidateProviderError(
                    "runtime_candidate_changed_after_approval"
                )
        except RuntimeConsentCandidateProviderError:
            raise
        except Exception as exc:
            raise RuntimeConsentCandidateProviderError(
                "diffusers_direct_upstream_revalidation_failed"
            ) from exc

        consumed = decision_store.consume_approval(
            decision_id,
            identity=identity,
            installed_version=decision.installed_version,
        )
        if consumed is None:
            raise RuntimeConsentCandidateProviderError("runtime_approval_unavailable")

        try:
            installer = RuntimeManifestV2Installer(
                app_state_root=storage.app_state_root,
                runtime_root=storage.runtime_root,
                app_version=self._app_version,
                capabilities=self._capabilities or ("diffusers-runtime",),
            )
            from agent.inference.diffusers_wheelhouse_acquisition import (
                DiffusersWheelhouseAcquirer,
            )
            if checkpoint is not None:
                checkpoint({"stage": "downloading", "completed": 0, "total": len(release_set.wheels)})
            asyncio.run(
                DiffusersWheelhouseAcquirer().acquire(
                    release_set,
                    destination_root=wheelhouse_root,
                    consent=True,
                    progress_callback=checkpoint,
                    cancelled=cancelled,
                )
            )
            acquired_candidate = DiffusersDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set,
                wheelhouse_root=wheelhouse_root,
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
            if acquired_candidate != candidate:
                raise RuntimeConsentCandidateProviderError("runtime_candidate_changed_after_download")
            if checkpoint is not None:
                checkpoint({"stage": "installing", "completed": 0, "total": len(release_set.wheels)})
            with _RUNTIME_INSTALL_LOCK:
                return installer.install_diffusers_wheelhouse(
                    candidate=acquired_candidate,
                    release_set=release_set,
                    wheelhouse_root=wheelhouse_root,
                    checkpoint=checkpoint,
                    cancelled=cancelled,
                )
        except Exception as exc:
            if callable(cancelled):
                try:
                    if cancelled():
                        raise RuntimeConsentCandidateProviderError(
                            "runtime_install_cancelled"
                        ) from exc
                except RuntimeConsentCandidateProviderError:
                    raise
                except Exception as cancellation_error:
                    raise RuntimeConsentCandidateProviderError(
                        "runtime_install_cancellation_check_failed"
                    ) from cancellation_error
            raise RuntimeConsentCandidateProviderError(
                _safe_runtime_install_failure_code(exc)
            ) from exc

    @staticmethod
    def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise RuntimeConsentCandidateProviderError("runtime_acquisition_config_invalid")
            result[key] = value
        return result

    async def _resolve_llama_cpp_direct_review(self) -> RuntimeConsentReview | None:
        """Resolve the official llama.cpp macOS arm64 release as a consent candidate."""
        from agent.inference.runtime_upstream_acquisition import (
            OfficialGitHubRuntimeAcquirer,
            RuntimeUpstreamAcquisitionError,
        )
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
            UpstreamRuntimeProvenanceError,
        )

        try:
            storage = ManagedInferenceStorage.from_environment()
        except (ManagedInferenceStorageError, OSError, ValueError) as exc:
            raise RuntimeConsentCandidateProviderError(
                "llama_cpp_direct_upstream_storage_unavailable"
            ) from exc
        try:
            profile = await asyncio.to_thread(
                SystemProfiler().profile_system,
                storage_path=storage.app_state_root.parent,
            )
            target = await asyncio.to_thread(
                PlatformCapabilityDetector.detect_profile,
                profile,
                metal_supported=SystemProfiler._metal_support(),
            )
            if (
                target.os_name != "darwin"
                or target.architecture != "arm64"
                or target.backend != "metal"
                or target.abi != "macos-arm64"
            ):
                raise RuntimeConsentCandidateProviderError(
                    "llama_cpp_direct_upstream_target_unsupported"
                )
            asset = await OfficialGitHubRuntimeAcquirer().resolve_latest(
                "ggml-org/llama.cpp",
                os_name="darwin",
                architecture="arm64",
            )
            release_review = OfficialRuntimeReleaseReview(asset)
            records = await asyncio.to_thread(
                ManagedRuntimeRegistry(storage.app_state_root).list
            )
            runtime_target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
            installed = [
                item for item in records
                if item.runtime_id == "llama.cpp-cli" and item.target == runtime_target
            ]
            active = [item for item in installed if item.active]
            selected = active[0] if len(active) == 1 else (
                installed[0] if len(installed) == 1 else None
            )
            if installed and selected is None:
                raise RuntimeConsentCandidateProviderError(
                    "llama_cpp_direct_upstream_installed_baseline_ambiguous"
                )
            installed_version = selected.version if selected is not None else None
            return RuntimeConsentReview.from_llama_cpp_release_review(
                release_review,
                installed_version=installed_version,
            )
        except RuntimeConsentCandidateProviderError:
            raise
        except (RuntimeUpstreamAcquisitionError, UpstreamRuntimeProvenanceError,
                ManagedInferenceStorageError, OSError, ValueError, RuntimeError) as exc:
            # Preserve only stable, non-sensitive reason codes from the upstream
            # adapters. Never expose exception messages containing URLs, paths,
            # response bodies, credentials or other diagnostic payloads.
            reason_code = str(exc).strip().lower()
            if not (
                re.fullmatch(r"[a-z0-9_]{1,96}", reason_code)
                and reason_code.startswith(("runtime_upstream_", "upstream_runtime_"))
            ):
                reason_code = "llama_cpp_direct_upstream_review_unavailable"
            raise RuntimeConsentCandidateProviderError(reason_code) from exc

    async def _resolve_stable_diffusion_cpp_direct_review(self) -> RuntimeConsentReview | None:
        """Resolve the official stable-diffusion.cpp macOS arm64 release as a consent candidate."""
        from agent.inference.runtime_upstream_acquisition import (
            OfficialGitHubRuntimeAcquirer,
            RuntimeUpstreamAcquisitionError,
        )
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
            UpstreamRuntimeProvenanceError,
        )

        try:
            storage = ManagedInferenceStorage.from_environment()
        except (ManagedInferenceStorageError, OSError, ValueError) as exc:
            raise RuntimeConsentCandidateProviderError(
                "stable_diffusion_cpp_direct_upstream_storage_unavailable"
            ) from exc
        try:
            profile = await asyncio.to_thread(
                SystemProfiler().profile_system,
                storage_path=storage.app_state_root.parent,
            )
            target = await asyncio.to_thread(
                PlatformCapabilityDetector.detect_profile,
                profile,
                metal_supported=SystemProfiler._metal_support(),
            )
            if (
                target.os_name != "darwin"
                or target.architecture != "arm64"
                or target.abi != "macos-arm64"
            ):
                raise RuntimeConsentCandidateProviderError(
                    "stable_diffusion_cpp_direct_upstream_target_unsupported"
                )
            asset = await OfficialGitHubRuntimeAcquirer().resolve_latest(
                "leejet/stable-diffusion.cpp",
                os_name="darwin",
                architecture="arm64",
            )
            release_review = OfficialRuntimeReleaseReview(asset)
            records = await asyncio.to_thread(
                ManagedRuntimeRegistry(storage.app_state_root).list
            )
            runtime_target = PlatformTarget("darwin", "arm64", "cpu", "macos-arm64")
            installed = [
                item for item in records
                if item.runtime_id == "stable-diffusion.cpp" and item.target == runtime_target
            ]
            active = [item for item in installed if item.active]
            selected = active[0] if len(active) == 1 else (
                installed[0] if len(installed) == 1 else None
            )
            if installed and selected is None:
                raise RuntimeConsentCandidateProviderError(
                    "stable_diffusion_cpp_direct_upstream_installed_baseline_ambiguous"
                )
            installed_version = selected.version if selected is not None else None
            return RuntimeConsentReview.from_stable_diffusion_cpp_release_review(
                release_review,
                installed_version=installed_version,
            )
        except RuntimeConsentCandidateProviderError:
            raise
        except (RuntimeUpstreamAcquisitionError, UpstreamRuntimeProvenanceError,
                ManagedInferenceStorageError, OSError, ValueError, RuntimeError) as exc:
            # Preserve only stable, non-sensitive reason codes from the upstream
            # adapters. Never expose exception messages containing URLs, paths,
            # response bodies, credentials or other diagnostic payloads.
            reason_code = str(exc).strip().lower()
            if not (
                re.fullmatch(r"[a-z0-9_]{1,96}", reason_code)
                and reason_code.startswith(("runtime_upstream_", "upstream_runtime_"))
            ):
                reason_code = "stable_diffusion_cpp_direct_upstream_review_unavailable"
            raise RuntimeConsentCandidateProviderError(reason_code) from exc

    def _resolve_reviews(self) -> tuple[RuntimeConsentReview, ...]:
        # One provider owns one replay-store coordinator for the entire Backend
        # process. Serialize manifest acceptance to preserve anti-replay ordering.
        with self._lock:
            try:
                _manifest, target, resolution, storage = self._load_trusted_catalog()
                installed = ManagedRuntimeRegistry(storage.app_state_root).list()
                active_by_identity = {
                    (record.runtime_id, record.target): record.version
                    for record in installed if record.active
                }
                reviews: list[RuntimeConsentReview] = []
                for candidate in resolution.candidates:
                    if not self._candidate_installable(candidate):
                        continue
                    installed_version = active_by_identity.get(
                        (candidate.runtime_id, target)
                    )
                    reviews.append(
                        RuntimeConsentReview.from_candidate(
                            candidate,
                            installed_version=installed_version,
                        )
                    )
                return tuple(reviews)
            except RuntimeConsentCandidateProviderError:
                raise
            except Exception as exc:
                # Keep detailed verifier/config diagnostics server-side only.
                raise RuntimeConsentCandidateProviderError(
                    "runtime_candidate_review_unavailable"
                ) from exc
