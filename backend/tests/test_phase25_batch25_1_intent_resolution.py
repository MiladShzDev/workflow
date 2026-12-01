from __future__ import annotations

import unittest

from agent.domain.intelligence import IntelligenceDecisionKind
from agent.runtime.application_intent_integration import ApplicationIntentIntegrationBoundary


class Phase25IntentResolutionTests(unittest.IsolatedAsyncioTestCase):
    async def test_generic_project_request_is_not_sent_for_provider_classification(self):
        boundary = ApplicationIntentIntegrationBoundary()
        result = await boundary.evaluate_async(
            request_id="request-generic-project",
            task="Build an inventory application",
        )

        self.assertFalse(result.handled)
        self.assertIsNone(result.decision)
        self.assertIsNone(result.plan)

    async def test_generic_chat_question_and_task_requests_pass_through(self):
        for task in (
            "say hello",
            "What is HTTP?",
            "Build a Flutter counter application",
        ):
            with self.subTest(task=task):
                result = await ApplicationIntentIntegrationBoundary().evaluate_async(
                    request_id=f"request-{len(task)}",
                    task=task,
                )
                self.assertFalse(result.handled)
                self.assertIsNone(result.decision)

    async def test_explicit_project_prefix_keeps_local_admission_boundary(self):
        result = await ApplicationIntentIntegrationBoundary().evaluate_async(
            request_id="request-explicit-project",
            task="project: Build a counter acceptance: project exists",
        )
        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertIsNotNone(result.plan)

    async def test_sync_generic_path_is_not_a_second_project_admission_authority(self):
        result = ApplicationIntentIntegrationBoundary().evaluate(
            request_id="request-sync-generic",
            task="Create an inventory application.",
        )
        self.assertFalse(result.handled)


if __name__ == "__main__":
    unittest.main()
