from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

from agent.providers.intelligence import (
    CapabilityEvidence,
    EvidenceSource,
    normalize_capability_identifier,
)
from agent.providers.models import ProviderDefinition


@dataclass(frozen=True, slots=True)
class OfficialMetadataPolicy:
    timeout_seconds: float = 5.0
    max_response_chars: int = 16000

    def __post_init__(self) -> None:
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if self.max_response_chars < 256:
            raise ValueError("max_response_chars must be at least 256")


class TrustedOfficialMetadataAdapter:
    """Fetches one explicitly configured official JSON source without credentials."""

    CONFIG_KEY = "official_metadata"

    def __init__(self, *, policy: OfficialMetadataPolicy | None = None) -> None:
        self._policy = policy or OfficialMetadataPolicy()

    async def discover(
        self,
        definition: ProviderDefinition,
        *,
        request_id: str,
    ) -> tuple[CapabilityEvidence, ...]:
        source = definition.configuration.get(self.CONFIG_KEY)
        if not isinstance(source, dict):
            return ()

        url = source.get("url")
        domain = source.get("domain")
        provider_id = source.get("provider_id")
        if (
            not isinstance(url, str)
            or not isinstance(domain, str)
            or not isinstance(provider_id, str)
            or provider_id != definition.id
        ):
            return ()

        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.hostname != domain:
            return ()

        try:
            async with httpx.AsyncClient(
                timeout=self._policy.timeout_seconds,
                follow_redirects=False,
                headers={"Accept": "application/json"},
            ) as client:
                response = await client.get(url)
        except Exception:
            return ()

        if response.status_code != 200:
            return ()

        final_host = response.url.hostname
        if final_host != domain:
            return ()

        body = response.text
        if len(body) > self._policy.max_response_chars:
            return ()

        try:
            payload = response.json()
        except ValueError:
            return ()
        if not isinstance(payload, dict) or payload.get("provider_id") != definition.id:
            return ()

        capabilities = payload.get("capabilities")
        if not isinstance(capabilities, list):
            return ()

        modality = payload.get("modality")
        if modality is not None and (
            not isinstance(modality, str) or not modality.strip()
        ):
            return ()

        context_capacity = payload.get("context_capacity")
        if context_capacity is not None and (
            not isinstance(context_capacity, int)
            or isinstance(context_capacity, bool)
            or context_capacity < 1
        ):
            return ()

        observed_at = response.headers.get("date")
        provenance = {
            "kind": "trusted_official_metadata",
            "request_id": request_id,
            "domain": domain,
            "url": url,
        }
        evidence: list[CapabilityEvidence] = []
        for index, capability in enumerate(capabilities[:32]):
            normalized_capability = normalize_capability_identifier(capability)
            if normalized_capability is None:
                continue
            evidence.append(
                CapabilityEvidence(
                    provider_id=definition.id,
                    capability=normalized_capability,
                    source=EvidenceSource.METADATA,
                    confidence=0.50,
                    observed_at=self._observed_at(observed_at),
                    evidence_id=f"{request_id}:official:{index}",
                    modality=modality.strip() if isinstance(modality, str) else None,
                    context_capacity=context_capacity,
                    provenance=provenance,
                )
            )
        return tuple(evidence)

    @staticmethod
    def _observed_at(value: str | None):
        from datetime import datetime, timezone
        from email.utils import parsedate_to_datetime

        if value:
            try:
                parsed = parsedate_to_datetime(value)
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                return parsed.astimezone(timezone.utc)
            except (TypeError, ValueError, OverflowError):
                pass
        return datetime.now(timezone.utc)
