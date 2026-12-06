from __future__ import annotations

import unittest

from agent.computer_use.provider_tool_adapter_bindings import (
    ProviderToolAdapterRegistry,
)
from agent.computer_use.provider_tool_capability_profile_resolver import (
    ProviderToolCapabilityProfileResolver,
    ProviderToolCapabilityProfileResolverError,
)
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.session_domain import build_provider_fingerprint
from agent.providers.http import DynamicHTTPProvider
from agent.providers.models import ProviderDefinition, ProviderType


class _ProviderRegistry:
    def __init__(self, definition):
        self.definition = definition

    def get(self, provider_id):
        if self.definition.id != provider_id:
            return None
        return self.definition


class _ProviderManager:
    def __init__(self, definition, *, dynamic=True, runtime_definition=None):
        self.dynamic = dynamic
        self.runtime = DynamicHTTPProvider(
            definition if runtime_definition is None else runtime_definition
        )

    def is_dynamic(self, provider_id):
        return self.dynamic

    def get(self, provider_id):
        return self.runtime if self.dynamic else None


def _tool_registry():
    return ProviderToolSchemaRegistry((
        ProviderToolDefinition.from_trusted(
            name="observe_application",
            description="Observe one bounded application target",
            input_schema={
                "type": "object",
                "properties": {"application_id": {"type": "string", "minLength": 1, "maxLength": 128}},
                "required": ["application_id"],
                "additionalProperties": False,
            },
        ),
    ))


def _provider(
    *,
    enabled=True,
    configuration=None,
    provider_type=ProviderType.API,
    capabilities=("text-generation",),
    endpoint="https://provider.example.test/v1/chat/completions",
):
    return ProviderDefinition(
        id="provider_api",
        display_name="Configured API Provider",
        provider_type=provider_type,
        endpoint=endpoint,
        capabilities=capabilities,
        enabled=enabled,
        configuration=configuration or {
            "protocol": "openai_chat_completions",
            "model_id": "model-v1",
            "computer_use_tool_adapter": "openai_chat_completions_v1",
        },
    )


