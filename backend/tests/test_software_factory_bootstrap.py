import unittest

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import SoftwareFactoryStage
from agent.domain.software_factory_bootstrap import SoftwareFactoryBootstrapBoundary, SoftwareFactoryBootstrapResult

def make_inputs():
    mission = Mission(id="mission-1", project_id="project-1", title="Build", objective="Build software", acceptance_criteria=("tests pass",))
    project = Project(id="project-1", name="Demo", workspace_id="workspace-1")
    task = Task(id="task-1", mission_id="mission-1", project_id="project-1", title="Implement", description="Implement the project", acceptance_criteria=("tests pass",))
    plan = ProjectPlan.from_tasks(plan_id="plan-1", mission=mission, project=project, tasks=(task,))
    return mission, project, plan

class SoftwareFactoryBootstrapBoundaryTests(unittest.TestCase):
    def test_bootstraps_initial_factory_stages(self):
        mission, project, plan = make_inputs()
        result = SoftwareFactoryBootstrapBoundary().bootstrap(run_id="run-1", mission=mission, project=project, project_plan=plan)
        self.assertEqual([stage.stage for stage in result.run.stages], [SoftwareFactoryStage.MISSION, SoftwareFactoryStage.PROJECT, SoftwareFactoryStage.TASK_GRAPH])
        self.assertEqual(result.run.task_graph.task_ids, ("task-1",))
        self.assertFalse(result.run.is_terminal())

    def test_preserves_identity_chain(self):
        mission, project, plan = make_inputs()
        run = SoftwareFactoryBootstrapBoundary().bootstrap(run_id="run-1", mission=mission, project=project, project_plan=plan).run
        self.assertEqual(run.mission.id, mission.id); self.assertEqual(run.project.id, project.id); self.assertEqual(run.project_plan.plan_id, plan.plan_id)
        self.assertEqual(run.task_graph.mission_id, mission.id); self.assertEqual(run.task_graph.project_id, project.id)

    def test_rejects_mission_project_mismatch(self):
        mission, project, plan = make_inputs()
        other = Project(id="project-2", name="Other", workspace_id="workspace-2")
        with self.assertRaises(ValueError):
            SoftwareFactoryBootstrapBoundary().bootstrap(run_id="run-1", mission=mission, project=other, project_plan=plan)

    def test_rejects_plan_identity_mismatch(self):
        mission, project, _ = make_inputs()
        other_mission = Mission(
            id="mission-2",
            project_id="project-2",
            title="Other",
            objective="Other",
            acceptance_criteria=("done",),
        )
        other = Project(id="project-2", name="Other", workspace_id="workspace-2")
        task = Task(
            id="task-2",
            mission_id=other_mission.id,
            project_id=other.id,
            title="Other",
            description="Other",
            acceptance_criteria=("done",),
        )
        plan = ProjectPlan.from_tasks(
            plan_id="plan-2",
            mission=other_mission,
            project=other,
            tasks=(task,),
        )
        with self.assertRaises(ValueError):
            SoftwareFactoryBootstrapBoundary().bootstrap(
                run_id="run-1",
                mission=mission,
                project=project,
                project_plan=plan,
            )

    def test_result_is_immutable_and_bounded(self):
        mission, project, plan = make_inputs()
        result = SoftwareFactoryBootstrapBoundary().bootstrap(run_id="run-1", mission=mission, project=project, project_plan=plan)
        self.assertIsInstance(result, SoftwareFactoryBootstrapResult)
        with self.assertRaises(AttributeError): result.run = result.run

if __name__ == "__main__": unittest.main()
