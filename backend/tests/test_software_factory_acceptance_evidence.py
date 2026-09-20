import unittest

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.project.project_lifecycle_composer import ProjectOperationResult
from agent.domain.software_factory import (
    SoftwareFactoryRun,
    SoftwareFactoryStage,
    SoftwareFactoryStageResult,
)
from agent.domain.software_factory_project_lifecycle import (
    SoftwareFactoryProjectLifecycleResult,
)
from agent.domain.verification import (
    VerificationEvidence,
)
from agent.actions.models import ActionResult
from agent.domain.software_factory_acceptance_evidence import (
    SoftwareFactoryAcceptanceEvidenceBoundary,
)


def lifecycle_fixture(*, success: bool = True):
    mission = Mission(
        "mission-1",
        "project-1",
        "Build",
        "Build a project",
        ("tests pass", "lint passes"),
    )
    project = Project("project-1", "Demo", "workspace-1")
    task = Task(
        "task-1",
        mission.id,
        project.id,
        "Implement",
        "Implement the feature",
        mission.acceptance_criteria,
    )
    plan = ProjectPlan.from_tasks(
        plan_id="plan-1",
        mission=mission,
        project=project,
        tasks=(task,),
    )
    run = SoftwareFactoryRun(
        "run-1",
        mission,
        project,
        plan,
        (
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.MISSION,
                mission.id,
                project.id,
                None,
                True,
            ),
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.PROJECT,
                mission.id,
                project.id,
                None,
                True,
            ),
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.TASK_GRAPH,
                mission.id,
                project.id,
                task.id,
                True,
            ),
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.ROUTING,
                mission.id,
                project.id,
                task.id,
                True,
            ),
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.PROVIDER_EXECUTION,
                mission.id,
                project.id,
                task.id,
                True,
            ),
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.ACTION_EXECUTION,
                mission.id,
                project.id,
                task.id,
                True,
            ),
            SoftwareFactoryStageResult(
                SoftwareFactoryStage.PROJECT_LIFECYCLE,
                mission.id,
                project.id,
                task.id,
                success,
                None if success else __import__("agent.domain.software_factory", fromlist=["SoftwareFactoryTerminalStatus"]).SoftwareFactoryTerminalStatus.FAILED,
            ),
        ),
    )
    operation = ProjectOperationResult(
        operation=ProjectLifecycleOperation.TEST,
        operation_id="op-1",
        state=ProjectLifecycleState(
            ProjectLifecycleIdentity(project.id, project.workspace_id),
            ProjectLifecycleStage.READY if success else ProjectLifecycleStage.FAILED,
        ),
        action_result=ActionResult(
            success=success,
            message="tests_passed" if success else "tests_failed",
        ),
    )
    lifecycle = object.__new__(SoftwareFactoryProjectLifecycleResult)
    object.__setattr__(lifecycle, "run", run)
    object.__setattr__(lifecycle, "task", task)
    object.__setattr__(lifecycle, "action_execution", object())
    object.__setattr__(lifecycle, "operation", operation)
    return project, task, lifecycle


class SoftwareFactoryAcceptanceEvidenceBoundaryTests(unittest.TestCase):
    def test_success_is_admitted_only_for_explicitly_bound_criterion(self):
        _, task, lifecycle = lifecycle_fixture()
        result = SoftwareFactoryAcceptanceEvidenceBoundary().compose(
            task=task,
            lifecycle=lifecycle,
            operation_criteria=("tests pass",),
        )
        self.assertEqual(
            tuple(item.criterion for item in result.evidence),
            ("tests pass",),
        )
        self.assertTrue(result.evidence[0].satisfied)
        self.assertEqual(
            result.evidence[0].source,
            "project_lifecycle.test.result",
        )

    def test_operation_failure_is_not_converted_to_success(self):
        _, task, lifecycle = lifecycle_fixture(success=False)
        result = SoftwareFactoryAcceptanceEvidenceBoundary().compose(
            task=task,
            lifecycle=lifecycle,
            operation_criteria=("tests pass",),
        )
        self.assertFalse(result.evidence[0].satisfied)
        self.assertEqual(result.evidence[0].detail, "tests_failed")

    def test_identity_mismatch_is_rejected(self):
        _, task, lifecycle = lifecycle_fixture()
        other_task = Task(
            "other-task",
            task.mission_id,
            task.project_id,
            task.title,
            task.description,
            task.acceptance_criteria,
        )
        with self.assertRaises(ValueError):
            SoftwareFactoryAcceptanceEvidenceBoundary().compose(
                task=other_task,
                lifecycle=lifecycle,
                operation_criteria=("tests pass",),
            )

    def test_unknown_criteria_are_rejected_and_missing_criteria_remain_incomplete(self):
        _, task, lifecycle = lifecycle_fixture()
        with self.assertRaises(ValueError):
            SoftwareFactoryAcceptanceEvidenceBoundary().compose(
                task=task,
                lifecycle=lifecycle,
                operation_criteria=("invented criterion",),
            )

        result = SoftwareFactoryAcceptanceEvidenceBoundary().compose(
            task=task,
            lifecycle=lifecycle,
            operation_criteria=("tests pass",),
        )
        self.assertEqual(
            tuple(item.criterion for item in result.evidence),
            ("tests pass",),
        )

    def test_evidence_order_is_task_deterministic(self):
        _, task, lifecycle = lifecycle_fixture()
        result = SoftwareFactoryAcceptanceEvidenceBoundary().compose(
            task=task,
            lifecycle=lifecycle,
            operation_criteria=("lint passes",),
            external_evidence=(
                VerificationEvidence("tests pass", True, "external.test"),
            ),
        )
        self.assertEqual(
            tuple(item.criterion for item in result.evidence),
            task.acceptance_criteria,
        )

    def test_external_evidence_cannot_replace_an_explicit_operation_binding(self):
        _, task, lifecycle = lifecycle_fixture()
        with self.assertRaises(ValueError):
            SoftwareFactoryAcceptanceEvidenceBoundary().compose(
                task=task,
                lifecycle=lifecycle,
                operation_criteria=("tests pass",),
                external_evidence=(
                    VerificationEvidence("tests pass", True, "external.test"),
                ),
            )

    def test_no_filesystem_or_second_verifier_authority_is_created(self):
        boundary = SoftwareFactoryAcceptanceEvidenceBoundary()
        self.assertEqual(
            [name for name in dir(boundary) if "verify" in name.lower()],
            [],
        )


if __name__ == "__main__":
    unittest.main()
