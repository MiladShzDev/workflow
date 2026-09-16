from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from agent.providers.models import ProviderDefinition, ProviderType
from core.agent_container import container


router = APIRouter(prefix="/api/v1/provider-definitions", tags=["provider-definitions"])
registry = container.provider_registry


_SECRET_KEYS = {"password", "token", "secret", "cookie", "api_key"}


def validate_configuration(value: dict[str, Any]) -> dict[str, Any]:
    if any(key.lower() in _SECRET_KEYS for key in value):
        raise ValueError("Provider secrets must not be stored in configuration")
    return value


class ProviderDefinitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=100)
    display_name: str = Field(min_length=1, max_length=200)
    provider_type: ProviderType
    endpoint: str | None = None
    capabilities: list[str] = Field(default_factory=list)
    enabled: bool = True
    configuration: dict[str, Any] = Field(default_factory=dict)

    _validate_configuration = field_validator("configuration")(validate_configuration)

    def to_definition(self) -> ProviderDefinition:
        return ProviderDefinition(
            id=self.id,
            display_name=self.display_name,
            provider_type=self.provider_type,
            endpoint=self.endpoint,
            capabilities=tuple(self.capabilities),
            enabled=self.enabled,
            configuration=self.configuration,
        )


class ProviderUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=200)
    provider_type: ProviderType | None = None
    endpoint: str | None = None
    capabilities: list[str] | None = None
    enabled: bool | None = None
    configuration: dict[str, Any] | None = None

    _validate_configuration = field_validator("configuration")(validate_configuration)


class ProviderReorderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider_ids: list[str]


def serialize(provider: ProviderDefinition) -> dict[str, Any]:
    return {
        "id": provider.id,
        "display_name": provider.display_name,
        "provider_type": provider.provider_type.value,
        "endpoint": provider.endpoint,
        "capabilities": list(provider.capabilities),
        "enabled": provider.enabled,
        "configuration": dict(provider.configuration),
    }


@router.get("")
async def list_provider_definitions(include_disabled: bool = True):
    return {"providers": [serialize(p) for p in registry.list(include_disabled=include_disabled)]}


@router.post("", status_code=201)
async def create_provider_definition(request: ProviderDefinitionRequest):
    try:
        registry.add(request.to_definition())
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
    )
    registry.upsert(updated)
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
    )
    registry.upsert(updated)
    return serialize(updated)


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
