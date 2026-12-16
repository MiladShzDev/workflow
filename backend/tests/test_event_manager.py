import asyncio
import unittest

from agent.events.event_manager import EventManager


class EventManagerTests(unittest.IsolatedAsyncioTestCase):

    async def test_publish_delivers_to_subscribers_without_blocking(self):
        manager = EventManager()
        queue = manager.subscribe("request-1")

        await manager.publish(
            {
                "type": "provider_response",
                "request_id": "request-1",
                "provider": "test",
            }
        )

        self.assertEqual(queue.maxsize, 0)
        self.assertEqual(
            await asyncio.wait_for(queue.get(), timeout=0.1),
            {
                "type": "provider_response",
                "request_id": "request-1",
                "provider": "test",
            },
        )

    async def test_publish_preserves_subscriber_order(self):
        manager = EventManager()
        queue = manager.subscribe("request-1")

        for index in range(3):
            await manager.publish(
                {
                    "type": f"event-{index}",
                    "request_id": "request-1",
                }
            )

        received = [await queue.get() for _ in range(3)]
        self.assertEqual(
            [event["type"] for event in received],
            ["event-0", "event-1", "event-2"],
        )

    async def test_publish_delivers_to_multiple_subscribers(self):
        manager = EventManager()
        first = manager.subscribe("request-1")
        second = manager.subscribe("request-1")

        event = {
            "type": "execution_result_ready",
            "request_id": "request-1",
        }
        await manager.publish(event)

        self.assertEqual(await first.get(), event)
        self.assertEqual(await second.get(), event)

    async def test_publish_without_subscribers_returns_immediately(self):
        manager = EventManager()

        await manager.publish(
            {
                "type": "execution_started",
                "request_id": "request-1",
            }
        )

        self.assertNotIn("request-1", manager.listeners)


if __name__ == "__main__":
    unittest.main()
