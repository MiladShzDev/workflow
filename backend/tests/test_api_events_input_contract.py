import asyncio
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from agent.events.event_manager import EventManager
from api.events import event_manager, router


class EventsApiInputContractTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app = FastAPI()
        app.include_router(router)
        cls.client = TestClient(app)

    def test_event_identifiers_must_be_non_empty_strings(self):
        invalid_events = (
            {"type": "", "request_id": "request-1", "provider": "chatgpt_web"},
            {"type": "   ", "request_id": "request-1", "provider": "chatgpt_web"},
            {"type": "response", "request_id": "", "provider": "chatgpt_web"},
            {"type": "response", "request_id": "   ", "provider": "chatgpt_web"},
            {"type": "response", "request_id": "request-1", "provider": ""},
            {"type": "response", "request_id": "request-1", "provider": "   "},
            {"type": 123, "request_id": "request-1", "provider": "chatgpt_web"},
            {"type": "response", "request_id": 123, "provider": "chatgpt_web"},
            {"type": "response", "request_id": "request-1", "provider": 123},
        )

        for event in invalid_events:
            with self.subTest(event=event):
                response = self.client.post(
                    "/api/v1/events/publish",
                    json=event,
                )
                self.assertEqual(response.status_code, 422)

    def test_invalid_event_is_rejected_before_publish(self):
        calls = []
        original_publish = event_manager.publish

        async def record_publish(event):
            calls.append(event)

        event_manager.publish = record_publish
        try:
            response = self.client.post(
                "/api/v1/events/publish",
                json={
                    "type": "   ",
                    "request_id": "request-1",
                    "provider": "chatgpt_web",
                },
            )
        finally:
            event_manager.publish = original_publish

        self.assertEqual(response.status_code, 422)
        self.assertEqual(calls, [])

    def test_valid_event_is_published_unchanged(self):
        calls = []
        original_publish = event_manager.publish

        async def record_publish(event):
            calls.append(event)

        event_manager.publish = record_publish
        try:
            response = self.client.post(
                "/api/v1/events/publish",
                json={
                    "type": "response",
                    "request_id": "request-1",
                    "provider": "chatgpt_web",
                    "data": {"status": "completed"},
                },
            )
        finally:
            event_manager.publish = original_publish

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"success": True})
        self.assertEqual(
            calls,
            [
                {
                    "type": "response",
                    "request_id": "request-1",
                    "provider": "chatgpt_web",
                    "data": {"status": "completed"},
                }
            ],
        )

    def test_event_data_defaults_to_independent_empty_dict(self):
        from api.events import EventRequest

        first = EventRequest(
            type="response",
            request_id="request-1",
            provider="chatgpt_web",
        )
        second = EventRequest(
            type="response",
            request_id="request-2",
            provider="chatgpt_web",
        )

        first.data["status"] = "completed"
        self.assertEqual(second.data, {})

    def test_websocket_blank_request_id_is_rejected_before_subscription(self):
        calls = []
        original_subscribe = event_manager.subscribe

        def record_subscribe(request_id):
            calls.append(request_id)
            return original_subscribe(request_id)

        event_manager.subscribe = record_subscribe
        try:
            with self.client.websocket_connect("/api/v1/events/%20%20") as websocket:
                with self.assertRaises(WebSocketDisconnect) as context:
                    websocket.receive_text()
        finally:
            event_manager.subscribe = original_subscribe

        self.assertEqual(context.exception.code, 1008)
        self.assertEqual(calls, [])

    def test_failing_global_listener_does_not_block_other_listeners_or_request_queue(self):
        async def scenario():
            manager = EventManager()
            calls = []

            class FailingListener:
                async def handle(self, event):
                    calls.append("failing")
                    raise RuntimeError("listener failed")

            class HealthyListener:
                async def handle(self, event):
                    calls.append("healthy")

            manager.subscribe_global(FailingListener())
            manager.subscribe_global(HealthyListener())
            queue = manager.subscribe("request-1")

            event = {
                "type": "response",
                "request_id": "request-1",
            }

            await manager.publish(event)

            self.assertEqual(calls, ["failing", "healthy"])
            self.assertEqual(await queue.get(), event)

        asyncio.run(scenario())

    def test_subscription_request_id_must_be_non_empty(self):
        manager = EventManager()

        for request_id in ("", "   ", None, 123):
            with self.subTest(request_id=request_id):
                with self.assertRaises(ValueError):
                    manager.subscribe(request_id)

    def test_unsubscribe_request_id_must_be_non_empty(self):
        manager = EventManager()
        queue = manager.subscribe("request-1")

        for request_id in ("", "   ", None, 123):
            with self.subTest(request_id=request_id):
                with self.assertRaises(ValueError):
                    manager.unsubscribe(request_id, queue)

    def test_unsubscribe_removes_only_the_requested_queue(self):
        async def scenario():
            manager = EventManager()
            first = manager.subscribe("request-1")
            second = manager.subscribe("request-1")

            manager.unsubscribe("request-1", first)

            self.assertIn("request-1", manager.listeners)
            self.assertEqual(manager.listeners["request-1"], [second])

            event = {
                "type": "response",
                "request_id": "request-1",
            }
            await manager.publish(event)

            self.assertEqual(second.qsize(), 1)
            self.assertEqual(await second.get(), event)
            self.assertEqual(first.qsize(), 0)

        asyncio.run(scenario())

    def test_unsubscribe_last_queue_removes_request_listener_entry(self):
        manager = EventManager()
        queue = manager.subscribe("request-1")

        manager.unsubscribe("request-1", queue)

        self.assertNotIn("request-1", manager.listeners)

    def test_global_listener_must_not_be_none(self):
        manager = EventManager()

        with self.assertRaises(ValueError):
            manager.subscribe_global(None)

        with self.assertRaises(ValueError):
            manager.unsubscribe_global(None)

    def test_unsubscribe_global_removes_only_the_requested_listener(self):
        async def scenario():
            manager = EventManager()
            calls = []

            class FirstListener:
                async def handle(self, event):
                    calls.append("first")

            class SecondListener:
                async def handle(self, event):
                    calls.append("second")

            first = FirstListener()
            second = SecondListener()
            manager.subscribe_global(first)
            manager.subscribe_global(second)

            manager.unsubscribe_global(first)

            self.assertEqual(manager.global_listeners, [second])

            await manager.publish(
                {
                    "type": "response",
                    "request_id": "request-1",
                }
            )

            self.assertEqual(calls, ["second"])

        asyncio.run(scenario())

    def test_unsubscribe_global_is_idempotent_for_unknown_listener(self):
        manager = EventManager()

        class Listener:
            async def handle(self, event):
                pass

        registered = Listener()
        unknown = Listener()
        manager.subscribe_global(registered)

        manager.unsubscribe_global(unknown)

        self.assertEqual(manager.global_listeners, [registered])

    def test_publish_requires_event_dict(self):
        async def scenario():
            manager = EventManager()

            for event in (None, "event", [], 123):
                with self.subTest(event=event):
                    with self.assertRaises(ValueError):
                        await manager.publish(event)

        asyncio.run(scenario())

    def test_publish_requires_type_and_request_id(self):
        async def scenario():
            manager = EventManager()

            invalid_events = (
                {"request_id": "request-1"},
                {"type": "response"},
                {"type": "", "request_id": "request-1"},
                {"type": "response", "request_id": "   "},
                {"type": 123, "request_id": "request-1"},
                {"type": "response", "request_id": 123},
            )

            for event in invalid_events:
                with self.subTest(event=event):
                    with self.assertRaises(ValueError):
                        await manager.publish(event)

        asyncio.run(scenario())

    def test_publish_accepts_optional_provider_string_or_none(self):
        async def scenario():
            manager = EventManager()

            await manager.publish(
                {
                    "type": "response",
                    "request_id": "request-1",
                }
            )
            await manager.publish(
                {
                    "type": "execution_result_ready",
                    "request_id": "request-2",
                    "provider": None,
                }
            )
            await manager.publish(
                {
                    "type": "response",
                    "request_id": "request-3",
                    "provider": "chatgpt_web",
                }
            )

        asyncio.run(scenario())

    def test_publish_rejects_invalid_optional_provider(self):
        async def scenario():
            manager = EventManager()

            for provider in ("", "   ", 123, [], {}):
                with self.subTest(provider=provider):
                    with self.assertRaises(ValueError):
                        await manager.publish(
                            {
                                "type": "response",
                                "request_id": "request-1",
                                "provider": provider,
                            }
                        )

        asyncio.run(scenario())


if __name__ == "__main__":
    unittest.main()
