from __future__ import annotations

import unittest

from agent.domain.provider_project_planning import ProviderProjectPlanningAdapter
from agent.domain.phase25_intent_resolution import Phase25IntentResolutionBoundary
from agent.runtime.application_intent_integration import ApplicationIntentIntegrationBoundary
from agent.semantic.nlu import NaturalLanguageIntentResolver, Phase25IntentKind


class _Interpreter:
    def __init__(self, payload):
        self.payload = payload

    async def interpret(self, *, text: str, request_id: str):
        return self.payload


def _payload(kind: str, confidence: float = 0.95):
    return {
        "language": "en",
        "confidence": confidence,
        "intent_class": kind,
        "evidence": [f"provider classified the request as {kind}"],
        "goal": "Build an inventory application" if kind == "PROJECT" else "Handle the user request",
        "entities": {"project_name": "inventory"} if kind == "PROJECT" else {},
        "requirements": ["items can be created"] if kind == "PROJECT" else [],
        "constraints": {},
        "operations": (
            [{
                "kind": "create_project",
                "parameters": {"project_name": "inventory"},
                "constraints": {},
                "depends_on": [],
            }]
            if kind == "PROJECT"
            else []
        ),
    }


class Phase25IntentResolutionTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_five_classes_are_preserved(self):
        for kind in (
            Phase25IntentKind.PROJECT,
            Phase25IntentKind.TASK,
            Phase25IntentKind.CHAT,
            Phase25IntentKind.QUESTION,
            Phase25IntentKind.AMBIGUOUS,
        ):
            resolved = await NaturalLanguageIntentResolver(
                _Interpreter(_payload(kind))
            ).resolve_async("request", f"request-{kind}")
            classification = Phase25IntentResolutionBoundary.resolve(resolved)
            self.assertEqual(classification.kind, kind)

    async def test_low_confidence_fails_closed_to_ambiguous(self):
        resolved = await NaturalLanguageIntentResolver(
            _Interpreter(_payload(Phase25IntentKind.PROJECT, confidence=0.59))
        ).resolve_async("request", "request-low-confidence")
        classification = Phase25IntentResolutionBoundary.resolve(resolved)
        self.assertEqual(classification.kind, Phase25IntentKind.AMBIGUOUS)

    async def test_malformed_provider_classification_is_rejected(self):
        payload = _payload(Phase25IntentKind.PROJECT)
        payload["intent_class"] = "NOT_A_PHASE25_CLASS"
        with self.assertRaises(ValueError):
            await NaturalLanguageIntentResolver(
                _Interpreter(payload)
            ).resolve_async("request", "request-malformed")

    async def test_explicit_non_ambiguous_classification_with_empty_evidence_fails_closed(self):
        payload = _payload(Phase25IntentKind.PROJECT)
        payload["evidence"] = []
        resolved = await NaturalLanguageIntentResolver(
            _Interpreter(payload)
        ).resolve_async("request", "request-explicit-no-evidence")
        classification = Phase25IntentResolutionBoundary.resolve(resolved)
        self.assertEqual(classification.kind, Phase25IntentKind.AMBIGUOUS)

    async def test_non_ambiguous_class_requires_evidence(self):
        payload = _payload(Phase25IntentKind.TASK)
        payload["evidence"] = []
        resolved = await NaturalLanguageIntentResolver(
            _Interpreter(payload)
        ).resolve_async("request", "request-no-evidence")
        classification = Phase25IntentResolutionBoundary.resolve(resolved)
        self.assertEqual(classification.kind, Phase25IntentKind.AMBIGUOUS)

    async def test_explicit_project_prefix_remains_compatible(self):
        boundary = ApplicationIntentIntegrationBoundary()
        result = boundary.evaluate(
            request_id="request-explicit-project",
            task="project: Build a counter acceptance: project exists",
        )
        self.assertTrue(result.handled)

    async def test_generic_project_does_not_require_domain_recognizer(self):
        class ExplodingRecognizer:
            def recognize(self, text):
                raise AssertionError("domain recognizer must not be consulted")

        class _PlanningTransport:
            async def plan(self, *, prompt, request_id):
                import json
                payload = json.loads(prompt)
                return {
                    "schema_version": "1",
                    "plan_id": f"plan-{request_id}",
                    "mission_id": payload["mission_id"],
                    "project_id": payload["project_id"],
                    "workspace_id": payload["workspace_id"],
                    "project_intent": payload["project_intent"],
                    "mission_objective": payload["mission_objective"],
                    "architecture_intent": ["Generic application architecture"],
                    "architecture_plan": None,
                    "documentation_intent": [{
                        "relative_path": "README.md",
                        "purpose": "Document the inventory application.",
                        "phase_id": "phase-1",
                        "batch_id": "batch-1",
                        "task_id": "task-1",
                        "content_responsibility": "Explain the inventory application's purpose and usage.",
                        "verification_expectation": "Confirm the README matches the planned application.",
                    }],
                    "phases": [{"id": "phase-1", "order": 1, "batch_ids": ["batch-1"]}],
                    "batches": [{"id": "batch-1", "phase_id": "phase-1", "order": 1, "task_ids": ["task-1"]}],
                    "tasks": [{
                        "id": "task-1",
                        "title": "Build inventory",
                        "description": "Build the inventory application.",
                        "acceptance_criteria": payload["mission_acceptance_criteria"],
                        "depends_on": [],
                    }],
                    "routing_requirements": [{
                        "task_id": "task-1",
                        "required_capabilities": ["coding"],
                        "modality": "text",
                        "min_context_capacity": 1000,
                        "complexity": 0.5,
                        "min_reliability": 0.8,
                        "max_latency_ms": 5000,
                    }],
                    "execution_constraints": ["Planning is non-mutating."],
                    "verification_intent": ["Verify the inventory application."],
                    "output_contracts": [{
                        "task_id": "task-1",
                        "relative_path": "README.md",
                        "mode": "create_file",
                        "section": None,
                        "symbol": None,
                        "format_id": "markdown",
                        "expected_prior_sha256": None,
                    }],
                }

        boundary = ApplicationIntentIntegrationBoundary(
            project_workflow=ExplodingRecognizer(),
            semantic_resolver=NaturalLanguageIntentResolver(
                _Interpreter(_payload(Phase25IntentKind.PROJECT))
            ),
            project_planner=ProviderProjectPlanningAdapter(
                transport=_PlanningTransport()
            ),
        )
        result = await boundary.evaluate_async(
            request_id="request-domain-neutral",
            task="Build an inventory application",
        )
        self.assertTrue(result.handled)
        self.assertIsNotNone(result.plan, result.decision.reason if result.decision else None)

    async def test_chat_question_and_task_remain_on_existing_non_project_path(self):
        for kind in (
            Phase25IntentKind.TASK,
            Phase25IntentKind.CHAT,
            Phase25IntentKind.QUESTION,
        ):
            boundary = ApplicationIntentIntegrationBoundary(
                semantic_resolver=NaturalLanguageIntentResolver(
                    _Interpreter(_payload(kind))
                )
            )
            result = await boundary.evaluate_async(
                request_id=f"request-{kind.lower()}",
                task="Handle this request",
            )
            self.assertFalse(result.handled)


if __name__ == "__main__":
    unittest.main()
