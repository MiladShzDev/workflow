from __future__ import annotations

import asyncio
import unittest
from types import SimpleNamespace

from agent.domain.intelligence import IntelligenceDecisionKind
from agent.domain.provider_project_planning import ProviderProjectPlanningAdapter
from agent.provider_manager import ProviderManager
from agent.router.provider_registry import init_registry
from agent.semantic.nlu import ExistingProviderLanguageInterpreter, NaturalLanguageIntent, NaturalLanguageIntentResolver
from agent.runtime.application_intent_integration import (
    ApplicationIntentIntegrationBoundary,
)
from agent.task_runner import TaskRunner
from agent.core.request_state import RequestStateManager


class ApplicationIntentIntegrationBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.boundary = ApplicationIntentIntegrationBoundary()

    def test_generic_request_is_forwarded_without_provider_classification(self) -> None:
        class ForbiddenResolver:
            async def classify_async(self, text, request_id):
                raise AssertionError("Provider must not classify the user request")

            async def resolve_async(self, text, request_id):
                raise AssertionError("Provider must not build a request-intent graph")

        boundary = ApplicationIntentIntegrationBoundary(semantic_resolver=ForbiddenResolver())
        result = asyncio.run(
            boundary.evaluate_async(
                request_id="request-no-provider-classification",
                task="Explain how a database index works",
            )
        )

        self.assertFalse(result.handled)
        self.assertIsNone(result.resolved_intent)
        self.assertIsNone(result.execution_intent)

    def test_persian_explanation_recovery_does_not_match_application_operation(self) -> None:
        self.assertFalse(
            ApplicationIntentIntegrationBoundary._is_explicit_persian_explanation_request(
                "در مورد ماشین جدید تسلا توضیح بده و فایل ایجاد کن"
            )
        )
        self.assertFalse(
            ApplicationIntentIntegrationBoundary._is_explicit_persian_explanation_request(
                "ماشین جدید تسلا را در Workspace پیاده‌سازی کن"
            )
        )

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

    def test_domain_specific_natural_language_is_not_admitted_by_sync_legacy_path(self) -> None:
        result = self.boundary.evaluate(
            request_id="request-batch2-natural-project",
            task="یک پروژه counter با flutter بساز و آن را در android studio اجرا کن",
        )

        self.assertFalse(result.handled)

    def test_unsupported_natural_language_project_remains_unhandled(self) -> None:
        result = self.boundary.evaluate(
            request_id="request-batch2-unsupported-project",
            task="یک پروژه فروشگاهی با flutter بساز و آن را در android studio اجرا کن",
        )

        self.assertFalse(result.handled)


class _ProviderPlanningTransport:
    def __init__(self):
        self.calls = []

    async def plan(self, *, prompt, request_id):
        import json
        payload = json.loads(prompt)
        self.calls.append((request_id, payload))
        mission_id = payload["mission_id"]
        project_id = payload["project_id"]
        workspace_id = payload["workspace_id"]
        return {
            "schema_version": "1",
            "plan_id": f"provider-plan-{request_id}",
            "mission_id": mission_id,
            "project_id": project_id,
            "workspace_id": workspace_id,
            "project_intent": payload["project_intent"],
            "mission_objective": "Provider-planned inventory application",
            "architecture_intent": ["Layered application architecture"],
            "phases": [{"id": "phase-provider", "order": 1, "batch_ids": ["batch-provider"]}],
            "batches": [{"id": "batch-provider", "phase_id": "phase-provider", "order": 1, "task_ids": ["task-provider"]}],
            "tasks": [{
                "id": "task-provider",
                "title": "Implement inventory domain",
                "description": "Implement the provider-planned inventory domain.",
                "acceptance_criteria": ["Inventory items can be created and listed."],
                "depends_on": [],
            }],
            "routing_requirements": [{
                "task_id": "task-provider",
                "required_capabilities": ["coding"],
                "modality": "text",
                "min_context_capacity": 1000,
                "complexity": 0.5,
                "min_reliability": 0.8,
                "max_latency_ms": 5000,
            }],
            "execution_constraints": ["Do not mutate workspace during planning."],
            "verification_intent": ["Verify inventory creation and listing."],
            "documentation_intent": [{
                "relative_path": "README.md",
                "purpose": "Project usage guide",
                "phase_id": "phase-provider",
                "batch_id": "batch-provider",
                "task_id": "task-provider",
                "content_responsibility": "Document project setup and usage",
                "verification_expectation": "Verify README.md exists",
            }],
            "output_contracts": [{
                "task_id": "task-provider",
                "relative_path": "README.md",
                "mode": "create_file",
                "section": None,
                "symbol": None,
            }],
        }


class _FailingIntelligence:
    def decide(self, *, request):
        raise AssertionError("generic provider-backed project planning must bypass local Intelligence")


class ProviderBackedGenericProjectCompositionTests(unittest.IsolatedAsyncioTestCase):
    async def test_provider_nlu_does_not_block_task_submission_ack(self):
        class SlowIntentIntegration:
            async def evaluate_async(self, *, request_id, task):
                await asyncio.sleep(0.05)
                return SimpleNamespace(
                    handled=False,
                    execution_intent=None,
                    resolved_intent={"intent_class": "CHAT"},
                )

        class Worker:
            def __init__(self, request_manager):
                self.request_manager = request_manager
                self.calls = []

            async def submit(self, **kwargs):
                self.calls.append(kwargs)
                return self.request_manager.update_status(
                    kwargs["request_id"],
                    "queued",
                )

        request_manager = RequestStateManager()
        worker = Worker(request_manager)
        runner = TaskRunner(
            workspace_manager=None,
            orchestrator=None,
            planner=None,
            request_worker=worker,
            context=None,
            request_manager=request_manager,
            intent_integration=SlowIntentIntegration(),
        )

        result = await runner.run("say hello")

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "queued")
        request_id = result["id"]
        self.assertIsInstance(request_id, str)

        state_before_nlu = request_manager.get(request_id)
        self.assertEqual(state_before_nlu["status"], "queued")

        await asyncio.sleep(0.08)

        state_after_nlu = request_manager.get(request_id)
        self.assertEqual(state_after_nlu["status"], "queued")
        self.assertEqual(len(worker.calls), 1)
        self.assertEqual(
            worker.calls[0]["semantic_intent"],
            {"intent_class": "CHAT"},
        )




if __name__ == "__main__":
    unittest.main()



class SemanticClassificationPromptContractTests(unittest.TestCase):


if __name__ == "__main__":
    unittest.main()



class SemanticClassificationPromptContractTests(unittest.TestCase):
    def test_classifier_prompt_uses_one_literal_enum_value(self):
        prompt = ExistingProviderLanguageInterpreter._build_classification_prompt(
            "Give me a short answer.", request_id="classification-prompt-contract"
        )
        self.assertIn('"intent_class": "TASK"', prompt)
        self.assertIn('MUST be exactly one of these five literal strings', prompt)
        self.assertNotIn('"intent_class": "PROJECT | TASK | CHAT | QUESTION | AMBIGUOUS"', prompt)

    def test_semantic_graph_prompt_uses_one_literal_enum_value(self):
        prompt = ExistingProviderLanguageInterpreter._build_prompt(
            "Create a file.", request_id="semantic-prompt-contract"
        )
        self.assertIn('"intent_class": "TASK"', prompt)
        self.assertNotIn('"intent_class": "PROJECT | TASK | CHAT | QUESTION | AMBIGUOUS"', prompt)
