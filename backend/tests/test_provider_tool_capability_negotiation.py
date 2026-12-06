from __future__ import annotations

import unittest
from types import SimpleNamespace
from datetime import datetime, timedelta, timezone

from agent.computer_use.provider_tool_capabilities import (
    TrustedProviderToolCapabilityProfile,
)
from agent.computer_use.provider_tool_capability_negotiation import (
    ProviderToolCapabilityNegotiationError,
    ProviderToolCapabilityNegotiationService,
    ProviderToolDiscoveryAdapterRegistry,
)
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.provider_tool_discovery_adapters import (
    OllamaChatToolDiscoveryAdapter,
    OpenAIChatCompletionsToolDiscoveryAdapter,
)


class _SessionStore:
    def __init__(self, session):
        self.session = dict(session)

    def get(self, session_id):
        if self.session.get("session_id") != session_id:
            return None
        return dict(self.session)


class _RequestStateManager:
    def __init__(self, request_state):
        self.request_state = dict(request_state)

    def run_computer_use_session_transition(
        self, request_id, *, session_binding, transition,
    ):
        state = self.request_state
        if (
            state.get("request_id") != request_id
            or state.get("status") not in {"running", "awaiting_computer_use"}
            or state.get("computer_use_enabled") is not True
        ):
            raise RuntimeError("request is not eligible")
        expected = {
            "request_id": state.get("request_id"),
            "conversation_id": state.get("conversation_id"),
            "provider_id": state.get("computer_use_provider_id"),
            "model_id": state.get("computer_use_model_id"),
            "provider_fingerprint": state.get("computer_use_provider_fingerprint"),
        }
        if expected != session_binding:
            raise RuntimeError("request binding mismatch")
        return transition(dict(state))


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

    def __init__(
        self, store=None, *, mutate_revision=False, request_state_manager=None,
        cancel_request=False, declaration=None,
    ):
        self.store = store
        self.mutate_revision = mutate_revision
        self.request_state_manager = request_state_manager
        self.cancel_request = cancel_request
        self.declaration = declaration or {"schema_version": "1.0", "tools": []}

    async def discover_tool_capabilities(self, *, provider_id, model_id):
        if provider_id != "provider_api":
            raise AssertionError("unexpected provider")
        if model_id != "model-v1":
            raise AssertionError("unexpected model")
        if self.mutate_revision:
            self.store.session["revision"] += 1
        if self.cancel_request:
            self.request_state_manager.request_state["status"] = "cancelled"
        return self.declaration


