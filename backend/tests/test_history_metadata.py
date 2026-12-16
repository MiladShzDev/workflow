import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from agent.core.request_state import RequestStateManager
from agent.storage.history_metadata_store import HistoryMetadataStore
from agent.storage.request_store import RequestStore
from agent.task_runner import TaskRunner


class HistoryMetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.request_manager = RequestStateManager(
            RequestStore(str(root / "requests"))
        )
        self.metadata_store = HistoryMetadataStore(str(root / "history"))
        self.runner = TaskRunner(
            workspace_manager=Mock(),
            orchestrator=Mock(),
            planner=Mock(),
            request_worker=Mock(),
            context=Mock(),
            request_manager=self.request_manager,
            history_metadata_store=self.metadata_store,
        )
        self.request_manager.create("request-1", "auto", "Build feature")
        self.request_manager.update_status("request-1", "queued")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_metadata_is_separate_from_execution_record(self):
        metadata = self.runner.update_history_metadata(
            "request-1",
            title="Feature build",
            annotation="Reviewed",
        )

        self.assertEqual(metadata["title"], "Feature build")
        self.assertEqual(metadata["annotation"], "Reviewed")
        state = self.request_manager.get("request-1")
        self.assertNotIn("title", state)
        self.assertNotIn("annotation", state)

    def test_archive_hides_task_from_default_history(self):
        self.runner.update_history_metadata("request-1", archived=True)

        self.assertEqual(self.runner.get_history(), [])
        archived = self.runner.get_history(include_archived=True)
        self.assertEqual(len(archived), 1)
        self.assertTrue(archived[0]["history"]["archived"])

    def test_remove_history_keeps_execution_record(self):
        self.assertTrue(self.runner.delete_history_metadata("request-1"))

        self.assertEqual(self.runner.get_history(), [])
        self.assertIsNotNone(self.request_manager.get("request-1"))
        self.assertTrue(self.metadata_store.get("request-1")["deleted"])

    def test_unknown_request_cannot_mutate_history(self):
        self.assertIsNone(self.runner.update_history_metadata("missing", title="x"))
        self.assertFalse(self.runner.delete_history_metadata("missing"))


if __name__ == "__main__":
    unittest.main()
