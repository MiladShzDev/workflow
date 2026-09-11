import tempfile
import unittest
from pathlib import Path

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest
from agent.actions.registry import ActionRegistry
from agent.orchestrator import Orchestrator
from agent.workspace import WorkspaceManager


class FailingAction:
    name = "create_file"

    def __init__(self):
        self.calls = 0

    def execute(self, request):
        self.calls += 1
        raise RuntimeError("action execution failure")


class TrackingAction:
    name = "write_file"

    def __init__(self):
        self.calls = 0

    def execute(self, request):
        self.calls += 1
        raise AssertionError("action executed after failure")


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

            with self.assertRaisesRegex(
                RuntimeError,
                "action execution failure",
            ):
                executor.execute(request)

            self.assertEqual(failing_action.calls, 1)
            self.assertFalse(
                (Path(temp_dir) / "failure.txt").exists()
            )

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

            with self.assertRaisesRegex(
                RuntimeError,
                "action execution failure",
            ):
                orchestrator.execute(actions)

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
