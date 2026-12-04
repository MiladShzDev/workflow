from __future__ import annotations

from datetime import datetime, timedelta, timezone
import unittest

from agent.computer_use.provider_tool_adapter import (
    ProviderToolAdapterError,
    ProviderToolAdapterHandshake,
)
from agent.computer_use.provider_tool_capabilities import (
    TrustedProviderToolCapabilityProfile,
)
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)


class FakeProviderToolAdapter:
    adapter_id = "api_tool_adapter"

    def __init__(self, declaration=None, error=None):
        self.declaration = (
            {
                "schema_version": "1.0",
                "tools": [{"name": "observe_application", "schema_version": "1.0"}],
            }
            if declaration is None else declaration
        )
        self.error = error
        self.requested_models = []
        self.requested_providers = []

    async def discover_tool_capabilities(self, *, provider_id, model_id):
        self.requested_providers.append(provider_id)
        self.requested_models.append(model_id)
        if self.error is not None:
            raise self.error
        return self.declaration


class ProviderToolAdapterHandshakeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        self.session = {
            "session_id": "a" * 32,
            "revision": 4,
            "provider_id": "provider_api",
            "model_id": "model-v1",
            "provider_fingerprint": "b" * 64,
            "status": "active",
            "cancellation_state": "not_cancelled",
            "deadline_at": (self.now + timedelta(minutes=5)).isoformat(),
        }
        self.registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="observe_application",
                description="Observe one bounded application",
                input_schema={
                    "type": "object",
                    "properties": {"application_id": {"type": "string", "minLength": 1, "maxLength": 128}},
                    "required": ["application_id"],
                    "additionalProperties": False,
                },
            ),
        ))
        self.profile = TrustedProviderToolCapabilityProfile.from_trusted(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="b" * 64,
            adapter_id="api_tool_adapter",
            tool_schema_versions={"observe_application": "1.0"},
        )

    async def negotiate(self, adapter=None, *, session=None, profile=None):
        return await ProviderToolAdapterHandshake.negotiate(
            session=self.session if session is None else session,
            adapter=FakeProviderToolAdapter() if adapter is None else adapter,
            profile=self.profile if profile is None else profile,
            registry=self.registry,
            now=self.now,
        )

    async def test_handshake_returns_capabilities_bound_to_exact_session_revision(self):
        adapter = FakeProviderToolAdapter()
        result = await self.negotiate(adapter)
        self.assertEqual(result.session_id, self.session["session_id"])
        self.assertEqual(result.session_revision, 4)
        self.assertEqual(result.negotiated.advertised_tool_names, ("observe_application",))
        self.assertEqual(adapter.requested_models, ["model-v1"])
        self.assertEqual(adapter.requested_providers, ["provider_api"])
        result.assert_current_session(self.session, now=self.now)

    async def test_explicit_structured_output_mode_is_carried_into_session_lease(self):
        profile = TrustedProviderToolCapabilityProfile.from_trusted(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="b" * 64,
            adapter_id="openai_chat_completions_v1",
            tool_schema_versions={"observe_application": "1.0"},
            tool_call_mode="structured_output",
        )
        adapter = FakeProviderToolAdapter()
        adapter.adapter_id = "openai_chat_completions_v1"
        result = await self.negotiate(adapter, profile=profile)
        self.assertEqual(result.tool_call_mode, "structured_output")
        self.assertEqual(result.adapter_id, "openai_chat_completions_v1")

    async def test_stale_revision_or_destination_cannot_reuse_negotiation(self):
        result = await self.negotiate()
        for field, value in (
            ("revision", 5),
            ("provider_id", "provider_other"),
            ("model_id", "model-other"),
            ("provider_fingerprint", "c" * 64),
        ):
            changed = dict(self.session)
            changed[field] = value
            with self.subTest(field=field), self.assertRaises(ProviderToolAdapterError):
                result.assert_current_session(changed, now=self.now)

    async def test_wrong_adapter_or_trusted_destination_fails_before_provider_call(self):
        adapter = FakeProviderToolAdapter()
        adapter.adapter_id = "other_adapter"
        with self.assertRaises(ProviderToolAdapterError):
            await self.negotiate(adapter)
        self.assertEqual(adapter.requested_models, [])

        wrong_profile = TrustedProviderToolCapabilityProfile.from_trusted(
            provider_id="provider_other", model_id="model-v1",
            provider_fingerprint="b" * 64, adapter_id="api_tool_adapter",
            tool_schema_versions={"observe_application": "1.0"},
        )
        with self.assertRaises(ProviderToolAdapterError):
            await self.negotiate(profile=wrong_profile)

    async def test_terminal_cancelled_and_expired_sessions_are_rejected(self):
        invalid_sessions = []
        for field, value in (
            ("status", "completed"),
            ("cancellation_state", "cancel_requested"),
            ("deadline_at", (self.now - timedelta(seconds=1)).isoformat()),
        ):
            changed = dict(self.session)
            changed[field] = value
            invalid_sessions.append((field, changed))
        for field, session in invalid_sessions:
            adapter = FakeProviderToolAdapter()
            with self.subTest(field=field), self.assertRaises(ProviderToolAdapterError):
                await self.negotiate(adapter, session=session)
            self.assertEqual(adapter.requested_models, [])

    async def test_malformed_provider_claim_fails_closed(self):
        for declaration in (
            {},
            {"schema_version": "1.0", "provider_id": "attacker", "tools": []},
            {"schema_version": "1.0", "tools": "observe_application"},
        ):
            adapter = FakeProviderToolAdapter(declaration=declaration)
            with self.subTest(declaration=declaration), self.assertRaises(ProviderToolAdapterError):
                await self.negotiate(adapter)

    async def test_adapter_failure_is_typed_and_does_not_fallback(self):
        adapter = FakeProviderToolAdapter(error=RuntimeError("provider unavailable"))
        with self.assertRaises(ProviderToolAdapterError):
            await self.negotiate(adapter)
        self.assertEqual(adapter.requested_models, ["model-v1"])

    async def test_empty_registry_or_incompatible_claim_never_advertises_tool(self):
        adapter = FakeProviderToolAdapter(declaration={
            "schema_version": "1.0",
            "tools": [{"name": "observe_application", "schema_version": "2.0"}],
        })
        result = await self.negotiate(adapter)
        self.assertEqual(result.negotiated.advertised_tool_names, ())
        self.assertEqual(
            result.negotiated.incompatible_schema_versions,
            (("observe_application", "2.0", "1.0"),),
        )

    async def test_adapter_interface_exposes_no_tool_execution_method(self):
        self.assertFalse(hasattr(FakeProviderToolAdapter(), "invoke_tool"))
        self.assertFalse(hasattr(FakeProviderToolAdapter(), "execute_tool"))


if __name__ == "__main__":
    unittest.main()
