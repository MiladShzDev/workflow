import unittest

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.domain.operation_intent import OperationIntent
from agent.side_effect_classification import (
    ActionSideEffectClassifier,
    SideEffectClassification,
    SideEffectClassificationError,
)


class ActionSideEffectClassificationTests(unittest.TestCase):

    def test_all_current_top_level_actions_are_classified(self):
        expected = {
            "create_file": SideEffectClassification.RECONCILIATION_REQUIRED,
            "write_file": SideEffectClassification.RECONCILIATION_REQUIRED,
            "read_file": SideEffectClassification.IDEMPOTENT,
            "delete_file": SideEffectClassification.RECONCILIATION_REQUIRED,
            "move_file": SideEffectClassification.RECONCILIATION_REQUIRED,
            "create_directory": SideEffectClassification.IDEMPOTENT,
            "list_files": SideEffectClassification.IDEMPOTENT,
            "search_files": SideEffectClassification.IDEMPOTENT,
            "command": SideEffectClassification.RECONCILIATION_REQUIRED,
            "process": SideEffectClassification.RECONCILIATION_REQUIRED,
            "git": SideEffectClassification.IDEMPOTENT,
            "ide": SideEffectClassification.RECONCILIATION_REQUIRED,
        }
        self.assertEqual(
            {
                name: ActionSideEffectClassifier.classify(
                    ActionRequest(name=name, parameters={})
                )
                for name in expected
            },
            expected,
        )

    def test_all_current_computer_use_actions_are_classified(self):
        expected = {
            "launch_application": SideEffectClassification.RECONCILIATION_REQUIRED,
            "focus_application": SideEffectClassification.IDEMPOTENT,
            "find_window": SideEffectClassification.IDEMPOTENT,
            "click": SideEffectClassification.RECONCILIATION_REQUIRED,
            "double_click": SideEffectClassification.RECONCILIATION_REQUIRED,
            "type_text": SideEffectClassification.RECONCILIATION_REQUIRED,
            "press_key": SideEffectClassification.RECONCILIATION_REQUIRED,
            "hotkey": SideEffectClassification.RECONCILIATION_REQUIRED,
            "scroll": SideEffectClassification.RECONCILIATION_REQUIRED,
            "drag": SideEffectClassification.RECONCILIATION_REQUIRED,
            "read_screen": SideEffectClassification.IDEMPOTENT,
            "wait_for": SideEffectClassification.IDEMPOTENT,
            "close_application": SideEffectClassification.CONFIRMATION_REQUIRED,
            "run_process": SideEffectClassification.RECONCILIATION_REQUIRED,
        }
        actual = {
            name: ActionSideEffectClassifier.classify(
                ActionRequest(
                    name="computer_use",
                    parameters={"action": name},
                )
            )
            for name in expected
        }
        self.assertEqual(actual, expected)

    def test_unknown_actions_fail_closed(self):
        with self.assertRaisesRegex(
            SideEffectClassificationError,
            "Unclassified action",
        ):
            ActionSideEffectClassifier.classify(
                ActionRequest(name="unknown_action", parameters={})
            )

    def test_unknown_computer_use_actions_fail_closed(self):
        with self.assertRaisesRegex(
            SideEffectClassificationError,
            "Unclassified computer-use action",
        ):
            ActionSideEffectClassifier.classify(
                ActionRequest(
                    name="computer_use",
                    parameters={"action": "unknown"},
                )
            )

    def test_non_canonical_alias_is_rejected(self):
        with self.assertRaisesRegex(
            SideEffectClassificationError,
            "canonical name",
        ):
            ActionSideEffectClassifier.classify(
                ActionRequest(name="write", parameters={"path": "a", "content": "x"})
            )

    def test_classification_is_deterministic(self):
        request = ActionRequest(
            name="write_file",
            parameters={"path": "a.txt", "content": "hello"},
        )
        results = [ActionSideEffectClassifier.classify(request) for _ in range(20)]
        self.assertEqual(results, [SideEffectClassification.RECONCILIATION_REQUIRED] * 20)

    def test_classification_does_not_mutate_request(self):
        parameters = {
            "action": "click",
            "parameters": {"x": 10, "y": 20},
            "destructive": True,
            "confirmation_required": True,
        }
        request = ActionRequest(name="computer_use", parameters=dict(parameters))
        before = dict(request.parameters)
        result = ActionSideEffectClassifier.classify(request)
        self.assertEqual(result, SideEffectClassification.CONFIRMATION_REQUIRED)
        self.assertEqual(request.parameters, before)

    def test_policy_flags_never_weaken_baseline(self):
        request = ActionRequest(
            name="computer_use",
            parameters={
                "action": "click",
                "destructive": False,
                "confirmation_required": True,
            },
        )
        self.assertEqual(
            ActionSideEffectClassifier.classify(request),
            SideEffectClassification.CONFIRMATION_REQUIRED,
        )

        with self.assertRaisesRegex(
            SideEffectClassificationError,
            "cannot weaken",
        ):
            ActionSideEffectClassifier.classify(
                ActionRequest(
                    name="computer_use",
                    parameters={
                        "action": "read_screen",
                        "destructive": True,
                    },
                )
            )

    def test_operation_intent_identity_is_unchanged(self):
        request = ActionRequest(
            name="write_file",
            parameters={"path": "a.txt", "content": "hello"},
        )
        intent = OperationIntent.from_request(
            project_id="project",
            workspace_id="workspace",
            task_id="task",
            plan_id="plan",
            plan_revision_id="revision",
            execution_lineage_id="lineage",
            operation_id="operation",
            request=request,
            attempt=0,
        )
        ActionSideEffectClassifier.classify(request)
        self.assertEqual(
            intent.parameters_fingerprint,
            OperationIntent.from_request(
                project_id="project",
                workspace_id="workspace",
                task_id="task",
                plan_id="plan",
                plan_revision_id="revision",
                execution_lineage_id="lineage",
                operation_id="operation",
                request=request,
                attempt=0,
            ).parameters_fingerprint,
        )

    def test_registry_is_complete_for_current_vocabularies(self):
        registry = ActionSideEffectClassifier.registry()
        self.assertEqual(
            set(registry),
            {
                "create_file", "write_file", "read_file", "delete_file",
                "move_file", "create_directory", "list_files",
                "search_files", "command", "process", "git", "ide",
                "computer_use.launch_application",
                "computer_use.focus_application",
                "computer_use.find_window",
                "computer_use.click",
                "computer_use.double_click",
                "computer_use.type_text",
                "computer_use.press_key",
                "computer_use.hotkey",
                "computer_use.scroll",
                "computer_use.drag",
                "computer_use.read_screen",
                "computer_use.wait_for",
                "computer_use.close_application",
                "computer_use.run_process",
            },
        )


if __name__ == "__main__":
    unittest.main()
