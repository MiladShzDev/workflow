import unittest

from agent.domain.project_lifecycle import (
    MAX_TOTAL_STEPS,
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
    ProjectLifecycleState,
)


class ProjectLifecycleContractTests(unittest.TestCase):
    def identity(self) -> ProjectLifecycleIdentity:
        return ProjectLifecycleIdentity("project-1", "workspace-1")

    def test_bootstrap_to_ready_preserves_identity(self):
        planned = ProjectLifecycleState(self.identity(), ProjectLifecycleStage.PLANNED)
        bootstrapping = planned.transition(ProjectLifecycleStage.BOOTSTRAPPING)
        ready = bootstrapping.transition(ProjectLifecycleStage.READY)

        self.assertEqual(ready.identity, planned.identity)
        self.assertEqual(ready.stage, ProjectLifecycleStage.READY)

    def test_operation_transition_requires_matching_operation(self):
        ready = ProjectLifecycleState(self.identity(), ProjectLifecycleStage.READY)

        with self.assertRaises(ValueError):
            ready.transition(
                ProjectLifecycleStage.TESTING,
                operation=ProjectLifecycleOperation.BUILD,
                operation_id="op-1",
            )

        testing = ready.transition(
            ProjectLifecycleStage.TESTING,
            operation=ProjectLifecycleOperation.TEST,
            operation_id="op-1",
        )
        self.assertEqual(testing.operation, ProjectLifecycleOperation.TEST)

    def test_paused_operation_resume_requires_matching_operation(self):
        ready = ProjectLifecycleState(self.identity(), ProjectLifecycleStage.READY)
        testing = ready.transition(
            ProjectLifecycleStage.TESTING,
            operation=ProjectLifecycleOperation.TEST,
            operation_id="test-1",
        )
        paused = testing.transition(ProjectLifecycleStage.PAUSED)

        resumed = paused.transition(
            ProjectLifecycleStage.TESTING,
            operation=ProjectLifecycleOperation.TEST,
            operation_id="test-1",
        )
        self.assertEqual(resumed.stage, ProjectLifecycleStage.TESTING)

        with self.assertRaises(ValueError):
            paused.transition(
                ProjectLifecycleStage.BUILDING,
                operation=ProjectLifecycleOperation.BUILD,
                operation_id="build-1",
            )

        with self.assertRaises(ValueError):
            paused.transition(
                ProjectLifecycleStage.TESTING,
                operation=ProjectLifecycleOperation.TEST,
                operation_id="other-op",
            )

    def test_successful_non_verification_operation_returns_to_ready(self):
        ready = ProjectLifecycleState(self.identity(), ProjectLifecycleStage.READY)
        building = ready.transition(
            ProjectLifecycleStage.BUILDING,
            operation=ProjectLifecycleOperation.BUILD,
            operation_id="build-1",
        )
        resumed = building.transition(ProjectLifecycleStage.READY)

        self.assertEqual(resumed.stage, ProjectLifecycleStage.READY)
        self.assertIsNone(resumed.operation)

    def test_verification_can_complete(self):
        ready = ProjectLifecycleState(self.identity(), ProjectLifecycleStage.READY)
        verifying = ready.transition(
            ProjectLifecycleStage.VERIFYING,
            operation=ProjectLifecycleOperation.VERIFY,
            operation_id="verify-1",
        )
        completed = verifying.transition(ProjectLifecycleStage.COMPLETED)

        self.assertEqual(completed.stage, ProjectLifecycleStage.COMPLETED)

    def test_invalid_transition_is_fail_closed(self):
        planned = ProjectLifecycleState(self.identity(), ProjectLifecycleStage.PLANNED)
        with self.assertRaises(ValueError):
            planned.transition(ProjectLifecycleStage.TESTING)

    def test_terminal_states_cannot_transition(self):
        completed = ProjectLifecycleState(self.identity(), ProjectLifecycleStage.COMPLETED)
        failed = ProjectLifecycleState(self.identity(), ProjectLifecycleStage.FAILED)

        with self.assertRaises(ValueError):
            completed.transition(ProjectLifecycleStage.READY)
        with self.assertRaises(ValueError):
            failed.transition(ProjectLifecycleStage.READY)

    def test_pause_and_resume_are_explicit(self):
        ready = ProjectLifecycleState(self.identity(), ProjectLifecycleStage.READY)
        paused = ready.transition(ProjectLifecycleStage.PAUSED)
        resumed = paused.transition(ProjectLifecycleStage.READY)

        self.assertEqual(paused.stage, ProjectLifecycleStage.PAUSED)
        self.assertEqual(resumed.stage, ProjectLifecycleStage.READY)

    def test_paused_operation_preserves_resume_identity(self):
        ready = ProjectLifecycleState(self.identity(), ProjectLifecycleStage.READY)
        testing = ready.transition(
            ProjectLifecycleStage.TESTING,
            operation=ProjectLifecycleOperation.TEST,
            operation_id="test-1",
        )
        paused = testing.transition(ProjectLifecycleStage.PAUSED)

        self.assertEqual(paused.operation, ProjectLifecycleOperation.TEST)
        self.assertEqual(paused.operation_id, "test-1")
        self.assertEqual(paused.transition(ProjectLifecycleStage.READY).stage, ProjectLifecycleStage.READY)

    def test_checkpoint_preserves_identity_and_operation(self):
        checkpoint = ProjectLifecycleCheckpoint(
            identity=self.identity(),
            operation=ProjectLifecycleOperation.BUILD,
            operation_id="build-1",
            stage=ProjectLifecycleStage.BUILDING,
            step_index=2,
            total_steps=5,
            resume_token="opaque-token",
        )

        self.assertEqual(checkpoint.as_state().identity, self.identity())
        self.assertEqual(checkpoint.as_state().operation, ProjectLifecycleOperation.BUILD)

    def test_checkpoint_restore_rejects_identity_mismatch(self):
        checkpoint = ProjectLifecycleCheckpoint(
            identity=self.identity(),
            operation=ProjectLifecycleOperation.BUILD,
            operation_id="build-1",
            stage=ProjectLifecycleStage.BUILDING,
            step_index=1,
            total_steps=2,
            resume_token="opaque",
        )

        restored = ProjectLifecycleState.restore_from_checkpoint(checkpoint, self.identity())
        self.assertEqual(restored.identity, self.identity())

        with self.assertRaises(ValueError):
            ProjectLifecycleState.restore_from_checkpoint(
                checkpoint,
                ProjectLifecycleIdentity("other-project", "workspace-1"),
            )

    def test_checkpoint_bounds_are_enforced(self):
        base = dict(
            identity=self.identity(),
            operation=ProjectLifecycleOperation.TEST,
            operation_id="test-1",
            stage=ProjectLifecycleStage.TESTING,
            step_index=0,
            total_steps=1,
            resume_token="token",
        )

        with self.assertRaises(ValueError):
            ProjectLifecycleCheckpoint(**{**base, "step_index": -1})
        with self.assertRaises(ValueError):
            ProjectLifecycleCheckpoint(**{**base, "step_index": 2})
        with self.assertRaises(ValueError):
            ProjectLifecycleCheckpoint(**{**base, "total_steps": 0})
        with self.assertRaises(ValueError):
            ProjectLifecycleCheckpoint(**{**base, "total_steps": MAX_TOTAL_STEPS + 1})

    def test_checkpoint_operation_stage_mismatch_is_rejected(self):
        with self.assertRaises(ValueError):
            ProjectLifecycleCheckpoint(
                identity=self.identity(),
                operation=ProjectLifecycleOperation.TEST,
                operation_id="test-1",
                stage=ProjectLifecycleStage.BUILDING,
                step_index=0,
                total_steps=1,
                resume_token="token",
            )

    def test_checkpoint_is_immutable(self):
        checkpoint = ProjectLifecycleCheckpoint(
            identity=self.identity(),
            operation=ProjectLifecycleOperation.FORMAT,
            operation_id="format-1",
            stage=ProjectLifecycleStage.FORMATTING,
            step_index=1,
            total_steps=1,
            resume_token="opaque",
        )
        with self.assertRaises(AttributeError):
            checkpoint.step_index = 0

    def test_identity_is_immutable(self):
        identity = self.identity()
        with self.assertRaises(AttributeError):
            identity.project_id = "other"

    def test_checkpoint_does_not_store_raw_content(self):
        checkpoint = ProjectLifecycleCheckpoint(
            identity=self.identity(),
            operation=ProjectLifecycleOperation.LINT,
            operation_id="lint-1",
            stage=ProjectLifecycleStage.LINTING,
            step_index=0,
            total_steps=1,
            resume_token="opaque",
        )
        self.assertNotIn("content", checkpoint.__dataclass_fields__)
        self.assertNotIn("secret", checkpoint.__dataclass_fields__)


if __name__ == "__main__":
    unittest.main()
