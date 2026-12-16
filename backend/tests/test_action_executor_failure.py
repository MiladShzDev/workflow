import tempfile
import unittest
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest
from agent.actions.registry import ActionRegistry
from agent.orchestrator import Orchestrator
from agent.workspace import WorkspaceManager


class FailingAction(Action):
    name = "create_file"

    def __init__(self):
        self.calls = 0

    def execute(self, request):
        self.calls += 1
        raise RuntimeError("action execution failure")


class TrackingAction(Action):
    name = "write_file"

    def __init__(self):
        self.calls = 0

    def execute(self, request):
        self.calls += 1
        raise AssertionError("action executed after failure")


class ExplodingRegistry(ActionRegistry):
    def get(self, name):
        raise RuntimeError("registry lookup failure")


class ActionExecutorFailureBoundaryTests(unittest.TestCase):

    def test_action_executor_propagates_action_failure_without_duplicate_execution(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace_manager = WorkspaceManager()
            workspace_manager.set_workspace(Path(temp_dir))

            failing_action = FailingAction()
            registry = ActionRegistry()
            registry.register(failing_action)

            executor = ActionExecutor(
                registry,
                workspace_manager,
            )

            request = ActionRequest(
                name="create_file",
                parameters={
                    "path": "failure.txt",
                    "content": "must not be written",
                },
            )

            result = executor.execute(request)

            self.assertFalse(result.success)
            self.assertIn(
                "Action execution failed",
                result.message,
            )
            self.assertIn(
                "action execution failure",
                result.message,
            )
            self.assertEqual(failing_action.calls, 1)
            self.assertFalse(
                (Path(temp_dir) / "failure.txt").exists()
            )

    def test_action_executor_fails_closed_when_validation_raises(self):
        registry = ExplodingRegistry()
        executor = ActionExecutor(registry)

        result = executor.execute(
            ActionRequest(
                name="create_file",
                parameters={"path": "safe.txt"},
            )
        )

        self.assertFalse(result.success)
        self.assertEqual(result.message, "Action validation failed")

    def test_orchestrator_stops_after_action_executor_failure(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace_manager = WorkspaceManager()
            workspace_manager.set_workspace(Path(temp_dir))

            failing_action = FailingAction()
            following_action = TrackingAction()

            registry = ActionRegistry()
            registry.register(failing_action)
            registry.register(following_action)

            executor = ActionExecutor(
                registry,
                workspace_manager,
            )
            orchestrator = Orchestrator(executor)

            actions = [
                ActionRequest(
                    name="create_file",
                    parameters={
                        "path": "failure.txt",
                        "content": "must not be written",
                    },
                ),
                ActionRequest(
                    name="write_file",
                    parameters={
                        "path": "after-failure.txt",
                        "content": "must not execute",
                    },
                ),
            ]

            results = orchestrator.execute(actions)

            self.assertEqual(len(results), 1)
            self.assertFalse(results[0].result.success)
            self.assertIn(
                "Action execution failed",
                results[0].result.message,
            )
            self.assertEqual(failing_action.calls, 1)
            self.assertEqual(following_action.calls, 0)
            self.assertFalse(
                (Path(temp_dir) / "failure.txt").exists()
            )
            self.assertFalse(
                (Path(temp_dir) / "after-failure.txt").exists()
            )


if __name__ == "__main__":
    unittest.main()
