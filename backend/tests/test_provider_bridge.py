import unittest
import asyncio

from agent.execution.provider_bridge import ProviderBridge
from agent.router.provider_registry import init_registry
from agent.provider_manager import ProviderManager


class MockProvider:

    name = "mock"

    def status(self):
        return {
            "connected": True
        }


    async def send(
        self,
        prompt,
        request_id,
    ):
        return {
            "result": """
create file test.txt

content:
hello world
"""
        }


class MockManager:

    def __init__(self):
        self.providers = {
            "mock": MockProvider()
        }


    def get(
        self,
        name,
    ):
        return self.providers.get(name)



class ProviderBridgeTests(unittest.TestCase):

    def test_provider_bridge_response_pipeline(
        self,
    ):

        init_registry(
            MockManager()
        )

        bridge = ProviderBridge()

        result = asyncio.run(
            bridge.execute(
                "mock",
                "create file",
                "request-1",
            )
        )


        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            result["request_id"],
            "request-1",
        )


        self.assertEqual(
            result["provider"],
            "mock",
        )


        self.assertTrue(
            len(result["actions"]) > 0
        )


        self.assertEqual(
            result["actions"][0]["name"],
            "create_file",
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], EXPECTED_REASON)

if __name__ == "__main__":
    unittest.main()
