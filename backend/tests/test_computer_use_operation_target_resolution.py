import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from agent.computer_use.observation_snapshot_registry import ObservationSnapshotRegistry
from agent.computer_use.operation_models import ComputerUseOperation
from agent.computer_use.operation_target_resolution import (
    OperationTargetResolutionError,
    OperationTargetResolver,
)
from agent.computer_use.visual_evidence_store import VisualEvidenceStore
from tests.test_computer_use_visual_evidence_store import _png


def _observation(*, observed_at=None):
    return {
        "schema_version": 1,
        "status": "complete",
        "application_id": "com.example.editor",
        "window_id": "window-1",
        "observed_at": observed_at or datetime.now(timezone.utc).isoformat(),  # noqa: UP017 — retain Python 3.10 compatibility.
        "process_id": 4321,
        "process_instance_id": "4321:1793872800000",
        "elements": [{
            "element_id": "window.0.1",
            "role": "AXButton",
            "label": "Save",
            "value": "",
            "enabled": True,
            "focused": False,
            "editable": False,
            "bounds": {"x": 10.0, "y": 20.0, "width": 80.0, "height": 24.0},
            "ax_identifier": "save-button",
            "identity_stable": True,
        }],
    }


def _operation(*, visual=True):
    proposal = {
        "intent": {"goal": "Save the document", "success_conditions": ["document_saved"]},
        "scope": {
            "application_targets": ["com.example.editor"],
            "allowed_paths": [],
            "allowed_effects": ["ui.click"],
            "allowed_action_types": ["CLICK"],
            "max_action_count": 4,
            "deadline_seconds": 120,
        },
        "action_plan": [{
            "action_type": "CLICK",
            "target": {
                "kind": "semantic_element",
                "role": "AXButton",
                "label": "Save",
                "identifier": "save-button",
            },
        }],
        "content_bindings": [],
        "visual_observation": {
            "local_capture_allowed": visual,
            "remote_provider_disclosure_allowed": False,
        },
    }
    value = ComputerUseOperation.from_proposal(
        proposal, request_id="request-1", conversation_id="c" * 32,
        provider_id="provider-local", model_id="model-local",
        workspace_root_id="workspace-1", policy_version="policy-v1",
    )
    record = {
        "operation_id": value.operation_id, "operation_digest": value.operation_digest,
        "policy_version": value.policy_version, "request_id": value.request_id,
        "conversation_id": value.conversation_id, "provider_id": value.provider_id,
        "model_id": value.model_id, "approval_id": "a" * 32,
        "status": "approved", "envelope": value.to_dict(),
    }
    state = {
        "request_id": "request-1", "computer_use_operation_id": value.operation_id,
        "status": "awaiting_computer_use",
        "computer_use_enabled": True, "provider": "provider-local",
        "computer_use_model_id": "model-local",
    }
    return record, state


