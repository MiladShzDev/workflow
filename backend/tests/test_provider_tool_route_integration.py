from __future__ import annotations

import asyncio
import hashlib
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from agent.computer_use.observation_target_authorization import (
    ObservationTargetAuthorizationResolver,
)
from agent.computer_use.provider_tool_adapter import (
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_admission import ProviderToolAdmissionService
from agent.computer_use.provider_tool_capabilities import (
    NegotiatedProviderToolCapabilities,
)
from agent.computer_use.provider_tool_interaction_lifecycle import (
    ProviderToolInteractionLifecycle,
    ProviderToolInteractionLifecycleError,
)
from agent.computer_use.provider_tool_mediator_orchestrator import (
    ProviderToolMediatorOrchestrationError,
    ProviderToolMediatorOrchestrator,
)
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.provider_tool_request_admission import (
    ProviderToolRequestAdmissionService,
)
from agent.computer_use.provider_tool_response_adapter import (
    OpenAIChatCompletionsToolResponseAdapter,
    OpenAIStructuredOutputToolResponseAdapter,
    ProviderToolResponseContext,
)
from agent.computer_use.provider_tool_response_ingress import (
    ProviderToolResponseIngress,
)
from agent.computer_use.session_domain import (
    build_policy_fingerprint,
    build_task_postcondition_manifest,
    create_session_snapshot,
)
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.trusted_tool_consumer import (
    TrustedProviderToolConsumer,
    TrustedToolHandlerResult,
)
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class _MediatorProfiles:
    def __init__(self, profile):
        self.profile = profile

    def resolve(self, _session):
        return self.profile


class ProviderToolRouteIntegrationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.requests = RequestStateManager(RequestStore(str(root / "requests")))
        self.sessions = ComputerUseSessionStore(root / "sessions")
        self.task = "Focus the TextEdit application"
        self.task_digest = hashlib.sha256(self.task.encode("utf-8")).hexdigest()
        self.manifest = build_task_postcondition_manifest(
            self.task,
            [{
                "condition": "application_focused",
                "application_id": "com.apple.TextEdit",
                "required_tool": "observe_application",
            }],
        )
        now = datetime.now(UTC)
        deadline = now + timedelta(minutes=5)
        self.provider_id = "provider-primary"
        self.model_id = "model-primary"
        self.provider_fingerprint = "1" * 64
        self.session_id = "a" * 32
        self.requests.requests["request-route-integration"] = {
            "request_id": "request-route-integration",
            "conversation_id": "b" * 32,
            "prompt": self.task,
            "computer_use_provider_id": self.provider_id,
            "computer_use_model_id": self.model_id,
            "computer_use_provider_fingerprint": self.provider_fingerprint,
            "computer_use_enabled": True,
            "computer_use_execution_admitted": False,
            "computer_use_task_postcondition_manifest": self.manifest,
            "status": "running",
            "deadline_at": deadline.isoformat(),
        }
        snapshot = create_session_snapshot(
            session_id=self.session_id,
            request_id="request-route-integration",
            conversation_id="b" * 32,
            provider_id=self.provider_id,
            model_id=self.model_id,
            provider_fingerprint=self.provider_fingerprint,
            policy_fingerprint=build_policy_fingerprint(),
            created_at=now,
            deadline_at=deadline,
            task_postcondition_manifest=self.manifest,
        )
        self.sessions.create(
            snapshot,
            idempotency_key="session-create:route-integration",
        )
        self.lifecycle = ProviderToolInteractionLifecycle(
            request_state_manager=self.requests,
            session_store=self.sessions,
        )
        self.handle = self.lifecycle.begin_request_interaction(
            "request-route-integration",
        )
        self.context = ProviderToolResponseContext(
            session_id=self.handle.session_id,
            iteration_id=self.handle.iteration_id,
            provider_interaction_id=self.handle.provider_interaction_id,
        )
        self.registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="observe_application",
                description="Observe the Task-authorized application",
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
        self.admission = ProviderToolAdmissionService(
            session_store=self.sessions,
            registry=self.registry,
        )
        self.request_admission = ProviderToolRequestAdmissionService(
            request_state_manager=self.requests,
            session_store=self.sessions,
            admission_service=self.admission,
        )
        self.consumer = TrustedProviderToolConsumer(
            request_state_manager=self.requests,
            session_store=self.sessions,
            schema_registry=self.registry,
            handlers={
                "observe_application": lambda _call, _session: TrustedToolHandlerResult(
                    result={"observation": "accepted"},
                ),
            },
        )

    def tearDown(self):
        self.temp.cleanup()

    def _provider_capabilities(self, *, structured: bool):
        adapter_id = "openai_chat_completions_v1"
        return SessionBoundProviderToolCapabilities(
            session_id=self.session_id,
            session_revision=self.sessions.get(self.session_id)["revision"],
            provider_id=self.provider_id,
            model_id=self.model_id,
            provider_fingerprint=self.provider_fingerprint,
            adapter_id=adapter_id,
            negotiated=NegotiatedProviderToolCapabilities(
                provider_id=self.provider_id,
                model_id=self.model_id,
                provider_fingerprint=self.provider_fingerprint,
                adapter_id=adapter_id,
                advertised_tool_names=("observe_application",),
                unsupported_tool_names=(),
                incompatible_schema_versions=(),
            ),
            tool_call_mode="structured_output" if structured else "native",
        )

    def _consume(self, admission):
        result = self.consumer.consume(
            call=admission.call,
            admission=admission.admission,
        )
        self.assertEqual(result.status, "succeeded")
        result.assert_correlates_with(admission.call)
        self.assertEqual(
            result.to_dict()["result"],
            {"observation": "accepted"},
        )
        session = self.sessions.get(self.session_id)
        self.assertEqual(session["request_id"], "request-route-integration")
        self.assertEqual(session["provider_id"], self.provider_id)
        self.assertEqual(session["model_id"], self.model_id)
        self.assertEqual(session["provider_fingerprint"], self.provider_fingerprint)
        self.assertIsNone(session["active_tool_call_id"])
        event_types = [
            event["event_type"]
            for event in self.sessions.list_events(self.session_id)
        ]
        self.assertIn("ToolCallCompleted", event_types)

    def test_native_route_uses_shared_ingress_admission_and_trusted_consumer(self):
        capabilities = self._provider_capabilities(structured=False)
        ingress = ProviderToolResponseIngress(
            adapter=OpenAIChatCompletionsToolResponseAdapter(),
            request_admission=self.request_admission,
        )
        response = {
            "choices": [{
                "finish_reason": "tool_calls",
                "message": {
                    "role": "assistant",
                    "tool_calls": [{
                        "id": "call_native_route",
                        "type": "function",
                        "function": {
                            "name": "observe_application",
                            "arguments": '{"application_id":"com.apple.TextEdit"}',
                        },
                    }],
                },
            }],
        }
        admitted = ingress.admit_response(
            response=response,
            context=self.context,
            capabilities=capabilities,
            session_snapshot=self.sessions.get(self.session_id),
            task_prompt_sha256=self.task_digest,
            task_projection_sha256="2" * 64,
            schema_registry=self.registry,
        )
        self.assertEqual(admitted.intent.origin, "native_provider")
        self._consume(admitted)

    def test_structured_output_route_uses_shared_ingress_and_trusted_consumer(
        self,
    ):
        capabilities = self._provider_capabilities(structured=True)
        ingress = ProviderToolResponseIngress(
            adapter=OpenAIStructuredOutputToolResponseAdapter(
                self.registry,
                allowed_tool_names=("observe_application",),
            ),
            request_admission=self.request_admission,
        )
        response = {
            "choices": [{
                "finish_reason": "stop",
                "message": {
                    "role": "assistant",
                    "content": (
                        '{"intent":{"tool_name":"observe_application",'
                        '"tool_schema_version":"1.0",'
                        '"arguments":{"application_id":"com.apple.TextEdit"}}}'
                    ),
                },
            }],
        }
        admitted = ingress.admit_response(
            response=response,
            context=self.context,
            capabilities=capabilities,
            session_snapshot=self.sessions.get(self.session_id),
            task_prompt_sha256=self.task_digest,
            task_projection_sha256="3" * 64,
            schema_registry=self.registry,
        )
        self.assertEqual(admitted.intent.origin, "structured_output")
        self._consume(admitted)

    async def test_mediator_route_uses_shared_ingress_and_trusted_consumer(
        self,
    ):
        profile = SimpleNamespace(
            role="mediator",
            provider_id="provider-mediator",
            model_id="model-mediator",
            provider_fingerprint="5" * 64,
            protocol="openai_chat_completions",
            config_revision="mediator-config-revision-1",
        )
        mediator_response = {
            "choices": [{
                "finish_reason": "stop",
                "message": {
                    "role": "assistant",
                    "content": (
                        '{"schema_version":"1.0","intent":{'
                        '"tool_name":"observe_application",'
                        '"tool_schema_version":"1.0",'
                        '"arguments":{"application_id":"com.apple.TextEdit"}}}'
                    ),
                    "tool_calls": [],
                },
            }],
        }

        async def transport(*_args):
            return mediator_response

        ingress = ProviderToolResponseIngress(
            adapter=None,
            request_admission=self.request_admission,
        )
        orchestrator = ProviderToolMediatorOrchestrator(
            profile_resolver=_MediatorProfiles(profile),
            request_state_manager=self.requests,
            session_store=self.sessions,
            interaction_lifecycle=self.lifecycle,
            schema_registry=self.registry,
            response_ingress=ingress,
            target_authorization=ObservationTargetAuthorizationResolver(self.requests),
            transport=transport,
        )
        admitted = await orchestrator.invoke(
            handle=self.handle,
            task_text=self.task,
        )
        self.assertEqual(admitted.intent.origin, "mediator")
        self.assertEqual(admitted.intent.primary_provider_id, self.provider_id)
        self.assertEqual(admitted.intent.mediator_provider_id, "provider-mediator")
        self._consume(admitted)

    async def test_disabled_mediator_fails_closed_without_transport_or_admission(self):
        transport_calls = 0

        async def transport(*_args):
            nonlocal transport_calls
            transport_calls += 1
            raise AssertionError("disabled mediator transport must not be called")

        ingress = ProviderToolResponseIngress(
            adapter=None,
            request_admission=self.request_admission,
        )
        orchestrator = ProviderToolMediatorOrchestrator(
            profile_resolver=_MediatorProfiles(None),
            request_state_manager=self.requests,
            session_store=self.sessions,
            interaction_lifecycle=self.lifecycle,
            schema_registry=self.registry,
            response_ingress=ingress,
            target_authorization=ObservationTargetAuthorizationResolver(self.requests),
            transport=transport,
        )
        with self.assertRaises(ProviderToolMediatorOrchestrationError):
            await orchestrator.invoke(handle=self.handle, task_text=self.task)
        self.assertEqual(transport_calls, 0)
        event_types = [
            event["event_type"] for event in self.sessions.list_events(self.session_id)
        ]
        self.assertNotIn("MediatorInvocationStarted", event_types)
        self.assertNotIn("ToolCallAdmitted", event_types)

    async def test_mediator_deadline_expiry_fails_before_remote_submission(self):
        profile = SimpleNamespace(
            role="mediator",
            provider_id="provider-mediator",
            model_id="model-mediator",
            provider_fingerprint="5" * 64,
            protocol="openai_chat_completions",
            config_revision="mediator-config-revision-1",
        )
        state = self.requests.requests["request-route-integration"]
        state["deadline_at"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
        transport_calls = 0

        async def transport(*_args):
            nonlocal transport_calls
            transport_calls += 1
            return {}

        ingress = ProviderToolResponseIngress(
            adapter=None,
            request_admission=self.request_admission,
        )
        orchestrator = ProviderToolMediatorOrchestrator(
            profile_resolver=_MediatorProfiles(profile),
            request_state_manager=self.requests,
            session_store=self.sessions,
            interaction_lifecycle=self.lifecycle,
            schema_registry=self.registry,
            response_ingress=ingress,
            target_authorization=ObservationTargetAuthorizationResolver(self.requests),
            transport=transport,
        )
        with self.assertRaises(ProviderToolMediatorOrchestrationError):
            await orchestrator.invoke(handle=self.handle, task_text=self.task)
        self.assertEqual(transport_calls, 0)
        event_types = [
            event["event_type"] for event in self.sessions.list_events(self.session_id)
        ]
        self.assertNotIn("MediatorInvocationStarted", event_types)
        self.assertNotIn("ToolCallAdmitted", event_types)

    async def test_mediator_cancellation_propagates_and_remains_one_shot(self):
        profile = SimpleNamespace(
            role="mediator",
            provider_id="provider-mediator",
            model_id="model-mediator",
            provider_fingerprint="5" * 64,
            protocol="openai_chat_completions",
            config_revision="mediator-config-revision-1",
        )
        started = asyncio.Event()
        transport_calls = 0

        async def transport(*_args):
            nonlocal transport_calls
            transport_calls += 1
            started.set()
            await asyncio.Event().wait()

        ingress = ProviderToolResponseIngress(
            adapter=None,
            request_admission=self.request_admission,
        )
        orchestrator = ProviderToolMediatorOrchestrator(
            profile_resolver=_MediatorProfiles(profile),
            request_state_manager=self.requests,
            session_store=self.sessions,
            interaction_lifecycle=self.lifecycle,
            schema_registry=self.registry,
            response_ingress=ingress,
            target_authorization=ObservationTargetAuthorizationResolver(self.requests),
            transport=transport,
        )
        task = asyncio.create_task(
            orchestrator.invoke(handle=self.handle, task_text=self.task)
        )
        await asyncio.wait_for(started.wait(), timeout=1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        with self.assertRaises(ProviderToolInteractionLifecycleError):
            await orchestrator.invoke(handle=self.handle, task_text=self.task)
        self.assertEqual(transport_calls, 1)
        event_types = [
            event["event_type"] for event in self.sessions.list_events(self.session_id)
        ]
        self.assertEqual(event_types.count("MediatorInvocationStarted"), 1)
        self.assertNotIn("ToolCallAdmitted", event_types)

    async def test_mediator_projection_is_minimal_and_rejects_credential_material(self):
        profile = SimpleNamespace(
            role="mediator",
            provider_id="provider-mediator",
            model_id="model-mediator",
            provider_fingerprint="5" * 64,
            protocol="openai_chat_completions",
            config_revision="mediator-config-revision-1",
        )

        async def transport(*_args):
            return {}

        ingress = ProviderToolResponseIngress(
            adapter=None,
            request_admission=self.request_admission,
        )
        orchestrator = ProviderToolMediatorOrchestrator(
            profile_resolver=_MediatorProfiles(profile),
            request_state_manager=self.requests,
            session_store=self.sessions,
            interaction_lifecycle=self.lifecycle,
            schema_registry=self.registry,
            response_ingress=ingress,
            target_authorization=ObservationTargetAuthorizationResolver(self.requests),
            transport=transport,
        )
        self.requests.requests["request-route-integration"]["private_context"] = (
            "DO_NOT_DISCLOSE_PRIVATE_CONTEXT"
        )
        projection = orchestrator._projection(
            request_id="request-route-integration",
            task_text=self.task,
            session=self.sessions.get(self.session_id),
        )
        self.assertIn(self.task.encode("utf-8"), projection.encoded)
        self.assertNotIn(b"DO_NOT_DISCLOSE_PRIVATE_CONTEXT", projection.encoded)
        with self.assertRaises(ProviderToolMediatorOrchestrationError):
            orchestrator._projection(
                request_id="request-route-integration",
                task_text=self.task + " API_KEY=secret-value",
                session=self.sessions.get(self.session_id),
            )

    async def test_uncertain_mediator_transport_is_never_replayed(self):
        profile = SimpleNamespace(
            role="mediator",
            provider_id="provider-mediator",
            model_id="model-mediator",
            provider_fingerprint="5" * 64,
            protocol="openai_chat_completions",
            config_revision="mediator-config-revision-1",
        )
        transport_calls = 0

        async def transport(*_args):
            nonlocal transport_calls
            transport_calls += 1
            raise TimeoutError("uncertain mediator transport outcome")

        ingress = ProviderToolResponseIngress(
            adapter=None,
            request_admission=self.request_admission,
        )
        orchestrator = ProviderToolMediatorOrchestrator(
            profile_resolver=_MediatorProfiles(profile),
            request_state_manager=self.requests,
            session_store=self.sessions,
            interaction_lifecycle=self.lifecycle,
            schema_registry=self.registry,
            response_ingress=ingress,
            target_authorization=ObservationTargetAuthorizationResolver(self.requests),
            transport=transport,
        )
        with self.assertRaises(ProviderToolMediatorOrchestrationError):
            await orchestrator.invoke(handle=self.handle, task_text=self.task)
        with self.assertRaises(ProviderToolInteractionLifecycleError):
            await orchestrator.invoke(handle=self.handle, task_text=self.task)
        self.assertEqual(transport_calls, 1)
        event_types = [
            event["event_type"] for event in self.sessions.list_events(self.session_id)
        ]
        self.assertEqual(event_types.count("MediatorInvocationStarted"), 1)
        self.assertNotIn("ToolCallAdmitted", event_types)


if __name__ == "__main__":
    unittest.main()
