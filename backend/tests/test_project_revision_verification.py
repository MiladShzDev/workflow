import unittest

from agent.domain.models import Task
from agent.domain.project_revision import ProjectRevisionTargetKind, ProjectTarget
from agent.domain.project_revision_verification import (
    RevisionAwareVerificationBoundary,
    RevisionAwareVerificationError,
    RevisionVerificationStatus,
)
from agent.domain.verification import (
    VerificationEngine,
    VerificationEvidence,
    VerificationInput,
)


class RevisionAwareVerificationTests(unittest.TestCase):
    def setUp(self):
        self.target = ProjectTarget(
            project_id="project-1",
            workspace_id="workspace-1",
            kind=ProjectRevisionTargetKind.FILE,
            reference="src/app.py",
            project_version="v2",
        )
        self.task = Task(
            id="task-1",
            mission_id="mission-1",
            project_id="project-1",
            title="Build",
            description="Build project",
            acceptance_criteria=("build passes",),
        )
        self.engine = VerificationEngine()
        self.verification = self.engine.verify(
            self.task,
            VerificationInput(
                mission_id="mission-1",
                project_id="project-1",
                task_id="task-1",
                acceptance_criteria=("build passes",),
                evidence=(VerificationEvidence("build passes", True, "test"),),
            ),
        )
        self.boundary = RevisionAwareVerificationBoundary()

    def test_new_revision_verification_is_exactly_bound(self):
        record = self.boundary.admit_new_revision(
            target=self.target,
            verification=self.verification,
            project_version="v2",
            revision_id="revision-2",
        )
        self.assertIs(record.status, RevisionVerificationStatus.VERIFIED_NEW_REVISION)
        self.assertEqual(record.source_project_version, "v2")
        self.assertEqual(record.source_revision_id, "revision-2")

    def test_new_revision_target_version_mismatch_fails_closed(self):
        with self.assertRaises(RevisionAwareVerificationError):
            self.boundary.admit_new_revision(
                target=self.target,
                verification=self.verification,
                project_version="v3",
                revision_id="revision-2",
            )

    def test_old_verified_evidence_requires_explicit_preservation_rule(self):
        record = self.boundary.preserve(
            target=self.target,
            verification=self.verification,
            evidence_project_version="v1",
            evidence_revision_id="revision-1",
            current_project_version="v2",
            current_revision_id="revision-2",
        )
        self.assertIs(record.status, RevisionVerificationStatus.PRESERVED_VALID)
        self.assertIn("explicitly preserved", record.reason)

    def test_old_evidence_is_not_current_revision_evidence(self):
        record = self.boundary.preserve(
            target=self.target,
            verification=self.verification,
            evidence_project_version="v1",
            evidence_revision_id="revision-1",
            current_project_version="v2",
            current_revision_id="revision-2",
        )
        self.assertNotEqual(record.source_project_version, "v2")
        self.assertNotEqual(record.source_revision_id, "revision-2")

    def test_invalidated_evidence_is_explicit(self):
        record = self.boundary.invalidate(
            target=self.target,
            verification=self.verification,
            source_project_version="v1",
            source_revision_id="revision-1",
        )
        self.assertIs(record.status, RevisionVerificationStatus.INVALIDATED)

    def test_reverification_required_is_explicit(self):
        record = self.boundary.require_reverification(
            target=self.target,
            verification=self.verification,
            source_project_version="v1",
            source_revision_id="revision-1",
        )
        self.assertIs(record.status, RevisionVerificationStatus.REVERIFY_REQUIRED)

    def test_non_verified_evidence_cannot_be_preserved(self):
        failed = self.engine.verify(
            self.task,
            VerificationInput(
                mission_id="mission-1",
                project_id="project-1",
                task_id="task-1",
                acceptance_criteria=("build passes",),
                evidence=(VerificationEvidence("build passes", False, "test"),),
            ),
        )
        with self.assertRaises(RevisionAwareVerificationError):
            self.boundary.preserve(
                target=self.target,
                verification=failed,
                evidence_project_version="v1",
                evidence_revision_id="revision-1",
                current_project_version="v2",
                current_revision_id="revision-2",
            )

    def test_project_identity_mismatch_fails_closed(self):
        target = ProjectTarget(
            project_id="other-project",
            workspace_id="workspace-1",
            kind=ProjectRevisionTargetKind.FILE,
            reference="src/app.py",
            project_version="v2",
        )
        with self.assertRaises(RevisionAwareVerificationError):
            self.boundary.admit_new_revision(
                target=target,
                verification=self.verification,
                project_version="v2",
                revision_id="revision-2",
            )


if __name__ == "__main__":
    unittest.main()
