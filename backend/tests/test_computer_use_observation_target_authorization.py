import tempfile
import unittest
from pathlib import Path

from agent.computer_use.observation_target_authorization import (
    ObservationTargetAuthorizationError,
    ObservationTargetAuthorizationResolver,
)
from agent.computer_use.session_domain import build_task_postcondition_manifest
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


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
                "condition": "application_running",
                "application_id": "com.apple.TextEdit",
            }],
        )
        self.manager.create(
            self.request_id,
            "provider-local",
            self.task,
            computer_use_enabled=True,
            computer_use_task_postcondition_manifest=manifest,
        )
        self.manager.update_status(self.request_id, "running")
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

    def test_rejects_request_without_computer_use_admission(self):
        self.manager.requests[self.request_id]["computer_use_enabled"] = False
        with self.assertRaisesRegex(
            ObservationTargetAuthorizationError,
            "request_not_active_for_observation",
        ):
            self.resolver.authorized_application_ids(self.request_id)


if __name__ == "__main__":
    unittest.main()
