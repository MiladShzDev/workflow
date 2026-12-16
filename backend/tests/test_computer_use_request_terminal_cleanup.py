import tempfile
import unittest

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class ComputerUseRequestTerminalCleanupTests(unittest.TestCase):
    def test_set_response_cleans_after_completed_transition(self):
        with tempfile.TemporaryDirectory() as directory:
            cleaned = []
            manager = RequestStateManager(
                RequestStore(directory),
                on_terminal=cleaned.append,
                before_complete=lambda _request_id: True,
                prepare_complete=lambda _request_id: True,
            )
            manager.create("request-completed", "local", "prompt", computer_use_enabled=True)
            self.assertTrue(manager.update_status("request-completed", "queued"))
            self.assertTrue(manager.update_status("request-completed", "running"))

            self.assertTrue(manager.set_response("request-completed", {
                "success": True,
                "result": "done",
            }))

            self.assertEqual(manager.get("request-completed")["status"], "completed")
            self.assertEqual(cleaned, ["request-completed"])

    def test_set_response_fails_closed_without_task_finalizer(self):
        with tempfile.TemporaryDirectory() as directory:
            cleaned = []
            manager = RequestStateManager(
                RequestStore(directory),
                on_terminal=cleaned.append,
            )
            manager.create("request-unverified", "local", "prompt", computer_use_enabled=True)
            self.assertTrue(manager.update_status("request-unverified", "queued"))
            self.assertTrue(manager.update_status("request-unverified", "running"))

            self.assertTrue(manager.set_response("request-unverified", {
                "success": True,
                "result": "done",
            }))

            state = manager.get("request-unverified")
            self.assertEqual(state["status"], "failed")
            self.assertEqual(
                state["response"]["reason"],
                "computer_use_task_completion_unverified",
            )
            self.assertEqual(cleaned, ["request-unverified"])

    def test_cancel_cleans_after_persisting_cancelled_state(self):
        with tempfile.TemporaryDirectory() as directory:
            cleaned = []
            manager = RequestStateManager(
                RequestStore(directory),
                on_terminal=cleaned.append,
            )
            manager.create("request-cancelled", "local", "prompt", computer_use_enabled=True)
            self.assertTrue(manager.update_status("request-cancelled", "queued"))

            self.assertTrue(manager.cancel("request-cancelled"))

            self.assertEqual(manager.get("request-cancelled")["status"], "cancelled")
            self.assertEqual(cleaned, ["request-cancelled"])

    def test_terminal_update_status_cleans_failed_request(self):
        with tempfile.TemporaryDirectory() as directory:
            cleaned = []
            manager = RequestStateManager(
                RequestStore(directory),
                on_terminal=cleaned.append,
            )
            manager.create("request-failed", "local", "prompt", computer_use_enabled=True)

            self.assertTrue(manager.update_status("request-failed", "failed"))

            self.assertEqual(cleaned, ["request-failed"])

    def test_recovery_cleans_interrupted_computer_use_request(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            first = RequestStateManager(store)
            first.create("request-recovered", "local", "prompt", computer_use_enabled=True)
            self.assertTrue(first.update_status("request-recovered", "queued"))
            self.assertTrue(first.update_status("request-recovered", "running"))

            cleaned = []
            recovered = RequestStateManager(
                RequestStore(directory),
                on_terminal=cleaned.append,
            )
            self.assertEqual(recovered.recover_interrupted_requests(), 1)

            self.assertEqual(recovered.get("request-recovered")["status"], "failed")
            self.assertEqual(cleaned, ["request-recovered"])

    def test_cleanup_failure_does_not_change_durable_terminal_state(self):
        with tempfile.TemporaryDirectory() as directory:
            def failing_cleanup(_request_id):
                raise OSError("simulated cleanup failure")

            manager = RequestStateManager(
                RequestStore(directory),
                on_terminal=failing_cleanup,
            )
            manager.create("request-cleanup-failure", "local", "prompt", computer_use_enabled=True)

            with self.assertLogs("agent.core.request_state", level="ERROR"):
                self.assertTrue(manager.update_status("request-cleanup-failure", "failed"))

            restored = RequestStateManager(RequestStore(directory))
            self.assertEqual(restored.get("request-cleanup-failure")["status"], "failed")

    def test_cleanup_callback_failure_is_retried_by_periodic_sweep(self):
        with tempfile.TemporaryDirectory() as directory:
            attempts = []

            def flaky_cleanup(request_id):
                attempts.append(request_id)
                if len(attempts) == 1:
                    raise OSError("temporary filesystem failure")

            manager = RequestStateManager(
                RequestStore(directory),
                on_terminal=flaky_cleanup,
            )
            manager.create("request-retry", "local", "prompt", computer_use_enabled=True)

            with self.assertLogs("agent.core.request_state", level="ERROR"):
                self.assertTrue(manager.update_status("request-retry", "failed"))

            self.assertEqual(manager.retry_terminal_cleanup(), 1)
            self.assertEqual(attempts, ["request-retry", "request-retry"])
            self.assertEqual(manager.retry_terminal_cleanup(), 0)

    def test_non_computer_use_terminal_request_does_not_invoke_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            cleaned = []
            manager = RequestStateManager(
                RequestStore(directory),
                on_terminal=cleaned.append,
            )
            manager.create("ordinary-request", "local", "prompt")

            self.assertTrue(manager.update_status("ordinary-request", "failed"))
            self.assertEqual(cleaned, [])


if __name__ == "__main__":
    unittest.main()
