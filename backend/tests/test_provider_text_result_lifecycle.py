import unittest

from agent.execution.execution_engine import ExecutionEngine


class _Context:
    def __init__(self):
        self.updated = []

    def update_task(self, task_index, status, message, execution, actions):
        self.updated.append((task_index, status, message, execution, actions))

    def get_context(self):
        return {"tasks": self.updated}


class ProviderTextResultLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_explanation_only_provider_result_is_successful_even_for_legacy_coding_capability(self):
        context = _Context()
        engine = ExecutionEngine(orchestrator=None, context=context)

        result = await engine._execute_actions(
            project_id="default",
            task="say hello",
            request_id="request-chat",
            provider="chatgpt_web",
            route={"provider": "chatgpt_web"},
            actions=[],
            task_index=0,
            context=context,
            execution_result={
                "result": "hello",
                "metadata": {},
                "raw": None,
                "semantic": {
                    "intent": "explanation_only",
                    "requires_execution": False,
                },
            },
            event_type="response_action_executed",
            started_event_type=None,
            completion_message="provider execution completed",
            failure_message="provider action execution failed",
            capability="coding",
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["execution"]["result"], "hello")
        self.assertEqual(context.updated[0][1], "completed")

    async def test_execution_required_without_actions_remains_failed(self):
        context = _Context()
        engine = ExecutionEngine(orchestrator=None, context=context)

        result = await engine._execute_actions(
            project_id="default",
            task="create the file",
            request_id="request-task",
            provider="chatgpt_web",
            route={"provider": "chatgpt_web"},
            actions=[],
            task_index=0,
            context=context,
            execution_result={
                "result": "I could not produce an executable action.",
                "metadata": {},
                "raw": None,
                "semantic": {
                    "intent": "coding_artifact_generation",
                    "requires_execution": True,
                },
                "non_executable_reason": "provider_response_not_executable",
            },
            event_type="response_action_executed",
            started_event_type=None,
            completion_message="provider execution completed",
            failure_message="provider action execution failed",
            capability="coding",
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["execution"]["reason"],
            "provider_response_not_executable",
        )


if __name__ == "__main__":
    unittest.main()
