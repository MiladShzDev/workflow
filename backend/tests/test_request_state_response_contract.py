import unittest

from agent.core.request_state import RequestStateManager


class RequestStateResponseContractTests(unittest.TestCase):

    def _create_running_request(self, manager, request_id):
        manager.create(request_id, "auto", "test prompt")
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))

    def test_malformed_dict_response_fails_closed(self):
        manager = RequestStateManager()
        request_id = "request-state-malformed-dict"
        self._create_running_request(manager, request_id)

        self.assertTrue(
            manager.set_response(
                request_id,
                {"message": "unexpected payload"},
            )
        )

        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "Invalid execution response",
        )

    def test_non_dict_response_fails_closed(self):
        manager = RequestStateManager()
        request_id = "request-state-non-dict"
        self._create_running_request(manager, request_id)

        self.assertTrue(
            manager.set_response(
                request_id,
                ["unexpected"],
            )
        )

        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "Invalid execution response",
        )

    def test_explicit_success_false_remains_failed(self):
        manager = RequestStateManager()
        request_id = "request-state-explicit-failure"
        self._create_running_request(manager, request_id)

        response = {
            "success": False,
            "reason": "provider failed",
        }

        self.assertTrue(
            manager.set_response(request_id, response)
        )

        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["response"], response)

    def test_explicit_cancelled_status_is_terminal(self):
        manager = RequestStateManager()
        request_id = "request-state-cancelled-response"
        self._create_running_request(manager, request_id)

        response = {
            "success": False,
            "status": "cancelled",
            "reason": "provider cancellation",
        }

        self.assertTrue(
            manager.set_response(request_id, response)
        )

        state = manager.get(request_id)
        self.assertEqual(state["status"], "cancelled")
        self.assertEqual(state["response"], response)


if __name__ == "__main__":
    unittest.main()
