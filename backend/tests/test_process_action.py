import tempfile
import unittest
from agent.actions.models import ActionRequest
from agent.actions.process import ProcessAction
from agent.actions.registry import ActionRegistry
from agent.actions.validator import ActionValidator
from agent.process_manager import ProcessManager
from agent.workspace import WorkspaceManager


class ProcessActionTests(unittest.TestCase):
    def test_flutter_create_is_allowed(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(); workspace.set_workspace(directory)
            registry = ActionRegistry(); registry.register(ProcessAction(ProcessManager(), workspace))
            result = ActionValidator(registry, workspace).validate(ActionRequest("process", {"executable": "flutter", "arguments": ["create", "demo"]}))
        self.assertTrue(result.success)

    def test_untrusted_executable_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(); workspace.set_workspace(directory)
            registry = ActionRegistry(); registry.register(ProcessAction(ProcessManager(), workspace))
            result = ActionValidator(registry, workspace).validate(ActionRequest("process", {"executable": "sh", "arguments": ["-c", "touch escaped"]}))
        self.assertFalse(result.success)
        self.assertEqual(result.message, "Process executable is not allowed")

    def test_cwd_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(); workspace.set_workspace(directory)
            action = ProcessAction(ProcessManager(), workspace)
            result = action.execute(ActionRequest("process", {"executable": "flutter", "arguments": ["create", "demo"], "cwd": "../"}))
        self.assertFalse(result.success)
        self.assertEqual(result.message, "Process working directory is outside workspace")

    def test_process_result_is_structured(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(); workspace.set_workspace(directory)
            class FakeManager:
                def __init__(self):
                    self.capture_terminal_evidence = False

                def run(self, executable, arguments, cwd, timeout, *, capture_terminal_evidence=False):
                    from agent.process_manager import ProcessResult
                    self.capture_terminal_evidence = capture_terminal_evidence
                    return ProcessResult(True, "Process completed successfully", "created", "", 0)

            fake_manager = FakeManager()
            result = ProcessAction(fake_manager, workspace).execute(ActionRequest("process", {"executable": "flutter", "arguments": ["create", "demo"]}))
        self.assertTrue(result.success)
        self.assertEqual(result.data["stdout"], "created")
        self.assertTrue(fake_manager.capture_terminal_evidence)
