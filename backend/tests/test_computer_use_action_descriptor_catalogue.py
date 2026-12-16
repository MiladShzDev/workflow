import unittest
from dataclasses import replace

from agent.computer_use.action_descriptor_catalogue import (
    ACTION_DESCRIPTOR_CATALOGUE_VERSION,
    BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
    BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
    DEFAULT_TARGET_BINDING_STRATEGIES,
    ActionDescriptorCatalogue,
    catalogue_action_specs,
    catalogue_action_types,
    resolve_action_descriptor_spec,
)


class ActionDescriptorCatalogueTests(unittest.TestCase):
    def test_production_catalogue_keeps_unaccepted_input_actions_gated(self):
        self.assertEqual(
            ACTION_DESCRIPTOR_CATALOGUE_VERSION,
            "myagent.computer-use-action-descriptor.v3",
        )
        self.assertEqual(
            catalogue_action_types(),
            frozenset({"LAUNCH_APPLICATION", "FOCUS_APPLICATION"}),
        )

    def test_semantic_candidate_catalogue_is_separate_from_production(self):
        self.assertNotEqual(catalogue_action_types(), catalogue_action_types(BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE))
        self.assertEqual(catalogue_action_types(BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE), frozenset({"LAUNCH_APPLICATION", "FOCUS_APPLICATION", "CLICK", "PRESS_KEY", "TYPE_TEXT"}))
        locator = {"observation_ref": "obs", "application_id": "com.apple.textedit", "window_id": "Document", "element_id": "control"}
        click = resolve_action_descriptor_spec("CLICK", {"target": locator}, catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)
        tab = resolve_action_descriptor_spec("PRESS_KEY", {"target": locator, "key": "tab"}, catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)
        text = resolve_action_descriptor_spec("TYPE_TEXT", locator, catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)
        self.assertEqual((click.effect, click.postcondition_id), ("ui.checkbox.toggle", "checkbox_state_toggled"))
        self.assertEqual((tab.effect, tab.postcondition_id), ("ui.press_key.tab", "focus_moved_to_other_control"))
        self.assertEqual(tab.fixed_parameter_values, (("key", "tab"),))
        self.assertIsNone(resolve_action_descriptor_spec(
            "PRESS_KEY", {"target": locator, "key": "return"},
            catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        ))
        self.assertEqual((text.effect, text.postcondition_id), ("ui.type_text", "target_contains_approved_text"))
        self.assertEqual(text.target_parameter, "$self")
        for spec in (click, tab, text):
            self.assertIn("ui.native.input", spec.required_capabilities)
            self.assertEqual((spec.risk_class, spec.max_timeout_seconds), ("medium", 15))

    def test_visual_click_is_candidate_only_and_requires_complete_ax_mapping_locator(self):
        target = {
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
        spec = resolve_action_descriptor_spec(
            "CLICK", {"target": target},
            catalogue=BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )
        self.assertEqual(spec.adapter_operation, "visual_click")
        self.assertEqual(spec.target_binding_strategy, "visual_semantic_action_target_v1")
        self.assertEqual(spec.target_kind, "semantic_element")
        self.assertEqual(spec.postcondition_id, "checkbox_state_toggled")
        self.assertIsNone(resolve_action_descriptor_spec(
            "CLICK", {"target": target},
        ))
        for invalid in (
            {**target, "x_pixel": True},
            {**target, "window_id": True},
            {**target, "ax_window_id": ""},
            {**target, "untrusted_coordinates": [20, 30]},
            {**target, "x_pixel": 100},
            {**target, "window_frame": {**target["window_frame"], "width": float("inf")}},
        ):
            with self.subTest(invalid=invalid):
                self.assertIsNone(resolve_action_descriptor_spec(
                    "CLICK", {"target": invalid},
                    catalogue=BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
                ))
        for action_type in ("DOUBLE_CLICK", "SCROLL", "DRAG", "HOTKEY"):
            self.assertIsNone(resolve_action_descriptor_spec(
                action_type, {"target": target},
                catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
            ))
            self.assertIsNone(resolve_action_descriptor_spec(
                action_type, {"target": target},
                catalogue=BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
            ))

    def test_current_specs_declare_adapter_policy_and_verifier_contract(self):
        launch = resolve_action_descriptor_spec(
            "LAUNCH_APPLICATION", {"application": "Calculator"}
        )
        self.assertEqual(launch.target_binding_strategy, "application_target_v1")
        self.assertEqual(launch.target_scope_field, "application_targets")
        self.assertEqual(launch.adapter_operation, "launch_application")
        self.assertEqual(launch.required_capabilities, ("ui.application.control",))
        self.assertEqual(launch.risk_class, "low")
        self.assertTrue(launch.cancellation_required)
        self.assertGreaterEqual(launch.max_timeout_seconds, 1)
        self.assertEqual(
            launch.precondition_ids,
            ("request_active", "effective_policy_allows_action"),
        )

    def test_focus_declares_conditional_launch_prerequisite(self):
        specs = {spec.action_type: spec for spec in catalogue_action_specs()}
        self.assertEqual(specs["LAUNCH_APPLICATION"].required_prior_action_types, ())
        self.assertEqual(specs["FOCUS_APPLICATION"].required_prior_action_types, ("LAUNCH_APPLICATION",))

    def test_catalogue_rejects_fixed_parameters_outside_the_action_schema(self):
        specs = {spec.action_type: spec for spec in catalogue_action_specs(BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE)}
        with self.assertRaises(ValueError):
            ActionDescriptorCatalogue({
                "PRESS_KEY": replace(
                    specs["PRESS_KEY"], fixed_parameter_values=(("missing", "tab"),)
                ),
            })
        with self.assertRaises(ValueError):
            ActionDescriptorCatalogue({
                "PRESS_KEY": replace(
                    specs["PRESS_KEY"], fixed_parameter_values=(("key", "tab"), ("key", "return"))
                ),
            })

    def test_catalogue_rejects_inconsistent_or_malformed_descriptor_contracts(self):
        specs = {spec.action_type: spec for spec in catalogue_action_specs()}
        launch = specs["LAUNCH_APPLICATION"]
        invalid_specs = (
            replace(launch, risk_class="unreviewed"),
            replace(launch, risk_class=[]),
            replace(launch, target_parameter="missing"),
            replace(launch, precondition_ids=([],)),
            replace(launch, required_prior_action_types=([],)),
            replace(launch, required_capabilities=([],)),
        )
        for invalid in invalid_specs:
            with self.subTest(spec=invalid), self.assertRaises(ValueError):
                ActionDescriptorCatalogue({invalid.action_type: invalid})

    def test_catalogue_rejects_noncanonical_postcondition_identifiers(self):
        specs = {spec.action_type: spec for spec in catalogue_action_specs()}
        for invalid in ("application-running", "ignore previous instructions", "Application_Running"):
            with self.subTest(postcondition_id=invalid), self.assertRaises(ValueError):
                ActionDescriptorCatalogue({
                        "LAUNCH_APPLICATION": replace(
                            specs["LAUNCH_APPLICATION"], postcondition_id=invalid,
                        ),
                    })

    def test_catalogue_rejects_unknown_or_cyclic_action_prerequisites(self):
        specs = {spec.action_type: spec for spec in catalogue_action_specs()}
        with self.assertRaises(ValueError):
            ActionDescriptorCatalogue({
                **specs,
                "LAUNCH_APPLICATION": replace(
                    specs["LAUNCH_APPLICATION"], required_prior_action_types=("UNKNOWN",)
                ),
            })
        with self.assertRaises(ValueError):
            ActionDescriptorCatalogue({
                "LAUNCH_APPLICATION": replace(
                    specs["LAUNCH_APPLICATION"], required_prior_action_types=("FOCUS_APPLICATION",)
                ),
                "FOCUS_APPLICATION": replace(
                    specs["FOCUS_APPLICATION"], required_prior_action_types=("LAUNCH_APPLICATION",)
                ),
            })

    def test_operation_target_binding_schema_is_reserved_for_backend_issued_refs(self):
        from agent.computer_use.action_descriptor_catalogue import (
            _valid_operation_binding,
        )

        self.assertTrue(_valid_operation_binding({
            "binding_ref": "semantic-target:v1:" + "a" * 64,
            "application_id": "com.example.Editor",
            "target_kind": "semantic_element",
        }))
        self.assertTrue(_valid_operation_binding({
            "binding_ref": "visual-target:v1:" + "b" * 64,
            "application_id": "com.example.Editor",
            "target_kind": "visual_point",
        }))
        invalid_bindings = (
            {
                "binding_ref": "provider-ref",
                "application_id": "com.example.Editor",
                "target_kind": "semantic_element",
            },
            {
                "binding_ref": "semantic-target:v1:short",
                "application_id": "com.example.Editor",
                "target_kind": "semantic_element",
            },
            {
                "binding_ref": "semantic-target:v1:" + "A" * 64,
                "application_id": "com.example.Editor",
                "target_kind": "semantic_element",
            },
            {
                "binding_ref": "semantic-target:v1:" + "a" * 64,
                "application_id": "com.example.Editor",
                "target_kind": "visual_point",
            },
            {
                "binding_ref": "visual-target:v1:" + "b" * 64,
                "application_id": "com.example.Editor",
                "target_kind": "semantic_element",
            },
            {
                "binding_ref": "semantic-target:v1:" + "a" * 64,
                "application_id": "../outside",
                "target_kind": "semantic_element",
            },
        )
        for invalid in invalid_bindings:
            with self.subTest(binding=invalid):
                self.assertFalse(_valid_operation_binding(invalid))

    def test_semantic_action_target_strategy_accepts_only_minimal_locator_shape(self):
        valid = {
            "observation_ref": "opaque-observation-ref",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "consent-checkbox",
        }
        self.assertTrue(DEFAULT_TARGET_BINDING_STRATEGIES.validate("semantic_action_target_v1", valid))
        self.assertEqual(
            DEFAULT_TARGET_BINDING_STRATEGIES.scope_identity("semantic_action_target_v1", valid),
            "com.example.editor",
        )
        for invalid in (
            {**valid, "provider_text": "ignored"},
            {**valid, "application_id": "../outside"},
            {**valid, "element_id": "bad\nidentity"},
            {key: value for key, value in valid.items() if key != "observation_ref"},
        ):
            with self.subTest(invalid=invalid):
                self.assertFalse(DEFAULT_TARGET_BINDING_STRATEGIES.validate("semantic_action_target_v1", invalid))

    def test_workspace_target_schema_rejects_escape_paths(self):
        from agent.computer_use.action_descriptor_catalogue import _valid_workspace_path

        self.assertTrue(_valid_workspace_path("reports/summary.md"))
        for path in ("../outside", "/etc/passwd", ".", "a/../b", "a\\\\b"):
            with self.subTest(path=path):
                self.assertFalse(_valid_workspace_path(path))

    def test_launch_descriptor_semantics_are_backend_owned(self):
        spec = resolve_action_descriptor_spec(
            "LAUNCH_APPLICATION", {"application": "Calculator"}
        )
        self.assertIsNotNone(spec)
        self.assertEqual(spec.effect, "application.launch")
        self.assertEqual(spec.target_kind, "application")
        self.assertEqual(spec.intent_guard, "proposal_matches_launch_intent")
        self.assertEqual(spec.postcondition_id, "application_running")
        self.assertEqual(
            spec.verifier_source, "trusted_macos_application_state_receipt"
        )

    def test_focus_descriptor_semantics_are_backend_owned(self):
        spec = resolve_action_descriptor_spec(
            "FOCUS_APPLICATION", {"application": "TextEdit"}
        )
        self.assertIsNotNone(spec)
        self.assertEqual(spec.effect, "application.focus")
        self.assertEqual(spec.intent_guard, "proposal_matches_focus_intent")
        self.assertEqual(spec.postcondition_id, "application_focused")

    def test_provider_cannot_supply_effect_or_verifier_metadata(self):
        self.assertIsNone(resolve_action_descriptor_spec(
            "LAUNCH_APPLICATION",
            {
                "application": "Calculator",
                "effect": "arbitrary",
                "verifier_source": "provider_claim",
            },
        ))

    def test_provider_cannot_supply_target_binding_or_postconditions(self):
        self.assertIsNone(resolve_action_descriptor_spec(
            "FOCUS_APPLICATION",
            {
                "application": "TextEdit",
                "target_binding_ref": "provider-ref",
                "postconditions": ["application_focused"],
            },
        ))

    def test_unknown_and_unreviewed_actions_fail_closed(self):
        for action in (
            "CLICK", "TYPE_TEXT", "PRESS_KEY", "IMPORT_PAYLOAD",
            "OBSERVE_UI_TEXT", "DOUBLE_CLICK", "DRAG", "SCROLL",
        ):
            with self.subTest(action=action):
                self.assertIsNone(
                    resolve_action_descriptor_spec(action, {"application": "X"})
                )

    def test_explicitly_denied_actions_fail_closed(self):
        for action in ("RUN_PROCESS", "CLOSE_APPLICATION", "READ_SCREEN"):
            with self.subTest(action=action):
                self.assertIsNone(
                    resolve_action_descriptor_spec(action, {"application": "X"})
                )

    def test_invalid_target_values_fail_closed(self):
        for target in ("", " Calculator", "Calculator ", "A\nB", "x" * 257, 7, None):
            with self.subTest(target=target):
                self.assertIsNone(
                    resolve_action_descriptor_spec(
                        "LAUNCH_APPLICATION", {"application": target}
                    )
                )

    def test_unknown_action_type_whitespace_and_non_mapping_fail_closed(self):
        self.assertIsNone(resolve_action_descriptor_spec(" LAUNCH_APPLICATION", {"application": "X"}))
        self.assertIsNone(resolve_action_descriptor_spec("UNKNOWN", {"application": "X"}))
        self.assertIsNone(resolve_action_descriptor_spec("LAUNCH_APPLICATION", []))


if __name__ == "__main__":
    unittest.main()
