import tempfile
import threading
import unittest

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class RequestStateComputerUseCompletionTests(unittest.TestCase):
    def _active_manager(self, *, before_complete, prepare_complete=None):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        manager = RequestStateManager(
            RequestStore(temporary.name),
            before_complete=before_complete,
            prepare_complete=prepare_complete,
        )
        manager.create(
            "request-task-completion",
            "provider-api",
            "open and verify editor",
            computer_use_enabled=True,
        )
        self.assertTrue(manager.update_status("request-task-completion", "queued"))
        self.assertTrue(manager.update_status("request-task-completion", "running"))
        return manager

    def test_completion_guard_runs_before_parent_request_becomes_terminal(self):
        observed_states = []
        manager = None

        def before_complete(request_id):
            observed_states.append(manager.get(request_id)["status"])
            return True

        manager = self._active_manager(before_complete=before_complete)
        self.assertTrue(manager.set_response(
            "request-task-completion",
            {"success": True, "status": "completed"},
        ))
        self.assertEqual(observed_states, ["running"])
        self.assertEqual(manager.get("request-task-completion")["status"], "completed")

    def test_prepared_flag_without_backend_commit_hook_fails_closed(self):
        manager = self._active_manager(before_complete=None)
        self.assertTrue(manager.set_response(
            "request-task-completion",
            {"success": True, "status": "completed"},
            completion_prepared=True,
        ))
        state = manager.get("request-task-completion")
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "computer_use_task_completion_unverified",
        )

    def test_failed_completion_guard_prevents_parent_request_success(self):
        manager = self._active_manager(before_complete=lambda _request_id: False)
        self.assertTrue(manager.set_response(
            "request-task-completion",
            {"success": True, "status": "completed"},
        ))
        state = manager.get("request-task-completion")
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["response"]["reason"], "computer_use_task_completion_unverified")
        self.assertIs(state["response"]["success"], False)

    def test_completion_guard_serializes_against_parent_cancellation(self):
        entered = threading.Event()
        release = threading.Event()
        cancellation_finished = threading.Event()
        results = {}

        def before_complete(_request_id):
            entered.set()
            self.assertTrue(release.wait(2))
            return True

        manager = self._active_manager(before_complete=before_complete)

        def complete():
            results["complete"] = manager.set_response(
                "request-task-completion",
                {"success": True, "status": "completed"},
            )

        def cancel():
            results["cancel"] = manager.cancel("request-task-completion")
            cancellation_finished.set()

        completion_thread = threading.Thread(target=complete)
        completion_thread.start()
        self.assertTrue(entered.wait(2))
        cancellation_thread = threading.Thread(target=cancel)
        cancellation_thread.start()
        self.assertFalse(cancellation_finished.wait(0.05))
        release.set()
        completion_thread.join(2)
        cancellation_thread.join(2)

        self.assertFalse(completion_thread.is_alive())
        self.assertFalse(cancellation_thread.is_alive())
        self.assertTrue(results["complete"])
        self.assertFalse(results["cancel"])
        self.assertEqual(manager.get("request-task-completion")["status"], "completed")

    def test_observation_preparation_runs_outside_lock_so_cancellation_can_win(self):
        preparation_entered = threading.Event()
        release_preparation = threading.Event()
        cancellation_finished = threading.Event()
        results = {}

        def prepare(_request_id):
            preparation_entered.set()
            self.assertTrue(release_preparation.wait(2))
            return True

        manager = self._active_manager(
            before_complete=lambda _request_id: True,
            prepare_complete=prepare,
        )

        def complete():
            results["complete"] = manager.set_response(
                "request-task-completion",
                {"success": True, "status": "completed"},
            )

        def cancel():
            results["cancel"] = manager.cancel("request-task-completion")
            cancellation_finished.set()

        completion_thread = threading.Thread(target=complete)
        completion_thread.start()
        self.assertTrue(preparation_entered.wait(2))
        cancellation_thread = threading.Thread(target=cancel)
        cancellation_thread.start()
        self.assertTrue(cancellation_finished.wait(0.5))
        self.assertTrue(results["cancel"])
        release_preparation.set()
        completion_thread.join(2)
        cancellation_thread.join(2)
        self.assertFalse(completion_thread.is_alive())
        self.assertFalse(cancellation_thread.is_alive())
        self.assertFalse(results["complete"])
        self.assertEqual(manager.get("request-task-completion")["status"], "cancelled")

    def test_restart_recovers_durable_task_completion_before_failing_request(self):
        calls = []
        manager = self._active_manager(
            before_complete=lambda request_id: calls.append(request_id) or True,
        )
        self.assertEqual(manager.recover_interrupted_requests(), 1)
        state = manager.get("request-task-completion")
        self.assertEqual(state["status"], "completed")
        self.assertEqual(
            state["response"]["reason"],
            "computer_use_task_completion_recovered",
        )
        self.assertEqual(calls, ["request-task-completion"])

    def test_restart_still_fails_closed_without_durable_task_completion(self):
        manager = self._active_manager(before_complete=lambda _request_id: False)
        self.assertEqual(manager.recover_interrupted_requests(), 1)
        state = manager.get("request-task-completion")
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "Execution interrupted by process restart",
        )

    def test_explicit_task_rejection_is_terminal_from_running_and_awaiting_states(self):
        for initial_status in ("running", "awaiting_computer_use"):
            with self.subTest(initial_status=initial_status):
                with tempfile.TemporaryDirectory() as directory:
                    terminal_requests = []
                    manager = RequestStateManager(
                        RequestStore(directory),
                        on_terminal=terminal_requests.append,
                    )
                    request_id = f"request-task-rejected-{initial_status}"
                    manager.create(
                        request_id,
                        "provider-api",
                        "open and verify editor",
                        computer_use_enabled=True,
                    )
                    self.assertTrue(manager.update_status(request_id, "queued"))
                    self.assertTrue(manager.update_status(request_id, "running"))
                    if initial_status == "awaiting_computer_use":
                        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))

                    self.assertTrue(manager.set_response(
                        request_id,
                        {
                            "success": False,
                            "status": "rejected",
                            "reason": "user_rejected_task",
                        },
                    ))

                    state = manager.get(request_id)
                    self.assertEqual(state["status"], "rejected")
                    self.assertEqual(state["response"]["reason"], "user_rejected_task")
                    self.assertEqual(terminal_requests, [request_id])

    def test_non_computer_use_completion_does_not_call_guard(self):
        calls = []
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        manager = RequestStateManager(
            RequestStore(temporary.name),
            before_complete=lambda request_id: calls.append(request_id) or True,
        )
        manager.create("ordinary-request", "provider-api", "hello")
        self.assertTrue(manager.update_status("ordinary-request", "queued"))
        self.assertTrue(manager.update_status("ordinary-request", "running"))
        self.assertTrue(manager.set_response(
            "ordinary-request",
            {"success": True, "status": "completed"},
        ))
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
