from __future__ import annotations

from pathlib import Path
from threading import RLock

from agent.providers.capabilities import (
    TEXT_MODALITY,
    bootstrap_capabilities,
)
from agent.providers.intelligence import (
    CapabilityEvidence,
    CapabilityProfile,
    ProviderCapabilityRegistry,
)
from agent.providers.models import ProviderDefinition
from agent.providers.profile_persistence import CapabilityProfileStore


class CapabilityProfileService:
    """Durable provider capability profile lifecycle and manual controls."""

    def __init__(self, store: CapabilityProfileStore) -> None:
        self._store = store
        self._registry = ProviderCapabilityRegistry(store=store)
        self._lock = RLock()

    def initialize(self, definition: ProviderDefinition) -> CapabilityProfile:
        with self._lock:
            self._registry.ensure_provider(definition.id)
            if definition.enabled:
                self._registry.sync_metadata(
                    definition.id,
                    bootstrap_capabilities(definition),
                    default_modality=TEXT_MODALITY,
                )
            return self._registry.profile_for(definition.id)

    def refresh_metadata(self, definition: ProviderDefinition) -> CapabilityProfile:
        with self._lock:
            self._registry.ensure_provider(definition.id)
            self._registry.sync_metadata(
                definition.id,
                bootstrap_capabilities(definition),
                default_modality=TEXT_MODALITY,
                force=True,
            )
            return self._registry.profile_for(definition.id)

    def profile_for(self, provider_id: str) -> CapabilityProfile:
        return self._registry.profile_for(provider_id)

    def evidence_for(self, provider_id: str) -> tuple[CapabilityEvidence, ...]:
        return self._registry.evidence_for(provider_id)

    def record(self, evidence: CapabilityEvidence) -> None:
        with self._lock:
            self._registry.record(evidence)

    def set_manual_capabilities(
        self,
        provider_id: str,
        capabilities: tuple[str, ...] | None,
    ) -> CapabilityProfile:
        self._registry.set_manual_capabilities(provider_id, capabilities)
        return self._registry.profile_for(provider_id)

    def set_automatic_updates(self, provider_id: str, enabled: bool) -> CapabilityProfile:
        self._registry.set_automatic_updates(provider_id, enabled)
        return self._registry.profile_for(provider_id)

    def automatic_updates_for(self, provider_id: str) -> bool:
        return self._registry.automatic_updates_for(provider_id)

    def remove(self, provider_id: str) -> None:
        self._registry.remove(provider_id)


def default_capability_profile_service() -> CapabilityProfileService:
    path = Path(__file__).resolve().parents[2] / "data" / "capability_profiles.json"
    return CapabilityProfileService(CapabilityProfileStore(path))
