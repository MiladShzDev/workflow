from datetime import datetime, timezone
import unittest

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_execution_state import ProjectExecutionState, ProjectExecutionStatus, ProjectExecutionVerificationStatus, ProjectTaskExecutionState
from agent.domain.project_revision import ProjectChangeRequest, ProjectRevisionTargetKind
from agent.domain.project_revision_control import ProjectVersionedState, ProjectVersioningBoundary
from agent.domain.project_revision_execution_orchestration import ProjectRevisionExecutionOrchestrationBoundary, ProjectRevisionExecutionOrchestrationError
from agent.domain.project_revision_transaction import ProjectRevisionTransactionBoundary


class ProjectRevisionExecutionOrchestrationTests(unittest.TestCase):
    def setUp(self):
        project = Project(id="project-1", name="Demo", workspace_id="workspace-1")
        mission = Mission(id="mission-1", project_id=project.id, title="Build", objective="Build", acceptance_criteria=("works",))
        task = Task("task-a", mission.id, project.id, "A", "A", ("A",))
        plan = ProjectPlan.from_tasks(plan_id="plan-1", mission=mission, project=project, tasks=(task,))
        self.model = ProjectExecutionModel.from_project_plan(
            plan=plan, phases=(ProjectPhase("phase-1", 1, ("batch-1",)),),
            batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-a",)),),
        )
        self.state = ProjectExecutionState(
            project_id=project.id, workspace_id=project.workspace_id, plan_id="plan-1",
            status=ProjectExecutionStatus.PAUSED, current_phase_id="phase-1", current_batch_id="batch-1",
            active_task_id=None, tasks=(ProjectTaskExecutionState("task-a", TaskStatus.PENDING),),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            project_version="v1", project_revision_id="revision-v1",
        )
        request = ProjectChangeRequest(
            request_id="request-1", project_id=project.id, target_kind=ProjectRevisionTargetKind.FILE,
            target_reference="src/app.py", requested_change="change", base_project_version="v1",
            created_at=datetime.now(timezone.utc), idempotency_key="idem-1",
        )
        candidate = ProjectVersioningBoundary().prepare(request, current_project_version="v1", revision_id="revision-v2", resulting_project_version="v2")
        revision_state = ProjectVersionedState(
            project_id=project.id, workspace_id=project.workspace_id, project_version="v2",
            parent_project_version="v1", revision_id="revision-v2", change_request_id="request-1",
            created_at=datetime.now(timezone.utc), state_snapshot=(("file:src/app.py", "new"),),
            active_execution_lineage_id=self.state.execution_lineage_id,
        )
        tx = ProjectRevisionTransactionBoundary()
        self.committed = tx.commit(tx.verify(tx.apply(tx.stage(candidate, revision_state))))
        self.boundary = ProjectRevisionExecutionOrchestrationBoundary()

    def test_prepare_binds_exact_committed_revision(self):
        activation = self.boundary.prepare(committed=self.committed, execution_state=self.state, execution_model=self.model)
        self.assertEqual(activation.project_version, "v2")
        self.assertEqual(activation.revision_id, "revision-v2")
        self.assertEqual(activation.execution_state.project_version, "v2")
        self.assertEqual(activation.execution_state.project_revision_id, "revision-v2")
        self.assertEqual(activation.execution_state.execution_lineage_id, self.state.execution_lineage_id)

    def test_prepare_is_side_effect_free(self):
        self.boundary.prepare(committed=self.committed, execution_state=self.state, execution_model=self.model)
        self.assertEqual(self.state.project_version, "v1")
        self.assertEqual(self.state.project_revision_id, "revision-v1")

    def test_noncommitted_revision_is_rejected(self):
        tx = ProjectRevisionTransactionBoundary()
        applied = tx.apply(tx.stage(self.committed.candidate, self.committed.state))
        with self.assertRaises(ProjectRevisionExecutionOrchestrationError):
            self.boundary.prepare(committed=applied, execution_state=self.state, execution_model=self.model)

    def test_running_execution_is_rejected(self):
        running = ProjectExecutionState(
            project_id=self.state.project_id, workspace_id=self.state.workspace_id, plan_id=self.state.plan_id,
            status=ProjectExecutionStatus.RUNNING, current_phase_id="phase-1", current_batch_id="batch-1",
            active_task_id="task-a", tasks=(ProjectTaskExecutionState("task-a", TaskStatus.RUNNING),),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            project_version="v1", project_revision_id="revision-v1",
        )
        with self.assertRaises(ProjectRevisionExecutionOrchestrationError):
            self.boundary.prepare(committed=self.committed, execution_state=running, execution_model=self.model)

    def test_stale_parent_version_is_rejected(self):
        stale = ProjectExecutionState(
            project_id=self.state.project_id, workspace_id=self.state.workspace_id, plan_id=self.state.plan_id,
            status=ProjectExecutionStatus.PAUSED, current_phase_id="phase-1", current_batch_id="batch-1",
            active_task_id=None, tasks=(ProjectTaskExecutionState("task-a", TaskStatus.PENDING),),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            project_version="other-version", project_revision_id="revision-other",
        )
        with self.assertRaises(ProjectRevisionExecutionOrchestrationError):
            self.boundary.prepare(committed=self.committed, execution_state=stale, execution_model=self.model)

    def test_model_mismatch_is_rejected(self):
        other = Task("task-b", "mission-1", self.state.project_id, "B", "B", ("B",))
        project = Project(id=self.state.project_id, name="Demo", workspace_id=self.state.workspace_id)
        mission = Mission(id="mission-1", project_id=project.id, title="Build", objective="Build", acceptance_criteria=("works",))
        plan = ProjectPlan.from_tasks(plan_id="plan-1", mission=mission, project=project, tasks=(other,))
        model = ProjectExecutionModel.from_project_plan(plan=plan, phases=(ProjectPhase("phase-1", 1, ("batch-1",)),), batches=(ProjectBatch("batch-1", "phase-1", 1, ("task-b",)),))
        with self.assertRaises(ProjectRevisionExecutionOrchestrationError):
            self.boundary.prepare(committed=self.committed, execution_state=self.state, execution_model=model)

    def test_cross_identity_is_rejected(self):
        other = ProjectExecutionState(
            project_id="project-2", workspace_id=self.state.workspace_id, plan_id="plan-1",
            status=ProjectExecutionStatus.PAUSED, current_phase_id="phase-1", current_batch_id="batch-1",
            active_task_id=None, tasks=(ProjectTaskExecutionState("task-a", TaskStatus.PENDING),),
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            project_version="v1", project_revision_id="revision-v1",
        )
        with self.assertRaises(ProjectRevisionExecutionOrchestrationError):
            self.boundary.prepare(committed=self.committed, execution_state=other, execution_model=self.model)


if __name__ == "__main__":
    unittest.main()
