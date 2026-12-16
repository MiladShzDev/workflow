import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.actions.ide import IdeAction
from agent.actions.models import ActionRequest
from agent.process_manager import ProcessResult
from agent.workspace import WorkspaceManager


class FakeProcessManager:
    def __init__(self, result=None):
        self.result = result or ProcessResult(
            True,
            "Process completed successfully",
            "",
            "",
            0,
        )
        self.calls = []

    def run(self, executable, arguments, cwd, timeout):
        self.calls.append((executable, arguments, cwd, timeout))
        return self.result


class IdeActionTests(unittest.TestCase):
    def test_android_studio_launch_is_workspace_confined(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager()
            workspace.set_workspace(directory)
            project = Path(directory) / "demo"
            project.mkdir()
            manager = FakeProcessManager()
            action = IdeAction(manager, workspace)

            with patch("agent.actions.ide.platform.system", return_value="Darwin"):
                result = action.execute(
                    ActionRequest(
                        "ide",
                        {"ide": "android_studio", "project_path": "demo"},
                    )
                )

            self.assertTrue(result.success)
            self.assertEqual(manager.calls[0][0], "/usr/bin/open")
            self.assertEqual(
                manager.calls[0][1],
                ["-a", "Android Studio", str(project.resolve())],
            )
            self.assertEqual(manager.calls[0][2], Path(directory).resolve())

    def test_unknown_ide_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager()
            workspace.set_workspace(directory)
            manager = FakeProcessManager()
            action = IdeAction(manager, workspace)

            result = action.execute(
                ActionRequest("ide", {"ide": "unknown", "project_path": "."})
            )

            self.assertFalse(result.success)
            self.assertEqual(result.message, "IDE is not allowed")
            self.assertEqual(manager.calls, [])

    def test_project_path_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager()
            workspace.set_workspace(directory)
            manager = FakeProcessManager()
            action = IdeAction(manager, workspace)

            with patch("agent.actions.ide.platform.system", return_value="Darwin"):
                result = action.execute(
                    ActionRequest(
                        "ide",
                        {"ide": "android_studio", "project_path": "../outside"},
                    )
                )

            self.assertFalse(result.success)
            self.assertEqual(result.message, "IDE project path is outside workspace")
            self.assertEqual(manager.calls, [])

    def test_non_macos_is_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager()
            workspace.set_workspace(directory)
            manager = FakeProcessManager()
            action = IdeAction(manager, workspace)

            with patch("agent.actions.ide.platform.system", return_value="Linux"):
                result = action.execute(
                    ActionRequest(
                        "ide",
                        {"ide": "android_studio", "project_path": "."},
                    )
                )

            self.assertFalse(result.success)
            self.assertEqual(result.message, "IDE launch is supported only on macOS")
            self.assertEqual(manager.calls, [])

    def test_protocol_parameters_are_bounded(self):
        from agent.actions.protocol import ActionProtocol

        action = ActionProtocol.normalize_many_strict(
            [
                {
                    "name": "ide",
                    "parameters": {
                        "ide": "android_studio",
                        "project_path": "demo",
                        "timeout": 30,
                    },
                }
            ]
        )
        self.assertEqual(action[0].name, "ide")

        with self.assertRaisesRegex(ValueError, "Unexpected parameters"):
            ActionProtocol.normalize_many_strict(
                [
                    {
                        "name": "ide",
                        "parameters": {"ide": "android_studio", "shell": True},
                    }
                ]
            )