class ProviderToolCapabilityProfileResolverTests(unittest.TestCase):
    def setUp(self):
        self.provider = _provider()
        self.session = {
            "session_id": "a" * 32,
            "provider_id": self.provider.id,
            "model_id": "model-v1",
            "provider_fingerprint": build_provider_fingerprint(self.provider, "model-v1"),
            "status": "active",
            "cancellation_state": "not_cancelled",
        }
        self.tool_registry = _tool_registry()
        self.adapter_registry = ProviderToolAdapterRegistry()

    def _resolver(self, provider=None, *, dynamic=True, runtime_definition=None, registry=None):
        definition = self.provider if provider is None else provider
        return ProviderToolCapabilityProfileResolver(
            provider_registry=_ProviderRegistry(definition),
            provider_manager=_ProviderManager(
                definition,
                dynamic=dynamic,
                runtime_definition=runtime_definition,
            ),
            tool_registry=self.tool_registry if registry is None else registry,
            adapter_registry=self.adapter_registry,
        )

    def test_resolves_profile_from_exact_provider_and_closed_backend_registry(self):
        profile = self._resolver().resolve(self.session)

        self.assertEqual(profile.provider_id, self.provider.id)
        self.assertEqual(profile.model_id, "model-v1")
        self.assertEqual(profile.provider_fingerprint, self.session["provider_fingerprint"])
        self.assertEqual(profile.adapter_id, "openai_chat_completions_v1")
        self.assertEqual(
            profile.tool_schema_versions,
            (("observe_application", "1.0"),),
        )

    def test_structured_output_requires_explicit_openai_mode_configuration(self):
        configured = _provider(configuration={
            "protocol": "openai_chat_completions",
            "model_id": "model-v1",
            "computer_use_tool_adapter": "openai_chat_completions_v1",
            "computer_use_tool_mode": "structured_output",
        })
        profile = self._resolver(configured).resolve({
            **self.session,
            "provider_fingerprint": build_provider_fingerprint(configured, "model-v1"),
        })
        self.assertEqual(profile.tool_call_mode, "structured_output")

        unsupported = _provider(
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:11434/api/chat",
            configuration={
                "protocol": "ollama_chat_v1",
                "model_kind": "ollama",
                "model_id": "model-v1",
                "computer_use_tool_mode": "structured_output",
            },
        )
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(unsupported).resolve({
                **self.session,
                "provider_fingerprint": build_provider_fingerprint(unsupported, "model-v1"),
            })

        invalid = _provider(configuration={
            "protocol": "openai_chat_completions",
            "model_id": "model-v1",
            "computer_use_tool_mode": "implicit_fallback",
        })
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(invalid).resolve({
                **self.session,
                "provider_fingerprint": build_provider_fingerprint(invalid, "model-v1"),
            })

    def test_local_provider_requires_the_local_ollama_tool_adapter(self):
        local = _provider(
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:11434",
            configuration={
                "protocol": "ollama_chat_v1",
                "model_id": "model-v1",
                "computer_use_tool_adapter": "ollama_chat_v1",
            },
        )
        profile = self._resolver(local).resolve({
            **self.session,
            "provider_id": local.id,
            "provider_fingerprint": build_provider_fingerprint(local, "model-v1"),
        })
        self.assertEqual(profile.adapter_id, "ollama_chat_v1")

        mismatched = _provider(
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:11434",
            configuration={
                "protocol": "openai_chat_completions",
                "model_id": "model-v1",
                "computer_use_tool_adapter": "openai_chat_completions_v1",
            },
        )
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(mismatched).resolve({
                **self.session,
                "provider_id": mismatched.id,
                "provider_fingerprint": build_provider_fingerprint(mismatched, "model-v1"),
            })

    def test_local_gguf_cannot_claim_the_ollama_tool_transport(self):
        gguf = _provider(
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:8080/inference",
            configuration={
                "protocol": "ollama_chat_v1",
                "model_kind": "gguf",
                "model_id": "gemma-3-4b-it-q4_0.gguf",
                "computer_use_tool_adapter": "ollama_chat_v1",
            },
        )
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(gguf).resolve({
                **self.session,
                "provider_id": gguf.id,
                "model_id": "gemma-3-4b-it-q4_0.gguf",
                "provider_fingerprint": build_provider_fingerprint(
                    gguf, "gemma-3-4b-it-q4_0.gguf"
                ),
            })

    def test_local_gguf_resolves_through_structured_openai_compatible_transport(self):
        gguf = _provider(
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:8765/api/v1/native-inference/gguf/generate",
            configuration={
                "protocol": "llama_cpp_chat_completions",
                "model_kind": "gguf",
                "model_id": "gemma-3-4b-it-q4_0.gguf",
                "model_path": "/models/gemma-main.gguf",
                "computer_use_tool_body": {
                    "model_path": "/models/gemma-main.gguf",
                },
                "body": {"model_path": "/models/gemma-main.gguf"},
                "computer_use_tool_adapter": "openai_chat_completions_v1",
                "computer_use_tool_mode": "structured_output",
            },
        )
        profile = self._resolver(gguf).resolve({
            **self.session,
            "provider_id": gguf.id,
            "model_id": "gemma-3-4b-it-q4_0.gguf",
            "provider_fingerprint": build_provider_fingerprint(
                gguf, "gemma-3-4b-it-q4_0.gguf"
            ),
        })
        self.assertEqual(profile.adapter_id, "openai_chat_completions_v1")
        self.assertEqual(profile.tool_call_mode, "structured_output")

    def test_llama_cpp_protocol_requires_gguf_model_kind(self):
        invalid = _provider(
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:8765/api/v1/native-inference/gguf/generate",
            configuration={
                "protocol": "llama_cpp_chat_completions",
                "model_id": "model-v1",
                "computer_use_tool_adapter": "openai_chat_completions_v1",
                "computer_use_tool_mode": "structured_output",
            },
        )
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(invalid).resolve({
                **self.session,
                "provider_id": invalid.id,
                "provider_fingerprint": build_provider_fingerprint(invalid, "model-v1"),
            })

    def test_api_protocols_resolve_without_exact_model_adapter_declarations(self):
        for protocol, adapter_id in (
            ("anthropic_messages", "anthropic_messages_v1"),
            ("gemini_generate_content", "gemini_generate_content_v1"),
        ):
            provider = _provider(configuration={
                "protocol": protocol,
                "model_id": "model-v1",
            })
            provider_session = {
                **self.session,
                "provider_fingerprint": build_provider_fingerprint(
                    provider, "model-v1"
                ),
            }
            profile = self._resolver(provider).resolve(provider_session)
            self.assertEqual(profile.adapter_id, adapter_id)

    def test_provider_without_text_specialty_cannot_resolve_computer_use_profile(self):
        for capabilities in ((), ("code-generation",), ("web-browsing",)):
            with self.subTest(capabilities=capabilities), self.assertRaises(
                ProviderToolCapabilityProfileResolverError
            ):
                self._resolver(_provider(capabilities=capabilities)).resolve(self.session)

    def test_empty_backend_tool_registry_resolves_empty_profile(self):
        profile = self._resolver(registry=ProviderToolSchemaRegistry()).resolve(self.session)

        self.assertEqual(profile.tool_schema_versions, ())

    def test_provider_configuration_drift_fails_closed(self):
        changed = _provider(configuration={
            "protocol": "openai_chat_completions",
            "model_id": "model-v1",
            "computer_use_tool_adapter": "openai_chat_completions_v1",
            "temperature": 0.1,
        })
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(changed).resolve(self.session)

    def test_model_ambiguity_and_session_model_mismatch_fail_closed(self):
        ambiguous = _provider(configuration={
            "protocol": "openai_chat_completions",
            "model_id": "model-v1",
            "body": {"model": "model-v2"},
            "computer_use_tool_adapter": "openai_chat_completions_v1",
        })
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(ambiguous).resolve(self.session)

        changed_session = dict(self.session, model_id="model-v2")
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver().resolve(changed_session)

    def test_protocol_resolves_reviewed_adapter_without_model_specific_configuration(self):
        provider = _provider(configuration={
            "protocol": "openai_chat_completions",
            "model_id": "model-v1",
        })
        provider_session = {
            **self.session,
            "provider_fingerprint": build_provider_fingerprint(
                provider, "model-v1"
            ),
        }
        profile = self._resolver(provider).resolve(provider_session)
        self.assertEqual(profile.adapter_id, "openai_chat_completions_v1")

    def test_unknown_or_conflicting_adapter_fails_closed(self):
        for configuration in (
            {
                "protocol": "openai_chat_completions",
                "model_id": "model-v1",
                "computer_use_tool_adapter": "unreviewed_adapter",
            },
            {
                "protocol": "unknown_protocol",
                "model_id": "model-v1",
            },
        ):
            with self.subTest(configuration=configuration), self.assertRaises(
                ProviderToolCapabilityProfileResolverError
            ):
                self._resolver(_provider(configuration=configuration)).resolve(self.session)

    def test_disabled_ineligible_or_non_dynamic_provider_fails_closed(self):
        disabled = _provider(enabled=False)
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(disabled).resolve(self.session)

        webview = _provider(provider_type=ProviderType.WEB)
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(webview).resolve(self.session)

        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(dynamic=False).resolve(self.session)

    def test_runtime_definition_mismatch_fails_closed(self):
        changed_runtime = _provider(configuration={
            "protocol": "openai_chat_completions",
            "model_id": "model-v1",
            "computer_use_tool_adapter": "openai_chat_completions_v1",
            "temperature": 0.2,
        })
        with self.assertRaises(ProviderToolCapabilityProfileResolverError):
            self._resolver(runtime_definition=changed_runtime).resolve(self.session)

    def test_terminal_or_cancelled_session_cannot_resolve_profile(self):
        for changes in (
            {"status": "completed"},
            {"cancellation_state": "cancel_requested"},
        ):
            with self.subTest(changes=changes), self.assertRaises(
                ProviderToolCapabilityProfileResolverError
            ):
                self._resolver().resolve(dict(self.session, **changes))


if __name__ == "__main__":
    unittest.main()
