from __future__ import annotations

from threading import RLock

from agent.providers.models import ProviderDefinition


class ProviderRegistry:
    """Thread-safe registry for user-managed provider definitions.

    Persistence and runtime adapters are intentionally separate concerns and
    will be added in subsequent slices.
    """

    def __init__(self) -> None:
        self._providers: dict[str, ProviderDefinition] = {}
        self._lock = RLock()

    def add(self, provider: ProviderDefinition) -> None:
        with self._lock:
            if provider.id in self._providers:
                raise ValueError(f"Provider already exists: {provider.id}")
            self._providers[provider.id] = provider

    def upsert(self, provider: ProviderDefinition) -> None:
        with self._lock:
            self._providers[provider.id] = provider

    def get(self, provider_id: str) -> ProviderDefinition | None:
        with self._lock:
            return self._providers.get(provider_id)

    def remove(self, provider_id: str) -> bool:
        with self._lock:
            return self._providers.pop(provider_id, None) is not None

    def list(self, *, include_disabled: bool = True) -> tuple[ProviderDefinition, ...]:
        with self._lock:
            providers = tuple(self._providers.values())
        if include_disabled:
            return providers
        return tuple(provider for provider in providers if provider.enabled)

    def clear(self) -> None:
        with self._lock:
            self._providers.clear()
