import unittest

from agent.context.project_context import ProjectContext
from agent.context.context_tracker import ContextTracker
from pathlib import Path


class ExecutionContextTests(unittest.TestCase):

    def test_task_lifecycle_tracking(self):

        Path(
            "data/projects/test_execution_context.json"
        ).unlink(
            missing_ok=True
        )

        context = ProjectContext(
            "test_execution_context"
        )

        tracker = ContextTracker(
            context
        )

        tracker.task_started(
            "create file"
        )

        data = tracker.snapshot()

        self.assertEqual(
            len(data["tasks"]),
            1,
        )

        self.assertEqual(
            data["tasks"][0]["status"],
            "queued",
        )


if __name__ == "__main__":
    unittest.main()