from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.web_interaction import (
    WebInteractionValidationError,
    normalize_web_interaction_configuration,
    validate_provider_configuration,
)
from agent.providers.intelligence import CapabilityProfile
from core.agent_container import container


router = APIRouter(prefix="/api/v1/provider-definitions", tags=["provider-definitions"])
registry = container.provider_registry


_SECRET_KEYS = {"password", "token", "secret", "cookie", "api_key"}


def validate_configuration(value: dict[str, Any]) -> dict[str, Any]:
    if any(key.lower() in _SECRET_KEYS for key in value):
        raise ValueError("Provider secrets must not be stored in configuration")
    return value


def validate_secret_refs(value: dict[str, str]) -> dict[str, str]:
    if any(not isinstance(key, str) or not key.strip() or not isinstance(ref, str) or not ref.strip()
           for key, ref in value.items()):
        raise ValueError("Provider secret references must contain non-empty strings")
    return value


def _validate_web_interaction_request(
    provider_type: ProviderType | None,
    configuration: dict[str, Any] | None,
) -> None:
    if configuration is None or "web_interaction" not in configuration:
        return

    try:
        if provider_type is None:
            normalize_web_interaction_configuration(configuration["web_interaction"])
        else:
            validate_provider_configuration(provider_type.value, configuration)
    except WebInteractionValidationError as exc:
        # Invalid declarative interaction is an API contract error. Keep it
        # distinct from runtime-adapter conflicts, which remain HTTP 409.
        raise ValueError(str(exc)) from exc


class ProviderDefinitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=100)
    display_name: str = Field(min_length=1, max_length=200)
    provider_type: ProviderType
    endpoint: str | None = None
    capabilities: list[str] = Field(default_factory=list)
    enabled: bool = True
    configuration: dict[str, Any] = Field(default_factory=dict)
    secret_refs: dict[str, str] = Field(default_factory=dict)

    _validate_configuration = field_validator("configuration")(validate_configuration)
    _validate_secret_refs = field_validator("secret_refs")(validate_secret_refs)

    @model_validator(mode="after")
    def _validate_web_interaction(self):
        _validate_web_interaction_request(self.provider_type, self.configuration)
        return self

    def to_definition(self) -> ProviderDefinition:
        return ProviderDefinition(
            id=self.id,
            display_name=self.display_name,
            provider_type=self.provider_type,
            endpoint=self.endpoint,
            capabilities=tuple(self.capabilities),
            enabled=self.enabled,
            configuration=self.configuration,
            secret_refs=self.secret_refs,
        )


class ProviderUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=200)
    provider_type: ProviderType | None = None
    endpoint: str | None = None
    capabilities: list[str] | None = None
    enabled: bool | None = None
    configuration: dict[str, Any] | None = None
    secret_refs: dict[str, str] | None = None

    _validate_configuration = field_validator("configuration")(validate_configuration)
    _validate_secret_refs = field_validator("secret_refs")(validate_secret_refs)

    @model_validator(mode="after")
    def _validate_web_interaction(self):
        _validate_web_interaction_request(self.provider_type, self.configuration)
        return self


class ProviderReorderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider_ids: list[str]


def serialize_profile(profile: CapabilityProfile | None) -> dict[str, Any] | None:
    if profile is None:
        return None
    return {
        "provider_id": profile.provider_id,
        "capabilities": list(profile.capabilities),
        "specialization_confidence": dict(profile.specialization_confidence),
        "modalities": list(profile.modalities),
        "context_capacity": profile.context_capacity,
        "reliability": profile.reliability,
        "latency_p50_ms": profile.latency_p50_ms,
        "evidence_count": profile.evidence_count,
    }


def serialize(provider: ProviderDefinition) -> dict[str, Any]:
    return {
        "id": provider.id,
        "display_name": provider.display_name,
        "provider_type": provider.provider_type.value,
        "endpoint": provider.endpoint,
        "capabilities": list(provider.capabilities),
        "enabled": provider.enabled,
        "configuration": dict(provider.configuration),
        "secret_refs": dict(provider.secret_refs),
    }


