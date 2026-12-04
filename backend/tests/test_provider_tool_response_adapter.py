from __future__ import annotations

import hashlib
import unittest

from agent.computer_use.provider_tool_response_adapter import (
    AnthropicMessagesToolResponseAdapter,
    GeminiGenerateContentToolResponseAdapter,
    OllamaChatToolResponseAdapter,
    OpenAIChatCompletionsToolResponseAdapter,
    ProviderToolResponseAdapterError,
    ProviderToolResponseContext,
)


class ProviderToolResponseAdapterTests(unittest.TestCase):
    def setUp(self):
        self.context = ProviderToolResponseContext(
            session_id="1" * 32,
            iteration_id="2" * 32,
            provider_interaction_id="3" * 32,
        )

    def test_openai_chat_completions_response_maps_to_contract_call(self):
        adapter = OpenAIChatCompletionsToolResponseAdapter()
        calls = adapter.parse_tool_calls(
            response={
                "choices": [{
                    "finish_reason": "tool_calls",
                    "message": {
                        "role": "assistant",
                        "tool_calls": [{
                            "id": "call_opaque_provider_value",
                            "type": "function",
                            "function": {
                                "name": "observe_application",
                                "arguments": '{"application_id":"com.example.app"}',
                            },
                        }],
                    },
                }],
            },
            context=self.context,
        )

        self.assertEqual(len(calls), 1)
        envelope = calls[0].to_dict()
        self.assertEqual(envelope["session_id"], self.context.session_id)
        self.assertEqual(envelope["iteration_id"], self.context.iteration_id)
        self.assertEqual(
            envelope["provider_interaction_id"],
            self.context.provider_interaction_id,
        )
        self.assertEqual(envelope["tool_name"], "observe_application")
        self.assertEqual(
            envelope["arguments"],
            {"application_id": "com.example.app"},
        )
        self.assertRegex(envelope["tool_call_id"], r"^[0-9a-f]{32}$")
        expected_key = "tc:" + hashlib.sha256(
            (
                '["' + self.context.session_id + '","' + self.context.iteration_id
                + '","' + self.context.provider_interaction_id + '","'
                + envelope["tool_call_id"] + '"]'
            ).encode("utf-8")
        ).hexdigest()
        self.assertEqual(envelope["idempotency_key"], expected_key)

    def test_ollama_chat_response_maps_object_arguments(self):
        adapter = OllamaChatToolResponseAdapter()
        calls = adapter.parse_tool_calls(
            response={
                "message": {
                    "role": "assistant",
                    "tool_calls": [{
                        "function": {
                            "name": "observe_application",
                            "arguments": {"application_id": "com.example.app"},
                        },
                    }],
                },
                "done": True,
            },
            context=self.context,
        )

        self.assertEqual(len(calls), 1)
        envelope = calls[0].to_dict()
        self.assertEqual(envelope["tool_name"], "observe_application")
        self.assertEqual(
            envelope["arguments"],
            {"application_id": "com.example.app"},
        )

    def test_anthropic_tool_use_block_maps_to_contract_call(self):
        calls = AnthropicMessagesToolResponseAdapter().parse_tool_calls(
            response={
                "stop_reason": "tool_use",
                "content": [{
                    "type": "tool_use",
                    "id": "toolu_123",
                    "name": "observe_application",
                    "input": {"application_id": "com.example.app"},
                }],
            },
            context=self.context,
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].tool_name, "observe_application")
        self.assertEqual(
            calls[0].to_dict()["arguments"],
            {"application_id": "com.example.app"},
        )

    def test_gemini_function_call_part_maps_to_contract_call(self):
        calls = GeminiGenerateContentToolResponseAdapter().parse_tool_calls(
            response={
                "candidates": [{
                    "finishReason": "STOP",
                    "content": {"parts": [{
                        "functionCall": {
                            "name": "observe_application",
                            "args": {"application_id": "com.example.app"},
                        },
                    }]},
                }],
            },
            context=self.context,
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].tool_name, "observe_application")
        self.assertEqual(
            calls[0].to_dict()["arguments"],
            {"application_id": "com.example.app"},
        )

    def test_text_only_response_returns_no_tool_calls(self):
        openai = OpenAIChatCompletionsToolResponseAdapter()
        ollama = OllamaChatToolResponseAdapter()

        self.assertEqual(
            openai.parse_tool_calls(
                response={
                    "choices": [{
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "No tool needed"},
                    }],
                },
                context=self.context,
            ),
            (),
        )
        self.assertEqual(
            ollama.parse_tool_calls(
                response={
                    "message": {"role": "assistant", "content": "No tool needed"},
                    "done": True,
                },
                context=self.context,
            ),
            (),
        )

    def test_openai_tool_call_requires_provider_call_id(self):
        adapter = OpenAIChatCompletionsToolResponseAdapter()
        with self.assertRaises(ProviderToolResponseAdapterError):
            adapter.parse_tool_calls(
                response={
                    "choices": [{
                        "finish_reason": "tool_calls",
                        "message": {
                            "tool_calls": [{
                                "id": None,
                                "type": "function",
                                "function": {
                                    "name": "observe_application",
                                    "arguments": '{"application_id":"com.example.app"}',
                                },
                            }],
                        },
                    }],
                },
                context=self.context,
            )

    def test_openai_duplicate_json_keys_are_rejected(self):
        adapter = OpenAIChatCompletionsToolResponseAdapter()
        with self.assertRaises(ProviderToolResponseAdapterError):
            adapter.parse_tool_calls(
                response={
                    "choices": [{
                        "finish_reason": "tool_calls",
                        "message": {
                            "tool_calls": [{
                                "id": "call_1",
                                "type": "function",
                                "function": {
                                    "name": "observe_application",
                                    "arguments": (
                                        '{"application_id":"first",'
                                        '"application_id":"second"}'
                                    ),
                                },
                            }],
                        },
                    }],
                },
                context=self.context,
            )

    def test_provider_response_with_parallel_tool_calls_is_rejected(self):
        adapter = OpenAIChatCompletionsToolResponseAdapter()
        with self.assertRaises(ProviderToolResponseAdapterError):
            adapter.parse_tool_calls(
                response={
                    "choices": [{
                        "finish_reason": "tool_calls",
                        "message": {
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "observe_application",
                                        "arguments": '{"application_id":"one"}',
                                    },
                                },
                                {
                                    "id": "call_2",
                                    "type": "function",
                                    "function": {
                                        "name": "observe_application",
                                        "arguments": '{"application_id":"two"}',
                                    },
                                },
                            ],
                        },
                    }],
                },
                context=self.context,
            )

    def test_reused_provider_call_id_maps_to_same_backend_id(self):
        adapter = OpenAIChatCompletionsToolResponseAdapter()

        def parse(application_id):
            return adapter.parse_tool_calls(
                response={
                    "choices": [{
                        "finish_reason": "tool_calls",
                        "message": {
                            "tool_calls": [{
                                "id": "call_reused",
                                "type": "function",
                                "function": {
                                    "name": "observe_application",
                                    "arguments": (
                                        '{"application_id":"' + application_id + '"}'
                                    ),
                                },
                            }],
                        },
                    }],
                },
                context=self.context,
            )[0]

        first = parse("com.example.first")
        changed = parse("com.example.changed")
        self.assertEqual(first.tool_call_id, changed.tool_call_id)
        self.assertNotEqual(first.to_dict()["arguments"], changed.to_dict()["arguments"])

    def test_ollama_idless_calls_are_stable_for_replay_and_distinct_on_changed_args(self):
        adapter = OllamaChatToolResponseAdapter()

        def parse(application_id):
            return adapter.parse_tool_calls(
                response={
                    "message": {
                        "tool_calls": [{
                            "function": {
                                "name": "observe_application",
                                "arguments": {"application_id": application_id},
                            },
                        }],
                    },
                },
                context=self.context,
            )[0]

        first = parse("com.example.first")
        replay = parse("com.example.first")
        changed = parse("com.example.changed")

        self.assertEqual(first.tool_call_id, replay.tool_call_id)
        self.assertNotEqual(first.tool_call_id, changed.tool_call_id)

    def test_context_requires_backend_opaque_correlation_ids(self):
        with self.assertRaises(ProviderToolResponseAdapterError):
            ProviderToolResponseContext(
                session_id="request-id",
                iteration_id="2" * 32,
                provider_interaction_id="3" * 32,
            )


if __name__ == "__main__":
    unittest.main()
