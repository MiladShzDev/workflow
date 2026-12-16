import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.macos_accessibility_observer import MacOSAccessibilityObserver
from agent.computer_use.observation_snapshot_registry import ObservationSnapshotRegistry
from agent.computer_use.observation_target_authorization import (
    ObservationTargetAuthorizationError,
    ObservationTargetAuthorizationResolver,
)
from agent.computer_use.observation_tool_handler import (
    ObservationToolHandler,
    ObservationToolHandlerError,
)
from agent.computer_use.observation_tool_result import ObservationToolResultAssembler
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.session_domain import (
    build_task_postcondition_manifest,
    sha256_fingerprint,
)
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class _UnusedObservationAssembler(ObservationToolResultAssembler):
    def __init__(self):
        pass

    def assemble(self, *args, **kwargs):
        raise AssertionError("out-of-scope target must be rejected before assembly")


class ObservationTargetAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.manager = RequestStateManager(
            store=RequestStore(Path(self.temp.name) / "requests")
        )
        self.request_id = "request-observation-auth"
        self.task = "Observe TextEdit and report its visible document"
        manifest = build_task_postcondition_manifest(
            self.task,
            [{
                "condition": "application_focused",
                "application_id": "com.apple.TextEdit",
                "required_tool": "observe_application",
            }],
        )
        self.manager.create(
            self.request_id,
            "provider-local",
            self.task,
            computer_use_enabled=True,
            computer_use_task_postcondition_manifest=manifest,
        )
        self.assertTrue(self.manager.update_status(self.request_id, "queued"))
        self.assertTrue(self.manager.update_status(self.request_id, "running"))
        self.resolver = ObservationTargetAuthorizationResolver(self.manager)

    def tearDown(self):
        self.temp.cleanup()

    def test_authorizes_only_the_application_declared_at_task_admission(self):
        self.assertEqual(
            self.resolver.authorize(self.request_id, "com.apple.TextEdit"),
            "com.apple.TextEdit",
        )
        with self.assertRaisesRegex(
            ObservationTargetAuthorizationError,
            "observation_target_not_authorized",
        ):
            self.resolver.authorize(self.request_id, "com.apple.Safari")

    def test_required_observation_tool_is_projected_into_v2_scope(self):
        manifest = build_task_postcondition_manifest(
            self.task,
            [{
                "condition": "application_focused",
                "application_id": "com.apple.TextEdit",
                "required_tool": "observe_application",
            }],
        )
        self.assertEqual(manifest["schema_version"], 2)
        self.assertEqual(manifest["observation_targets"], ["com.apple.TextEdit"])
        self.assertEqual(
            manifest["postconditions"][0]["required_tool"],
            "observe_application",
        )

    def test_v2_observation_target_does_not_claim_task_completion(self):
        manifest = build_task_postcondition_manifest(
            self.task,
            observation_targets=["com.apple.TextEdit"],
        )
        self.assertEqual(manifest["schema_version"], 2)
        self.assertEqual(manifest["postconditions"], [])
        self.assertEqual(manifest["verification_status"], "unverifiable")
        state = self.manager.get(self.request_id)
        state["computer_use_task_postcondition_manifest"] = manifest
        self.manager.requests[self.request_id] = state

        self.assertEqual(
            self.resolver.authorized_application_ids(self.request_id),
            frozenset({"com.apple.TextEdit"}),
        )
        with self.assertRaisesRegex(
            ObservationTargetAuthorizationError,
            "observation_target_not_authorized",
        ):
            self.resolver.authorize(self.request_id, "com.apple.Safari")

    def test_v2_observation_target_tampering_invalidates_manifest_digest(self):
        manifest = build_task_postcondition_manifest(
            self.task,
            observation_targets=["com.apple.TextEdit"],
        )
        manifest["observation_targets"] = ["com.apple.Safari"]
        state = self.manager.get(self.request_id)
        state["computer_use_task_postcondition_manifest"] = manifest
        self.manager.requests[self.request_id] = state

        with self.assertRaisesRegex(
            ObservationTargetAuthorizationError,
            "task_target_manifest_invalid",
        ):
            self.resolver.authorized_application_ids(self.request_id)

    def test_legacy_v1_observation_postcondition_remains_compatible(self):
        manifest = build_task_postcondition_manifest(
            self.task,
            [{
                "condition": "application_focused",
                "application_id": "com.apple.TextEdit",
                "required_tool": "observe_application",
            }],
        )
        manifest.pop("observation_targets")
        manifest["schema_version"] = 1
        manifest.pop("manifest_sha256")
        manifest["manifest_sha256"] = sha256_fingerprint(manifest)
        state = self.manager.get(self.request_id)
        state["computer_use_task_postcondition_manifest"] = manifest
        self.manager.requests[self.request_id] = state

        self.assertEqual(
            self.resolver.authorize(self.request_id, "com.apple.TextEdit"),
            "com.apple.TextEdit",
        )

    def test_focus_only_manifest_does_not_authorize_ax_content_observation(self):
        focus_manifest = build_task_postcondition_manifest(
            "Focus TextEdit",
            [{"condition": "application_focused", "application_id": "com.apple.TextEdit"}],
        )
        state = self.manager.get(self.request_id)
        state["prompt"] = "Focus TextEdit"
        state["computer_use_task_postcondition_manifest"] = focus_manifest
        self.manager.requests[self.request_id] = state

        with self.assertRaisesRegex(
            ObservationTargetAuthorizationError,
            "task_target_manifest_empty",
        ):
            self.resolver.authorized_application_ids(self.request_id)

    def test_rejects_missing_task_manifest(self):
        self.manager.requests[self.request_id].pop(
            "computer_use_task_postcondition_manifest"
        )
        with self.assertRaisesRegex(
            ObservationTargetAuthorizationError,
            "task_target_manifest_unavailable",
        ):
            self.resolver.authorized_application_ids(self.request_id)

    def test_rejects_manifest_bound_to_a_different_task(self):
        self.manager.requests[self.request_id]["prompt"] = "Observe Safari"
        with self.assertRaisesRegex(
            ObservationTargetAuthorizationError,
            "task_target_manifest_invalid",
        ):
            self.resolver.authorized_application_ids(self.request_id)

    def test_rejects_request_that_is_not_running(self):
        self.manager.update_status(self.request_id, "failed")
        with self.assertRaisesRegex(
            ObservationTargetAuthorizationError,
            "request_not_active_for_observation",
        ):
            self.resolver.authorized_application_ids(self.request_id)

    def test_handler_rejects_out_of_scope_target_before_ax_observation(self):
        observer = MacOSAccessibilityObserver()
        handler = ObservationToolHandler(
            request_state_manager=self.manager,
            observer=observer,
            observation_registry=ObservationSnapshotRegistry(),
            target_authorization=self.resolver,
            result_assembler=_UnusedObservationAssembler(),
        )
        call = ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "observe_application",
            "arguments": {"application_id": "com.apple.Safari"},
            "idempotency_key": "tc:out-of-scope-observation",
        })
        with (
            patch.object(observer, "observe") as observe,
            self.assertRaisesRegex(
                ObservationToolHandlerError,
                "observation_target_not_authorized",
            ),
        ):
            handler(call, {"request_id": self.request_id})
        observe.assert_not_called()

    def test_handler_preserves_non_authorizing_task_manifest_error_code(self):
        self.manager.requests[self.request_id][
            "computer_use_task_postcondition_manifest"
        ] = build_task_postcondition_manifest(self.task)
        observer = MacOSAccessibilityObserver()
        handler = ObservationToolHandler(
            request_state_manager=self.manager,
            observer=observer,
            observation_registry=ObservationSnapshotRegistry(),
            target_authorization=self.resolver,
            result_assembler=_UnusedObservationAssembler(),
        )
        call = ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "observe_application",
            "arguments": {"application_id": "com.apple.TextEdit"},
            "idempotency_key": "tc:unverifiable-task-manifest",
        })
        with (
            patch.object(observer, "observe") as observe,
            self.assertRaises(ObservationToolHandlerError) as raised,
        ):
            handler(call, {"request_id": self.request_id})
        self.assertEqual(
            raised.exception.error_code,
            "task_target_manifest_not_authorizing",
        )
        observe.assert_not_called()

    def test_rejects_request_without_computer_use_admission(self):
        self.manager.requests[self.request_id]["computer_use_enabled"] = False
        with self.assertRaisesRegex(
            ObservationTargetAuthorizationError,
            "request_not_active_for_observation",
        ):
            self.resolver.authorized_application_ids(self.request_id)


if __name__ == "__main__":
    unittest.main()
