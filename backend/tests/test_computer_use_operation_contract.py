import unittest
from unittest.mock import patch

from agent.computer_use.operation_models import (
    ComputerUseOperation,
    OperationValidationError,
)


def proposal():
    return {
        "intent": {"goal": "Create one approved source file", "success_conditions": ["File exists", "Content digest matches"]},
        "scope": {
            "application_targets": ["com.example.editor"],
            "allowed_paths": ["src/main.py"],
            "allowed_effects": ["create_file", "write_exact_content"],
            "allowed_action_types": ["FOCUS_APPLICATION", "TYPE_TEXT"],
            "max_action_count": 8, "deadline_seconds": 180,
        },
        "action_plan": [
            {"action_type": "FOCUS_APPLICATION", "target": {
                "kind": "application", "application_id": "com.example.editor",
            }},
            {"action_type": "TYPE_TEXT", "target": {
                "kind": "semantic_element", "role": "AXTextField",
                "label": "Document", "identifier": "document-body",
            }},
        ],
        "content_bindings": [{
            "content_id": "source-1", "media_type": "text/x-python", "encoding": "utf-8",
            "byte_length": 12, "sha256": "a" * 64, "binding_mode": "exact",
        }],
        "visual_observation": {"local_capture_allowed": False, "remote_provider_disclosure_allowed": False},
    }


def build(value=None, **identity):
    args = {
        "request_id": "request-1", "conversation_id": "conversation-1",
        "provider_id": "provider-local", "model_id": "model.gguf",
        "workspace_root_id": "workspace-1", "policy_version": "policy-v1",
    }
    args.update(identity)
    return ComputerUseOperation.from_proposal(value or proposal(), **args)


