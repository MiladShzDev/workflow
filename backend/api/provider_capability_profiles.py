from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from agent.execution.provider_bridge import ProviderBridge
from agent.providers.capabilities import PROVIDER_CAPABILITIES
from agent.providers.capability_profile_service import (
    default_capability_profile_service,
)
from agent.providers.intelligence import CapabilityEvidence, EvidenceSource, utc_now
from agent.providers.models import ProviderDefinition
from core.agent_container import container

router = APIRouter(
    prefix="/api/v1/provider-definitions",
    tags=["provider-capability-profiles"],
)
service = default_capability_profile_service()


class CapabilityProbeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    capability: str = Field(min_length=1, max_length=100)
    request_id: str = Field(min_length=1, max_length=128)


class CapabilityProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    capabilities: list[str] | None = None
    automatic_updates: bool | None = None

    @field_validator("capabilities")
    @classmethod
    def validate_capabilities(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        normalized = [item.strip() for item in value]
        if any(not item for item in normalized):
            raise ValueError("capabilities must contain non-empty strings")
        if len(normalized) != len(set(normalized)):
            raise ValueError("capabilities must be unique")
        return normalized


def _definition(provider_id: str) -> ProviderDefinition:
    definition = container.provider_registry.get(provider_id)
    if definition is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    return definition


def _serialize(provider_id: str) -> dict[str, Any]:
    profile = service.profile_for(provider_id)
    evidence = service.evidence_for(provider_id)
    return {
        "provider_id": profile.provider_id,
        "code_owned": provider_id in PROVIDER_CAPABILITIES,
        "capabilities": list(profile.capabilities),
        "specialization_confidence": dict(profile.specialization_confidence),
        "modalities": list(profile.modalities),
        "context_capacity": profile.context_capacity,
        "reliability": profile.reliability,
        "latency_p50_ms": profile.latency_p50_ms,
        "evidence_count": profile.evidence_count,
        "manual_capabilities": (
            None if profile.manual_capabilities is None
            else list(profile.manual_capabilities)
        ),
        "automatic_updates": service.automatic_updates_for(provider_id),
        "evidence": [
            {
                "evidence_id": item.evidence_id,
                "capability": item.capability,
                "source": item.source.value,
                "confidence": item.confidence,
                "observed_at": item.observed_at.isoformat(),
                "success": item.success,
                "latency_ms": item.latency_ms,
                "modality": item.modality,
                "context_capacity": item.context_capacity,
            }
            for item in evidence
        ],
    }


@router.get("/{provider_id}/capability-profile")
async def get_capability_profile(provider_id: str):
    _definition(provider_id)
    service.initialize(_definition(provider_id))
    return _serialize(provider_id)


@router.patch("/{provider_id}/capability-profile")
async def update_capability_profile(
    provider_id: str,
    request: CapabilityProfileUpdateRequest,
):
    _definition(provider_id)
    try:
        if request.capabilities is not None:
            service.set_manual_capabilities(
                provider_id,
                tuple(request.capabilities),
            )
        if request.automatic_updates is not None:
            service.set_automatic_updates(
                provider_id,
                request.automatic_updates,
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _serialize(provider_id)


@router.post("/{provider_id}/capability-profile/refresh")
async def refresh_capability_profile(provider_id: str):
    definition = _definition(provider_id)
    try:
        service.refresh_metadata(definition)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _serialize(provider_id)


@router.post("/{provider_id}/capability-profile/probe")
async def probe_capability_profile(
    provider_id: str,
    request: CapabilityProbeRequest,
):
    _definition(provider_id)
    normalized = request.capability.strip()
    if not normalized:
        raise HTTPException(status_code=400, detail="capability is required")

    result = await ProviderBridge(
        capability_profile_service=service,
    ).probe_capability(
        provider_id,
        normalized,
        request.request_id,
    )
    if result.get("reason") == "No runtime probe is defined for this capability":
        raise HTTPException(status_code=400, detail=result["reason"])

    if result.get("verified") is True:
        service.record(
            CapabilityEvidence(
                provider_id=provider_id,
                capability=normalized,
                source=EvidenceSource.PROBE,
                confidence=1.0,
                observed_at=utc_now(),
                evidence_id=f"probe:{provider_id}:{request.request_id}:{normalized}",
                success=True,
            )
        )
    return {
        **_serialize(provider_id),
        "probe": {
            "capability": normalized,
            "request_id": request.request_id,
            "verified": result.get("verified") is True,
        },
    }


@router.post("/{provider_id}/capability-profile/reset-manual")
async def reset_manual_capability_profile(provider_id: str):
    _definition(provider_id)
    try:
        service.set_manual_capabilities(provider_id, None)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _serialize(provider_id)