def _session():
    return {
        "session_id": "a" * 32,
        "request_id": "request-1",
        "conversation_id": "conversation-1",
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
    def _request_state(self):
        return _RequestStateManager({
            "request_id": "request-1",
            "conversation_id": "conversation-1",
            "computer_use_provider_id": "provider_api",
            "computer_use_model_id": "model-v1",
            "computer_use_provider_fingerprint": "b" * 64,
            "computer_use_enabled": True,
            "status": "running",
        })

    def _service(self, store, adapter, request_state_manager=None):
        return ProviderToolCapabilityNegotiationService(
            session_store=store,
            profile_resolver=_ProfileResolver(_profile()),
            adapter_registry=ProviderToolDiscoveryAdapterRegistry((adapter,)),
            tool_registry=ProviderToolSchemaRegistry(),
            request_state_manager=request_state_manager or self._request_state(),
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
            request_state_manager=self._request_state(),
        )

        with self.assertRaises(ProviderToolCapabilityNegotiationError):
            await service.negotiate("a" * 32)


    async def test_rejects_request_cancelled_during_async_discovery(self):
        store = _SessionStore(_session())
        request_state = self._request_state()
        adapter = _DiscoveryAdapter(
            store,
            request_state_manager=request_state,
            cancel_request=True,
        )

        with self.assertRaises(ProviderToolCapabilityNegotiationError):
            await self._service(store, adapter, request_state).negotiate("a" * 32)

    async def test_invalid_provider_declaration_fails_closed(self):
        store = _SessionStore(_session())
        adapter = _DiscoveryAdapter(declaration={"schema_version": "9.0", "tools": []})

        with self.assertRaises(ProviderToolCapabilityNegotiationError):
            await self._service(store, adapter).negotiate("a" * 32)

    async def test_invalid_session_id_is_rejected_before_store_access(self):
        store = _SessionStore(_session())

        with self.assertRaises(ProviderToolCapabilityNegotiationError):
            await self._service(store, _DiscoveryAdapter()).negotiate("../" + "a" * 29)



class ProviderToolDiscoveryAdapterTests(unittest.IsolatedAsyncioTestCase):
    def _registry(self, *, model_id="model-v1", adapter_id="openai_chat_completions_v1", declarations=None):
        configuration = {
            "model_id": model_id,
            "computer_use_tool_adapter": adapter_id,
        }
        if declarations is not None:
            configuration["computer_use_tool_capabilities"] = declarations
        definition = SimpleNamespace(
            id="provider_api",
            enabled=True,
            provider_type="api",
            configuration={
                "protocol": "openai_chat_completions",
                **configuration,
            },
        )
        return SimpleNamespace(get=lambda provider_id: definition if provider_id == "provider_api" else None)

    async def test_openai_adapter_reads_only_exact_model_declaration(self):
        declaration = {"schema_version": "1.0", "tools": []}
        adapter = OpenAIChatCompletionsToolDiscoveryAdapter(
            provider_registry=self._registry(declarations={"model-v1": declaration})
        )

        result = await adapter.discover_tool_capabilities(
            provider_id="provider_api", model_id="model-v1"
        )

        self.assertEqual(result, declaration)
        self.assertIsNot(result, declaration)

    async def test_missing_exact_model_declaration_uses_backend_registry_ceiling(self):
        registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="observe_application",
                description="Observe one application",
                input_schema={
                    "type": "object",
                    "properties": {"application_id": {"type": "string"}},
                    "required": ["application_id"],
                    "additionalProperties": False,
                },
            ),
            ProviderToolDefinition.from_trusted(
                name="propose_operation",
                description="Propose one operation",
                input_schema={
                    "type": "object",
                    "properties": {"operation": {"type": "string"}},
                    "required": ["operation"],
                    "additionalProperties": False,
                },
            ),
        ))
        adapter = OpenAIChatCompletionsToolDiscoveryAdapter(
            provider_registry=self._registry(
                declarations={"other-model": {"schema_version": "1.0", "tools": []}}
            ),
            tool_registry=registry,
        )

        result = await adapter.discover_tool_capabilities(
            provider_id="provider_api", model_id="model-v1"
        )

        self.assertEqual(
            result,
            {
                "schema_version": "1.0",
                "tools": [
                    {"name": "observe_application", "schema_version": "1.0"},
                    {"name": "propose_operation", "schema_version": "1.0"},
                ],
            },
        )

    async def test_openai_structured_adapter_discovers_tools_for_local_gguf(self):
        definition = SimpleNamespace(
            id="local-gguf",
            enabled=True,
            provider_type="local",
            endpoint="http://127.0.0.1:8765/api/v1/native-inference/gguf/generate",
            configuration={
                "protocol": "llama_cpp_chat_completions",
                "model_kind": "gguf",
                "model_id": "gemma-main.gguf",
                "model_path": "/models/gemma-main.gguf",
                "computer_use_tool_body": {
                    "model_path": "/models/gemma-main.gguf",
                },
                "body": {"model_path": "/models/gemma-main.gguf"},
                "computer_use_tool_adapter": "openai_chat_completions_v1",
                "computer_use_tool_mode": "structured_output",
            },
        )
        provider_registry = SimpleNamespace(
            get=lambda provider_id: definition if provider_id == "local-gguf" else None
        )
        tool_registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="observe_application",
                description="Observe one application",
                input_schema={
                    "type": "object",
                    "properties": {"application_id": {"type": "string"}},
                    "required": ["application_id"],
                    "additionalProperties": False,
                },
            ),
        ))
        adapter = OpenAIChatCompletionsToolDiscoveryAdapter(
            provider_registry=provider_registry,
            tool_registry=tool_registry,
        )

        result = await adapter.discover_tool_capabilities(
            provider_id="local-gguf", model_id="gemma-main.gguf"
        )

        self.assertEqual(
            result,
            {
                "schema_version": "1.0",
                "tools": [{"name": "observe_application", "schema_version": "1.0"}],
            },
        )

    async def test_ollama_adapter_rejects_provider_adapter_mismatch(self):
        adapter = OllamaChatToolDiscoveryAdapter(
            provider_registry=self._registry(adapter_id="openai_chat_completions_v1")
        )

        with self.assertRaises(ValueError):
            await adapter.discover_tool_capabilities(
                provider_id="provider_api", model_id="model-v1"
            )

    async def test_provider_model_mismatch_fails_closed(self):
        adapter = OpenAIChatCompletionsToolDiscoveryAdapter(
            provider_registry=self._registry(model_id="other-model")
        )

        with self.assertRaises(ValueError):
            await adapter.discover_tool_capabilities(
                provider_id="provider_api", model_id="model-v1"
            )

    async def test_wildcard_is_not_used_as_model_fallback(self):
        adapter = OpenAIChatCompletionsToolDiscoveryAdapter(
            provider_registry=self._registry(declarations={"*": {"schema_version": "1.0", "tools": [{"name": "x", "schema_version": "1.0"}]}}),
            tool_registry=ProviderToolSchemaRegistry(),
        )

        result = await adapter.discover_tool_capabilities(
            provider_id="provider_api", model_id="model-v1"
        )

        self.assertEqual(result, {"schema_version": "1.0", "tools": []})


if __name__ == "__main__":
    unittest.main()
