import asyncio
import unittest

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.task_graph import TaskGraph
from agent.domain.task_scheduler import (
    DeterministicTaskScheduler,
    TaskExecutionOutcome,
    TaskScheduler,
    TaskScheduleStatus,
)


def make_graph(max_parallelism=2):
    mission = Mission("mission-1", "project-1", "Build", "Build", ("tests pass",))
    project = Project("project-1", "Demo", "workspace-1")
    tasks = (
        Task("task-a", mission.id, project.id, "A", "A", ("done",)),
        Task("task-b", mission.id, project.id, "B", "B", ("done",)),
        Task(
            "task-c",
            mission.id,
            project.id,
            "C",
            "C",
            ("done",),
            depends_on=("task-a", "task-b"),
        ),
    )
    return TaskGraph.from_tasks(
        graph_id="graph-1",
        mission_id=mission.id,
        project_id=project.id,
        tasks=tasks,
        max_parallelism=max_parallelism,
    )


class RecordingDispatcher:
    def __init__(self, outcomes=None):
        self.tasks = []
        self.outcomes = outcomes or {}

    async def dispatch(self, task):
        self.tasks.append(task.id)
        await asyncio.sleep(0)
        return self.outcomes.get(
            task.id,
            TaskExecutionOutcome(task.id, TaskStatus.COMPLETED),
        )


class TaskSchedulerContractTests(unittest.IsolatedAsyncioTestCase):
    def test_protocol_is_runtime_checkable_by_shape(self):
        dispatcher = RecordingDispatcher()
        self.assertTrue(isinstance(DeterministicTaskScheduler(), TaskScheduler))
        self.assertTrue(hasattr(dispatcher, "dispatch"))

    async def test_dependency_ready_tasks_are_bounded_into_waves(self):
        dispatcher = RecordingDispatcher()
        result = await DeterministicTaskScheduler().run(
            graph=make_graph(max_parallelism=2),
            dispatcher=dispatcher,
        )

        self.assertEqual(
            tuple(wave.task_ids for wave in result.waves),
            (("task-a", "task-b"), ("task-c",)),
        )
        self.assertEqual(result.status, TaskScheduleStatus.COMPLETED)
        self.assertEqual(result.completed_task_ids, frozenset({"task-a", "task-b", "task-c"}))
        self.assertEqual(dispatcher.tasks, ["task-a", "task-b", "task-c"])

    async def test_resume_accounts_for_initially_completed_tasks_without_redispatch(self):
        dispatcher = RecordingDispatcher()
        result = await DeterministicTaskScheduler().run(
            graph=make_graph(max_parallelism=1),
            dispatcher=dispatcher,
            initial_completed_task_ids=frozenset({"task-a"}),
        )

        self.assertEqual(result.status, TaskScheduleStatus.COMPLETED)
        self.assertEqual(result.initial_completed_task_ids, frozenset({"task-a"}))
        self.assertEqual(result.completed_task_ids, frozenset({"task-a", "task-b", "task-c"}))
        self.assertEqual(
            tuple(wave.task_ids for wave in result.waves),
            (("task-b",), ("task-c",)),
        )
        self.assertEqual(dispatcher.tasks, ["task-b", "task-c"])

    async def test_dependency_is_not_released_until_predecessor_completes(self):
        dispatcher = RecordingDispatcher(
            {"task-a": TaskExecutionOutcome("task-a", TaskStatus.FAILED, "compile failed")}
        )
        result = await DeterministicTaskScheduler().run(
            graph=make_graph(max_parallelism=2),
            dispatcher=dispatcher,
        )

        self.assertEqual(result.status, TaskScheduleStatus.FAILED)
        self.assertEqual(result.stopped_task_id, "task-a")
        self.assertEqual(result.completed_task_ids, frozenset({"task-b"}))
        self.assertEqual(result.waves[0].task_ids, ("task-a", "task-b"))
        self.assertNotIn("task-c", dispatcher.tasks)

    async def test_dispatcher_must_return_terminal_outcome(self):
        with self.assertRaises(ValueError):
            TaskExecutionOutcome("task-a", TaskStatus.RUNNING)

    async def test_dispatcher_cannot_substitute_task_identity(self):
        dispatcher = RecordingDispatcher(
            {"task-a": TaskExecutionOutcome("task-other", TaskStatus.COMPLETED)}
        )
        with self.assertRaises(ValueError):
            await DeterministicTaskScheduler().run(
                graph=make_graph(max_parallelism=2),
                dispatcher=dispatcher,
            )

    async def test_wrong_dispatcher_output_fails_closed(self):
        class BadDispatcher:
            async def dispatch(self, task):
                return {"task_id": task.id, "status": "completed"}

        with self.assertRaises(ValueError):
            await DeterministicTaskScheduler().run(
                graph=make_graph(),
                dispatcher=BadDispatcher(),
            )

    async def test_cancelled_scheduler_propagates_cancellation(self):
        started = asyncio.Event()
        release = asyncio.Event()

        class BlockingDispatcher:
            async def dispatch(self, task):
                started.set()
                await release.wait()
                return TaskExecutionOutcome(task.id, TaskStatus.COMPLETED)

        scheduler_task = asyncio.create_task(
            DeterministicTaskScheduler().run(
                graph=make_graph(max_parallelism=1),
                dispatcher=BlockingDispatcher(),
            )
        )
        await started.wait()
        scheduler_task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await scheduler_task

    async def test_rejects_graph_with_running_task_state(self):
        graph = make_graph()
        running = graph.get_task("task-a").with_status(TaskStatus.RUNNING)
        invalid = TaskGraph.from_tasks(
            graph_id=graph.id,
            mission_id=graph.mission_id,
            project_id=graph.project_id,
            tasks=(running,) + tuple(
                task for task in graph.tasks if task.id != "task-a"
            ),
            max_parallelism=graph.max_parallelism,
        )
        with self.assertRaises(ValueError):
            await DeterministicTaskScheduler().run(
                graph=invalid,
                dispatcher=RecordingDispatcher(),
            )

    async def test_rejects_non_scheduler_dispatcher(self):
        with self.assertRaises(ValueError):
            await DeterministicTaskScheduler().run(
                graph=make_graph(),
                dispatcher=object(),
            )


if __name__ == "__main__":
    unittest.main()
