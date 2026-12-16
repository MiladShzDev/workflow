import unittest

from agent.actions.models import ActionRequest, ActionResult
from agent.orchestrator import Orchestrator


class _ActionExecutor:
    def execute(self, request):
        return ActionResult(
            success=True,
            message=f"executed {request.name}",
        )


class OrchestratorRequestIdentityTests(unittest.TestCase):

    def test_request_identity_is_preserved_on_runtime_results(self):
        orchestrator = Orchestrator(_ActionExecutor())
        results = orchestrator.execute(
            [ActionRequest(name="read_file", parameters={"path": "a.txt"})],
            request_id="request-123",
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].request_id, "request-123")
        self.assertEqual(results[0].request.name, "read_file")
        self.assertTrue(results[0].result.success)

    def test_invalid_request_identity_fails_before_planning(self):
        orchestrator = Orchestrator(_ActionExecutor())

        with self.assertRaises(ValueError):
            orchestrator.execute([], request_id=" ")

    def test_legacy_call_without_request_identity_remains_supported(self):
        orchestrator = Orchestrator(_ActionExecutor())
        results = orchestrator.execute(
            [ActionRequest(name="read_file", parameters={"path": "a.txt"})]
        )

        self.assertEqual(len(results), 1)
        self.assertIsNone(results[0].request_id)


if __name__ == "__main__":
    unittest.main()
