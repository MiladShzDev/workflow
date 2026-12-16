"""Compose trusted Provider capability discovery for ADR-080 CU-B.

The service binds the existing handshake to the durable Session Store and
re-reads the Session after the asynchronous Provider discovery call. A result
is returned only while the exact Session revision and destination remain live.
It does not persist execution authority or dispatch Tools.
"""
from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from agent.computer_use.provider_tool_adapter import (
    ProviderToolAdapter,
    ProviderToolAdapterError,
    ProviderToolAdapterHandshake,
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_adapter_bindings import (
    ProviderToolAdapterRegistry,
)
from agent.computer_use.provider_tool_capabilities import (
    ProviderToolCapabilityError,
    TrustedProviderToolCapabilityProfile,
)
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry


class ProviderToolCapabilityNegotiationError(RuntimeError):
    """Trusted capability discovery cannot complete for the exact Session."""


class ProviderToolDiscoveryAdapterRegistry:
    """Immutable allowlist of discovery adapters paired with reviewed transports."""

    def __init__(
        self,
        adapters: tuple[ProviderToolAdapter, ...] = (),
        *,
        transport_registry: ProviderToolAdapterRegistry | None = None,
    ) -> None:
        if not isinstance(adapters, tuple):
            raise TypeError("adapters must be an immutable tuple")
        transports = transport_registry or ProviderToolAdapterRegistry()
        if not isinstance(transports, ProviderToolAdapterRegistry):
            raise TypeError("transport_registry must be a ProviderToolAdapterRegistry")
        resolved: dict[str, ProviderToolAdapter] = {}
        for adapter in adapters:
            adapter_id = getattr(adapter, "adapter_id", None)
            discover = getattr(adapter, "discover_tool_capabilities", None)
            if (
                not isinstance(adapter_id, str)
                or adapter_id not in transports.adapter_ids
                or not callable(discover)
            ):
                raise ProviderToolCapabilityNegotiationError(
                    "Discovery adapter must match a reviewed Provider transport pair"
                )
            if adapter_id in resolved:
                raise ProviderToolCapabilityNegotiationError(
                    "Discovery adapter IDs must be unique"
                )
            resolved[adapter_id] = adapter
        self._adapters: Mapping[str, ProviderToolAdapter] = MappingProxyType(resolved)

    @property
    def adapter_ids(self) -> tuple[str, ...]:
        """Return the deterministic, sorted discovery adapter IDs."""
        return tuple(sorted(self._adapters))

    def resolve(self, adapter_id: str) -> ProviderToolAdapter:
        """Resolve one explicitly registered discovery adapter."""
        if not isinstance(adapter_id, str) or not adapter_id:
            raise ProviderToolCapabilityNegotiationError(
                "Discovery adapter ID must be non-empty"
            )
        try:
            return self._adapters[adapter_id]
        except KeyError as exc:
            raise ProviderToolCapabilityNegotiationError(
                "No discovery adapter is registered for the trusted transport"
            ) from exc


class ProviderToolCapabilityNegotiationService:
    """Resolve, negotiate and revalidate a capability lease for one Session."""

    def __init__(
        self,
        *,
        session_store: Any,
        profile_resolver: Any,
        adapter_registry: ProviderToolDiscoveryAdapterRegistry,
        tool_registry: ProviderToolSchemaRegistry,
        request_state_manager: Any,
    ) -> None:
        if not callable(getattr(session_store, "get", None)):
            raise TypeError("session_store must expose get(session_id)")
        if not callable(getattr(profile_resolver, "resolve", None)):
            raise TypeError("profile_resolver must expose resolve(session)")
        if not isinstance(adapter_registry, ProviderToolDiscoveryAdapterRegistry):
            raise TypeError(
                "adapter_registry must be a ProviderToolDiscoveryAdapterRegistry"
            )
        if not isinstance(tool_registry, ProviderToolSchemaRegistry):
            raise TypeError("tool_registry must be a ProviderToolSchemaRegistry")
        if not callable(
            getattr(request_state_manager, "run_computer_use_session_transition", None)
        ):
            raise TypeError(
                "request_state_manager must expose the Computer Use Request fence"
            )
        self._request_state_manager = request_state_manager
        self._session_store = session_store
        self._profile_resolver = profile_resolver
        self._adapter_registry = adapter_registry
        self._tool_registry = tool_registry

    async def negotiate(
        self,
        session_id: str,
    ) -> SessionBoundProviderToolCapabilities:
        """Perform one discovery handshake and reject stale async completions."""
        if (
            not isinstance(session_id, str)
            or len(session_id) != 32
            or any(char not in "0123456789abcdef" for char in session_id)
        ):
            raise ProviderToolCapabilityNegotiationError("Session ID is invalid")
        try:
            session = self._session_store.get(session_id)
            if not isinstance(session, dict) or session.get("session_id") != session_id:
                raise ProviderToolCapabilityNegotiationError(
                    "Computer Use Session is unavailable"
                )
            binding = self._request_binding(session)
            self._run_request_fence(
                request_id=session["request_id"],
                binding=binding,
                session_id=session_id,
                expected_revision=session.get("revision"),
            )
            profile = self._profile_resolver.resolve(session)
            if not isinstance(profile, TrustedProviderToolCapabilityProfile):
                raise ProviderToolCapabilityNegotiationError(
                    "Trusted capability profile resolver returned an invalid profile"
                )
            adapter = self._adapter_registry.resolve(profile.adapter_id)
            lease = await ProviderToolAdapterHandshake.negotiate(
                session=session,
                adapter=adapter,
                profile=profile,
                registry=self._tool_registry,
            )
            # The handshake may await a remote Provider. Never trust its original
            # Session snapshot after the await; verify the durable current revision.
            def confirm_current(
                _request_state: dict[str, Any],
            ) -> SessionBoundProviderToolCapabilities:
                current = self._session_store.get(session_id)
                if not isinstance(current, dict) or current.get("session_id") != session_id:
                    raise ProviderToolCapabilityNegotiationError(
                        "Computer Use Session disappeared during capability discovery"
                    )
                lease.assert_current_session(current)
                if self._request_binding(current) != binding:
                    raise ProviderToolCapabilityNegotiationError(
                        "Computer Use Request/Session identity changed during discovery"
                    )
                return lease

            return self._request_state_manager.run_computer_use_session_transition(
                session["request_id"],
                session_binding=binding,
                transition=confirm_current,
            )
        except ProviderToolCapabilityNegotiationError:
            raise
        except (
            ProviderToolAdapterError,
            ProviderToolCapabilityError,
            TypeError,
            ValueError,
            RuntimeError,
            OSError,
        ) as exc:
            raise ProviderToolCapabilityNegotiationError(
                "Provider capability discovery failed closed"
            ) from exc

    @staticmethod
    def _request_binding(session: dict[str, Any]) -> dict[str, str]:
        fields = {
            "request_id": session.get("request_id"),
            "conversation_id": session.get("conversation_id"),
            "provider_id": session.get("provider_id"),
            "model_id": session.get("model_id"),
            "provider_fingerprint": session.get("provider_fingerprint"),
        }
        if any(
            not isinstance(value, str) or not value.strip()
            for value in fields.values()
        ):
            raise ProviderToolCapabilityNegotiationError(
                "Computer Use Request/Session identity binding is incomplete"
            )
        return fields

    def _run_request_fence(
        self,
        *,
        request_id: str,
        binding: dict[str, str],
        session_id: str,
        expected_revision: Any,
    ) -> None:
        def confirm(_request_state: dict[str, Any]) -> None:
            current = self._session_store.get(session_id)
            if (
                not isinstance(current, dict)
                or current.get("session_id") != session_id
                or current.get("revision") != expected_revision
                or self._request_binding(current) != binding
            ):
                raise ProviderToolCapabilityNegotiationError(
                    "Computer Use Session changed before capability discovery"
                )

        self._request_state_manager.run_computer_use_session_transition(
            request_id,
            session_binding=binding,
            transition=confirm,
        )
