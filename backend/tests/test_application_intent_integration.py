from __future__ import annotations

import asyncio
import unittest

from agent.runtime.application_intent_integration import (
    ApplicationIntentIntegrationBoundary,
)


class ApplicationIntentIntegrationBoundaryTests(unittest.TestCase):
    def test_generic_request_is_forwarded_without_provider_classification(self) -> None:
        class ForbiddenResolver:
            async def classify_async(self, text, request_id):
                raise AssertionError("Provider must not classify the user request")

            async def resolve_async(self, text, request_id):
                raise AssertionError("Provider must not build a request-intent graph")

        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=ForbiddenResolver()
        )
        result = asyncio.run(
            boundary.evaluate_async(
                request_id="request-no-provider-classification",
                task="Explain how a database index works",
            )
        )

        self.assertFalse(result.handled)
        self.assertIsNone(result.resolved_intent)
        self.assertIsNone(result.execution_intent)
        self.assertIsNone(result.decision)
        self.assertIsNone(result.plan)

    def test_explicit_project_prefix_keeps_existing_local_admission(self) -> None:
        boundary = ApplicationIntentIntegrationBoundary()
        result = asyncio.run(
            boundary.evaluate_async(
                request_id="request-explicit-project",
                task="project: Build an inventory application",
            )
        )

        self.assertTrue(result.handled)

    def test_empty_request_is_rejected_before_provider_routing(self) -> None:
        boundary = ApplicationIntentIntegrationBoundary()
        with self.assertRaises(ValueError):
            asyncio.run(
                boundary.evaluate_async(
                    request_id="request-empty",
                    task="  ",
                )
            )


if __name__ == "__main__":
    unittest.main()
