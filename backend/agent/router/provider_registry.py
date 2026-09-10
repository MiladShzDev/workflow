from agent.provider_manager import ProviderManager
from agent.providers.capabilities import (
    has_capability,
)


class ProviderRegistry:

    def __init__(
        self,
        manager: ProviderManager,
    ):
        self.manager = manager

    def get(
        self,
        name: str,
    ):
        return self.manager.get(
            name
        )

    def all(
        self,
    ):
        return list(
            self.manager.providers.values()
        )

    def by_capability(
        self,
        capability: str,
    ):
        return [
            provider
            for provider in self.manager.providers.values()
            if has_capability(
                provider.name,
                capability,
            )
        ]


_registry = None


def init_registry(
    manager: ProviderManager,
):
    global _registry

    _registry = ProviderRegistry(
        manager
    )


def get_provider(
    name: str,
):
    if _registry is None:
        return None

    return _registry.get(
        name
    )


def get_all_providers():
    if _registry is None:
        return []

    return _registry.all()


def get_providers_for_capability(
    capability: str,
):
    if _registry is None:
        return []

    return _registry.by_capability(
        capability
    )
