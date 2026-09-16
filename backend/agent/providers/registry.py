from __future__ import annotations

from threading import RLock

from agent.providers.models import ProviderDefinition
from agent.providers.persistence import ProviderStore


class ProviderRegistry:
    """Thread-safe registry for user-managed provider definitions."""

    def __init__(self, store: ProviderStore | None = None) -> None:
        self._providers: dict[str, ProviderDefinition] = {}
        self._lock = RLock()
        self._store = store

    def load(self) -> tuple[ProviderDefinition, ...]:
        if self._store is None:
            return self.list()
        providers = self._store.load()
        with self._lock:
            self._providers = {provider.id: provider for provider in providers}
        return providers

    def _persist(self) -> None:
        if self._store is not None:
            self._store.save(self.list())

    def add(self, provider: ProviderDefinition) -> None:
        with self._lock:
            if provider.id in self._providers:
                raise ValueError(f"Provider already exists: {provider.id}")
            self._providers[provider.id] = provider
        self._persist()

    def upsert(self, provider: ProviderDefinition) -> None:
        with self._lock:
            self._providers[provider.id] = provider
        self._persist()

    def get(self, provider_id: str) -> ProviderDefinition | None:
        with self._lock:
            return self._providers.get(provider_id)

    def remove(self, provider_id: str) -> bool:
        with self._lock:
            removed = self._providers.pop(provider_id, None) is not None
        if removed:
            self._persist()
        return removed

    def reorder(self, provider_ids: tuple[str, ...]) -> None:
        with self._lock:
            current = tuple(self._providers)
            if set(provider_ids) != set(current) or len(provider_ids) != len(current):
                raise ValueError("Reorder must contain every configured provider exactly once")
            self._providers = {provider_id: self._providers[provider_id] for provider_id in provider_ids}
        self._persist()

    def list(self, *, include_disabled: bool = True) -> tuple[ProviderDefinition, ...]:
        with self._lock:
            providers = tuple(self._providers.values())
        if include_disabled:
            return providers
        return tuple(provider for provider in providers if provider.enabled)

    def clear(self) -> None:
        with self._lock:
            self._providers.clear()
        self._persist()
