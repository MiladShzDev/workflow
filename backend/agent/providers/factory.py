from __future__ import annotations

from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.dynamic import DynamicWebProvider
from agent.providers.http import DynamicHTTPProvider
from agent.providers.models import ProviderDefinition, ProviderType


class ProviderRuntimeAdapterFactory:
    """Create runtime adapters from user-managed provider definitions only."""

    CUSTOM_HTTP_ADAPTER = "http_json"

    def create(
        self,
        definition: ProviderDefinition,
        credential_resolver: ProviderCredentialResolver | None = None,
    ):
        if not isinstance(definition, ProviderDefinition):
            raise TypeError("definition must be a ProviderDefinition")

        if definition.provider_type is ProviderType.WEB:
            return DynamicWebProvider(definition, credential_resolver)

        if definition.provider_type in {ProviderType.API, ProviderType.LOCAL}:
            return DynamicHTTPProvider(definition, credential_resolver)

        if definition.provider_type is ProviderType.CUSTOM:
            adapter = definition.configuration.get("adapter")
            if adapter != self.CUSTOM_HTTP_ADAPTER:
                raise ValueError(
                    "Custom provider requires a supported runtime adapter manifest"
                )
            return DynamicHTTPProvider(definition, credential_resolver)

        raise ValueError("Unsupported provider type")
