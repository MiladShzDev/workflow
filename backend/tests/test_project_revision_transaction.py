from datetime import datetime, timezone
import unittest

from agent.domain.project_revision import (
    ProjectChangeRequest,
    ProjectRevisionTargetKind,
)
from agent.domain.project_revision_control import (
    ProjectVersionedState,
    ProjectVersioningBoundary,
)
from agent.domain.project_revision_transaction import (
    ProjectRevisionTransactionBoundary,
    ProjectRevisionTransactionStage,
)


class ProjectRevisionTransactionTests(unittest.TestCase):
    def _candidate(self):
        request = ProjectChangeRequest(
            request_id="request-1",
            project_id="project-1",
            target_kind=ProjectRevisionTargetKind.FILE,
            target_reference="src/app.py",
            requested_change="change",
            base_project_version="v1",
            created_at=datetime.now(timezone.utc),
            idempotency_key="idem-1",
        )
        return ProjectVersioningBoundary().prepare(
            request,
            current_project_version="v1",
            revision_id="revision-1",
            resulting_project_version="v2",
        )

    def _state(self, candidate):
        return ProjectVersionedState(
            project_id="project-1",
            workspace_id="workspace-1",
            project_version=candidate.resulting_project_version,
            parent_project_version=candidate.parent_project_version,
            revision_id=candidate.revision_id,
            change_request_id=candidate.change_request_id,
            created_at=datetime.now(timezone.utc),
            state_snapshot=(("file:src/app.py", "new"),),
        )

    def test_transaction_requires_stage_apply_verify_commit_order(self):
        candidate = self._candidate()
        state = self._state(candidate)
        boundary = ProjectRevisionTransactionBoundary()

        staged = boundary.stage(candidate, state)
        self.assertEqual(staged.stage, ProjectRevisionTransactionStage.STAGED)

        with self.assertRaises(ValueError):
            boundary.verify(staged)

        applied = boundary.apply(staged)
        verified = boundary.verify(applied)
        committed = boundary.commit(verified)

        self.assertEqual(committed.stage, ProjectRevisionTransactionStage.COMMITTED)
        with self.assertRaises(ValueError):
            boundary.commit(applied)

    def test_abort_is_terminal_and_cannot_abort_committed_revision(self):
        candidate = self._candidate()
        state = self._state(candidate)
        boundary = ProjectRevisionTransactionBoundary()

        aborted = boundary.abort(boundary.stage(candidate, state))
        self.assertEqual(aborted.stage, ProjectRevisionTransactionStage.ABORTED)
        self.assertIs(boundary.abort(aborted), aborted)

        committed = boundary.commit(boundary.verify(boundary.apply(boundary.stage(candidate, state))))
        with self.assertRaises(ValueError):
            boundary.abort(committed)


if __name__ == "__main__":
    unittest.main()
