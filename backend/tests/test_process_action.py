import tempfile
import unittest
from agent.actions.models import ActionRequest
from agent.actions.process import ProcessAction
from agent.actions.registry import ActionRegistry
from agent.actions.validator import ActionValidator
from agent.process_manager import ProcessManager, ProcessResult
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
            class FakeManager(ProcessManager):
                def __init__(self):
                    super().__init__()
                    self.capture_terminal_evidence = False

                # Preserve the pre-Batch-2D override signature intentionally.
                def run(self, executable, arguments, cwd, timeout):
                    self.capture_terminal_evidence = self._capture_terminal_evidence.get()
                    return ProcessResult(True, "Process completed successfully", "created", "", 0)

            fake_manager = FakeManager()
            result = ProcessAction(fake_manager, workspace).execute(ActionRequest("process", {"executable": "flutter", "arguments": ["create", "demo"]}))
        self.assertTrue(result.success)
        self.assertEqual(result.data["stdout"], "created")
        self.assertTrue(fake_manager.capture_terminal_evidence)

    def test_process_action_supports_legacy_process_manager_override_signature(self):
        class LegacySignatureManager(ProcessManager):
            def __init__(self):
                super().__init__()
                self.called = False
                self.capture_requested = False

            def run(self, executable, arguments, cwd, timeout):
                self.called = True
                self.capture_requested = self._capture_terminal_evidence.get()
                return ProcessResult(True, "ok", "", "", 0)

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager()
            workspace.set_workspace(directory)
            manager = LegacySignatureManager()
            result = ProcessAction(manager, workspace).execute(
                ActionRequest(
                    "process",
                    {"executable": "flutter", "arguments": ["--version"]},
                )
            )

        self.assertTrue(result.success)
        self.assertTrue(manager.called)
        self.assertTrue(manager.capture_requested)
