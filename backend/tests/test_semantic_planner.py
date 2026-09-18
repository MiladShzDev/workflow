from __future__ import annotations

import unittest

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_proposal import SemanticPlannerProposal
from agent.domain.planner_specification import MissionPlanSpecification
from agent.domain.semantic_planner import SemanticPlanner, SemanticPlannerBoundary


class _ValidPlanner:
    def plan(self, *, request: ProjectPlanRequest) -> SemanticPlannerProposal:
        return SemanticPlannerProposal(
            mission_id=request.mission.id,
            project_id=request.project.id,
            tasks=(
                PlannedTaskSpec(
                    id="task-1",
                    title="Implement",
                    description=request.mission.objective,
                    acceptance_criteria=request.mission.acceptance_criteria,
                ),
            ),
            architecture_rules=request.architecture_rules,
        )


class _WrongTypePlanner:
    def plan(self, *, request: ProjectPlanRequest) -> object:
        return {"tasks": []}


class _OverBudgetPlanner:
    def plan(self, *, request: ProjectPlanRequest) -> SemanticPlannerProposal:
        tasks = tuple(
            PlannedTaskSpec(
                id=f"task-{index}",
                title=f"Task {index}",
                description="bounded",
                acceptance_criteria=("done",),
            )
            for index in range(request.max_tasks + 1)
        )
        return SemanticPlannerProposal(
            mission_id=request.mission.id,
            project_id=request.project.id,
            tasks=tasks,
        )


class SemanticPlannerBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.project = Project(
            id="project-1",
            name="Demo",
            workspace_id="workspace-1",
        )
        self.mission = Mission(
            id="mission-1",
            project_id=self.project.id,
            title="Build demo",
            objective="Build a verifiable demo",
            acceptance_criteria=("demo works",),
        )
        self.request = ProjectPlanRequest(
            mission=self.mission,
            project=self.project,
            architecture_rules=("secure",),
            max_tasks=2,
        )

    def test_valid_planner_is_converted_to_validated_specification(self) -> None:
        specification = SemanticPlannerBoundary.plan(
            planner=_ValidPlanner(),
            request=self.request,
        )

        self.assertIsInstance(specification, MissionPlanSpecification)
        self.assertEqual(specification.tasks[0].acceptance_criteria, ("demo works",))

    def test_planner_protocol_is_runtime_checkable(self) -> None:
        self.assertIsInstance(_ValidPlanner(), SemanticPlanner)

    def test_wrong_planner_output_fails_closed(self) -> None:
        with self.assertRaises(ValueError):
            SemanticPlannerBoundary.plan(
                planner=_WrongTypePlanner(),
                request=self.request,
            )

    def test_over_budget_planner_output_fails_closed(self) -> None:
        with self.assertRaises(ValueError):
            SemanticPlannerBoundary.plan(
                planner=_OverBudgetPlanner(),
                request=self.request,
            )

    def test_scope_mismatch_fails_closed(self) -> None:
        class MismatchedPlanner:
            def plan(self, *, request: ProjectPlanRequest) -> SemanticPlannerProposal:
                return SemanticPlannerProposal(
                    mission_id="other-mission",
                    project_id=request.project.id,
                    tasks=(
                        PlannedTaskSpec(
                            id="task-1",
                            title="Invalid",
                            description="Invalid scope",
                            acceptance_criteria=("never",),
                        ),
                    ),
                )

        with self.assertRaises(ValueError):
            SemanticPlannerBoundary.plan(
                planner=MismatchedPlanner(),
                request=self.request,
            )

    def test_request_type_is_checked_before_planner_invocation(self) -> None:
        class FailingPlanner:
            def plan(self, *, request: ProjectPlanRequest) -> SemanticPlannerProposal:
                raise AssertionError("planner must not be invoked")

        with self.assertRaises(ValueError):
            SemanticPlannerBoundary.plan(
                planner=FailingPlanner(),
                request=object(),  # type: ignore[arg-type]
            )


if __name__ == "__main__":
    unittest.main()
