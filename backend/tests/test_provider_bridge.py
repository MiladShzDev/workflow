import asyncio
import unittest
from unittest.mock import patch

from agent.actions.protocol import ActionProtocol
from agent.execution.provider_bridge import ProviderBridge
from agent.router.provider_registry import init_registry


class MockProvider:

    name = "mock"

    def __init__(self):
        self.last_interaction_kind = None
        self.last_prompt = None

    def status(self):
        return {
            "connected": True
        }


    async def send(
        self,
        prompt,
        request_id,
        interaction_kind="execution",
    ):
        self.last_interaction_kind = interaction_kind
        self.last_prompt = prompt
        if "CAPABILITY_PROBE_OK" in prompt:
            return {"result": "CAPABILITY_PROBE_OK"}
        if "OUTPUT_FORMAT: PYTHON_SOURCE" in prompt:
            response_text = "def add(a, b):\n    return a + b"
        else:
            response_text = """
create file test.txt

content:
hello world
""".strip()
        if "MYAGENT_RESPONSE_BEGIN_" in prompt:
            begin, end = ProviderBridge._response_markers(request_id)
            response_text = f"{begin}\n{response_text}\n{end}"
            return {
                "success": True,
                "provider": self.name,
                "request_id": request_id,
                "response": response_text,
            }
        return {"result": response_text}


class CapabilityRecordingProvider(MockProvider):

    def capabilities(self):
        return ["text-generation", "image-generation", "vision"]


class FailedCapabilityRecordingProvider(CapabilityRecordingProvider):

    async def send(self, prompt, request_id, interaction_kind="execution"):
        self.last_interaction_kind = interaction_kind
        raise RuntimeError("provider failed")


class FakeCapabilityProfileService:

    def __init__(self):
        self.records = []

    def record(self, evidence):
        self.records.append(evidence)


class StatusExceptionProvider(MockProvider):

    def status(self):
        raise RuntimeError("status unavailable")


class InvalidStatusProvider(MockProvider):

    def status(self):
        return None


class MalformedConnectedStatusProvider(MockProvider):

    def status(self):
        return {
            "connected": "true"
        }


class MockManager:

    def __init__(self, provider=None):
        self.providers = {
            "mock": provider or MockProvider()
        }


    def get(
        self,
        name,
    ):
        return self.providers.get(name)


class FakeHttpResponse:

    def __init__(self, status_code, payload):
        self.status_code = status_code
        self.payload = payload

    def json(self):
        return self.payload


class FakeHttpClient:

    response = FakeHttpResponse(
        200,
        {
            "success": True,
            "request_id": "request-cancel",
            "status": "cancelled",
        },
    )

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def post(self, url, json):
        return self.response


