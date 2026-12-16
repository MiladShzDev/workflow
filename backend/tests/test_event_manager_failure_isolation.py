import asyncio
import unittest

from agent.events.event_manager import EventManager


class _Listener:
    def __init__(self, *, error=None, calls=None):
        self.error = error
        self.calls = calls if calls is not None else []

    async def handle(self, event):
        self.calls.append(event)
        if self.error is not None:
            raise self.error


class EventManagerFailureIsolationTests(unittest.IsolatedAsyncioTestCase):

    async def test_global_listener_failure_does_not_block_other_listeners_or_request_queue(self):
        manager = EventManager()
        failing_calls = []
        healthy_calls = []
        failing = _Listener(error=RuntimeError("listener failed"), calls=failing_calls)
        healthy = _Listener(calls=healthy_calls)
        queue = manager.subscribe("request-1")
        manager.subscribe_global(failing)
        manager.subscribe_global(healthy)

        await manager.publish({"type": "response", "request_id": "request-1"})

        self.assertEqual(len(failing_calls), 1)
        self.assertEqual(len(healthy_calls), 1)
        self.assertEqual(
            await asyncio.wait_for(queue.get(), timeout=0.1),
            {"type": "response", "request_id": "request-1"},
        )

    async def test_global_listener_failure_does_not_escape_publish(self):
        manager = EventManager()
        manager.subscribe_global(_Listener(error=RuntimeError("listener failed")))

        await manager.publish({"type": "response", "request_id": "missing"})


if __name__ == "__main__":
    unittest.main()
