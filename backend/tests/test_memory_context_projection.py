import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from agent.context.memory_context_projection import MemoryContextProjection
from agent.core.memory_owner_scope import MemoryOwnerScope


class MemoryContextProjectionTests(unittest.TestCase):
    def test_response_only_conversation_reads_only_exact_bounded_transcript(self):
        store = Mock()
        store.context.return_value = {
            "conversation_id": "conversation-a",
            "messages": [
                {"role": "user", "content": "Earlier question", "status": "complete"},
                {"role": "assistant", "content": "Earlier answer", "status": "partial"},
            ],
            "context_chars": 30,
            "max_chars": 12_000,
        }

        projected = MemoryContextProjection.provider_prompt(
            "Latest question",
            MemoryOwnerScope.conversation("conversation-a"),
            store,
            semantic_intent=SimpleNamespace(requires_execution=False),
        )

        store.context.assert_called_once_with("conversation-a", max_chars=12_000)
        self.assertIn("user: Earlier question", projected)
        self.assertIn("assistant: Earlier answer", projected)
        self.assertTrue(projected.endswith("Latest user message:\nLatest question"))

    def test_project_and_ephemeral_never_read_conversation_store(self):
        store = Mock()
        for scope in (
            MemoryOwnerScope.project("project-a"),
            MemoryOwnerScope.ephemeral(),
        ):
            with self.subTest(scope=scope):
                self.assertEqual(
                    MemoryContextProjection.provider_prompt(
                        "Do the task",
                        scope,
                        store,
                        semantic_intent=SimpleNamespace(requires_execution=False),
                    ),
                    "Do the task",
                )
        store.context.assert_not_called()

    def test_execution_intent_does_not_receive_conversation_transcript(self):
        store = Mock()
        projected = MemoryContextProjection.provider_prompt(
            "Create the requested artifact",
            MemoryOwnerScope.conversation("conversation-a"),
            store,
            semantic_intent=SimpleNamespace(requires_execution=True),
        )
        self.assertEqual(projected, "Create the requested artifact")
        store.context.assert_not_called()

    def test_response_only_without_conversation_store_fails_closed(self):
        with self.assertRaisesRegex(RuntimeError, "store is unavailable"):
            MemoryContextProjection.provider_prompt(
                "Hello",
                MemoryOwnerScope.conversation("conversation-a"),
                None,
                semantic_intent={"requires_execution": False},
            )

    def test_missing_or_malformed_conversation_projection_fails_closed(self):
        store = Mock()
        store.context.return_value = None
        with self.assertRaisesRegex(RuntimeError, "projection is unavailable"):
            MemoryContextProjection.provider_prompt(
                "Hello",
                MemoryOwnerScope.conversation("conversation-a"),
                store,
                semantic_intent={"requires_execution": False},
            )

        store.context.return_value = {
            "conversation_id": "conversation-a",
            "messages": [{"role": "user"}],
            "context_chars": 0,
            "max_chars": 12_000,
        }
        with self.assertRaisesRegex(ValueError, "projection is malformed"):
            MemoryContextProjection.provider_prompt(
                "Hello",
                MemoryOwnerScope.conversation("conversation-a"),
                store,
                semantic_intent={"requires_execution": False},
            )

    def test_wrong_conversation_projection_identity_fails_closed(self):
        store = Mock()
        store.context.return_value = {
            "conversation_id": "conversation-b",
            "messages": [{"role": "user", "content": "foreign transcript", "status": "complete"}],
            "context_chars": 18,
            "max_chars": 12_000,
        }
        with self.assertRaisesRegex(RuntimeError, "projection is unavailable"):
            MemoryContextProjection.provider_prompt(
                "Hello",
                MemoryOwnerScope.conversation("conversation-a"),
                store,
                semantic_intent={"requires_execution": False},
            )
        store.context.assert_called_once_with("conversation-a", max_chars=12_000)

    def test_conversation_projection_rejects_over_budget_or_ineligible_turns(self):
        store = Mock()
        store.context.return_value = {
            "conversation_id": "conversation-a",
            "messages": [
                {"role": "user", "content": "x" * 12_001, "status": "complete"},
            ],
            "context_chars": 12_001,
            "max_chars": 12_000,
        }
        with self.assertRaisesRegex(RuntimeError, "projection is unavailable"):
            MemoryContextProjection.provider_prompt(
                "Hello",
                MemoryOwnerScope.conversation("conversation-a"),
                store,
                semantic_intent={"requires_execution": False},
            )

        store.context.return_value = {
            "conversation_id": "conversation-a",
            "messages": [
                {"role": "user", "content": "pending", "status": "pending"},
            ],
            "context_chars": 7,
            "max_chars": 12_000,
        }
        with self.assertRaisesRegex(ValueError, "projection is malformed"):
            MemoryContextProjection.provider_prompt(
                "Hello",
                MemoryOwnerScope.conversation("conversation-a"),
                store,
                semantic_intent={"requires_execution": False},
            )

    def test_project_execution_resolves_only_exact_project_context(self):
        project = SimpleNamespace(project_id="project-a")
        resolver = Mock(return_value=project)
        transient = Mock()

        resolved = MemoryContextProjection.execution_context(
            MemoryOwnerScope.project("project-a"),
            project_context_resolver=resolver,
            transient_context_factory=transient,
        )

        self.assertIs(resolved, project)
        resolver.assert_called_once_with("project-a")
        transient.assert_not_called()

    def test_conversation_and_ephemeral_execution_use_transient_context(self):
        resolver = Mock(side_effect=AssertionError("ProjectContext must not be read"))
        transient = Mock(return_value=object())
        for scope in (
            MemoryOwnerScope.conversation("conversation-a"),
            MemoryOwnerScope.ephemeral(),
        ):
            with self.subTest(scope=scope):
                result = MemoryContextProjection.execution_context(
                    scope,
                    project_context_resolver=resolver,
                    transient_context_factory=transient,
                )
                self.assertIsNotNone(result)
        resolver.assert_not_called()
        self.assertEqual(transient.call_count, 2)

    def test_wrong_project_context_identity_fails_closed(self):
        with self.assertRaisesRegex(RuntimeError, "does not match"):
            MemoryContextProjection.execution_context(
                MemoryOwnerScope.project("project-a"),
                project_context_resolver=lambda _project_id: SimpleNamespace(
                    project_id="project-b"
                ),
                transient_context_factory=object,
            )

    def test_explicit_engine_owner_must_match_project_and_persistence_flag(self):
        scope = MemoryOwnerScope.project("project-a")
        self.assertEqual(
            MemoryContextProjection.execution_owner_scope(
                "project-a",
                persist_project_context=True,
                memory_owner_scope=scope,
            ),
            scope,
        )
        with self.assertRaisesRegex(ValueError, "does not match"):
            MemoryContextProjection.execution_owner_scope(
                "project-b",
                persist_project_context=True,
                memory_owner_scope=scope,
            )
        with self.assertRaisesRegex(ValueError, "Non-Project"):
            MemoryContextProjection.execution_owner_scope(
                None,
                persist_project_context=True,
                memory_owner_scope=MemoryOwnerScope.ephemeral(),
            )


if __name__ == "__main__":
    unittest.main()
