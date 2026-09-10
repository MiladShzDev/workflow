import unittest

from agent.context.project_context import ProjectContext
from agent.context.context_tracker import ContextTracker


class ExecutionEngineContextTests(unittest.TestCase):

    def test_task_update_after_execution(self):

        context = ProjectContext(
            "test_engine_context"
        )

        tracker = ContextTracker(
            context
        )

        tracker.task_started(
            "write file"
        )

        data = tracker.snapshot()

        index = len(data["tasks"]) - 1

        context.update_task(
            index,
            "completed",
            "done",
            {
                "success": True
            },
            [
                {
                    "name": "write_file"
                }
            ],
        )

        updated = tracker.snapshot()

        self.assertEqual(
            updated["tasks"][index]["status"],
            "completed",
        )

        self.assertEqual(
            updated["tasks"][index]["message"],
            "done",
        )


if __name__ == "__main__":
    unittest.main()