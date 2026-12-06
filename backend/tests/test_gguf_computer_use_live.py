"""Opt-in real llama-server + GGUF strict-schema acceptance test.

Set MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER and
MYAGENT_GGUF_COMPUTER_USE_MODEL to run against the signed app runtime and a
real local GGUF. The test includes a conflicting-schema negative control.
"""
from __future__ import annotations

import asyncio
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.gguf_computer_use_inference import (
    GGUFComputerUseInferenceError,
    GGUFComputerUseInferenceService,
)

_SERVER = os.environ.get("MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER")
_MODEL = os.environ.get("MYAGENT_GGUF_COMPUTER_USE_MODEL")
_ENABLED = bool(_SERVER and _MODEL)
_CREATE_SUBPROCESS_EXEC = asyncio.create_subprocess_exec
_NEGATIVE_CONTROL_TOOL = "myagent_schema_enforcement_sentinel"


def _response_format(tool_name: str) -> dict:
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "myagent_tool_intent_v1",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "intent": {
                        "anyOf": [{
                            "type": "object",
                            "properties": {
                                "tool_name": {
                                    "type": "string",
                                    "enum": [tool_name],
                                },
                                "tool_schema_version": {
                                    "type": "string",
                                    "enum": ["1.0"],
                                },
                                "arguments": {
                                    "type": "object",
                                    "properties": {
                                        "application_id": {
                                            "type": "string",
                                            "enum": ["com.apple.TextEdit"],
                                        }
                                    },
                                    "required": ["application_id"],
                                    "additionalProperties": False,
                                },
                            },
                            "required": [
                                "tool_name",
                                "tool_schema_version",
                                "arguments",
                            ],
                            "additionalProperties": False,
                        }]
                    }
                },
                "required": ["intent"],
                "additionalProperties": False,
            },
        },
    }


@unittest.skipUnless(
    _ENABLED,
    "set MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER and "
    "MYAGENT_GGUF_COMPUTER_USE_MODEL for real-runtime acceptance",
)
class GGUFComputerUseLiveInteropTests(unittest.TestCase):
    def test_packaged_server_enforces_strict_schema_over_private_uds(self):
        model_path = Path(_MODEL or "").expanduser()
        server_path = Path(_SERVER or "").expanduser()
        self.assertTrue(
            server_path.is_file() and os.access(server_path, os.X_OK),
            "MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER must point to an existing "
            "executable inside the signed MyAgent.app bundle.",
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
                    response_format=_response_format("observe_application"),
                    max_tokens=128,
                    threads=threads,
                    gpu_layers=gpu_layers,
                    context_size=context_size,
                ))
                negative_result = asyncio.run(service.complete(
                    model_path=str(model_path),
                    model_id=model_id,
                    messages=negative_messages,
                    response_format=_response_format(_NEGATIVE_CONTROL_TOOL),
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

        positive = self._decode_single_assistant_json(positive_result)
        self.assertEqual(positive, {
            "intent": {
                "tool_name": "observe_application",
                "tool_schema_version": "1.0",
                "arguments": {"application_id": "com.apple.TextEdit"},
            }
        })

        # The user request explicitly asks for observe_application, while the
        # closed strict schema permits only a distinct sentinel. If the server
        # silently drops the schema, the output should not satisfy this control.
        negative = self._decode_single_assistant_json(negative_result)
        self.assertEqual(negative, {
            "intent": {
                "tool_name": _NEGATIVE_CONTROL_TOOL,
                "tool_schema_version": "1.0",
                "arguments": {"application_id": "com.apple.TextEdit"},
            }
        })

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
