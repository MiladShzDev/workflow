import unittest
from unittest.mock import AsyncMock, Mock

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_e2e_composition import (
    SoftwareFactoryE2ECompositionResult,
)
from agent.domain.software_factory_taskgraph_e2e_composition import (
    SoftwareFactoryTaskGraphE2ECompositionBoundary,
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
    return mission, project, plan, task_a, task_b


def completed_result(bootstrap, task, run_id):
    run = SoftwareFactoryRun(
        run_id=run_id,
        mission=bootstrap.run.mission,
        project=bootstrap.run.project,
        project_plan=bootstrap.run.project_plan,
        stages=bootstrap.run.stages,
        artifacts=bootstrap.run.artifacts,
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


def failed_result(bootstrap, task):
    run = bootstrap.run
    for stage in (
        SoftwareFactoryStage.ROUTING,
        SoftwareFactoryStage.PROVIDER_EXECUTION,
        SoftwareFactoryStage.ACTION_EXECUTION,
        SoftwareFactoryStage.PROJECT_LIFECYCLE,
        SoftwareFactoryStage.VERIFICATION,
    ):
        run = run.append_stage(
            SoftwareFactoryStageResult(
                stage=stage,
                mission_id=run.mission.id,
                project_id=run.project.id,
                task_id=task.id,
                success=stage is not SoftwareFactoryStage.VERIFICATION,
                terminal_status=(
                    SoftwareFactoryTerminalStatus.FAILED
                    if stage is SoftwareFactoryStage.VERIFICATION
                    else None
                ),
                recoverable=False,
                reason="verification_failed" if stage is SoftwareFactoryStage.VERIFICATION else "",
            )
        )
    return SoftwareFactoryE2ECompositionResult(run=run, task=task)


class SoftwareFactoryTaskGraphE2ECompositionBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_dependency_chain_is_deterministic_and_reuses_one_bootstrap(self):
        mission, project, plan, task_a, task_b = make_inputs()
        bootstrap = Mock()
        from agent.domain.software_factory_bootstrap import SoftwareFactoryBootstrapBoundary

        real_bootstrap = SoftwareFactoryBootstrapBoundary()
        bootstrap.bootstrap = real_bootstrap.bootstrap

        task_execution = Mock()
        task_execution.run_task = AsyncMock(
            side_effect=lambda **kwargs: completed_result(
                kwargs["bootstrap"], kwargs["task"], kwargs["run_id"]
            )
        )
        boundary = SoftwareFactoryTaskGraphE2ECompositionBoundary(
            bootstrap=bootstrap,
            task_execution=task_execution,
        )

        result = await boundary.run_tasks(
            run_id_prefix="graph-1",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        self.assertEqual(result.task_ids, ("task-a", "task-b"))
        self.assertEqual(result.completed_task_ids, frozenset({"task-a", "task-b"}))
        self.assertIs(result.bootstrap.run.mission, mission)
        self.assertEqual(task_execution.run_task.await_count, 2)
        self.assertIs(
            task_execution.run_task.await_args_list[0].kwargs["bootstrap"],
            task_execution.run_task.await_args_list[1].kwargs["bootstrap"],
        )
        self.assertEqual(
            tuple(result.run.run_id for result in result.task_results),
            ("graph-1:task-a", "graph-1:task-b"),
        )

    async def test_terminal_task_stops_before_downstream_task(self):
        mission, project, plan, task_a, task_b = make_inputs()
        from agent.domain.software_factory_bootstrap import SoftwareFactoryBootstrapBoundary

        task_execution = Mock()
        task_execution.run_task = AsyncMock(
            side_effect=lambda **kwargs: failed_result(
                kwargs["bootstrap"], kwargs["task"]
            )
        )
        boundary = SoftwareFactoryTaskGraphE2ECompositionBoundary(
            bootstrap=SoftwareFactoryBootstrapBoundary(),
            task_execution=task_execution,
        )

        result = await boundary.run_tasks(
            run_id_prefix="graph-2",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        self.assertEqual(result.task_ids, ("task-a",))
        self.assertEqual(result.completed_task_ids, frozenset())
        self.assertEqual(result.stopped_task_id, "task-a")
        self.assertEqual(result.stop_reason, "terminal_failed")
        self.assertEqual(task_execution.run_task.await_count, 1)
        self.assertEqual(
            task_execution.run_task.await_args_list[0].kwargs["task"],
            task_a,
        )
        self.assertNotEqual(
            task_execution.run_task.await_args_list[0].kwargs["task"],
            task_b,
        )

    async def test_rejects_input_identity_substitution(self):
        mission, project, plan, task_a, task_b = make_inputs()
        from agent.domain.software_factory_bootstrap import SoftwareFactoryBootstrapBoundary

        task_execution = Mock()
        task_execution.run_task = AsyncMock()
        boundary = SoftwareFactoryTaskGraphE2ECompositionBoundary(
            bootstrap=SoftwareFactoryBootstrapBoundary(),
            task_execution=task_execution,
        )

        with self.assertRaises(ValueError):
            await boundary.run_tasks(
                run_id_prefix="graph-3",
                mission=mission,
                project=project,
                project_plan=plan,
                task_input_factory=lambda task: {"task": task_b},
            )

        task_execution.run_task.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
