from __future__ import annotations

import asyncio
import unittest
from types import SimpleNamespace

from agent.core.request_state import RequestStateManager
from agent.task_runner import TaskRunner


class _Materializer:
    def __init__(self, status="planning_review_required"):
        self.status = status

    def lifecycle_status(self, project_id):
        return self.status

    def reconcile_workspace_files(self, project_id):
        return SimpleNamespace(
            plan=SimpleNamespace(project=SimpleNamespace(id=project_id, workspace_id="workspace-test"), plan_id="plan-test", task_graph=SimpleNamespace(tasks=())),
            routing_requirements=None,
            execution_model=None,
        )

    def set_lifecycle_status(self, project_id, status):
        self.status = status


class _ExecutionApplication:
    def __init__(self, *, block=False, fail=False):
        self.started = asyncio.Event()
        self.release = asyncio.Event()
        self.block = block
        self.fail = fail
        self.calls = 0

    async def run(self, **kwargs):
        self.calls += 1
        self.started.set()
        if self.block:
            await self.release.wait()
        if self.fail:
            raise RuntimeError("simulated execution failure")
        state = SimpleNamespace(
            status=SimpleNamespace(value="completed"),
            verification_status=SimpleNamespace(value="verified"),
            verification_reason=None,
            plan_id="plan-test",
            project_id="project-test",
            workspace_id="workspace-test",
            recovery_attempts=0,
            replan_attempts=0,
            tasks=(),
        )
        return SimpleNamespace(execution=SimpleNamespace(state=state))


def _runner(execution):
    return TaskRunner(
        workspace_manager=None,
        orchestrator=None,
        planner=None,
        request_worker=None,
        context=None,
        request_manager=RequestStateManager(),
        project_execution_application=execution,
        project_control_plane_materializer=_Materializer(),
    )


class TaskRunnerResumeGuardTests(unittest.IsolatedAsyncioTestCase):
    async def test_second_resume_is_rejected_while_first_is_running(self):
        execution = _ExecutionApplication(block=True)
        runner = _runner(execution)

        first = runner.resume_project("project-test")
        self.assertTrue(first["success"])
        await execution.started.wait()

        second = runner.resume_project("project-test")
        self.assertFalse(second["success"])
        self.assertEqual(second["status"], "conflict")
        self.assertIn("already queued or running", second["message"])
        self.assertEqual(execution.calls, 1)

        execution.release.set()
        await asyncio.gather(*tuple(runner._background_runs))
        self.assertNotIn("project-test", runner._project_resume_pending)

    async def test_interrupted_building_and_verifying_states_can_be_resumed(self):
        for interrupted_status in ("building", "verifying"):
            with self.subTest(status=interrupted_status):
                execution = _ExecutionApplication()
                runner = TaskRunner(
                    workspace_manager=None,
                    orchestrator=None,
                    planner=None,
                    request_worker=None,
                    context=None,
                    request_manager=RequestStateManager(),
                    project_execution_application=execution,
                    project_control_plane_materializer=_Materializer(
                        status=interrupted_status
                    ),
                )

                result = runner.resume_project("project-test")
                self.assertTrue(result["success"])
                self.assertEqual(result["status"], "queued")
                await asyncio.gather(*tuple(runner._background_runs))

                state = runner.request_manager.get(result["id"])
                self.assertEqual(state["status"], "completed")
                self.assertEqual(execution.calls, 1)
                self.assertEqual(runner.project_control_plane_materializer.status, "completed")
                self.assertNotIn("project-test", runner._project_resume_pending)

    async def test_reservation_is_released_after_worker_failure(self):
        execution = _ExecutionApplication(fail=True)
        runner = _runner(execution)

        first = runner.resume_project("project-test")
        self.assertTrue(first["success"])
        await asyncio.gather(*tuple(runner._background_runs))

        first_state = runner.request_manager.get(first["id"])
        self.assertEqual(first_state["status"], "failed")
        self.assertNotIn("project-test", runner._project_resume_pending)

        second = runner.resume_project("project-test")
        self.assertTrue(second["success"])
        self.assertEqual(second["status"], "queued")
        await asyncio.gather(*tuple(runner._background_runs))
        self.assertEqual(execution.calls, 2)
        self.assertNotIn("project-test", runner._project_resume_pending)


if __name__ == "__main__":
    unittest.main()
