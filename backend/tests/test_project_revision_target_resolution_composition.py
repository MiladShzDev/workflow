from __future__ import annotations

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from agent.domain.models import Mission, Project, Task
from agent.domain.project_artifact import ArtifactManager
from agent.domain.project_execution_model import (
    ProjectBatch,
    ProjectExecutionModel,
    ProjectPhase,
)
from agent.domain.project_lifecycle import ProjectLifecycleIdentity
from agent.domain.project_revision import (
    ProjectChangeRequest,
    ProjectRevisionTargetKind,
    TargetResolutionStatus,
)
from agent.domain.task_graph import TaskGraph
from agent.domain.verification import VerificationResult
from agent.filesystem import FileSystemManager
from agent.project.project_revision_target_resolution_composition import (
    ProjectRevisionTargetResolutionComposition,
)
from agent.workspace import WorkspaceManager


class ProjectRevisionTargetResolutionCompositionTests(unittest.TestCase):
    def _composition(self):
        root = Path(tempfile.mkdtemp())
        workspace = WorkspaceManager()
        workspace.set_workspace(str(root))
        project = Project(id="project-1", name="Project", workspace_id="workspace-1")
        mission = Mission(
            id="mission-1",
            project_id=project.id,
            title="Mission",
            objective="Objective",
            acceptance_criteria=("done",),
        )
        task = Task(
            id="task-1",
            mission_id=mission.id,
            project_id=project.id,
            title="Task",
            description="Task",
            acceptance_criteria=("done",),
        )
        graph = TaskGraph.from_tasks(
            graph_id="graph-1",
            mission_id=mission.id,
            project_id=project.id,
            tasks=(task,),
        )
        execution_model = ProjectExecutionModel(
            plan_id="plan-1",
            project_id=project.id,
            task_graph=graph,
            phases=(
                ProjectPhase("phase-1", 1, ("batch-1",)),
            ),
            batches=(
                ProjectBatch("batch-1", "phase-1", 1, ("task-1",)),
            ),
        )
        identity = ProjectLifecycleIdentity(project.id, project.workspace_id)
        artifacts = ArtifactManager(identity, FileSystemManager(workspace))
        composition = ProjectRevisionTargetResolutionComposition.from_canonical_state(
            project=project,
            mission=mission,
            architecture_plan=None,
            execution_model=execution_model,
            lifecycle_identity=identity,
            project_version="v1",
            artifact_manager=artifacts,
            filesystem=FileSystemManager(workspace),
            verification_by_reference={},
        )
        return composition

    @staticmethod
    def _request(*, version: str = "v1") -> ProjectChangeRequest:
        return ProjectChangeRequest(
            request_id="request-1",
            project_id="project-1",
            target_kind=ProjectRevisionTargetKind.TASK,
            target_reference="task-1",
            requested_change="change task",
            base_project_version=version,
            created_at=datetime.now(),
            idempotency_key="idempotency-1",
        )

    def test_production_composition_resolves_canonical_target(self):
        result = self._composition().resolve(
            self._request(),
            workspace_id="workspace-1",
            current_project_version="v1",
        )

        self.assertEqual(result.status, TargetResolutionStatus.RESOLVED)
        self.assertIsNotNone(result.target)
        self.assertEqual(result.target.reference, "task-1")

    def test_production_composition_preserves_stale_version_boundary(self):
        result = self._composition().resolve(
            self._request(version="v0"),
            workspace_id="workspace-1",
            current_project_version="v1",
        )

        self.assertEqual(result.status, TargetResolutionStatus.STALE_REFERENCE)


if __name__ == "__main__":
    unittest.main()
