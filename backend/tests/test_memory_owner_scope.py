import tempfile
import unittest

from agent.core.memory_owner_scope import MemoryOwnerKind, MemoryOwnerScope
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class MemoryOwnerScopeTests(unittest.TestCase):
    def test_scope_factories_and_serialization_are_deterministic(self):
        cases = (
            (MemoryOwnerScope.conversation("chat-a"), {"kind": "conversation", "owner_id": "chat-a"}),
            (MemoryOwnerScope.project("project-a"), {"kind": "project", "owner_id": "project-a"}),
            (MemoryOwnerScope.ephemeral(), {"kind": "ephemeral", "owner_id": None}),
        )
        for scope, expected in cases:
            with self.subTest(scope=scope):
                self.assertEqual(scope.to_dict(), expected)
                self.assertEqual(MemoryOwnerScope.from_dict(expected), scope)

    def test_scope_resolution_rejects_two_owners(self):
        with self.assertRaisesRegex(ValueError, "mutually exclusive"):
            MemoryOwnerScope.from_ids(
                conversation_id="chat-a",
                project_id="project-a",
            )

    def test_ephemeral_scope_rejects_owner_identity(self):
        with self.assertRaises(ValueError):
            MemoryOwnerScope(MemoryOwnerKind.EPHEMERAL, "not-ephemeral")

    def test_durable_scope_requires_valid_owner_id(self):
        for invalid in ("", "  ", None, "bad\nidentity"):
            with self.subTest(owner_id=invalid):
                with self.assertRaises(ValueError):
                    MemoryOwnerScope.project(invalid)

    def test_project_owner_rejects_noncanonical_whitespace_and_path_separators(self):
        for invalid in (" project-a", "project-a ", "../project-a", "folder\\\\project-a"):
            with self.subTest(owner_id=invalid):
                with self.assertRaises(ValueError):
                    MemoryOwnerScope.project(invalid)

    def test_request_state_rejects_owner_field_drift(self):
        with self.assertRaisesRegex(ValueError, "do not match"):
            MemoryOwnerScope.from_request_state({
                "memory_owner_scope": {
                    "kind": "ephemeral",
                    "owner_id": None,
                },
                "project_id": "project-a",
            })

    def test_request_state_persists_ephemeral_scope_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create("request-ephemeral", "provider", "hello")
            state = manager.get("request-ephemeral")
            self.assertEqual(
                state["memory_owner_scope"],
                {"kind": "ephemeral", "owner_id": None},
            )
            self.assertNotIn("conversation_id", state)
            self.assertNotIn("project_id", state)

    def test_request_state_persists_explicit_project_owner(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create(
                "request-project",
                "provider",
                "build",
                project_id="project-a",
            )
            state = manager.get("request-project")
            self.assertEqual(
                state["memory_owner_scope"],
                {"kind": "project", "owner_id": "project-a"},
            )
            self.assertEqual(state["project_id"], "project-a")

    def test_request_state_rejects_conflicting_owner_arguments(self):
        manager = RequestStateManager()
        with self.assertRaisesRegex(ValueError, "mutually exclusive"):
            manager.create(
                "request-conflict",
                "provider",
                "bad",
                conversation_id="chat-a",
                project_id="project-a",
            )

    def test_request_state_rejects_scope_identity_mismatch(self):
        manager = RequestStateManager()
        with self.assertRaisesRegex(ValueError, "does not match"):
            manager.create(
                "request-mismatch",
                "provider",
                "bad",
                conversation_id="chat-a",
                memory_owner_scope=MemoryOwnerScope.conversation("chat-b"),
            )


if __name__ == "__main__":
    unittest.main()
