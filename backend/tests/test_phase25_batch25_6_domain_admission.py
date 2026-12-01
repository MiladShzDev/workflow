from __future__ import annotations

import unittest

from agent.runtime.application_intent_integration import ApplicationIntentIntegrationBoundary


class Batch256DomainAdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def test_unrelated_domain_project_request_is_passed_through_without_classification(self):
        result = await ApplicationIntentIntegrationBoundary().evaluate_async(
            request_id="batch25-6-inventory",
            task="Create an inventory application for tracking stock.",
        )

        self.assertFalse(result.handled)
        self.assertIsNone(result.plan)

    async def test_flutter_counter_request_is_passed_through_without_classification(self):
        result = await ApplicationIntentIntegrationBoundary().evaluate_async(
            request_id="batch25-6-counter",
            task="Create a Flutter counter application and run it in Android Studio.",
        )

        self.assertFalse(result.handled)
        self.assertIsNone(result.plan)

    async def test_legacy_explicit_project_prefix_remains_compatible(self):
        result = await ApplicationIntentIntegrationBoundary().evaluate_async(
            request_id="batch25-6-explicit",
            task="project: Build an inventory acceptance: items can be created",
        )

        self.assertTrue(result.handled)
        self.assertIsNotNone(result.decision)
        self.assertIsNotNone(result.plan)

    async def test_sync_generic_path_is_not_a_second_project_admission_authority(self):
        result = ApplicationIntentIntegrationBoundary().evaluate(
            request_id="batch25-6-sync-generic",
            task="Create an inventory application.",
        )
        self.assertFalse(result.handled)


if __name__ == "__main__":
    unittest.main()