class OperationTargetResolutionTests(unittest.TestCase):
    def setUp(self):
        self.observations = ObservationSnapshotRegistry()
        self.visual = VisualEvidenceStore()
        self.resolver = OperationTargetResolver(self.observations, self.visual)
        self.operation, self.state = _operation()

    def tearDown(self):
        self.visual.clear_request("request-1")
        self.observations.clear_request("request-1")

    def _put_visual(self, image, **kwargs):
        claimed = self.visual.claim_capture_attempt(
            operation_id=kwargs["operation_id"],
            approval_id=kwargs["approval_id"],
            request_id=kwargs["request_id"],
            conversation_id=kwargs["conversation_id"],
            operation_digest=kwargs["operation_digest"],
            application_id=kwargs["application_id"],
            retention_seconds=kwargs["retention_seconds"],
        )
        self.assertTrue(claimed)
        return self.visual.put(image, **kwargs)

    def test_semantic_target_is_bound_to_operation_and_live_revalidation(self):
        ref = self.observations.register(
            request_id="request-1", observation=_observation()
        )
        target = self.resolver.resolve_semantic_target(
            operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, observation_ref=ref,
            application_id="com.example.editor", window_id="window-1",
            element_id="window.0.1",
        )
        self.assertTrue(self.resolver.matches_approved_semantic_selector(
            self.operation,
            sequence=1,
            action_type="CLICK",
            target=target,
        ))
        self.assertFalse(self.resolver.matches_approved_semantic_selector(
            self.operation,
            sequence=2,
            action_type="CLICK",
            target=target,
        ))
        self.assertTrue(target.binding_ref.startswith("semantic-target:v1:"))
        self.assertTrue(self.resolver.revalidate_semantic_target(
            target, operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, live_revalidator=lambda binding: True,
        ))
        self.assertFalse(self.resolver.revalidate_semantic_target(
            target, operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, live_revalidator=lambda binding: False,
        ))
        forged_target = replace(target, binding_ref="semantic-target:v1:" + "0" * 64)
        self.assertFalse(self.resolver.revalidate_semantic_target(
            forged_target, operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, live_revalidator=lambda binding: True,
        ))
        wrong_operation_state = dict(self.state, computer_use_operation_id="f" * 32)
        self.assertFalse(self.resolver.revalidate_semantic_target(
            target, operation_record=self.operation, request_state=wrong_operation_state,
            conversation_id="c" * 32, live_revalidator=lambda binding: True,
        ))
        rejected_state = dict(self.state, status="cancelled")
        self.assertFalse(self.resolver.revalidate_semantic_target(
            target, operation_record=self.operation, request_state=rejected_state,
            conversation_id="c" * 32, live_revalidator=lambda binding: True,
        ))

    def test_semantic_target_rejects_stale_observation_even_if_just_registered(self):
        stale = (datetime.now(timezone.utc) - timedelta(seconds=45)).isoformat()  # noqa: UP017 — retain Python 3.10 compatibility.
        ref = self.observations.register(
            request_id="request-1", observation=_observation(observed_at=stale)
        )
        with self.assertRaisesRegex(OperationTargetResolutionError, "stale_or_ambiguous"):
            self.resolver.resolve_semantic_target(
                operation_record=self.operation, request_state=self.state,
                conversation_id="c" * 32, observation_ref=ref,
                application_id="com.example.editor", window_id="window-1",
                element_id="window.0.1",
            )

    def test_semantic_target_rejects_other_application_or_tampered_operation(self):
        ref = self.observations.register(request_id="request-1", observation=_observation())
        with self.assertRaises(OperationTargetResolutionError):
            self.resolver.resolve_semantic_target(
                operation_record=self.operation, request_state=self.state,
                conversation_id="c" * 32, observation_ref=ref,
                application_id="com.example.other", window_id="window-1",
                element_id="window.0.1",
            )
        tampered = dict(self.operation)
        tampered["envelope"] = dict(self.operation["envelope"])
        tampered["envelope"]["intent"] = dict(tampered["envelope"]["intent"], goal="tampered")
        with self.assertRaisesRegex(OperationTargetResolutionError, "digest_invalid"):
            self.resolver.resolve_semantic_target(
                operation_record=tampered, request_state=self.state,
                conversation_id="c" * 32, observation_ref=ref,
                application_id="com.example.editor", window_id="window-1",
                element_id="window.0.1",
            )

    def test_visual_target_is_bound_to_exact_evidence_and_pixel_bounds(self):
        metadata = self._put_visual(
            _png(100, 80), operation_id=self.operation["operation_id"],
            approval_id=self.operation["approval_id"], request_id="request-1",
            conversation_id="c" * 32, operation_digest=self.operation["operation_digest"],
            application_id="com.example.editor", window_id=42, window_frame={"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0}, retention_seconds=30,
        )
        target = self.resolver.resolve_visual_target(
            operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, evidence_ref=metadata["reference"],
            application_id="com.example.editor", window_id=42, x_pixel=99, y_pixel=79,
        )
        self.assertEqual((target.image_width, target.image_height), (100, 80))
        self.assertEqual(target.window_frame, {
            "x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0,
        })
        self.assertTrue(target.binding_ref.startswith("visual-target:v1:"))
        self.assertTrue(self.resolver.revalidate_visual_target(
            target, operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, live_window_revalidator=lambda app, win: True,
        ))
        self.assertFalse(self.resolver.revalidate_visual_target(
            target, operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, live_window_revalidator=lambda app, win: False,
        ))
        forged_target = replace(target, x_pixel=100)
        self.assertFalse(self.resolver.revalidate_visual_target(
            forged_target, operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, live_window_revalidator=lambda app, win: True,
        ))
        with self.assertRaisesRegex(OperationTargetResolutionError, "out_of_bounds"):
            self.resolver.resolve_visual_target(
                operation_record=self.operation, request_state=self.state,
                conversation_id="c" * 32, evidence_ref=metadata["reference"],
                application_id="com.example.editor", window_id=42, x_pixel=100, y_pixel=79,
            )

    def test_visual_target_binds_explicit_retina_scale_display_origin_and_normalized_point(self):
        metadata = self._put_visual(
            _png(200, 160), operation_id=self.operation["operation_id"],
            approval_id=self.operation["approval_id"], request_id="request-1",
            conversation_id="c" * 32, operation_digest=self.operation["operation_digest"],
            application_id="com.example.editor", window_id=42,
            window_frame={"x": -1440.0, "y": 24.0, "width": 800.0, "height": 640.0},
            retention_seconds=30,
        )
        target = self.resolver.resolve_visual_target(
            operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, evidence_ref=metadata["reference"],
            application_id="com.example.editor", window_id=42, x_pixel=99, y_pixel=79,
        )
        self.assertEqual(target.coordinate_space_version, "macos-cg-global-top-left.v1")
        self.assertEqual(target.display_origin, {"x": -1440.0, "y": 24.0})
        self.assertEqual(target.backing_scale_x, 0.25)
        self.assertEqual(target.backing_scale_y, 0.25)
        self.assertEqual(target.normalized_x, 99.5 / 200)
        self.assertEqual(target.normalized_y, 79.5 / 160)
        self.assertTrue(self.resolver.revalidate_visual_target(
            target, operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, live_window_revalidator=lambda app, win: True,
        ))
        self.assertFalse(self.resolver.revalidate_visual_target(
            replace(target, display_origin={"x": 0.0, "y": 24.0}),
            operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32,
            live_window_revalidator=lambda app, win: self.fail("dispatch must not occur"),
        ))
        self.assertFalse(self.resolver.revalidate_visual_target(
            replace(target, backing_scale_x=2.0),
            operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32,
            live_window_revalidator=lambda app, win: self.fail("dispatch must not occur"),
        ))
        malformed_frames = (
            {"x": -1440.0, "y": 24.0, "width": 0.0, "height": 640.0},
            {"x": -1440.0, "y": 24.0, "width": 800.0},
            {"x": float("nan"), "y": 24.0, "width": 800.0, "height": 640.0},
            {"x": -1440.0, "y": 24.0, "width": "800", "height": 640.0},
        )
        for malformed_frame in malformed_frames:
            with self.subTest(window_frame=malformed_frame):
                self.assertFalse(self.resolver.revalidate_visual_target(
                    replace(target, window_frame=malformed_frame),
                    operation_record=self.operation, request_state=self.state,
                    conversation_id="c" * 32,
                    live_window_revalidator=lambda app, win: self.fail("dispatch must not occur"),
                ))

    def test_visual_target_rejects_capture_frame_mutation_before_live_dispatch(self):
        metadata = self._put_visual(
            _png(100, 80), operation_id=self.operation["operation_id"],
            approval_id=self.operation["approval_id"], request_id="request-1",
            conversation_id="c" * 32, operation_digest=self.operation["operation_digest"],
            application_id="com.example.editor", window_id=42,
            window_frame={"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0},
            retention_seconds=30,
        )
        target = self.resolver.resolve_visual_target(
            operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, evidence_ref=metadata["reference"],
            application_id="com.example.editor", window_id=42, x_pixel=50, y_pixel=40,
        )
        self.visual._entries[metadata["reference"]]["window_frame"]["x"] = 11.0
        self.assertFalse(self.resolver.revalidate_visual_target(
            target, operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32,
            live_window_revalidator=lambda app, win: self.fail("dispatch must not occur"),
        ))

    def test_visual_target_rejects_foreign_evidence_and_unapproved_visual_scope(self):
        metadata = self._put_visual(
            _png(), operation_id="z" * 32, approval_id="b" * 32,
            request_id="request-1", conversation_id="c" * 32,
            operation_digest="e" * 64, application_id="com.example.editor",
            window_id=42, window_frame={"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0}, retention_seconds=30,
        )
        with self.assertRaises(OperationTargetResolutionError):
            self.resolver.resolve_visual_target(
                operation_record=self.operation, request_state=self.state,
                conversation_id="c" * 32, evidence_ref=metadata["reference"],
                application_id="com.example.editor", window_id=42, x_pixel=0, y_pixel=0,
            )
        no_visual, state = _operation(visual=False)
        with self.assertRaisesRegex(OperationTargetResolutionError, "not_authorized"):
            self.resolver.resolve_visual_target(
                operation_record=no_visual, request_state=state,
                conversation_id="c" * 32, evidence_ref=metadata["reference"],
                application_id="com.example.editor", window_id=42, x_pixel=0, y_pixel=0,
            )


    def test_visual_click_maps_to_one_ax_checkbox_in_the_exact_operation_snapshot(self):
        observation = _observation()
        observation["elements"] = [{
            "element_id": "consent-checkbox",
            "role": "AXCheckBox",
            "label": "Enable feature",
            "value": "false",
            "enabled": True,
            "focused": False,
            "editable": False,
            "bounds": {"x": 20.0, "y": 30.0, "width": 18.0, "height": 18.0},
            "ax_identifier": "consent-checkbox",
            "identity_stable": True,
        }]
        observation_ref = self.observations.register(
            request_id="request-1", observation=observation,
        )
        metadata = self._put_visual(
            _png(100, 80), operation_id=self.operation["operation_id"],
            approval_id=self.operation["approval_id"], request_id="request-1",
            conversation_id="c" * 32, operation_digest=self.operation["operation_digest"],
            application_id="com.example.editor", window_id=42, window_frame={"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0}, retention_seconds=30,
        )
        target = self.resolver.resolve_visual_target(
            operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, evidence_ref=metadata["reference"],
            application_id="com.example.editor", window_id=42,
            x_pixel=50, y_pixel=40, observation_ref=observation_ref,
            ax_window_id="window-1",
        )
        self.assertEqual(target.process_id, 4321)
        self.assertEqual(target.process_instance_id, "4321:1793872800000")
        self.assertTrue(self.resolver.revalidate_visual_target(
            target, operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, live_window_revalidator=lambda app, win: True,
        ))
        locator = self.resolver.bind_visual_click_target(
            target, process_id=4321,
            native_ax_target={
                "ax_identifier": "consent-checkbox", "role": "AXCheckBox",
                "label": "Enable feature", "value": "false",
                "ax_window_id": "window-1",
            },
            approved_selector={
                "kind": "visual_point", "role": "AXCheckBox",
                "label": "Enable feature", "identifier": "consent-checkbox",
            },
        )
        self.assertEqual(locator["element_id"], "consent-checkbox")
        self.assertEqual(locator["process_id"], 4321)
        self.assertEqual(locator["ax_identifier"], "consent-checkbox")
        with self.assertRaisesRegex(
            OperationTargetResolutionError,
            "does_not_match_approved_selector",
        ):
            self.resolver.bind_visual_click_target(
                target, process_id=4321,
                native_ax_target={
                    "ax_identifier": "consent-checkbox", "role": "AXCheckBox",
                    "label": "Enable feature", "value": "false",
                    "ax_window_id": "window-1",
                },
                approved_selector={
                    "kind": "visual_point", "role": "AXCheckBox",
                    "label": "Other feature", "identifier": "consent-checkbox",
                },
            )

    def test_visual_click_rejects_duplicate_or_mismatched_ax_identity(self):
        observation = _observation()
        observation["elements"] = [
            {
                "element_id": "checkbox-one", "role": "AXCheckBox",
                "label": "Enable feature", "value": "false", "enabled": True,
                "focused": False, "editable": False,
                "bounds": {"x": 10.0, "y": 10.0, "width": 18.0, "height": 18.0},
                "ax_identifier": "duplicate-id", "identity_stable": True,
            },
            {
                "element_id": "checkbox-two", "role": "AXCheckBox",
                "label": "Other feature", "value": "false", "enabled": True,
                "focused": False, "editable": False,
                "bounds": {"x": 40.0, "y": 10.0, "width": 18.0, "height": 18.0},
                "ax_identifier": "duplicate-id", "identity_stable": True,
            },
        ]
        observation_ref = self.observations.register(
            request_id="request-1", observation=observation,
        )
        metadata = self._put_visual(
            _png(100, 80), operation_id=self.operation["operation_id"],
            approval_id=self.operation["approval_id"], request_id="request-1",
            conversation_id="c" * 32, operation_digest=self.operation["operation_digest"],
            application_id="com.example.editor", window_id=42, window_frame={"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0}, retention_seconds=30,
        )
        target = self.resolver.resolve_visual_target(
            operation_record=self.operation, request_state=self.state,
            conversation_id="c" * 32, evidence_ref=metadata["reference"],
            application_id="com.example.editor", window_id=42,
            x_pixel=50, y_pixel=40, observation_ref=observation_ref,
            ax_window_id="window-1",
        )
        with self.assertRaisesRegex(OperationTargetResolutionError, "identifier_ambiguous"):
            self.resolver.bind_visual_click_target(
                target, process_id=4321,
                native_ax_target={
                    "ax_identifier": "duplicate-id", "role": "AXCheckBox",
                    "label": "Enable feature", "value": "false",
                    "ax_window_id": "window-1",
                },
            )
        with self.assertRaisesRegex(OperationTargetResolutionError, "binding_mismatch"):
            self.resolver.bind_visual_click_target(
                target, process_id=9999,
                native_ax_target={
                    "ax_identifier": "unique-id", "role": "AXCheckBox",
                    "label": "Enable feature", "value": "false",
                    "ax_window_id": "window-1",
                },
            )


if __name__ == "__main__":
    unittest.main()
