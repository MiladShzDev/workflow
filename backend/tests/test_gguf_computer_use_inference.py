from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from agent.inference.gguf_computer_use_inference import (
    GGUFComputerUseInferenceError,
    GGUFComputerUseInferenceService,
    GGUFTextCompletionAdapter,
)


class _Process:
    def __init__(self):
        self.returncode = None
        self.terminate = Mock(side_effect=self._terminate)
        self.kill = Mock(side_effect=self._kill)
        self.wait = AsyncMock()

    def _terminate(self):
        self.returncode = 0

    def _kill(self):
        self.returncode = -9


class _Response:
    def __init__(self, payload=None, *, chunks=None):
        self.status_code = 200
        self._payload = payload or {
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": (
                        '{"intent":{"tool_name":"observe_application",'
                        '"tool_schema_version":"1.0",'
                        '"arguments":{"application_id":"com.apple.TextEdit"}}}'
                    ),
                },
                "finish_reason": "stop",
            }]
        }
        self._chunks = chunks or [json.dumps(self._payload).encode("utf-8")]
        self.chunks_read = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    @property
    def is_error(self):
        return self.status_code >= 400

    def raise_for_status(self):
        return None

    async def aiter_bytes(self):
        for chunk in self._chunks:
            self.chunks_read += 1
            yield chunk


class _Client:
    def __init__(self, *args, **kwargs):
        self.headers = kwargs.get("headers")
        self.kwargs = kwargs
        self.request_payload = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url):
        self.health_url = url
        return SimpleNamespace(status_code=200)

    def stream(self, method, url, *, json, timeout):
        self.method = method
        self.post_url = url
        self.request_payload = json
        return getattr(self, "response", _Response())


