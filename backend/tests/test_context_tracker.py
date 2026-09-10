import unittest
from pathlib import Path

from agent.context.project_context import ProjectContext
from agent.context.context_tracker import ContextTracker


class ContextTrackerTests(unittest.TestCase):

    def setUp(self):

        path = Path(
            "data/projects/test_context.json"
        )

        if path.exists():
            path.unlink()


    def test_context_tracking(self):

        context = ProjectContext(
            "test_context"
        )

        tracker = ContextTracker(
            context
        )

        tracker.task_started(
            "create test file"
        )

        tracker.provider_used(
            "local",
            "completed",
        )

        tracker.file_changed(
            "test.txt",
            "create",
        )

        data = tracker.snapshot()

        self.assertEqual(
            len(data["tasks"]),
            1,
        )

        self.assertEqual(
            len(data["provider_history"]),
            1,
        )

        self.assertEqual(
            len(data["files_changed"]),
            1,
        )


if __name__ == "__main__":
    unittest.main()