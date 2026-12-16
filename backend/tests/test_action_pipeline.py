import unittest

from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.actions.executor import ActionExecutor
from agent.orchestrator import Orchestrator
from agent.planner.planner import ActionPlanner


class FakeAction(Action):

    def __init__(self, name, result=None):
        self.name = name
        self.result = result or ActionResult(
            success=True,
            message=f"executed: {name}",
        )
        self.requests = []

    def execute(self, request):
        self.requests.append(request)
        return self.result


class ActionPipelineTests(unittest.TestCase):

    def test_planner_orders_actions_deterministically(self):
        planner = ActionPlanner()

        actions = [
            ActionRequest(
                name="command",
                parameters={"command": "echo done"},
            ),
            ActionRequest(
                name="write_file",
                parameters={
                    "path": "test.txt",
                    "content": "hello",
                },
            ),
            ActionRequest(
                name="create_directory",
                parameters={"path": "src"},
            ),
            ActionRequest(
                name="create_file",
                parameters={"path": "main.py"},
            ),
        ]

        planned = planner.plan(actions)

        self.assertEqual(
            [action.name for action in planned],
            [
                "create_directory",
                "create_file",
                "write_file",
                "command",
            ],
        )

    def test_planner_does_not_modify_input(self):
        planner = ActionPlanner()

        actions = [
            ActionRequest(name="command"),
            ActionRequest(name="create_file"),
        ]

        original = list(actions)

        planned = planner.plan(actions)

        self.assertIsNot(planned, actions)
        self.assertEqual(actions, original)

    def test_planner_filters_invalid_requests(self):
        planner = ActionPlanner()

        actions = [
            ActionRequest(name="create_file"),
            "invalid",
            ActionRequest(name=""),
            ActionRequest(
                name="write_file",
                parameters={},
            ),
        ]

        planned = planner.plan(actions)

        self.assertEqual(
            [action.name for action in planned],
            [
                "create_file",
                "write_file",
            ],
        )

    def test_orchestrator_executes_in_order(self):
        registry = ActionRegistry()

        first = FakeAction("first")
        second = FakeAction("second")

        registry.register(first)
        registry.register(second)

        executor = ActionExecutor(registry)
        orchestrator = Orchestrator(executor)

        actions = [
            ActionRequest(name="first"),
            ActionRequest(name="second"),
        ]

        results = orchestrator.execute(actions)

        self.assertEqual(len(results), 2)
        self.assertTrue(all(result.result.success for result in results))
        self.assertEqual(len(first.requests), 1)
        self.assertEqual(len(second.requests), 1)

    def test_orchestrator_stops_after_failure(self):
        registry = ActionRegistry()

        failing = FakeAction(
            "failing",
            ActionResult(
                success=False,
                message="failed",
            ),
        )
        following = FakeAction("following")

        registry.register(failing)
        registry.register(following)

        executor = ActionExecutor(registry)
        orchestrator = Orchestrator(executor)

        actions = [
            ActionRequest(name="failing"),
            ActionRequest(name="following"),
        ]

        results = orchestrator.execute(actions)

        self.assertEqual(len(results), 1)
        self.assertFalse(results[0].result.success)
        self.assertEqual(len(failing.requests), 1)
        self.assertEqual(len(following.requests), 0)

    def test_executor_validates_before_execution(self):
        registry = ActionRegistry()

        action = FakeAction("create_file")
        registry.register(action)

        executor = ActionExecutor(registry)

        result = executor.execute(
            ActionRequest(
                name="create_file",
                parameters={},
            )
        )

        self.assertFalse(result.success)
        self.assertEqual(len(action.requests), 0)

    def test_executor_executes_only_registered_action(self):
        registry = ActionRegistry()

        action = FakeAction("custom_action")
        registry.register(action)

        executor = ActionExecutor(registry)

        result = executor.execute(
            ActionRequest(
                name="custom_action",
            )
        )

        self.assertTrue(result.success)
        self.assertEqual(len(action.requests), 1)

    def test_executor_rejects_unknown_action(self):
        registry = ActionRegistry()
        executor = ActionExecutor(registry)

        result = executor.execute(
            ActionRequest(
                name="unknown_action",
            )
        )

        self.assertFalse(result.success)
        self.assertIn(
            "Action not found",
            result.message,
        )


if __name__ == "__main__":
    unittest.main()
