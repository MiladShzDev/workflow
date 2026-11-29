import unittest

from agent.domain.models import Mission, MissionStatus, Project, ProjectStatus, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
)
from agent.domain.software_factory_bootstrap import SoftwareFactoryBootstrapBoundary
from agent.domain.software_factory_e2e_composition import (
    SoftwareFactoryE2ECompositionResult,
)
from agent.domain.software_factory_mission_completion import (
    SoftwareFactoryMissionCompletionAdmissionBoundary,
)
from agent.domain.software_factory_mission_completion_finalization import (
    SoftwareFactoryMissionCompletionFinalizationBoundary,
)
from agent.domain.software_factory_mission_e2e_composition import (
    SoftwareFactoryMissionE2ECompositionResult,
)
from agent.domain.software_factory_project_completion_admission import (
    SoftwareFactoryProjectCompletionAdmissionBoundary,
)


def make_completed_composition(*, project_status=ProjectStatus.PLANNED):
    mission = Mission(
        "mission-1",
        "project-1",
        "Build",
        "Build software",
        ("tests pass",),
        status=MissionStatus.ACTIVE,
    )
    project = Project(
        "project-1",
        "Demo",
        "workspace-1",
        status=project_status,
    )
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
        depends_on=("task-a",),
        status=TaskStatus.READY,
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

    task_results = []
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
        task_results.append(SoftwareFactoryE2ECompositionResult(run=run, task=task))

    from agent.domain.software_factory_taskgraph_e2e_composition import (
        SoftwareFactoryTaskGraphE2ECompositionResult,
    )

    graph_result = SoftwareFactoryTaskGraphE2ECompositionResult(
        bootstrap=bootstrap,
        task_results=tuple(task_results),
        completed_task_ids=frozenset({"task-a", "task-b"}),
    )
    mission_admission = SoftwareFactoryMissionCompletionAdmissionBoundary().admit(
        task_graph_result=graph_result,
        mission=mission,
        project=project,
        project_plan=plan,
    )
    mission_finalization = SoftwareFactoryMissionCompletionFinalizationBoundary().finalize(
        admission=mission_admission,
    )
    composition = SoftwareFactoryMissionE2ECompositionResult(
        task_graph_result=graph_result,
        admission=mission_admission,
        finalization=mission_finalization,
    )
    return mission, project, plan, composition


