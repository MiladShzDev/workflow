import tempfile
import unittest

from agent.actions.models import ActionRequest
from agent.computer_use.approval_store import ComputerUseApprovalStore
from agent.computer_use.operation_action_admission import admit_operation_action
from agent.computer_use.operation_models import ComputerUseOperation
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class _Engine:
    policy_version = "policy-v1"
    allowed_operation_action_types = frozenset({"LAUNCH_APPLICATION", "FOCUS_APPLICATION"})
    operation_capabilities = ("ui.application.control",)
    operation_risk_classes = ("low",)
    supports_cancellation = True

    def validate_proposal_request(self, request):
        return None


def _action(action_name="launch_application"):
    return ActionRequest(
        name="computer_use",
        parameters={
            "action": action_name,
            "parameters": {"application": "Calculator"},
            "timeout_seconds": 30,
            "destructive": False,
            "confirmation_required": False,
        },
    )


def _operation(action_types=("LAUNCH_APPLICATION",)):
    effects = {
        "LAUNCH_APPLICATION": "application.launch",
        "FOCUS_APPLICATION": "application.focus",
    }
    conditions = {
        "LAUNCH_APPLICATION": "application_running",
        "FOCUS_APPLICATION": "application_focused",
    }
    proposal = {
        "intent": {
            "goal": "Open and focus Calculator" if len(action_types) == 2 else (
                "Focus Calculator" if action_types == ("FOCUS_APPLICATION",) else "Open Calculator"
            ),
            "success_conditions": [conditions[action] for action in action_types],
        },
        "scope": {
            "application_targets": ["Calculator"],
            "allowed_paths": [],
            "allowed_effects": [effects[action] for action in action_types],
            "allowed_action_types": list(action_types),
            "max_action_count": 4,
            "deadline_seconds": 120,
        },
        "content_bindings": [],
        "visual_observation": {
            "local_capture_allowed": False,
            "remote_provider_disclosure_allowed": False,
        },
    }
    return ComputerUseOperation.from_proposal(
        proposal,
        request_id="request-1",
        conversation_id="c" * 32,
        provider_id="provider-local",
        model_id="model-local",
        workspace_root_id="workspace-1",
        policy_version="policy-v1",
    )


class OperationActionAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = ComputerUseApprovalStore(self.temp.name)
        self.request_manager = RequestStateManager(
            RequestStore(self.temp.name + "/requests")
        )
        self.request_manager.register_local_computer_use_request(
            "request-1",
            "provider-local",
            "User: open Calculator and focus it",
            model_id="model-local",
        )
        self.assertTrue(self.request_manager.update_status("request-1", "queued"))
        self.assertTrue(self.request_manager.update_status("request-1", "running"))
        self.assertTrue(self.request_manager.update_status("request-1", "awaiting_computer_use"))
        self.operation = _operation()
        self.record = self.store.create_operation(
            self.operation, idempotency_key="operation-key-1"
        )
        self.record = self.store.decide_operation(
            self.record["operation_id"],
            approval_id=self.record["approval_id"],
            decision="approved",
            expected_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )
        self.engine = _Engine()

    def admit(self, *, action=None, key="action-key-1", native_input=None):
        return admit_operation_action(
            action or _action(),
            operation_id=self.record["operation_id"],
            approval_id=self.record["approval_id"],
            expected_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
            idempotency_key=key,
            request_manager=self.request_manager,
            approval_store=self.store,
            conversation_id_for_request=lambda request_id: (
                "c" * 32 if request_id == "request-1" else None
            ),
            engine=self.engine,
            native_input=native_input,
        )


    def test_admission_rejects_incomplete_native_input_dependency_before_claim(self):
        result = self.admit(native_input=object())
        self.assertFalse(result.success)
        self.assertEqual(result.status, "rejected")
        self.assertEqual(result.reason, "trusted_native_input_adapter_incomplete")
        self.assertEqual(self.store.get_operation(self.record["operation_id"])["action_ledger"], [])
        state = self.request_manager.get("request-1")
        self.assertIsNone(state.get("computer_use_operation_action_id"))

    def test_admission_persists_ledger_and_request_fence_without_dispatch(self):
        result = self.admit()
        self.assertTrue(result.success)
        self.assertEqual(result.status, "admitted")
        self.assertEqual(result.action["status"], "admitted")
        state = self.request_manager.get("request-1")
        self.assertIs(state["computer_use_execution_admitted"], True)
        self.assertEqual(
            state["computer_use_operation_id"], self.record["operation_id"]
        )
        self.assertEqual(
            state["computer_use_operation_action_id"], result.action["action_id"]
        )
        self.assertEqual(result.action["action_type"], "LAUNCH_APPLICATION")
        self.assertEqual(self.store.get_operation(self.record["operation_id"])["status"], "executing")

    def test_next_action_requires_verified_success_and_released_fence(self):
        operation = _operation(("LAUNCH_APPLICATION", "FOCUS_APPLICATION"))
        self.record = self.store.create_operation(
            operation, idempotency_key="verified-sequence-operation"
        )
        self.record = self.store.decide_operation(
            self.record["operation_id"],
            approval_id=self.record["approval_id"],
            decision="approved",
            expected_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )
        first = self.admit()
        self.assertTrue(first.success)
        self.assertFalse(self.request_manager.release_operation_action_admission(
            "request-1", self.record["operation_id"], "f" * 32
        ))
        self.assertTrue(self.store.record_operation_action_outcome(
            self.record["operation_id"],
            action_id=first.action["action_id"],
            expected_action_digest=first.action["action_digest"],
            outcome="succeeded",
            verified=True,
            evidence_id="e" * 32,
        )["outcome_verified"])
        self.assertTrue(self.request_manager.release_operation_action_admission(
            "request-1", self.record["operation_id"], first.action["action_id"]
        ))
        second = self.admit(
            action=_action("focus_application"), key="action-key-2"
        )
        self.assertTrue(second.success, second.reason)
        self.assertEqual(second.status, "admitted")
        self.assertEqual(second.action["sequence"], 2)

    def test_backend_enforces_launch_before_focus_within_one_approved_operation(self):
        operation = _operation(("LAUNCH_APPLICATION", "FOCUS_APPLICATION"))
        self.record = self.store.create_operation(operation, idempotency_key="multi-step-operation")
        self.record = self.store.decide_operation(
            self.record["operation_id"],
            approval_id=self.record["approval_id"],
            decision="approved",
            expected_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )

        focus_first = self.admit(action=_action("focus_application"), key="focus-first")
        self.assertFalse(focus_first.success)
        self.assertEqual(focus_first.status, "conflict")
        self.assertIn("operation_action_order_mismatch", focus_first.reason)
        self.assertEqual(self.store.get_operation(self.record["operation_id"])["action_ledger"], [])
        self.assertIsNot(
            self.request_manager.get("request-1").get("computer_use_execution_admitted"), True
        )

        launch = self.admit(key="launch-first")
        self.assertTrue(launch.success)
        self.assertEqual(launch.action["action_type"], "LAUNCH_APPLICATION")
        self.store.record_operation_action_outcome(
            self.record["operation_id"],
            action_id=launch.action["action_id"],
            expected_action_digest=launch.action["action_digest"],
            outcome="succeeded",
            verified=True,
            evidence_id="f" * 32,
        )
        self.assertTrue(self.request_manager.release_operation_action_admission(
            "request-1", self.record["operation_id"], launch.action["action_id"]
        ))

        focus = self.admit(action=_action("focus_application"), key="focus-after-launch")
        self.assertTrue(focus.success)
        self.assertEqual(focus.action["action_type"], "FOCUS_APPLICATION")
        self.assertEqual(focus.action["sequence"], 2)
        self.assertEqual(self.store.get_operation(self.record["operation_id"])["approval_id"], self.record["approval_id"])

    def test_focus_only_operation_does_not_require_launch_outside_approved_scope(self):
        operation = _operation(("FOCUS_APPLICATION",))
        self.record = self.store.create_operation(operation, idempotency_key="focus-only-operation")
        self.record = self.store.decide_operation(
            self.record["operation_id"],
            approval_id=self.record["approval_id"],
            decision="approved",
            expected_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )
        result = self.admit(action=_action("focus_application"), key="focus-only")
        self.assertTrue(result.success)
        self.assertEqual(result.action["action_type"], "FOCUS_APPLICATION")

    def test_terminal_idempotent_replay_does_not_reacquire_request_fence(self):
        first = self.admit()
        self.assertTrue(first.success)
        self.store.record_operation_action_outcome(
            self.record["operation_id"],
            action_id=first.action["action_id"],
            expected_action_digest=first.action["action_digest"],
            outcome="succeeded",
            verified=True,
        )
        self.assertTrue(self.request_manager.release_operation_action_admission(
            "request-1", self.record["operation_id"], first.action["action_id"]
        ))
        replay = self.admit(key="action-key-1")
        self.assertTrue(replay.success)
        self.assertEqual(replay.status, "idempotent_replay")
        self.assertEqual(replay.action["action_id"], first.action["action_id"])
        self.assertIs(
            self.request_manager.get("request-1")["computer_use_execution_admitted"],
            False,
        )

    def test_cancelled_request_rejects_before_durable_action_claim(self):
        self.assertTrue(self.request_manager.update_status("request-1", "cancelled"))
        result = self.admit()
        self.assertFalse(result.success)
        self.assertEqual(result.status, "rejected")
        self.assertEqual(result.reason, "request_not_found_or_cancelled")
        self.assertEqual(
            self.store.get_operation(self.record["operation_id"])["action_ledger"], []
        )

    def test_request_fence_persistence_failure_marks_durable_claim_unknown(self):
        self.request_manager.store.save = lambda request_id, state: (_ for _ in ()).throw(
            OSError("simulated request-state persistence failure")
        )
        result = self.admit()
        self.assertFalse(result.success)
        self.assertEqual(result.status, "unknown")
        record = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(record["status"], "unknown")
        self.assertEqual(record["action_ledger"][0]["status"], "unknown")
        self.assertIs(record["action_ledger"][0]["outcome_verified"], False)

    def test_terminal_scope_guard_requires_idle_active_operation_and_runs_under_lock(self):
        admitted = self.admit()
        self.assertTrue(admitted.success)
        called = []
        rejected, _ = self.request_manager.run_if_operation_scope_active(
            "request-1", self.record["operation_id"], lambda: called.append(True)
        )
        self.assertFalse(rejected)
        self.assertEqual(called, [])
        self.assertTrue(self.request_manager.release_operation_action_admission(
            "request-1", self.record["operation_id"], admitted.action["action_id"]
        ))
        accepted, value = self.request_manager.run_if_operation_scope_active(
            "request-1", self.record["operation_id"], lambda: "durable-terminal-write"
        )
        self.assertTrue(accepted)
        self.assertEqual(value, "durable-terminal-write")
        self.assertTrue(self.request_manager.update_status("request-1", "cancelled"))
        cancelled, _ = self.request_manager.run_if_operation_scope_active(
            "request-1", self.record["operation_id"], lambda: called.append(True)
        )
        self.assertFalse(cancelled)
        self.assertEqual(called, [])

    def test_reconciliation_guard_uses_fresh_active_or_terminal_request_state(self):
        admitted = self.admit()
        self.assertTrue(admitted.success)
        blocked, _ = self.request_manager.run_if_operation_reconciliation_allowed(
            "request-1",
            self.record["operation_id"],
            lambda state: state["status"],
        )
        self.assertFalse(blocked)
        self.assertTrue(self.request_manager.release_operation_action_admission(
            "request-1", self.record["operation_id"], admitted.action["action_id"]
        ))

        active, active_status = self.request_manager.run_if_operation_reconciliation_allowed(
            "request-1",
            self.record["operation_id"],
            lambda state: state["status"],
        )
        self.assertTrue(active)
        self.assertEqual(active_status, "awaiting_computer_use")

        self.assertTrue(self.request_manager.update_status("request-1", "cancelled"))
        terminal, terminal_status = self.request_manager.run_if_operation_reconciliation_allowed(
            "request-1",
            self.record["operation_id"],
            lambda state: state["status"],
        )
        self.assertTrue(terminal)
        self.assertEqual(terminal_status, "cancelled")

    def test_reconciliation_guard_allows_released_request_scope_for_durable_session_check(self):
        admitted = self.admit()
        self.assertTrue(admitted.success)
        self.assertTrue(self.request_manager.release_operation_action_admission(
            "request-1", self.record["operation_id"], admitted.action["action_id"]
        ))
        self.assertTrue(self.request_manager.release_operation_scope(
            "request-1", self.record["operation_id"]
        ))

        called = []
        accepted, state = self.request_manager.run_if_operation_reconciliation_allowed(
            "request-1",
            self.record["operation_id"],
            lambda current: called.append(current) or current,
        )
        self.assertTrue(accepted)
        self.assertEqual(len(called), 1)
        self.assertEqual(state["status"], "awaiting_computer_use")
        self.assertIsNone(state["computer_use_operation_id"])

    def test_reconciliation_guard_rejects_different_bound_operation_after_scope_release(self):
        admitted = self.admit()
        self.assertTrue(admitted.success)
        self.assertTrue(self.request_manager.release_operation_action_admission(
            "request-1", self.record["operation_id"], admitted.action["action_id"]
        ))
        self.assertTrue(self.request_manager.release_operation_scope(
            "request-1", self.record["operation_id"]
        ))
        other_operation_id = "f" * 32
        self.request_manager.requests["request-1"]["computer_use_operation_id"] = other_operation_id

        called = []
        accepted, _ = self.request_manager.run_if_operation_reconciliation_allowed(
            "request-1",
            self.record["operation_id"],
            lambda state: called.append(True),
        )
        self.assertFalse(accepted)
        self.assertEqual(called, [])

    def test_conversation_binding_mismatch_rejects_without_claim(self):
        result = admit_operation_action(
            _action(),
            operation_id=self.record["operation_id"],
            approval_id=self.record["approval_id"],
            expected_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="d" * 32,
            idempotency_key="action-key-1",
            request_manager=self.request_manager,
            approval_store=self.store,
            conversation_id_for_request=lambda request_id: "c" * 32,
            engine=self.engine,
        )
        self.assertFalse(result.success)
        self.assertEqual(result.status, "rejected")
        self.assertEqual(result.reason, "request_conversation_mismatch")
        self.assertEqual(
            self.store.get_operation(self.record["operation_id"])["action_ledger"], []
        )


if __name__ == "__main__":
    unittest.main()
