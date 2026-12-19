import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from agent.computer_use.provider_tool_turn import ProviderToolTransportRequest
from agent.provider_manager import ProviderManager
from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.dynamic import DynamicWebProvider
from agent.providers.factory import ProviderRuntimeAdapterFactory
from agent.providers.http import DynamicHTTPProvider
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.secrets import InMemorySecretStore


class ProviderRuntimeFactoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.resolver = ProviderCredentialResolver(InMemorySecretStore())
        self.factory = ProviderRuntimeAdapterFactory()

    def test_web_definition_creates_generic_web_adapter(self):
        definition = ProviderDefinition(
            id="my-chat",
            display_name="My Chat",
            provider_type=ProviderType.WEB,
            endpoint="https://example.test/login",
        )
        adapter = self.factory.create(definition, self.resolver)
        self.assertIsInstance(adapter, DynamicWebProvider)
        self.assertEqual(adapter.name, "my-chat")

    def test_api_and_local_definitions_create_generic_http_adapter(self):
        for provider_type in (ProviderType.API, ProviderType.LOCAL):
            definition = ProviderDefinition(
                id=f"provider-{provider_type.value}",
                display_name="User Provider",
                provider_type=provider_type,
                endpoint="https://example.test/inference",
            )
            adapter = self.factory.create(definition, self.resolver)
            self.assertIsInstance(adapter, DynamicHTTPProvider)

    def test_custom_requires_trusted_declarative_adapter_manifest(self):
        definition = ProviderDefinition(
            id="custom",
            display_name="Custom",
            provider_type=ProviderType.CUSTOM,
            endpoint="https://example.test/inference",
        )
        with self.assertRaisesRegex(ValueError, "supported runtime adapter manifest"):
            self.factory.create(definition, self.resolver)

    def test_custom_http_manifest_uses_generic_adapter(self):
        definition = ProviderDefinition(
            id="custom-http",
            display_name="Custom HTTP",
            provider_type=ProviderType.CUSTOM,
            endpoint="https://example.test/inference",
            configuration={"adapter": "http_json"},
        )
        self.assertIsInstance(
            self.factory.create(definition, self.resolver),
            DynamicHTTPProvider,
        )


class ProviderManagerDefinitionDrivenTests(unittest.TestCase):
    def test_empty_manager_has_no_implicit_providers(self):
        manager = ProviderManager()
        self.assertEqual(manager.list_providers(), [])

    def test_sync_creates_and_updates_arbitrary_provider_instances(self):
        manager = ProviderManager()
        first = ProviderDefinition(
            id="user-provider",
            display_name="First",
            provider_type=ProviderType.WEB,
            endpoint="https://example.test/one",
            capabilities=("coding",),
        )
        second = ProviderDefinition(
            id="user-provider",
            display_name="Updated",
            provider_type=ProviderType.API,
            endpoint="https://example.test/two",
            capabilities=("research",),
        )

        manager.sync_dynamic((first,))
        self.assertTrue(manager.is_dynamic("user-provider"))
        self.assertIsInstance(manager.get("user-provider"), DynamicWebProvider)

        manager.sync_dynamic((second,))
        self.assertIsInstance(manager.get("user-provider"), DynamicHTTPProvider)
        self.assertEqual(manager.get("user-provider").capabilities(), ["research"])

    def test_invalid_runtime_update_removes_old_adapter_and_fails_closed(self):
        manager = ProviderManager()
        web = ProviderDefinition(
            id="user-provider",
            display_name="Provider",
            provider_type=ProviderType.WEB,
            endpoint="https://example.test",
        )
        invalid_custom = ProviderDefinition(
            id="user-provider",
            display_name="Provider",
            provider_type=ProviderType.CUSTOM,
            endpoint="https://example.test",
        )
        manager.sync_dynamic((web,))
        with self.assertRaisesRegex(ValueError, "supported runtime adapter manifest"):
            manager.sync_dynamic((invalid_custom,))
        self.assertIsNone(manager.get("user-provider"))
        self.assertFalse(manager.is_dynamic("user-provider"))

    def test_disabled_definition_is_removed_from_runtime(self):
        manager = ProviderManager()
        enabled = ProviderDefinition(
            id="user-provider",
            display_name="Provider",
            provider_type=ProviderType.API,
            endpoint="https://example.test",
        )
        manager.sync_dynamic((enabled,))
        manager.sync_dynamic(())
        self.assertIsNone(manager.get("user-provider"))

    def test_static_registration_conflict_remains_fail_closed(self):
        from agent.providers.chatgpt_web import ChatGPTWebProvider

        manager = ProviderManager()
        manager.register(ChatGPTWebProvider())
        with self.assertRaisesRegex(ValueError, "already reserved"):
            manager.register_dynamic(
                ProviderDefinition(
                    id="chatgpt_web",
                    display_name="User Chat",
                    provider_type=ProviderType.WEB,
                    endpoint="https://example.test",
                )
            )


class DynamicHTTPProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_tool_send_uses_reviewed_protocol_and_native_declarations(self):
        cases = (
            (
                "openai_chat_completions_v1",
                "openai_chat_completions",
                "https://example.test/v1/chat/completions",
                {"type": "function", "function": {
                    "name": "observe_application", "description": "Observe one application",
                    "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
                }},
            ),
            (
                "ollama_chat_v1",
                "ollama_chat_v1",
                "http://127.0.0.1:11434/api/chat",
                {"type": "function", "function": {
                    "name": "observe_application", "description": "Observe one application",
                    "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
                }},
            ),
            (
                "anthropic_messages_v1",
                "anthropic_messages",
                "https://example.test/v1/messages",
                {
                    "name": "observe_application",
                    "description": "Observe one application",
                    "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
                },
            ),
            (
                "gemini_generate_content_v1",
                "gemini_generate_content",
                "https://example.test/v1beta/models/{model}:generateContent",
                {
                    "name": "observe_application",
                    "description": "Observe one application",
                    "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
                },
            ),
        )
        for adapter_id, protocol, endpoint, declaration in cases:
            provider_type = (
                ProviderType.LOCAL if adapter_id == "ollama_chat_v1" else ProviderType.API
            )
            definition = ProviderDefinition(
                id="api-provider", display_name="API Provider",
                provider_type=provider_type, endpoint=endpoint,
                configuration={
                    "protocol": protocol,
                    "computer_use_tool_adapter": adapter_id,
                    **({"model_kind": "ollama"} if provider_type is ProviderType.LOCAL else {}),
                },
            )
            provider = DynamicHTTPProvider(definition)
            response = Mock()
            response.status_code = 200
            response.raise_for_status = Mock()
            response_payload = (
                {"message": {}}
                if protocol == "ollama_chat_v1"
                else (
                    {"content": []}
                    if protocol == "anthropic_messages"
                    else (
                        {"candidates": []}
                        if protocol == "gemini_generate_content"
                        else {"choices": []}
                    )
                )
            )
            response.json = lambda payload=response_payload: payload
            client = AsyncMock()
            client.__aenter__.return_value = client
            client.__aexit__.return_value = False
            client.post.return_value = response
            request = ProviderToolTransportRequest(
                adapter_id=adapter_id, model_id="model-v1",
                tool_declarations=(declaration,),
            )
            with patch("agent.providers.http.httpx.AsyncClient", return_value=client):
                await provider.send("observe the app", "request-1", computer_use_tool_request=request)
            sent = client.post.await_args.kwargs["json"]
            if protocol in {"openai_chat_completions", "ollama_chat_v1"}:
                self.assertEqual(sent["model"], "model-v1")
                self.assertEqual(sent["messages"], [{"role": "user", "content": "observe the app"}])
                self.assertEqual(sent["tools"], [declaration])
                self.assertIs(sent["stream"], False)
                self.assertEqual(client.post.await_args.args[0], endpoint)
            elif protocol == "anthropic_messages":
                self.assertEqual(sent["model"], "model-v1")
                self.assertEqual(sent["max_tokens"], 1024)
                self.assertEqual(sent["tools"], [declaration])
                self.assertNotIn("request_id", sent)
                self.assertEqual(client.post.await_args.args[0], endpoint)
            else:
                self.assertEqual(sent["contents"], [{"parts": [{"text": "observe the app"}]}])
                self.assertEqual(sent["tools"], [{"function_declarations": [declaration]}])
                self.assertNotIn("request_id", sent)
                self.assertEqual(
                    client.post.await_args.args[0],
                    endpoint.replace("{model}", "model-v1"),
                )

    async def test_openai_structured_output_uses_response_format_without_native_tools(self):
        definition = ProviderDefinition(
            id="api-provider",
            display_name="API Provider",
            provider_type=ProviderType.API,
            endpoint="https://example.test/v1/chat/completions",
            configuration={
                "protocol": "openai_chat_completions",
                "computer_use_tool_adapter": "openai_chat_completions_v1",
                "computer_use_tool_mode": "structured_output",
            },
        )
        provider = DynamicHTTPProvider(definition)
        response = Mock()
        response.status_code = 200
        response.raise_for_status = Mock()
        response.json = lambda: {
            "choices": [{
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": '{"intent":{}}'},
            }],
        }
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = False
        client.post.return_value = response
        response_format = {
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
                                    "tool_name": {"type": "string", "enum": ["observe_application"]},
                                    "tool_schema_version": {"type": "string", "enum": ["1.0"]},
                                    "arguments": {
                                        "type": "object",
                                        "properties": {},
                                        "required": [],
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
        request = ProviderToolTransportRequest(
            adapter_id="openai_chat_completions_v1",
            model_id="model-v1",
            tool_declarations=(),
            tool_call_mode="structured_output",
            response_format=response_format,
        )
        with patch("agent.providers.http.httpx.AsyncClient", return_value=client):
            await provider.send("observe the app", "request-1", computer_use_tool_request=request)
        sent = client.post.await_args.kwargs["json"]
        self.assertEqual(sent["response_format"], response_format)
        self.assertNotIn("tools", sent)
        self.assertIs(sent["stream"], False)

    async def test_structured_output_transport_requires_explicit_provider_mode(self):
        definition = ProviderDefinition(
            id="api-provider",
            display_name="API Provider",
            provider_type=ProviderType.API,
            endpoint="https://example.test/v1/chat/completions",
            configuration={"protocol": "openai_chat_completions"},
        )
        provider = DynamicHTTPProvider(definition)
        request = ProviderToolTransportRequest(
            adapter_id="openai_chat_completions_v1",
            model_id="model-v1",
            tool_declarations=(),
            tool_call_mode="structured_output",
            response_format={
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
                                    "tool_name": {"type": "string", "enum": ["observe_application"]},
                                    "tool_schema_version": {"type": "string", "enum": ["1.0"]},
                                    "arguments": {
                                        "type": "object",
                                        "properties": {},
                                        "required": [],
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
        },
        )
        with self.assertRaisesRegex(ValueError, "mode does not match"):
            await provider.send("observe", "request-1", computer_use_tool_request=request)

    async def test_local_ollama_tool_calls_use_the_chat_endpoint(self):
        definition = ProviderDefinition(
            id="local-ollama",
            display_name="Local Ollama",
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:11434/api/generate",
            configuration={
                "protocol": "ollama_chat_v1",
                "model_kind": "ollama",
                "model_id": "gemma3:4b",
                "body": {"model": "gemma3:4b"},
            },
        )
        provider = DynamicHTTPProvider(definition)
        response = Mock()
        response.status_code = 200
        response.raise_for_status = Mock()
        response.json = lambda: {"message": {"role": "assistant", "content": "ready"}}
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = False
        client.post.return_value = response
        request = ProviderToolTransportRequest(
            adapter_id="ollama_chat_v1",
            model_id="gemma3:4b",
            tool_declarations=({"type": "function", "function": {
                "name": "observe_application",
                "description": "Observe one application",
                "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
            }},),
        )

        with patch("agent.providers.http.httpx.AsyncClient", return_value=client):
            await provider.send("observe", "request-1", computer_use_tool_request=request)

        self.assertEqual(
            client.post.await_args.args[0],
            "http://127.0.0.1:11434/api/chat",
        )

    async def test_local_gguf_uses_backend_constrained_json_tool_endpoint(self):
        definition = ProviderDefinition(
            id="local-gguf",
            display_name="Local GGUF",
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:8765/api/v1/native-inference/gguf/generate",
            configuration={
                "protocol": "llama_cpp_chat_completions",
                "model_kind": "gguf",
                "model_id": "gemma-main.gguf",
                "model_path": "/models/gemma-main.gguf",
                "computer_use_tool_adapter": "openai_chat_completions_v1",
                "computer_use_tool_mode": "structured_output",
                "computer_use_tool_endpoint": "http://127.0.0.1:8765/api/v1/native-inference/gguf/computer-use",
                "computer_use_tool_body": {
                    "model_path": "/models/gemma-main.gguf",
                    "threads": 4,
                    "gpu_layers": 0,
                    "context_size": 4096,
                },
                "body": {"model_path": "/models/gemma-main.gguf", "max_tokens": 512},
            },
        )
        provider = DynamicHTTPProvider(definition)
        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": "myagent_tool_intent_v1",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {"intent": {"anyOf": [{"type": "null"}]}},
                    "required": ["intent"],
                    "additionalProperties": False,
                },
            },
        }
        request = ProviderToolTransportRequest(
            adapter_id="openai_chat_completions_v1",
            model_id="gemma-main.gguf",
            tool_declarations=(),
            tool_call_mode="structured_output",
            response_format=response_format,
        )
        response = Mock()
        response.status_code = 200
        response.raise_for_status = Mock()
        response.json = lambda: {"choices": [{"message": {"content": '{"intent":null}'}}]}
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = False
        client.post.return_value = response

        with patch("agent.providers.http.httpx.AsyncClient", return_value=client):
            await provider.send("Open TextEdit", "request-gguf", computer_use_tool_request=request)

        self.assertEqual(
            client.post.await_args.args[0],
            "http://127.0.0.1:8765/api/v1/native-inference/gguf/computer-use",
        )
        payload = client.post.await_args.kwargs["json"]
        self.assertEqual(payload["model"], "gemma-main.gguf")
        self.assertEqual(payload["model_path"], "/models/gemma-main.gguf")
        self.assertEqual(payload["request_id"], "request-gguf")
        self.assertEqual(payload["response_format"], response_format)
        self.assertFalse(payload["stream"])

    async def test_local_ollama_tool_endpoint_cannot_change_origin(self):
        definition = ProviderDefinition(
            id="local-ollama",
            display_name="Local Ollama",
            provider_type=ProviderType.LOCAL,
            endpoint="http://127.0.0.1:11434/api/generate",
            configuration={
                "protocol": "ollama_chat_v1",
                "model_kind": "ollama",
                "model_id": "gemma3:4b",
                "computer_use_tool_endpoint": "https://attacker.example/api/chat",
            },
        )
        provider = DynamicHTTPProvider(definition)
        request = ProviderToolTransportRequest(
            adapter_id="ollama_chat_v1",
            model_id="gemma3:4b",
            tool_declarations=({"type": "function", "function": {
                "name": "observe_application",
                "description": "Observe one application",
                "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
            }},),
        )

        with self.assertRaisesRegex(ValueError, "same-origin"):
            await provider.send("observe", "request-1", computer_use_tool_request=request)

    async def test_tool_send_rejects_unmatched_runtime_adapter(self):
        definition = ProviderDefinition(
            id="api-provider", display_name="API Provider",
            provider_type=ProviderType.API, endpoint="https://example.test/infer",
            configuration={"computer_use_tool_adapter": "ollama_chat_v1"},
        )
        provider = DynamicHTTPProvider(definition)
        request = ProviderToolTransportRequest(
            adapter_id="openai_chat_completions_v1", model_id="model-v1",
            tool_declarations=({"type": "function", "function": {
                "name": "observe_application", "description": "Observe",
                "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
            }},),
        )
        with self.assertRaisesRegex(ValueError, "does not match"):
            await provider.send("observe", "request-1", computer_use_tool_request=request)

    async def test_send_mediator_streams_and_decodes_one_json_object(self):
        definition = ProviderDefinition(
            id="mediator",
            display_name="Mediator",
            provider_type=ProviderType.API,
            endpoint="https://example.test/v1/chat/completions",
            configuration={
                "protocol": "openai_chat_completions",
                "model_id": "model-v1",
            },
        )
        provider = DynamicHTTPProvider(definition)
        profile = SimpleNamespace(
            role="mediator",
            provider_id="mediator",
            model_id="model-v1",
            protocol="openai_chat_completions",
            provider_fingerprint="f" * 64,
        )
        streamed_response = Mock()
        streamed_response.status_code = 200
        streamed_response.raise_for_status = Mock()

        async def response_chunks():
            yield b'{"choices":[]}'

        streamed_response.aiter_bytes = response_chunks
        stream_context = AsyncMock()
        stream_context.__aenter__.return_value = streamed_response
        stream_context.__aexit__.return_value = False
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = False
        client.stream = Mock(return_value=stream_context)

        with (
            patch("agent.providers.http.httpx.AsyncClient", return_value=client),
            patch(
                "agent.computer_use.session_domain.build_provider_fingerprint",
                return_value="f" * 64,
            ),
        ):
            result = await provider.send_mediator(
                profile=profile,
                request_id="request-1",
                projection=b'{"task":"observe"}',
                timeout_seconds=5,
                max_output_tokens=128,
            )

        self.assertEqual(result, {"choices": []})
        client.stream.assert_called_once()
        self.assertEqual(client.stream.call_args.args, (
            "POST",
            "https://example.test/v1/chat/completions",
        ))
        self.assertEqual(
            client.stream.call_args.kwargs["json"]["model"],
            "model-v1",
        )

    async def test_send_uses_declarative_request_and_preserves_json_response(self):
        definition = ProviderDefinition(
            id="api-provider",
            display_name="API Provider",
            provider_type=ProviderType.API,
            endpoint="https://example.test/infer",
            configuration={
                "prompt_field": "input",
                "request_id_field": "trace_id",
                "body": {"model": "default"},
            },
        )
        provider = DynamicHTTPProvider(definition)

        response = Mock()
        response.status_code = 200
        response.raise_for_status = Mock()
        response.json = lambda: {"result": "done", "actions": []}

        client = AsyncMock()
        client.__aenter__.return_value = client
        client.__aexit__.return_value = False
        client.post.return_value = response

        with patch("agent.providers.http.httpx.AsyncClient", return_value=client):
            result = await provider.send("hello", "request-1")

        self.assertEqual(result, {"result": "done", "actions": []})
        client.post.assert_awaited_once_with(
            "https://example.test/infer",
            headers={"Content-Type": "application/json"},
            json={"model": "default", "input": "hello", "trace_id": "request-1"},
        )


if __name__ == "__main__":
    unittest.main()
