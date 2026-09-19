import unittest

from agent.domain.models import Task
from agent.domain.project_lifecycle import (
    ProjectLifecycleIdentity,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.domain.verification import VerificationEvidence, VerificationInput, VerificationStatus
from agent.project.project_verification_integrator import ProjectVerificationIntegrator


class ProjectVerificationIntegratorTests(unittest.TestCase):
    def setUp(self):
        self.task = Task(
            id="task-1", mission_id="mission-1", project_id="project-1",
            title="Build", description="Build project", acceptance_criteria=("build passes",),
        )
        self.state = ProjectLifecycleState(
            identity=ProjectLifecycleIdentity("project-1", "workspace-1"),
            stage=ProjectLifecycleStage.READY,
        )

    def _input(self, satisfied=True):
        return VerificationInput(
            mission_id="mission-1", project_id="project-1", task_id="task-1",
            acceptance_criteria=("build passes",),
            evidence=(VerificationEvidence("build passes", satisfied, "test"),),
        )

    def test_verified_completes_project(self):
        result = ProjectVerificationIntegrator().verify(self.state, self.task, self._input())
        self.assertIs(result.verification.status, VerificationStatus.VERIFIED)
        self.assertIs(result.lifecycle_state.stage, ProjectLifecycleStage.COMPLETED)

    def test_failed_verification_fails_project(self):
        result = ProjectVerificationIntegrator().verify(self.state, self.task, self._input(False))
        self.assertIs(result.verification.status, VerificationStatus.FAILED)
        self.assertIs(result.lifecycle_state.stage, ProjectLifecycleStage.FAILED)

    def test_non_ready_state_is_rejected(self):
        state = self.state.transition(ProjectLifecycleStage.PAUSED)
        with self.assertRaises(ValueError):
            ProjectVerificationIntegrator().verify(state, self.task, self._input())

    def test_project_identity_is_enforced(self):
        task = Task(
            id="task-1", mission_id="mission-1", project_id="other-project",
            title="Build", description="Build project", acceptance_criteria=("build passes",),
        )
        with self.assertRaises(ValueError):
            ProjectVerificationIntegrator().verify(self.state, task, self._input())


if __name__ == "__main__":
    unittest.main()
