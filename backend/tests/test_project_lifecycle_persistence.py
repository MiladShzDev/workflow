import json
import tempfile
import unittest
from pathlib import Path

from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
)
from agent.project.project_lifecycle_persistence import (
    ProjectLifecycleCheckpointStore,
    ProjectLifecyclePersistenceError,
)


class ProjectLifecyclePersistenceTests(unittest.TestCase):
    def _checkpoint(self, project="project-1", workspace="workspace-1", token="resume-1"):
        return ProjectLifecycleCheckpoint(
            identity=ProjectLifecycleIdentity(project, workspace),
            operation=ProjectLifecycleOperation.BUILD,
            operation_id="operation-1",
            stage=ProjectLifecycleStage.BUILDING,
            step_index=2,
            total_steps=5,
            resume_token=token,
        )

    def test_round_trip_and_exact_identity_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProjectLifecycleCheckpointStore(Path(directory) / "checkpoints.json")
            checkpoint = self._checkpoint()
            store.save(checkpoint)
            self.assertEqual(store.load(checkpoint.identity), checkpoint)
            self.assertIsNone(store.load(ProjectLifecycleIdentity("project-1", "other")))
            self.assertTrue(store.exists(checkpoint.identity))

    def test_checkpoint_survives_store_recreation_after_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoints.json"
            checkpoint = self._checkpoint()
            ProjectLifecycleCheckpointStore(path).save(checkpoint)

            restarted_store = ProjectLifecycleCheckpointStore(path)
            recovered = restarted_store.load(checkpoint.identity)

            self.assertEqual(recovered, checkpoint)
            self.assertEqual(recovered.stage, ProjectLifecycleStage.BUILDING)
            self.assertEqual(recovered.step_index, 2)

    def test_replace_is_atomic_from_consumer_perspective(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProjectLifecycleCheckpointStore(Path(directory) / "checkpoints.json")
            identity = self._checkpoint().identity
            store.save(self._checkpoint(token="first"))
            store.save(self._checkpoint(token="second"))
            self.assertEqual(store.load(identity).resume_token, "second")

    def test_delete_and_missing_semantics(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProjectLifecycleCheckpointStore(Path(directory) / "checkpoints.json")
            checkpoint = self._checkpoint()
            self.assertFalse(store.delete(checkpoint.identity))
            store.save(checkpoint)
            self.assertTrue(store.delete(checkpoint.identity))
            self.assertIsNone(store.load(checkpoint.identity))

    def test_corrupt_store_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoints.json"
            path.write_text("not-json", encoding="utf-8")
            with self.assertRaises(ProjectLifecyclePersistenceError):
                ProjectLifecycleCheckpointStore(path).load(ProjectLifecycleIdentity("p", "w"))

    def test_malformed_record_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoints.json"
            path.write_text(json.dumps({"schema_version": 1, "records": {"p\u0000w": {"secret": "bad"}}}), encoding="utf-8")
            store = ProjectLifecycleCheckpointStore(path)
            with self.assertRaises(ProjectLifecyclePersistenceError):
                store.load(ProjectLifecycleIdentity("p", "w"))

    def test_capacity_is_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProjectLifecycleCheckpointStore(Path(directory) / "checkpoints.json", max_checkpoints=1)
            store.save(self._checkpoint())
            with self.assertRaises(ProjectLifecyclePersistenceError):
                store.save(self._checkpoint(project="project-2"))


if __name__ == "__main__":
    unittest.main()
