import asyncio
import unittest

from agent.execution.multi_provider_executor import MultiProviderExecutor


class FakeBridge:
    def __init__(self, failures=None, delay=0.01):
        self.failures = set(failures or [])
        self.delay = delay
        self.active = 0
        self.max_active = 0
        self.calls = []

    async def execute(self, provider, prompt, request_id):
        self.calls.append((provider, prompt, request_id))
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            await asyncio.sleep(self.delay)
            if provider in self.failures:
                raise RuntimeError(f"{provider} failed")
            return {
                "success": True,
                "provider": provider,
                "result": f"response:{provider}",
                "actions": [],
            }
        finally:
            self.active -= 1


class MultiProviderExecutorTests(unittest.IsolatedAsyncioTestCase):
    async def test_executes_unique_providers_with_bounded_concurrency(self):
        bridge = FakeBridge()
        executor = MultiProviderExecutor(bridge, max_concurrency=2)

        result = await executor.execute(
            ["a", "b", "a", "c"],
            "prompt",
            "request-1",
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["providers"], ["a", "b", "c"])
        self.assertEqual(len(result["results"]), 3)
        self.assertLessEqual(bridge.max_active, 2)
        self.assertTrue(all(item[2] == "request-1" for item in bridge.calls))

    async def test_provider_failure_isolated_from_other_results(self):
        bridge = FakeBridge(failures={"b"})
        executor = MultiProviderExecutor(bridge, max_concurrency=2)

        result = await executor.execute(
            ["a", "b", "c"],
            "prompt",
            "request-2",
        )

        self.assertTrue(result["success"])
        by_provider = {
            item["provider"]: item
            for item in result["results"]
        }
        self.assertTrue(by_provider["a"]["success"])
        self.assertFalse(by_provider["b"]["success"])
        self.assertIn("b failed", by_provider["b"]["reason"])
        self.assertTrue(by_provider["c"]["success"])

    async def test_empty_provider_list_fails_closed(self):
        bridge = FakeBridge()
        executor = MultiProviderExecutor(bridge)

        result = await executor.execute([], "prompt", "request-3")

        self.assertFalse(result["success"])
        self.assertEqual(result["results"], [])
        self.assertEqual(bridge.calls, [])

    def test_invalid_concurrency_is_rejected(self):
        with self.assertRaises(ValueError):
            MultiProviderExecutor(FakeBridge(), max_concurrency=0)


if __name__ == "__main__":
    unittest.main()
