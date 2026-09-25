from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.project.provider_project_intent_classifier import (
    ProjectIntentClassification,
    ProviderBackedProjectIntentClassifier,
)
from agent.runtime.autonomous_project_intent_integration import (
    AutonomousProjectIntentIntegrationBoundary,
)


class _Provider:
    name = "openai"

    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def status(self):
        return {"provider": self.name, "connected": True}

    def capabilities(self):
        return ["reasoning", "architecture"]

    async def send(self, message, request_id):
        self.calls.append((message, request_id))
        return self.payload


class ProviderBackedProjectIntentClassifierTests(unittest.IsolatedAsyncioTestCase):
    async def test_classifies_unprefixed_project_without_domain_allowlist(self):
        provider = _Provider(
            {
                "language": "fa",
                "confidence": 0.94,
                "kind": "PROJECT",
                "normalized_objective": "Build a recipe planning service",
                "project_name": "Recipe Planner",
                "reason": "multi-step product outcome",
            }
        )
        classifier = ProviderBackedProjectIntentClassifier()

        with patch(
            "agent.project.provider_project_intent_classifier.get_all_providers",
            return_value=[provider],
        ):
            result = await classifier.classify(
                text="یک پروژه برای برنامه‌ریزی و مدیریت دستور غذا بساز",
                request_id="request-project",
            )

        self.assertEqual(result.kind, "PROJECT")
        self.assertEqual(result.confidence, 0.94)
        self.assertEqual(result.project_name, "Recipe Planner")
        self.assertEqual(provider.calls[0][1], "request-project")
        prompt = provider.calls[0][0]
        self.assertIn("domain-specific", prompt)
        self.assertIn("3D", prompt)
        self.assertIn("graphic design", prompt)
        self.assertIn("USER REQUEST", prompt)

    async def test_classifies_chat_and_task_without_project_mapping(self):
        provider = _Provider(
            {
                "confidence": 0.98,
                "kind": "CHAT",
                "reason": "conversational request",
            }
        )
        classifier = ProviderBackedProjectIntentClassifier()

        with patch(
            "agent.project.provider_project_intent_classifier.get_all_providers",
            return_value=[provider],
        ):
            result = await classifier.classify(
                text="سلام، حالت چطوره؟",
                request_id="request-chat",
            )

        self.assertEqual(result.kind, "CHAT")
        self.assertIsNone(result.project_name)

    async def test_connected_provider_is_required(self):
        classifier = ProviderBackedProjectIntentClassifier()

        with patch(
            "agent.project.provider_project_intent_classifier.get_all_providers",
            return_value=[],
        ):
            with self.assertRaisesRegex(RuntimeError, "Provider"):
                await classifier.classify(
                    text="یک پروژه بساز",
                    request_id="request-no-provider",
                )


class AutonomousProjectIntentIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_unprefixed_project_enters_project_planning(self):
        classifier = SimpleNamespace(
            classify=AsyncMock(
                return_value=ProjectIntentClassification(
                    kind="PROJECT",
                    confidence=0.91,
                    normalized_objective="Build a 3D scene",
                    project_name="Studio Scene",
                )
            )
        )
        proposal = SimpleNamespace(
            project=SimpleNamespace(
                id="project-1",
                workspace_id="workspace-1",
            ),
            project_plan=SimpleNamespace(plan_id="plan-1"),
            execution_model=SimpleNamespace(),
        )
        planner = SimpleNamespace(plan=AsyncMock(return_value=proposal))
        bootstrap = SimpleNamespace(succeeded=True, workspace_path=None)
        mission_initialization = SimpleNamespace(
            initialize=lambda **_: bootstrap,
        )
        workspace_manager = SimpleNamespace(
            has_selected_workspace=lambda: False,
            project_workspace_path=lambda project_id: None,
            get_project_workspace=lambda project_id, workspace_id: object(),
            get_project_workspace_at=lambda *args: object(),
        )
        boundary = AutonomousProjectIntentIntegrationBoundary(
            workspace_manager=workspace_manager,
            planner=planner,
            mission_initialization=mission_initialization,
            classifier=classifier,
        )

        with patch(
            "agent.runtime.autonomous_project_intent_integration.ProjectControlPlanePersistence.save"
        ) as save:
            result = await boundary.evaluate(
                request_id="request-project",
                task="یک پروژه برای ساخت یک صحنه سه‌بعدی بساز",
            )

        self.assertTrue(result.handled)
        self.assertIs(result.proposal, proposal)
        classifier.classify.assert_awaited_once()
        planner.plan.assert_awaited_once()
        save.assert_called_once()

    async def test_non_project_request_stays_on_existing_path(self):
        classifier = SimpleNamespace(
            classify=AsyncMock(
                return_value=ProjectIntentClassification(
                    kind="CHAT",
                    confidence=0.99,
                )
            )
        )
        planner = SimpleNamespace(plan=AsyncMock())
        mission_initialization = SimpleNamespace(initialize=AsyncMock())
        workspace_manager = SimpleNamespace(
            has_selected_workspace=lambda: False,
        )
        boundary = AutonomousProjectIntentIntegrationBoundary(
            workspace_manager=workspace_manager,
            planner=planner,
            mission_initialization=mission_initialization,
            classifier=classifier,
        )

        result = await boundary.evaluate(
            request_id="request-chat",
            task="سلام، یک توضیح کوتاه بده",
        )

        self.assertFalse(result.handled)
        planner.plan.assert_not_awaited()
        mission_initialization.initialize.assert_not_awaited()

    async def test_low_confidence_project_classification_fails_closed_to_existing_path(self):
        classifier = SimpleNamespace(
            classify=AsyncMock(
                return_value=ProjectIntentClassification(
                    kind="PROJECT",
                    confidence=0.60,
                )
            )
        )
        planner = SimpleNamespace(plan=AsyncMock())
        mission_initialization = SimpleNamespace(initialize=AsyncMock())
        workspace_manager = SimpleNamespace(
            has_selected_workspace=lambda: False,
        )
        boundary = AutonomousProjectIntentIntegrationBoundary(
            workspace_manager=workspace_manager,
            planner=planner,
            mission_initialization=mission_initialization,
            classifier=classifier,
        )

        result = await boundary.evaluate(
            request_id="request-ambiguous",
            task="یک چیز ساده بساز",
        )

        self.assertFalse(result.handled)
        planner.plan.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
