from __future__ import annotations

from agent.providers.core.base_provider import BaseAIProvider
from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.models import ProviderDefinition


class DynamicWebProvider(BaseAIProvider):
    """Runtime adapter for a user-defined Web provider instance."""

    def __init__(
        self,
        definition: ProviderDefinition,
        credential_resolver: ProviderCredentialResolver | None = None,
    ) -> None:
        if definition.provider_type.value != "web":
            raise ValueError("DynamicWebProvider requires a web provider definition")
        super().__init__(definition.id)
        self.definition = definition
        self._credential_resolver = credential_resolver

    def capabilities(self) -> list[str]:
        return list(self.definition.capabilities)

    async def send(
        self,
        message: str,
        request_id: str,
        *,
        interaction_kind: str = "execution",
    ):
        if self._credential_resolver is not None and self.definition.secret_refs:
            # Resolution is deliberately ephemeral. The current WebView adapter
            # authenticates through the desktop UI; resolved values are therefore
            # validated for availability but never passed into WebView messages.
            self._credential_resolver.resolve(self.definition)
        return await super().send(
            message,
            request_id,
            interaction_kind=interaction_kind,
        )
