import tempfile
import unittest
from pathlib import Path

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class RequestStateRecoveryTests(unittest.TestCase):
    def test_running_request_is_failed_after_explicit_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("running-001", "provider_a", "execute task")
            self.assertTrue(manager.update_status("running-001", "queued"))
            self.assertTrue(manager.update_status("running-001", "running"))

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(reloaded.get("running-001")["status"], "running")
            self.assertEqual(reloaded.recover_interrupted_requests(), 1)
            state = reloaded.get("running-001")

            self.assertEqual(state["status"], "failed")
            self.assertEqual(
                state["response"],
                {
                    "success": False,
                    "status": "failed",
                    "reason": "Execution interrupted by process restart",
                },
            )

    def test_queued_request_is_failed_after_explicit_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("queued-001", "provider_a", "execute task")
            self.assertTrue(manager.update_status("queued-001", "queued"))

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(reloaded.get("queued-001")["status"], "queued")
            self.assertEqual(reloaded.recover_interrupted_requests(), 1)
            state = reloaded.get("queued-001")

            self.assertEqual(state["status"], "failed")
            self.assertEqual(
                state["response"]["reason"],
                "Execution interrupted by process restart",
            )

    def test_multiple_interrupted_requests_are_recovered_together(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)

            manager.create("queued-batch-001", "provider_a", "queued task")
            manager.create("running-batch-001", "provider_b", "running task")
            manager.create("completed-batch-001", "provider_c", "completed task")

            self.assertTrue(
                manager.update_status("queued-batch-001", "queued")
            )
            self.assertTrue(
                manager.update_status("running-batch-001", "queued")
            )
            self.assertTrue(
                manager.update_status("running-batch-001", "running")
            )
            self.assertTrue(
                manager.update_status("completed-batch-001", "queued")
            )
            self.assertTrue(
                manager.update_status("completed-batch-001", "running")
            )
            self.assertTrue(
                manager.set_response(
                    "completed-batch-001",
                    {"success": True, "status": "completed", "result": "ok"},
                )
            )

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(reloaded.recover_interrupted_requests(), 2)

            for request_id in ("queued-batch-001", "running-batch-001"):
                state = reloaded.get(request_id)
                self.assertEqual(state["status"], "failed")
                self.assertEqual(
                    state["response"]["reason"],
                    "Execution interrupted by process restart",
                )

            completed = reloaded.get("completed-batch-001")
            self.assertEqual(completed["status"], "completed")
            self.assertEqual(
                completed["response"],
                {"success": True, "status": "completed", "result": "ok"},
            )

    def test_admitted_computer_use_request_is_failed_after_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            self.assertTrue(manager.register_local_computer_use_request(
                "computer-use-001", "provider_local", "open Calculator",
                model_id="model-local",
            ))
            self.assertTrue(manager.update_status("computer-use-001", "queued"))
            self.assertTrue(manager.update_status("computer-use-001", "running"))
            self.assertTrue(manager.update_status("computer-use-001", "awaiting_computer_use"))
            admitted, _ = manager.run_if_operation_action_active(
                "computer-use-001", "a" * 32,
                lambda: {"action_id": "b" * 32},
            )
            self.assertTrue(admitted)

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(reloaded.get("computer-use-001")["status"], "awaiting_computer_use")
            self.assertEqual(reloaded.recover_interrupted_requests(), 1)
            state = reloaded.get("computer-use-001")
            self.assertEqual(state["status"], "failed")
            self.assertIs(state["computer_use_execution_admitted"], True)
            self.assertEqual(
                state["response"]["reason"],
                "Execution interrupted by process restart",
            )

    def test_terminal_requests_are_unchanged_after_explicit_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("completed-001", "provider_a", "done")
            self.assertTrue(manager.update_status("completed-001", "queued"))
            self.assertTrue(manager.update_status("completed-001", "running"))
            self.assertTrue(
                manager.set_response(
                    "completed-001",
                    {"success": True, "status": "completed", "result": "ok"},
                )
            )

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(reloaded.recover_interrupted_requests(), 0)
            state = reloaded.get("completed-001")

            self.assertEqual(state["status"], "completed")
            self.assertEqual(
                state["response"],
                {"success": True, "status": "completed", "result": "ok"},
            )

    def test_recovery_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("running-002", "provider_a", "execute task")
            self.assertTrue(manager.update_status("running-002", "queued"))
            self.assertTrue(manager.update_status("running-002", "running"))

            self.assertEqual(manager.recover_interrupted_requests(), 1)
            self.assertEqual(manager.recover_interrupted_requests(), 0)
            self.assertEqual(manager.get("running-002")["status"], "failed")


if __name__ == "__main__":
    unittest.main()
