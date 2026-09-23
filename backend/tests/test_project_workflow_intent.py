from __future__ import annotations

import unittest

from agent.domain.intake import MissionIntakeRequest
from agent.domain.intelligence import (
    IntelligenceDecisionKind,
    IntelligenceRequest,
)
from agent.domain.intelligence_local_runtime import (
    DeterministicLocalIntelligenceRuntime,
)
from agent.domain.project_workflow_intent import (
    DeterministicProjectWorkflowIntent,
)


class DeterministicProjectWorkflowIntentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.recognizer = DeterministicProjectWorkflowIntent()

    def test_recognizes_supported_persian_flutter_counter_workflow(self) -> None:
        result = self.recognizer.recognize(
            "یک پروژه counter با flutter بساز و آن را در android studio اجرا کن"
        )

        self.assertIsNotNone(result)
        self.assertEqual(result.project_name, "counter")
        self.assertEqual(result.framework, "flutter")
        self.assertEqual(result.ide, "android_studio")
        self.assertTrue(result.create_project)
        self.assertTrue(result.open_ide)
        self.assertTrue(result.run_app)

    def test_rejects_project_with_unsupported_name(self) -> None:
        result = self.recognizer.recognize(
            "یک پروژه فروشگاهی با flutter بساز و آن را در android studio اجرا کن"
        )

        self.assertIsNone(result)

    def test_rejects_incomplete_workflow(self) -> None:
        result = self.recognizer.recognize(
            "یک پروژه counter با flutter بساز"
        )

        self.assertIsNone(result)


class DeterministicLocalIntelligenceProjectWorkflowTests(unittest.TestCase):
    def test_materializes_five_sequential_tasks(self) -> None:
        runtime = DeterministicLocalIntelligenceRuntime()
        decision = runtime.decide(
            request=IntelligenceRequest(
                request_id="request-project-runtime",
                intent=MissionIntakeRequest(
                    request_id="request-project-runtime",
                    text="یک پروژه counter با flutter بساز و آن را در android studio اجرا کن",
                ),
            )
        )

        self.assertEqual(decision.kind, IntelligenceDecisionKind.PROPOSE)
        self.assertIsNotNone(decision.proposal)
        proposal = decision.proposal
        self.assertEqual(proposal.project.name, "counter")
        self.assertEqual(len(proposal.planner_proposal.tasks), 5)
        self.assertEqual(
            proposal.planner_proposal.tasks[1].depends_on,
            (proposal.planner_proposal.tasks[0].id,),
        )
        self.assertEqual(
            proposal.planner_proposal.tasks[-1].depends_on,
            (proposal.planner_proposal.tasks[-2].id,),
        )


if __name__ == "__main__":
    unittest.main()
