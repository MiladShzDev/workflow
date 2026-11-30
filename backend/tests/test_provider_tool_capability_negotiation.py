from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from agent.computer_use.provider_tool_adapter import ProviderToolAdapterError
from agent.computer_use.provider_tool_capabilities import (
    TrustedProviderToolCapabilityProfile,
)
from agent.computer_use.provider_tool_capability_negotiation import (
    ProviderToolCapabilityNegotiationError,
    ProviderToolCapabilityNegotiationService,
    ProviderToolDiscoveryAdapterRegistry,
)
from agent.computer_use.provider_tool_registry import ProviderToolSchemaRegistry


class _SessionStore:
    def __init__(self, session):
        self.session = dict(session)

    def get(self, session_id):
        if self.session.get("session_id") != session_id:
            return None
        return dict(self.session)


class _ProfileResolver:
    def __init__(self, profile):
        self.profile = profile

    def resolve(self, session):
        self.profile.assert_destination(
            provider_id=session["provider_id"],
            model_id=session["model_id"],
            provider_fingerprint=session["provider_fingerprint"],
        )
        return self.profile


class _DiscoveryAdapter:
    adapter_id = "openai_chat_completions_v1"

    def __init__(self, store=None, *, mutate_revision=False, declaration=None):
        self.store = store
        self.mutate_revision = mutate_revision
        self.declaration = declaration or {"schema_version": "1.0", "tools": []}

    async def discover_tool_capabilities(self, *, model_id):
        if model_id != "model-v1":
            raise AssertionError("unexpected model")
        if self.mutate_revision:
            self.store.session["revision"] += 1
        return self.declaration


def _session():
    return {
        "session_id": "a" * 32,
        "revision": 4,
        "provider_id": "provider_api",
        "model_id": "model-v1",
        "provider_fingerprint": "b" * 64,
        "status": "active",
        "cancellation_state": "not_cancelled",
        "deadline_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
    }


def _profile():
    return TrustedProviderToolCapabilityProfile.from_trusted(
        provider_id="provider_api",
        model_id="model-v1",
        provider_fingerprint="b" * 64,
        adapter_id="openai_chat_completions_v1",
        tool_schema_versions={},
    )


class ProviderToolCapabilityNegotiationServiceTests(unittest.IsolatedAsyncioTestCase):
    def _service(self, store, adapter):
        return ProviderToolCapabilityNegotiationService(
            session_store=store,
            profile_resolver=_ProfileResolver(_profile()),
            adapter_registry=ProviderToolDiscoveryAdapterRegistry((adapter,)),
            tool_registry=ProviderToolSchemaRegistry(),
        )

    async def test_returns_lease_bound_to_current_session_revision(self):
        store = _SessionStore(_session())
        lease = await self._service(store, _DiscoveryAdapter()).negotiate("a" * 32)

        self.assertEqual(lease.session_id, "a" * 32)
        self.assertEqual(lease.session_revision, 4)
        self.assertEqual(lease.negotiated.advertised_tool_names, ())

    async def test_rejects_session_revision_changed_during_async_discovery(self):
        store = _SessionStore(_session())
        service = self._service(
            store,
            _DiscoveryAdapter(store, mutate_revision=True),
        )

        with self.assertRaises(ProviderToolCapabilityNegotiationError):
            await service.negotiate("a" * 32)

    async def test_missing_discovery_adapter_fails_closed(self):
        store = _SessionStore(_session())
        service = ProviderToolCapabilityNegotiationService(
            session_store=store,
            profile_resolver=_ProfileResolver(_profile()),
            adapter_registry=ProviderToolDiscoveryAdapterRegistry(),
            tool_registry=ProviderToolSchemaRegistry(),
        )

        with self.assertRaises(ProviderToolCapabilityNegotiationError):
            await service.negotiate("a" * 32)

    async def test_invalid_provider_declaration_fails_closed(self):
        store = _SessionStore(_session())
        adapter = _DiscoveryAdapter(declaration={"schema_version": "9.0", "tools": []})

        with self.assertRaises(ProviderToolCapabilityNegotiationError):
            await self._service(store, adapter).negotiate("a" * 32)

    async def test_invalid_session_id_is_rejected_before_store_access(self):
        store = _SessionStore(_session())

        with self.assertRaises(ProviderToolCapabilityNegotiationError):
            await self._service(store, _DiscoveryAdapter()).negotiate("../" + "a" * 29)


if __name__ == "__main__":
    unittest.main()
