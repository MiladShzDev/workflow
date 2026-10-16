import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from agent.actions.models import Action, ActionRequest
from agent.actions.registry import ActionRegistry
from agent.actions.validator import ActionValidator
from agent.workspace import WorkspaceManager


class StubAction(Action):
    def __init__(self, name: str):
        self.name = name

    def execute(self, request: ActionRequest):
        raise NotImplementedError


class ActionValidatorParameterTypeTests(unittest.TestCase):

    def setUp(self):
        self.registry = ActionRegistry()
        for name in (
            "create_file",
            "write_file",
            "read_file",
            "delete_file",
            "move_file",
            "create_directory",
            "list_files",
            "search_files",
            "command",
            "git",
        ):
            self.registry.register(StubAction(name))

        self.temp_dir = tempfile.TemporaryDirectory()
        workspace = Path(self.temp_dir.name)
        self.workspace_manager = Mock(spec=WorkspaceManager)
        self.workspace_manager.get_workspace.return_value = workspace

        self.command_executor = Mock()
        self.command_executor.is_allowed.return_value = True
        self.command_executor.validate_workspace_arguments.return_value = True

        self.validator = ActionValidator(
            self.registry,
            workspace_manager=self.workspace_manager,
            command_executor=self.command_executor,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_write_file_rejects_non_string_content(self):
        result = self.validator.validate(
            ActionRequest(
                name="write_file",
                parameters={"path": "file.txt", "content": 123},
            )
        )

        self.assertFalse(result.success)
        self.assertIn("content must be a string", result.message)

    def test_create_file_rejects_non_string_path(self):
        result = self.validator.validate(
            ActionRequest(
                name="create_file",
                parameters={"path": 123},
            )
        )

        self.assertFalse(result.success)
        self.assertIn("path must be a string", result.message)

    def test_create_file_requires_explicit_content(self):
        result = self.validator.validate(
            ActionRequest(
                name="create_file",
                parameters={"path": "file.txt"},
            )
        )

        self.assertFalse(result.success)
        self.assertEqual(result.message, "File content is required")

    def test_create_file_rejects_null_content(self):
        result = self.validator.validate(
            ActionRequest(
                name="create_file",
                parameters={"path": "file.txt", "content": None},
            )
        )

        self.assertFalse(result.success)
        self.assertEqual(result.message, "File content must be a string")

    def test_command_rejects_non_string_command(self):
        result = self.validator.validate(
            ActionRequest(
                name="command",
                parameters={"command": ["echo", "ok"]},
            )
        )

        self.assertFalse(result.success)
        self.assertIn("Command must be a string", result.message)
        self.command_executor.is_allowed.assert_not_called()

    def test_command_rejects_non_string_cwd(self):
        result = self.validator.validate(
            ActionRequest(
                name="command",
                parameters={
                    "command": "echo ok",
                    "cwd": 123,
                },
            )
        )

        self.assertFalse(result.success)
        self.assertIn("cwd must be a string", result.message)

    def test_search_rejects_non_string_query(self):
        result = self.validator.validate(
            ActionRequest(
                name="search_files",
                parameters={"query": 123},
            )
        )

        self.assertFalse(result.success)
        self.assertIn("query must be a string", result.message)

    def test_valid_typed_write_file_still_passes(self):
        result = self.validator.validate(
            ActionRequest(
                name="write_file",
                parameters={"path": "file.txt", "content": "ok"},
            )
        )

        self.assertTrue(result.success)

    def test_workspace_path_validation_canonicalizes_symlinked_workspace(self):
        workspace = Path(self.temp_dir.name) / "workspace"
        workspace.mkdir()
        workspace_alias = Path(self.temp_dir.name) / "workspace-alias"
        workspace_alias.symlink_to(workspace, target_is_directory=True)
        self.workspace_manager.get_workspace.return_value = workspace_alias

        result = self.validator.validate(
            ActionRequest(
                name="write_file",
                parameters={"path": "file.txt", "content": "ok"},
            )
        )

        self.assertTrue(result.success)


if __name__ == "__main__":
    unittest.main()
