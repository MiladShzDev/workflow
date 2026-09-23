from __future__ import annotations

import unittest

from agent.domain.models import Project, Task
from agent.domain.project_execution_model import (
    ProjectBatch,
    ProjectExecutionModel,
    ProjectPhase,
)
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.task_graph import TaskGraph


def _model() -> ProjectExecutionModel:
    project = Project(
        id="project-1",
        name="Example",
        workspace_id="workspace-1",
    )
    tasks = (
        Task(
            id="task-2",
            mission_id="mission-1",
            project_id=project.id,
            title="Verify",
            description="Verify the project",
            acceptance_criteria=("verified",),
            depends_on=("task-1",),
        ),
        Task(
            id="task-1",
            mission_id="mission-1",
            project_id=project.id,
            title="Build",
            description="Build the project",
            acceptance_criteria=("built",),
        ),
    )
    graph = TaskGraph.from_tasks(
        graph_id="graph-1",
        mission_id="mission-1",
        project_id=project.id,
        tasks=tasks,
        max_parallelism=1,
    )
    return ProjectExecutionModel(
        plan_id="plan-1",
        project_id=project.id,
        task_graph=graph,
        phases=(
            ProjectPhase(id="phase-1", order=1, batch_ids=("batch-1",)),
        ),
        batches=(
            ProjectBatch(
                id="batch-1",
                phase_id="phase-1",
                order=1,
                task_ids=("task-1", "task-2"),
            ),
        ),
    )


class ProjectExecutableOperationBindingTests(unittest.TestCase):
    def test_requires_exact_task_coverage(self) -> None:
        model = _model()
        with self.assertRaisesRegex(ValueError, "missing task ids"):
            ProjectExecutableOperationBinding.from_model(
                model=model,
                workspace_id="workspace-1",
                operation_kinds={
                    "task-1": ProjectExecutableOperationKind.ACTION_EXECUTION,
                },
            )

    def test_rejects_unknown_task_ids(self) -> None:
        model = _model()
        with self.assertRaisesRegex(ValueError, "unknown task ids"):
            ProjectExecutableOperationBinding.from_model(
                model=model,
                workspace_id="workspace-1",
                operation_kinds={
                    "task-1": ProjectExecutableOperationKind.ACTION_EXECUTION,
                    "task-2": ProjectExecutableOperationKind.PROJECT_VERIFICATION,
                    "task-3": ProjectExecutableOperationKind.TEST_VERIFICATION,
                },
            )

    def test_materializes_deterministic_typed_bindings(self) -> None:
        model = _model()
        binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id="workspace-1",
            operation_kinds={
                "task-2": ProjectExecutableOperationKind.PROJECT_VERIFICATION,
                "task-1": ProjectExecutableOperationKind.ACTION_EXECUTION,
            },
        )
        self.assertEqual(
            ("task-1", "task-2"),
            tuple(operation.task_id for operation in binding.operations),
        )
        self.assertEqual(
            ProjectExecutableOperationKind.ACTION_EXECUTION,
            binding.resolve(model.task_graph.get_task("task-1")).kind,
        )
        self.assertTrue(binding.matches_model(model, "workspace-1"))

    def test_rejects_identity_mismatch(self) -> None:
        model = _model()
        binding = ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id="workspace-1",
            operation_kinds={
                "task-1": ProjectExecutableOperationKind.ACTION_EXECUTION,
                "task-2": ProjectExecutableOperationKind.PROJECT_VERIFICATION,
            },
        )
        wrong_task = Task(
            id="task-2",
            mission_id="mission-1",
            project_id="other-project",
            title="Verify",
            description="Verify",
            acceptance_criteria=("verified",),
        )
        with self.assertRaisesRegex(ValueError, "project_id"):
            binding.resolve(wrong_task)

    def test_operation_kind_must_be_typed(self) -> None:
        model = _model()
        with self.assertRaisesRegex(ValueError, "ProjectExecutableOperationKind"):
            ProjectExecutableOperationBinding.from_model(
                model=model,
                workspace_id="workspace-1",
                operation_kinds={
                    "task-1": "action_execution",
                    "task-2": ProjectExecutableOperationKind.PROJECT_VERIFICATION,
                },
            )


if __name__ == "__main__":
    unittest.main()
