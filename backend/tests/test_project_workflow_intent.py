from __future__ import annotations

import unittest

from agent.domain.intake import MissionIntakeRequest
from agent.domain.intelligence import (
    IntelligenceDecisionKind,
    IntelligenceRequest,
)
from agent.domain.intelligence_local_runtime import DeterministicLocalIntelligenceRuntime
from agent.domain.project_workflow_intent import DeterministicProjectWorkflowIntent


class LegacyProjectWorkflowCompatibilityTests(unittest.TestCase):
    def test_legacy_recognizer_is_disabled(self) -> None:
        self.assertIsNone(
            DeterministicProjectWorkflowIntent.recognize(
                "یک پروژه فروشگاهی با flutter بساز و آن را در android studio اجرا کن"
            )
        )


class DeterministicLocalIntelligenceTests(unittest.TestCase):
    def test_explicit_mission_is_materialized_without_domain_specific_workflow(self) -> None:
        runtime = DeterministicLocalIntelligenceRuntime()
        decision = runtime.decide(
            request=IntelligenceRequest(
                request_id="request-project-runtime",
                intent=MissionIntakeRequest(
                    request_id="request-project-runtime",
                    text="mission: build a product catalog application acceptance: CRUD works",
                ),
            )
        )

        self.assertEqual(decision.kind, IntelligenceDecisionKind.PROPOSE)
        self.assertIsNotNone(decision.proposal)
        proposal = decision.proposal
        self.assertNotEqual(proposal.project.name, "counter")
        self.assertEqual(len(proposal.planner_proposal.tasks), 1)
        self.assertEqual(proposal.planner_proposal.tasks[0].required_capabilities, ("coding",))


if __name__ == "__main__":
    unittest.main()
