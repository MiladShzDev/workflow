from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Mapping


class ProviderType(StrEnum):
    WEB = "web"
    API = "api"
    LOCAL = "local"
    CUSTOM = "custom"


@dataclass(frozen=True, slots=True)
class ProviderDefinition:
    """Non-secret, user-managed provider configuration."""

    id: str
    display_name: str
    provider_type: ProviderType
    endpoint: str | None = None
    capabilities: tuple[str, ...] = ()
    enabled: bool = True
    configuration: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise ValueError("Provider id is required")
        if not self.display_name.strip():
            raise ValueError("Provider display name is required")
        if self.endpoint is not None and not self.endpoint.strip():
            raise ValueError("Provider endpoint must not be empty")
        if any(not capability.strip() for capability in self.capabilities):
            raise ValueError("Provider capabilities must be non-empty strings")
        if any(key.lower() in {"password", "token", "secret", "cookie", "api_key"} for key in self.configuration):
            raise ValueError("Provider secrets must not be stored in configuration")
