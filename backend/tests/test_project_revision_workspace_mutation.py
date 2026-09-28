from __future__ import annotations

import unittest
from datetime import datetime, timezone

from agent.actions.models import ActionRequest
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
from agent.domain.project_revision_workspace_mutation import (
    ProjectRevisionWorkspaceMutationBoundary,
    ProjectRevisionWorkspaceMutationError,
)
from agent.domain.task_graph import TaskGraph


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

    def test_rejects_malformed_action(self):
        with self.assertRaises(ProjectRevisionWorkspaceMutationError):
            self._prepare(actions=[ActionRequest("write_file", {"path": "src/app.py", "content": "x", "unexpected": True})])


if __name__ == "__main__":
    unittest.main()
