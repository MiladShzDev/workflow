import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class RequestStatePersistenceTests(unittest.TestCase):

    def setUp(self):
        self._temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)

    def _new_isolated_manager(self):
        return RequestStateManager(RequestStore(self._temporary_directory.name))


    def test_request_state_survives_manager_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            first = RequestStateManager(store)

            first.create("request-1", "chatgpt_web", "hello")
            self.assertTrue(first.update_status("request-1", "queued"))
            self.assertTrue(first.update_status("request-1", "running"))
            self.assertTrue(first.set_response("request-1", {
                "success": True,
                "result": "hello",
            }))

            second = RequestStateManager(RequestStore(directory))
            state = second.get("request-1")

            self.assertIsNotNone(state)
            self.assertEqual(state["status"], "completed")
            self.assertEqual(state["provider"], "chatgpt_web")
            self.assertIs(state["computer_use_enabled"], False)
            self.assertEqual(state["response"]["result"], "hello")

    def test_computer_use_request_intent_survives_manager_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            first = RequestStateManager(RequestStore(directory))
            first.create(
                "request-computer-use",
                "chatgpt_web",
                "inspect screen",
                computer_use_enabled=True,
            )

            second = RequestStateManager(RequestStore(directory))
            state = second.get("request-computer-use")

            self.assertIsNotNone(state)
            self.assertIs(state["computer_use_enabled"], True)

    def test_task_level_computer_use_binding_survives_manager_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            first = RequestStateManager(RequestStore(directory))
            first.create(
                "request-task-cu",
                "provider-api",
                "inspect the application",
                computer_use_enabled=True,
                conversation_id="a" * 32,
                computer_use_provider_id="provider-api",
                computer_use_model_id="gpt-4o-mini",
                computer_use_provider_fingerprint="b" * 64,
            )
            restored = RequestStateManager(RequestStore(directory))
            state = restored.get("request-task-cu")
            self.assertEqual(state["conversation_id"], "a" * 32)
            self.assertEqual(state["computer_use_provider_id"], "provider-api")
            self.assertEqual(state["computer_use_model_id"], "gpt-4o-mini")
            self.assertEqual(state["computer_use_provider_fingerprint"], "b" * 64)

    def test_computer_use_session_transition_accepts_unexpired_request_deadline(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create(
                "request-cu-active-deadline",
                "provider-api",
                "inspect screen",
                computer_use_enabled=True,
                conversation_id="a" * 32,
                computer_use_provider_id="provider-api",
                computer_use_model_id="model-local",
                computer_use_provider_fingerprint="b" * 64,
            )
            self.assertTrue(manager.update_status("request-cu-active-deadline", "queued"))
            self.assertTrue(manager.update_status("request-cu-active-deadline", "running"))

            binding = {
                "request_id": "request-cu-active-deadline",
                "conversation_id": "a" * 32,
                "provider_id": "provider-api",
                "model_id": "model-local",
                "provider_fingerprint": "b" * 64,
            }
            result = manager.run_computer_use_session_transition(
                "request-cu-active-deadline",
                session_binding=binding,
                transition=lambda state: state["status"],
            )

            self.assertEqual(result, "running")

    def test_computer_use_session_transition_rejects_expired_request_deadline(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create(
                "request-cu-expired-deadline",
                "provider-api",
                "inspect screen",
                computer_use_enabled=True,
                conversation_id="c" * 32,
                computer_use_provider_id="provider-api",
                computer_use_model_id="model-local",
                computer_use_provider_fingerprint="d" * 64,
            )
            self.assertTrue(manager.update_status("request-cu-expired-deadline", "queued"))
            self.assertTrue(manager.update_status("request-cu-expired-deadline", "running"))
            manager.requests["request-cu-expired-deadline"]["deadline_at"] = (
                datetime.now(timezone.utc) - timedelta(seconds=1)  # noqa: UP017 - preserve Python 3.10 support
            ).isoformat()

            binding = {
                "request_id": "request-cu-expired-deadline",
                "conversation_id": "c" * 32,
                "provider_id": "provider-api",
                "model_id": "model-local",
                "provider_fingerprint": "d" * 64,
            }
            with self.assertRaisesRegex(RuntimeError, "deadline has elapsed"):
                manager.run_computer_use_session_transition(
                    "request-cu-expired-deadline",
                    session_binding=binding,
                    transition=lambda state: state["status"],
                )

    def test_task_computer_use_deadline_is_persisted_from_admission(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create(
                "request-cu-deadline", "provider-api", "inspect screen",
                computer_use_enabled=True,
                computer_use_deadline_seconds=45,
            )
            restored = RequestStateManager(RequestStore(directory))
            state = restored.get("request-cu-deadline")
            self.assertIsInstance(state.get("deadline_at"), str)
            deadline = __import__("datetime").datetime.fromisoformat(state["deadline_at"])
            created = __import__("datetime").datetime.fromisoformat(state["created_at"])
            self.assertAlmostEqual((deadline - created).total_seconds(), 45, delta=0.01)

    def test_local_computer_use_request_registration_is_idempotent_and_persisted(self):
        with tempfile.TemporaryDirectory() as directory:
            first = RequestStateManager(RequestStore(directory))
            self.assertTrue(first.register_local_computer_use_request(
                "local-request-1", "provider-local", "inspect screen", model_id="model.gguf",
            ))
            self.assertTrue(first.register_local_computer_use_request(
                "local-request-1", "provider-local", "inspect screen", model_id="model.gguf",
            ))
            state = first.get("local-request-1")
            self.assertEqual(state["status"], "created")
            self.assertIs(state["computer_use_enabled"], True)
            self.assertEqual(state["provider"], "provider-local")
            self.assertEqual(state["computer_use_model_id"], "model.gguf")

            second = RequestStateManager(RequestStore(directory))
            restored = second.get("local-request-1")
            self.assertIsNotNone(restored)
            self.assertIs(restored["computer_use_enabled"], True)
            self.assertEqual(restored["prompt"], "inspect screen")
            self.assertEqual(restored["computer_use_model_id"], "model.gguf")
            self.assertFalse(first.register_local_computer_use_request(
                "local-request-1", "provider-local", "inspect screen", model_id="other-model",
            ))

    def test_local_computer_use_registration_never_upgrades_or_reopens_requests(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create("ordinary-request", "provider-local", "inspect screen")
            self.assertFalse(manager.register_local_computer_use_request(
                "ordinary-request", "provider-local", "inspect screen",
            ))
            manager.create(
                "local-request", "provider-local", "inspect screen",
                computer_use_enabled=True,
            )
            self.assertTrue(manager.update_status("local-request", "queued"))
            self.assertTrue(manager.cancel("local-request"))
            self.assertFalse(manager.register_local_computer_use_request(
                "local-request", "provider-local", "inspect screen",
            ))
            self.assertEqual(manager.get("local-request")["status"], "cancelled")

    def test_restart_recovers_only_admitted_computer_use_sessions(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            for request_id in ("admitted-request", "idle-request"):
                self.assertTrue(manager.register_local_computer_use_request(
                    request_id, "provider-local", "inspect TextEdit",
                    model_id="model.gguf",
                ))
                self.assertTrue(manager.update_status(request_id, "queued"))
                self.assertTrue(manager.update_status(request_id, "running"))
                self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))

            admitted, _ = manager.run_if_computer_use_active(
                "admitted-request",
                lambda: {"claim_id": "opaque"},
            )
            self.assertTrue(admitted)

            restored = RequestStateManager(RequestStore(directory))
            self.assertEqual(restored.recover_interrupted_requests(), 1)
            self.assertEqual(restored.get("admitted-request")["status"], "failed")
            self.assertEqual(restored.get("idle-request")["status"], "awaiting_computer_use")
            self.assertIs(
                restored.get("admitted-request")["computer_use_execution_admitted"],
                True,
            )

    def test_unreadable_recovery_candidate_fields_do_not_abort_independent_requests(self):
        manager = self._new_isolated_manager()
        broken_id = "unreadable-recovery-candidate"
        valid_id = "independent-after-unreadable-candidate"
        for request_id in (broken_id, valid_id):
            manager.create(request_id, "provider-api", "Continue work")
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))

        class UnreadableStatusSnapshot(dict):
            def get(self, key, default=None):
                if key == "status":
                    raise RuntimeError("private recovery snapshot detail")
                return super().get(key, default)

        manager.requests[broken_id] = UnreadableStatusSnapshot(
            manager.requests[broken_id]
        )
        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            self.assertEqual(manager.recover_interrupted_requests(), 1)

        self.assertEqual(manager.requests[broken_id]["status"], "running")
        self.assertEqual(manager.get(valid_id)["status"], "failed")
        output = "\n".join(captured.output)
        self.assertIn("REQUEST_RECOVERY_CANDIDATE_FAILED", output)
        self.assertIn(broken_id, output)
        self.assertIn("RuntimeError", output)
        self.assertNotIn("private recovery snapshot detail", output)

    def test_uncertain_task_completion_recovery_preserves_request_and_continues(self):
        manager = self._new_isolated_manager()
        manager.create(
            "completion-outcome-unknown",
            "provider-api",
            "Complete the approved task",
            computer_use_enabled=True,
        )
        manager.update_status("completion-outcome-unknown", "queued")
        manager.update_status("completion-outcome-unknown", "running")

        manager.create(
            "independent-interrupted-request",
            "provider-api",
            "Continue ordinary work",
        )
        manager.update_status("independent-interrupted-request", "queued")
        manager.update_status("independent-interrupted-request", "running")

        manager._before_complete = Mock(
            side_effect=OSError("private completion persistence detail"),
        )
        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            recovered = manager.recover_interrupted_requests()

        self.assertEqual(recovered, 1)
        self.assertEqual(
            manager.get("completion-outcome-unknown")["status"],
            "running",
        )
        self.assertEqual(
            manager.get("independent-interrupted-request")["status"],
            "failed",
        )
        output = "\n".join(captured.output)
        self.assertIn("OSError", output)
        self.assertNotIn("private completion persistence detail", output)

    def test_live_recovery_snapshot_failure_does_not_abort_independent_requests(self):
        manager = self._new_isolated_manager()
        broken_id = "live-recovery-snapshot-failure"
        valid_id = "independent-recovery-request"
        for request_id in (broken_id, valid_id):
            manager.create(request_id, "provider-api", "Continue work")
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))

        class UncopyableAfterEnumeration:
            def __init__(self):
                self.copy_count = 0

            def __deepcopy__(self, memo):
                self.copy_count += 1
                if self.copy_count > 1:
                    raise RuntimeError("private live Request payload")
                return self

        manager.requests[broken_id]["unavailable_payload"] = UncopyableAfterEnumeration()
        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            self.assertEqual(manager.recover_interrupted_requests(), 1)

        self.assertEqual(manager.get(broken_id)["status"], "running")
        self.assertEqual(manager.get(valid_id)["status"], "failed")
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_RECOVERY_LIVE_SNAPSHOT_COPY_FAILED", output)
        self.assertIn(broken_id, output)
        self.assertIn("RuntimeError", output)
        self.assertNotIn("private live Request payload", output)

    def test_live_completion_recovery_snapshot_failure_preserves_request_and_continues(self):
        manager = self._new_isolated_manager()
        broken_id = "live-completion-snapshot-failure"
        valid_id = "independent-after-completion-snapshot-failure"
        manager.create(
            broken_id,
            "provider-api",
            "Complete approved work",
            computer_use_enabled=True,
        )
        self.assertTrue(manager.update_status(broken_id, "queued"))
        self.assertTrue(manager.update_status(broken_id, "running"))
        manager.create(valid_id, "provider-api", "Continue ordinary work")
        self.assertTrue(manager.update_status(valid_id, "queued"))
        self.assertTrue(manager.update_status(valid_id, "running"))

        class UncopyableAfterEnumeration:
            def __init__(self):
                self.copy_count = 0

            def __deepcopy__(self, memo):
                self.copy_count += 1
                if self.copy_count > 1:
                    raise RuntimeError("private completion Request payload")
                return self

        manager.requests[broken_id]["unavailable_payload"] = UncopyableAfterEnumeration()
        manager._before_complete = Mock(return_value=True)
        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            self.assertEqual(manager.recover_interrupted_requests(), 1)

        self.assertEqual(manager.get(broken_id)["status"], "running")
        self.assertEqual(manager.get(valid_id)["status"], "failed")
        manager._before_complete.assert_called_once_with(broken_id)
        output = "\\n".join(captured.output)
        self.assertIn("COMPUTER_USE_TASK_COMPLETION_RECOVERY_SNAPSHOT_FAILED", output)
        self.assertIn(broken_id, output)
        self.assertIn("RuntimeError", output)
        self.assertNotIn("private completion Request payload", output)

    def test_operation_action_admission_allows_cancellation_without_dropping_its_fence(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.register_local_computer_use_request("operation-request", "local", "open editor")
            manager.update_status("operation-request", "queued")
            manager.update_status("operation-request", "running")
            manager.update_status("operation-request", "awaiting_computer_use")
            op_id = "a" * 32
            action_id = "b" * 32
            admitted, claim = manager.run_if_operation_action_active(
                "operation-request", op_id, lambda: {"action_id": action_id}
            )
            self.assertTrue(admitted)
            self.assertEqual(claim, {"action_id": action_id})
            cancellation_latches = []
            self.assertTrue(manager.cancel(
                "operation-request",
                on_cancel=lambda: cancellation_latches.append("latched") or True,
            ))
            self.assertEqual(cancellation_latches, ["latched"])
            state = manager.get("operation-request")
            self.assertEqual(state["status"], "cancelled")
            self.assertIs(state["computer_use_execution_admitted"], True)
            self.assertEqual(state["computer_use_operation_id"], op_id)
            self.assertEqual(state["computer_use_operation_action_id"], action_id)
            self.assertFalse(manager.complete_computer_use_session("operation-request"))
            self.assertFalse(manager.release_operation_action_admission(
                "operation-request", "c" * 32, action_id
            ))
            self.assertTrue(manager.release_operation_action_admission(
                "operation-request", op_id, action_id
            ))
            self.assertFalse(manager.release_operation_scope("operation-request", op_id))
            self.assertEqual(
                manager.get("operation-request")["computer_use_operation_id"],
                op_id,
            )
            next_admitted, reason = manager.run_if_operation_action_active(
                "operation-request", "c" * 32, lambda: {"action_id": "d" * 32},
            )
            self.assertFalse(next_admitted)
            self.assertEqual(
                reason["admission_rejected"], "request_not_found_or_cancelled"
            )

    def test_approved_operation_is_bound_before_observation_and_persisted(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.register_local_computer_use_request(
                "api-operation-request",
                "provider-api",
                "Inspect the editor",
                model_id="gpt-4o-mini",
            )
            manager.update_status("api-operation-request", "queued")
            manager.update_status("api-operation-request", "running")
            manager.update_status("api-operation-request", "awaiting_computer_use")

            operation_id = "a" * 32
            self.assertTrue(manager.bind_computer_use_operation(
                "api-operation-request",
                operation_id,
                provider_id="provider-api",
                model_id="gpt-4o-mini",
            ))
            self.assertTrue(manager.bind_computer_use_operation(
                "api-operation-request",
                operation_id,
                provider_id="provider-api",
                model_id="gpt-4o-mini",
            ))
            self.assertFalse(manager.bind_computer_use_operation(
                "api-operation-request",
                "b" * 32,
                provider_id="provider-api",
                model_id="gpt-4o-mini",
            ))
            restored = RequestStateManager(RequestStore(directory))
            self.assertEqual(
                restored.get("api-operation-request")["computer_use_operation_id"],
                operation_id,
            )

    def test_terminal_idempotent_operation_action_replay_does_not_acquire_fence(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.register_local_computer_use_request(
                "operation-replay", "local", "open editor"
            )
            manager.update_status("operation-replay", "queued")
            manager.update_status("operation-replay", "running")
            manager.update_status("operation-replay", "awaiting_computer_use")
            replay = {
                "idempotent_replay": True,
                "entry": {"action_id": "b" * 32, "status": "succeeded"},
            }
            admitted, result = manager.run_if_operation_action_active(
                "operation-replay", "a" * 32, lambda: replay
            )
            self.assertTrue(admitted)
            self.assertEqual(result, replay)
            state = manager.get("operation-replay")
            self.assertIsNone(state.get("computer_use_operation_id"))
            self.assertIsNot(state.get("computer_use_execution_admitted"), True)

    def test_operation_admission_rejects_second_operation_and_restart_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.register_local_computer_use_request("operation-recovery", "local", "open editor")
            manager.update_status("operation-recovery", "queued")
            manager.update_status("operation-recovery", "running")
            manager.update_status("operation-recovery", "awaiting_computer_use")
            manager.run_if_operation_action_active("operation-recovery", "d" * 32, lambda: {"action_id": "e" * 32})
            admitted, reason = manager.run_if_operation_action_active("operation-recovery", "f" * 32, lambda: {"action_id": "1" * 32})
            self.assertFalse(admitted)
            self.assertEqual(reason["admission_rejected"], "different_operation_already_bound")
            restored = RequestStateManager(RequestStore(directory))
            self.assertEqual(restored.recover_interrupted_requests(), 1)
            self.assertEqual(restored.get("operation-recovery")["status"], "failed")

    def test_request_store_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            with self.assertRaises(ValueError):
                store.save("../escape", {})


    def test_computer_use_request_can_resume_with_followup_prompt_without_rebinding_user_intent(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            original_prompt = "TextEdit را باز کن و داخل آن بنویس سلام"
            self.assertTrue(manager.register_local_computer_use_request(
                "request-followup", "provider-local", original_prompt,
                model_id="model.gguf",
            ))
            self.assertTrue(manager.update_status("request-followup", "queued"))
            self.assertTrue(manager.update_status("request-followup", "running"))
            self.assertTrue(manager.update_status("request-followup", "awaiting_computer_use"))

            followup_prompt = original_prompt + "\\n\\nCOMPUTER_USE_ACTION_RESULT: trusted observation"
            self.assertTrue(manager.register_local_computer_use_request(
                "request-followup", "provider-local", followup_prompt,
                model_id="model.gguf",
            ))
            state = manager.get("request-followup")
            self.assertEqual(state["status"], "queued")
            self.assertEqual(state["prompt"], original_prompt)
            self.assertEqual(state["computer_use_followup_prompt"], followup_prompt)
            self.assertTrue(manager.update_status("request-followup", "running"))
            self.assertTrue(manager.update_status("request-followup", "awaiting_computer_use"))
            self.assertTrue(manager.update_status("request-followup", "completed"))

    def test_session_completion_is_atomic_with_in_flight_action_admission(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            self.assertTrue(manager.register_local_computer_use_request(
                "request-complete", "local", "inspect TextEdit",
            ))
            self.assertTrue(manager.update_status("request-complete", "queued"))
            self.assertTrue(manager.update_status("request-complete", "running"))
            self.assertTrue(manager.update_status("request-complete", "awaiting_computer_use"))
            admitted, _ = manager.run_if_computer_use_active(
                "request-complete", lambda: {"execution_id": "opaque"},
            )
            self.assertTrue(admitted)
            self.assertFalse(manager.complete_computer_use_session("request-complete"))
            self.assertEqual(manager.get("request-complete")["status"], "awaiting_computer_use")
            self.assertTrue(manager.release_computer_use_execution_admission("request-complete"))
            self.assertTrue(manager.complete_computer_use_session("request-complete"))
            self.assertEqual(manager.get("request-complete")["status"], "completed")
            self.assertIsNone(manager.get("request-complete")["computer_use_followup_prompt"])
            self.assertTrue(manager.complete_computer_use_session("request-complete"))

    def test_computer_use_admission_can_be_released_between_sequential_actions(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            self.assertTrue(manager.register_local_computer_use_request(
                "request-sequential", "local", "open TextEdit and type hello",
            ))
            self.assertTrue(manager.update_status("request-sequential", "queued"))
            self.assertTrue(manager.update_status("request-sequential", "running"))
            self.assertTrue(manager.update_status("request-sequential", "awaiting_computer_use"))
            first_admitted, first_claim = manager.run_if_computer_use_active(
                "request-sequential", lambda: {"execution": "first"},
            )
            self.assertTrue(first_admitted)
            self.assertEqual(first_claim, {"execution": "first"})
            self.assertFalse(manager.cancel("request-sequential"))
            self.assertTrue(manager.release_computer_use_execution_admission("request-sequential"))
            self.assertIs(
                manager.get("request-sequential")["computer_use_execution_admitted"],
                False,
            )
            second_admitted, second_claim = manager.run_if_computer_use_active(
                "request-sequential", lambda: {"execution": "second"},
            )
            self.assertTrue(second_admitted)
            self.assertEqual(second_claim, {"execution": "second"})
            self.assertTrue(manager.release_computer_use_execution_admission("request-sequential"))
            self.assertTrue(manager.cancel("request-sequential"))

    def test_cancel_wins_before_computer_use_admission(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create("request-race", "local", "inspect", computer_use_enabled=True)
            self.assertTrue(manager.update_status("request-race", "queued"))
            operation = Mock(return_value={"claimed": True})

            self.assertTrue(manager.cancel("request-race"))
            admitted, result = manager.run_if_computer_use_active(
                "request-race",
                operation,
            )

            self.assertFalse(admitted)
            self.assertEqual(result, {"admission_rejected": "parent_request_cancelled"})
            operation.assert_not_called()
            self.assertEqual(manager.get("request-race")["status"], "cancelled")

    def test_admission_wins_and_cancel_is_rejected_after_durable_fence(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create("request-race", "local", "inspect", computer_use_enabled=True)
            self.assertTrue(manager.update_status("request-race", "queued"))
            self.assertTrue(manager.update_status("request-race", "running"))
            self.assertTrue(manager.update_status("request-race", "awaiting_computer_use"))
            entered = threading.Event()
            release = threading.Event()
            results = {}

            def claim():
                entered.set()
                self.assertTrue(release.wait(timeout=2))
                return {"claim_id": "opaque"}

            admission_thread = threading.Thread(
                target=lambda: results.setdefault(
                    "admission",
                    manager.run_if_computer_use_active("request-race", claim),
                )
            )
            admission_thread.start()
            self.assertTrue(entered.wait(timeout=2))

            cancel_thread = threading.Thread(
                target=lambda: results.setdefault(
                    "cancel",
                    manager.cancel("request-race"),
                )
            )
            cancel_thread.start()
            release.set()
            admission_thread.join(timeout=2)
            cancel_thread.join(timeout=2)

            self.assertFalse(admission_thread.is_alive())
            self.assertFalse(cancel_thread.is_alive())
            self.assertEqual(results["admission"], (True, {"claim_id": "opaque"}))
            self.assertFalse(results["cancel"])
            state = manager.get("request-race")
            self.assertEqual(state["status"], "awaiting_computer_use")
            self.assertIs(state["computer_use_execution_admitted"], True)

    def test_computer_use_feedback_claim_is_operation_bound_and_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create(
                "request-feedback",
                "provider-feedback",
                "open Calculator",
                computer_use_enabled=True,
                conversation_id="c" * 32,
                computer_use_provider_id="provider-feedback",
                computer_use_model_id="model-feedback",
                computer_use_provider_fingerprint="a" * 64,
            )
            self.assertTrue(manager.update_status("request-feedback", "queued"))
            self.assertTrue(manager.update_status("request-feedback", "running"))
            self.assertTrue(manager.update_status("request-feedback", "awaiting_computer_use"))
            operation_id = "b" * 32
            self.assertTrue(manager.bind_computer_use_operation(
                "request-feedback",
                operation_id,
                provider_id="provider-feedback",
                model_id="model-feedback",
            ))

            self.assertTrue(manager.prepare_computer_use_feedback(
                "request-feedback",
                operation_id=operation_id,
                feedback_digest="d" * 64,
            ))
            self.assertFalse(manager.prepare_computer_use_feedback(
                "request-feedback",
                operation_id=operation_id,
                feedback_digest="d" * 64,
            ))
            state = manager.get("request-feedback")
            self.assertEqual(state["computer_use_feedback_operation_id"], operation_id)
            self.assertEqual(state["computer_use_feedback_digest"], "d" * 64)
            self.assertFalse(manager.clear_computer_use_feedback_preparation(
                "request-feedback",
                operation_id=operation_id,
                feedback_digest="e" * 64,
            ))
            self.assertEqual(
                manager.get("request-feedback")["computer_use_feedback_digest"],
                "d" * 64,
            )
            self.assertTrue(manager.clear_computer_use_feedback_preparation(
                "request-feedback",
                operation_id=operation_id,
                feedback_digest="d" * 64,
            ))
            self.assertNotIn("computer_use_feedback_operation_id", manager.get("request-feedback"))

    def test_feedback_claim_cleanup_rejects_invalid_identity_before_store_access(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            with patch.object(manager.store, "save", wraps=manager.store.save) as save:
                for invalid_request_id in (None, "", "   ", []):
                    with self.subTest(request_id=invalid_request_id):
                        self.assertFalse(manager.clear_computer_use_feedback_preparation(
                            invalid_request_id,
                            operation_id="a" * 32,
                            feedback_digest="d" * 64,
                        ))

                for invalid_operation_id in ("", "A" * 32, "a" * 31, "g" * 32, None):
                    with self.subTest(operation_id=invalid_operation_id):
                        self.assertFalse(manager.clear_computer_use_feedback_preparation(
                            "request-feedback",
                            operation_id=invalid_operation_id,
                            feedback_digest="d" * 64,
                        ))

                save.assert_not_called()
            self.assertEqual(manager.snapshot_requests(), [])

    def test_feedback_claim_cleanup_requires_exact_builtin_identity_values(self):
        class StringSubclass(str):
            def __eq__(self, other):
                raise AssertionError("untrusted string equality must not run")

            __hash__ = str.__hash__

        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            valid_request_id = "request-feedback"
            valid_operation_id = "a" * 32
            valid_digest = "d" * 64

            with patch.object(manager.store, "save", wraps=manager.store.save) as save:
                self.assertFalse(manager.clear_computer_use_feedback_preparation(
                    StringSubclass(valid_request_id),
                    operation_id=valid_operation_id,
                    feedback_digest=valid_digest,
                ))
                self.assertFalse(manager.clear_computer_use_feedback_preparation(
                    valid_request_id,
                    operation_id=StringSubclass(valid_operation_id),
                    feedback_digest=valid_digest,
                ))
                self.assertFalse(manager.clear_computer_use_feedback_preparation(
                    valid_request_id,
                    operation_id=valid_operation_id,
                    feedback_digest=StringSubclass(valid_digest),
                ))

                baseline = {
                    "request_id": valid_request_id,
                    "status": "queued",
                    "computer_use_feedback_operation_id": valid_operation_id,
                    "computer_use_feedback_digest": valid_digest,
                    "computer_use_feedback_state": "queued",
                }
                for field in (
                    "request_id",
                    "status",
                    "computer_use_feedback_operation_id",
                    "computer_use_feedback_digest",
                    "computer_use_feedback_state",
                ):
                    with self.subTest(field=field):
                        state = dict(baseline)
                        state[field] = StringSubclass(state[field])
                        manager.requests[valid_request_id] = state
                        self.assertFalse(manager.clear_computer_use_feedback_preparation(
                            valid_request_id,
                            operation_id=valid_operation_id,
                            feedback_digest=valid_digest,
                        ))

                save.assert_not_called()
            self.assertEqual(manager.requests[valid_request_id]["status"], "queued")

    def test_feedback_claim_preparation_requires_exact_builtin_identity_values(self):
        class StringSubclass(str):
            def __eq__(self, other):
                raise AssertionError("untrusted string equality must not run")

            __hash__ = str.__hash__

        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            valid_request_id = "request-feedback"
            valid_operation_id = "a" * 32
            valid_digest = "d" * 64

            with patch.object(manager.store, "save", wraps=manager.store.save) as save:
                self.assertFalse(manager.prepare_computer_use_feedback(
                    StringSubclass(valid_request_id),
                    operation_id=valid_operation_id,
                    feedback_digest=valid_digest,
                ))
                self.assertFalse(manager.prepare_computer_use_feedback(
                    valid_request_id,
                    operation_id=StringSubclass(valid_operation_id),
                    feedback_digest=valid_digest,
                ))
                self.assertFalse(manager.prepare_computer_use_feedback(
                    valid_request_id,
                    operation_id=valid_operation_id,
                    feedback_digest=StringSubclass(valid_digest),
                ))

                baseline = {
                    "request_id": valid_request_id,
                    "status": "awaiting_computer_use",
                    "computer_use_enabled": True,
                    "computer_use_execution_admitted": False,
                    "computer_use_operation_id": valid_operation_id,
                    "computer_use_feedback_operation_id": None,
                }
                for field in (
                    "request_id",
                    "status",
                    "computer_use_operation_id",
                    "computer_use_feedback_operation_id",
                ):
                    with self.subTest(field=field):
                        state = dict(baseline)
                        state[field] = StringSubclass(
                            "previous-operation" if field == "computer_use_feedback_operation_id"
                            else state[field]
                        )
                        manager.requests[valid_request_id] = state
                        self.assertFalse(manager.prepare_computer_use_feedback(
                            valid_request_id,
                            operation_id=valid_operation_id,
                            feedback_digest=valid_digest,
                        ))

                save.assert_not_called()
            self.assertEqual(
                manager.requests[valid_request_id]["status"],
                "awaiting_computer_use",
            )

    def test_computer_use_feedback_claim_rejects_mismatched_operation(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create(
                "request-feedback",
                "provider-feedback",
                "open Calculator",
                computer_use_enabled=True,
                conversation_id="c" * 32,
                computer_use_provider_id="provider-feedback",
                computer_use_model_id="model-feedback",
                computer_use_provider_fingerprint="a" * 64,
            )
            self.assertTrue(manager.update_status("request-feedback", "queued"))
            self.assertTrue(manager.update_status("request-feedback", "running"))
            self.assertTrue(manager.update_status("request-feedback", "awaiting_computer_use"))
            self.assertTrue(manager.bind_computer_use_operation(
                "request-feedback",
                "b" * 32,
                provider_id="provider-feedback",
                model_id="model-feedback",
            ))
            self.assertFalse(manager.prepare_computer_use_feedback(
                "request-feedback",
                operation_id="c" * 32,
                feedback_digest="d" * 64,
            ))
            self.assertFalse(manager.prepare_computer_use_feedback(
                "request-feedback",
                operation_id="b" * 32,
                feedback_digest="not-a-digest",
            ))

    def test_admission_fails_closed_when_fence_persistence_fails(self):
        class FailingFenceStore(RequestStore):
            def __init__(self, directory):
                super().__init__(directory)
                self.fail_next_save = False

            def save(self, request_id, state):
                if self.fail_next_save:
                    self.fail_next_save = False
                    raise OSError("simulated persistence failure")
                return super().save(request_id, state)

        with tempfile.TemporaryDirectory() as directory:
            store = FailingFenceStore(directory)
            manager = RequestStateManager(store)
            manager.create("request-race", "local", "inspect", computer_use_enabled=True)
            self.assertTrue(manager.update_status("request-race", "queued"))
            self.assertTrue(manager.update_status("request-race", "running"))
            self.assertTrue(manager.update_status("request-race", "awaiting_computer_use"))
            store.fail_next_save = True

            admitted, result = manager.run_if_computer_use_active(
                "request-race",
                lambda: {"claim_id": "opaque"},
            )

            self.assertFalse(admitted)
            self.assertTrue(result["admission_persistence_failed"])
            self.assertEqual(result["claim"], {"claim_id": "opaque"})
            self.assertNotIn(
                "computer_use_execution_admitted",
                manager.get("request-race"),
            )
            self.assertTrue(manager.cancel("request-race"))


    def test_restart_fails_created_task_computer_use_request_after_admission_interruption(self):
        with tempfile.TemporaryDirectory() as directory:
            first = RequestStateManager(RequestStore(directory))
            first.create(
                "task-cu-admission-interrupted",
                "provider-api",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="c" * 32,
                computer_use_provider_id="provider-api",
                computer_use_model_id="model-api",
                computer_use_provider_fingerprint="f" * 64,
            )
            terminal_callback = Mock()
            restored = RequestStateManager(
                RequestStore(directory),
                on_terminal=terminal_callback,
            )

            self.assertEqual(restored.recover_interrupted_requests(), 1)

            state = restored.get("task-cu-admission-interrupted")
            self.assertEqual(state["status"], "failed")
            self.assertEqual(
                state["response"],
                {
                    "success": False,
                    "status": "failed",
                    "reason": "computer_use_session_admission_interrupted",
                },
            )
            terminal_callback.assert_called_once_with("task-cu-admission-interrupted")

    def test_restart_does_not_fail_non_task_created_requests(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create("ordinary-created", "provider-api", "ordinary task")
            manager.create(
                "local-chat-created",
                "provider-local",
                "inspect screen",
                computer_use_enabled=True,
            )

            restored = RequestStateManager(RequestStore(directory))

            self.assertEqual(restored.recover_interrupted_requests(), 0)
            self.assertEqual(restored.get("ordinary-created")["status"], "created")
            self.assertEqual(restored.get("local-chat-created")["status"], "created")

    def test_startup_recovery_isolates_unreadable_request_candidates(self):
        manager = self._new_isolated_manager()
        common = {
            "computer_use_enabled": True,
            "conversation_id": "c" * 32,
            "computer_use_provider_id": "provider-api",
            "computer_use_model_id": "model-api",
            "computer_use_provider_fingerprint": "f" * 64,
        }
        manager.create(
            "unreadable-recovery-candidate",
            "provider-api",
            "Open Calculator",
            **common,
        )
        manager.create(
            "valid-recovery-candidate",
            "provider-api",
            "Open Calculator",
            **common,
        )

        class UncopyableValue:
            def __deepcopy__(self, memo):
                raise RuntimeError("private recovery payload")

        manager.requests["unreadable-recovery-candidate"]["private"] = UncopyableValue()
        manager.requests["non-dictionary-recovery-candidate"] = ["invalid"]
        terminal_callback = Mock()
        manager._on_terminal = terminal_callback

        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            recovered = manager.recover_interrupted_requests()

        self.assertEqual(recovered, 1)
        self.assertEqual(
            manager.requests["unreadable-recovery-candidate"]["status"],
            "created",
        )
        self.assertEqual(
            manager.requests["non-dictionary-recovery-candidate"],
            ["invalid"],
        )
        valid = manager.get("valid-recovery-candidate")
        self.assertEqual(valid["status"], "failed")
        self.assertEqual(
            valid["response"]["reason"],
            "computer_use_session_admission_interrupted",
        )
        terminal_callback.assert_called_once_with("valid-recovery-candidate")

        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_RECOVERY_SNAPSHOT_COPY_FAILED", output)
        self.assertIn("REQUEST_RECOVERY_INVALID_STATE", output)
        self.assertIn("unreadable-recovery-candidate", output)
        self.assertIn("RuntimeError", output)
        self.assertNotIn("private recovery payload", output)

    def test_startup_recovery_save_failure_does_not_block_other_requests(self):
        with tempfile.TemporaryDirectory() as directory:
            class SelectiveFailureStore(RequestStore):
                def __init__(self, storage_path):
                    super().__init__(storage_path)
                    self.fail_request_ids = set()

                def save(self, request_id, state):
                    if request_id in self.fail_request_ids:
                        raise OSError("private storage detail")
                    return super().save(request_id, state)

            store = SelectiveFailureStore(directory)
            manager = RequestStateManager(store)
            common = {
                "computer_use_enabled": True,
                "conversation_id": "c" * 32,
                "computer_use_provider_id": "provider-api",
                "computer_use_model_id": "model-api",
                "computer_use_provider_fingerprint": "f" * 64,
            }
            for request_id in ("recovery-save-fails", "recovery-save-succeeds"):
                manager.create(
                    request_id,
                    "provider-api",
                    "Open Calculator",
                    **common,
                )
            store.fail_request_ids.add("recovery-save-fails")
            terminal_callback = Mock()
            manager._on_terminal = terminal_callback

            with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
                recovered = manager.recover_interrupted_requests()

            self.assertEqual(recovered, 1)
            self.assertEqual(manager.get("recovery-save-fails")["status"], "created")
            self.assertEqual(manager.get("recovery-save-succeeds")["status"], "failed")
            terminal_callback.assert_called_once_with("recovery-save-succeeds")
            output = "\\n".join(captured.output)
            self.assertIn("REQUEST_RECOVERY_PERSIST_FAILED", output)
            self.assertIn("recovery-save-fails", output)
            self.assertIn("OSError", output)
            self.assertNotIn("private storage detail", output)

    def test_uncertain_completion_persistence_is_not_downgraded_to_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            class CompletionSaveFailureStore(RequestStore):
                def __init__(self, storage_path):
                    super().__init__(storage_path)
                    self.fail_request_ids = set()

                def save(self, request_id, state):
                    if request_id in self.fail_request_ids:
                        raise OSError("private completion storage detail")
                    return super().save(request_id, state)

            store = CompletionSaveFailureStore(directory)
            manager = RequestStateManager(
                store,
                before_complete=lambda request_id: True,
            )
            manager.create(
                "completion-persistence-uncertain",
                "provider-api",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="c" * 32,
                computer_use_provider_id="provider-api",
                computer_use_model_id="model-api",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status("completion-persistence-uncertain", "queued"))
            self.assertTrue(manager.update_status("completion-persistence-uncertain", "running"))
            store.fail_request_ids.add("completion-persistence-uncertain")

            with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
                recovered = manager.recover_interrupted_requests()

            self.assertEqual(recovered, 0)
            state = manager.get("completion-persistence-uncertain")
            self.assertEqual(state["status"], "running")
            self.assertIsNone(state["response"])
            self.assertIn("REQUEST_RECOVERY_PERSIST_FAILED", "\\n".join(captured.output))
            self.assertNotIn("private completion storage detail", "\\n".join(captured.output))

    def test_startup_recovery_confirms_transition_when_save_raises_after_replace(self):
        with tempfile.TemporaryDirectory() as directory:
            class PostReplaceFailureStore(RequestStore):
                def __init__(self, storage_path):
                    super().__init__(storage_path)
                    self.fail_after_replace = False

                def save(self, request_id, state):
                    super().save(request_id, state)
                    if self.fail_after_replace:
                        self.fail_after_replace = False
                        raise OSError("directory sync outcome unavailable")

            store = PostReplaceFailureStore(directory)
            manager = RequestStateManager(store)
            manager.create(
                "recovery-post-replace",
                "provider-api",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="c" * 32,
                computer_use_provider_id="provider-api",
                computer_use_model_id="model-api",
                computer_use_provider_fingerprint="f" * 64,
            )
            terminal_callback = Mock()
            manager._on_terminal = terminal_callback
            store.fail_after_replace = True

            with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
                recovered = manager.recover_interrupted_requests()

            self.assertEqual(recovered, 1)
            state = manager.get("recovery-post-replace")
            self.assertEqual(state["status"], "failed")
            self.assertEqual(
                state["response"]["reason"],
                "computer_use_session_admission_interrupted",
            )
            terminal_callback.assert_called_once_with("recovery-post-replace")
            self.assertIn("REQUEST_RECOVERY_PERSIST_FAILED", "\\n".join(captured.output))

if __name__ == "__main__":
    unittest.main()
