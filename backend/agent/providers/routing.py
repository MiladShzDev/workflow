from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from agent.providers.capabilities import matching_capability_confidence

from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition
from agent.providers.quota import ProviderQuotaTracker


@dataclass(frozen=True, slots=True)
class TaskRoutingRequirements:
    """Pure task-level requirements consumed by the bounded router."""

    task_id: str
    required_capabilities: tuple[str, ...]
    modality: str | None = None
    min_context_capacity: int | None = None
    complexity: float = 0.5
    min_reliability: float = 0.0
    max_latency_ms: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ValueError("task_id is required")
        capabilities = tuple(self.required_capabilities)
        if not capabilities or any(
            not isinstance(value, str) or not value.strip() for value in capabilities
        ):
            raise ValueError("required_capabilities must contain non-empty strings")
        if len(capabilities) != len(set(capabilities)):
            raise ValueError("required_capabilities must be unique")
        object.__setattr__(self, "required_capabilities", capabilities)
        if self.modality is not None and not self.modality.strip():
            raise ValueError("modality must not be empty")
        if self.min_context_capacity is not None and self.min_context_capacity < 1:
            raise ValueError("min_context_capacity must be positive")
        if not 0.0 <= self.complexity <= 1.0:
            raise ValueError("complexity must be between 0 and 1")
        if not 0.0 <= self.min_reliability <= 1.0:
            raise ValueError("min_reliability must be between 0 and 1")
        if self.max_latency_ms is not None and self.max_latency_ms < 0:
            raise ValueError("max_latency_ms must be non-negative")


@dataclass(frozen=True, slots=True)
class RoutingPolicy:
    """Deterministic weights; no provider-specific preferences are allowed."""

    capability_weight: float = 0.60
    reliability_weight: float = 0.25
    latency_weight: float = 0.15

    def __post_init__(self) -> None:
        weights = (
            self.capability_weight,
            self.reliability_weight,
            self.latency_weight,
        )
        if any(weight < 0 for weight in weights):
            raise ValueError("routing weights must be non-negative")
        if sum(weights) <= 0:
            raise ValueError("at least one routing weight must be positive")


@dataclass(frozen=True, slots=True)
class RoutingCandidate:
    provider_id: str
    score: float
    capability_score: float
    reliability: float
    latency_ms: float | None
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RoutingDecision:
    task_id: str
    selected_provider_id: str | None
    candidates: tuple[RoutingCandidate, ...]
    blocked_reason: str | None = None

    @property
    def routable(self) -> bool:
        return self.selected_provider_id is not None


class TaskRouter:
    """Pure, bounded task-level routing over already-known provider state.

    This class does not execute providers, retry tasks, mutate workspace state,
    inspect credentials, or change health/quota state.
    """

    def route(
        self,
        requirements: TaskRoutingRequirements,
        providers: Sequence[ProviderDefinition],
        profiles: Mapping[str, CapabilityProfile],
        health: ProviderHealthTracker,
        quota: ProviderQuotaTracker,
        *,
        policy: RoutingPolicy | None = None,
        now=None,
        excluded_provider_ids: frozenset[str] = frozenset(),
    ) -> RoutingDecision:
        policy = policy or RoutingPolicy()
        excluded = frozenset(excluded_provider_ids)
        if any(not isinstance(provider_id, str) or not provider_id.strip() for provider_id in excluded):
            raise ValueError("excluded_provider_ids must contain non-empty strings")
        unique_providers: dict[str, ProviderDefinition] = {}
        for provider in providers:
            if provider.id in unique_providers:
                raise ValueError("providers must have unique ids")
            unique_providers[provider.id] = provider

        candidates: list[RoutingCandidate] = []
        for provider_id in sorted(unique_providers):
            provider = unique_providers[provider_id]
            if provider_id in excluded:
                continue
            profile = profiles.get(provider_id)
            if not provider.enabled or profile is None:
                continue

            health_status = health.status(provider_id, now=now)
            if not health.available_for_routing(provider_id, now=now):
                continue
            if not quota.available_for_routing(provider_id, now=now):
                continue

            if requirements.modality is not None and requirements.modality not in profile.modalities:
                continue
            if (
                requirements.min_context_capacity is not None
                and (
                    profile.context_capacity is None
                    or profile.context_capacity < requirements.min_context_capacity
                )
            ):
                continue
            if profile.reliability < requirements.min_reliability:
                continue
            if (
                requirements.max_latency_ms is not None
                and (
                    profile.latency_p50_ms is None
                    or profile.latency_p50_ms > requirements.max_latency_ms
                )
            ):
                continue

            capability_values = [
                matching_capability_confidence(
                    profile.specialization_confidence,
                    capability,
                )
                for capability in requirements.required_capabilities
            ]
            if any(value <= 0.0 for value in capability_values):
                continue
            capability_score = sum(capability_values) / len(capability_values)

            # Higher complexity makes weak capability matches less competitive
            # without introducing a vendor-specific or provider-name heuristic.
            capability_score = capability_score ** (1.0 + requirements.complexity)

            latency_score = self._latency_score(
                profile.latency_p50_ms,
                requirements.max_latency_ms,
            )
            score = (
                policy.capability_weight * capability_score
                + policy.reliability_weight * profile.reliability
                + policy.latency_weight * latency_score
            )

            reasons = (
                f"capability_match={capability_score:.6f}",
                f"reliability={profile.reliability:.6f}",
                f"latency_p50_ms={profile.latency_p50_ms}",
                f"health={health_status.state.value}",
                "quota_available=True",
            )
            candidates.append(
                RoutingCandidate(
                    provider_id=provider_id,
                    score=score,
                    capability_score=capability_score,
                    reliability=profile.reliability,
                    latency_ms=profile.latency_p50_ms,
                    reasons=reasons,
                )
            )

        candidates.sort(key=lambda candidate: (-candidate.score, candidate.provider_id))
        if not candidates:
            return RoutingDecision(
                task_id=requirements.task_id,
                selected_provider_id=None,
                candidates=(),
                blocked_reason="no_eligible_provider",
            )

        return RoutingDecision(
            task_id=requirements.task_id,
            selected_provider_id=candidates[0].provider_id,
            candidates=tuple(candidates),
        )

    @staticmethod
    def _latency_score(latency_ms: float | None, budget_ms: float | None) -> float:
        if latency_ms is None:
            return 0.0
        if budget_ms is None:
            return 1.0 / (1.0 + latency_ms)
        return max(0.0, 1.0 - (latency_ms / max(budget_ms, 1.0)))
