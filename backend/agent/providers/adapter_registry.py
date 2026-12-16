from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
from typing import Any

from agent.providers.core.runtime_adapter import ProviderRuntimeAdapter
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition


@dataclass(frozen=True, slots=True)
class ProviderAdapterBinding:
    """One validated definition/adapter/profile identity binding."""

    definition: ProviderDefinition
    adapter: ProviderRuntimeAdapter
    profile: CapabilityProfile


class ProviderAdapterRegistry:
    """Single registry for adapter/profile bindings.

    ProviderRegistry remains the source of persisted user definitions.
    ProviderManager remains the runtime provider store. This registry only
    validates and exposes the adapter/profile contract at their boundary.
    """

    def __init__(self) -> None:
        self._bindings: dict[str, ProviderAdapterBinding] = {}
        self._lock = RLock()

    def register(
        self,
        definition: ProviderDefinition,
        adapter: ProviderRuntimeAdapter,
        profile: CapabilityProfile,
    ) -> None:
        self._validate(definition, adapter, profile)
        with self._lock:
            if definition.id in self._bindings:
                raise ValueError(f"Provider adapter already exists: {definition.id}")
            self._bindings[definition.id] = ProviderAdapterBinding(
                definition=definition,
                adapter=adapter,
                profile=profile,
            )

    def replace(
        self,
        definition: ProviderDefinition,
        adapter: ProviderRuntimeAdapter,
        profile: CapabilityProfile,
    ) -> None:
        self._validate(definition, adapter, profile)
        with self._lock:
            self._bindings[definition.id] = ProviderAdapterBinding(
                definition=definition,
                adapter=adapter,
                profile=profile,
            )

    def get(self, provider_id: str) -> ProviderAdapterBinding | None:
        with self._lock:
            return self._bindings.get(provider_id)

    def require(self, provider_id: str) -> ProviderAdapterBinding:
        binding = self.get(provider_id)
        if binding is None:
            raise LookupError(f"Provider runtime adapter is not registered: {provider_id}")
        if not binding.definition.enabled:
            raise LookupError(f"Provider is disabled: {provider_id}")
        if not binding.adapter.ready():
            raise LookupError(f"Provider runtime adapter is not ready: {provider_id}")
        return binding

    def list(self) -> tuple[ProviderAdapterBinding, ...]:
        with self._lock:
            return tuple(self._bindings.values())

    @staticmethod
    def _validate(
        definition: ProviderDefinition,
        adapter: ProviderRuntimeAdapter,
        profile: CapabilityProfile,
    ) -> None:
        if not isinstance(definition, ProviderDefinition):
            raise TypeError("definition must be a ProviderDefinition")
        if not isinstance(profile, CapabilityProfile):
            raise TypeError("profile must be a CapabilityProfile")
        if not isinstance(adapter, ProviderRuntimeAdapter):
            raise TypeError("adapter must implement ProviderRuntimeAdapter")
        if not definition.enabled:
            raise ValueError("disabled providers cannot be registered as runtime adapters")
        if adapter.provider_id != definition.id:
            raise ValueError("adapter provider_id must match provider definition id")
        if profile.provider_id != definition.id:
            raise ValueError("capability profile provider_id must match provider definition id")
        adapter_capabilities = tuple(sorted(set(adapter.capabilities())))
        profile_capabilities = tuple(sorted(set(profile.capabilities)))
        if adapter_capabilities != profile_capabilities:
            raise ValueError("adapter capabilities must match capability profile")
