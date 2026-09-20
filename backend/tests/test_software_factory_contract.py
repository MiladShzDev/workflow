import unittest

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.project_artifact import ProjectArtifact, ProjectArtifactKind
from agent.domain.project_lifecycle import ProjectLifecycleIdentity
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
    SoftwareFactoryTerminalStatus,
)


def make_run() -> SoftwareFactoryRun:
    mission = Mission(
        id="mission-1",
        project_id="project-1",
        title="Build",
        objective="Build software",
        acceptance_criteria=("tests pass",),
    )
    project = Project(id="project-1", name="Demo", workspace_id="workspace-1")
    task = Task(
        id="task-1",
        mission_id="mission-1",
        project_id="project-1",
        title="Implement",
        description="Implement the project",
        acceptance_criteria=("tests pass",),
    )
    plan = ProjectPlan.from_tasks(
        plan_id="plan-1",
        mission=mission,
        project=project,
        tasks=(task,),
    )
    return SoftwareFactoryRun("run-1", mission, project, plan)


class SoftwareFactoryContractTests(unittest.TestCase):
    def test_identity_chain_is_preserved(self):
        run = make_run()
        self.assertEqual(run.mission.id, "mission-1")
        self.assertEqual(run.project.id, "project-1")
        self.assertEqual(run.task_graph.mission_id, "mission-1")
        self.assertEqual(run.task_graph.project_id, "project-1")
        self.assertEqual(run.task_graph.task_ids, ("task-1",))

    def test_stage_sequence_is_canonical(self):
        run = make_run()
        run = run.append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.MISSION, "mission-1", "project-1", None, True
            )
        )
        run = run.append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.PROJECT, "mission-1", "project-1", None, True
            )
        )
        self.assertFalse(run.is_terminal())

    def test_out_of_order_stage_is_rejected(self):
        run = make_run().append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.PROJECT, "mission-1", "project-1", None, True
            )
        )
        with self.assertRaises(ValueError):
            run.append_stage(
                SoftwareFactoryStageResult(
                    SoftwareFactoryStage.MISSION, "mission-1", "project-1", None, True
                )
            )

    def test_failed_stage_is_terminal(self):
        run = make_run().append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.ROUTING,
                "mission-1",
                "project-1",
                "task-1",
                False,
                SoftwareFactoryTerminalStatus.FAILED,
                "routing_failed",
            )
        )
        self.assertTrue(run.is_terminal())
        self.assertIs(run.terminal_status, SoftwareFactoryTerminalStatus.FAILED)

    def test_recoverable_verification_failure_allows_recovery(self):
        run = make_run().append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.VERIFICATION,
                "mission-1",
                "project-1",
                "task-1",
                False,
                None,
                "acceptance_criterion_failed",
                True,
            )
        )
        self.assertFalse(run.is_terminal())
        recovery = run.append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.RECOVERY,
                "mission-1",
                "project-1",
                "task-1",
                True,
            )
        )
        self.assertFalse(recovery.is_terminal())

    def test_non_verification_recoverable_failure_is_rejected(self):
        with self.assertRaises(ValueError):
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.ROUTING,
                "mission-1",
                "project-1",
                "task-1",
                False,
                None,
                "routing_failed",
                True,
            )

    def test_terminal_stage_rejects_following_stage(self):
        run = make_run().append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.PROVIDER_EXECUTION,
                "mission-1",
                "project-1",
                "task-1",
                False,
                SoftwareFactoryTerminalStatus.BLOCKED,
                "provider_blocked",
            )
        )
        with self.assertRaises(ValueError):
            run.append_stage(
                SoftwareFactoryStageResult(
                    SoftwareFactoryStage.ACTION_EXECUTION,
                    "mission-1",
                    "project-1",
                    "task-1",
                    True,
                )
            )

    def test_completion_requires_explicit_completion_stage(self):
        run = make_run().append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.ARTIFACT, "mission-1", "project-1", "task-1", True
            )
        )
        self.assertFalse(run.is_terminal())
        run = run.append_stage(
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.COMPLETION, "mission-1", "project-1", None, True
            )
        )
        self.assertIs(run.terminal_status, SoftwareFactoryTerminalStatus.COMPLETED)

    def test_cancelled_and_blocked_are_terminal(self):
        for status in (
            SoftwareFactoryTerminalStatus.CANCELLED,
            SoftwareFactoryTerminalStatus.BLOCKED,
        ):
            run = make_run().append_stage(
                SoftwareFactoryStageResult(
                    SoftwareFactoryStage.ROUTING,
                    "mission-1",
                    "project-1",
                    "task-1",
                    False,
                    status,
                    status.value,
                )
            )
            self.assertIs(run.terminal_status, status)

    def test_artifact_identity_is_enforced(self):
        run = make_run()
        artifact = ProjectArtifact(
            identity=ProjectLifecycleIdentity("other-project", "workspace-1"),
            artifact_id="artifact-1",
            operation_id="op-1",
            kind=ProjectArtifactKind.BINARY,
            relative_path="build/app",
            byte_size=1,
            sha256="0" * 64,
        )
        with self.assertRaises(ValueError):
            run.with_artifacts((artifact,))


if __name__ == "__main__":
    unittest.main()
