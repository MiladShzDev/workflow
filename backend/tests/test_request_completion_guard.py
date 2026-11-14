import unittest

from agent.core.request_state import RequestStateManager


class EmptyRequestStore:
    def load_all(self):
        return {}

    def save(self, request_id, state):
        return None


class RequestCompletionGuardTests(unittest.TestCase):
    def setUp(self):
        self.manager = RequestStateManager(store=EmptyRequestStore())
        self.request_id = "request-task-completion"
        self.manager.requests[self.request_id] = {
            "request_id": self.request_id,
            "computer_use_enabled": True,
            "status": "awaiting_computer_use",
            "computer_use_execution_admitted": False,
        }

    def test_active_computer_use_request_runs_completion_callback_without_admission_mutation(self):
        called = []
        accepted, result = self.manager.run_if_computer_use_completion_active(
            self.request_id,
            lambda: called.append("completed") or {"session_status": "completed"},
        )
        self.assertTrue(accepted)
        self.assertEqual(result, {"session_status": "completed"})
        self.assertEqual(called, ["completed"])
        self.assertFalse(self.manager.get(self.request_id)["computer_use_execution_admitted"])

    def test_terminal_request_rejects_completion_callback(self):
        self.manager.requests[self.request_id]["status"] = "completed"
        called = []
        accepted, result = self.manager.run_if_computer_use_completion_active(
            self.request_id,
            lambda: called.append("must-not-run"),
        )
        self.assertFalse(accepted)
        self.assertEqual(result["completion_rejected"], "parent_request_not_active")
        self.assertEqual(called, [])

    def test_in_flight_computer_use_admission_rejects_completion_callback(self):
        self.manager.requests[self.request_id]["computer_use_execution_admitted"] = True
        called = []
        accepted, result = self.manager.run_if_computer_use_completion_active(
            self.request_id,
            lambda: called.append("must-not-run"),
        )
        self.assertFalse(accepted)
        self.assertEqual(
            result["completion_rejected"],
            "computer_use_execution_still_admitted",
        )
        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
