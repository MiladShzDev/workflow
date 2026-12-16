import unittest

from agent.actions.models import ActionRequest
from agent.computer_use.action_descriptor_builder import (
    DEFAULT_ACTION_INTENT_GUARDS,
    ActionDescriptorBuildError,
    build_trusted_operation_action_descriptor,
)
from agent.computer_use.action_descriptor_catalogue import (
    BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
    BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
)
from agent.computer_use.operation_models import ComputerUseOperation


class _Engine:
    policy_version = "policy-v1"
    allowed_operation_action_types = frozenset({
        "LAUNCH_APPLICATION", "FOCUS_APPLICATION", "CLICK", "PRESS_KEY", "TYPE_TEXT",
    })
    operation_capabilities = ("ui.application.control", "ui.native.input")
    operation_risk_classes = ("low", "medium")
    supports_cancellation = True

    def validate_proposal_request(self, request):
        return None


def _operation(*, target="Calculator", action="LAUNCH_APPLICATION",
               effect="application.launch", postcondition="application_running",
               policy_version="policy-v1", content_bindings=None,
               max_action_count=4, allowed_action_types=None, allowed_effects=None,
               success_conditions=None, visual=False, visual_point=None):
    proposal = {
        "intent": {
            "goal": "Open the requested application",
            "success_conditions": success_conditions or [postcondition],
        },
        "scope": {
            "application_targets": [target],
            "allowed_paths": [],
            "allowed_effects": allowed_effects or [effect],
            "allowed_action_types": allowed_action_types or [action],
            "max_action_count": max_action_count,
            "deadline_seconds": 120,
        },
        "action_plan": [
            {
                "action_type": action_type,
                "target": (
                    {"kind": "application", "application_id": target}
                    if action_type in {"LAUNCH_APPLICATION", "FOCUS_APPLICATION"}
                    else {
                        **visual_point,
                        "kind": "visual_point",
                    }
                    if action_type == "CLICK" and visual_point is not None
                    else {
                        "kind": "semantic_element",
                        "role": {
                            "CLICK": "AXCheckBox",
                            "PRESS_KEY": "AXTextField",
                            "TYPE_TEXT": "AXTextField",
                        }[action_type],
                        "label": "Target control",
                        "identifier": "target-control",
                    }
                ),
            }
            for action_type in (allowed_action_types or [action])
        ],
        "content_bindings": content_bindings or [],
        "visual_observation": {
            "local_capture_allowed": visual,
            "remote_provider_disclosure_allowed": False,
        },
    }
    value = ComputerUseOperation.from_proposal(
        proposal,
        request_id="request-1",
        conversation_id="c" * 32,
        provider_id="provider-local",
        model_id="model-local",
        workspace_root_id="workspace-1",
        policy_version=policy_version,
    )
    return {
        "operation_id": value.operation_id,
        "approval_id": "f" * 32,
        "operation_digest": value.operation_digest,
        "policy_version": value.policy_version,
        "request_id": value.request_id,
        "conversation_id": value.conversation_id,
        "provider_id": value.provider_id,
        "model_id": value.model_id,
        "status": "approved",
        "envelope": value.to_dict(),
    }


def _request(action="launch_application", target="Calculator", **extra):
    return ActionRequest(
        name="computer_use",
        parameters={
            "action": action,
            "parameters": {"application": target, **extra},
            "timeout_seconds": 30,
            "destructive": False,
            "confirmation_required": False,
        },
    )


def _request_state(prompt="User: open Calculator"):
    return {
        "request_id": "request-1",
        "provider": "provider-local",
        "computer_use_model_id": "model-local",
        "computer_use_enabled": True,
        "status": "awaiting_computer_use",
        "prompt": prompt,
    }


