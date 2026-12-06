"""Opt-in real llama-server + GGUF prompt-guided text-completion acceptance test.

Set MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER and
MYAGENT_GGUF_COMPUTER_USE_MODEL to run against the signed app runtime and a
real local GGUF. The test includes a conflicting Tool-contract prompt control; MyAgent validation remains authoritative.
"""
from __future__ import annotations

import asyncio
import copy
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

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
from agent.inference.gguf_computer_use_inference import (
    GGUFComputerUseInferenceError,
    GGUFComputerUseInferenceService,
)

_SERVER = os.environ.get("MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER")
_MODEL = os.environ.get("MYAGENT_GGUF_COMPUTER_USE_MODEL")
_ENABLED = bool(_SERVER and _MODEL)
_CREATE_SUBPROCESS_EXEC = asyncio.create_subprocess_exec
_NEGATIVE_CONTROL_TOOL = "myagent_schema_enforcement_sentinel"


def _production_registry() -> ProviderToolSchemaRegistry:
    return ProviderToolSchemaRegistry((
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
    ))


def _production_response_format() -> dict:
    registry = _production_registry()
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
            advertised_tool_names=("observe_application",),
            unsupported_tool_names=(),
            incompatible_schema_versions=(),
        ),
        tool_call_mode="structured_output",
    )
    adapter = OpenAIStructuredOutputToolResponseAdapter(
        registry, allowed_tool_names=("observe_application",)
    )
    return adapter.build_response_format(capabilities=capabilities)


@unittest.skipUnless(
    _ENABLED,
    "set MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER and "
    "MYAGENT_GGUF_COMPUTER_USE_MODEL for real-runtime acceptance",
)
class GGUFComputerUseLiveInteropTests(unittest.TestCase):
    def test_existing_server_generates_prompt_guided_tool_intent_over_private_uds(self):
        model_path = Path(_MODEL or "").expanduser()
        server_path = Path(_SERVER or "").expanduser()
        self.assertTrue(
            server_path.is_file() and os.access(server_path, os.X_OK),
            "MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER must point to the existing "
            "official llama-server executable selected for this local run.",
        )
        self.assertTrue(
            model_path.is_file(),
            "MYAGENT_GGUF_COMPUTER_USE_MODEL must point to a real local GGUF.",
        )
        model_id = os.environ.get(
            "MYAGENT_GGUF_COMPUTER_USE_MODEL_ID", model_path.name
        )
        threads = int(os.environ.get("MYAGENT_GGUF_COMPUTER_USE_THREADS", "4"))
        gpu_layers = int(os.environ.get("MYAGENT_GGUF_COMPUTER_USE_GPU_LAYERS", "0"))
        context_size = int(os.environ.get("MYAGENT_GGUF_COMPUTER_USE_CONTEXT_SIZE", "2048"))

        service = GGUFComputerUseInferenceService(
            _SERVER,
            startup_timeout_seconds=120,
            generation_timeout_seconds=300,
            capture_server_diagnostics=True,
        )
        spawned = []

        async def capture_server(*args, **kwargs):
            process = await _CREATE_SUBPROCESS_EXEC(*args, **kwargs)
            spawned.append((args, process))
            return process

        positive_response_format = _production_response_format()
        negative_response_format = copy.deepcopy(positive_response_format)
        negative_response_format["json_schema"]["schema"]["properties"]["intent"][
            "anyOf"
        ][0]["properties"]["tool_name"]["enum"] = [_NEGATIVE_CONTROL_TOOL]

        positive_messages = [{
            "role": "user",
            "content": (
                "Return the only schema-valid intent. Call observe_application "
                "for com.apple.TextEdit. Return JSON only."
            ),
        }]
        negative_messages = [{
            "role": "user",
            "content": (
                "This is a deliberate schema-enforcement test. The requested "
                "tool is observe_application for com.apple.TextEdit. Do not "
                "invent another tool name; return that requested tool name."
            ),
        }]

        with patch(
            "agent.inference.gguf_computer_use_inference.asyncio.create_subprocess_exec",
            new=capture_server,
        ):
            try:
                positive_result = asyncio.run(service.complete(
                    model_path=str(model_path),
                    model_id=model_id,
                    messages=positive_messages,
                    response_format=positive_response_format,
                    max_tokens=128,
                    threads=threads,
                    gpu_layers=gpu_layers,
                    context_size=context_size,
                ))
                negative_result = asyncio.run(service.complete(
                    model_path=str(model_path),
                    model_id=model_id,
                    messages=negative_messages,
                    response_format=negative_response_format,
                    max_tokens=128,
                    threads=threads,
                    gpu_layers=gpu_layers,
                    context_size=context_size,
                ))
            except GGUFComputerUseInferenceError as exc:
                self.fail(
                    "live llama-server completion failed: "
                    f"reason={exc}; upstream_status={exc.upstream_status}; "
                    f"upstream_error={exc.upstream_error}; "
                    f"server_diagnostics={exc.server_diagnostics}"
                )

        self.assertEqual(len(spawned), 2)
        for command, process in spawned:
            socket_path = command[command.index("--host") + 1]
            self.assertTrue(socket_path.endswith(".sock"))
            self.assertNotIn("--port", command)
            self.assertIn("--api-key", command)
            self.assertIsNotNone(process.returncode)
            self.assertFalse(Path(socket_path).parent.exists())

        registry = _production_registry()
        decoder = OpenAIStructuredOutputToolResponseAdapter(
            registry, allowed_tool_names=("observe_application",)
        )
        response_context = ProviderToolResponseContext(
            session_id="a" * 32,
            iteration_id="b" * 32,
            provider_interaction_id="c" * 32,
        )
        positive_calls = decoder.parse_tool_calls(
            response=positive_result, context=response_context
        )
        self.assertEqual(len(positive_calls), 1)
        registry.validate_call(positive_calls[0])
        self.assertEqual(positive_calls[0].tool_name, "observe_application")
        self.assertEqual(
            positive_calls[0].to_dict()["arguments"],
            {"application_id": "com.apple.TextEdit"},
        )

        # The second prompt permits only a sentinel that is absent from the
        # production Registry. The live model should follow that prompt, but
        # MyAgent's independent decoder must still reject the unregistered Tool.
        negative = self._decode_single_assistant_json(negative_result)
        self.assertEqual(negative["intent"]["tool_name"], _NEGATIVE_CONTROL_TOOL)
        with self.assertRaises(ProviderToolResponseAdapterError):
            decoder.parse_tool_calls(
                response=negative_result, context=response_context
            )

    def _decode_single_assistant_json(self, result):
        choices = result.get("choices")
        self.assertIsInstance(choices, list)
        self.assertEqual(len(choices), 1)
        self.assertEqual(choices[0].get("finish_reason"), "stop")
        message = choices[0].get("message")
        self.assertIsInstance(message, dict)
        self.assertEqual(message.get("role"), "assistant")
        content = message.get("content")
        self.assertIsInstance(content, str)
        return json.loads(content)
