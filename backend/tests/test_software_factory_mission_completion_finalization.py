import unittest

from agent.domain.models import Mission, MissionStatus, Project, ProjectStatus, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
)
from agent.domain.software_factory_bootstrap import SoftwareFactoryBootstrapBoundary
from agent.domain.software_factory_e2e_composition import SoftwareFactoryE2ECompositionResult
from agent.domain.software_factory_mission_completion import (
    SoftwareFactoryMissionCompletionAdmissionBoundary,
)
from agent.domain.software_factory_mission_completion_finalization import (
    SoftwareFactoryMissionCompletionFinalizationBoundary,
)
from agent.domain.software_factory_taskgraph_e2e_composition import (
    SoftwareFactoryTaskGraphE2ECompositionResult,
)


def make_admission(status=MissionStatus.ACTIVE):
    mission = Mission(
        "mission-1",
        "project-1",
        "Build",
        "Build software",
        ("tests pass",),
        status=status,
    )
    project = Project("project-1", "Demo", "workspace-1")
    task_a = Task(
        "task-a",
        mission.id,
        project.id,
        "A",
        "A",
        ("tests pass",),
        status=TaskStatus.READY,
    )
    task_b = Task(
        "task-b",
        mission.id,
        project.id,
        "B",
        "B",
        ("tests pass",),
        status=TaskStatus.READY,
        depends_on=("task-a",),
    )
    plan = ProjectPlan.from_tasks(
        plan_id="plan-1",
        mission=mission,
        project=project,
        tasks=(task_b, task_a),
    )
    bootstrap = SoftwareFactoryBootstrapBoundary().bootstrap(
        run_id="graph:bootstrap",
        mission=mission,
        project=project,
        project_plan=plan,
    )

    results = []
    for task in (task_a, task_b):
        run = SoftwareFactoryRun(
            run_id=f"graph:{task.id}",
            mission=mission,
            project=project,
            project_plan=plan,
            stages=bootstrap.run.stages,
        )
        for stage in (
            SoftwareFactoryStage.ROUTING,
            SoftwareFactoryStage.PROVIDER_EXECUTION,
            SoftwareFactoryStage.ACTION_EXECUTION,
            SoftwareFactoryStage.PROJECT_LIFECYCLE,
            SoftwareFactoryStage.VERIFICATION,
            SoftwareFactoryStage.ARTIFACT,
            SoftwareFactoryStage.COMPLETION,
        ):
            run = run.append_stage(
                SoftwareFactoryStageResult(
                    stage=stage,
                    mission_id=mission.id,
                    project_id=project.id,
                    task_id=task.id,
                    success=True,
                    reason=f"{stage.value}_ok",
                )
            )
        results.append(SoftwareFactoryE2ECompositionResult(run=run, task=task))

    graph_result = SoftwareFactoryTaskGraphE2ECompositionResult(
        bootstrap=bootstrap,
        task_results=tuple(results),
        completed_task_ids=frozenset({"task-a", "task-b"}),
    )
    admission = SoftwareFactoryMissionCompletionAdmissionBoundary().admit(
        task_graph_result=graph_result,
        mission=mission,
        project=project,
        project_plan=plan,
    )
    return mission, project, plan, admission


class SoftwareFactoryMissionCompletionFinalizationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = SoftwareFactoryMissionCompletionFinalizationBoundary()

    def test_active_mission_becomes_completed_as_new_immutable_value(self):
        mission, project, plan, admission = make_admission()

        result = self.boundary.finalize(admission=admission)

        self.assertIs(result.admission, admission)
        self.assertIsNot(result.mission, mission)
        self.assertEqual(result.mission.id, mission.id)
        self.assertEqual(result.mission.project_id, mission.project_id)
        self.assertIs(result.mission.status, MissionStatus.COMPLETED)
        self.assertIs(mission.status, MissionStatus.ACTIVE)
        self.assertIs(result.project, project)
        self.assertIs(result.project_plan, plan)

    def test_completed_mission_is_idempotent(self):
        mission, _, _, admission = make_admission(MissionStatus.COMPLETED)

        result = self.boundary.finalize(admission=admission)

        self.assertIs(result.mission, mission)
        self.assertIs(result.admission.mission, mission)

    def test_non_active_non_completed_mission_is_rejected(self):
        for status in (
            MissionStatus.DRAFT,
            MissionStatus.BLOCKED,
            MissionStatus.FAILED,
            MissionStatus.CANCELLED,
        ):
            _, _, _, admission = make_admission(status)
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    self.boundary.finalize(admission=admission)

    def test_project_status_is_unchanged(self):
        _, project, _, admission = make_admission()
        before = project.status

        result = self.boundary.finalize(admission=admission)

        self.assertIs(project.status, before)
        self.assertIs(project.status, ProjectStatus.PLANNED)
        self.assertIs(result.project, project)

    def test_admission_evidence_is_unchanged(self):
        mission, project, plan, admission = make_admission()
        before = (admission.mission, admission.project, admission.project_plan, admission.task_ids)

        self.boundary.finalize(admission=admission)

        self.assertEqual(
            before,
            (admission.mission, admission.project, admission.project_plan, admission.task_ids),
        )
        self.assertIs(admission.mission, mission)
        self.assertIs(admission.project, project)
        self.assertIs(admission.project_plan, plan)


if __name__ == "__main__":
    unittest.main()
