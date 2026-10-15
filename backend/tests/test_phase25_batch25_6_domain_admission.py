from __future__ import annotations

import json
import unittest

from agent.domain.intelligence import IntelligenceDecisionKind
from agent.domain.provider_project_planning import ProviderProjectPlanningAdapter
from agent.runtime.application_intent_integration import ApplicationIntentIntegrationBoundary
from agent.semantic.nlu import NaturalLanguageIntentResolver


class _Interpreter:
    def __init__(self, payload):
        self.payload = payload

    async def interpret(self, *, text, request_id):
        return self.payload


class _PlanningTransport:
    async def plan(self, *, prompt, request_id):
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
            "phases": [{"id": "phase-1", "order": 1, "batch_ids": ["batch-1"]}],
            "batches": [{"id": "batch-1", "phase_id": "phase-1", "order": 1, "task_ids": ["task-1"]}],
            "tasks": [{
                "id": "task-1",
                "title": payload["project_name"],
                "description": payload["mission_objective"],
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
            "verification_intent": ["Verify the generic project."],
            "documentation_intent": [{
                "relative_path": "README.md",
                "purpose": "Project usage guide",
                "phase_id": "phase-1",
                "batch_id": "batch-1",
                "task_id": "task-1",
                "content_responsibility": "Document project setup and usage",
                "verification_expectation": "Verify README.md exists",
            }],
            "output_contracts": [{
                "task_id": "task-1",
                "relative_path": "README.md",
                "mode": "create_file",
                "section": None,
                "symbol": None,
            }],
        }


def _project_payload(project_name: str, goal: str):
    return {
        "language": "en",
        "confidence": 0.99,
        "intent_class": "PROJECT",
        "evidence": ["provider semantic PROJECT classification"],
        "goal": goal,
        "entities": {"project_name": project_name},
        "requirements": ["The project satisfies its acceptance criteria."],
        "constraints": {},
        "operations": [{
            "kind": "create_project",
            "parameters": {"project_name": project_name},
            "constraints": {},
            "depends_on": [],
        }],
    }


class Batch256DomainAdmissionTests(unittest.IsolatedAsyncioTestCase):
    def _boundary(self, payload):
        class ExplodingRecognizer:
            def recognize(self, text):
                raise AssertionError("domain-specific recognizer must not be consulted")

        return ApplicationIntentIntegrationBoundary(
            project_workflow=ExplodingRecognizer(),
            semantic_resolver=NaturalLanguageIntentResolver(_Interpreter(payload)),
            project_planner=ProviderProjectPlanningAdapter(
                transport=_PlanningTransport()
            ),
        )

    async def test_unrelated_domain_project_is_admitted_without_domain_recognizer(self):
        boundary = self._boundary(
            _project_payload(
                "inventory",
                "Create an inventory application for tracking stock.",
            )
        )
        result = await boundary.evaluate_async(
            request_id="batch25-6-inventory",
            task="Create an inventory application for tracking stock.",
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertEqual(result.plan.project.name, "inventory")

    async def test_flutter_counter_content_uses_generic_provider_path(self):
        boundary = self._boundary(
            _project_payload(
                "counter",
                "Create a Flutter counter application and run it in Android Studio.",
            )
        )
        result = await boundary.evaluate_async(
            request_id="batch25-6-counter",
            task="Create a Flutter counter application and run it in Android Studio.",
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.kind, IntelligenceDecisionKind.PROPOSE.value)
        self.assertEqual(result.plan.project.name, "counter")

    async def test_legacy_explicit_project_prefix_remains_compatible(self):
        boundary = self._boundary(
            _project_payload(
                "inventory",
                "Build an inventory application.",
            )
        )
        result = boundary.evaluate(
            request_id="batch25-6-explicit",
            task="project: Build an inventory acceptance: items can be created",
        )

        self.assertTrue(result.handled)
        self.assertIsNotNone(result.decision)
        self.assertIsNone(result.provider_plan)

    async def test_sync_generic_path_is_not_a_second_domain_admission_authority(self):
        boundary = self._boundary(
            _project_payload(
                "inventory",
                "Create an inventory application.",
            )
        )
        result = boundary.evaluate(
            request_id="batch25-6-sync-generic",
            task="Create an inventory application.",
        )
        self.assertFalse(result.handled)


if __name__ == "__main__":
    unittest.main()
