from __future__ import annotations

import unittest

from agent.runtime.application_intent_integration import (
    ApplicationIntentIntegrationBoundary,
)


class ProviderRequestRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_generic_request_never_invokes_provider_classifier_or_semantic_resolver(self):
        class ForbiddenResolver:
            async def resolve_async(self, text: str, request_id: str):
                raise AssertionError("Generic request must not be sent for semantic classification")

        boundary = ApplicationIntentIntegrationBoundary(semantic_resolver=ForbiddenResolver())
        result = await boundary.evaluate_async(
            request_id="no-provider-classification",
            task="What is the difference between HTTP and HTTPS?",
        )

        self.assertFalse(result.handled)
        self.assertIsNone(result.resolved_intent)
        self.assertIsNone(result.execution_intent)
        self.assertIsNone(result.decision)

    async def test_explicit_project_prefix_keeps_local_admission_boundary(self):
        boundary = ApplicationIntentIntegrationBoundary()
        result = await boundary.evaluate_async(
            request_id="explicit-local-project",
            task="project: Build an inventory application",
        )
        self.assertTrue(result.handled)


if __name__ == "__main__":
    unittest.main()
