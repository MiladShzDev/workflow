"""Release-configured source of current trusted UMRMP v2 consent reviews.

All network, trust, replay, host-target and package-resolution work is performed
on explicit review/decision requests. This provider never provisions replay
state and never downloads or installs a runtime.
"""
from __future__ import annotations

import asyncio
import json
import os
import threading

from agent.inference.managed_storage import ManagedInferenceStorage
from agent.inference.runtime_catalog import TrustedRuntimeCatalogResolver
from agent.inference.runtime_consent_workflow import (
    RuntimeConsentIdentity,
    RuntimeConsentReview,
)
from agent.inference.runtime_manifest_fetcher import RuntimeAcquisitionConfig
from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner
from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2Loader
from agent.inference.runtime_packages import PlatformCapabilityDetector
from agent.inference.runtime_registry import ManagedRuntimeRegistry
from agent.inference.system_profiler import SystemProfiler


class RuntimeConsentCandidateProviderError(RuntimeError):
    """The release-owned catalog cannot safely provide a consent review."""


class RuntimeConsentCandidateProvider:
    """Resolve exact v2 candidate reviews using the current signed release catalog."""

    def __init__(
        self,
        *,
        app_version: str | None,
        capabilities: tuple[str, ...] = ("gguf-inference",),
    ) -> None:
        if (
            not isinstance(capabilities, tuple)
            or not capabilities
            or any(not isinstance(value, str) or not value.strip() for value in capabilities)
            or len(set(capabilities)) != len(capabilities)
        ):
            raise ValueError("runtime_capabilities_required")
        self._app_version = app_version
        self._capabilities = capabilities
        self._lock = threading.RLock()
        self._config = None
        self._storage = None
        self._replay_store = None

    async def list_reviews(self) -> tuple[RuntimeConsentReview, ...]:
        return await asyncio.to_thread(self._resolve_reviews)

    async def resolve_current(
        self, identity: RuntimeConsentIdentity
    ) -> RuntimeConsentReview | None:
        if not isinstance(identity, RuntimeConsentIdentity):
            raise RuntimeConsentCandidateProviderError("runtime_consent_identity_required")
        reviews = await asyncio.to_thread(self._resolve_reviews)
        return next((item for item in reviews if item.identity.runtime_id == identity.runtime_id
                     and item.identity.version == identity.version
                     and item.identity.target == identity.target), None)

    @staticmethod
    def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise RuntimeConsentCandidateProviderError("runtime_acquisition_config_invalid")
            result[key] = value
        return result

    def _resolve_reviews(self) -> tuple[RuntimeConsentReview, ...]:
        # One provider owns one replay-store coordinator for the entire Backend
        # process. Serialize manifest acceptance to preserve anti-replay ordering.
        with self._lock:
            try:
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

                config = self._config
                storage = self._storage
                replay_store = self._replay_store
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
                installed = ManagedRuntimeRegistry(storage.app_state_root).list()
                active_by_identity = {
                    (record.runtime_id, record.target): record.version
                    for record in installed if record.active
                }
                reviews: list[RuntimeConsentReview] = []
                for candidate in resolution.candidates:
                    if not candidate.review_metadata_complete:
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
