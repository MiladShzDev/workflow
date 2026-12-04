from __future__ import annotations

import json
import unittest

from agent.computer_use.provider_tool_adapter import (
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_capabilities import (
    NegotiatedProviderToolCapabilities,
)
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.provider_tool_response_adapter import (
    OpenAIStructuredOutputToolResponseAdapter,
    ProviderToolResponseAdapterError,
    ProviderToolResponseContext,
)


class OpenAIStructuredOutputAdapterTests(unittest.TestCase):
    def setUp(self):
        self.registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="observe_application",
                description="Observe the selected application",
                input_schema={
                    "type": "object",
                    "properties": {
                        "application_id": {"type": "string", "maxLength": 128},
                    },
                    "required": ["application_id"],
                    "additionalProperties": False,
                },
            ),
            ProviderToolDefinition.from_trusted(
                name="open_document",
                description="Open one bounded document",
                input_schema={
                    "type": "object",
                    "properties": {"document_id": {"type": "string", "maxLength": 128}},
                    "required": ["document_id"],
                    "additionalProperties": False,
                },
            ),
        ))
        self.capabilities = SessionBoundProviderToolCapabilities(
            session_id="a" * 32,
            session_revision=4,
            provider_id="provider-primary",
            model_id="model-primary",
            provider_fingerprint="1" * 64,
            adapter_id="openai_chat_completions_v1",
            negotiated=NegotiatedProviderToolCapabilities(
                provider_id="provider-primary",
                model_id="model-primary",
                provider_fingerprint="1" * 64,
                adapter_id="openai_chat_completions_v1",
                advertised_tool_names=("observe_application",),
                unsupported_tool_names=(),
                incompatible_schema_versions=(),
            ),
            tool_call_mode="structured_output",
        )
        self.adapter = OpenAIStructuredOutputToolResponseAdapter(
            self.registry, allowed_tool_names=("observe_application",)
        )
        self.context = ProviderToolResponseContext(
            session_id="a" * 32,
            iteration_id="b" * 32,
            provider_interaction_id="c" * 32,
        )

    def _response(self, content: str):
        return {
            "choices": [{
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": content},
            }],
        }

    def test_builds_closed_versioned_schema_for_exact_negotiated_tools(self):
        response_format = self.adapter.build_response_format(capabilities=self.capabilities)
        self.assertEqual(response_format["type"], "json_schema")
        schema = response_format["json_schema"]
        self.assertIs(schema["strict"], True)
        self.assertEqual(schema["name"], "myagent_tool_intent_v1")
        self.assertIs(schema["schema"]["additionalProperties"], False)
        variant = schema["schema"]["properties"]["intent"]["anyOf"][0]
        self.assertEqual(variant["properties"]["tool_name"]["enum"], ["observe_application"])
        self.assertEqual(variant["properties"]["tool_schema_version"]["enum"], ["1.0"])
        self.assertIs(variant["additionalProperties"], False)

    def test_decodes_one_valid_intent_into_canonical_provider_call(self):
        result = self.adapter.parse_tool_calls(
            response=self._response(json.dumps({
                "intent": {
                    "tool_name": "observe_application",
                    "tool_schema_version": "1.0",
                    "arguments": {"application_id": "com.apple.TextEdit"},
                },
            })),
            context=self.context,
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].tool_name, "observe_application")
        self.assertEqual(result[0].to_dict()["arguments"], {
            "application_id": "com.apple.TextEdit",
        })
        self.assertEqual(self.adapter.intent_origin, "structured_output")

    def test_rejects_duplicate_keys_extra_text_unknown_fields_and_unknown_tool(self):
        invalid = (
            '{"intent":{"tool_name":"observe_application","tool_name":"observe_application","tool_schema_version":"1.0","arguments":{"application_id":"x"}}}',
            '{"intent":{"tool_name":"observe_application","tool_schema_version":"1.0","arguments":{"application_id":"x"}}} trailing',
            '{"intent":{"tool_name":"observe_application","tool_schema_version":"1.0","arguments":{"application_id":"x"},"extra":true}}',
            '{"intent":{"tool_name":"unregistered_tool","tool_schema_version":"1.0","arguments":{}}}',
            '{"intent":{"tool_name":"open_document","tool_schema_version":"1.0","arguments":{"document_id":"doc-1"}}}',
            '{"intent":{"tool_name":"observe_application","tool_schema_version":"9.0","arguments":{"application_id":"x"}}}',
        )
        for raw in invalid:
            with self.subTest(raw=raw), self.assertRaises(ProviderToolResponseAdapterError):
                    self.adapter.parse_tool_calls(
                        response=self._response(raw),
                        context=self.context,
                    )

    def test_rejects_unknown_argument_fields_and_multiple_choices(self):
        raw = json.dumps({
            "intent": {
                "tool_name": "observe_application",
                "tool_schema_version": "1.0",
                "arguments": {
                    "application_id": "com.apple.TextEdit",
                    "unexpected": True,
                },
            },
        })
        with self.assertRaises(ProviderToolResponseAdapterError):
            self.adapter.parse_tool_calls(
                response=self._response(raw),
                context=self.context,
            )
        response = self._response(raw)
        response["choices"].append(response["choices"][0])
        with self.assertRaises(ProviderToolResponseAdapterError):
            self.adapter.parse_tool_calls(response=response, context=self.context)

    def test_rejects_tool_schemas_not_representable_in_strict_mode(self):
        permissive_registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="permissive_tool",
                description="A schema with optional fields",
                input_schema={
                    "type": "object",
                    "properties": {"value": {"type": "string"}},
                    "required": [],
                    "additionalProperties": False,
                },
            ),
        ))
        adapter = OpenAIStructuredOutputToolResponseAdapter(
            permissive_registry, allowed_tool_names=("permissive_tool",)
        )
        capabilities = SessionBoundProviderToolCapabilities(
            session_id="a" * 32,
            session_revision=4,
            provider_id="provider-primary",
            model_id="model-primary",
            provider_fingerprint="1" * 64,
            adapter_id="openai_chat_completions_v1",
            negotiated=NegotiatedProviderToolCapabilities(
                provider_id="provider-primary",
                model_id="model-primary",
                provider_fingerprint="1" * 64,
                adapter_id="openai_chat_completions_v1",
                advertised_tool_names=("permissive_tool",),
                unsupported_tool_names=(),
                incompatible_schema_versions=(),
            ),
            tool_call_mode="structured_output",
        )
        with self.assertRaises(ProviderToolResponseAdapterError):
            adapter.build_response_format(capabilities=capabilities)


if __name__ == "__main__":
    unittest.main()
