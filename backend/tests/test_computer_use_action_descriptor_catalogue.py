import unittest

from agent.computer_use.action_descriptor_catalogue import (
    ACTION_DESCRIPTOR_CATALOGUE_VERSION,
    catalogue_action_types,
    resolve_action_descriptor_spec,
)


class ActionDescriptorCatalogueTests(unittest.TestCase):
    def test_catalogue_is_versioned_and_closed_to_two_verified_application_actions(self):
        self.assertEqual(
            ACTION_DESCRIPTOR_CATALOGUE_VERSION,
            "myagent.computer-use-action-descriptor.v1",
        )
        self.assertEqual(
            catalogue_action_types(),
            frozenset({"LAUNCH_APPLICATION", "FOCUS_APPLICATION"}),
        )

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
