import unittest

from agent.providers.orchestration import (
    ProviderAttemptEvidence,
    ProviderOrchestrationPolicy,
    ProviderOrchestrationStatus,
    ProviderResult,
    ProviderRoutingEvidence,
    ProviderSessionManager,
    ProviderSessionState,
)


class ProviderSessionManagerTests(unittest.TestCase):
    def test_valid_lifecycle_is_strictly_ordered(self):
        manager = ProviderSessionManager()
        session = manager.create_session("req-1", "task-1", "provider-a", 0)

        self.assertEqual(session.state, ProviderSessionState.CREATED)
        session = manager.start_session(session.session_id)
        self.assertEqual(session.state, ProviderSessionState.STARTING)
        session = manager.mark_active(session.session_id)
        self.assertEqual(session.state, ProviderSessionState.ACTIVE)

        evidence = manager.complete_session(
            session.session_id,
            ProviderResult(
                request_id="req-1",
                task_id="task-1",
                provider_id="provider-a",
                result_id="result-1",
            ),
        )

        self.assertIsInstance(evidence, ProviderAttemptEvidence)
        self.assertEqual(evidence.terminal_state, ProviderSessionState.COMPLETED)
        self.assertEqual(
            manager.get_session(session.session_id).state,
            ProviderSessionState.COMPLETED,
        )

    def test_invalid_transitions_fail_closed(self):
        manager = ProviderSessionManager()
        session = manager.create_session("req-1", "task-1", "provider-a", 0)

        with self.assertRaises(ValueError):
            manager.mark_active(session.session_id)

        manager.start_session(session.session_id)
        with self.assertRaises(ValueError):
            manager.complete_session(
                session.session_id,
                ProviderResult("req-1", "task-1", "provider-a", "result-1"),
            )

        manager.mark_active(session.session_id)
        manager.cancel_session(session.session_id, "cancelled_by_request")

        with self.assertRaises(ValueError):
            manager.start_session(session.session_id)

        with self.assertRaises(ValueError):
            manager.fail_session(session.session_id, "late_failure")

    def test_terminal_updates_are_idempotent_only_for_identical_identity(self):
        manager = ProviderSessionManager()
        session = manager.create_session("req-1", "task-1", "provider-a", 0)
        manager.start_session(session.session_id)
        manager.mark_active(session.session_id)

        result = ProviderResult("req-1", "task-1", "provider-a", "result-1")
        first = manager.complete_session(session.session_id, result)
        second = manager.complete_session(session.session_id, result)
        self.assertIs(first, second)

        with self.assertRaises(ValueError):
            manager.complete_session(
                session.session_id,
                ProviderResult("req-1", "task-1", "provider-a", "result-2"),
            )

    def test_duplicate_identity_is_rejected(self):
        manager = ProviderSessionManager()
        first = manager.create_session("req-1", "task-1", "provider-a", 0)

        with self.assertRaises(ValueError):
            manager.create_session("req-1", "task-1", "provider-a", 0)

        second = manager.create_session("req-1", "task-1", "provider-a", 1)
        self.assertNotEqual(first.session_id, second.session_id)

    def test_attempt_budget_is_enforced(self):
        policy = ProviderOrchestrationPolicy(
            max_provider_attempts=2,
            max_failover_transitions=1,
        )
        manager = ProviderSessionManager(policy=policy)

        manager.create_session("req-1", "task-1", "provider-a", 0)
        manager.create_session("req-1", "task-1", "provider-b", 1)

        with self.assertRaises(ValueError):
            manager.create_session("req-1", "task-1", "provider-c", 2)

    def test_provider_result_identity_is_enforced(self):
        manager = ProviderSessionManager()
        session = manager.create_session("req-1", "task-1", "provider-a", 0)
        manager.start_session(session.session_id)
        manager.mark_active(session.session_id)

        with self.assertRaises(ValueError):
            manager.complete_session(
                session.session_id,
                ProviderResult("req-1", "task-1", "provider-b", "result-1"),
            )

    def test_terminal_evidence_is_immutable_and_attributed(self):
        routing = ProviderRoutingEvidence(
            selected_provider_id="provider-a",
            candidate_provider_ids=("provider-b", "provider-a"),
        )
        manager = ProviderSessionManager(routing_evidence=routing)
        session = manager.create_session("req-1", "task-1", "provider-a", 0)
        manager.start_session(session.session_id)
        manager.mark_active(session.session_id)

        evidence = manager.fail_session(session.session_id, "provider_failure")

        self.assertEqual(evidence.provider_id, "provider-a")
        self.assertEqual(evidence.routing_evidence.selected_provider_id, "provider-a")
        self.assertEqual(evidence.budget_consumed.attempts, 1)
        with self.assertRaises(Exception):
            evidence.terminal_reason = "mutated"

    def test_policy_bounds_fanout_and_timeout(self):
        with self.assertRaises(ValueError):
            ProviderOrchestrationPolicy(
                allow_fan_out=False,
                max_fan_out_providers=2,
            )
        with self.assertRaises(ValueError):
            ProviderOrchestrationPolicy(
                allow_fan_out=True,
                max_fan_out_providers=1,
            )
        with self.assertRaises(ValueError):
            ProviderOrchestrationPolicy(timeout_seconds=0)

    def test_typed_result_status_surface_exists(self):
        self.assertEqual(ProviderOrchestrationStatus.COMPLETED.value, "completed")
        self.assertEqual(ProviderOrchestrationStatus.BLOCKED.value, "blocked")
        self.assertEqual(ProviderOrchestrationStatus.FAILED.value, "failed")
        self.assertEqual(ProviderOrchestrationStatus.CANCELLED.value, "cancelled")


if __name__ == "__main__":
    unittest.main()
