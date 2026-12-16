import asyncio
import unittest

from agent.inference.request_cancellation import LocalInferenceCancellationRegistry


class LocalInferenceCancellationRegistryTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancels_only_the_task_registered_for_the_exact_request(self):
        registry = LocalInferenceCancellationRegistry()
        started = asyncio.Event()

        async def wait_for_release():
            started.set()
            await asyncio.Event().wait()

        task = asyncio.create_task(wait_for_release())
        await started.wait()
        self.assertTrue(registry.register("request-a", task))
        self.assertFalse(registry.cancel("request-b"))
        self.assertTrue(registry.cancel("request-a"))
        with self.assertRaises(asyncio.CancelledError):
            await task

    async def test_rejects_duplicate_active_registration_and_unregisters_by_identity(self):
        registry = LocalInferenceCancellationRegistry()
        first = asyncio.create_task(asyncio.Event().wait())
        second = asyncio.create_task(asyncio.Event().wait())
        self.assertTrue(registry.register("request-a", first))
        self.assertFalse(registry.register("request-a", second))
        registry.unregister("request-a", second)
        self.assertTrue(registry.cancel("request-a"))
        with self.assertRaises(asyncio.CancelledError):
            await first
        second.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await second

    async def test_completed_task_is_not_reported_as_cancelled(self):
        registry = LocalInferenceCancellationRegistry()
        async def complete():
            return None
        task = asyncio.create_task(complete())
        await task
        self.assertFalse(registry.register("request-a", task))
        self.assertFalse(registry.cancel("request-a"))


if __name__ == "__main__":
    unittest.main()
