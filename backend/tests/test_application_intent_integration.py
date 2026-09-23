from __future__ import annotations

import unittest

from agent.domain.intelligence import IntelligenceDecisionKind
from agent.runtime.application_intent_integration import (
    ApplicationIntentIntegrationBoundary,
)


class ApplicationIntentIntegrationBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.boundary = ApplicationIntentIntegrationBoundary()

    def test_explicit_mission_reaches_intelligence_and_materializes_plan(self) -> None:
        result = self.boundary.evaluate(
            request_id="request-batch2-mission",
            task="mission: Build a counter acceptance: project exists; tests pass",
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertIsNotNone(result.plan)
        self.assertEqual(
            result.plan.mission.project_id,
            result.plan.project.id,
        )
        self.assertEqual(
            result.plan.task_graph.mission_id,
            result.plan.mission.id,
        )

        summary = self.boundary.summarize(result)
        self.assertEqual(summary["decision"], "propose")
        self.assertIn("project_plan", summary)
        self.assertTrue(summary["project_plan"]["task_ids"])

    def test_explicit_project_does_not_bypass_intelligence(self) -> None:
        result = self.boundary.evaluate(
            request_id="request-batch2-project",
            task="project: Build a counter acceptance: project exists",
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.CLARIFY.value)
        self.assertIsNone(result.plan)
        self.assertTrue(result.decision.reason)

    def test_unmarked_coding_request_remains_on_existing_path(self) -> None:
        result = self.boundary.evaluate(
            request_id="request-batch2-coding",
            task="یک فایل test02.dart بساز",
        )

        self.assertFalse(result.handled)
        self.assertIsNone(result.decision)
        self.assertIsNone(result.plan)

    def test_supported_natural_language_flutter_project_is_decomposed(self) -> None:
        result = self.boundary.evaluate(
            request_id="request-batch2-natural-project",
            task="یک پروژه counter با flutter بساز و آن را در android studio اجرا کن",
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertIsNotNone(result.plan)
        self.assertEqual(result.plan.project.name, "counter")
        self.assertEqual(len(result.plan.task_graph.task_ids), 5)
        self.assertEqual(
            result.plan.task_graph.topological_order(),
            result.plan.task_graph.task_ids,
        )
        self.assertEqual(
            result.plan.task_graph.dependencies_of(
                result.plan.task_graph.task_ids[-1]
            ),
            (result.plan.task_graph.task_ids[-2],),
        )

    def test_unsupported_natural_language_project_remains_unhandled(self) -> None:
        result = self.boundary.evaluate(
            request_id="request-batch2-unsupported-project",
            task="یک پروژه فروشگاهی با flutter بساز و آن را در android studio اجرا کن",
        )

        self.assertFalse(result.handled)


if __name__ == "__main__":
    unittest.main()
