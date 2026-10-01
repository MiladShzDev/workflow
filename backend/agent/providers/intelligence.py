from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import re
from enum import StrEnum
from types import MappingProxyType
from typing import Mapping


CAPABILITY_IDENTIFIER_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def normalize_capability_identifier(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = re.sub(r"[\\s_]+", "-", value.strip().lower())
    normalized = normalized.strip("-")
    if not normalized or normalized in {"...", "…"}:
        return None
    if CAPABILITY_IDENTIFIER_PATTERN.fullmatch(normalized) is None:
        return None
    return normalized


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
    provenance: Mapping[str, str] = MappingProxyType({})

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
        if not isinstance(self.provenance, Mapping):
            raise ValueError("provenance must be a mapping")
        if any(
            not isinstance(key, str) or not key.strip()
            or not isinstance(value, str)
            for key, value in self.provenance.items()
        ):
            raise ValueError("provenance must contain string keys and values")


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
    """Bounded in-memory evidence registry for dynamic provider profiles."""

    def __init__(self, *, max_evidence_per_provider: int = 256) -> None:
        if max_evidence_per_provider < 1:
            raise ValueError("max_evidence_per_provider must be positive")
        self._max_evidence = max_evidence_per_provider
        self._evidence: dict[str, list[CapabilityEvidence]] = {}

    def record(self, evidence: CapabilityEvidence) -> None:
        items = self._evidence.setdefault(evidence.provider_id, [])
        if any(item.evidence_id == evidence.evidence_id for item in items):
            raise ValueError("duplicate evidence_id")
        items.append(evidence)
        if len(items) > self._max_evidence:
            del items[:-self._max_evidence]

    def evidence_for(self, provider_id: str) -> tuple[CapabilityEvidence, ...]:
        return tuple(self._evidence.get(provider_id, ()))

    def profile_for(
        self,
        provider_id: str,
        *,
        capability_threshold: float = 0.50,
    ) -> CapabilityProfile:
        return CapabilityProfileBuilder().build(
            provider_id,
            self.evidence_for(provider_id),
            capability_threshold=capability_threshold,
        )


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
