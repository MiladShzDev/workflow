import unittest

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_bootstrap import SoftwareFactoryBootstrapBoundary
from agent.domain.software_factory_e2e_composition import (
    SoftwareFactoryE2ECompositionResult,
)
from agent.domain.software_factory_mission_completion import (
    SoftwareFactoryMissionCompletionAdmissionBoundary,
)
from agent.domain.software_factory_taskgraph_e2e_composition import (
    SoftwareFactoryTaskGraphE2ECompositionResult,
)


def make_inputs():
    mission = Mission(
        "mission-1", "project-1", "Build", "Build software", ("tests pass",)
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
    return mission, project, plan, task_a, task_b, bootstrap


def completed_task_result(bootstrap, task):
    run = SoftwareFactoryRun(
        run_id=f"graph:{task.id}",
        mission=bootstrap.run.mission,
        project=bootstrap.run.project,
        project_plan=bootstrap.run.project_plan,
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
                mission_id=run.mission.id,
                project_id=run.project.id,
                task_id=task.id,
                success=True,
                reason=f"{stage.value}_ok",
            )
        )
    return SoftwareFactoryE2ECompositionResult(run=run, task=task)


def make_complete_graph_result():
    mission, project, plan, task_a, task_b, bootstrap = make_inputs()
    results = (
        completed_task_result(bootstrap, task_a),
        completed_task_result(bootstrap, task_b),
    )
    return (
        mission,
        project,
        plan,
        SoftwareFactoryTaskGraphE2ECompositionResult(
            bootstrap=bootstrap,
            task_results=results,
            completed_task_ids=frozenset({"task-a", "task-b"}),
        ),
    )


class SoftwareFactoryMissionCompletionAdmissionBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = SoftwareFactoryMissionCompletionAdmissionBoundary()

    def test_admits_only_when_every_task_completed(self):
        _mission, project, plan, graph_result = make_complete_graph_result()

        result = self.boundary.admit(
            task_graph_result=graph_result,
            mission=mission,
            project=project,
            project_plan=plan,
        )

        self.assertEqual(result.task_ids, ("task-a", "task-b"))
        self.assertIs(result.mission, mission)
        self.assertIs(result.project, project)
        self.assertIs(result.project_plan, plan)

    def test_rejects_partial_task_graph(self):
        mission, project, plan, _, _, bootstrap = make_inputs()
        task_a_result = completed_task_result(bootstrap, bootstrap.run.task_graph.get_task("task-a"))
        partial = SoftwareFactoryTaskGraphE2ECompositionResult(
            bootstrap=bootstrap,
            task_results=(task_a_result,),
            completed_task_ids=frozenset({"task-a"}),
        )

        with self.assertRaises(ValueError):
            self.boundary.admit(
                task_graph_result=partial,
                mission=mission,
                project=project,
                project_plan=plan,
            )

    def test_rejects_stopped_task_graph(self):
        mission, project, plan, task_a, _, bootstrap = make_inputs()
        stopped = SoftwareFactoryTaskGraphE2ECompositionResult(
            bootstrap=bootstrap,
            task_results=(completed_task_result(bootstrap, task_a),),
            completed_task_ids=frozenset({"task-a"}),
            stopped_task_id="task-a",
            stop_reason="terminal_failed",
        )

        with self.assertRaises(ValueError):
            self.boundary.admit(
                task_graph_result=stopped,
                mission=mission,
                project=project,
                project_plan=plan,
            )

    def test_rejects_mission_identity_substitution(self):
        mission, project, plan, graph_result = make_complete_graph_result()
        other_mission = Mission(
            "mission-2", project.id, "Other", "Other", ("tests pass",)
        )

        with self.assertRaises(ValueError):
            self.boundary.admit(
                task_graph_result=graph_result,
                mission=other_mission,
                project=project,
                project_plan=plan,
            )

    def test_rejects_project_plan_identity_substitution(self):
        mission, project, plan, graph_result = make_complete_graph_result()
        other_plan = ProjectPlan.from_tasks(
            plan_id="plan-2",
            mission=mission,
            project=project,
            tasks=plan.task_graph.tasks,
        )

        with self.assertRaises(ValueError):
            self.boundary.admit(
                task_graph_result=graph_result,
                mission=mission,
                project=project,
                project_plan=other_plan,
            )

    def test_rejects_non_completion_terminal_run(self):
        mission, project, plan, task_a, task_b, bootstrap = make_inputs()
        failed_run = SoftwareFactoryRun(
            run_id="graph:task-a",
            mission=mission,
            project=project,
            project_plan=plan,
            stages=bootstrap.run.stages
            + (
                SoftwareFactoryStageResult(
                    stage=SoftwareFactoryStage.ROUTING,
                    mission_id=mission.id,
                    project_id=project.id,
                    task_id=task_a.id,
                    success=False,
                    terminal_status=SoftwareFactoryTerminalStatus.FAILED,
                    reason="failed",
                ),
            ),
        )
        failed_result = SoftwareFactoryE2ECompositionResult(
            run=failed_run, task=task_a
        )
        successful_b = completed_task_result(bootstrap, task_b)
        invalid = SoftwareFactoryTaskGraphE2ECompositionResult(
            bootstrap=bootstrap,
            task_results=(failed_result, successful_b),
            completed_task_ids=frozenset({"task-b"}),
        )

        with self.assertRaises(ValueError):
            self.boundary.admit(
                task_graph_result=invalid,
                mission=mission,
                project=project,
                project_plan=plan,
            )

    def test_admission_does_not_mutate_domain_objects(self):
        mission, project, plan, graph_result = make_complete_graph_result()
        before = (mission, project, plan, graph_result.completed_task_ids)

        self.boundary.admit(
            task_graph_result=graph_result,
            mission=mission,
            project=project,
            project_plan=plan,
        )

        self.assertEqual(
            before,
            (mission, project, plan, graph_result.completed_task_ids),
        )


if __name__ == "__main__":
    unittest.main()
