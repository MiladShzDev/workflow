from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from types import MappingProxyType
from typing import Mapping


class EvidenceSource(StrEnum):
    METADATA = "metadata"
    PROBE = "probe"
    TASK_OUTCOME = "task_outcome"
    VERIFICATION = "verification"
    HISTORY = "history"


@dataclass(frozen=True, slots=True)
class CapabilityEvidence:
    provider_id: str
    capability: str
    source: EvidenceSource
    confidence: float
    observed_at: datetime
    evidence_id: str
    success: bool | None = None
    latency_ms: float | None = None
    modality: str | None = None
    context_capacity: int | None = None

    def __post_init__(self) -> None:
        if not self.provider_id.strip():
            raise ValueError("provider_id is required")
        if not self.capability.strip():
            raise ValueError("capability is required")
        if not self.evidence_id.strip():
            raise ValueError("evidence_id is required")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        if self.observed_at.tzinfo is None:
            raise ValueError("observed_at must be timezone-aware")
        if self.latency_ms is not None and self.latency_ms < 0:
            raise ValueError("latency_ms must be non-negative")
        if self.context_capacity is not None and self.context_capacity < 1:
            raise ValueError("context_capacity must be positive")
        if self.modality is not None and not self.modality.strip():
            raise ValueError("modality must not be empty")


@dataclass(frozen=True, slots=True)
class CapabilityProfile:
    provider_id: str
    capabilities: tuple[str, ...]
    specialization_confidence: Mapping[str, float]
    modalities: tuple[str, ...] = ()
    context_capacity: int | None = None
    reliability: float = 0.0
    latency_p50_ms: float | None = None
    evidence_count: int = 0
    manual_capabilities: tuple[str, ...] | None = None

    def __post_init__(self) -> None:
        if not self.provider_id.strip():
            raise ValueError("provider_id is required")
        if len(self.capabilities) != len(set(self.capabilities)):
            raise ValueError("capabilities must be unique")
        if any(not value.strip() for value in self.capabilities):
            raise ValueError("capabilities must be non-empty")
        if any(not 0.0 <= confidence <= 1.0 for confidence in self.specialization_confidence.values()):
            raise ValueError("specialization confidence must be between 0 and 1")
        if self.context_capacity is not None and self.context_capacity < 1:
            raise ValueError("context_capacity must be positive")
        if not 0.0 <= self.reliability <= 1.0:
            raise ValueError("reliability must be between 0 and 1")
        if self.latency_p50_ms is not None and self.latency_p50_ms < 0:
            raise ValueError("latency_p50_ms must be non-negative")
        if self.evidence_count < 0:
            raise ValueError("evidence_count must be non-negative")
        if self.manual_capabilities is not None:
            if len(self.manual_capabilities) != len(set(self.manual_capabilities)):
                raise ValueError("manual_capabilities must be unique")
            if any(not value.strip() for value in self.manual_capabilities):
                raise ValueError("manual_capabilities must be non-empty")


class CapabilityProfileBuilder:
    SOURCE_WEIGHTS = {
        EvidenceSource.METADATA: 0.50,
        EvidenceSource.PROBE: 0.80,
        EvidenceSource.TASK_OUTCOME: 1.00,
        EvidenceSource.VERIFICATION: 1.20,
        EvidenceSource.HISTORY: 0.70,
    }

    def build(
        self,
        provider_id: str,
        evidence: tuple[CapabilityEvidence, ...],
        *,
        capability_threshold: float = 0.50,
    ) -> CapabilityProfile:
        if not provider_id.strip():
            raise ValueError("provider_id is required")
        if not 0.0 <= capability_threshold <= 1.0:
            raise ValueError("capability_threshold must be between 0 and 1")

        provider_evidence = tuple(item for item in evidence if item.provider_id == provider_id)
        if len(provider_evidence) != len(evidence):
            raise ValueError("all evidence must belong to provider_id")

        weighted: dict[str, list[tuple[float, float]]] = {}
        modalities: set[str] = set()
        latencies: list[float] = []
        context_capacities: list[int] = []
        reliability_values: list[tuple[float, float]] = []

        for item in provider_evidence:
            weight = self.SOURCE_WEIGHTS[item.source] * item.confidence
            signal = 1.0 if item.success is not False else 0.0
            weighted.setdefault(item.capability, []).append((signal, weight))
            if item.modality is not None:
                modalities.add(item.modality)
            if item.latency_ms is not None:
                latencies.append(item.latency_ms)
            if item.context_capacity is not None:
                context_capacities.append(item.context_capacity)
            if item.success is not None:
                reliability_values.append((1.0 if item.success else 0.0, weight))

        confidence = {
            capability: sum(signal * weight for signal, weight in values) / sum(weight for _, weight in values)
            for capability, values in weighted.items()
            if values and sum(weight for _, weight in values) > 0
        }
        capabilities = tuple(sorted(
            capability for capability, value in confidence.items()
            if value >= capability_threshold
        ))

        reliability = (
            sum(value * weight for value, weight in reliability_values)
            / sum(weight for _, weight in reliability_values)
            if reliability_values and sum(weight for _, weight in reliability_values) > 0
            else 0.0
        )

        return CapabilityProfile(
            provider_id=provider_id,
            capabilities=capabilities,
            specialization_confidence=MappingProxyType(dict(sorted(confidence.items()))),
            modalities=tuple(sorted(modalities)),
            context_capacity=max(context_capacities) if context_capacities else None,
            reliability=reliability,
            latency_p50_ms=self._median(latencies),
            evidence_count=len(provider_evidence),
        )

    @staticmethod
    def _median(values: list[float]) -> float | None:
        if not values:
            return None
        ordered = sorted(values)
        middle = len(ordered) // 2
        if len(ordered) % 2:
            return ordered[middle]
        return (ordered[middle - 1] + ordered[middle]) / 2.0