class TrustedActionDescriptorBuilderTests(unittest.TestCase):
    def build(self, action=None, operation=None, request_state=None, engine=None,
              conversation_id=None, catalogue=None, native_input=None):
        kwargs = {}
        if catalogue is not None:
            kwargs["catalogue"] = catalogue
        if native_input is not None:
            kwargs["native_input"] = native_input
        operation_record = operation or _operation()
        state = request_state or _request_state()
        state.setdefault("computer_use_operation_id", operation_record["operation_id"])
        return build_trusted_operation_action_descriptor(
            action or _request(),
            operation_record=operation_record,
            request_state=state,
            conversation_id=conversation_id or "c" * 32,
            engine=engine or _Engine(),
            **kwargs,
        )

    def test_launch_descriptor_is_backend_derived_and_bound_to_operation(self):
        descriptor = self.build()
        stored = descriptor.to_store_dict()
        self.assertEqual(stored["action_type"], "LAUNCH_APPLICATION")
        self.assertEqual(stored["effect"], "application.launch")
        self.assertEqual(stored["parameters"], {"application": "Calculator"})
        self.assertIsNone(stored["content_binding_ref"])
        self.assertEqual(stored["postconditions"], ["application_running"])
        self.assertTrue(stored["target_binding_ref"].startswith("application-target:v1:"))
        self.assertEqual(len(stored["target_binding_ref"]), len("application-target:v1:") + 64)

    def test_focus_descriptor_requires_focus_intent_and_exact_scope(self):
        descriptor = self.build(
            action=_request("focus_application", "TextEdit"),
            operation=_operation(
                target="TextEdit", action="FOCUS_APPLICATION",
                effect="application.focus", postcondition="application_focused",
            ),
            request_state=_request_state("User: focus TextEdit"),
        )
        self.assertEqual(descriptor.effect, "application.focus")
        self.assertEqual(descriptor.postconditions, ("application_focused",))

    def test_descriptor_target_reference_is_operation_bound_and_strategy_versioned(self):
        descriptor = self.build()
        self.assertTrue(descriptor.target_binding_ref.startswith("application-target:v1:"))
        self.assertEqual(len(descriptor.target_binding_ref), len("application-target:v1:") + 64)
        self.assertEqual(
            descriptor.preconditions,
            ("request_active", "effective_policy_allows_action", "operation_approval_bound_to_digest"),
        )

    def test_executing_operation_can_build_next_sequential_action(self):
        operation = _operation()
        operation["status"] = "executing"
        descriptor = self.build(operation=operation)
        self.assertEqual(descriptor.action_type, "LAUNCH_APPLICATION")

    def test_unapproved_operation_is_rejected(self):
        operation = _operation()
        operation["status"] = "awaiting_user_approval"
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=operation)

    def test_digest_bound_operation_requires_persisted_approval_identity(self):
        operation = _operation()
        operation.pop("approval_id")
        with self.assertRaisesRegex(ActionDescriptorBuildError, "operation_approval_binding_missing"):
            self.build(operation=operation)

    def test_operation_digest_tampering_is_rejected(self):
        operation = _operation()
        operation["envelope"]["intent"]["goal"] = "tampered"
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=operation)

    def test_policy_drift_is_rejected(self):
        engine = _Engine()
        engine.policy_version = "different-policy"
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(engine=engine)

    def test_request_identity_or_lifecycle_mismatch_is_rejected(self):
        state = _request_state()
        state["provider"] = "provider-other"
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(request_state=state)
        state = _request_state()
        state["status"] = "cancelled"
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(request_state=state)

    def test_conversation_binding_mismatch_is_rejected(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(conversation_id="d" * 32)

    def test_action_outside_operation_effect_action_or_target_scope_is_rejected(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=_operation(effect="application.close"))
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=_operation(target="TextEdit"))
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=_operation(action="FOCUS_APPLICATION"))

    def test_missing_canonical_success_condition_is_rejected(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=_operation(postcondition="some other condition"))

    def test_digest_bound_user_approval_replaces_action_intent_regex(self):
        descriptor = self.build(request_state=_request_state("User: open TextEdit"))
        self.assertEqual(descriptor.action_type, "LAUNCH_APPLICATION")
        self.assertIn("operation_approval_bound_to_digest", descriptor.preconditions)

    def test_provider_cannot_inject_descriptor_or_parameter_metadata(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=_request(effect="application.close"))
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=ActionRequest(
                name="computer_use",
                parameters={
                    "action": "launch_application",
                    "parameters": {"application": "Calculator"},
                    "timeout_seconds": 30,
                    "destructive": False,
                    "confirmation_required": False,
                    "effect": "application.close",
                },
            ))

    def test_unmapped_action_and_invalid_action_protocol_fail_closed(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=_request("click", "Calculator"))
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=ActionRequest(name="computer_use", parameters={}))

    def test_batch7_click_descriptor_binds_semantic_target_and_intent(self):
        locator = {"observation_ref": "obs-1", "application_id": "com.apple.textedit", "window_id": "Document", "element_id": "checkbox-1"}
        action = ActionRequest(name="computer_use", parameters={"action": "click", "parameters": {"target": locator}, "timeout_seconds": 15, "destructive": False, "confirmation_required": False})
        descriptor = self.build(action=action, operation=_operation(target="com.apple.textedit", action="CLICK", effect="ui.checkbox.toggle", postcondition="checkbox_state_toggled"), request_state=_request_state("User: Open TextEdit and click the checkbox"), catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)
        self.assertEqual(descriptor.parameters, {"target": locator})
        self.assertEqual(descriptor.effect, "ui.checkbox.toggle")
        self.assertTrue(descriptor.target_binding_ref.startswith("operation-target:v1:"))
        self.assertTrue(DEFAULT_ACTION_INTENT_GUARDS.matches("proposal_matches_semantic_click_intent", "User: Open TextEdit and click the checkbox", locator))

    def test_visual_click_candidate_requires_visual_adapter_and_operation_visual_scope(self):
        from types import SimpleNamespace

        locator = {
            "evidence_ref": "visual-evidence-ref",
            "observation_ref": "observation-ref",
            "application_id": "com.apple.textedit",
            "window_id": 42,
            "ax_window_id": "Document",
            "image_width": 100,
            "image_height": 80,
            "window_frame": {"x": 10, "y": 20, "width": 800, "height": 600},
            "x_pixel": 20,
            "y_pixel": 30,
        }
        action = ActionRequest(name="computer_use", parameters={
            "action": "click", "parameters": {"target": locator},
            "timeout_seconds": 15, "destructive": False,
            "confirmation_required": False,
        })
        operation = _operation(
            target="com.apple.textedit", action="CLICK",
            effect="ui.checkbox.toggle", postcondition="checkbox_state_toggled",
            visual=True,
            visual_point={
                "application_id": "com.apple.textedit", "window_id": 42,
                "ax_window_id": "Document", "image_width": 100,
                "image_height": 80,
                "window_frame": {"x": 10, "y": 20, "width": 800, "height": 600},
                "x_pixel": 20, "y_pixel": 30, "role": "AXCheckBox",
                "label": "Enable feature", "identifier": "feature-checkbox",
            },
        )
        native_input = SimpleNamespace(
            operation_capabilities=("ui.native.input",),
            operation_risk_classes=("medium",),
            click_for_operation=lambda *args, **kwargs: None,
            click_visual_for_operation=lambda *args, **kwargs: None,
            press_key_for_operation=lambda *args, **kwargs: None,
            type_text_for_operation=lambda *args, **kwargs: None,
        )
        descriptor = self.build(
            action=action, operation=operation,
            request_state=_request_state("User: Open TextEdit and click the checkbox"),
            catalogue=BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
            native_input=native_input,
        )
        self.assertEqual(descriptor.action_type, "CLICK")
        self.assertEqual(descriptor.postconditions, ("checkbox_state_toggled",))
        self.assertTrue(descriptor.target_binding_ref.startswith("operation-target:v1:"))
        changed_target = {**locator, "x_pixel": 21}
        changed_action = ActionRequest(name="computer_use", parameters={
            "action": "click", "parameters": {"target": changed_target},
            "timeout_seconds": 15, "destructive": False,
            "confirmation_required": False,
        })
        with self.assertRaisesRegex(
            ActionDescriptorBuildError,
            "visual_click_target_not_bound_to_approved_action_plan",
        ):
            self.build(
                action=changed_action, operation=operation,
                request_state=_request_state("User: Open TextEdit and click the checkbox"),
                catalogue=BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
                native_input=native_input,
            )

        with self.assertRaisesRegex(ActionDescriptorBuildError, "visual_click_adapter_unavailable"):
            self.build(
                action=action, operation=operation,
                request_state=_request_state("User: Open TextEdit and click the checkbox"),
                catalogue=BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
                native_input=SimpleNamespace(
                    operation_capabilities=("ui.native.input",),
                    operation_risk_classes=("medium",),
                    click_for_operation=lambda *args, **kwargs: None,
                    press_key_for_operation=lambda *args, **kwargs: None,
                    type_text_for_operation=lambda *args, **kwargs: None,
                ),
            )

    def test_batch7_tab_descriptor_uses_operation_approval_not_intent_regex(self):
        locator = {"observation_ref": "obs-1", "application_id": "com.apple.textedit", "window_id": "Document", "element_id": "field-1"}
        action = ActionRequest(name="computer_use", parameters={"action": "press_key", "parameters": {"target": locator, "key": "tab"}, "timeout_seconds": 15, "destructive": False, "confirmation_required": False})
        operation = _operation(target="com.apple.textedit", action="PRESS_KEY", effect="ui.press_key.tab", postcondition="focus_moved_to_other_control")
        descriptor = self.build(action=action, operation=operation, request_state=_request_state("User: press Tab in TextEdit"), catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)
        self.assertEqual(descriptor.parameters, {"target": locator, "key": "tab"})
        mismatched_prompt_descriptor = self.build(
            action=action,
            operation=operation,
            request_state=_request_state("User: press Return in TextEdit"),
            catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )
        self.assertEqual(mismatched_prompt_descriptor.parameters, descriptor.parameters)

    def test_batch7_type_text_supports_composite_operation_with_exact_content_binding(self):
        locator = {"observation_ref": "obs-1", "application_id": "com.apple.textedit", "window_id": "Document", "element_id": "field-1"}
        binding = {"content_id": "payload-ref", "media_type": "text/plain", "encoding": "utf-8", "byte_length": 5, "sha256": "c" * 64, "binding_mode": "exact"}
        action = ActionRequest(name="computer_use", parameters={"action": "type_text", "parameters": locator, "timeout_seconds": 15, "destructive": False, "confirmation_required": False})
        operation = _operation(target="com.apple.textedit", action="TYPE_TEXT", effect="ui.type_text", postcondition="target_contains_approved_text", content_bindings=[binding], max_action_count=1)
        descriptor = self.build(action=action, operation=operation, request_state=_request_state("User: Open TextEdit and type hello"), catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)
        self.assertEqual(descriptor.parameters, locator)
        self.assertTrue(descriptor.target_binding_ref.startswith("operation-target:v1:"))
        mixed = _operation(target="com.apple.textedit", action="TYPE_TEXT", effect="ui.type_text", postcondition="target_contains_approved_text", content_bindings=[binding], max_action_count=3, allowed_action_types=["LAUNCH_APPLICATION", "FOCUS_APPLICATION", "TYPE_TEXT"], allowed_effects=["application.launch", "application.focus", "ui.type_text"], success_conditions=["application_running", "application_focused", "target_contains_approved_text"])
        descriptor = self.build(action=action, operation=mixed, request_state=_request_state("User: Open TextEdit and type hello"), catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)
        self.assertEqual(descriptor.action_type, "TYPE_TEXT")
        insufficient_limit = _operation(target="com.apple.textedit", action="TYPE_TEXT", effect="ui.type_text", postcondition="target_contains_approved_text", content_bindings=[binding], max_action_count=1, allowed_action_types=["LAUNCH_APPLICATION", "TYPE_TEXT"], allowed_effects=["application.launch", "ui.type_text"], success_conditions=["application_running", "target_contains_approved_text"])
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=action, operation=insufficient_limit, request_state=_request_state("User: Open TextEdit and type hello"), catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)

    def test_batch7_descriptor_enforces_native_input_timeout_ceiling(self):
        locator = {"observation_ref": "obs-1", "application_id": "com.apple.textedit", "window_id": "Document", "element_id": "checkbox-1"}
        action = ActionRequest(name="computer_use", parameters={"action": "click", "parameters": {"target": locator}, "timeout_seconds": 16, "destructive": False, "confirmation_required": False})
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=action, operation=_operation(target="com.apple.textedit", action="CLICK", effect="ui.checkbox.toggle", postcondition="checkbox_state_toggled"), request_state=_request_state("User: Open TextEdit and click the checkbox"), catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)

    def test_batch7_descriptor_rejects_missing_native_capability_or_cancellation(self):
        locator = {"observation_ref": "obs-1", "application_id": "com.apple.textedit", "window_id": "Document", "element_id": "checkbox-1"}
        action = ActionRequest(name="computer_use", parameters={"action": "click", "parameters": {"target": locator}, "timeout_seconds": 15, "destructive": False, "confirmation_required": False})
        operation = _operation(target="com.apple.textedit", action="CLICK", effect="ui.checkbox.toggle", postcondition="checkbox_state_toggled")
        engine = _Engine()
        engine.operation_capabilities = ("ui.application.control",)
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=action, operation=operation, request_state=_request_state("User: Open TextEdit and click the checkbox"), engine=engine, catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)
        engine = _Engine()
        engine.supports_cancellation = False
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=action, operation=operation, request_state=_request_state("User: Open TextEdit and click the checkbox"), engine=engine, catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)


    def test_batch7_native_capability_is_composed_from_trusted_adapter_not_engine_policy(self):
        from types import SimpleNamespace

        locator = {
            "observation_ref": "obs-1", "application_id": "com.apple.textedit",
            "window_id": "Document", "element_id": "checkbox-1",
        }
        action = ActionRequest(name="computer_use", parameters={
            "action": "click", "parameters": {"target": locator},
            "timeout_seconds": 15, "destructive": False, "confirmation_required": False,
        })
        operation = _operation(
            target="com.apple.textedit", action="CLICK", effect="ui.checkbox.toggle",
            postcondition="checkbox_state_toggled",
        )
        engine = _Engine()
        engine.operation_capabilities = ("ui.application.control",)
        engine.operation_risk_classes = ("low",)
        native_input = SimpleNamespace(
            operation_capabilities=("ui.native.input",),
            operation_risk_classes=("medium",),
            click_for_operation=lambda *args, **kwargs: None,
            press_key_for_operation=lambda *args, **kwargs: None,
            type_text_for_operation=lambda *args, **kwargs: None,
        )
        with self.assertRaisesRegex(ActionDescriptorBuildError, "action_runtime_capability_or_cancellation_unavailable"):
            self.build(
                action=action, operation=operation,
                request_state=_request_state("User: Open TextEdit and click the checkbox"),
                engine=engine, catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
            )
        descriptor = self.build(
            action=action, operation=operation,
            request_state=_request_state("User: Open TextEdit and click the checkbox"),
            engine=engine, native_input=native_input,
            catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )
        self.assertEqual(descriptor.action_type, "CLICK")
        self.assertNotIn("ui.native.input", engine.operation_capabilities)
        self.assertEqual(engine.operation_capabilities, ("ui.application.control",))
        self.assertEqual(engine.operation_risk_classes, ("low",))

    def test_descriptor_projection_is_defensive(self):
        descriptor = self.build()
        projected = descriptor.to_store_dict()
        projected["parameters"]["application"] = "Other"
        projected["postconditions"].append("provider_claim")
        self.assertEqual(descriptor.parameters, {"application": "Calculator"})
        self.assertEqual(descriptor.postconditions, ("application_running",))


if __name__ == "__main__":
    unittest.main()