class ComputerUseOperationContractTests(unittest.TestCase):
    def test_canonical_digest_is_stable_for_mapping_order(self):
        second_value = proposal()
        second_value["scope"] = dict(reversed(list(second_value["scope"].items())))
        # Each Operation gets a fresh Backend-owned ID. Hold that identity
        # constant here so this test isolates canonical mapping-order behavior.
        with patch("agent.computer_use.operation_models.secrets.token_hex", return_value="a" * 32):
            first = build()
            second = build(second_value)
        self.assertEqual(first.operation_id, second.operation_id)
        self.assertEqual(first.to_dict(), second.to_dict())
        self.assertEqual(first.operation_digest, second.operation_digest)

    def test_provider_cannot_supply_backend_owned_fields(self):
        value = proposal()
        value["operation_id"] = "f" * 32
        with self.assertRaises(OperationValidationError):
            build(value)

    def test_workspace_identity_and_provider_binding_are_backend_owned(self):
        op = build(workspace_root_id="trusted-workspace")
        envelope = op.to_dict()
        self.assertEqual(envelope["scope"]["workspace_root_id"], "trusted-workspace")
        self.assertEqual(envelope["provider_binding"], {"provider_id": "provider-local", "model_id": "model.gguf"})

    def test_operation_rejects_multiple_application_targets_even_with_exact_action_plan(self):
        value = proposal()
        value["scope"]["application_targets"].append("com.example.other")
        with self.assertRaisesRegex(OperationValidationError, "exactly one application"):
            build(value)

    def test_path_traversal_absolute_and_backslash_paths_are_rejected(self):
        for path in ("../escape.py", "/tmp/escape.py", "src/../escape.py", "src\\escape.py"):
            with self.subTest(path=path):
                value = proposal()
                value["scope"]["allowed_paths"] = [path]
                with self.assertRaises(OperationValidationError):
                    build(value)

    def test_remote_provider_visual_disclosure_is_rejected(self):
        value = proposal()
        value["visual_observation"]["remote_provider_disclosure_allowed"] = True
        with self.assertRaises(OperationValidationError):
            build(value)

    def test_digest_is_bound_to_policy_version(self):
        op = build()
        self.assertTrue(ComputerUseOperation.verify_digest(op.to_dict(), policy_version="policy-v1", expected_digest=op.operation_digest))
        self.assertFalse(ComputerUseOperation.verify_digest(op.to_dict(), policy_version="policy-v2", expected_digest=op.operation_digest))

    def test_digest_binds_exact_ordered_action_targets(self):
        operation = build()
        envelope = operation.to_dict()
        envelope["action_plan"][1]["target"]["label"] = "Different field"
        self.assertFalse(ComputerUseOperation.verify_digest(
            envelope,
            policy_version="policy-v1",
            expected_digest=operation.operation_digest,
        ))

    def test_semantic_click_plan_rejects_button_until_a_matching_verifier_exists(self):
        value = proposal()
        value["scope"]["allowed_action_types"] = ["CLICK"]
        value["scope"]["allowed_effects"] = ["ui.checkbox.toggle"]
        value["intent"]["success_conditions"] = ["checkbox_state_toggled"]
        value["action_plan"] = [{
            "action_type": "CLICK",
            "target": {
                "kind": "semantic_element", "role": "AXButton",
                "label": "Save", "identifier": "save-button",
            },
        }]
        with self.assertRaisesRegex(OperationValidationError, "selector is unsupported"):
            build(value)

    def test_visual_click_plan_binds_coordinates_window_geometry_and_checkbox_identity(self):
        value = proposal()
        value["scope"]["allowed_action_types"] = ["CLICK"]
        value["scope"]["allowed_effects"] = ["ui.checkbox.toggle"]
        value["intent"]["success_conditions"] = ["checkbox_state_toggled"]
        value["action_plan"] = [{
            "action_type": "CLICK",
            "target": {
                "kind": "visual_point",
                "application_id": "com.example.editor",
                "window_id": 41,
                "ax_window_id": "Document",
                "image_width": 320,
                "image_height": 200,
                "window_frame": {"x": 20, "y": 30, "width": 640, "height": 400},
                "x_pixel": 75,
                "y_pixel": 90,
                "role": "AXCheckBox",
                "label": "Enable feature",
                "identifier": "feature-checkbox",
            },
        }]
        value["visual_observation"]["local_capture_allowed"] = True
        operation = build(value)
        planned = operation.to_dict()["action_plan"][0]["target"]
        self.assertEqual(planned["window_frame"], {
            "x": 20.0, "y": 30.0, "width": 640.0, "height": 400.0,
        })
        changed = operation.to_dict()
        changed["action_plan"][0]["target"]["x_pixel"] += 1
        self.assertFalse(ComputerUseOperation.verify_digest(
            changed, policy_version="policy-v1",
            expected_digest=operation.operation_digest,
        ))

    def test_visual_click_plan_requires_local_capture_and_valid_exact_geometry(self):
        value = proposal()
        value["scope"]["allowed_action_types"] = ["CLICK"]
        value["scope"]["allowed_effects"] = ["ui.checkbox.toggle"]
        value["intent"]["success_conditions"] = ["checkbox_state_toggled"]
        value["action_plan"] = [{
            "action_type": "CLICK",
            "target": {
                "kind": "visual_point", "application_id": "com.example.editor",
                "window_id": 41, "ax_window_id": "Document",
                "image_width": 320, "image_height": 200,
                "window_frame": {"x": 20, "y": 30, "width": 640, "height": 400},
                "x_pixel": 75, "y_pixel": 90, "role": "AXCheckBox",
                "label": "Enable feature", "identifier": "feature-checkbox",
            },
        }]
        value["visual_observation"]["local_capture_allowed"] = True
        invalid_values = []
        no_local_capture = {**value, "visual_observation": {
            "local_capture_allowed": False,
            "remote_provider_disclosure_allowed": False,
        }}
        invalid_values.append(no_local_capture)
        outside = proposal()
        outside["scope"]["allowed_action_types"] = ["CLICK"]
        outside["scope"]["allowed_effects"] = ["ui.checkbox.toggle"]
        outside["intent"]["success_conditions"] = ["checkbox_state_toggled"]
        outside["action_plan"] = [dict(value["action_plan"][0])]
        outside["action_plan"][0]["target"] = {
            **value["action_plan"][0]["target"], "x_pixel": 320,
        }
        outside["visual_observation"]["local_capture_allowed"] = True
        invalid_values.append(outside)
        for invalid in invalid_values:
            with self.subTest(invalid=invalid), self.assertRaises(OperationValidationError):
                build(invalid)

    def test_unverified_native_action_families_cannot_enter_an_operation_plan(self):
        value = proposal()
        value["scope"]["allowed_action_types"] = ["DRAG"]
        value["scope"]["allowed_effects"] = ["ui.drag"]
        value["intent"]["success_conditions"] = ["drag_completed"]
        value["action_plan"] = [{
            "action_type": "DRAG",
            "target": {
                "kind": "semantic_element", "role": "AXButton",
                "label": "Move", "identifier": "move-target",
            },
        }]
        with self.assertRaises(OperationValidationError):
            build(value)

    def test_interactive_action_requires_exact_non_ambiguous_selector(self):
        value = proposal()
        value["action_plan"][1]["target"]["label"] = ""
        value["action_plan"][1]["target"]["identifier"] = ""
        with self.assertRaisesRegex(OperationValidationError, "ambiguous"):
            build(value)

    def test_bool_is_not_accepted_as_integer_limit(self):
        value = proposal()
        value["scope"]["max_action_count"] = True
        with self.assertRaises(OperationValidationError):
            build(value)


if __name__ == "__main__":
    unittest.main()
