from typing import Any

from agent.providers.core.base_provider import BaseAIProvider


class ProviderManager:

    def __init__(self):
        self.providers: dict[str, BaseAIProvider] = {}

    def register(
        self,
        provider: BaseAIProvider,
    ):
        self.providers[provider.name] = provider

    def list_providers(self):

        return [
            {
                "name": provider.name,
                "status": provider.status(),
            }
            for provider in self.providers.values()
        ]

    def get(
        self,
        name: str,
    ) -> BaseAIProvider | None:

        return self.providers.get(name)

    def attach(
        self,
        name: str,
        controller: Any,
    ) -> bool:

        provider = self.get(name)

        if provider is None:
            return False

        provider.attach(controller)

        return True

    def detach(
        self,
        name: str,
    ) -> bool:

        provider = self.get(name)

        if provider is None:
            return False

        provider.detach()

        return True

    def get_available_provider(
        self,
    ) -> BaseAIProvider | None:

        for provider in self.providers.values():

            if provider.status().get(
                "available"
            ):
                return provider

        return None