from typing import Any

from agent.providers.core.base_provider import BaseAIProvider
from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.factory import ProviderRuntimeAdapterFactory
from agent.providers.models import ProviderDefinition


class ProviderManager:
    """Runtime registry whose dynamic entries are created from ProviderDefinition."""

    def __init__(
        self,
        *,
        adapter_factory: ProviderRuntimeAdapterFactory | None = None,
    ):
        self.providers: dict[str, BaseAIProvider] = {}
        self._dynamic_provider_ids: set[str] = set()
        self._dynamic_definitions: dict[str, ProviderDefinition] = {}
        self._adapter_factory = adapter_factory or ProviderRuntimeAdapterFactory()

    def register(self, provider: BaseAIProvider):
        self.providers[provider.name] = provider

    def validate_definition(self, definition: ProviderDefinition) -> None:
        """Validate that a user definition has a supported runtime adapter."""
        self._adapter_factory.create(definition)

    def register_dynamic(
        self,
        definition: ProviderDefinition,
        credential_resolver: ProviderCredentialResolver | None = None,
    ) -> None:
        if not definition.enabled:
            raise ValueError("Disabled provider cannot be registered")

        existing = self.providers.get(definition.id)
        if existing is not None and definition.id not in self._dynamic_provider_ids:
            raise ValueError(f"Provider id is already reserved: {definition.id}")

        adapter = self._adapter_factory.create(definition, credential_resolver)
        self.providers[definition.id] = adapter
        self._dynamic_provider_ids.add(definition.id)
        self._dynamic_definitions[definition.id] = definition

    def unregister_dynamic(self, provider_id: str) -> bool:
        if provider_id not in self._dynamic_provider_ids:
            return False
        self.providers.pop(provider_id, None)
        self._dynamic_provider_ids.discard(provider_id)
        self._dynamic_definitions.pop(provider_id, None)
        return True

    def is_dynamic(self, provider_id: str) -> bool:
        return provider_id in self._dynamic_provider_ids

    def sync_dynamic(
        self,
        definitions: tuple[ProviderDefinition, ...],
        credential_resolver: ProviderCredentialResolver | None = None,
    ) -> None:
        configured = {definition.id: definition for definition in definitions}

        for provider_id in tuple(self._dynamic_provider_ids):
            definition = configured.get(provider_id)
            if definition is None or not definition.enabled:
                self.unregister_dynamic(provider_id)

        for definition in definitions:
            if not definition.enabled:
                continue
            if definition.id in self.providers and definition.id not in self._dynamic_provider_ids:
                continue
            if (
                definition.id in self._dynamic_provider_ids
                and self._dynamic_definitions.get(definition.id) == definition
            ):
                continue

            preserved_controller = None
            existing = self.providers.get(definition.id)
            if (
                existing is not None
                and definition.id in self._dynamic_provider_ids
            ):
                preserved_controller = existing.connection.get_controller()

            if definition.id in self._dynamic_provider_ids:
                self.unregister_dynamic(definition.id)
            self.register_dynamic(definition, credential_resolver)

            if preserved_controller is not None:
                self.providers[definition.id].attach(preserved_controller)

    def list_providers(self):
        return [
            {"name": provider.name, "status": provider.status()}
            for provider in self.providers.values()
        ]

    def get(self, name: str) -> BaseAIProvider | None:
        return self.providers.get(name)

    def attach(self, name: str, controller: Any) -> bool:
        provider = self.get(name)
        if provider is None:
            return False
        provider.attach(controller)
        return True

    def detach(self, name: str) -> bool:
        provider = self.get(name)
        if provider is None:
            return False
        provider.detach()
        return True

    def get_available_provider(self) -> BaseAIProvider | None:
        for provider in self.providers.values():
            if provider.status().get("available"):
                return provider
        return None
