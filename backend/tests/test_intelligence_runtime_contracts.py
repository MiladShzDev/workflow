from __future__ import annotations

import unittest

from agent.domain.intelligence import (
    Intelligence,
    IntelligenceDecision,
    IntelligenceDecisionKind,
    IntelligenceProposal,
    IntelligenceRequest,
)
from agent.domain.intelligence_runtime import (
    IntelligenceRuntime,
    IntelligenceRuntimeBoundary,
    RuntimeIntelligenceAdapter,
    validate_runtime_intelligence_adapter,
)
from agent.domain.intake import MissionIntakeRequest
from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_proposal import SemanticPlannerProposal


class _Runtime:
    def __init__(self, decision: IntelligenceDecision) -> None:
        self.decision = decision

    def decide(self, *, request: IntelligenceRequest) -> IntelligenceDecision:
        return self.decision


class _WrongRuntime:
    def decide(self, *, request: IntelligenceRequest):
        return {"kind": "propose"}


class IntelligenceRuntimeContractTests(unittest.TestCase):
    def setUp(self) -> None:
        intent = MissionIntakeRequest(
            request_id="request-1",
            text="mission: Build a verifiable demo acceptance: demo works",
            locale="en",
        )
        self.request = IntelligenceRequest(
            request_id=intent.request_id,
            intent=intent,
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
        self.proposal = IntelligenceProposal(
            request_id=self.request.request_id,
            mission=self.mission,
            project=self.project,
            plan_request=ProjectPlanRequest(
                mission=self.mission,
                project=self.project,
                max_tasks=1,
            ),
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

    def test_runtime_protocol_is_replaceable_and_provider_agnostic(self) -> None:
        runtime = _Runtime(
            IntelligenceDecision(
                kind=IntelligenceDecisionKind.PROPOSE,
                proposal=self.proposal,
            )
        )
        self.assertIsInstance(runtime, IntelligenceRuntime)
        self.assertIsInstance(
            IntelligenceRuntimeBoundary.decide(
                runtime=runtime,
                request=self.request,
            ),
            IntelligenceDecision,
        )

    def test_runtime_boundary_rejects_wrong_output(self) -> None:
        with self.assertRaises(ValueError):
            IntelligenceRuntimeBoundary.decide(
                runtime=_WrongRuntime(),
                request=self.request,
            )

    def test_runtime_boundary_rejects_proposal_request_mismatch(self) -> None:
        mismatched = IntelligenceProposal(
            request_id="other-request",
            mission=self.mission,
            project=self.project,
            plan_request=ProjectPlanRequest(
                mission=self.mission,
                project=self.project,
                max_tasks=1,
            ),
            planner_proposal=self.proposal.planner_proposal,
            plan_id="plan-2",
        )
        runtime = _Runtime(
            IntelligenceDecision(
                kind=IntelligenceDecisionKind.PROPOSE,
                proposal=mismatched,
            )
        )
        with self.assertRaises(ValueError):
            IntelligenceRuntimeBoundary.decide(
                runtime=runtime,
                request=self.request,
            )

    def test_runtime_adapter_satisfies_intelligence_without_selecting_provider(self) -> None:
        runtime = _Runtime(
            IntelligenceDecision(
                kind=IntelligenceDecisionKind.CLARIFY,
                reason="Need the target environment.",
            )
        )
        adapter = RuntimeIntelligenceAdapter(runtime)
        self.assertIsInstance(adapter, Intelligence)
        self.assertIs(validate_runtime_intelligence_adapter(adapter), adapter)
        decision = adapter.decide(request=self.request)
        self.assertEqual(decision.kind, IntelligenceDecisionKind.CLARIFY)

    def test_adapter_rejects_non_runtime(self) -> None:
        with self.assertRaises(ValueError):
            RuntimeIntelligenceAdapter(object())

    def test_runtime_boundary_rejects_non_runtime(self) -> None:
        with self.assertRaises(ValueError):
            IntelligenceRuntimeBoundary.decide(
                runtime=object(),
                request=self.request,
            )

    def test_runtime_boundary_rejects_wrong_request(self) -> None:
        runtime = _Runtime(
            IntelligenceDecision(
                kind=IntelligenceDecisionKind.CLARIFY,
                reason="Need clarification.",
            )
        )
        with self.assertRaises(ValueError):
            IntelligenceRuntimeBoundary.decide(
                runtime=runtime,
                request=object(),
            )


if __name__ == "__main__":
    unittest.main()
