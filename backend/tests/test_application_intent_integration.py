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

    def test_chat_classification_skips_structured_semantic_resolution(self) -> None:
        class FakeResolver:
            async def classify_async(self, text, request_id):
                return NaturalLanguageIntent(kind="chat", language="fa", confidence=0.99, parameters={}, phase25_kind="CHAT", evidence=("direct text request",))

            async def resolve_async(self, text, request_id):
                raise AssertionError("CHAT must not request a semantic operation graph")

        boundary = ApplicationIntentIntegrationBoundary(semantic_resolver=FakeResolver())
        result = asyncio.run(
            boundary.evaluate_async(
                request_id="request-classified-chat",
                task="برایم دستور پخت کیک شکلاتی بده",
            )
        )
        self.assertFalse(result.handled)
        self.assertEqual(result.resolved_intent.phase25_kind, "CHAT")

    def test_ambiguous_classification_uses_generic_second_pass_before_rejection(self) -> None:
        prompts = (
            "Explain the latest Tesla car.",
            "Write a short poem about the ocean.",
            "Compare two approaches to learning a language.",
        )
        for index, prompt in enumerate(prompts):
            with self.subTest(prompt=prompt):
                class FakeResolver:
                    async def classify_async(self, text, request_id):
                        return NaturalLanguageIntent(
                            kind="ambiguous",
                            language="unknown",
                            confidence=0.2,
                            parameters={},
                            phase25_kind="AMBIGUOUS",
                            evidence=("The classifier could not confidently distinguish the request type.",),
                        )

                    async def resolve_async(self, text, request_id):
                        return NaturalLanguageIntent(
                            kind="chat",
                            language="en",
                            confidence=0.99,
                            parameters={},
                            operations=(),
                            goal="direct answer in chat",
                            entities={},
                            requirements=(),
                            constraints={},
                            phase25_kind="CHAT",
                            evidence=("The semantic response pass resolved a response-only request.",),
                        )

                boundary = ApplicationIntentIntegrationBoundary(semantic_resolver=FakeResolver())
                result = asyncio.run(
                    boundary.evaluate_async(
                        request_id=f"request-generic-ambiguous-{index}",
                        task=prompt,
                    )
                )
                self.assertFalse(result.handled)
                self.assertEqual(result.resolved_intent.phase25_kind, "CHAT")
                self.assertEqual(result.resolved_intent.operations, ())
                self.assertIsNone(result.execution_intent)

    def test_persistently_ambiguous_semantics_get_one_generic_response_classification_retry(self) -> None:
        class FakeResolver:
            def __init__(self):
                self.classification_calls = 0

            async def classify_async(self, text, request_id):
                self.classification_calls += 1
                if self.classification_calls == 1:
                    return NaturalLanguageIntent(
                        kind="ambiguous",
                        language="unknown",
                        confidence=0.2,
                        parameters={},
                        phase25_kind="AMBIGUOUS",
                        evidence=("Initial classifier abstained.",),
                    )
                return NaturalLanguageIntent(
                    kind="question",
                    language="en",
                    confidence=0.95,
                    parameters={},
                    phase25_kind="QUESTION",
                    evidence=("The request asks for information.",),
                )

            async def resolve_async(self, text, request_id):
                return NaturalLanguageIntent(
                    kind="ambiguous",
                    language="unknown",
                    confidence=0.1,
                    parameters={},
                    phase25_kind="AMBIGUOUS",
                    evidence=("The structured semantic pass remained uncertain.",),
                )

        resolver = FakeResolver()
        boundary = ApplicationIntentIntegrationBoundary(semantic_resolver=resolver)
        result = asyncio.run(
            boundary.evaluate_async(
                request_id="request-generic-classification-retry",
                task="What is an electric vehicle?",
            )
        )
        self.assertFalse(result.handled)
        self.assertEqual(result.resolved_intent.phase25_kind, "QUESTION")
        self.assertEqual(result.resolved_intent.operations, ())
        self.assertEqual(resolver.classification_calls, 2)
        self.assertIsNone(result.execution_intent)

    def test_explicit_persian_explanation_recovers_as_response_only_question(self) -> None:
        class FakeResolver:
            def __init__(self):
                self.classification_calls = 0

            async def classify_async(self, text, request_id):
                self.classification_calls += 1
                return NaturalLanguageIntent(
                    kind="ambiguous",
                    language="unknown",
                    confidence=0.2,
                    parameters={},
                    phase25_kind="AMBIGUOUS",
                    evidence=("Provider abstained.",),
                )

            async def resolve_async(self, text, request_id):
                return NaturalLanguageIntent(
                    kind="ambiguous",
                    language="unknown",
                    confidence=0.2,
                    parameters={},
                    phase25_kind="AMBIGUOUS",
                    evidence=("Provider abstained.",),
                )

        resolver = FakeResolver()
        boundary = ApplicationIntentIntegrationBoundary(semantic_resolver=resolver)
        result = asyncio.run(
            boundary.evaluate_async(
                request_id="request-persian-explanation-recovery",
                task="در مورد ماشین جدید تسلا به من توضیح بده",
            )
        )

        self.assertFalse(result.handled)
        self.assertEqual(result.resolved_intent.phase25_kind, "QUESTION")
        self.assertEqual(result.resolved_intent.language, "fa")
        self.assertEqual(result.resolved_intent.operations, ())
        self.assertIsNone(result.execution_intent)
        self.assertEqual(resolver.classification_calls, 2)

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

    def test_persistently_ambiguous_retry_fails_closed(self) -> None:
        class FakeResolver:
            async def classify_async(self, text, request_id):
                return NaturalLanguageIntent(
                    kind="ambiguous",
                    language="unknown",
                    confidence=0.2,
                    parameters={},
                    phase25_kind="AMBIGUOUS",
                    evidence=("Classification remains uncertain.",),
                )

            async def resolve_async(self, text, request_id):
                return NaturalLanguageIntent(
                    kind="ambiguous",
                    language="unknown",
                    confidence=0.2,
                    parameters={},
                    phase25_kind="AMBIGUOUS",
                    evidence=("Semantic resolution remains uncertain.",),
                )

        boundary = ApplicationIntentIntegrationBoundary(semantic_resolver=FakeResolver())
        result = asyncio.run(
            boundary.evaluate_async(
                request_id="request-generic-retry-still-ambiguous",
                task="Do the thing.",
            )
        )
        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.REJECT.value)
        self.assertIn("ambiguous", result.decision.reason.lower())

    def test_low_confidence_classification_is_rechecked_without_topic_heuristics(self) -> None:
        class FakeResolver:
            async def classify_async(self, text, request_id):
                return NaturalLanguageIntent(
                    kind="chat",
                    language="en",
                    confidence=0.2,
                    parameters={},
                    phase25_kind="CHAT",
                    evidence=("The initial classification confidence is low.",),
                )

            async def resolve_async(self, text, request_id):
                return NaturalLanguageIntent(
                    kind="question",
                    language="en",
                    confidence=0.99,
                    parameters={},
                    operations=(),
                    goal="answer the question",
                    entities={},
                    requirements=(),
                    constraints={},
                    phase25_kind="QUESTION",
                    evidence=("The second semantic pass resolved an informational request.",),
                )

        boundary = ApplicationIntentIntegrationBoundary(semantic_resolver=FakeResolver())
        result = asyncio.run(
            boundary.evaluate_async(
                request_id="request-generic-low-confidence",
                task="What changed in the latest electric vehicles?",
            )
        )
        self.assertFalse(result.handled)
        self.assertEqual(result.resolved_intent.phase25_kind, "QUESTION")
        self.assertEqual(result.resolved_intent.operations, ())
        self.assertIsNone(result.execution_intent)

    def test_project_classification_routes_original_request_to_project_planner(self) -> None:
        user_request = "یک اپ مدیریت کتابخانه با ورود کاربران و جست‌وجوی کتاب بساز"

        class FakeResolver:
            async def classify_async(self, text, request_id):
                return NaturalLanguageIntent(kind="create_project", language="fa", confidence=0.99, parameters={}, phase25_kind="PROJECT", evidence=("multi-step project request",))

            async def resolve_async(self, text, request_id):
                raise AssertionError("PROJECT must route directly to the project template")

        class FakePlanner:
            def __init__(self):
                self.request = None
                self.user_request = None
                self.request_id = None

            async def plan(self, *, request, user_request, request_id):
                self.request = request
                self.user_request = user_request
                self.request_id = request_id
                return SimpleNamespace(plan=SimpleNamespace(project_id=request.project.id))

        planner = FakePlanner()
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=FakeResolver(),
            project_planner=planner,
        )
        result = asyncio.run(
            boundary.evaluate_async(
                request_id="request-classified-project",
                task=user_request,
            )
        )

        self.assertTrue(result.handled)
        self.assertIsNotNone(result.provider_plan)
        self.assertEqual(planner.user_request, user_request)
        self.assertEqual(planner.request_id, "request-classified-project")
        self.assertEqual(planner.request.mission.objective, user_request)
        self.assertEqual(planner.request.mission.acceptance_criteria, (user_request,))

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
    async def test_generic_project_uses_provider_planner_instead_of_local_intelligence(self):
        transport = _ProviderPlanningTransport()
        planner = ProviderProjectPlanningAdapter(transport=transport)
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(_SemanticInterpreter(_project_payload())),
            intelligence=_FailingIntelligence(),
            project_planner=planner,
        )

        result = await boundary.evaluate_async(
            request_id="request-provider-planning",
            task="Create an inventory application.",
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertIsNone(result.decision)
        self.assertIsNotNone(result.provider_plan)
        self.assertEqual(result.plan.task_graph.task_ids, ("task-provider",))
        self.assertEqual(result.plan.mission.objective, "Create an inventory application")
        self.assertEqual(result.provider_plan.mission_objective, "Provider-planned inventory application")
        self.assertEqual(len(transport.calls), 1)
        self.assertEqual(transport.calls[0][0], "request-provider-planning")
        self.assertEqual(transport.calls[0][1]["project_intent"], "Create an inventory application.")
        summary = boundary.summarize(result)
        self.assertEqual(summary["decision"], "propose")
        self.assertIn("planning", summary)
        self.assertEqual(
            summary["planning"]["verification_intent"],
            ["Verify inventory creation and listing."],
        )

    async def test_project_classification_can_include_file_operations_without_direct_execution(self):
        payload = {
            "language": "en",
            "confidence": 0.99,
            "intent_class": "PROJECT",
            "evidence": ["The request explicitly asks for a small project and concrete artifacts."],
            "goal": "Create and verify the small Batch25Acceptance project.",
            "entities": {"project_name": "Batch25Acceptance", "files": ["README.md", "acceptance.txt"]},
            "requirements": [
                "Create README.md with the requested sentence.",
                "Create acceptance.txt with the requested token.",
                "Verify the created files.",
            ],
            "constraints": {"project_size": "small"},
            "operations": [
                {"kind": "create_file", "parameters": {"path": "Batch25Acceptance/README.md", "content": "Batch 25.7 acceptance artifact."}, "constraints": {}, "depends_on": []},
                {"kind": "create_file", "parameters": {"path": "Batch25Acceptance/acceptance.txt", "content": "PROJECT_E2E_OK"}, "constraints": {}, "depends_on": []},
            ],
        }
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(_SemanticInterpreter(payload)),
            project_planner=ProviderProjectPlanningAdapter(transport=_SemanticPlanningTransport()),
        )

        result = await boundary.evaluate_async(
            request_id="request-project-file-operations",
            task="Create a small Batch25Acceptance project with two files and verify them.",
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertIsNotNone(result.plan)
        self.assertEqual(result.plan.project.name, "Batch25Acceptance")


    async def test_project_file_operations_supply_requirements_when_provider_omits_them(self):
        payload = {
            "language": "en",
            "confidence": 1.0,
            "intent_class": "PROJECT",
            "evidence": ["The request names a project and concrete file artifacts."],
            "goal": "Create and verify the small Batch25Acceptance project.",
            "entities": {"project_name": "Batch25Acceptance"},
            "requirements": [],
            "constraints": {},
            # Match the real Desktop provider shape: several project/file/
            # inspection operations with no separately populated requirements.
            "operations": [
                {
                    "kind": "create_project",
                    "parameters": {"project_name": "Batch25Acceptance"},
                },
                {
                    "kind": "create_directory",
                    "parameters": {"path": "Batch25Acceptance"},
                },
                {
                    "kind": "create_file",
                    "parameters": {
                        "path": "README.md",
                        "content": "Batch 25.7 acceptance artifact.",
                    },
                },
                {
                    "kind": "create_file",
                    "parameters": {
                        "path": "acceptance.txt",
                        "content": "PROJECT_E2E_OK",
                    },
                },
                {
                    "kind": "list_files",
                    "parameters": {"path": "Batch25Acceptance"},
                },
            ],
        }
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(_SemanticInterpreter(payload)),
            project_planner=ProviderProjectPlanningAdapter(transport=_SemanticPlanningTransport()),
        )

        result = await boundary.evaluate_async(
            request_id="request-project-missing-requirements",
            task=(
                "Create a small Batch25Acceptance project with README.md containing "
                "'Batch 25.7 acceptance artifact.' and acceptance.txt containing "
                "'PROJECT_E2E_OK', then verify both files."
            ),
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertIsNotNone(result.plan)
        self.assertEqual(result.plan.project.name, "Batch25Acceptance")
        self.assertEqual(
            result.plan.mission.acceptance_criteria,
            (
                "Create or update README.md with the requested content.",
                "Create or update acceptance.txt with the requested content.",
                "Verify that README.md exists and contains the requested content.",
                "Verify that acceptance.txt exists and contains the requested content.",
            ),
        )

    async def test_project_identity_can_be_derived_from_consistent_file_operation_paths(self):
        payload = {
            "language": "en",
            "confidence": 1.0,
            "intent_class": "PROJECT",
            "evidence": ["The request explicitly names a project and its artifacts."],
            "goal": "Create and verify the small Batch25Acceptance project.",
            "entities": {"files": ["Batch25Acceptance/README.md", "Batch25Acceptance/acceptance.txt"]},
            "requirements": [
                "Create README.md with the requested sentence.",
                "Create acceptance.txt with the requested token.",
                "Verify the created files.",
            ],
            "constraints": {},
            "operations": [
                {"kind": "create_file", "parameters": {"path": "Batch25Acceptance/README.md", "content": "Batch 25.7 acceptance artifact."}},
                {"kind": "create_file", "parameters": {"path": "Batch25Acceptance/acceptance.txt", "content": "PROJECT_E2E_OKI."}},
            ],
        }
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(_SemanticInterpreter(payload)),
            project_planner=ProviderProjectPlanningAdapter(transport=_SemanticPlanningTransport()),
        )

        result = await boundary.evaluate_async(
            request_id="request-project-path-derived-identity",
            task="Create a small Batch25Acceptance project with two files and verify them.",
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertEqual(result.plan.project.name, "Batch25Acceptance")

    async def test_inconsistent_file_operation_roots_fail_closed(self):
        payload = _project_payload()
        payload["intent_class"] = "PROJECT"
        payload["entities"] = {}
        payload["operations"] = [
            {"kind": "create_file", "parameters": {"path": "alpha/README.md", "content": "x"}},
            {"kind": "create_file", "parameters": {"path": "beta/acceptance.txt", "content": "y"}},
        ]
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(_SemanticInterpreter(payload)),
            project_planner=ProviderProjectPlanningAdapter(transport=_SemanticPlanningTransport()),
        )
        result = await boundary.evaluate_async(
            request_id="request-inconsistent-project-root",
            task="Create an application.",
        )
        self.assertEqual(result.kind, IntelligenceDecisionKind.REJECT.value)

    async def test_provider_planning_failure_fails_closed_without_materialization(self):
        class FailingTransport:
            async def plan(self, *, prompt, request_id):
                raise RuntimeError("provider unavailable")

        planner = ProviderProjectPlanningAdapter(transport=FailingTransport())
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(_SemanticInterpreter(_project_payload())),
            project_planner=planner,
        )

        result = await boundary.evaluate_async(
            request_id="request-provider-failure",
            task="Create an inventory application.",
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.REJECT.value)
        self.assertIsNone(result.plan)
        self.assertIsNone(result.provider_plan)
        self.assertIn("provider unavailable", result.decision.reason)




