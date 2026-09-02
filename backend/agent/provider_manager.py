from typing import Any

from agent.providers.base import AIProvider


class ProviderManager:

    def __init__(self):
        self.providers: dict[str, AIProvider] = {}

    def register(self, provider: AIProvider):
        self.providers[provider.name] = provider

    def list_providers(self):
        return [
            {
                "name": provider.name,
                "status": provider.status(),
            }
            for provider in self.providers.values()
        ]

    def get(self, name: str) -> AIProvider | None:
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

    def get_available_provider(self) -> AIProvider | None:
        for provider in self.providers.values():
            if provider.status().get("available"):
                return provider

        return None
