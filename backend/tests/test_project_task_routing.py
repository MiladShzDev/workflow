from __future__ import annotations

import unittest

from agent.domain.models import Project, Task
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_task_routing import (
    ProjectTaskCapabilityRoutingBoundary,
    ProjectTaskRoutingRequirements,
)
from agent.domain.task_graph import TaskGraph
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements


class ProjectTaskRoutingTests(unittest.TestCase):
    def _model(self) -> ProjectExecutionModel:
        project = Project(
            id="project-21-7",
            name="Routing Project",
            workspace_id="workspace-21-7",
        )
        task_a = Task(
            id="task-a",
            mission_id="mission-21-7",
            project_id=project.id,
            title="Implement",
            description="Implement feature",
            acceptance_criteria=("feature works",),
        )
        task_b = Task(
            id="task-b",
            mission_id="mission-21-7",
            project_id=project.id,
            title="Verify",
            description="Verify feature",
            acceptance_criteria=("verification passes",),
            depends_on=("task-a",),
        )
        graph = TaskGraph.from_tasks(
            graph_id="graph-21-7",
            mission_id="mission-21-7",
            project_id=project.id,
            tasks=(task_a, task_b),
            max_parallelism=2,
        )
        return ProjectExecutionModel(
            plan_id="plan-21-7",
            project_id=project.id,
            task_graph=graph,
            phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a", "task-b")),),
        )

    def _binding(self, model):
        return ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id="workspace-21-7",
            operation_kinds={
                "task-a": ProjectExecutableOperationKind.ACTION_EXECUTION,
                "task-b": ProjectExecutableOperationKind.TEST_VERIFICATION,
            },
        )

    def _routing_requirements(self, model):
        return ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id="workspace-21-7",
            requirements={
                "task-a": TaskRoutingRequirements(
                    task_id="task-a",
                    required_capabilities=("coding",),
                    modality="text",
                ),
                "task-b": TaskRoutingRequirements(
                    task_id="task-b",
                    required_capabilities=("coding",),
                    modality="text",
                ),
            },
        )

    def _provider_state(self):
        registry = ProviderRegistry()
        registry.add(
            ProviderDefinition(
                id="provider-coding",
                display_name="Coding Provider",
                provider_type=ProviderType.WEB,
                enabled=True,
            )
        )
        registry.add(
            ProviderDefinition(
                id="provider-other",
                display_name="Other Provider",
                provider_type=ProviderType.WEB,
                enabled=True,
            )
        )
        profiles = {
            "provider-coding": CapabilityProfile(
                provider_id="provider-coding",
                capabilities=("coding",),
                specialization_confidence={"coding": 0.9},
                modalities=("text",),
                reliability=0.9,
                latency_p50_ms=100.0,
            ),
            "provider-other": CapabilityProfile(
                provider_id="provider-other",
                capabilities=("coding",),
                specialization_confidence={"coding": 0.4},
                modalities=("text",),
                reliability=0.8,
                latency_p50_ms=100.0,
            ),
        }
        return registry, profiles, ProviderHealthTracker(), ProviderQuotaTracker()

    def test_routes_task_by_capability_and_modality(self):
        model = self._model()
        binding = self._binding(model)
        requirements = self._routing_requirements(model)
        registry, profiles, health, quota = self._provider_state()

        result = ProjectTaskCapabilityRoutingBoundary().route_task(
            model=model,
            operation_binding=binding,
            routing_requirements=requirements,
            task=model.task_graph.get_task("task-a"),
            registry=registry,
            profiles=profiles,
            health=health,
            quota=quota,
            request_id="request-21-7",
        )

        self.assertTrue(result.routable)
        self.assertEqual(result.selected_provider_id, "provider-coding")
        self.assertEqual(
            result.operation_kind,
            ProjectExecutableOperationKind.ACTION_EXECUTION.value,
        )

    def test_routing_is_fail_closed_when_no_provider_matches_modality(self):
        model = self._model()
        binding = self._binding(model)
        requirements = ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id="workspace-21-7",
            requirements={
                "task-a": TaskRoutingRequirements(
                    task_id="task-a",
                    required_capabilities=("coding",),
                    modality="image",
                ),
                "task-b": TaskRoutingRequirements(
                    task_id="task-b",
                    required_capabilities=("coding",),
                    modality="image",
                ),
            },
        )
        registry, profiles, health, quota = self._provider_state()

        result = ProjectTaskCapabilityRoutingBoundary().route_task(
            model=model,
            operation_binding=binding,
            routing_requirements=requirements,
            task=model.task_graph.get_task("task-a"),
            registry=registry,
            profiles=profiles,
            health=health,
            quota=quota,
            request_id="request-21-7",
        )

        self.assertFalse(result.routable)
        self.assertEqual(result.outcome.routing_decision.blocked_reason, "no_eligible_provider")

    def test_requirements_must_cover_exact_task_graph(self):
        model = self._model()
        with self.assertRaises(ValueError):
            ProjectTaskRoutingRequirements.from_model(
                model=model,
                workspace_id="workspace-21-7",
                requirements={
                    "task-a": TaskRoutingRequirements(
                        task_id="task-a",
                        required_capabilities=("coding",),
                    ),
                },
            )

    def test_operation_binding_must_match_project_model(self):
        model = self._model()
        binding = self._binding(model)
        requirements = self._routing_requirements(model)
        other_model = ProjectExecutionModel(
            plan_id="other-plan",
            project_id=model.project_id,
            task_graph=model.task_graph,
            phases=model.phases,
            batches=model.batches,
        )
        registry, profiles, health, quota = self._provider_state()
        with self.assertRaises(ValueError):
            ProjectTaskCapabilityRoutingBoundary().route_task(
                model=other_model,
                operation_binding=binding,
                routing_requirements=requirements,
                task=model.task_graph.get_task("task-a"),
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                request_id="request-21-7",
            )