class _SemanticPlanningTransport:
    async def plan(self, *, prompt, request_id):
        import json
        payload = json.loads(prompt)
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
            "mission_objective": payload["mission_objective"],
            "architecture_intent": ["Generic application architecture"],
            "phases": [{"id": "phase-provider", "order": 1, "batch_ids": ["batch-provider"]}],
            "batches": [{"id": "batch-provider", "phase_id": "phase-provider", "order": 1, "task_ids": ["task-provider"]}],
            "tasks": [{
                "id": "task-provider",
                "title": payload["project_name"],
                "description": payload["mission_objective"],
                "acceptance_criteria": payload["mission_acceptance_criteria"],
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
            "execution_constraints": ["Planning is non-mutating."],
            "verification_intent": ["Verify the planned acceptance criteria."],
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


class _SemanticInterpreter:
    def __init__(self, payload):
        self.payload = payload
        self.request_ids = []

    async def interpret(self, *, text, request_id):
        self.request_ids.append(request_id)
        if isinstance(self.payload, str):
            return self.payload
        return dict(self.payload)


def _project_payload(language="en", project_name="inventory", goal="Create an inventory application"):
    return {
        "language": language,
        "confidence": 0.98,
        "goal": goal,
        "entities": {"project_name": project_name},
        "requirements": ["The project can create inventory items.", "The project can list inventory items."],
        "constraints": {"platform": "desktop"},
        "operations": [{
            "kind": "create_project",
            "parameters": {"project_name": project_name},
            "constraints": {},
            "depends_on": [],
        }],
    }


class CanonicalNaturalLanguageApplicationAdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def _boundary(self, payload, intelligence=None):
        resolver = NaturalLanguageIntentResolver(_SemanticInterpreter(payload))
        planner = ProviderProjectPlanningAdapter(
            transport=_SemanticPlanningTransport()
        )
        return ApplicationIntentIntegrationBoundary(
            semantic_resolver=resolver,
            intelligence=intelligence,
            project_planner=planner,
        )

    async def test_generic_project_is_admitted_without_counter_workflow(self):
        boundary = await self._boundary(_project_payload())
        result = await boundary.evaluate_async(
            request_id="request-generic-project",
            task="Please create an inventory application.",
        )
        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertEqual(result.plan.project.name, "inventory")
        self.assertNotEqual(result.plan.project.name, "counter")

    async def test_persian_english_german_equivalent_semantics_converge(self):
        plans = []
        for index, language in enumerate(("fa", "en", "de")):
            boundary = await self._boundary(_project_payload(language=language))
            result = await boundary.evaluate_async(
                request_id=f"request-equivalence-{index}",
                task="یک برنامه انبار بساز" if language == "fa" else "Build an inventory application",
            )
            self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
            plans.append(result.plan)

        semantics = [
            (
                plan.mission.objective,
                plan.project.name,
                plan.mission.acceptance_criteria,
                plan.task_graph.tasks[0].description,
            )
            for plan in plans
        ]
        self.assertEqual(semantics[0], semantics[1])
        self.assertEqual(semantics[1], semantics[2])

    async def test_ambiguous_project_semantics_fail_closed(self):
        payload = _project_payload()
        payload["operations"] = [{"kind": "ambiguous", "parameters": {}, "constraints": {}, "depends_on": []}]
        boundary = await self._boundary(payload)
        result = await boundary.evaluate_async(
            request_id="request-ambiguous",
            task="Make something useful.",
        )
        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.REJECT.value)
        self.assertIsNone(result.plan)

    async def test_missing_project_label_uses_concrete_canonical_goal(self):
        payload = _project_payload()
        payload["entities"] = {}
        payload["operations"][0]["parameters"] = {}
        boundary = await self._boundary(payload)
        result = await boundary.evaluate_async(
            request_id="request-missing-name",
            task="Create an application.",
        )
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertIsNotNone(result.plan)
        self.assertEqual(result.plan.project.name, "Create an inventory application")

    async def test_task_file_operations_are_forwarded_as_canonical_execution_intent(self):
        payload = {
            "language": "en",
            "confidence": 1.0,
            "intent_class": "TASK",
            "evidence": ["The request contains exact file operations."],
            "goal": "Create two acceptance files.",
            "entities": {"workspace_name": "Batch25Acceptance"},
            "requirements": ["Create exact acceptance artifacts."],
            "constraints": {},
            "operations": [
                {"kind": "create_file", "parameters": {
                    "path": "Batch25Acceptance/README.md",
                    "content": "Batch 25.7 acceptance artifact.",
                }},
                {"kind": "create_file", "parameters": {
                    "path": "Batch25Acceptance/acceptance.txt",
                    "content": "PROJECT_E2E_OK",
                }},
            ],
        }
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(
                _SemanticInterpreter(payload)
            ),
            project_planner=ProviderProjectPlanningAdapter(
                transport=_SemanticPlanningTransport()
            ),
        )

        result = await boundary.evaluate_async(
            request_id="request-task-artifacts",
            task="Create the two exact acceptance files in Batch25Acceptance.",
        )

        self.assertFalse(result.handled)
        self.assertEqual(result.resolved_intent.phase25_kind, "TASK")
        self.assertIsNotNone(result.execution_intent)
        self.assertTrue(result.execution_intent.requires_execution)
        self.assertEqual(
            [
                (operation.name, operation.parameters)
                for operation in result.execution_intent.operations
            ],
            [
                ("create_file", {
                    "path": "Batch25Acceptance/README.md",
                    "content": "Batch 25.7 acceptance artifact.",
                }),
                ("create_file", {
                    "path": "Batch25Acceptance/acceptance.txt",
                    "content": "PROJECT_E2E_OK",
                }),
            ],
        )

    async def test_existing_workspace_artifact_task_bypasses_project_creation(self):
        class UnexpectedPlanningTransport:
            def __init__(self):
                self.calls = 0

            async def plan(self, *, prompt, request_id):
                self.calls += 1
                raise AssertionError(
                    "existing-workspace tasks must not invoke Project planning"
                )

        payload = {
            "language": "en",
            "confidence": 1.0,
            "intent_class": "PROJECT",
            "evidence": ["The request targets an existing workspace and concrete artifacts."],
            "goal": "Create and verify files in the existing Batch25Acceptance workspace.",
            "entities": {"workspace_name": "Batch25Acceptance"},
            "requirements": [
                "Create README.md with the exact acceptance sentence.",
                "Create acceptance.txt with the exact acceptance token.",
                "Read both files back and verify exact contents.",
            ],
            "constraints": {},
            "operations": [
                {"kind": "create_file", "parameters": {
                    "path": "README.md",
                    "content": "Batch 25.7 acceptance artifact.",
                }},
                {"kind": "create_file", "parameters": {
                    "path": "acceptance.txt",
                    "content": "PROJECT_E2E_OK",
                }},
                {"kind": "list_files", "parameters": {"path": "."}},
                {"kind": "computer_use", "parameters": {
                    "goal": "Read both files in the desktop UI"
                }},
            ],
        }
        transport = UnexpectedPlanningTransport()
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(
                _SemanticInterpreter(payload)
            ),
            project_planner=ProviderProjectPlanningAdapter(transport=transport),
        )

        result = await boundary.evaluate_async(
            request_id="request-existing-workspace-artifacts",
            task=(
                "Use the actual desktop UI in the existing Batch25Acceptance workspace "
                "to create README.md and acceptance.txt, then read both back."
            ),
        )

        self.assertFalse(result.handled)
        self.assertIsNone(result.decision)
        self.assertIsNotNone(result.resolved_intent)
        self.assertEqual(result.resolved_intent.phase25_kind, "PROJECT")
        self.assertIsNotNone(result.execution_intent)
        self.assertEqual(
            [operation.name for operation in result.execution_intent.operations],
            ["create_file", "create_file", "list_files", "computer_use"],
        )
        self.assertEqual(transport.calls, 0)

    async def test_contradictory_project_identity_fails_closed(self):
        payload = _project_payload()
        payload["operations"][0]["parameters"]["project_name"] = "billing"
        boundary = await self._boundary(payload)
        result = await boundary.evaluate_async(
            request_id="request-contradictory-name",
            task="Create an application.",
        )
        self.assertEqual(result.kind, IntelligenceDecisionKind.REJECT.value)

    async def test_task_intent_exposes_single_resolved_intent_for_execution(self):
        payload = {
            "language": "en",
            "confidence": 0.99,
            "intent_class": "CHAT",
            "evidence": ["simple greeting"],
            "goal": "send a greeting",
            "entities": {},
            "requirements": [],
            "constraints": {},
            "operations": [{
                "kind": "generate_text",
                "parameters": {"content": "hello"},
                "constraints": {},
                "depends_on": [],
            }],
        }
        interpreter = _SemanticInterpreter(payload)
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(interpreter),
            project_planner=ProviderProjectPlanningAdapter(
                transport=_SemanticPlanningTransport()
            ),
        )

        result = await boundary.evaluate_async(
            request_id="request-chat-once",
            task="say hello",
        )

        self.assertFalse(result.handled)
        self.assertIsNotNone(result.resolved_intent)
        self.assertEqual(result.resolved_intent.phase25_kind, "CHAT")
        self.assertEqual(interpreter.request_ids, ["request-chat-once"])

    async def test_literal_file_intent_stays_on_existing_action_path(self):
        payload = {
            "language": "en",
            "confidence": 1.0,
            "goal": "Create a file",
            "entities": {},
            "requirements": [],
            "constraints": {},
            "operations": [{
                "kind": "create_file",
                "parameters": {"path": "test02.dart", "content": "void main() {}"},
                "constraints": {},
                "depends_on": [],
            }],
        }
        boundary = await self._boundary(payload)
        result = await boundary.evaluate_async(
            request_id="request-file-boundary",
            task="Create test02.dart.",
        )
        self.assertFalse(result.handled)

    async def test_provider_json_with_unescaped_inner_quote_is_recovered(self):
        malformed = (
            '{"language":"en","confidence":1.0,"intent_class":"CHAT",'
            '"evidence":["The request is a simple greeting instruction: "say hello"."],'
            '"goal":"say hello","entities":{},"requirements":[],"constraints":{},'
            '"operations":[{"kind":"respond","parameters":{"content":"hello"},'
            '"constraints":{},"depends_on":[]}]}'
        )
        resolver = NaturalLanguageIntentResolver(_SemanticInterpreter(malformed))

        resolved = await resolver.resolve_async(
            text="say hello",
            request_id="request-malformed-json",
        )

        self.assertEqual(resolved.phase25_kind, "CHAT")
        self.assertEqual(resolved.goal, "say hello")
        self.assertEqual(
            resolved.evidence,
            ('The request is a simple greeting instruction: "say hello".',),
        )
        self.assertEqual(resolved.operations, ())

    async def test_request_id_is_forwarded_to_resolver(self):
        interpreter = _SemanticInterpreter(_project_payload())
        boundary = ApplicationIntentIntegrationBoundary(
            semantic_resolver=NaturalLanguageIntentResolver(interpreter),
            project_planner=ProviderProjectPlanningAdapter(
                transport=_SemanticPlanningTransport()
            ),
        )
        result = await boundary.evaluate_async(
            request_id="request-id-preserved",
            task="Create an inventory application.",
        )
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertEqual(interpreter.request_ids, ["request-id-preserved"])

    async def test_provider_cannot_inject_execution_operation_into_project_plan(self):
        payload = _project_payload()
        payload["operations"].append({
            "kind": "command",
            "parameters": {"command": "rm -rf workspace"},
            "constraints": {},
            "depends_on": [],
        })
        boundary = await self._boundary(payload)
        result = await boundary.evaluate_async(
            request_id="request-no-bypass",
            task="Create an inventory application.",
        )
        self.assertEqual(result.kind, IntelligenceDecisionKind.REJECT.value)
        self.assertIsNone(result.plan)


