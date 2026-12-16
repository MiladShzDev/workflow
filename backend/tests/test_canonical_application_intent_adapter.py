from __future__ import annotations

import unittest

from agent.domain.canonical_application_intent import CanonicalApplicationIntentAdapter
from agent.semantic.nlu import IntentKind, NaturalLanguageIntent, Phase25IntentKind


class CanonicalApplicationIntentAdapterTests(unittest.TestCase):
    def make_intent(
        self,
        *,
        parameters=None,
        entities=None,
        operation_parameters=None,
        goal="Create a small Python CLI project",
        extra_operations=(),
    ):
        return NaturalLanguageIntent(
            kind=IntentKind.CREATE_PROJECT,
            language="en",
            confidence=0.99,
            parameters=parameters or {},
            operations=(
                {
                    "kind": IntentKind.CREATE_PROJECT,
                    "parameters": operation_parameters or {},
                },
                *extra_operations,
            ),
            goal=goal,
            entities=entities or {},
            requirements=("Include a README, implementation, and unit tests.",),
            constraints={},
            phase25_kind=Phase25IntentKind.PROJECT,
            evidence=("The user explicitly requested a new software project.",),
        )

    def test_goal_is_used_as_display_name_when_user_did_not_name_project(self):
        intent = self.make_intent()

        adapted = CanonicalApplicationIntentAdapter.adapt(intent)

        self.assertIsNotNone(adapted)
        self.assertEqual(adapted.project_name, intent.goal)

    def test_explicit_project_name_is_preserved(self):
        intent = self.make_intent(parameters={"project_name": "cli-tool"})

        adapted = CanonicalApplicationIntentAdapter.adapt(intent)

        self.assertIsNotNone(adapted)
        self.assertEqual(adapted.project_name, "cli-tool")

    def test_project_name_is_read_from_create_project_operation(self):
        intent = self.make_intent(
            operation_parameters={"project_name": "operation-named-cli"}
        )

        adapted = CanonicalApplicationIntentAdapter.adapt(intent)

        self.assertIsNotNone(adapted)
        self.assertEqual(adapted.project_name, "operation-named-cli")

    def test_plan_verification_and_reporting_operations_do_not_reject_project(self):
        intent = self.make_intent(
            extra_operations=(
                {"kind": "read_file", "parameters": {"path": "README.md"}},
                {
                    "kind": "verify_file_content",
                    "parameters": {"path": "README.md", "expected": "usage"},
                },
                {
                    "kind": "verify_workspace_ui_visibility",
                    "parameters": {"target": "project preview"},
                },
                {"kind": "report_operation_results", "parameters": {}},
                {"kind": "implement", "parameters": {}},
                {"kind": "write_tests", "parameters": {}},
                {"kind": "run_tests", "parameters": {}},
            ),
        )

        adapted = CanonicalApplicationIntentAdapter.adapt(intent)

        self.assertIsNotNone(adapted)
        self.assertEqual(
            tuple(operation["kind"] for operation in adapted.operations),
            tuple(operation["kind"] for operation in intent.operations),
        )

    def test_command_operation_still_fails_closed_for_project_admission(self):
        intent = self.make_intent(
            extra_operations=({"kind": "command", "parameters": {"command": "echo unsafe"}},),
        )

        self.assertIsNone(CanonicalApplicationIntentAdapter.adapt(intent))

    def test_conflicting_explicit_project_names_are_rejected(self):
        intent = self.make_intent(
            parameters={"project_name": "cli-tool"},
            entities={"name": "different-tool"},
        )

        self.assertIsNone(CanonicalApplicationIntentAdapter.adapt(intent))


if __name__ == "__main__":
    unittest.main()
