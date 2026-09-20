import unittest
from unittest.mock import AsyncMock, Mock

from agent.domain.models import Mission, MissionStatus, Project, ProjectStatus, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_bootstrap import SoftwareFactoryBootstrapBoundary
from agent.domain.software_factory_e2e_composition import SoftwareFactoryE2ECompositionResult
from agent.domain.software_factory_mission_completion import (
    SoftwareFactoryMissionCompletionAdmissionBoundary,
)
from agent.domain.software_factory_mission_completion_finalization import (
    SoftwareFactoryMissionCompletionFinalizationBoundary,
)
from agent.domain.software_factory_mission_e2e_composition import (
    SoftwareFactoryMissionE2ECompositionBoundary,
)
from agent.domain.software_factory_taskgraph_e2e_composition import (
    SoftwareFactoryTaskGraphE2ECompositionBoundary,
    SoftwareFactoryTaskGraphE2ECompositionResult,
)


def make_inputs(status=MissionStatus.ACTIVE):
    mission = Mission(
        "mission-1", "project-1", "Build", "Build software", ("tests pass",), status=status
    )
    project = Project("project-1", "Demo", "workspace-1")
    task_a = Task(
        "task-a", mission.id, project.id, "A", "A", ("tests pass",), status=TaskStatus.READY
    )
    task_b = Task(
        "task-b", mission.id, project.id, "B", "B", ("tests pass",),
        depends_on=("task-a",), status=TaskStatus.READY
    )
    plan = ProjectPlan.from_tasks(
        plan_id="plan-1", mission=mission, project=project, tasks=(task_b, task_a)
    )
    bootstrap = SoftwareFactoryBootstrapBoundary().bootstrap(
        run_id="graph:bootstrap", mission=mission, project=project, project_plan=plan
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
    return mission, project, plan, graph_result


class SoftwareFactoryMissionE2ECompositionBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_composes_task_graph_admission_and_finalization(self):
        mission, project, plan, graph_result = make_inputs()
        task_graph = Mock()
        task_graph.run_tasks = AsyncMock(return_value=graph_result)
        boundary = SoftwareFactoryMissionE2ECompositionBoundary(task_graph_execution=task_graph)

        result = await boundary.run_mission(
            run_id_prefix="mission-1",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        self.assertIs(result.task_graph_result, graph_result)
        self.assertIs(result.admission.mission, mission)
        self.assertIs(result.finalization.admission, result.admission)
        self.assertIs(result.mission.status, MissionStatus.COMPLETED)
        self.assertIsNot(result.mission, mission)
        task_graph.run_tasks.assert_awaited_once()

    async def test_passes_the_existing_task_graph_inputs_unchanged(self):
        mission, project, plan, graph_result = make_inputs()
        task_graph = Mock()
        task_graph.run_tasks = AsyncMock(return_value=graph_result)
        boundary = SoftwareFactoryMissionE2ECompositionBoundary(task_graph_execution=task_graph)
        factory = Mock(return_value={})

        await boundary.run_mission(
            run_id_prefix="mission-2",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=factory,
        )

        kwargs = task_graph.run_tasks.await_args.kwargs
        self.assertEqual(kwargs["run_id_prefix"], "mission-2")
        self.assertIs(kwargs["mission"], mission)
        self.assertIs(kwargs["project"], project)
        self.assertIs(kwargs["project_plan"], plan)
        self.assertIs(kwargs["task_input_factory"], factory)

    async def test_partial_or_stopped_task_graph_is_rejected_by_admission(self):
        mission, project, plan, graph_result = make_inputs()
        completed_result = graph_result.task_results[0]
        failed_run = SoftwareFactoryRun(
            run_id=completed_result.run.run_id,
            mission=completed_result.run.mission,
            project=completed_result.run.project,
            project_plan=completed_result.run.project_plan,
            stages=completed_result.run.stages[:-1],
        ).append_stage(
            SoftwareFactoryStageResult(
                stage=SoftwareFactoryStage.COMPLETION,
                mission_id=mission.id,
                project_id=project.id,
                task_id="task-a",
                success=False,
                terminal_status=SoftwareFactoryTerminalStatus.FAILED,
                reason="completion_failed",
            )
        )
        stopped_result = SoftwareFactoryE2ECompositionResult(
            run=failed_run,
            task=completed_result.task,
        )
        stopped = SoftwareFactoryTaskGraphE2ECompositionResult(
            bootstrap=graph_result.bootstrap,
            task_results=(stopped_result,),
            completed_task_ids=frozenset(),
            stopped_task_id="task-a",
            stop_reason="terminal_failed",
        )
        task_graph = Mock()
        task_graph.run_tasks = AsyncMock(return_value=stopped)
        boundary = SoftwareFactoryMissionE2ECompositionBoundary(task_graph_execution=task_graph)

        with self.assertRaises(ValueError):
            await boundary.run_mission(
                run_id_prefix="mission-3",
                mission=mission,
                project=project,
                project_plan=plan,
                task_input_factory=lambda task: {},
            )

    async def test_identity_substitution_is_rejected(self):
        mission, project, plan, graph_result = make_inputs()
        other_project = Project("project-2", "Other", "workspace-2")
        task_graph = Mock()
        task_graph.run_tasks = AsyncMock(return_value=graph_result)
        boundary = SoftwareFactoryMissionE2ECompositionBoundary(task_graph_execution=task_graph)

        with self.assertRaises(ValueError):
            await boundary.run_mission(
                run_id_prefix="mission-4",
                mission=mission,
                project=other_project,
                project_plan=plan,
                task_input_factory=lambda task: {},
            )

    async def test_completed_mission_is_idempotent(self):
        mission, project, plan, graph_result = make_inputs(MissionStatus.COMPLETED)
        task_graph = Mock()
        task_graph.run_tasks = AsyncMock(return_value=graph_result)
        boundary = SoftwareFactoryMissionE2ECompositionBoundary(task_graph_execution=task_graph)

        result = await boundary.run_mission(
            run_id_prefix="mission-5",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        self.assertIs(result.mission, mission)
        self.assertIs(result.finalization.mission, mission)

    async def test_project_status_is_unchanged(self):
        mission, project, plan, graph_result = make_inputs()
        task_graph = Mock()
        task_graph.run_tasks = AsyncMock(return_value=graph_result)
        boundary = SoftwareFactoryMissionE2ECompositionBoundary(task_graph_execution=task_graph)

        result = await boundary.run_mission(
            run_id_prefix="mission-6",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        self.assertIs(result.project.status, ProjectStatus.PLANNED)
        self.assertIs(project.status, ProjectStatus.PLANNED)

    async def test_admission_and_finalization_boundaries_are_not_reimplemented(self):
        mission, project, plan, graph_result = make_inputs()
        admission = Mock(wraps=SoftwareFactoryMissionCompletionAdmissionBoundary())
        finalization = Mock(wraps=SoftwareFactoryMissionCompletionFinalizationBoundary())
        task_graph = Mock()
        task_graph.run_tasks = AsyncMock(return_value=graph_result)
        boundary = SoftwareFactoryMissionE2ECompositionBoundary(
            task_graph_execution=task_graph,
            completion_admission=admission,
            completion_finalization=finalization,
        )

        result = await boundary.run_mission(
            run_id_prefix="mission-7",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        admission.admit.assert_called_once()
        finalization.finalize.assert_called_once()
        self.assertIs(result.finalization.admission, result.admission)

    async def test_result_rejects_broken_composition_links(self):
        mission, project, plan, graph_result = make_inputs()
        valid_admission = SoftwareFactoryMissionCompletionAdmissionBoundary().admit(
            task_graph_result=graph_result,
            mission=mission,
            project=project,
            project_plan=plan,
        )
        valid_finalization = SoftwareFactoryMissionCompletionFinalizationBoundary().finalize(
            admission=valid_admission
        )
        other_graph = make_inputs()[3]
        with self.assertRaises(ValueError):
            from agent.domain.software_factory_mission_e2e_composition import (
                SoftwareFactoryMissionE2ECompositionResult,
            )
            SoftwareFactoryMissionE2ECompositionResult(
                task_graph_result=other_graph,
                admission=valid_admission,
                finalization=valid_finalization,
            )


if __name__ == "__main__":
    unittest.main()
