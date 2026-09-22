import unittest

from agent.domain.provider_intelligence_assignment import (
    IntelligenceAssignment,
    IntelligenceAssignmentBoundary,
    StructuredIntelligenceResult,
    StructuredIntelligenceResultBoundary,
)
from agent.providers.routing import RoutingCandidate, RoutingDecision


class ProviderIntelligenceAssignmentTests(unittest.TestCase):
    def decision(self, provider_id="provider-1", task_id="task-1"):
        return RoutingDecision(
            task_id=task_id,
            selected_provider_id=provider_id,
            candidates=(RoutingCandidate(provider_id, 1.0, 1.0, 0.9, 100.0, ("eligible",)),),
        )

    def test_assignment_preserves_router_selection(self):
        decision = self.decision()
        assignment = IntelligenceAssignmentBoundary.assign(
            task_id="task-1", request_id="request-1", routing_decision=decision
        )
        self.assertEqual(assignment.provider_id, "provider-1")
        self.assertEqual(assignment.routing_decision, decision)

    def test_unroutable_decision_is_rejected(self):
        decision = RoutingDecision(
            task_id="task-1", selected_provider_id=None, candidates=(), blocked_reason="no_eligible_provider"
        )
        with self.assertRaises(ValueError):
            IntelligenceAssignmentBoundary.assign(
                task_id="task-1", request_id="request-1", routing_decision=decision
            )

    def test_assignment_rejects_task_or_provider_identity_substitution(self):
        decision = self.decision()
        with self.assertRaises(ValueError):
            IntelligenceAssignment("other-task", "request-1", "provider-1", decision)
        with self.assertRaises(ValueError):
            IntelligenceAssignment("task-1", "request-1", "provider-2", decision)

    def test_structured_success_result_is_canonicalized(self):
        assignment = IntelligenceAssignmentBoundary.assign(
            task_id="task-1", request_id="request-1", routing_decision=self.decision()
        )
        result = StructuredIntelligenceResultBoundary.from_mapping(
            assignment=assignment,
            raw_result={
                "provider": "provider-1",
                "request_id": "request-1",
                "success": True,
                "result": "done",
                "actions": [{"name": "read_file", "parameters": {"path": "x"}}],
                "semantic": {"intent": "inspect"},
                "metadata": {"latency_ms": 12},
            },
        )
        self.assertIsInstance(result, StructuredIntelligenceResult)
        self.assertEqual(result.task_id, "task-1")
        self.assertEqual(result.actions[0]["name"], "read_file")

    def test_result_identity_mismatch_fails_closed(self):
        assignment = IntelligenceAssignmentBoundary.assign(
            task_id="task-1", request_id="request-1", routing_decision=self.decision()
        )
        for key, value in (("provider", "other"), ("request_id", "other")):
            raw = {"provider": "provider-1", "request_id": "request-1", "success": True, "result": "ok", "actions": []}
            raw[key] = value
            with self.assertRaises(ValueError):
                StructuredIntelligenceResultBoundary.from_mapping(assignment=assignment, raw_result=raw)

    def test_malformed_result_fails_closed(self):
        assignment = IntelligenceAssignmentBoundary.assign(
            task_id="task-1", request_id="request-1", routing_decision=self.decision()
        )
        cases = [
            {"provider": "provider-1", "request_id": "request-1", "success": 1, "result": "ok", "actions": []},
            {"provider": "provider-1", "request_id": "request-1", "success": True, "result": "ok", "actions": "not-a-list"},
            {"provider": "provider-1", "request_id": "request-1", "success": False, "result": "", "actions": []},
        ]
        for raw in cases:
            with self.assertRaises(ValueError):
                StructuredIntelligenceResultBoundary.from_mapping(assignment=assignment, raw_result=raw)

    def test_structured_result_is_non_executable(self):
        assignment = IntelligenceAssignmentBoundary.assign(
            task_id="task-1", request_id="request-1", routing_decision=self.decision()
        )
        result = StructuredIntelligenceResultBoundary.from_mapping(
            assignment=assignment,
            raw_result={"provider": "provider-1", "request_id": "request-1", "success": True, "result": "ok", "actions": []},
        )
        self.assertFalse(hasattr(result, "execute"))


if __name__ == "__main__":
    unittest.main()