class ProviderCapabilityRegistry:
    """Bounded durable evidence registry for dynamic provider profiles."""

    def __init__(self, *, max_evidence_per_provider: int = 256, store=None) -> None:
        if max_evidence_per_provider < 1:
            raise ValueError("max_evidence_per_provider must be positive")
        self._max_evidence = max_evidence_per_provider
        self._evidence: dict[str, list[CapabilityEvidence]] = {}
        self._manual_capabilities: dict[str, tuple[str, ...] | None] = {}
        self._automatic_updates: dict[str, bool] = {}
        self._store = store
        if self._store is not None:
            for provider_id, state in self._store.load().items():
                self._evidence[provider_id] = list(state.get("evidence", ()))
                self._manual_capabilities[provider_id] = state.get("manual_capabilities")
                self._automatic_updates[provider_id] = state.get("automatic_updates", True)

    def _persist(self) -> None:
        if self._store is None:
            return
        providers = {
            provider_id: {
                "evidence": tuple(self._evidence.get(provider_id, ())),
                "manual_capabilities": self._manual_capabilities.get(provider_id),
                "automatic_updates": self._automatic_updates.get(provider_id, True),
            }
            for provider_id in set(self._evidence)
            | set(self._manual_capabilities)
            | set(self._automatic_updates)
        }
        self._store.save(providers)

    def ensure_provider(self, provider_id: str) -> None:
        if not provider_id.strip():
            raise ValueError("provider_id is required")
        self._evidence.setdefault(provider_id, [])
        self._automatic_updates.setdefault(provider_id, True)
        self._persist()

    def record(self, evidence: CapabilityEvidence) -> None:
        items = self._evidence.setdefault(evidence.provider_id, [])
        if any(item.evidence_id == evidence.evidence_id for item in items):
            raise ValueError("duplicate evidence_id")
        items.append(evidence)
        if len(items) > self._max_evidence:
            del items[:-self._max_evidence]
        self._automatic_updates.setdefault(evidence.provider_id, True)
        self._persist()

    def sync_metadata(
        self,
        provider_id: str,
        capabilities: tuple[str, ...],
        *,
        default_modality: str | None = None,
        force: bool = False,
    ) -> None:
        self.ensure_provider(provider_id)
        if default_modality is not None and not default_modality.strip():
            raise ValueError("default_modality must not be empty")
        if not force and not self._automatic_updates.get(provider_id, True):
            return
        retained = [
            item for item in self._evidence.get(provider_id, ())
            if item.source is not EvidenceSource.METADATA
        ]
        metadata = [
            CapabilityEvidence(
                provider_id=provider_id,
                capability=capability,
                source=EvidenceSource.METADATA,
                confidence=1.0,
                observed_at=utc_now(),
                evidence_id=f"definition-metadata:{provider_id}:{capability}",
                success=True,
                modality=default_modality,
            )
            for capability in sorted(set(capabilities))
        ]
        self._evidence[provider_id] = retained + metadata
        self._persist()

    def evidence_for(self, provider_id: str) -> tuple[CapabilityEvidence, ...]:
        return tuple(self._evidence.get(provider_id, ()))

    def set_manual_capabilities(
        self,
        provider_id: str,
        capabilities: tuple[str, ...] | None,
    ) -> None:
        self.ensure_provider(provider_id)
        if capabilities is not None:
            normalized = tuple(sorted(set(value.strip() for value in capabilities)))
            if any(not value for value in normalized):
                raise ValueError("manual capabilities must be non-empty")
            self._manual_capabilities[provider_id] = normalized
        else:
            self._manual_capabilities[provider_id] = None
        self._persist()

    def manual_capabilities_for(self, provider_id: str) -> tuple[str, ...] | None:
        return self._manual_capabilities.get(provider_id)

    def set_automatic_updates(self, provider_id: str, enabled: bool) -> None:
        self.ensure_provider(provider_id)
        self._automatic_updates[provider_id] = bool(enabled)
        self._persist()

    def automatic_updates_for(self, provider_id: str) -> bool:
        return self._automatic_updates.get(provider_id, True)

    def remove(self, provider_id: str) -> None:
        self._evidence.pop(provider_id, None)
        self._manual_capabilities.pop(provider_id, None)
        self._automatic_updates.pop(provider_id, None)
        self._persist()

    def profile_for(
        self,
        provider_id: str,
        *,
        capability_threshold: float = 0.50,
    ) -> CapabilityProfile:
        profile = CapabilityProfileBuilder().build(
            provider_id,
            self.evidence_for(provider_id),
            capability_threshold=capability_threshold,
        )
        manual = self._manual_capabilities.get(provider_id)
        if manual is None:
            return profile
        confidence = dict(profile.specialization_confidence)
        for capability in manual:
            confidence[capability] = 1.0
        return CapabilityProfile(
            provider_id=profile.provider_id,
            capabilities=manual,
            specialization_confidence=MappingProxyType(dict(sorted(confidence.items()))),
            modalities=profile.modalities,
            context_capacity=profile.context_capacity,
            reliability=profile.reliability,
            latency_p50_ms=profile.latency_p50_ms,
            evidence_count=profile.evidence_count,
            manual_capabilities=manual,
        )


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
