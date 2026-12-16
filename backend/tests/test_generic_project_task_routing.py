from __future__ import annotations

import unittest
from datetime import datetime, timezone

from agent.domain.generic_project_task_routing import GenericProjectTaskRoutingBoundary
from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.task_output_contract import (
    TaskOutputContract,
    TaskOutputContractBinding,
    TaskOutputMode,
)
from agent.domain.provider_project_planning import ValidatedProviderProjectPlan
from agent.providers.health import ProviderFailureKind, ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRoutingRequirements


class GenericProjectTaskRoutingBoundaryTests(unittest.TestCase):
    NOW = datetime(2026, 9, 29, 12, 0, tzinfo=timezone.utc)

    def _validated_plan(self) -> ValidatedProviderProjectPlan:
        mission = Mission(
            id="mission-25-4",
            project_id="project-25-4",
            title="Generic routing",
            objective="Route a generic Project Task",
            acceptance_criteria=("routing is valid",),
        )
        project = Project(
            id="project-25-4",
            name="Generic Routing Project",
            workspace_id="workspace-25-4",
        )
        task_a = Task(
            id="task-25-4-a",
            mission_id=mission.id,
            project_id=project.id,
            title="Implement",
            description="Implement the requested work",
            acceptance_criteria=("implementation is complete",),
        )
        task_b = Task(
            id="task-25-4-b",
            mission_id=mission.id,
            project_id=project.id,
            title="Verify",
            description="Verify the requested work",
            acceptance_criteria=("verification passes",),
            depends_on=(task_a.id,),
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-25-4",
            mission=mission,
            project=project,
            tasks=(task_a, task_b),
            max_parallelism=1,
        )
        model = ProjectExecutionModel(
            plan_id=plan.plan_id,
            project_id=project.id,
            task_graph=plan.task_graph,
            phases=(ProjectPhase("phase-25-4", 1, ("batch-25-4",)),),
            batches=(
                ProjectBatch(
                    "batch-25-4",
                    "phase-25-4",
                    1,
                    (task_a.id, task_b.id),
                ),
            ),
        )
        routing = ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=project.workspace_id,
            requirements={
                task_a.id: TaskRoutingRequirements(
                    task_id=task_a.id,
                    required_capabilities=("coding",),
                    modality="text",
                ),
                task_b.id: TaskRoutingRequirements(
                    task_id=task_b.id,
                    required_capabilities=("coding",),
                    modality="text",
                ),
            },
        )
        return ValidatedProviderProjectPlan(
            plan=plan,
            execution_model=model,
            routing_requirements=routing,
            project_intent="Route a generic implementation task",
            mission_objective=mission.objective,
            architecture_intent=("Use the existing routing authority.",),
            execution_constraints=("bounded",),
            verification_intent=("verify routing evidence",),
            architecture_plan=None,
            documentation_intent=(),
            schema_version="1",
            output_contracts=TaskOutputContractBinding(
                contracts=(
                    TaskOutputContract(
                        task_id=task_a.id,
                        relative_path="README.md",
                        mode=TaskOutputMode.CREATE_FILE,
                        format_id="markdown",
                    ),
                )
            ),
        )

    def _binding(self, validated: ValidatedProviderProjectPlan):
        return ProjectExecutableOperationBinding.from_model(
            model=validated.execution_model,
            workspace_id=validated.plan.project.workspace_id,
            operation_kinds={
                "task-25-4-a": ProjectExecutableOperationKind.ACTION_EXECUTION,
                "task-25-4-b": ProjectExecutableOperationKind.TEST_VERIFICATION,
            },
        )

    def _provider_state(self):
        registry = ProviderRegistry()
        for provider_id in ("provider-a", "provider-b", "provider-image", "provider-research"):
            registry.add(
                ProviderDefinition(
                    id=provider_id,
                    display_name=provider_id,
                    provider_type=ProviderType.API,
                    enabled=True,
                )
            )
        profiles = {
            "provider-a": CapabilityProfile(
                provider_id="provider-a",
                capabilities=("coding",),
                specialization_confidence={"coding": 0.95},
                modalities=("text",),
                context_capacity=10_000,
                reliability=0.95,
                latency_p50_ms=100.0,
            ),
            "provider-b": CapabilityProfile(
                provider_id="provider-b",
                capabilities=("coding",),
                specialization_confidence={"coding": 0.85},
                modalities=("text",),
                context_capacity=10_000,
                reliability=0.90,
                latency_p50_ms=120.0,
            ),
            "provider-research": CapabilityProfile(
                provider_id="provider-research",
                capabilities=("research",),
                specialization_confidence={"research": 0.99},
                modalities=("text",),
                context_capacity=10_000,
                reliability=0.99,
                latency_p50_ms=50.0,
            ),
            "provider-image": CapabilityProfile(
                provider_id="provider-image",
                capabilities=("coding",),
                specialization_confidence={"coding": 0.99},
                modalities=("image",),
                context_capacity=10_000,
                reliability=0.99,
                latency_p50_ms=50.0,
            ),
        }
        return (
            registry,
            profiles,
            ProviderHealthTracker(),
            ProviderQuotaTracker(),
        )

    def test_generic_validated_plan_routes_by_capability_and_modality(self):
        validated = self._validated_plan()
        binding = self._binding(validated)
        registry, profiles, health, quota = self._provider_state()

        result = GenericProjectTaskRoutingBoundary().route_task(
            validated_plan=validated,
            operation_binding=binding,
            task=validated.execution_model.task_graph.get_task("task-25-4-a"),
            registry=registry,
            profiles=profiles,
            health=health,
            quota=quota,
            request_id="request-25-4",
            now=self.NOW,
        )

        self.assertTrue(result.routable)
        self.assertEqual(result.selected_provider_id, "provider-a")
        self.assertNotEqual(result.selected_provider_id, "provider-image")
        self.assertNotEqual(result.selected_provider_id, "provider-research")

    def test_rate_limited_primary_fails_over_to_compatible_provider(self):
        validated = self._validated_plan()
        binding = self._binding(validated)
        registry, profiles, health, quota = self._provider_state()
        health.record_failure(
            "provider-a",
            ProviderFailureKind.RATE_LIMIT,
            now=self.NOW,
            cooldown_seconds=300,
        )

        result = GenericProjectTaskRoutingBoundary().route_task(
            validated_plan=validated,
            operation_binding=binding,
            task=validated.execution_model.task_graph.get_task("task-25-4-a"),
            registry=registry,
            profiles=profiles,
            health=health,
            quota=quota,
            request_id="request-25-4-failover",
            now=self.NOW,
        )

        self.assertTrue(result.routable)
        self.assertEqual(result.selected_provider_id, "provider-b")
        self.assertNotIn("provider-a", result.outcome.routing_decision.candidates)


    def test_unavailable_provider_is_excluded_from_routing(self):
        validated = self._validated_plan()
        binding = self._binding(validated)
        registry, profiles, health, quota = self._provider_state()
        health.mark_unavailable("provider-a", now=self.NOW)

        result = GenericProjectTaskRoutingBoundary().route_task(
            validated_plan=validated,
            operation_binding=binding,
            task=validated.execution_model.task_graph.get_task("task-25-4-a"),
            registry=registry,
            profiles=profiles,
            health=health,
            quota=quota,
            request_id="request-25-4-unavailable",
            now=self.NOW,
        )

        self.assertTrue(result.routable)
        self.assertEqual(result.selected_provider_id, "provider-b")
        self.assertNotIn(
            "provider-a",
            tuple(candidate.provider_id for candidate in result.outcome.routing_decision.candidates),
        )

    def test_quota_exhaustion_and_modality_mismatch_are_excluded(self):
        validated = self._validated_plan()
        binding = self._binding(validated)
        registry, profiles, health, quota = self._provider_state()
        quota.update(
            "provider-a",
            remaining=0,
            limit=10,
            reset_at=self.NOW.replace(hour=13),
            now=self.NOW,
        )

        result = GenericProjectTaskRoutingBoundary().route_task(
            validated_plan=validated,
            operation_binding=binding,
            task=validated.execution_model.task_graph.get_task("task-25-4-a"),
            registry=registry,
            profiles=profiles,
            health=health,
            quota=quota,
            request_id="request-25-4-quota",
            now=self.NOW,
        )

        self.assertTrue(result.routable)
        self.assertEqual(result.selected_provider_id, "provider-b")
        self.assertNotIn("provider-image", result.outcome.routing_decision.candidates)

    def test_deterministic_assignment_and_audit_evidence(self):
        validated = self._validated_plan()
        binding = self._binding(validated)
        task = validated.execution_model.task_graph.get_task("task-25-4-a")

        first_state = self._provider_state()
        second_state = self._provider_state()

        first = GenericProjectTaskRoutingBoundary().route_task(
            validated_plan=validated,
            operation_binding=binding,
            task=task,
            registry=first_state[0],
            profiles=first_state[1],
            health=first_state[2],
            quota=first_state[3],
            request_id="request-25-4-deterministic",
            now=self.NOW,
        )
        second = GenericProjectTaskRoutingBoundary().route_task(
            validated_plan=validated,
            operation_binding=binding,
            task=task,
            registry=second_state[0],
            profiles=second_state[1],
            health=second_state[2],
            quota=second_state[3],
            request_id="request-25-4-deterministic",
            now=self.NOW,
        )

        self.assertEqual(first.selected_provider_id, second.selected_provider_id)
        self.assertEqual(
            first.outcome.routing_decision,
            second.outcome.routing_decision,
        )
        self.assertEqual(first.outcome.request_id, "request-25-4-deterministic")
        self.assertEqual(first.outcome.task_id, task.id)
        self.assertEqual(first.outcome.session.request_id, "request-25-4-deterministic")
        self.assertEqual(first.outcome.session.task_id, task.id)
        self.assertEqual(first.outcome.session.state.value, "created")
        self.assertEqual(
            first.outcome.session_manager.routing_evidence.candidate_provider_ids,
            tuple(
                candidate.provider_id
                for candidate in first.outcome.routing_decision.candidates
            ),
        )

    def test_identity_mismatch_fails_closed_without_routing(self):
        validated = self._validated_plan()
        binding = self._binding(validated)
        registry, profiles, health, quota = self._provider_state()
        other_task = Task(
            id="other-task",
            mission_id="mission-25-4",
            project_id="project-25-4",
            title="Other",
            description="Other",
            acceptance_criteria=("other",),
        )

        with self.assertRaises(ValueError):
            GenericProjectTaskRoutingBoundary().route_task(
                validated_plan=validated,
                operation_binding=binding,
                task=other_task,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                request_id="request-25-4-identity",
                now=self.NOW,
            )


if __name__ == "__main__":
    unittest.main()
