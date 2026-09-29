from __future__ import annotations

import unittest

from agent.domain.generic_intent import (
    GenericIntentKind,
    GenericIntentResolution,
    GenericIntentRequest,
)
from agent.domain.generic_project_plan import (
    GenericPlannedTask,
    GenericProjectPlanProposal,
    GenericProjectPlanValidator,
    ProviderBackedGenericProjectPlanner,
)


class _Interpreter:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    async def interpret(self, *, request_id: str, text: str):
        self.calls.append((request_id, text))
        return self.payload


def _intent() -> GenericIntentResolution:
    return GenericIntentResolution(
        request_id="request-1",
        intent_kind=GenericIntentKind.PROJECT,
        confidence=0.95,
        evidence=("build a product",),
        classifier_id="test",
        normalized_objective="Build a product",
        project_candidate="Demo Product",
    )


def _payload():
    return {
        "project_name": "Demo Product",
        "mission_title": "Build demo product",
        "mission_objective": "Build a verifiable generic product",
        "mission_acceptance_criteria": ["product works"],
        "architecture_intent": ["modular architecture"],
        "phases": ["phase-1"],
        "batches": ["batch-1"],
        "tasks": [
            {
                "id": "task-1",
                "title": "Implement",
                "description": "Implement the product",
                "acceptance_criteria": ["implemented"],
                "depends_on": [],
                "capabilities": ["coding"],
                "modality": "text",
                "phase_id": "phase-1",
                "batch_id": "batch-1",
            },
            {
                "id": "task-2",
                "title": "Verify",
                "description": "Verify the product",
                "acceptance_criteria": ["verified"],
                "depends_on": ["task-1"],
                "capabilities": ["testing"],
                "modality": "text",
                "phase_id": "phase-1",
                "batch_id": "batch-1",
            },
        ],
        "execution_constraints": ["bounded"],
        "verification_intent": ["tests pass"],
    }


class GenericProjectPlanningTests(unittest.IsolatedAsyncioTestCase):
    async def test_valid_provider_plan_is_normalized_and_validated(self):
        interpreter = _Interpreter(_payload())
        result = await ProviderBackedGenericProjectPlanner(interpreter).plan(
            intent=_intent(),
            source_text="Build a product",
        )
        self.assertEqual(result.request_id, "request-1")
        self.assertEqual(result.proposal.tasks[1].depends_on, ("task-1",))
        self.assertEqual(interpreter.calls, [("request-1", "Build a product")])

    async def test_non_project_intent_is_rejected(self):
        intent = GenericIntentResolution(
            request_id="request-1",
            intent_kind=GenericIntentKind.TASK,
            confidence=0.95,
            evidence=("do a task",),
            classifier_id="test",
            normalized_objective="Do a task",
        )
        with self.assertRaises(ValueError):
            await ProviderBackedGenericProjectPlanner(_Interpreter(_payload())).plan(
                intent=intent,
                source_text="Do a task",
            )

    async def test_unknown_dependency_fails_closed(self):
        payload = _payload()
        payload["tasks"][1]["depends_on"] = ["missing"]
        with self.assertRaises(ValueError):
            await ProviderBackedGenericProjectPlanner(_Interpreter(payload)).plan(
                intent=_intent(),
                source_text="Build a product",
            )

    async def test_dependency_cycle_fails_closed(self):
        payload = _payload()
        payload["tasks"][0]["depends_on"] = ["task-2"]
        with self.assertRaises(ValueError):
            await ProviderBackedGenericProjectPlanner(_Interpreter(payload)).plan(
                intent=_intent(),
                source_text="Build a product",
            )

    async def test_malformed_provider_task_fails_closed(self):
        payload = _payload()
        payload["tasks"][0] = {"id": "task-1"}
        with self.assertRaises(ValueError):
            await ProviderBackedGenericProjectPlanner(_Interpreter(payload)).plan(
                intent=_intent(),
                source_text="Build a product",
            )

    async def test_project_identity_conflict_fails_closed(self):
        payload = _payload()
        payload["project_name"] = "Other Product"
        with self.assertRaises(ValueError):
            await ProviderBackedGenericProjectPlanner(_Interpreter(payload)).plan(
                intent=_intent(),
                source_text="Build a product",
            )

    async def test_planning_has_no_execution_or_workspace_authority(self):
        planner = ProviderBackedGenericProjectPlanner(_Interpreter(_payload()))
        self.assertFalse(hasattr(planner, "workspace"))
        self.assertFalse(hasattr(planner, "executor"))

    async def test_low_confidence_project_is_rejected_at_intent_admission(self):
        with self.assertRaises(ValueError):
            GenericIntentResolution(
                request_id="request-1",
                intent_kind=GenericIntentKind.PROJECT,
                confidence=0.69,
                evidence=("weak",),
                classifier_id="test",
                normalized_objective="weak",
                project_candidate="Demo Product",
            )


if __name__ == "__main__":
    unittest.main()
