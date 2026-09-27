from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.project_executable_operation import ProjectExecutableOperationKind
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.providers.models import ProviderDefinition, ProviderType
from agent.runtime.project_execution_application import ProjectExecutionApplicationBoundary
from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.workspace import WorkspaceManager
from agent.process_manager import ProcessManager, ProcessResult



class _CrashOnceProcessManager(ProcessManager):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def run(self, executable, arguments, cwd, timeout):
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("simulated process crash after durable IN_PROGRESS")
        return ProcessResult(False, "unexpected execution after crash recovery", "", "", 1)


class _CountingProcessManager(ProcessManager):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def run(self, executable, arguments, cwd, timeout):
        self.calls += 1
        return ProcessResult(True, "unexpected duplicate execution", "", "", 0)


class ProjectExecutionApplicationBoundaryTests(unittest.TestCase):
    def make_plan(self, task_count: int = 5) -> ProjectPlan:
        mission = Mission(
            id="mission-production",
            project_id="project-production",
            title="Flutter counter project",
            objective="Create and run a Flutter counter project.",
            acceptance_criteria=("complete",),
            status=MissionStatus.ACTIVE,
        )
        project = Project(
            id="project-production",
            name="counter",
            workspace_id="workspace-production",
        )
        tasks = []
        previous = None
        titles = (
            "Create Flutter project",
            "Verify Flutter project",
            "Open Android Studio",
            "Run Flutter application",
            "Verify application run",
        )
        for index in range(task_count):
            task = Task(
                id=f"task-{index}",
                mission_id=mission.id,
                project_id=project.id,
                title=titles[index],
                description=titles[index],
                acceptance_criteria=("complete",),
                depends_on=() if previous is None else (previous,),
            )
            tasks.append(task)
            previous = task.id
        return ProjectPlan.from_tasks(
            plan_id="plan-production",
            mission=mission,
            project=project,
            tasks=tuple(tasks),
        )

    def test_model_is_materialized_deterministically_from_admitted_plan(self):
        plan = self.make_plan()
        model = ProjectExecutionApplicationBoundary._model_from_plan(plan)

        self.assertIsInstance(model, ProjectExecutionModel)
        self.assertEqual(model.plan_id, plan.plan_id)
        self.assertEqual(model.project_id, plan.project.id)
        self.assertEqual(
            tuple(batch.task_ids[0] for batch in model.batches),
            plan.task_graph.topological_order(),
        )
        self.assertEqual(len(model.phases), 5)
        self.assertEqual(len(model.batches), 5)

    def test_supported_workflow_has_explicit_operation_binding(self):
        plan = self.make_plan()
        model = ProjectExecutionApplicationBoundary._model_from_plan(plan)
        kinds = ProjectExecutionApplicationBoundary._operation_kinds(model)

        self.assertEqual(
            tuple(kinds[task_id] for task_id in model.task_graph.topological_order()),
            (
                ProjectExecutableOperationKind.PROJECT_BOOTSTRAP,
                ProjectExecutableOperationKind.PROJECT_VERIFICATION,
                ProjectExecutableOperationKind.IDE_OPEN,
                ProjectExecutableOperationKind.APPLICATION_RUN,
                ProjectExecutableOperationKind.TEST_VERIFICATION,
            ),
        )

    def test_unsupported_task_graph_fails_closed(self):
        plan = self.make_plan(task_count=1)
        model = ProjectExecutionApplicationBoundary._model_from_plan(plan)

        with self.assertRaisesRegex(ValueError, "five-task workflow"):
            ProjectExecutionApplicationBoundary._operation_kinds(model)


    def test_production_process_recreation_fails_closed_on_unknown_operation(self):
        plan = self.make_plan()
        with tempfile.TemporaryDirectory() as directory:
            workspace_manager = WorkspaceManager(project_workspaces_root=Path(directory))
            workspace_manager.create_project_workspace(
                plan.project.id,
                plan.project.workspace_id,
            )
            registry = self._registry(
                ProviderDefinition(
                    id="provider-production",
                    display_name="Production",
                    provider_type=ProviderType.WEB,
                    capabilities=("coding",),
                )
            )
            first_process_manager = _CrashOnceProcessManager()
            first_boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=first_process_manager,
                provider_registry=registry,
            )
            first = asyncio.run(
                first_boundary.run(plan=plan, request_id="production-crash-1")
            )
            self.assertEqual(first.execution.scheduling.status.value, "blocked")
            self.assertEqual(first.execution.state.status.value, "blocked")
            self.assertEqual(first.execution.state.active_task_id, None)
            self.assertEqual(first_process_manager.calls, 1)

            second_process_manager = _CountingProcessManager()
            second_boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=second_process_manager,
                provider_registry=registry,
            )
            second = asyncio.run(
                second_boundary.run(plan=plan, request_id="production-crash-2")
            )
            self.assertEqual(second.execution.scheduling.status.value, "blocked")
            self.assertEqual(second.execution.state.status.value, "blocked")
            self.assertEqual(second_process_manager.calls, 0)
            self.assertEqual(second.execution.state.active_task_id, None)

    def test_provider_profile_does_not_invent_capabilities(self):
        workspace_manager = WorkspaceManager()
        boundary = ProjectExecutionApplicationBoundary(
            workspace_manager=workspace_manager,
            process_manager=ProcessManager(),
            provider_registry=self._registry(
                ProviderDefinition(
                    id="provider-empty",
                    display_name="Empty",
                    provider_type=ProviderType.WEB,
                    capabilities=(),
                )
            ),
        )

        self.assertEqual(boundary._profiles()["provider-empty"].capabilities, ())

    @staticmethod
    def _registry(*providers):
        from agent.providers.registry import ProviderRegistry

        registry = ProviderRegistry()
        for provider in providers:
            registry.add(provider)
        return registry


if __name__ == "__main__":
    unittest.main()
