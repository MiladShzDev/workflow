from __future__ import annotations

import copy
import unittest

from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.provider_tool_intent import (
    ProviderToolIntent,
    ProviderToolIntentError,
)
from agent.computer_use.provider_tool_registry import ProviderToolDefinition


class ProviderToolIntentTests(unittest.TestCase):
    def setUp(self):
        self.call = {
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "observe_application",
            "arguments": {"application_id": "com.apple.TextEdit"},
            "idempotency_key": "tc:test",
        }
        self.provenance = {
            "origin": "native_provider",
            "request_id": "request-1",
            "session_id": "a" * 32,
            "session_revision": 7,
            "primary_provider_id": "provider-primary",
            "primary_model_id": "model-primary",
            "primary_provider_fingerprint": "1" * 64,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "task_prompt_sha256": "2" * 64,
            "task_projection_sha256": "3" * 64,
            "tool_name": "observe_application",
            "tool_schema_version": "1.0",
            "tool_schema_sha256": "4" * 64,
        }
        self.payload = {
            "schema_version": "1.0",
            "call": copy.deepcopy(self.call),
            "provenance": copy.deepcopy(self.provenance),
        }

    def test_native_intent_requires_and_preserves_complete_provenance(self):
        intent = ProviderToolIntent.from_untrusted(self.payload)
        self.assertEqual(intent.call.to_dict(), self.call)
        self.assertEqual(intent.origin, "native_provider")
        self.assertEqual(intent.task_prompt_sha256, "2" * 64)
        self.assertIsNone(intent.mediator_provider_id)

    def test_intent_serialization_round_trips_without_sharing_mutable_data(self):
        intent = ProviderToolIntent.from_untrusted(self.payload)
        serialized = intent.to_dict()
        restored = ProviderToolIntent.from_untrusted(serialized)
        self.assertEqual(restored.to_dict(), serialized)
        serialized["call"]["arguments"]["application_id"] = "com.example.Modified"
        self.assertEqual(
            intent.call.to_dict()["arguments"]["application_id"],
            "com.apple.TextEdit",
        )

    def test_mediator_intent_requires_separate_identity_and_config_revision(self):
        payload = copy.deepcopy(self.payload)
        payload["provenance"].update({
            "origin": "mediator",
            "mediator_provider_id": "provider-mediator",
            "mediator_model_id": "model-mediator",
            "mediator_provider_fingerprint": "5" * 64,
            "mediator_config_revision": "revision-12",
        })
        intent = ProviderToolIntent.from_untrusted(payload)
        self.assertEqual(intent.mediator_provider_id, "provider-mediator")
        self.assertEqual(intent.mediator_config_revision, "revision-12")
        serialized = intent.to_dict()
        self.assertEqual(
            ProviderToolIntent.from_untrusted(serialized).to_dict(),
            serialized,
        )

    def test_rejects_missing_unknown_and_origin_inconsistent_fields(self):
        mutations = (
            lambda p: p["provenance"].pop("task_prompt_sha256"),
            lambda p: p["provenance"].update({"unexpected": True}),
            lambda p: p["provenance"].update({"origin": "mediator"}),
            lambda p: p.update({"unexpected": True}),
        )
        for mutate in mutations:
            payload = copy.deepcopy(self.payload)
            mutate(payload)
            with self.subTest(payload=payload), self.assertRaises(ProviderToolIntentError):
                ProviderToolIntent.from_untrusted(payload)

    def test_rejects_cross_identity_and_digest_mismatch(self):
        for field, value in (
            ("session_id", "f" * 32),
            ("iteration_id", "f" * 32),
            ("provider_interaction_id", "f" * 32),
            ("tool_name", "different_tool"),
            ("task_prompt_sha256", "not-a-digest"),
            ("primary_provider_fingerprint", "x" * 64),
        ):
            payload = copy.deepcopy(self.payload)
            payload["provenance"][field] = value
            with self.subTest(field=field), self.assertRaises(ProviderToolIntentError):
                ProviderToolIntent.from_untrusted(payload)

    def test_mediator_cannot_impersonate_primary_identity(self):
        payload = copy.deepcopy(self.payload)
        payload["provenance"].update({
            "origin": "mediator",
            "mediator_provider_id": "provider-primary",
            "mediator_model_id": "model-primary",
            "mediator_provider_fingerprint": "1" * 64,
            "mediator_config_revision": "revision-1",
        })
        with self.assertRaises(ProviderToolIntentError):
            ProviderToolIntent.from_untrusted(payload)

    def test_native_factory_derives_provenance_from_trusted_session_and_schema(self):
        session = {
            "request_id": "request-1",
            "session_id": "a" * 32,
            "revision": 7,
            "provider_id": "provider-primary",
            "model_id": "model-primary",
            "provider_fingerprint": "1" * 64,
            "active_iteration_id": "b" * 32,
            "active_provider_interaction_id": "c" * 32,
            "active_tool_call_id": None,
            "task_postcondition_manifest": {"task_sha256": "2" * 64},
        }
        definition = ProviderToolDefinition.from_trusted(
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
        )
        call = ProviderToolCall.from_untrusted(self.call)
        intent = ProviderToolIntent.from_native_call(
            call=call,
            session=session,
            task_prompt_sha256="2" * 64,
            task_projection_sha256="3" * 64,
            tool_definition=definition,
        )
        self.assertEqual(intent.origin, "native_provider")
        self.assertEqual(intent.request_id, "request-1")
        self.assertEqual(intent.session_revision, 7)
        self.assertEqual(intent.tool_schema_version, definition.schema_version)
        self.assertEqual(len(intent.tool_schema_sha256), 64)

    def test_native_factory_rejects_task_digest_not_frozen_in_session(self):
        session = {
            "request_id": "request-1",
            "session_id": "a" * 32,
            "revision": 7,
            "provider_id": "provider-primary",
            "model_id": "model-primary",
            "provider_fingerprint": "1" * 64,
            "active_iteration_id": "b" * 32,
            "active_provider_interaction_id": "c" * 32,
            "active_tool_call_id": None,
            "task_postcondition_manifest": {"task_sha256": "9" * 64},
        }
        definition = ProviderToolDefinition.from_trusted(
            name="observe_application",
            description="Observe the selected application",
            input_schema={
                "type": "object",
                "properties": {"application_id": {"type": "string"}},
                "required": ["application_id"],
                "additionalProperties": False,
            },
        )
        with self.assertRaises(ProviderToolIntentError):
            ProviderToolIntent.from_native_call(
                call=ProviderToolCall.from_untrusted(self.call),
                session=session,
                task_prompt_sha256="2" * 64,
                task_projection_sha256="3" * 64,
                tool_definition=definition,
            )

    def test_native_factory_rejects_call_or_schema_identity_mismatch(self):
        session = {
            "request_id": "request-1",
            "session_id": "a" * 32,
            "revision": 7,
            "provider_id": "provider-primary",
            "model_id": "model-primary",
            "provider_fingerprint": "1" * 64,
            "active_iteration_id": "b" * 32,
            "active_provider_interaction_id": "c" * 32,
            "active_tool_call_id": None,
            "task_postcondition_manifest": {"task_sha256": "2" * 64},
        }
        definition = ProviderToolDefinition.from_trusted(
            name="different_tool",
            description="A different tool",
            input_schema={
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        )
        with self.assertRaises(ProviderToolIntentError):
            ProviderToolIntent.from_native_call(
                call=ProviderToolCall.from_untrusted(self.call),
                session=session,
                task_prompt_sha256="2" * 64,
                task_projection_sha256="3" * 64,
                tool_definition=definition,
            )

    def test_assert_matches_exact_active_session_and_all_digests(self):
        intent = ProviderToolIntent.from_untrusted(self.payload)
        session = {
            "request_id": "request-1",
            "session_id": "a" * 32,
            "revision": 7,
            "provider_id": "provider-primary",
            "model_id": "model-primary",
            "provider_fingerprint": "1" * 64,
            "active_iteration_id": "b" * 32,
            "active_provider_interaction_id": "c" * 32,
            "active_tool_call_id": None,
            "task_postcondition_manifest": {"task_sha256": "2" * 64},
        }
        intent.assert_matches(
            session,
            expected_task_prompt_sha256="2" * 64,
            expected_task_projection_sha256="3" * 64,
            expected_tool_schema_version="1.0",
            expected_tool_schema_sha256="4" * 64,
        )
        for key, value in (
            ("request_id", "request-2"),
            ("revision", 8),
            ("provider_id", "provider-other"),
            ("active_iteration_id", "f" * 32),
            ("active_tool_call_id", "e" * 32),
        ):
            stale = dict(session)
            stale[key] = value
            with self.subTest(key=key), self.assertRaises(ProviderToolIntentError):
                intent.assert_matches(
                    stale,
                    expected_task_prompt_sha256="2" * 64,
                    expected_task_projection_sha256="3" * 64,
                    expected_tool_schema_version="1.0",
                    expected_tool_schema_sha256="4" * 64,
                )

    def test_assert_matches_rejects_stale_prompt_projection_or_schema(self):
        intent = ProviderToolIntent.from_untrusted(self.payload)
        session = {
            "request_id": "request-1", "session_id": "a" * 32, "revision": 7,
            "provider_id": "provider-primary", "model_id": "model-primary",
            "provider_fingerprint": "1" * 64, "active_iteration_id": "b" * 32,
            "active_provider_interaction_id": "c" * 32, "active_tool_call_id": None,
            "task_postcondition_manifest": {"task_sha256": "2" * 64},
        }
        invalid = (
            ("manifest-missing", {"task_postcondition_manifest": None}, {}),
            ("manifest-drift", {"task_postcondition_manifest": {"task_sha256": "9" * 64}}, {}),
            ("task", {}, {"expected_task_prompt_sha256": "9" * 64}),
            ("projection", {}, {"expected_task_projection_sha256": "9" * 64}),
            ("schema", {}, {"expected_tool_schema_sha256": "9" * 64}),
            ("schema-version", {}, {"expected_tool_schema_version": "2.0"}),
        )
        base = {
            "expected_task_prompt_sha256": "2" * 64,
            "expected_task_projection_sha256": "3" * 64,
            "expected_tool_schema_version": "1.0",
            "expected_tool_schema_sha256": "4" * 64,
        }
        for label, session_override, argument_override in invalid:
            stale_session = session | session_override
            with self.subTest(label=label), self.assertRaises(ProviderToolIntentError):
                intent.assert_matches(stale_session, **(base | argument_override))


if __name__ == "__main__":
    unittest.main()
