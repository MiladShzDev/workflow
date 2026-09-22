from __future__ import annotations

import unittest

from agent.domain.intelligence import IntelligenceDecisionKind, IntelligenceRequest
from agent.domain.intake import MissionIntakeRequest
from agent.domain.intelligence_runtime import RuntimeIntelligenceAdapter, IntelligenceRuntimeBoundary
from agent.domain.intelligence_local_runtime import DeterministicLocalIntelligenceRuntime


class DeterministicLocalIntelligenceRuntimeTests(unittest.TestCase):
    def _request(self, text: str, request_id: str = "request-local-1") -> IntelligenceRequest:
        intent = MissionIntakeRequest(request_id=request_id, text=text, locale="en")
        return IntelligenceRequest(request_id=request_id, intent=intent)

    def test_explicit_mission_produces_bounded_proposal(self) -> None:
        request = self._request("mission: Build a demo acceptance: demo works; tests pass")
        decision = IntelligenceRuntimeBoundary.decide(
            runtime=DeterministicLocalIntelligenceRuntime(),
            request=request,
        )
        self.assertEqual(decision.kind, IntelligenceDecisionKind.PROPOSE)
        self.assertIsNotNone(decision.proposal)
        proposal = decision.proposal
        assert proposal is not None
        self.assertEqual(proposal.request_id, request.request_id)
        self.assertEqual(proposal.mission.project_id, proposal.project.id)
        self.assertEqual(proposal.plan_request.mission, proposal.mission)
        self.assertEqual(proposal.planner_proposal.mission_id, proposal.mission.id)
        self.assertEqual(len(proposal.planner_proposal.tasks), 1)

    def test_same_request_is_deterministic(self) -> None:
        request = self._request("mission: Build a demo acceptance: demo works")
        runtime = DeterministicLocalIntelligenceRuntime()
        self.assertEqual(runtime.decide(request=request), runtime.decide(request=request))

    def test_ambiguous_request_clarifies(self) -> None:
        decision = DeterministicLocalIntelligenceRuntime().decide(
            request=self._request("Build a demo")
        )
        self.assertEqual(decision.kind, IntelligenceDecisionKind.CLARIFY)
        self.assertIsNone(decision.proposal)
        self.assertTrue(decision.reason)

    def test_mission_without_acceptance_criteria_clarifies(self) -> None:
        decision = DeterministicLocalIntelligenceRuntime().decide(
            request=self._request("mission: Build a demo")
        )
        self.assertEqual(decision.kind, IntelligenceDecisionKind.CLARIFY)

    def test_project_intent_does_not_get_promoted_to_mission(self) -> None:
        decision = DeterministicLocalIntelligenceRuntime().decide(
            request=self._request("project: Build a demo acceptance: demo works")
        )
        self.assertEqual(decision.kind, IntelligenceDecisionKind.CLARIFY)

    def test_task_intent_does_not_get_promoted_to_mission(self) -> None:
        decision = DeterministicLocalIntelligenceRuntime().decide(
            request=self._request("task: Build a demo acceptance: demo works")
        )
        self.assertEqual(decision.kind, IntelligenceDecisionKind.CLARIFY)

    def test_request_identity_is_preserved_through_adapter(self) -> None:
        request = self._request("mission: Build a demo acceptance: demo works", "identity-check")
        adapter = RuntimeIntelligenceAdapter(DeterministicLocalIntelligenceRuntime())
        decision = adapter.decide(request=request)
        self.assertEqual(decision.proposal.request_id, request.request_id)

    def test_runtime_rejects_wrong_request_type(self) -> None:
        with self.assertRaises(ValueError):
            DeterministicLocalIntelligenceRuntime().decide(request=object())

    def test_runtime_has_no_execution_dependencies(self) -> None:
        runtime = DeterministicLocalIntelligenceRuntime()
        self.assertFalse(hasattr(runtime, "workspace"))
        self.assertFalse(hasattr(runtime, "action_executor"))
        self.assertFalse(hasattr(runtime, "provider_manager"))

    def test_runtime_does_not_persist_between_calls(self) -> None:
        first = DeterministicLocalIntelligenceRuntime().decide(
            request=self._request("mission: First acceptance: first works", "first")
        )
        second = DeterministicLocalIntelligenceRuntime().decide(
            request=self._request("mission: Second acceptance: second works", "second")
        )
        self.assertNotEqual(first.proposal.request_id, second.proposal.request_id)


if __name__ == "__main__":
    unittest.main()