class SoftwareFactoryProjectCompletionAdmissionBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = SoftwareFactoryProjectCompletionAdmissionBoundary()

    def test_admits_fully_completed_mission_e2e(self):
        mission, project, plan, composition = make_completed_composition()

        result = self.boundary.admit(
            composition=composition,
            mission=mission,
            project=project,
            project_plan=plan,
        )

        self.assertIs(result.composition, composition)
        self.assertIs(result.mission, mission)
        self.assertIs(result.project, project)
        self.assertIs(result.project_plan, plan)
        self.assertEqual(result.task_ids, ("task-a", "task-b"))

    def test_rejects_mission_identity_substitution(self):
        _mission, project, plan, composition = make_completed_composition()
        other_mission = Mission(
            "mission-2",
            project.id,
            "Other",
            "Other",
            ("tests pass",),
            status=MissionStatus.COMPLETED,
        )

        with self.assertRaises(ValueError):
            self.boundary.admit(
                composition=composition,
                mission=other_mission,
                project=project,
                project_plan=plan,
            )

    def test_rejects_project_identity_substitution(self):
        mission, _project, plan, composition = make_completed_composition()
        other_project = Project("project-2", "Other", "workspace-2")

        with self.assertRaises(ValueError):
            self.boundary.admit(
                composition=composition,
                mission=mission,
                project=other_project,
                project_plan=plan,
            )

    def test_rejects_project_plan_identity_substitution(self):
        mission, project, plan, composition = make_completed_composition()
        other_plan = ProjectPlan.from_tasks(
            plan_id="plan-2",
            mission=mission,
            project=project,
            tasks=plan.task_graph.tasks,
        )

        with self.assertRaises(ValueError):
            self.boundary.admit(
                composition=composition,
                mission=mission,
                project=project,
                project_plan=other_plan,
            )

    def test_rejects_non_completed_mission_evidence(self):
        mission, project, plan, composition = make_completed_composition()
        invalid_finalization = object.__new__(type(composition.finalization))
        object.__setattr__(invalid_finalization, "admission", composition.admission)
        object.__setattr__(
            invalid_finalization,
            "mission",
            Mission(
                mission.id,
                mission.project_id,
                mission.title,
                mission.objective,
                mission.acceptance_criteria,
                status=MissionStatus.ACTIVE,
            ),
        )
        invalid_composition = object.__new__(SoftwareFactoryMissionE2ECompositionResult)
        object.__setattr__(invalid_composition, "task_graph_result", composition.task_graph_result)
        object.__setattr__(invalid_composition, "admission", composition.admission)
        object.__setattr__(invalid_composition, "finalization", invalid_finalization)

        with self.assertRaises(ValueError):
            self.boundary.admit(
                composition=invalid_composition,
                mission=mission,
                project=project,
                project_plan=plan,
            )

    def test_rejects_archived_project(self):
        mission, _, plan, composition = make_completed_composition(
            project_status=ProjectStatus.ARCHIVED
        )
        archived_project = composition.project

        with self.assertRaises(ValueError):
            self.boundary.admit(
                composition=composition,
                mission=mission,
                project=archived_project,
                project_plan=plan,
            )

    def test_rejects_broken_composition_link(self):
        mission, project, plan, composition = make_completed_composition()
        broken_admission = object.__new__(type(composition.admission))
        object.__setattr__(broken_admission, "task_graph_result", composition.task_graph_result)
        object.__setattr__(broken_admission, "mission", composition.mission)
        object.__setattr__(broken_admission, "project", Project("project-2", "Other", "workspace-2"))
        object.__setattr__(broken_admission, "project_plan", composition.project_plan)
        broken_finalization = object.__new__(type(composition.finalization))
        object.__setattr__(broken_finalization, "admission", broken_admission)
        object.__setattr__(
            broken_finalization,
            "mission",
            Mission(
                mission.id,
                mission.project_id,
                mission.title,
                mission.objective,
                mission.acceptance_criteria,
                status=MissionStatus.COMPLETED,
            ),
        )
        broken = object.__new__(SoftwareFactoryMissionE2ECompositionResult)
        object.__setattr__(broken, "task_graph_result", composition.task_graph_result)
        object.__setattr__(broken, "admission", broken_admission)
        object.__setattr__(broken, "finalization", broken_finalization)

        with self.assertRaises(ValueError):
            self.boundary.admit(
                composition=broken,
                mission=mission,
                project=project,
                project_plan=plan,
            )

    def test_admission_does_not_mutate_project_or_mission(self):
        mission, project, plan, composition = make_completed_composition()
        before = (mission.status, project.status)

        self.boundary.admit(
            composition=composition,
            mission=mission,
            project=project,
            project_plan=plan,
        )

        self.assertEqual(before, (mission.status, project.status))
        self.assertIs(mission.status, MissionStatus.ACTIVE)
        self.assertIs(project.status, ProjectStatus.PLANNED)

    def test_admission_result_is_immutable(self):
        mission, project, plan, composition = make_completed_composition()
        result = self.boundary.admit(
            composition=composition,
            mission=mission,
            project=project,
            project_plan=plan,
        )

        with self.assertRaises(AttributeError):
            result.project = project

    def test_project_status_remains_unchanged_after_admission(self):
        mission, project, plan, composition = make_completed_composition()

        result = self.boundary.admit(
            composition=composition,
            mission=mission,
            project=project,
            project_plan=plan,
        )

        self.assertIs(result.project, project)
        self.assertIs(project.status, ProjectStatus.PLANNED)


if __name__ == "__main__":
    unittest.main()
