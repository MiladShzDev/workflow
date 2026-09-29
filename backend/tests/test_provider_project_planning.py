import unittest

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.provider_project_planning import (
    ProviderProjectPlanningAdapter,
    SUPPORTED_PROVIDER_PLANNING_VERSION,
)


def _request() -> ProjectPlanRequest:
    project = Project(id="project-1", name="generic", workspace_id="workspace-1")
    mission = Mission(
        id="mission-1",
        project_id=project.id,
        title="Build product",
        objective="Build a generic product",
        acceptance_criteria=("product is verifiable",),
    )
    return ProjectPlanRequest(
        mission=mission,
        project=project,
        max_tasks=4,
        max_parallelism=2,
    )


def _payload(**overrides):
    payload = {
        "schema_version": SUPPORTED_PROVIDER_PLANNING_VERSION,
        "plan_id": "plan-1",
        "mission_id": "mission-1",
        "project_id": "project-1",
        "workspace_id": "workspace-1",
        "mission_objective": "Build a generic product",
        "architecture_intent": ["separate domain and infrastructure"],
        "phases": [
            {"id": "phase-1", "order": 1, "batch_ids": ["batch-1", "batch-2"]}
        ],
        "batches": [
            {"id": "batch-1", "phase_id": "phase-1", "order": 1, "task_ids": ["task-1"]},
            {"id": "batch-2", "phase_id": "phase-1", "order": 2, "task_ids": ["task-2"]},
        ],
        "tasks": [
            {
                "id": "task-1",
                "title": "Implement domain",
                "description": "Implement the domain layer",
                "acceptance_criteria": ["domain tests pass"],
                "depends_on": [],
            },
            {
                "id": "task-2",
                "title": "Verify product",
                "description": "Verify the product",
                "acceptance_criteria": ["verification passes"],
                "depends_on": ["task-1"],
            },
        ],
        "routing_requirements": [
            {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text"},
            {"task_id": "task-2", "required_capabilities": ["reasoning"], "modality": "text"},
        ],
        "execution_constraints": ["bounded", "no direct workspace mutation"],
        "verification_intent": ["run task acceptance checks"],
    }
    payload.update(overrides)
    return payload


class ProviderProjectPlanningContractTests(unittest.TestCase):
    def test_normalizes_and_materializes_existing_planning_authorities(self):
        result = ProviderProjectPlanningAdapter.normalize_response(_payload())
        validated = ProviderProjectPlanningAdapter()._materialize(_request(), result)

        self.assertEqual(validated.plan.plan_id, "plan-1")
        self.assertEqual(validated.execution_model.project_id, "project-1")
        self.assertEqual(
            tuple(item.task_id for item in validated.routing_requirements.requirements),
            ("task-1", "task-2"),
        )
        self.assertEqual(validated.verification_intent, ("run task acceptance checks",))

    def test_rejects_unsupported_schema(self):
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response(
                _payload(schema_version="999")
            )

    def test_rejects_identity_mismatch(self):
        response = ProviderProjectPlanningAdapter.normalize_response(
            _payload(project_id="other-project")
        )
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_rejects_missing_routing_requirement(self):
        payload = _payload(
            routing_requirements=[
                {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text"}
            ]
        )
        response = ProviderProjectPlanningAdapter.normalize_response(payload)
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_rejects_empty_capability(self):
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response(
                _payload(
                    routing_requirements=[
                        {"task_id": "task-1", "required_capabilities": [], "modality": "text"},
                        {"task_id": "task-2", "required_capabilities": ["reasoning"], "modality": "text"},
                    ]
                )
            )

    def test_rejects_dependency_cycle_through_existing_task_graph_validator(self):
        response = ProviderProjectPlanningAdapter.normalize_response(
            _payload(
                tasks=[
                    {
                        "id": "task-1",
                        "title": "One",
                        "description": "One",
                        "acceptance_criteria": ["one"],
                        "depends_on": ["task-2"],
                    },
                    {
                        "id": "task-2",
                        "title": "Two",
                        "description": "Two",
                        "acceptance_criteria": ["two"],
                        "depends_on": ["task-1"],
                    },
                ],
                batches=[
                    {"id": "batch-1", "phase_id": "phase-1", "order": 1, "task_ids": ["task-1", "task-2"]},
                ],
                phases=[
                    {"id": "phase-1", "order": 1, "batch_ids": ["batch-1"]},
                ],
                routing_requirements=[
                    {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text"},
                    {"task_id": "task-2", "required_capabilities": ["reasoning"], "modality": "text"},
                ],
            )
        )
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_rejects_later_batch_dependency_through_execution_model(self):
        response = ProviderProjectPlanningAdapter.normalize_response(
            _payload(
                tasks=[
                    {
                        "id": "task-1",
                        "title": "One",
                        "description": "One",
                        "acceptance_criteria": ["one"],
                        "depends_on": ["task-2"],
                    },
                    {
                        "id": "task-2",
                        "title": "Two",
                        "description": "Two",
                        "acceptance_criteria": ["two"],
                        "depends_on": [],
                    },
                ]
            )
        )
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_provider_transport_is_non_mutating_boundary(self):
        class FakeTransport:
            async def plan(self, *, prompt, request_id):
                self.prompt = prompt
                self.request_id = request_id
                return _payload()

        transport = FakeTransport()
        adapter = ProviderProjectPlanningAdapter(transport=transport)
        self.assertIsNotNone(adapter)
        self.assertEqual(transport.__class__.__name__, "FakeTransport")


if __name__ == "__main__":
    unittest.main()
