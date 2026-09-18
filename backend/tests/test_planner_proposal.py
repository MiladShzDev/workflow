from __future__ import annotations

import unittest

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_specification import MissionPlanSpecification
from agent.domain.planner_proposal import (
    SemanticPlannerProposal,
    SemanticPlannerProposalValidator,
)


class SemanticPlannerProposalValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.mission = Mission(
            id="mission-1",
            project_id="project-1",
            title="Build product",
            objective="Build the requested product",
            acceptance_criteria=("Product works",),
        )
        self.project = Project(
            id="project-1",
            name="Product",
            workspace_id="workspace-1",
        )
        self.request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            architecture_rules=("secure", "tested"),
            max_tasks=3,
        )
        self.tasks = (
            PlannedTaskSpec(
                id="task-1",
                title="Implement core",
                description="Implement the core behavior",
                acceptance_criteria=("Core works",),
            ),
            PlannedTaskSpec(
                id="task-2",
                title="Test core",
                description="Test the core behavior",
                acceptance_criteria=("Tests pass",),
                depends_on=("task-1",),
            ),
        )

    def test_valid_proposal_is_converted_to_specification_without_rewriting(self) -> None:
        proposal = SemanticPlannerProposal(
            mission_id="mission-1",
            project_id="project-1",
            tasks=self.tasks,
            architecture_rules=("secure", "tested"),
        )

        specification = SemanticPlannerProposalValidator.validate(
            request=self.request,
            proposal=proposal,
        )

        self.assertIsInstance(specification, MissionPlanSpecification)
        self.assertEqual(specification.tasks, self.tasks)
        self.assertEqual(specification.tasks[1].depends_on, ("task-1",))

    def test_empty_architecture_rules_are_compatible_with_request_scope(self) -> None:
        proposal = SemanticPlannerProposal(
            mission_id="mission-1",
            project_id="project-1",
            tasks=self.tasks,
        )

        specification = SemanticPlannerProposalValidator.validate(
            request=self.request,
            proposal=proposal,
        )

        self.assertEqual(specification.tasks, self.tasks)

    def test_mission_scope_mismatch_is_rejected(self) -> None:
        proposal = SemanticPlannerProposal(
            mission_id="other-mission",
            project_id="project-1",
            tasks=self.tasks,
        )

        with self.assertRaises(ValueError):
            SemanticPlannerProposalValidator.validate(
                request=self.request,
                proposal=proposal,
            )

    def test_project_scope_mismatch_is_rejected(self) -> None:
        proposal = SemanticPlannerProposal(
            mission_id="mission-1",
            project_id="other-project",
            tasks=self.tasks,
        )

        with self.assertRaises(ValueError):
            SemanticPlannerProposalValidator.validate(
                request=self.request,
                proposal=proposal,
            )

    def test_task_budget_is_enforced(self) -> None:
        tasks = self.tasks + (
            PlannedTaskSpec(
                id="task-3",
                title="Package",
                description="Package the product",
                acceptance_criteria=("Package exists",),
            ),
        )
        request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            architecture_rules=("secure", "tested"),
            max_tasks=2,
        )
        proposal = SemanticPlannerProposal(
            mission_id="mission-1",
            project_id="project-1",
            tasks=tasks,
        )

        with self.assertRaises(ValueError):
            SemanticPlannerProposalValidator.validate(
                request=request,
                proposal=proposal,
            )

    def test_architecture_rules_mismatch_is_rejected(self) -> None:
        proposal = SemanticPlannerProposal(
            mission_id="mission-1",
            project_id="project-1",
            tasks=self.tasks,
            architecture_rules=("unsafe",),
        )

        with self.assertRaises(ValueError):
            SemanticPlannerProposalValidator.validate(
                request=self.request,
                proposal=proposal,
            )

    def test_duplicate_task_ids_are_rejected_at_proposal_boundary(self) -> None:
        duplicate_tasks = (
            self.tasks[0],
            PlannedTaskSpec(
                id="task-1",
                title="Duplicate",
                description="Duplicate task",
                acceptance_criteria=("Never accepted",),
            ),
        )

        with self.assertRaises(ValueError):
            SemanticPlannerProposal(
                mission_id="mission-1",
                project_id="project-1",
                tasks=duplicate_tasks,
            )

    def test_invalid_task_type_is_rejected_at_proposal_boundary(self) -> None:
        with self.assertRaises(ValueError):
            SemanticPlannerProposal(
                mission_id="mission-1",
                project_id="project-1",
                tasks=(object(),),
            )

    def test_proposal_is_immutable(self) -> None:
        proposal = SemanticPlannerProposal(
            mission_id="mission-1",
            project_id="project-1",
            tasks=self.tasks,
        )

        with self.assertRaises(AttributeError):
            proposal.mission_id = "changed"

    def test_compiler_remains_the_downstream_specification_boundary(self) -> None:
        proposal = SemanticPlannerProposal(
            mission_id="mission-1",
            project_id="project-1",
            tasks=self.tasks,
        )

        specification = SemanticPlannerProposalValidator.validate(
            request=self.request,
            proposal=proposal,
        )

        self.assertEqual(len(specification.tasks), 2)
