from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.domain.architecture_plan import ProjectArchitecturePlan, TechnologySelection\nfrom agent.domain.models import Mission, Project, Task
from agent.domain.project_artifact import ArtifactManager, ProjectArtifactKind
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_lifecycle import ProjectLifecycleIdentity
from agent.domain.project_revision import (
    ProjectChangeRequest,
    ProjectRevisionTargetKind,
    TargetResolutionStatus,
    TargetResolver,
)
from agent.domain.project_target_catalog import (
    CanonicalProjectTargetCatalog,
    ProjectTargetCatalogRegistry,
)
from agent.domain.task_graph import TaskGraph
from agent.domain.verification import (
    VerificationEvidence,
    VerificationResult,
    VerificationStatus,
)
from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


class TestCanonicalProjectTargetCatalog(unittest.TestCase):
    def _catalog(self, project_id: str = "project-1", workspace_id: str = "workspace-1"):
        root = Path(tempfile.mkdtemp())
        workspace = WorkspaceManager()
        workspace.set_workspace(str(root))
        filesystem = FileSystemManager(workspace)

        project = Project(id=project_id, name=project_id, workspace_id=workspace_id)
        mission = Mission(
            id=f"mission-{project_id}",
            project_id=project_id,
            title="Mission",
            objective="Objective",
            acceptance_criteria=("done",),
        )
        task = Task(
            id=f"task-{project_id}",
            mission_id=mission.id,
            project_id=project_id,
            title="Task",
            description="Description",
            acceptance_criteria=("done",),
        )
        graph = TaskGraph.from_tasks(
            graph_id=f"graph-{project_id}",
            mission_id=mission.id,
            project_id=project_id,
            tasks=(task,),
        )
        execution_model = ProjectExecutionModel(
            plan_id=f"plan-{project_id}",
            project_id=project_id,
            task_graph=graph,
            phases=(ProjectPhase(id=f"phase-{project_id}", order=1, batch_ids=(f"batch-{project_id}",)),),
            batches=(ProjectBatch(id=f"batch-{project_id}", phase_id=f"phase-{project_id}", order=1, task_ids=(task.id,)),),
        )
        identity = ProjectLifecycleIdentity(project_id, workspace_id)
        artifacts = ArtifactManager(identity, filesystem)
        filesystem.create_file("src/main.py", "print('ok')\n")
        artifact = artifacts.register(
            artifact_id=f"artifact-{project_id}",
            operation_id="op-1",
            kind=ProjectArtifactKind.SOURCE,
            relative_path="src/main.py",
        )
        verification = VerificationResult(
            status=VerificationStatus.VERIFIED,
            mission_id=mission.id,
            project_id=project_id,
            task_id=task.id,
            acceptance_criteria=("done",),
            evidence=(VerificationEvidence("done", True, "test"),),
            terminal_reason="ok",
        )
        catalog = CanonicalProjectTargetCatalog(
            project=project,
            mission=mission,
            architecture_plan=ProjectArchitecturePlan(\n                plan_id=f\"architecture-{project_id}\",\n                project_id=project_id,\n                workspace_id=workspace_id,\n                technology_selections=(TechnologySelection(category=\"runtime\", name=\"python\"),),\n            ),
            execution_model=execution_model,
            lifecycle_identity=identity,
            project_version="v1",
            artifact_manager=artifacts,
            filesystem=filesystem,
            verification_by_reference={f"verification-{project_id}": verification},
        )
        return catalog

    def test_resolves_all_canonical_targets_without_fuzzy_matching(self):
        catalog = self._catalog()
        expected = {
            ProjectRevisionTargetKind.PROJECT: "project-1",
            ProjectRevisionTargetKind.MISSION: "mission-project-1",\n            ProjectRevisionTargetKind.ARCHITECTURE: "architecture-project-1",
            ProjectRevisionTargetKind.PHASE: "phase-project-1",
            ProjectRevisionTargetKind.BATCH: "batch-project-1",
            ProjectRevisionTargetKind.TASK: "task-project-1",
            ProjectRevisionTargetKind.FILE: "src/main.py",
            ProjectRevisionTargetKind.ARTIFACT: "artifact-project-1",
            ProjectRevisionTargetKind.VERIFICATION: "verification-project-1",
        }
        for kind, reference in expected.items():
            self.assertEqual(
                len(catalog.lookup(project_id="project-1", kind=kind, reference=reference)),
                1,
            )
        self.assertEqual(
            catalog.lookup(
                project_id="project-1",
                kind=ProjectRevisionTargetKind.TASK,
                reference="task",
            ),
            (),
        )

    def test_registry_exposes_cross_project_exact_reference(self):
        first = self._catalog("project-1", "workspace-1")
        second = self._catalog("project-2", "workspace-2")
        registry = ProjectTargetCatalogRegistry((first, second))
        request = ProjectChangeRequest(
            request_id="req-1",
            project_id="project-1",
            target_kind=ProjectRevisionTargetKind.TASK,
            target_reference="task-project-2",
            requested_change="change",
            base_project_version="v1",
            created_at=__import__("datetime").datetime.now(),
            idempotency_key="idem-1",
        )
        result = TargetResolver(registry).resolve(
            request,
            workspace_id="workspace-1",
            current_project_version="v1",
        )
        self.assertEqual(result.status, TargetResolutionStatus.CROSS_PROJECT)


if __name__ == "__main__":
    unittest.main()
