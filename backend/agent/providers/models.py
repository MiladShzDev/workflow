from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Mapping

from agent.providers.web_interaction import validate_provider_configuration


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
    secret_refs: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("Provider id is required")
        if not isinstance(self.display_name, str) or not self.display_name.strip():
            raise ValueError("Provider display name is required")
        if self.endpoint is not None and (not isinstance(self.endpoint, str) or not self.endpoint.strip()):
            raise ValueError("Provider endpoint must not be empty")
        if any(not isinstance(capability, str) or not capability.strip() for capability in self.capabilities):
            raise ValueError("Provider capabilities must be non-empty strings")
        if any(not isinstance(key, str) or key.lower() in {"password", "token", "secret", "cookie", "api_key"} for key in self.configuration):
            raise ValueError("Provider secrets must not be stored in configuration")
        validate_provider_configuration(self.provider_type.value, self.configuration)
        if not isinstance(self.secret_refs, Mapping):
            raise ValueError("Provider secret references must be an object")
        if any(
            not isinstance(key, str) or not key.strip()
            or not isinstance(value, str) or not value.strip()
            for key, value in self.secret_refs.items()
        ):
            raise ValueError("Provider secret references must contain non-empty strings")
