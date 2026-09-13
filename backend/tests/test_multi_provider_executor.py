import asyncio
import unittest

from agent.execution.multi_provider_executor import MultiProviderExecutor


class FakeBridge:
    def __init__(self, failures=None, invalid_results=None, delay=0.01):
        self.failures = set(failures or [])
        self.invalid_results = set(invalid_results or [])
        self.delay = delay
        self.active = 0
        self.max_active = 0
        self.calls = []
        self.cancelled = []

    async def execute(self, provider, prompt, request_id):
        self.calls.append((provider, prompt, request_id))
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            await asyncio.sleep(self.delay)
            if provider in self.failures:
                raise RuntimeError(f"{provider} failed")
            if provider in self.invalid_results:
                return ["invalid", provider]
            return {
                "success": True,
                "provider": provider,
                "request_id": request_id,
                "result": f"response:{provider}",
                "actions": [],
            }
        except asyncio.CancelledError:
            self.cancelled.append(provider)
            raise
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

    async def test_invalid_provider_result_isolated_from_other_results(self):
        bridge = FakeBridge(invalid_results={"b"})
        executor = MultiProviderExecutor(bridge, max_concurrency=2)

        result = await executor.execute(
            ["a", "b", "c"],
            "prompt",
            "request-invalid-result",
        )

        self.assertTrue(result["success"])
        by_provider = {
            item["provider"]: item
            for item in result["results"]
        }
        self.assertTrue(by_provider["a"]["success"])
        self.assertFalse(by_provider["b"]["success"])
        self.assertEqual(by_provider["b"]["reason"], "Invalid provider result")
        self.assertEqual(by_provider["b"]["request_id"], "request-invalid-result")
        self.assertEqual(by_provider["b"]["actions"], [])
        self.assertTrue(by_provider["c"]["success"])

    async def test_malformed_success_flag_is_isolated(self):
        bridge = FakeBridge()

        async def execute(provider, prompt, request_id):
            bridge.calls.append((provider, prompt, request_id))
            if provider == "bad":
                return {
                    "success": "true",
                    "provider": provider,
                    "request_id": request_id,
                    "result": "bad",
                    "actions": [],
                }
            return {
                "success": True,
                "provider": provider,
                "request_id": request_id,
                "result": f"response:{provider}",
                "actions": [],
            }

        bridge.execute = execute
        executor = MultiProviderExecutor(bridge, max_concurrency=2)

        result = await executor.execute(
            ["good", "bad"],
            "prompt",
            "request-malformed-success",
        )

        self.assertTrue(result["success"])
        by_provider = {
            item["provider"]: item
            for item in result["results"]
        }
        self.assertTrue(by_provider["good"]["success"])
        self.assertFalse(by_provider["bad"]["success"])
        self.assertEqual(by_provider["bad"]["reason"], "Invalid provider result")
        self.assertEqual(by_provider["bad"]["actions"], [])

    async def test_provider_identity_mismatch_is_isolated(self):
        bridge = FakeBridge()

        async def execute(provider, prompt, request_id):
            bridge.calls.append((provider, prompt, request_id))
            if provider == "bad":
                return {
                    "success": True,
                    "provider": "other-provider",
                    "request_id": request_id,
                    "result": "should not be accepted",
                    "actions": [],
                }
            return {
                "success": True,
                "provider": provider,
                "request_id": request_id,
                "result": f"response:{provider}",
                "actions": [],
            }

        bridge.execute = execute
        executor = MultiProviderExecutor(bridge, max_concurrency=2)

        result = await executor.execute(
            ["good", "bad"],
            "prompt",
            "request-provider-identity",
        )

        self.assertTrue(result["success"])
        by_provider = {
            item["provider"]: item
            for item in result["results"]
        }
        self.assertTrue(by_provider["good"]["success"])
        self.assertFalse(by_provider["bad"]["success"])
        self.assertEqual(by_provider["bad"]["reason"], "Provider identity mismatch")
        self.assertEqual(by_provider["bad"]["actions"], [])

    async def test_provider_identity_whitespace_mismatch_is_rejected(self):
        bridge = FakeBridge()

        async def execute(provider, prompt, request_id):
            if provider == "bad":
                return {
                    "success": True,
                    "provider": " bad ",
                    "request_id": request_id,
                    "result": "should not be accepted",
                    "actions": [],
                }
            return {
                "success": True,
                "provider": provider,
                "request_id": request_id,
                "result": f"response:{provider}",
                "actions": [],
            }

        bridge.execute = execute
        executor = MultiProviderExecutor(bridge)

        result = await executor.execute(
            ["good", "bad"],
            "prompt",
            "request-provider-whitespace",
        )

        by_provider = {
            item["provider"]: item
            for item in result["results"]
        }
        self.assertFalse(by_provider["bad"]["success"])
        self.assertEqual(by_provider["bad"]["reason"], "Provider identity mismatch")

    async def test_request_identity_mismatch_is_isolated(self):
        bridge = FakeBridge()

        async def execute(provider, prompt, request_id):
            if provider == "bad":
                return {
                    "success": True,
                    "provider": provider,
                    "request_id": "other-request",
                    "result": "should not be accepted",
                    "actions": [],
                }
            return {
                "success": True,
                "provider": provider,
                "request_id": request_id,
                "result": f"response:{provider}",
                "actions": [],
            }

        bridge.execute = execute
        executor = MultiProviderExecutor(bridge, max_concurrency=2)

        result = await executor.execute(
            ["good", "bad"],
            "prompt",
            "request-request-identity",
        )

        self.assertTrue(result["success"])
        by_provider = {
            item["provider"]: item
            for item in result["results"]
        }
        self.assertTrue(by_provider["good"]["success"])
        self.assertFalse(by_provider["bad"]["success"])
        self.assertEqual(by_provider["bad"]["reason"], "Request identity mismatch")
        self.assertEqual(by_provider["bad"]["request_id"], "request-request-identity")
        self.assertEqual(by_provider["bad"]["actions"], [])

    async def test_missing_request_identity_is_rejected(self):
        bridge = FakeBridge()

        async def execute(provider, prompt, request_id):
            return {
                "success": True,
                "provider": provider,
                "result": f"response:{provider}",
                "actions": [],
            }

        bridge.execute = execute
        executor = MultiProviderExecutor(bridge)

        result = await executor.execute(
            ["provider-a"],
            "prompt",
            "request-missing-identity",
        )

        self.assertFalse(result["success"])
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(result["results"][0]["reason"], "Invalid provider result")
        self.assertEqual(result["results"][0]["request_id"], "request-missing-identity")

    async def test_invalid_provider_input_fails_closed_without_bridge_calls(self):
        bridge = FakeBridge()
        executor = MultiProviderExecutor(bridge)

        invalid_inputs = [
            ["good", ""],
            ["good", "   "],
            ["good", 123],
            ["good", None],
            ["good", {}],
        ]

        for providers in invalid_inputs:
            with self.subTest(providers=providers):
                bridge.calls.clear()
                result = await executor.execute(
                    providers,
                    "prompt",
                    "request-invalid-provider-input",
                )
                self.assertFalse(result["success"])
                self.assertEqual(result["providers"], [])
                self.assertEqual(result["results"], [])
                self.assertIn("non-empty strings", result["reason"])
                self.assertEqual(bridge.calls, [])

    async def test_non_list_provider_input_fails_closed_without_bridge_calls(self):
        bridge = FakeBridge()
        executor = MultiProviderExecutor(bridge)

        result = await executor.execute(
            "provider_a",
            "prompt",
            "request-invalid-provider-list",
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["providers"], [])
        self.assertEqual(result["results"], [])
        self.assertEqual(result["reason"], "Providers must be a list")
        self.assertEqual(bridge.calls, [])

    async def test_invalid_prompt_fails_closed_without_bridge_calls(self):
        bridge = FakeBridge()
        executor = MultiProviderExecutor(bridge)

        result = await executor.execute(
            ["provider_a"],
            None,
            "request-invalid-prompt",
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Prompt must be a string")
        self.assertEqual(bridge.calls, [])

    async def test_invalid_request_id_fails_closed_without_bridge_calls(self):
        bridge = FakeBridge()
        executor = MultiProviderExecutor(bridge)

        result = await executor.execute(
            ["provider_a"],
            "prompt",
            "   ",
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "Request ID must be a non-empty string")
        self.assertEqual(bridge.calls, [])

    async def test_empty_provider_list_fails_closed(self):
        bridge = FakeBridge()
        executor = MultiProviderExecutor(bridge)

        result = await executor.execute([], "prompt", "request-3")

        self.assertFalse(result["success"])
        self.assertEqual(result["results"], [])
        self.assertEqual(bridge.calls, [])

    async def test_provider_timeout_isolated_and_waiting_provider_can_continue(self):
        bridge = FakeBridge(delay=0.05)
        executor = MultiProviderExecutor(
            bridge,
            max_concurrency=1,
            provider_timeout=0.01,
        )

        result = await executor.execute(
            ["slow-a", "slow-b"],
            "prompt",
            "request-timeout",
        )

        self.assertFalse(result["success"])
        self.assertEqual(len(result["results"]), 2)
        self.assertTrue(all(not item["success"] for item in result["results"]))
        self.assertEqual(bridge.max_active, 1)
        self.assertEqual(bridge.active, 0)
        self.assertEqual(bridge.cancelled, ["slow-a", "slow-b"])
        self.assertTrue(all("timed out" in item["reason"] for item in result["results"]))

    async def test_outer_cancellation_cancels_running_and_waiting_provider_tasks(self):
        bridge = FakeBridge(delay=1.0)
        executor = MultiProviderExecutor(bridge, max_concurrency=1)

        task = asyncio.create_task(
            executor.execute(
                ["a", "b", "c"],
                "prompt",
                "request-cancel",
            )
        )

        while bridge.calls != [("a", "prompt", "request-cancel")]:
            await asyncio.sleep(0)

        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task

        await asyncio.sleep(0)
        self.assertEqual(bridge.active, 0)
        self.assertEqual(bridge.cancelled, ["a"])

    def test_invalid_concurrency_is_rejected(self):
        with self.assertRaises(ValueError):
            MultiProviderExecutor(FakeBridge(), max_concurrency=0)

    def test_invalid_timeout_is_rejected(self):
        with self.assertRaises(ValueError):
            MultiProviderExecutor(FakeBridge(), provider_timeout=0)


if __name__ == "__main__":
    unittest.main()