@router.get("")
async def list_provider_definitions(include_disabled: bool = True):
    return {"providers": [serialize(p) for p in registry.list(include_disabled=include_disabled)]}


@router.post("", status_code=201)
async def create_provider_definition(request: ProviderDefinitionRequest):
    try:
        definition = request.to_definition()
        container.provider_manager.validate_definition(definition)
        registry.add(definition)
        container.sync_provider_runtime()
        container.ensure_provider_capability_profile(definition)
        container.schedule_provider_capability_discovery(definition)
    except WebInteractionValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return serialize(registry.get(request.id))


@router.patch("/{provider_id}")
async def update_provider_definition(provider_id: str, request: ProviderUpdateRequest):
    current = registry.get(provider_id)
    if current is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    values = request.model_dump(exclude_unset=True)
    updated = ProviderDefinition(
        id=current.id,
        display_name=values.get("display_name", current.display_name),
        provider_type=values.get("provider_type", current.provider_type),
        endpoint=values.get("endpoint", current.endpoint),
        capabilities=tuple(values.get("capabilities", current.capabilities)),
        enabled=values.get("enabled", current.enabled),
        configuration=values.get("configuration", current.configuration),
        secret_refs=values.get("secret_refs", current.secret_refs),
    )
    try:
        container.provider_manager.validate_definition(updated)
        registry.upsert(updated)
        container.sync_provider_runtime()
        container.ensure_provider_capability_profile(updated)
        container.schedule_provider_capability_discovery(updated)
    except WebInteractionValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return serialize(updated)


@router.post("/{provider_id}/enable")
async def enable_provider_definition(provider_id: str):
    return await _set_enabled(provider_id, True)


@router.post("/{provider_id}/disable")
async def disable_provider_definition(provider_id: str):
    return await _set_enabled(provider_id, False)


async def _set_enabled(provider_id: str, enabled: bool):
    current = registry.get(provider_id)
    if current is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    updated = ProviderDefinition(
        id=current.id,
        display_name=current.display_name,
        provider_type=current.provider_type,
        endpoint=current.endpoint,
        capabilities=current.capabilities,
        enabled=enabled,
        configuration=current.configuration,
        secret_refs=current.secret_refs,
    )
    registry.upsert(updated)
    container.sync_provider_runtime()
    if enabled:
        container.ensure_provider_capability_profile(updated)
        container.schedule_provider_capability_discovery(updated)
    else:
        container.invalidate_provider_capabilities(updated.id)
    return serialize(updated)


@router.post("/{provider_id}/discover")
async def discover_provider_capabilities(provider_id: str):
    try:
        definition = registry.get(provider_id)
        if definition is None:
            raise ValueError(f"Provider not found: {provider_id}")
        profile = await container.discover_provider_definition(definition)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"profile": serialize_profile(profile)}


@router.get("/{provider_id}/capability-profile")
async def get_capability_profile(provider_id: str):
    if registry.get(provider_id) is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    definition = registry.get(provider_id)
    profile = container.capability_discovery.load(provider_id)
    if definition is not None and definition.enabled and (
        profile is None or profile.evidence_count == 0
    ):
        container.ensure_provider_capability_profile(definition)
        container.schedule_provider_capability_discovery(definition)
        profile = container.capability_discovery.load(provider_id)
    return {"profile": serialize_profile(profile)}


@router.post("/reorder")
async def reorder_provider_definitions(request: ProviderReorderRequest):
    try:
        registry.reorder(tuple(request.provider_ids))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"providers": [serialize(p) for p in registry.list()]}


@router.delete("/{provider_id}", status_code=204)
async def delete_provider_definition(provider_id: str):
    if not registry.remove(provider_id):
        raise HTTPException(status_code=404, detail="Provider not found")
    container.invalidate_provider_capabilities(provider_id)
    container.sync_provider_runtime()