class GGUFComputerUseInferenceTests(unittest.TestCase):
    def test_normalizes_one_standalone_json_markdown_fence(self):
        payload = {
            "choices": [{
                "message": {
                    "content": (
                        "```json\\n"
                        '{"intent":{"tool_name":"observe_application"}}'
                        "\\n```"
                    )
                }
            }]
        }

        normalized = GGUFTextCompletionAdapter.normalize_completion_payload(payload)

        self.assertEqual(
            normalized["choices"][0]["message"]["content"],
            '{"intent":{"tool_name":"observe_application"}}',
        )

    def test_does_not_normalize_fence_with_surrounding_prose(self):
        content = (
            "Here is the result:\\n"
            "```json\\n{}\\n```"
        )
        payload = {"choices": [{"message": {"content": content}}]}

        normalized = GGUFTextCompletionAdapter.normalize_completion_payload(payload)

        self.assertEqual(normalized["choices"][0]["message"]["content"], content)

    def test_does_not_normalize_other_fence_labels_or_unclosed_fences(self):
        for content in ("```python\\n{}\\n```", "```json\\n{}"):
            with self.subTest(content=content):
                payload = {"choices": [{"message": {"content": content}}]}
                normalized = GGUFTextCompletionAdapter.normalize_completion_payload(payload)
                self.assertEqual(normalized["choices"][0]["message"]["content"], content)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.model = root / "text-model-q4.gguf"
        self.executable = root / "llama-server"
        self.model.write_bytes(b"model")
        self.executable.write_bytes(b"server")
        self.executable.chmod(0o755)
        self.response_format = {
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
                                        "enum": ["observe_application"],
                                    },
                                    "tool_schema_version": {"type": "string", "enum": ["1.0"]},
                                    "arguments": {
                                        "type": "object",
                                        "properties": {"application_id": {"type": "string"}},
                                        "required": ["application_id"],
                                        "additionalProperties": False,
                                    },
                                },
                                "required": ["tool_name", "tool_schema_version", "arguments"],
                                "additionalProperties": False,
                            }],
                        },
                    },
                    "required": ["intent"],
                    "additionalProperties": False,
                },
            },
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_runs_verified_server_with_prompt_guided_text_completion_and_reaps_process(self):
        process = _Process()
        clients = []

        def build_client(*args, **kwargs):
            client = _Client(*args, **kwargs)
            clients.append(client)
            return client

        transport = Mock()
        with (
            patch(
                "agent.inference.gguf_computer_use_inference.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ) as spawn,
            patch(
                "agent.inference.gguf_computer_use_inference.httpx.AsyncClient",
                side_effect=build_client,
            ) as client_factory,
            patch(
                "agent.inference.gguf_computer_use_inference.httpx.AsyncHTTPTransport",
                return_value=transport,
            ) as transport_factory,
        ):
            result = asyncio.run(
                GGUFComputerUseInferenceService(self.executable).complete(
                    model_path=str(self.model),
                    model_id="text-model-q4.gguf",
                    messages=[{"role": "user", "content": "Open TextEdit"}],
                    response_format=self.response_format,
                    max_tokens=96,
                )
            )

        command = spawn.await_args.args
        self.assertIs(spawn.await_args.kwargs["stderr"], asyncio.subprocess.DEVNULL)
        self.assertIn("--jinja", command)
        self.assertIn("--api-key", command)
        api_key = command[command.index("--api-key") + 1]
        self.assertGreaterEqual(len(api_key), 40)
        socket_path = command[command.index("--host") + 1]
        self.assertTrue(socket_path.endswith(".sock"))
        self.assertTrue(socket_path.startswith("/tmp/myagent-"))
        self.assertNotIn("--port", command)
        transport_factory.assert_called_once_with(uds=socket_path)
        client_factory.assert_called_once()
        self.assertIs(client_factory.call_args.kwargs["transport"], transport)
        client = clients[0]
        self.assertEqual(
            client.headers, {"Authorization": f"Bearer {api_key}"}
        )
        self.assertFalse(Path(socket_path).parent.exists())
        self.assertNotIn("response_format", client.request_payload)
        self.assertEqual(len(client.request_payload["messages"]), 1)
        prompt = client.request_payload["messages"][0]["content"]
        self.assertIn("Tool Intent schema:", prompt)
        self.assertIn('"observe_application"', prompt)
        self.assertIn('"application_id"', prompt)
        self.assertIn("application independently validates", prompt)
        self.assertTrue(prompt.endswith("Task:\nOpen TextEdit"))
        self.assertEqual(result["choices"][0]["finish_reason"], "stop")
        process.terminate.assert_called_once()

    def test_preserves_bounded_llama_server_error_diagnostics_and_reaps_process(self):
        process = _Process()
        client = _Client()
        response = _Response(chunks=[
            json.dumps({
                "error": {
                    "type": "invalid_request_error",
                    "message": "JSON schema conversion failed: unsupported schema keyword",
                }
            }).encode("utf-8")
        ])
        response.status_code = 400
        client.response = response

        with (
            patch(
                "agent.inference.gguf_computer_use_inference.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            patch(
                "agent.inference.gguf_computer_use_inference.httpx.AsyncClient",
                return_value=client,
            ),
            self.assertRaises(GGUFComputerUseInferenceError) as raised,
        ):
            asyncio.run(
                GGUFComputerUseInferenceService(self.executable).complete(
                    model_path=str(self.model),
                    model_id="text-model-q4.gguf",
                    messages=[{"role": "user", "content": "Open TextEdit"}],
                    response_format=self.response_format,
                )
            )

        self.assertEqual(str(raised.exception), "gguf_tool_completion_failed")
        self.assertEqual(raised.exception.upstream_status, 400)
        self.assertEqual(
            raised.exception.upstream_error,
            "JSON schema conversion failed: unsupported schema keyword",
        )
        process.terminate.assert_called_once()
        process.wait.assert_awaited_once()

    def test_rejects_non_strict_or_unbounded_response_schema_before_spawn(self):
        with (
            patch(
                "agent.inference.gguf_computer_use_inference.asyncio.create_subprocess_exec",
                new=AsyncMock(),
            ) as spawn,
            self.assertRaisesRegex(
                GGUFComputerUseInferenceError, "invalid_response_format"
            ),
        ):
            asyncio.run(
                GGUFComputerUseInferenceService(self.executable).complete(
                    model_path=str(self.model),
                    model_id="text-model-q4.gguf",
                    messages=[{"role": "user", "content": "Open TextEdit"}],
                    response_format={"type": "json_object"},
                )
            )
        spawn.assert_not_awaited()

    def test_cancellation_terminates_and_reaps_server(self):
        process = _Process()
        client = _Client()

        client.stream = Mock(side_effect=asyncio.CancelledError())
        with (
            patch(
                "agent.inference.gguf_computer_use_inference.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            patch(
                "agent.inference.gguf_computer_use_inference.httpx.AsyncClient",
                return_value=client,
            ),
            self.assertRaises(asyncio.CancelledError),
        ):
            asyncio.run(
                GGUFComputerUseInferenceService(self.executable).complete(
                    model_path=str(self.model),
                    model_id="text-model-q4.gguf",
                    messages=[{"role": "user", "content": "Open TextEdit"}],
                    response_format=self.response_format,
                )
            )
        process.terminate.assert_called_once()
        process.wait.assert_awaited_once()

    def test_kills_and_reaps_server_when_graceful_termination_times_out(self):
        class _UnresponsiveProcess(_Process):
            def _terminate(self):
                # Simulate a child that ignores SIGTERM.
                return None

        process = _UnresponsiveProcess()
        process.wait = AsyncMock(side_effect=[TimeoutError(), None])
        client = _Client()
        with (
            patch(
                "agent.inference.gguf_computer_use_inference.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            patch(
                "agent.inference.gguf_computer_use_inference.httpx.AsyncClient",
                return_value=client,
            ),
        ):
            result = asyncio.run(
                GGUFComputerUseInferenceService(self.executable).complete(
                    model_path=str(self.model),
                    model_id="text-model-q4.gguf",
                    messages=[{"role": "user", "content": "Open TextEdit"}],
                    response_format=self.response_format,
                )
            )

        self.assertEqual(result["choices"][0]["finish_reason"], "stop")
        process.terminate.assert_called_once()
        process.kill.assert_called_once()
        self.assertEqual(process.wait.await_count, 2)

    def test_reaps_server_when_request_is_cancelled_again_during_cleanup(self):
        class _UnresponsiveProcess(_Process):
            def _terminate(self):
                return None

        async def exercise():
            process = _UnresponsiveProcess()
            process.wait = AsyncMock(side_effect=[TimeoutError(), None])
            client = _Client()

            client.stream = Mock(side_effect=asyncio.CancelledError())
            wait_started = asyncio.Event()
            allow_wait = asyncio.Event()

            async def controlled_wait_for(awaitable, timeout):
                wait_started.set()
                await allow_wait.wait()
                return await awaitable

            with (
                patch(
                    "agent.inference.gguf_computer_use_inference.asyncio.create_subprocess_exec",
                    new=AsyncMock(return_value=process),
                ),
                patch(
                    "agent.inference.gguf_computer_use_inference.httpx.AsyncClient",
                    return_value=client,
                ),
                patch(
                    "agent.inference.gguf_computer_use_inference.asyncio.wait_for",
                    new=controlled_wait_for,
                ),
            ):
                task = asyncio.create_task(
                    GGUFComputerUseInferenceService(self.executable).complete(
                        model_path=str(self.model),
                        model_id="text-model-q4.gguf",
                        messages=[{"role": "user", "content": "Open TextEdit"}],
                        response_format=self.response_format,
                    )
                )
                await wait_started.wait()
                task.cancel()
                await asyncio.sleep(0)
                allow_wait.set()
                with self.assertRaises(asyncio.CancelledError):
                    await task

            process.terminate.assert_called_once()
            process.kill.assert_called_once()
            self.assertEqual(process.wait.await_count, 2)

    def test_rejects_oversized_streamed_response_before_buffering_remainder(self):
        process = _Process()
        client = _Client()
        client.response = _Response(
            chunks=[b"a" * 4096, b"b" * 4096, b"c", b"unread"]
        )
        with (
            patch(
                "agent.inference.gguf_computer_use_inference.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            patch(
                "agent.inference.gguf_computer_use_inference.httpx.AsyncClient",
                return_value=client,
            ),
            self.assertRaisesRegex(
                GGUFComputerUseInferenceError, "invalid_llama_server_response"
            ),
        ):
            asyncio.run(
                GGUFComputerUseInferenceService(self.executable).complete(
                    model_path=str(self.model),
                    model_id="text-model-q4.gguf",
                    messages=[{"role": "user", "content": "Open TextEdit"}],
                    response_format=self.response_format,
                )
            )

        self.assertEqual(client.response.chunks_read, 3)
        process.terminate.assert_called_once()

    def test_rejects_non_user_or_multi_message_input(self):
        with self.assertRaisesRegex(GGUFComputerUseInferenceError, "invalid_messages"):
            asyncio.run(
                GGUFComputerUseInferenceService(self.executable).complete(
                    model_path=str(self.model),
                    model_id="text-model-q4.gguf",
                    messages=[
                        {"role": "system", "content": "hidden"},
                        {"role": "user", "content": "task"},
                    ],
                    response_format=self.response_format,
                )
            )

    def test_drains_server_stderr_while_retaining_only_bounded_tail(self):
        async def exercise():
            stream = asyncio.StreamReader()
            stream.feed_data(b"x" * 100 + b"Failed to initialize samplers")
            stream.feed_eof()
            buffer = bytearray()
            await GGUFComputerUseInferenceService._drain_server_diagnostics(
                stream, buffer, limit=32
            )
            return bytes(buffer)

        raw = asyncio.run(exercise())
        self.assertEqual(len(raw), 32)
        diagnostics = GGUFComputerUseInferenceService._format_server_diagnostics(
            raw, limit=32
        )
        self.assertIsNotNone(diagnostics)
        self.assertIn("samplers", diagnostics)


if __name__ == "__main__":
    unittest.main()
