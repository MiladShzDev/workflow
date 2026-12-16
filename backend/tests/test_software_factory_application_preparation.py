import unittest

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application_preparation import (
    SoftwareFactoryApplicationPreparationBoundary,
)
from agent.runtime.software_factory_application_use_case import (
    SoftwareFactoryApplicationUseCaseInput,
)


def make_evidence():
    mission = Mission(
        id="mission-preparation",
        project_id="project-preparation",
        title="Application preparation",
        objective="Compose canonical application input",
        acceptance_criteria=("complete",),
        status=MissionStatus.ACTIVE,
    )
    project = Project(
        id="project-preparation",
        name="Preparation project",
        workspace_id="workspace-preparation",
    )
    task = Task(
        id="task-preparation",
        mission_id=mission.id,
        project_id=project.id,
        title="Prepare input",
        description="Prepare one canonical task input",
        acceptance_criteria=("complete",),
    )
    plan = ProjectPlan.from_tasks(
        plan_id="plan-preparation",
        mission=mission,
        project=project,
        tasks=(task,),
    )
    task_inputs = {task.id: {"task": task, "mission": mission, "project": project}}
    return mission, project, plan, task_inputs


class SoftwareFactoryApplicationPreparationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = SoftwareFactoryApplicationPreparationBoundary()

    def test_prepares_canonical_input_from_existing_domain_evidence(self):
        mission, project, plan, task_inputs = make_evidence()
        result = self.boundary.prepare(
            run_id_prefix="preparation",
            mission=mission,
            project=project,
            project_plan=plan,
            task_inputs=task_inputs,
        )
        self.assertIsInstance(result, SoftwareFactoryApplicationUseCaseInput)
        self.assertIs(result.mission, mission)
        self.assertIs(result.project, project)
        self.assertIs(result.project_plan, plan)
        self.assertIs(result.task_inputs, task_inputs)

    def test_rejects_mission_project_identity_mismatch(self):
        mission, _, plan, task_inputs = make_evidence()
        other_project = Project(
            id="other-project",
            name="Other project",
            workspace_id="workspace-other",
        )
        with self.assertRaises(ValueError):
            self.boundary.prepare(
                run_id_prefix="preparation",
                mission=mission,
                project=other_project,
                project_plan=plan,
                task_inputs=task_inputs,
            )

    def test_rejects_project_plan_identity_mismatch(self):
        mission, project, _, task_inputs = make_evidence()
        other_mission = Mission(
            id="other-mission",
            project_id=project.id,
            title="Other mission",
            objective="Mismatched mission",
            acceptance_criteria=("complete",),
        )
        mismatched_plan = ProjectPlan.from_tasks(
            plan_id="other-plan",
            mission=other_mission,
            project=project,
            tasks=(
                Task(
                    id="other-task",
                    mission_id=other_mission.id,
                    project_id=project.id,
                    title="Other task",
                    description="Mismatched task",
                    acceptance_criteria=("complete",),
                ),
            ),
        )
        with self.assertRaises(ValueError):
            self.boundary.prepare(
                run_id_prefix="preparation",
                mission=mission,
                project=project,
                project_plan=mismatched_plan,
                task_inputs=task_inputs,
            )

    def test_rejects_task_input_set_mismatch(self):
        mission, project, plan, _ = make_evidence()
        with self.assertRaises(ValueError):
            self.boundary.prepare(
                run_id_prefix="preparation",
                mission=mission,
                project=project,
                project_plan=plan,
                task_inputs={},
            )

    def test_rejects_invalid_run_id_prefix(self):
        mission, project, plan, task_inputs = make_evidence()
        with self.assertRaises(ValueError):
            self.boundary.prepare(
                run_id_prefix="   ",
                mission=mission,
                project=project,
                project_plan=plan,
                task_inputs=task_inputs,
            )

    def test_rejects_invalid_input_types_before_composition(self):
        with self.assertRaises(ValueError):
            self.boundary.prepare(
                run_id_prefix="preparation",
                mission=object(),
                project=object(),
                project_plan=object(),
                task_inputs={},
            )

    def test_does_not_mutate_prepared_domain_evidence(self):
        mission, project, plan, task_inputs = make_evidence()
        before_task_ids = plan.task_graph.task_ids
        result = self.boundary.prepare(
            run_id_prefix="preparation",
            mission=mission,
            project=project,
            project_plan=plan,
            task_inputs=task_inputs,
        )
        self.assertEqual(plan.task_graph.task_ids, before_task_ids)
        self.assertIs(result.project_plan, plan)
        self.assertIs(result.task_inputs, task_inputs)


if __name__ == "__main__":
    unittest.main()
