import platform
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.actions.create_directory import CreateDirectoryAction
from agent.actions.create_file import CreateFileAction
from agent.actions.executor import ActionExecutor
from agent.actions.ide import IdeAction
from agent.actions.models import ActionRequest
from agent.actions.process import ProcessAction
from agent.actions.registry import ActionRegistry
from agent.filesystem import FileSystemManager
from agent.orchestrator import Orchestrator
from agent.process_manager import ProcessManager
from agent.workspace import WorkspaceManager


class RecordingProcessManager(ProcessManager):
    def __init__(self):
        super().__init__()
        self.calls = []

    def run(self, executable: str, arguments: list[str], cwd: Path, timeout: int):
        self.calls.append(
            {
                "executable": executable,
                "arguments": list(arguments),
                "cwd": cwd,
                "timeout": timeout,
            }
        )
        return self._result(executable, arguments, cwd)

    @staticmethod
    def _result(executable: str, arguments: list[str], cwd: Path):
        return type(
            "RecordedResult",
            (),
            {
                "success": True,
                "message": "Process completed successfully",
                "stdout": f"{executable} {' '.join(arguments)}",
                "stderr": "",
                "return_code": 0,
                "timed_out": False,
                "cancelled": False,
            },
        )()


class ProductE2EWorkflowContractTests(unittest.TestCase):
    def _build_orchestrator(self, workspace: Path):
        workspace_manager = WorkspaceManager()
        workspace_manager.set_workspace(str(workspace))
        filesystem = FileSystemManager(workspace_manager)
        process_manager = RecordingProcessManager()

        registry = ActionRegistry()
        registry.register(CreateDirectoryAction(filesystem))
        registry.register(CreateFileAction(filesystem))
        registry.register(IdeAction(process_manager, workspace_manager))
        registry.register(ProcessAction(process_manager, workspace_manager))

        executor = ActionExecutor(
            registry,
            workspace_manager=workspace_manager,
        )
        return (
            Orchestrator(
                executor,
                process_manager=process_manager,
            ),
            process_manager,
        )

    def test_create_project_launch_ide_and_run_allowlisted_process(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            project = workspace / "demo"
            orchestrator, process_manager = self._build_orchestrator(workspace)

            actions = [
                ActionRequest(
                    "create_directory",
                    {"path": "demo"},
                ),
                ActionRequest(
                    "create_file",
                    {
                        "path": "demo/README.md",
                        "content": "# demo\n",
                    },
                ),
                ActionRequest(
                    "ide",
                    {
                        "ide": "android_studio",
                        "project_path": "demo",
                        "timeout": 30,
                    },
                ),
                ActionRequest(
                    "process",
                    {
                        "executable": "flutter",
                        "arguments": ["--version"],
                        "cwd": "demo",
                        "timeout": 30,
                    },
                ),
            ]

            with patch.object(platform, "system", return_value="Darwin"):
                results = orchestrator.execute(actions, request_id="product-e2e")

            self.assertEqual(len(results), 4)
            self.assertTrue(all(result.result.success for result in results))
            self.assertTrue(project.is_dir())
            self.assertEqual(
                (project / "README.md").read_text(encoding="utf-8"),
                "# demo\n",
            )
            self.assertEqual(
                [result.request.name for result in results],
                ["create_directory", "create_file", "ide", "process"],
            )
            self.assertEqual(
                [call["executable"] for call in process_manager.calls],
                ["/usr/bin/open", "flutter"],
            )
            self.assertEqual(
                process_manager.calls[0]["arguments"][0:2],
                ["-a", "Android Studio"],
            )
            self.assertEqual(process_manager.calls[1]["arguments"], ["--version"])
            self.assertEqual(process_manager.calls[1]["cwd"], project)

    def test_process_failure_stops_remaining_actions(self):
        class FailingProcessManager(RecordingProcessManager):
            def run(self, executable, arguments, cwd, timeout):
                self.calls.append(
                    {
                        "executable": executable,
                        "arguments": list(arguments),
                        "cwd": cwd,
                        "timeout": timeout,
                    }
                )
                return type(
                    "FailedResult",
                    (),
                    {
                        "success": False,
                        "message": "Process exited with a non-zero status",
                        "stdout": "",
                        "stderr": "failure",
                        "return_code": 1,
                        "timed_out": False,
                        "cancelled": False,
                    },
                )()

        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            project = workspace / "demo"
            project.mkdir()
            workspace_manager = WorkspaceManager()
            workspace_manager.set_workspace(str(workspace))
            filesystem = FileSystemManager(workspace_manager)
            process_manager = FailingProcessManager()
            registry = ActionRegistry()
            registry.register(CreateFileAction(filesystem))
            registry.register(ProcessAction(process_manager, workspace_manager))
            executor = ActionExecutor(registry, workspace_manager=workspace_manager)
            orchestrator = Orchestrator(executor, process_manager=process_manager)

            actions = [
                ActionRequest(
                    "process",
                    {
                        "executable": "flutter",
                        "arguments": ["test"],
                        "cwd": "demo",
                        "timeout": 30,
                    },
                ),
                ActionRequest(
                    "create_file",
                    {
                        "path": "demo/should-not-be-created.txt",
                        "content": "unexpected",
                    },
                ),
            ]

            results = orchestrator.execute(actions, request_id="product-e2e-failure")

            self.assertEqual(len(results), 1)
            self.assertFalse(results[0].result.success)
            self.assertEqual(results[0].result.data["return_code"], 1)
            self.assertFalse((project / "should-not-be-created.txt").exists())
            self.assertEqual(
                [call["executable"] for call in process_manager.calls],
                ["flutter"],
            )

    def test_process_cancellation_stops_remaining_actions(self):
        class CancelledProcessManager(RecordingProcessManager):
            def run(self, executable, arguments, cwd, timeout):
                self.calls.append(
                    {
                        "executable": executable,
                        "arguments": list(arguments),
                        "cwd": cwd,
                        "timeout": timeout,
                    }
                )
                return type(
                    "CancelledResult",
                    (),
                    {
                        "success": False,
                        "message": "Process cancelled",
                        "stdout": "",
                        "stderr": "",
                        "return_code": None,
                        "timed_out": False,
                        "cancelled": True,
                    },
                )()

        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            project = workspace / "demo"
            project.mkdir()
            workspace_manager = WorkspaceManager()
            workspace_manager.set_workspace(str(workspace))
            filesystem = FileSystemManager(workspace_manager)
            process_manager = CancelledProcessManager()
            registry = ActionRegistry()
            registry.register(CreateFileAction(filesystem))
            registry.register(ProcessAction(process_manager, workspace_manager))
            executor = ActionExecutor(registry, workspace_manager=workspace_manager)
            orchestrator = Orchestrator(executor, process_manager=process_manager)

            actions = [
                ActionRequest(
                    "process",
                    {
                        "executable": "flutter",
                        "arguments": ["test"],
                        "cwd": "demo",
                        "timeout": 30,
                    },
                ),
                ActionRequest(
                    "create_file",
                    {
                        "path": "demo/should-not-be-created-after-cancel.txt",
                        "content": "unexpected",
                    },
                ),
            ]

            results = orchestrator.execute(actions, request_id="product-e2e-cancel")

            self.assertEqual(len(results), 1)
            self.assertFalse(results[0].result.success)
            self.assertTrue(results[0].result.data["cancelled"])
            self.assertIsNone(results[0].result.data["return_code"])
            self.assertFalse(
                (project / "should-not-be-created-after-cancel.txt").exists()
            )
            self.assertEqual(
                [call["executable"] for call in process_manager.calls],
                ["flutter"],
            )


if __name__ == "__main__":
    unittest.main()
