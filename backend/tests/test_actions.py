import unittest

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.actions.validator import ActionValidator


class MockAction(Action):
    name = "mock_action"

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:
        return ActionResult(
            success=True,
            message="Mock action executed",
            data=request.parameters,
        )


class ActionValidatorTests(unittest.TestCase):

    def setUp(self):
        self.registry = ActionRegistry()
        self.registry.register(MockAction())
        self.validator = ActionValidator(self.registry)

    def test_valid_action(self):
        request = ActionRequest(
            name="mock_action",
            parameters={"value": "test"},
        )

        result = self.validator.validate(request)

        self.assertTrue(result.success)
        self.assertEqual(result.message, "Action is valid")
        self.assertEqual(
            result.data,
            {"action": "mock_action"},
        )

    def test_invalid_request_type(self):
        result = self.validator.validate("invalid")

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Invalid action request",
        )

    def test_missing_action_name(self):
        request = ActionRequest(
            name="",
            parameters={},
        )

        result = self.validator.validate(request)

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Action name is required",
        )

    def test_invalid_parameters(self):
        request = ActionRequest(
            name="mock_action",
            parameters=[],
        )

        result = self.validator.validate(request)

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Invalid parameters for action: mock_action",
        )

    def test_unknown_action(self):
        request = ActionRequest(
            name="unknown_action",
            parameters={},
        )

        result = self.validator.validate(request)

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Action not found: unknown_action",
        )

    def test_action_name_is_trimmed(self):
        request = ActionRequest(
            name="  mock_action  ",
            parameters={},
        )

        result = self.validator.validate(request)

        self.assertTrue(result.success)
        self.assertEqual(
            result.data,
            {"action": "mock_action"},
        )


class ActionExecutorTests(unittest.TestCase):

    def setUp(self):
        self.registry = ActionRegistry()
        self.registry.register(MockAction())
        self.executor = ActionExecutor(self.registry)

    def test_execute_valid_action(self):
        request = ActionRequest(
            name="mock_action",
            parameters={"value": "hello"},
        )

        result = self.executor.execute(request)

        self.assertTrue(result.success)
        self.assertEqual(
            result.message,
            "Mock action executed",
        )
        self.assertEqual(
            result.data,
            {"value": "hello"},
        )

    def test_execute_unknown_action(self):
        request = ActionRequest(
            name="unknown_action",
            parameters={},
        )

        result = self.executor.execute(request)

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Action not found: unknown_action",
        )

    def test_execute_invalid_request(self):
        result = self.executor.execute("invalid")

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Invalid action request",
        )

    def test_execute_invalid_parameters(self):
        request = ActionRequest(
            name="mock_action",
            parameters=[],
        )

        result = self.executor.execute(request)

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Invalid parameters for action: mock_action",
        )

    def test_execute_trimmed_action_name(self):
        request = ActionRequest(
            name="  mock_action  ",
            parameters={"value": 123},
        )

        result = self.executor.execute(request)

        self.assertTrue(result.success)
        self.assertEqual(
            result.data,
            {"value": 123},
        )


class WorkspaceActionValidatorTests(unittest.TestCase):

    def setUp(self):
        from agent.workspace import WorkspaceManager
        from agent.command_executor import CommandExecutor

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
        ):
            action = MockAction()
            action.name = name
            self.registry.register(action)

        self.workspace_manager = WorkspaceManager()
        self.command_executor = CommandExecutor()

        self.validator = ActionValidator(
            self.registry,
            self.workspace_manager,
            self.command_executor,
        )

    def test_create_file_path_inside_workspace(self):
        result = self.validator.validate(
            ActionRequest(
                name="create_file",
                parameters={"path": "safe.txt"},
            )
        )
        self.assertTrue(result.success)

    def test_create_file_path_outside_workspace(self):
        result = self.validator.validate(
            ActionRequest(
                name="create_file",
                parameters={"path": "../outside.txt"},
            )
        )
        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Path is outside workspace",
        )

    def test_write_file_path_outside_workspace(self):
        result = self.validator.validate(
            ActionRequest(
                name="write_file",
                parameters={
                    "path": "../../outside.txt",
                    "content": "blocked",
                },
            )
        )
        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Path is outside workspace",
        )

    def test_move_file_rejects_destination_outside_workspace(self):
        result = self.validator.validate(
            ActionRequest(
                name="move_file",
                parameters={
                    "source": "source.txt",
                    "destination": "../outside.txt",
                },
            )
        )
        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Path is outside workspace",
        )

    def test_command_allows_registered_safe_command(self):
        result = self.validator.validate(
            ActionRequest(
                name="command",
                parameters={"command": "ls"},
            )
        )
        self.assertTrue(result.success)

    def test_command_rejects_blocked_command(self):
        result = self.validator.validate(
            ActionRequest(
                name="command",
                parameters={"command": "rm -rf test.txt"},
            )
        )
        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Command is not allowed",
        )

    def test_command_rejects_shell_injection_via_disallowed_executable(self):
        result = self.validator.validate(
            ActionRequest(
                name="command",
                parameters={
                    "command": "ls; rm -rf test.txt",
                },
            )
        )
        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Command is not allowed",
        )

    def test_command_rejects_cwd_outside_workspace(self):
        result = self.validator.validate(
            ActionRequest(
                name="command",
                parameters={
                    "command": "ls",
                    "cwd": "../outside",
                },
            )
        )
        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Path is outside workspace",
        )

    def test_command_rejects_invalid_timeout(self):
        result = self.validator.validate(
            ActionRequest(
                name="command",
                parameters={
                    "command": "ls",
                    "timeout": 301,
                },
            )
        )
        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Invalid command timeout",
        )


if __name__ == "__main__":
    unittest.main()