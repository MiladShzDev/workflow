from __future__ import annotations

import unittest
from dataclasses import replace
from datetime import datetime, timezone

from agent.actions.models import ActionRequest
from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.actions.write_file import WriteFileAction
from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager
from agent.domain.models import Task, TaskStatus
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_revision import ProjectRevisionTargetKind, ProjectTarget
from agent.domain.project_revision_control import ProjectVersionedState, RevisionVersionCandidate
from agent.domain.project_revision_execution_orchestration import ProjectRevisionExecutionOrchestrationBoundary
from agent.domain.project_revision_transaction import ProjectRevisionTransaction, ProjectRevisionTransactionStage
from agent.domain.operation_intent import OperationIntent
from agent.domain.operation_precondition import FilePrecondition
from agent.domain.side_effect_reconciliation import FilesystemSideEffectReconciler, EffectClassification
from agent.project.operation_intent_persistence import OperationIntentStore
from agent.project.operation_outcome_persistence import OperationOutcomeStore
from agent.side_effect_classification import SideEffectClassification
from agent.domain.project_revision_workspace_mutation import (
    ProjectRevisionWorkspaceMutationBoundary,
    ProjectRevisionWorkspaceMutationError,
    ProjectRevisionWorkspaceMutationExecutionBoundary,
)
from agent.domain.task_graph import TaskGraph
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore


class ProjectRevisionWorkspaceMutationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.target = ProjectTarget(
            project_id="project-1",
            workspace_id="workspace-1",
            kind=ProjectRevisionTargetKind.FILE,
            reference="src/app.py",
            project_version="v2",
            relative_path="src/app.py",
        )

    def _committed(self):
        candidate = RevisionVersionCandidate("revision-1", "v1", "v2", "request-1", "idem-1")
        state = ProjectVersionedState(
            project_id="project-1",
            workspace_id="workspace-1",
            project_version="v2",
            parent_project_version="v1",
            revision_id="revision-1",
            change_request_id="request-1",
            created_at=datetime.now(timezone.utc),
            state_snapshot=(("file:src/app.py", "new"),),
        )
        return ProjectRevisionTransaction(candidate, state, ProjectRevisionTransactionStage.COMMITTED)

    def _activation(self):
        task = Task("task-1", "mission-1", "project-1", "task", "task", ("ok",))
        graph = TaskGraph.from_tasks(
            graph_id="graph-1",
            mission_id="mission-1",
            project_id="project-1",
            tasks=(task,),
        )
        model = ProjectExecutionModel(
            project_id="project-1",
            plan_id="plan-1",
            phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-1",)),),
            task_graph=graph,
        )
        state = ProjectExecutionState(
            project_id="project-1",
            workspace_id="workspace-1",
            plan_id="plan-1",
            status=ProjectExecutionStatus.PAUSED,
            current_phase_id="phase-1",
            current_batch_id="batch-1",
            active_task_id=None,
            tasks=(ProjectTaskExecutionState("task-1", TaskStatus.READY),),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            project_version="v1",
            project_revision_id="revision-old",
        )
        return ProjectRevisionExecutionOrchestrationBoundary().prepare(
            committed=self._committed(),
            execution_state=state,
            execution_model=model,
        )

    def _prepare(self, actions=None, target=None, committed=None):
        return ProjectRevisionWorkspaceMutationBoundary().prepare(
            committed=committed or self._committed(),
            activation=self._activation(),
            target=target or self.target,
            actions=actions or [ActionRequest("write_file", {"path": "src/app.py", "content": "new"})],
        )

    def test_prepare_binds_canonical_workspace_mutation_to_committed_revision(self):
        plan = self._prepare()
        self.assertEqual(plan.revision_id, "revision-1")
        self.assertEqual(plan.project_version, "v2")
        self.assertEqual(plan.target, self.target)
        self.assertEqual(plan.actions[0].name, "write_file")

    def test_rejects_non_committed_revision(self):
        committed = self._committed()
        staged = ProjectRevisionTransaction(committed.candidate, committed.state, ProjectRevisionTransactionStage.STAGED)
        with self.assertRaises(ProjectRevisionWorkspaceMutationError):
            self._prepare(committed=staged)

    def test_rejects_cross_identity_target(self):
        target = ProjectTarget("project-2", "workspace-1", ProjectRevisionTargetKind.FILE, "src/app.py", "v2", "src/app.py")
        with self.assertRaises(ProjectRevisionWorkspaceMutationError):
            self._prepare(target=target)

    def test_rejects_non_mutating_action(self):
        with self.assertRaises(ProjectRevisionWorkspaceMutationError):
            self._prepare(actions=[ActionRequest("read_file", {"path": "src/app.py"})])

    def test_executes_admitted_revision_actions_then_reconciles_existing_task_graphs(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-1", "workspace-1")
            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            registry = ActionRegistry()
            registry.register(WriteFileAction(filesystem))
            executor = ActionExecutor(
                registry,
                manager,
            )

            old_task = Task(
                "task-1",
                "mission-1",
                "project-1",
                "Old title",
                "task",
                ("ok",),
            )
            new_task = Task(
                "task-1",
                "mission-1",
                "project-1",
                "New title",
                "task",
                ("ok",),
            )
            old_graph = TaskGraph.from_tasks(
                graph_id="old-graph",
                mission_id="mission-1",
                project_id="project-1",
                tasks=(old_task,),
            )
            new_graph = TaskGraph.from_tasks(
                graph_id="new-graph",
                mission_id="mission-1",
                project_id="project-1",
                tasks=(new_task,),
            )

            activation = self._activation()
            ProjectExecutionStateStore(workspace).save(activation.execution_state)
            plan = self._prepare()
            result = ProjectRevisionWorkspaceMutationExecutionBoundary().execute(
                plan=plan,
                activation=activation,
                state_store=ProjectExecutionStateStore(workspace),
                action_executor=executor,
                old_graph=old_graph,
                new_graph=new_graph,
            )

            self.assertTrue(result.success)
            self.assertEqual(
                result.actions[0].request,
                ActionRequest(
                    "write_file",
                    {"path": "src/app.py", "content": "new"},
                ),
            )
            self.assertTrue(result.actions[0].result.success)
            self.assertEqual(
                filesystem.read_file("src/app.py")["content"],
                "new",
            )
            self.assertIsNotNone(result.reconciliation)
            self.assertEqual(
                result.reconciliation.modified_task_ids,
                ("task-1",),
            )

    def test_durable_retry_skips_an_already_succeeded_workspace_mutation(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-1", "workspace-1")
            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            registry = ActionRegistry()
            registry.register(WriteFileAction(filesystem))
            executor = ActionExecutor(registry, manager)
            activation = self._activation()
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(activation.execution_state)
            plan = self._prepare()
            intent = OperationIntent.from_request(
                project_id="project-1",
                workspace_id="workspace-1",
                task_id="task-1",
                plan_id="plan-1",
                plan_revision_id="revision-1",
                execution_lineage_id=activation.execution_lineage_id,
                operation_id="revision-1-action-0",
                request=plan.actions[0],
                attempt=0,
            )
            intent_store = OperationIntentStore(workspace.root_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.root_path / "operation-outcomes.json")
            boundary = ProjectRevisionWorkspaceMutationExecutionBoundary()

            first = boundary.execute_durable(
                plan=plan,
                activation=activation,
                state_store=state_store,
                action_executor=executor,
                operation_intents=(intent,),
                intent_store=intent_store,
                outcome_store=outcome_store,
            )
            self.assertTrue(first.success)
            self.assertEqual(first.actions[0].result.success, True)

            registry_without_write = ActionRegistry()
            second_executor = ActionExecutor(registry_without_write, manager)
            second = boundary.execute_durable(
                plan=plan,
                activation=activation,
                state_store=state_store,
                action_executor=second_executor,
                operation_intents=(intent,),
                intent_store=intent_store,
                outcome_store=outcome_store,
            )
            self.assertTrue(second.success)
            self.assertTrue(second.actions[0].result.success)
            self.assertTrue(second.actions[0].result.data["recovered"])
            self.assertEqual(
                outcome_store.load(intent.operation_id, intent.attempt).status.value,
                "SUCCEEDED",
            )

    def test_durable_retry_fails_closed_for_unresolved_operation_outcome(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-1", "workspace-1")
            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            registry = ActionRegistry()
            registry.register(WriteFileAction(filesystem))
            executor = ActionExecutor(registry, manager)
            activation = self._activation()
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(activation.execution_state)
            plan = self._prepare()
            intent = OperationIntent.from_request(
                project_id="project-1",
                workspace_id="workspace-1",
                task_id="task-1",
                plan_id="plan-1",
                plan_revision_id="revision-1",
                execution_lineage_id=activation.execution_lineage_id,
                operation_id="revision-1-action-unresolved",
                request=plan.actions[0],
                attempt=0,
            )
            intent_store = OperationIntentStore(workspace.root_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.root_path / "operation-outcomes.json")
            intent_store.record_intent(intent)
            outcome_store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            outcome_store.mark_in_progress(intent)

            with self.assertRaises(ProjectRevisionWorkspaceMutationError):
                ProjectRevisionWorkspaceMutationExecutionBoundary().execute_durable(
                    plan=plan,
                    activation=activation,
                    state_store=state_store,
                    action_executor=executor,
                    operation_intents=(intent,),
                    intent_store=intent_store,
                    outcome_store=outcome_store,
                )
            self.assertFalse((workspace.root_path / "src" / "app.py").exists())

    def test_reconciles_in_progress_filesystem_outcome_without_reexecuting(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-1", "workspace-1")
            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            activation = self._activation()
            state_store = ProjectExecutionStateStore(workspace)
            state_store.save(activation.execution_state)
            plan = self._prepare()
            intent = OperationIntent.from_request(
                project_id="project-1",
                workspace_id="workspace-1",
                task_id="task-1",
                plan_id="plan-1",
                plan_revision_id="revision-1",
                execution_lineage_id=activation.execution_lineage_id,
                operation_id="revision-1-action-reconcile",
                request=plan.actions[0],
                attempt=0,
            )
            intent = replace(intent, filesystem_precondition=FilePrecondition(existed=False))
            intent_store = OperationIntentStore(workspace.root_path / "operation-intents.json")
            outcome_store = OperationOutcomeStore(workspace.root_path / "operation-outcomes.json")
            intent_store.record_intent(intent)
            outcome_store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            outcome_store.mark_in_progress(intent)
            (workspace.root_path / "src").mkdir()
            (workspace.root_path / "src" / "app.py").write_text("new", encoding="utf-8")

            result = ProjectRevisionWorkspaceMutationExecutionBoundary().reconcile_durable_outcome(
                intent=intent,
                outcome_store=outcome_store,
                reconciler=FilesystemSideEffectReconciler(filesystem),
            )

            self.assertEqual(result.effect, EffectClassification.EFFECT_PRESENT)
            self.assertEqual(
                outcome_store.load(intent.operation_id, intent.attempt).status.value,
                "SUCCEEDED",
            )
            self.assertEqual(
                (workspace.root_path / "src" / "app.py").read_text(encoding="utf-8"),
                "new",
            )

    def test_reconciliation_absent_resolves_durable_outcome_to_failed(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-1", "workspace-1")
            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            plan = self._prepare()
            activation = self._activation()
            intent = OperationIntent.from_request(
                project_id="project-1",
                workspace_id="workspace-1",
                task_id="task-1",
                plan_id="plan-1",
                plan_revision_id="revision-1",
                execution_lineage_id=activation.execution_lineage_id,
                operation_id="revision-1-action-absent",
                request=plan.actions[0],
                attempt=0,
            )
            intent = replace(intent, filesystem_precondition=FilePrecondition(existed=False))
            outcome_store = OperationOutcomeStore(workspace.root_path / "operation-outcomes.json")
            outcome_store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            outcome_store.mark_in_progress(intent)

            result = ProjectRevisionWorkspaceMutationExecutionBoundary().reconcile_durable_outcome(
                intent=intent,
                outcome_store=outcome_store,
                reconciler=FilesystemSideEffectReconciler(filesystem),
            )

            self.assertEqual(result.effect, EffectClassification.EFFECT_ABSENT)
            resolved = outcome_store.load(intent.operation_id, intent.attempt)
            self.assertIsNotNone(resolved)
            self.assertEqual(resolved.status.value, "FAILED")
            self.assertEqual(resolved.reason, "target_remains_absent")

    def test_reconciliation_unknown_keeps_durable_outcome_unknown(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-1", "workspace-1")
            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            plan = self._prepare()
            activation = self._activation()
            intent = OperationIntent.from_request(
                project_id="project-1",
                workspace_id="workspace-1",
                task_id="task-1",
                plan_id="plan-1",
                plan_revision_id="revision-1",
                execution_lineage_id=activation.execution_lineage_id,
                operation_id="revision-1-action-ambiguous",
                request=plan.actions[0],
                attempt=0,
            )
            intent = replace(intent, filesystem_precondition=FilePrecondition(existed=False))
            outcome_store = OperationOutcomeStore(workspace.root_path / "operation-outcomes.json")
            outcome_store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            outcome_store.mark_in_progress(intent)
            (workspace.root_path / "src").mkdir()
            (workspace.root_path / "src" / "app.py").write_text("different", encoding="utf-8")

            result = ProjectRevisionWorkspaceMutationExecutionBoundary().reconcile_durable_outcome(
                intent=intent,
                outcome_store=outcome_store,
                reconciler=FilesystemSideEffectReconciler(filesystem),
            )

            self.assertEqual(result.effect, EffectClassification.EFFECT_UNKNOWN)
            resolved = outcome_store.load(intent.operation_id, intent.attempt)
            self.assertIsNotNone(resolved)
            self.assertEqual(resolved.status.value, "UNKNOWN")

    def test_reconciliation_fails_closed_without_durable_filesystem_precondition(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-1", "workspace-1")
            activation = self._activation()
            plan = self._prepare()
            intent = OperationIntent.from_request(
                project_id="project-1",
                workspace_id="workspace-1",
                task_id="task-1",
                plan_id="plan-1",
                plan_revision_id="revision-1",
                execution_lineage_id=activation.execution_lineage_id,
                operation_id="revision-1-action-no-precondition",
                request=plan.actions[0],
                attempt=0,
            )
            outcome_store = OperationOutcomeStore(workspace.root_path / "operation-outcomes.json")
            outcome_store.ensure_not_started(
                intent=intent,
                classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            )
            outcome_store.mark_in_progress(intent)

            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            with self.assertRaises(ProjectRevisionWorkspaceMutationError):
                ProjectRevisionWorkspaceMutationExecutionBoundary().reconcile_durable_outcome(
                    intent=intent,
                    outcome_store=outcome_store,
                    reconciler=FilesystemSideEffectReconciler(filesystem),
                )

    def test_stops_before_reconciliation_when_existing_action_execution_fails(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-1", "workspace-1")
            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            registry = ActionRegistry()
            executor = ActionExecutor(registry, manager)

            task = Task(
                "task-1",
                "mission-1",
                "project-1",
                "task",
                "task",
                ("ok",),
            )
            graph = TaskGraph.from_tasks(
                graph_id="graph-1",
                mission_id="mission-1",
                project_id="project-1",
                tasks=(task,),
            )

            activation = self._activation()
            ProjectExecutionStateStore(workspace).save(activation.execution_state)
            result = ProjectRevisionWorkspaceMutationExecutionBoundary().execute(
                plan=self._prepare(),
                activation=activation,
                state_store=ProjectExecutionStateStore(workspace),
                action_executor=executor,
                old_graph=graph,
                new_graph=graph,
            )

            self.assertFalse(result.success)
            self.assertIsNone(result.reconciliation)
            self.assertEqual(len(result.actions), 1)
            self.assertFalse(result.actions[0].result.success)

    def test_rejects_stale_activation_before_any_workspace_mutation(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-1", "workspace-1")
            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            registry = ActionRegistry()
            registry.register(WriteFileAction(filesystem))
            executor = ActionExecutor(registry, manager)
            activation = self._activation()
            store = ProjectExecutionStateStore(workspace)
            store.save(activation.execution_state)
            plan = self._prepare()

            stale = ProjectExecutionState(
                project_id="project-1",
                workspace_id="workspace-1",
                plan_id="plan-1",
                status=ProjectExecutionStatus.PAUSED,
                current_phase_id="phase-1",
                current_batch_id="batch-1",
                active_task_id=None,
                tasks=activation.execution_state.tasks,
                verification_status=activation.execution_state.verification_status,
                project_version="v3",
                project_revision_id="revision-newer",
            )
            store.save(stale)

            with self.assertRaises(ProjectRevisionWorkspaceMutationError):
                ProjectRevisionWorkspaceMutationExecutionBoundary().execute(
                    plan=plan,
                    activation=activation,
                    state_store=store,
                    action_executor=executor,
                )
            self.assertFalse((workspace.root_path / "src" / "app.py").exists())

    def test_requires_durable_activation_before_any_workspace_mutation(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            workspace = WorkspaceManager(
                project_workspaces_root=Path(directory)
            ).create_project_workspace("project-1", "workspace-1")
            manager = WorkspaceManager(project_workspaces_root=Path(directory))
            manager.set_workspace(str(workspace.root_path))
            filesystem = FileSystemManager(manager)
            registry = ActionRegistry()
            registry.register(WriteFileAction(filesystem))
            executor = ActionExecutor(registry, manager)
            activation = self._activation()
            plan = self._prepare()
            store = ProjectExecutionStateStore(workspace)

            with self.assertRaises(ProjectRevisionWorkspaceMutationError):
                ProjectRevisionWorkspaceMutationExecutionBoundary().execute(
                    plan=plan,
                    activation=activation,
                    state_store=store,
                    action_executor=executor,
                )
            self.assertFalse((workspace.root_path / "src" / "app.py").exists())

    def test_rejects_malformed_action(self):
        with self.assertRaises(ProjectRevisionWorkspaceMutationError):
            self._prepare(actions=[ActionRequest("write_file", {"path": "src/app.py", "content": "x", "unexpected": True})])


if __name__ == "__main__":
    unittest.main()
