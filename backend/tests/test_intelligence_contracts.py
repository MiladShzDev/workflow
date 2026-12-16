from __future__ import annotations

import unittest

from agent.domain.intake import MissionIntakeRequest
from agent.domain.intelligence import (
    Intelligence,
    IntelligenceBoundary,
    IntelligenceDecision,
    IntelligenceDecisionKind,
    IntelligenceProposal,
    IntelligenceRequest,
    IntentIntake,
    IntentIntakeBoundary,
)
from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_proposal import SemanticPlannerProposal


class _PassthroughIntake:
    def intake(self, *, request: MissionIntakeRequest) -> MissionIntakeRequest:
        return request


class _WrongIntake:
    def intake(self, *, request: MissionIntakeRequest):
        return {"request_id": request.request_id}


class _ValidIntelligence:
    def __init__(self, proposal: IntelligenceProposal) -> None:
        self.proposal = proposal

    def decide(self, *, request: IntelligenceRequest) -> IntelligenceDecision:
        return IntelligenceDecision(
            kind=IntelligenceDecisionKind.PROPOSE,
            proposal=self.proposal,
        )


class _WrongDecisionIntelligence:
    def decide(self, *, request: IntelligenceRequest):
        return {"kind": "propose"}


class _ClarifyingIntelligence:
    def decide(self, *, request: IntelligenceRequest) -> IntelligenceDecision:
        return IntelligenceDecision(
            kind=IntelligenceDecisionKind.CLARIFY,
            reason="The target application is ambiguous.",
        )


class IntelligenceContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.intent = MissionIntakeRequest(
            request_id="request-1",
            text="Build a verifiable demo",
            locale="en",
        )
        self.request = IntelligenceRequest(
            request_id=self.intent.request_id,
            intent=self.intent,
        )
        self.project = Project(
            id="project-1",
            name="Demo",
            workspace_id="workspace-1",
        )
        self.mission = Mission(
            id="mission-1",
            project_id=self.project.id,
            title="Build demo",
            objective="Build a verifiable demo",
            acceptance_criteria=("demo works",),
        )
        self.plan_request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            max_tasks=2,
        )
        self.proposal = IntelligenceProposal(
            request_id=self.request.request_id,
            mission=self.mission,
            project=self.project,
            plan_request=self.plan_request,
            planner_proposal=SemanticPlannerProposal(
                mission_id=self.mission.id,
                project_id=self.project.id,
                tasks=(
                    PlannedTaskSpec(
                        id="task-1",
                        title="Implement",
                        description="Implement the demo",
                        acceptance_criteria=("demo works",),
                    ),
                ),
            ),
            plan_id="plan-1",
        )

    def test_intent_intake_protocol_and_boundary_accept_valid_request(self) -> None:
        self.assertIsInstance(_PassthroughIntake(), IntentIntake)
        accepted = IntentIntakeBoundary.intake(
            intake=_PassthroughIntake(),
            request=self.intent,
        )
        self.assertEqual(accepted, self.intent)

    def test_intent_intake_rejects_malformed_output(self) -> None:
        with self.assertRaises(ValueError):
            IntentIntakeBoundary.intake(
                intake=_WrongIntake(),
                request=self.intent,
            )

    def test_intelligence_request_preserves_intent_identity(self) -> None:
        with self.assertRaises(ValueError):
            IntelligenceRequest(
                request_id="other-request",
                intent=self.intent,
            )

    def test_decision_requires_proposal_for_propose(self) -> None:
        with self.assertRaises(ValueError):
            IntelligenceDecision(kind=IntelligenceDecisionKind.PROPOSE)

    def test_non_propose_decisions_require_reason_and_no_proposal(self) -> None:
        with self.assertRaises(ValueError):
            IntelligenceDecision(kind=IntelligenceDecisionKind.CLARIFY)
        with self.assertRaises(ValueError):
            IntelligenceDecision(
                kind=IntelligenceDecisionKind.REJECT,
                reason="not allowed",
                proposal=self.proposal,
            )

    def test_intelligence_boundary_rejects_wrong_output(self) -> None:
        with self.assertRaises(ValueError):
            IntelligenceBoundary.decide(
                intelligence=_WrongDecisionIntelligence(),
                request=self.request,
            )

    def test_clarification_is_terminal_for_materialization(self) -> None:
        decision = IntelligenceBoundary.decide(
            intelligence=_ClarifyingIntelligence(),
            request=self.request,
        )
        self.assertEqual(decision.kind, IntelligenceDecisionKind.CLARIFY)
        with self.assertRaises(ValueError):
            IntelligenceBoundary.materialize(decision=decision)

    def test_valid_proposal_materializes_through_existing_pipeline(self) -> None:
        self.assertIsInstance(_ValidIntelligence(self.proposal), Intelligence)
        decision = IntelligenceBoundary.decide(
            intelligence=_ValidIntelligence(self.proposal),
            request=self.request,
        )
        plan = IntelligenceBoundary.materialize(decision=decision)

        self.assertEqual(plan.plan_id, "plan-1")
        self.assertEqual(plan.mission.id, self.mission.id)
        self.assertEqual(plan.project.id, self.project.id)
        self.assertEqual(plan.task_graph.task_ids, ("task-1",))

    def test_proposal_request_identity_mismatch_fails_closed(self) -> None:
        mismatched = IntelligenceProposal(
            request_id="other-request",
            mission=self.mission,
            project=self.project,
            plan_request=self.plan_request,
            planner_proposal=self.proposal.planner_proposal,
            plan_id="plan-1",
        )
        class MismatchedIntelligence:
            def decide(self, *, request: IntelligenceRequest) -> IntelligenceDecision:
                return IntelligenceDecision(
                    kind=IntelligenceDecisionKind.PROPOSE,
                    proposal=mismatched,
                )

        with self.assertRaises(ValueError):
            IntelligenceBoundary.decide(
                intelligence=MismatchedIntelligence(),
                request=self.request,
            )

    def test_proposal_scope_mismatch_fails_closed(self) -> None:
        other_project = Project(
            id="project-2",
            name="Other",
            workspace_id="workspace-2",
        )
        with self.assertRaises(ValueError):
            IntelligenceProposal(
                request_id=self.request.request_id,
                mission=self.mission,
                project=other_project,
                plan_request=self.plan_request,
                planner_proposal=self.proposal.planner_proposal,
                plan_id="plan-1",
            )

    def test_materialization_rejects_non_propose_without_side_effect(self) -> None:
        decision = IntelligenceDecision(
            kind=IntelligenceDecisionKind.REJECT,
            reason="unsupported intent",
        )
        with self.assertRaises(ValueError):
            IntelligenceBoundary.materialize(decision=decision)


if __name__ == "__main__":
    unittest.main()
