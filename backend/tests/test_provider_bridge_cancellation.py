import asyncio
import unittest
from unittest.mock import patch

from agent.execution.provider_bridge import ProviderBridge


class FakeResponse:
    status_code = 200

    def json(self):
        return {
            "success": True,
            "request_id": "request-123",
            "status": "cancelled",
        }


class FakeAsyncClient:
    def __init__(self, calls):
        self.calls = calls

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url, json):
        self.calls.append((url, json))
        return FakeResponse()


class ProviderBridgeCancellationTest(unittest.TestCase):
    def test_cancel_propagates_request_id_to_desktop_bridge(self):
        calls = []
        bridge = ProviderBridge()

        def client_factory(*args, **kwargs):
            return FakeAsyncClient(calls)

        with patch("agent.execution.provider_bridge.httpx.AsyncClient", client_factory):
            result = asyncio.run(bridge.cancel("request-123"))

        self.assertTrue(result)
        self.assertEqual(
            calls,
            [
                (
                    "http://127.0.0.1:9876/cancel",
                    {"request_id": "request-123"},
                )
            ],
        )


if __name__ == "__main__":
    unittest.main()
