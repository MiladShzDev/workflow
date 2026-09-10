import asyncio
import unittest
from pathlib import Path

from agent.context.context_tracker import ContextTracker
from agent.context.project_context import ProjectContext
from agent.context.context_event_listener import ContextEventListener


class ContextEventListenerTests(unittest.TestCase):

    def setUp(self):
        Path(
            "data/projects/test_context_event_listener.json"
        ).unlink(
            missing_ok=True
        )

    def tearDown(self):
        Path(
            "data/projects/test_context_event_listener.json"
        ).unlink(
            missing_ok=True
        )

    def test_execution_events_update_context(self):

        context = ProjectContext(
            "test_context_event_listener"
        )

        tracker = ContextTracker(
            context
        )

        listener = ContextEventListener(
            tracker
        )

        async def run():

            await listener.handle(
                {
                    "type": "execution_started",
                    "request_id": "request-1",
                    "provider": "local",
                }
            )

            await listener.handle(
                {
                    "type": "action_executed",
                    "request_id": "request-1",
                    "action": "create_file",
                    "success": True,
                }
            )

            await listener.handle(
                {
                    "type": "execution_result_ready",
                    "request_id": "request-1",
                    "provider": "local",
                }
            )

        asyncio.run(run())

        data = tracker.snapshot()

        self.assertEqual(
            len(data["provider_history"]),
            2,
        )

        self.assertEqual(
            data["provider_history"][0]["event"],
            "execution_started",
        )

        self.assertEqual(
            data["provider_history"][1]["event"],
            "completed",
        )

        self.assertEqual(
            len(data["decisions"]),
            1,
        )

        self.assertEqual(
            data["decisions"][0]["decision"],
            "action executed: create_file",
        )


if __name__ == "__main__":
    unittest.main()
