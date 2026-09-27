from datetime import datetime, timezone
import hashlib
import tempfile
import unittest
from pathlib import Path


from agent.domain.project_artifact import ArtifactOrigin, ArtifactOwnership, ArtifactOwnershipMetadata
from agent.domain.project_revision import ProjectChangeRequest, ProjectRevisionTargetKind, ProjectTarget
from agent.domain.project_revision_control import (
    ArtifactMutationDecision,
    ConflictOutcome,
    ConflictResolutionPolicy,
    ProjectConflictDetector,
    ProjectVersionedState,
    ProjectVersioningBoundary,
    RevisionStateFingerprint,
    UserOwnedArtifactPolicy,
)
from agent.domain.project_lifecycle import ProjectLifecycleIdentity
from agent.domain.project_artifact import (
    ArtifactManager,
    ProjectArtifact,
    ProjectArtifactKind,
)
from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


class ProjectRevisionControlTests(unittest.TestCase):
    def _request(self, base="v1", idem="idem-1"):
        return ProjectChangeRequest(
            request_id="request-1",
            project_id="project-1",
            target_kind=ProjectRevisionTargetKind.FILE,
            target_reference="src/app.py",
            requested_change="change",
            base_project_version=base,
            created_at=datetime.now(timezone.utc),
            idempotency_key=idem,
        )

    def _target(self):
        return ProjectTarget("project-1", "workspace-1", ProjectRevisionTargetKind.FILE, "src/app.py", "v1")

    def test_version_candidate_binds_parent_and_rejects_stale_or_duplicate(self):
        request = self._request()
        boundary = ProjectVersioningBoundary()
        candidate = boundary.prepare(
            request,
            current_project_version="v1",
            revision_id="revision-1",
            resulting_project_version="v2",
        )
        self.assertEqual(candidate.parent_project_version, "v1")
        self.assertEqual(candidate.resulting_project_version, "v2")
        with self.assertRaises(ValueError):
            boundary.prepare(
                request, current_project_version="v2",
                revision_id="revision-2", resulting_project_version="v3",
            )
        with self.assertRaises(ValueError):
            boundary.prepare(
                request, current_project_version="v1",
                revision_id="revision-2", resulting_project_version="v3",
                existing_idempotency_keys=("idem-1",),
            )

    def test_versioned_state_is_immutable_and_snapshot_is_canonical(self):
        state = ProjectVersionedState(
            project_id="project-1",
            workspace_id="workspace-1",
            project_version="v2",
            parent_project_version="v1",
            revision_id="revision-1",
            change_request_id="request-1",
            created_at=datetime.now(timezone.utc),
            state_snapshot=(("z", "2"), ("a", "1")),
            active_execution_lineage_id="lineage-1",
        )
        self.assertEqual(state.state_snapshot, (("a", "1"), ("z", "2")))
        with self.assertRaises(AttributeError):
            state.project_version = "v3"

    def test_user_owned_artifact_policy_is_fail_closed_for_destructive_mutation(self):
        metadata = ArtifactOwnershipMetadata(
            ownership=ArtifactOwnership.USER,
            origin=ArtifactOrigin.USER_PROVIDED,
            last_known_project_version="v1",
            last_known_fingerprint="0"*64,
            managed_by_agent=False,
        )
        artifact = ProjectArtifact(
            identity=ProjectLifecycleIdentity("project-1", "workspace-1"),
            artifact_id="a1", operation_id="op1",
            kind=ProjectArtifactKind.SOURCE, relative_path="src/app.py",
            byte_size=1, sha256="0"*64, ownership_metadata=metadata,
        )
        policy = UserOwnedArtifactPolicy()
        blocked = policy.evaluate(
            artifact, destructive=True, explicit_impact_evidence=False,
            authorization_granted=True, verification_required=True,
        )
        self.assertFalse(blocked.allowed)
        allowed = policy.evaluate(
            artifact, destructive=True, explicit_impact_evidence=True,
            authorization_granted=True, verification_required=True,
        )
        self.assertTrue(allowed.allowed)
        self.assertTrue(allowed.requires_conflict_check)

    def test_artifact_manager_registers_explicit_ownership_metadata(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "app.py").write_text("user-owned", encoding="utf-8")
            workspace = WorkspaceManager()
            workspace.set_workspace(str(root))
            manager = ArtifactManager(
                ProjectLifecycleIdentity("project-1", "workspace-1"),
                FileSystemManager(workspace),
            )
            metadata = ArtifactOwnershipMetadata(
                ownership=ArtifactOwnership.USER,
                origin=ArtifactOrigin.USER_PROVIDED,
                last_known_project_version="v1",
                last_known_fingerprint="abc123",
                managed_by_agent=False,
            )
            artifact = manager.register(
                "user-source",
                "op-1",
                ProjectArtifactKind.SOURCE,
                "app.py",
                ownership_metadata=metadata,
            )
            self.assertEqual(artifact.ownership_metadata, metadata)
            self.assertEqual(artifact.ownership_metadata.ownership, ArtifactOwnership.USER)
            self.assertEqual(artifact.sha256, hashlib.sha256(b"user-owned").hexdigest())

    def test_conflict_detector_requires_user_when_changes_diverge(self):
        target = self._target()
        base = RevisionStateFingerprint(target, "base")
        current = RevisionStateFingerprint(target, "current")
        user = RevisionStateFingerprint(target, "user")
        agent = RevisionStateFingerprint(target, "agent")
        analysis = ProjectConflictDetector().compare(
            base=base, current=current, user_change=user, agent_change=agent,
        )
        self.assertEqual(analysis.outcome, ConflictOutcome.REQUIRE_USER_DECISION)
        self.assertEqual(len(analysis.conflicts), 1)
        with self.assertRaises(ValueError):
            ConflictResolutionPolicy().resolve(analysis, user_decision=ConflictOutcome.MERGE)
        self.assertEqual(
            ConflictResolutionPolicy().resolve(analysis, user_decision=ConflictOutcome.ABORT),
            ConflictOutcome.ABORT,
        )

    def test_identical_user_and_agent_change_is_deterministic_merge(self):
        target = self._target()
        base = RevisionStateFingerprint(target, "base")
        merged = RevisionStateFingerprint(target, "merged")
        analysis = ProjectConflictDetector().compare(
            base=base, current=merged, user_change=merged, agent_change=merged,
        )
        self.assertEqual(analysis.outcome, ConflictOutcome.MERGE)
        self.assertFalse(analysis.conflicts)


if __name__ == "__main__":
    unittest.main()
