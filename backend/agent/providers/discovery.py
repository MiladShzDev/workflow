from __future__ import annotations

import asyncio
import json
import re
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from agent.providers.capability_persistence import CapabilityProfileStore
from agent.response.json_repair import JsonRepair
from agent.providers.intelligence import (
    CapabilityEvidence,
    CapabilityProfile,
    CapabilityProfileBuilder,
    EvidenceSource,
    normalize_capability_identifier,
)
from agent.providers.models import ProviderDefinition
from agent.providers.official_metadata import TrustedOfficialMetadataAdapter


Probe = Callable[[str, str, str], Awaitable[dict[str, Any]]]


@dataclass(frozen=True, slots=True)
class CapabilityDiscoveryPolicy:
    # Desktop WebView response observation permits up to 60 seconds. Keep a
    # small margin so discovery does not persist an empty profile while the
    # provider request is still within its execution budget.
    timeout_seconds: float = 65.0
    max_response_chars: int = 8000

    def __post_init__(self) -> None:
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if self.max_response_chars < 256:
            raise ValueError("max_response_chars must be at least 256")


class CapabilityDiscovery:
    """Bounded evidence ingress; never executes workspace actions."""

    PROBE_PROMPT = (
        "Capability discovery probe. Do not perform any task or action. "
        "Return ONLY JSON with this shape: "
        '{"capabilities":["..."],"modality":"text","context_capacity":null}. '
        "List only capabilities you can reliably perform."
    )

    def __init__(
        self,
        *,
        store: CapabilityProfileStore,
        probe: Probe | None = None,
        policy: CapabilityDiscoveryPolicy | None = None,
        builder: CapabilityProfileBuilder | None = None,
        official_metadata_adapter: TrustedOfficialMetadataAdapter | None = None,
    ) -> None:
        self._store = store
        self._probe = probe
        self._policy = policy or CapabilityDiscoveryPolicy()
        self._builder = builder or CapabilityProfileBuilder()
        self._official_metadata_adapter = official_metadata_adapter or TrustedOfficialMetadataAdapter()

    async def discover(
        self,
        definition: ProviderDefinition,
        *,
        request_id: str,
    ) -> CapabilityProfile:
        if not isinstance(definition, ProviderDefinition):
            raise ValueError("definition must be a ProviderDefinition")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")

        evidence: list[CapabilityEvidence] = []
        observed_at = datetime.now(timezone.utc)

        for index, capability in enumerate(definition.capabilities):
            normalized_capability = normalize_capability_identifier(capability)
            if normalized_capability is None:
                continue
            evidence.append(
                CapabilityEvidence(
                    provider_id=definition.id,
                    capability=normalized_capability,
                    source=EvidenceSource.METADATA,
                    confidence=0.50,
                    observed_at=observed_at,
                    evidence_id=f"{request_id}:metadata:{index}",
                    provenance={
                        "kind": "provider_definition",
                        "provider_type": definition.provider_type.value,
                    },
                )
            )

        official_evidence = await self._official_metadata_adapter.discover(
            definition,
            request_id=request_id,
        )
        evidence.extend(official_evidence)

        if self._probe is not None and definition.enabled:
            probe_evidence = await self._run_probe(definition, request_id)
            evidence.extend(probe_evidence)
            discovered = {item.capability for item in probe_evidence}
            for index, capability in enumerate(definition.capabilities):
                normalized_capability = normalize_capability_identifier(capability)
                if normalized_capability is None or normalized_capability in discovered:
                    continue
                evidence.append(
                    CapabilityEvidence(
                        provider_id=definition.id,
                        capability=normalized_capability,
                        source=EvidenceSource.PROBE,
                        confidence=0.80,
                        observed_at=datetime.now(timezone.utc),
                        evidence_id=f"{request_id}:probe-negative:{index}",
                        success=False,
                        provenance={
                            "kind": "controlled_runtime_probe",
                            "request_id": request_id,
                        },
                    )
                )

        profile = self._builder.build(
            definition.id,
            tuple(evidence),
        )
        _, existing_profile = self._store.load(definition.id)
        if not evidence and existing_profile is not None and existing_profile.evidence_count > 0:
            # A transient runtime/authentication failure must not erase the last
            # valid capability profile.
            return existing_profile
        self._store.save(definition.id, tuple(evidence), profile)
        return profile

    def ensure_profile(self, provider_id: str) -> CapabilityProfile:
        if not isinstance(provider_id, str) or not provider_id.strip():
            raise ValueError("provider_id is required")
        existing = self.load(provider_id)
        if existing is not None:
            return existing
        profile = self._builder.build(provider_id, ())
        self._store.save(provider_id, (), profile)
        return profile

    def load(self, provider_id: str) -> CapabilityProfile | None:
        _, profile = self._store.load(provider_id)
        return profile

    def load_evidence(self, provider_id: str) -> tuple[CapabilityEvidence, ...]:
        evidence, _ = self._store.load(provider_id)
        return evidence

    def invalidate(self, provider_id: str) -> bool:
        return self._store.remove(provider_id)

    @staticmethod
    def _parse_probe_payload(raw: str) -> dict[str, Any] | None:
        candidate = raw.strip()
        if not candidate:
            return None

        fenced_pattern = re.compile(
            r"\\x60\\x60\\x60(?:json)?\\s*([\\s\\S]*?)\\x60\\x60\\x60",
            flags=re.IGNORECASE,
        )
        values = [candidate, *fenced_pattern.findall(candidate)]

        for value in values:
            try:
                parsed = json.loads(value)
            except (TypeError, ValueError, json.JSONDecodeError):
                parsed = JsonRepair.parse(value)
            if isinstance(parsed, dict):
                return parsed

        start = candidate.find("{")
        if start < 0:
            return None

        depth = 0
        in_string = False
        escaped = False
        for index in range(start, len(candidate)):
            char = candidate[index]
            if escaped:
                escaped = False
                continue
            if char == "\\\\":
                escaped = True
                continue
            if char == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    extracted = candidate[start:index + 1]
                    try:
                        parsed = json.loads(extracted)
                    except (TypeError, ValueError, json.JSONDecodeError):
                        parsed = JsonRepair.parse(extracted)
                    return parsed if isinstance(parsed, dict) else None
        return None

    async def _run_probe(
        self,
        definition: ProviderDefinition,
        request_id: str,
    ) -> tuple[CapabilityEvidence, ...]:
        probe_id = f"{request_id}:probe"
        started = time.monotonic()
        try:
            response = await asyncio.wait_for(
                self._probe(definition.id, self.PROBE_PROMPT, probe_id),
                timeout=self._policy.timeout_seconds,
            )
        except Exception:
            return ()
        if not isinstance(response, dict) or response.get("success") is not True:
            return ()

        actions = response.get("actions")
        if actions not in (None, []):
            return ()

        raw = response.get("result")
        if raw is None:
            raw = response.get("response")
        if isinstance(raw, dict):
            payload = raw
        elif isinstance(raw, str):
            if len(raw) > self._policy.max_response_chars:
                return ()
            payload = self._parse_probe_payload(raw)
        else:
            return ()
        if not isinstance(payload, dict):
            return ()

        capabilities = payload.get("capabilities")
        if not isinstance(capabilities, list):
            return ()
        modality = payload.get("modality")
        if modality is not None and not isinstance(modality, str):
            return ()
        context_capacity = payload.get("context_capacity")
        if context_capacity is not None and (
            not isinstance(context_capacity, int) or isinstance(context_capacity, bool) or context_capacity < 1
        ):
            return ()

        latency_ms = (time.monotonic() - started) * 1000.0
        evidence: list[CapabilityEvidence] = []
        for index, capability in enumerate(capabilities[:32]):
            normalized_capability = normalize_capability_identifier(capability)
            if normalized_capability is None:
                continue
            evidence.append(
                CapabilityEvidence(
                    provider_id=definition.id,
                    capability=normalized_capability,
                    source=EvidenceSource.PROBE,
                    confidence=0.80,
                    observed_at=datetime.now(timezone.utc),
                    evidence_id=f"{probe_id}:{index}",
                    success=True,
                    latency_ms=latency_ms,
                    modality=modality.strip() if isinstance(modality, str) and modality.strip() else None,
                    context_capacity=context_capacity,
                    provenance={
                        "kind": "controlled_runtime_probe",
                        "request_id": probe_id,
                    },
                )
            )
        return tuple(evidence)
