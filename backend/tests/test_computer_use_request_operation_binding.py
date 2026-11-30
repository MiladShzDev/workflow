from copy import deepcopy
import unittest

from agent.core.request_state import RequestStateManager


class _MemoryRequestStore:
    def __init__(self):
        self.records = {}

    def load_all(self):
        return deepcopy(self.records)

    def save(self, request_id, state):
        self.records[request_id] = deepcopy(state)


class ComputerUseRequestOperationBindingTests(unittest.TestCase):
    def setUp(self):
        self.store = _MemoryRequestStore()
        self.manager = RequestStateManager(store=self.store)
        self.manager.create(
            "request-1",
            "provider-1",
            "Open the editor",
            computer_use_enabled=True,
            conversation_id="c" * 32,
            computer_use_provider_id="provider-1",
            computer_use_model_id="model-1",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(self.manager.update_status("request-1", "queued"))
        self.assertTrue(self.manager.update_status("request-1", "running"))

    def test_proposal_binding_moves_running_request_to_approval_state(self):
        self.assertTrue(self.manager.bind_proposed_computer_use_operation(
            "request-1",
            "a" * 32,
            conversation_id="c" * 32,
            provider_id="provider-1",
            model_id="model-1",
        ))
        state = self.manager.get("request-1")
        self.assertEqual(state["status"], "awaiting_computer_use")
        self.assertEqual(state["computer_use_operation_id"], "a" * 32)

    def test_proposal_binding_is_idempotent_for_exact_operation(self):
        args = {
            "conversation_id": "c" * 32,
            "provider_id": "provider-1",
            "model_id": "model-1",
        }
        self.assertTrue(self.manager.bind_proposed_computer_use_operation(
            "request-1", "a" * 32, **args,
        ))
        self.assertTrue(self.manager.bind_proposed_computer_use_operation(
            "request-1", "a" * 32, **args,
        ))
        self.assertFalse(self.manager.bind_proposed_computer_use_operation(
            "request-1", "b" * 32, **args,
        ))

    def test_uncommitted_proposal_can_be_rolled_back_only_for_exact_operation(self):
        self.assertTrue(self.manager.bind_proposed_computer_use_operation(
            "request-1",
            "a" * 32,
            conversation_id="c" * 32,
            provider_id="provider-1",
            model_id="model-1",
        ))
        self.assertFalse(self.manager.rollback_proposed_computer_use_operation(
            "request-1", "b" * 32,
        ))
        self.assertTrue(self.manager.rollback_proposed_computer_use_operation(
            "request-1", "a" * 32,
        ))
        state = self.manager.get("request-1")
        self.assertEqual(state["status"], "running")
        self.assertIsNone(state["computer_use_operation_id"])


if __name__ == "__main__":
    unittest.main()