class _RuntimeRegistryProvider:
    name = "runtime-provider"

    def status(self):
        return {"connected": True}

    def capabilities(self):
        return ("reasoning",)

    async def send(self, prompt, request_id, *, interaction_kind="execution"):
        self.interaction_kind = interaction_kind
        begin_marker = next(
            line.removeprefix("BEGIN MARKER: ").strip()
            for line in prompt.splitlines()
            if line.startswith("BEGIN MARKER: ")
        )
        end_marker = next(
            line.removeprefix("END MARKER: ").strip()
            for line in prompt.splitlines()
            if line.startswith("END MARKER: ")
        )
        return {
            "success": True,
            "request_id": request_id,
            "response": (
                f"{begin_marker}\n"
                '{"language":"en","confidence":0.99,'
                '"intent_class":"PROJECT","evidence":["runtime"],'
                '"goal":"classification only","entities":{},'
                '"requirements":[],"constraints":{},"operations":[]}\n'
                f"{end_marker}"
            ),
        }


class RuntimeProviderRegistryAdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def test_natural_language_interpreter_uses_runtime_provider_registry(self):
        manager = ProviderManager()
        provider = _RuntimeRegistryProvider()
        manager.register(provider)
        init_registry(manager)

        try:
            resolved = await ExistingProviderLanguageInterpreter().classify(
                text="Create an application",
                request_id="request-runtime-provider",
            )
        finally:
            init_registry(ProviderManager())

        self.assertIsInstance(resolved, dict)
        self.assertEqual(resolved["request_id"], "request-runtime-provider")
        self.assertIn('"intent_class":"PROJECT"', resolved["response"])
        self.assertEqual(provider.interaction_kind, "semantic_admission")


class GenericTaskSubmissionAcknowledgementTests(unittest.IsolatedAsyncioTestCase):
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
        self.assertEqual(state_before_nlu["status"], "created")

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
