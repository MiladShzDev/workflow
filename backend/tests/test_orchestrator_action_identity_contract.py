import unittest
from unittest.mock import Mock

from agent.actions.models import ActionExecutionResult, ActionRequest, ActionResult
from agent.orchestrator import Orchestrator


class OrchestratorActionIdentityContractTests(unittest.TestCase):
    def test_execute_preserves_planned_action_identity(self):
        create_file = ActionRequest(
            name="create_file",
            parameters={"path": "a.txt"},
        )
        command = ActionRequest(
            name="command",
            parameters={"command": "pwd"},
        )

        executor = Mock()
        executor.execute.side_effect = [
            ActionResult(success=True, message="created", data={"path": "a.txt"}),
            ActionResult(success=False, message="command failed", data={}),
        ]

        orchestrator = Orchestrator(executor)
        results = orchestrator.execute([command, create_file])

        self.assertEqual(len(results), 2)
        self.assertIsInstance(results[0], ActionExecutionResult)
        self.assertIs(results[0].request, create_file)
        self.assertIs(results[0].result, executor.execute.side_effect[0])
        self.assertIs(results[1].request, command)
        self.assertFalse(results[1].result.success)
        self.assertEqual(
            [call.args[0] for call in executor.execute.call_args_list],
            [create_file, command],
        )

    def test_execute_stops_after_failure_and_keeps_failure_identity(self):
        write_file = ActionRequest(
            name="write_file",
            parameters={"path": "a.txt", "content": "x"},
        )
        command = ActionRequest(
            name="command",
            parameters={"command": "pwd"},
        )
        read_file = ActionRequest(
            name="read_file",
            parameters={"path": "a.txt"},
        )

        executor = Mock()
        executor.execute.side_effect = [
            ActionResult(success=False, message="write failed", data={}),
        ]

        orchestrator = Orchestrator(executor)
        results = orchestrator.execute([command, read_file, write_file])

        self.assertEqual(len(results), 1)
        self.assertIs(results[0].request, write_file)
        self.assertEqual(results[0].result.message, "write failed")
        executor.execute.assert_called_once_with(write_file)


if __name__ == "__main__":
    unittest.main()
