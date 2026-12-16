import tempfile
import unittest
from pathlib import Path

from agent.actions.models import ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.orchestrator import Orchestrator
from agent.process_manager import ProcessManager
from agent.workspace import WorkspaceManager
from agent.actions.process import ProcessAction


class _Planner:
    def plan_strict(self, actions):
        return actions


class _RecordingProcessManager(ProcessManager):
    def __init__(self):
        super().__init__()
        self.seen_request_id = None

    def run(self, executable, arguments, cwd, timeout, *, capture_terminal_evidence=False):
        self.seen_request_id = self._request_id.get()
        return super()._failure("test execution intercepted")


class _Executor:
    def __init__(self, process_manager):
        self.process_manager = process_manager

    def execute(self, request):
        self.process_manager.run("flutter", [], Path.cwd(), 1)
        return ActionResult(False, "intercepted")


class ProcessIntegrationTests(unittest.TestCase):
    def test_orchestrator_propagates_request_identity_to_process_manager(self):
        manager = _RecordingProcessManager()
        orchestrator = Orchestrator(
            _Executor(manager),
            _Planner(),
            manager,
        )

        request_id = "request-process-identity"
        results = orchestrator.execute(
            [ActionRequest("process", {"executable": "flutter", "arguments": []})],
            request_id=request_id,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].request_id, request_id)
        self.assertEqual(manager.seen_request_id, request_id)
        self.assertIsNone(manager._request_id.get())

    def test_process_action_is_registered_with_workspace_confinement(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = WorkspaceManager()
            workspace.set_workspace(temp_dir)
            manager = ProcessManager()
            registry = ActionRegistry()
            action = ProcessAction(manager, workspace)
            registry.register(action)

            registered = registry.get("process")
            self.assertIs(registered, action)
            result = registered.execute(
                ActionRequest(
                    "process",
                    {
                        "executable": "flutter",
                        "arguments": ["--version"],
                        "cwd": ".",
                        "timeout": 1,
                    },
                )
            )
            self.assertIn("return_code", result.data)

    def test_process_action_rejects_symlink_working_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            real = root / "real"
            real.mkdir()
            (root / "link").symlink_to(real, target_is_directory=True)

            workspace = WorkspaceManager()
            workspace.set_workspace(temp_dir)
            action = ProcessAction(ProcessManager(), workspace)

            result = action.execute(
                ActionRequest(
                    "process",
                    {
                        "executable": "flutter",
                        "arguments": [],
                        "cwd": "link",
                    },
                )
            )

            self.assertFalse(result.success)
            self.assertIn("symlinks", result.message)


if __name__ == "__main__":
    unittest.main()