class ProviderBridgeTests(unittest.TestCase):


    def test_rejects_invalid_provider_name(self):
        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.execute(
                None,
                "create file",
                "request-invalid-provider",
            )
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["reason"],
            "Provider name must be a non-empty string",
        )


    def test_rejects_invalid_prompt(self):
        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.execute(
                "mock",
                None,
                "request-invalid-prompt",
            )
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["reason"],
            "Prompt must be a string",
        )


    def test_rejects_invalid_request_id(self):
        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.execute(
                "mock",
                "create file",
                None,
            )
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["reason"],
            "Request ID must be a non-empty string",
        )



    def test_rejects_semantic_admission_interaction(self):
        provider = MockProvider()
        init_registry(MockManager(provider))
        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.execute(
                "mock",
                '{"intent_class":"CHAT","goal":"say hello"}',
                "request-semantic-admission",
                interaction_kind="semantic_admission",
            )
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["reason"],
            "ProviderBridge.execute only accepts interaction_kind=execution",
        )
        self.assertIsNone(provider.last_interaction_kind)

    def test_response_only_path_returns_text_without_actions(self):
        provider = MockProvider()
        init_registry(MockManager(provider))
        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.respond("mock", "answer this question", "request-chat")
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["result"], "create file test.txt\n\ncontent:\nhello world")
        self.assertEqual(result["actions"], [])
        self.assertNotIn("interaction_kind", result)
        self.assertEqual(provider.last_interaction_kind, "execution")
        self.assertIn("<USER_REQUEST>", provider.last_prompt)
        self.assertIn("answer this question", provider.last_prompt)
        self.assertIn("return only the content or artifact the user requested", provider.last_prompt)
        self.assertIn("Do not add an introduction", provider.last_prompt)
        self.assertNotIn("fresh, separate chat conversation", provider.last_prompt)
        self.assertNotIn("semantic_admission", provider.last_prompt)
        begin, end = ProviderBridge._response_markers("request-chat")
        self.assertIn(begin, provider.last_prompt)
        self.assertIn(end, provider.last_prompt)

    def test_execute_sends_output_only_prompt_to_provider(self):
        provider = MockProvider()
        init_registry(MockManager(provider))
        result = asyncio.run(
            ProviderBridge().execute(
                "mock",
                "Write a Python function that adds two numbers.",
                "request-output-only-execute",
            )
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["result"], "def add(a, b):\n    return a + b")
        self.assertIn("<USER_REQUEST>", provider.last_prompt)
        self.assertIn("Write a Python function that adds two numbers.", provider.last_prompt)
        self.assertIn("return only the content or artifact the user requested", provider.last_prompt)
        self.assertNotIn("interaction_kind", provider.last_prompt)
        self.assertNotIn("semantic_admission", provider.last_prompt)
        self.assertNotIn("classif", provider.last_prompt.lower())
        self.assertNotIn("PROJECT", provider.last_prompt)

    def test_execute_rejects_invalid_python_output_contract(self):
        class InvalidPythonProvider(MockProvider):
            async def send(self, prompt, request_id, interaction_kind="execution"):
                self.last_interaction_kind = interaction_kind
                self.last_prompt = prompt
                return {"result": "Here is the function:\ndef add(a, b):\n    return a + b"}

        provider = InvalidPythonProvider()
        init_registry(MockManager(provider))
        result = asyncio.run(
            ProviderBridge().execute(
                "mock",
                "Write a Python function that adds two numbers.",
                "request-invalid-python-execute",
            )
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "provider_output_contract_violation")
        self.assertEqual(result["result"], "")
        self.assertEqual(result["actions"], [])

    def test_execution_request_uses_output_only_prompt_without_internal_routing_labels(self):
        prompt = ProviderBridge._build_request_prompt("Return a Python function that adds two numbers.")

        self.assertIn("return only the content or artifact the user requested", prompt)
        self.assertIn("when code is requested", prompt)
        self.assertIn("Return a Python function that adds two numbers.", prompt)
        self.assertNotIn("interaction_kind", prompt)
        self.assertNotIn("semantic_admission", prompt)
        self.assertNotIn("PROJECT", prompt)
        self.assertNotIn("CHAT", prompt)

    def test_response_only_path_rejects_unframed_answer(self):
        class UnframedProvider(MockProvider):
            async def send(self, prompt, request_id, interaction_kind="execution"):
                self.last_interaction_kind = interaction_kind
                return {"success": True, "response": "This answer has no request markers."}

        provider = UnframedProvider()
        init_registry(MockManager(provider))
        result = asyncio.run(
            ProviderBridge().respond(
                "mock", "answer this question", "request-unframed"
            )
        )
        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "provider_response_markers_missing")
        self.assertEqual(result["result"], "")

    def test_response_only_path_accepts_unframed_answer_with_matching_bridge_identity(self):
        class CorrelatedUnframedProvider(MockProvider):
            async def send(self, prompt, request_id, interaction_kind="execution"):
                self.last_interaction_kind = interaction_kind
                return {
                    "success": True,
                    "provider": "mock",
                    "request_id": request_id,
                    "response": "This is the complete user-facing answer.",
                }

        init_registry(MockManager(CorrelatedUnframedProvider()))
        result = asyncio.run(
            ProviderBridge().respond(
                "mock", "answer this question", "request-correlated-unframed"
            )
        )
        self.assertTrue(result["success"])
        self.assertEqual(result["result"], "This is the complete user-facing answer.")
        self.assertEqual(result["request_id"], "request-correlated-unframed")

    def test_response_only_path_rejects_unframed_answer_with_mismatched_bridge_identity(self):
        class MismatchedUnframedProvider(MockProvider):
            async def send(self, prompt, request_id, interaction_kind="execution"):
                self.last_interaction_kind = interaction_kind
                return {
                    "success": True,
                    "provider": "mock",
                    "request_id": "another-request",
                    "response": "This answer belongs to another request.",
                }

        init_registry(MockManager(MismatchedUnframedProvider()))
        result = asyncio.run(
            ProviderBridge().respond(
                "mock", "answer this question", "request-correlation-mismatch"
            )
        )
        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "provider_response_markers_missing")
        self.assertEqual(result["result"], "")

    def test_response_only_api_has_no_conversation_classification_parameter(self):
        import inspect

        parameters = inspect.signature(ProviderBridge.respond).parameters
        self.assertEqual(tuple(parameters), ("self", "provider_name", "prompt", "request_id"))

    def test_response_only_uses_safe_presentation_html_after_text_validation(self):
        class PresentationProvider(MockProvider):
            async def send(self, prompt, request_id, interaction_kind="execution"):
                raw = await super().send(prompt, request_id, interaction_kind)
                raw["presentation_html"] = (
                    '<p>متن پاسخ</p>'
                    '<img src="https://images.openai.com/example.jpg" alt="تصویر">'
                )
                return raw

        provider = PresentationProvider()
        init_registry(MockManager(provider))
        result = asyncio.run(
            ProviderBridge().respond(
                "mock", "answer this question", "request-presentation-html"
            )
        )

        self.assertTrue(result["success"])
        self.assertIn("<img", result["result"])
        self.assertIn("https://images.openai.com/example.jpg", result["result"])
        self.assertEqual(result["actions"], [])
        self.assertEqual(provider.last_interaction_kind, "execution")

    def test_response_only_rejects_unsafe_presentation_html_and_keeps_text(self):
        class UnsafePresentationProvider(MockProvider):
            async def send(self, prompt, request_id, interaction_kind="execution"):
                raw = await super().send(prompt, request_id, interaction_kind)
                raw["presentation_html"] = (
                    '<script>alert(1)</script>'
                    '<img src="https://images.openai.com/example.jpg" onerror="alert(1)">'
                )
                return raw

        provider = UnsafePresentationProvider()
        init_registry(MockManager(provider))
        result = asyncio.run(
            ProviderBridge().respond(
                "mock", "answer this question", "request-unsafe-presentation-html"
            )
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["result"].startswith("create file test.txt"))
        self.assertIn("hello world", result["result"])

    def test_response_only_path_rejects_empty_text(self):
        class EmptyProvider(MockProvider):
            async def send(self, prompt, request_id, interaction_kind="execution"):
                self.last_interaction_kind = interaction_kind
                return {"success": True, "response": "  "}

        provider = EmptyProvider()
        init_registry(MockManager(provider))
        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.respond("mock", "answer this question", "request-empty-chat")
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["actions"], [])
        self.assertEqual(result["reason"], "Provider returned an empty response")

    def test_cancel_rejects_missing_request_id(self):
        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.cancel(None)
        )

        self.assertFalse(result)


    def test_cancel_rejects_whitespace_request_id(self):
        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.cancel("   ")
        )

        self.assertFalse(result)


    def test_cancel_accepts_only_exact_terminal_contract(self):
        bridge = ProviderBridge()

        with patch(
            "agent.execution.provider_bridge.httpx.AsyncClient",
            return_value=FakeHttpClient(),
        ) as client_factory:
            result = asyncio.run(
                bridge.cancel("request-cancel")
            )

        self.assertTrue(result)
        client_factory.assert_called_once_with(
            timeout=ProviderBridge.CANCEL_TIMEOUT_SECONDS,
        )


    def test_cancel_rejects_mismatched_request_identity(self):
        bridge = ProviderBridge()
        fake_client = FakeHttpClient()
        fake_client.response = FakeHttpResponse(
            200,
            {
                "success": True,
                "request_id": "another-request",
                "status": "cancelled",
            },
        )

        with patch(
            "agent.execution.provider_bridge.httpx.AsyncClient",
            return_value=fake_client,
        ):
            result = asyncio.run(
                bridge.cancel("request-cancel")
            )

        self.assertFalse(result)


    def test_cancel_rejects_non_terminal_success_response(self):
        bridge = ProviderBridge()
        fake_client = FakeHttpClient()
        fake_client.response = FakeHttpResponse(
            200,
            {
                "success": True,
                "request_id": "request-cancel",
                "status": "running",
            },
        )

        with patch(
            "agent.execution.provider_bridge.httpx.AsyncClient",
            return_value=fake_client,
        ):
            result = asyncio.run(
                bridge.cancel("request-cancel")
            )

        self.assertFalse(result)


    def test_cancel_rejects_non_object_response(self):
        bridge = ProviderBridge()
        fake_client = FakeHttpClient()
        fake_client.response = FakeHttpResponse(
            200,
            [
                "success",
                True,
            ],
        )

        with patch(
            "agent.execution.provider_bridge.httpx.AsyncClient",
            return_value=fake_client,
        ):
            result = asyncio.run(
                bridge.cancel("request-cancel")
            )

        self.assertFalse(result)


    def test_provider_status_exception_is_rejected(self):
        init_registry(
            MockManager(StatusExceptionProvider())
        )

        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.execute(
                "mock",
                "create file",
                "request-status-exception",
            )
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["request_id"],
            "request-status-exception",
        )
        self.assertEqual(
            result["reason"],
            "Provider status check failed: status unavailable",
        )


    def test_invalid_provider_status_is_rejected(self):
        init_registry(
            MockManager(InvalidStatusProvider())
        )

        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.execute(
                "mock",
                "create file",
                "request-invalid-status",
            )
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["request_id"],
            "request-invalid-status",
        )
        self.assertEqual(
            result["reason"],
            "Invalid provider status",
        )


    def test_non_boolean_connected_status_is_rejected(self):
        init_registry(
            MockManager(MalformedConnectedStatusProvider())
        )

        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.execute(
                "mock",
                "create file",
                "request-malformed-status",
            )
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["request_id"],
            "request-malformed-status",
        )
        self.assertEqual(
            result["reason"],
            "Provider not connected",
        )


    def test_successful_execution_records_task_outcome_evidence(self):
        provider = CapabilityRecordingProvider()
        manager = MockManager(provider)
        init_registry(manager)
        service = FakeCapabilityProfileService()
        bridge = ProviderBridge(capability_profile_service=service)

        result = asyncio.run(
            bridge.execute("mock", "create file", "request-capability-success")
        )

        self.assertTrue(result["success"])
        self.assertEqual(len(service.records), 1)
        evidence = service.records[0]
        self.assertEqual(evidence.provider_id, "mock")
        self.assertEqual(evidence.capability, "text-generation")
        self.assertEqual(evidence.source.value, "task_outcome")
        self.assertTrue(evidence.success)
        self.assertIsNotNone(evidence.latency_ms)
        self.assertGreaterEqual(evidence.latency_ms, 0)


    def test_text_generation_probe_uses_real_execution_path(self):
        provider = CapabilityRecordingProvider()
        init_registry(MockManager(provider))
        service = FakeCapabilityProfileService()
        bridge = ProviderBridge(capability_profile_service=service)

        result = asyncio.run(
            bridge.probe_capability(
                "mock",
                "text-generation",
                "request-capability-probe",
            )
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["probe"])
        self.assertTrue(result["verified"])
        self.assertEqual(result["capability"], "text-generation")
        self.assertEqual(len(service.records), 1)
        self.assertEqual(service.records[0].capability, "text-generation")

    def test_unsupported_capability_probe_does_not_claim_verification(self):
        init_registry(MockManager(CapabilityRecordingProvider()))
        bridge = ProviderBridge(
            capability_profile_service=FakeCapabilityProfileService()
        )

        result = asyncio.run(
            bridge.probe_capability(
                "mock",
                "vision",
                "request-vision-probe",
            )
        )

        self.assertFalse(result["success"])
        self.assertFalse(result.get("verified", False))
        self.assertEqual(
            result["reason"],
            "No runtime probe is defined for this capability",
        )


    def test_failed_execution_records_negative_task_outcome_evidence(self):
        provider = FailedCapabilityRecordingProvider()
        manager = MockManager(provider)
        init_registry(manager)
        service = FakeCapabilityProfileService()
        bridge = ProviderBridge(capability_profile_service=service)

        result = asyncio.run(
            bridge.execute("mock", "create file", "request-capability-failure")
        )

        self.assertFalse(result["success"])
        self.assertEqual(len(service.records), 1)
        evidence = service.records[0]
        self.assertEqual(evidence.provider_id, "mock")
        self.assertEqual(evidence.capability, "text-generation")
        self.assertEqual(evidence.source.value, "task_outcome")
        self.assertFalse(evidence.success)
        self.assertIsNotNone(evidence.latency_ms)
        self.assertGreaterEqual(evidence.latency_ms, 0)


    def test_legacy_provider_send_signature_remains_supported(self):
        class LegacyProvider:
            name = "mock"

            def status(self):
                return {"connected": True}

            async def send(self, prompt, request_id):
                return {
                    "result": """```json
{
  "action": "create_file",
  "path": "../escaped.txt",
  "content": "must not be written"
}
```"""
                }

        init_registry(MockManager(LegacyProvider()))
        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.execute("mock", "create a provider file", "request-legacy-send")
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            result["actions"],
            [{
                "name": "create_file",
                "parameters": {
                    "path": "../escaped.txt",
                    "content": "must not be written",
                },
            }],
        )

    def test_explicit_provider_failure_preserves_original_reason(self):
        provider = MockProvider()

        async def send_failure(prompt, request_id, interaction_kind="execution"):
            return {
                "success": False,
                "reason": "Server disconnected without sending a response.",
                "response": "",
            }

        provider.send = send_failure
        init_registry(MockManager(provider))
        bridge = ProviderBridge()

        with patch.object(bridge.response_pipeline, "process") as process:
            result = asyncio.run(
                bridge.execute(
                    "mock",
                    "test prompt",
                    "request-provider-failure-envelope",
                )
            )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["reason"],
            "Server disconnected without sending a response.",
        )
        self.assertEqual(
            result["raw"]["reason"],
            "Server disconnected without sending a response.",
        )
        process.assert_not_called()

    def test_provider_bridge_response_pipeline(
        self,
    ):

        init_registry(
            MockManager()
        )

        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.execute(
                "mock",
                "create file",
                "request-1",
            )
        )


        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            result["request_id"],
            "request-1",
        )


        self.assertEqual(
            result["provider"],
            "mock",
        )


        self.assertTrue(
            len(result["actions"]) > 0
        )


        self.assertEqual(
            result["actions"][0]["name"],
            "create_file",
        )


    def test_response_pipeline_actions_are_not_normalized_twice(self):
        init_registry(
            MockManager()
        )

        bridge = ProviderBridge()

        with patch.object(
            ActionProtocol,
            "normalize_many_strict",
        ) as normalize_many_strict:
            result = asyncio.run(
                bridge.execute(
                    "mock",
                    "create file",
                    "request-normalization-hot-path",
                )
            )

        self.assertTrue(result["success"])
        normalize_many_strict.assert_not_called()


if __name__ == "__main__":
    unittest.main()
