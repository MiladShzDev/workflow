from __future__ import annotations

import unittest

from agent.core.request_state import RequestStateManager


class _Store:
    def __init__(self):
        self.states = {}

    def load_all(self):
        return dict(self.states)

    def save(self, request_id, state):
        self.states[request_id] = state


class RequestStateProviderRequiredTests(unittest.TestCase):
    def test_provider_required_response_is_preserved_as_failed_execution(self):
        store = _Store()
        manager = RequestStateManager(store=store)
        manager.create("request-provider-required", "local", "create a file")

        accepted = manager.set_response(
            "request-provider-required",
            {
                "success": False,
                "status": "provider_required",
                "reason": "ابتدا یک Provider اضافه و فعال کنید.",
                "route": {"provider": None, "reason": "provider_required"},
            },
        )

        self.assertTrue(accepted)
        state = manager.get("request-provider-required")
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["response"]["status"], "provider_required")
        self.assertEqual(
            state["response"]["reason"],
            "ابتدا یک Provider اضافه و فعال کنید.",
        )


if __name__ == "__main__":
    unittest.main()
