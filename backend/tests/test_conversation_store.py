import tempfile
import unittest

from agent.storage.conversation_store import ConversationStore


class ConversationStoreTests(unittest.TestCase):
    def test_transcript_survives_store_recreation(self):
        with tempfile.TemporaryDirectory() as directory:
            first = ConversationStore(directory)
            conversation = first.create()
            conversation_id = conversation["conversation_id"]
            first.append_message(conversation_id, "user", "Remember this")
            first.append_message(conversation_id, "assistant", "I will use this context")

            reopened = ConversationStore(directory)
            transcript = reopened.get(conversation_id)
            self.assertEqual(transcript["message_count"], 2)
            context = reopened.context(conversation_id)
            self.assertEqual([item["role"] for item in context["messages"]], ["user", "assistant"])

    def test_conversations_are_isolated(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(directory)
            first = store.create()
            second = store.create()
            store.append_message(first["conversation_id"], "user", "private to first")
            context = store.context(second["conversation_id"])
            self.assertEqual(context["messages"], [])

    def test_context_budget_keeps_only_recent_messages(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(directory)
            conversation = store.create()
            conversation_id = conversation["conversation_id"]
            store.append_message(conversation_id, "user", "old message")
            store.append_message(conversation_id, "assistant", "older answer")
            store.append_message(conversation_id, "user", "recent")
            context = store.context(conversation_id, max_chars=6)
            self.assertEqual([item["content"] for item in context["messages"]], ["recent"])
            self.assertLessEqual(context["context_chars"], 6)

    def test_failed_turn_is_not_in_context_but_remains_in_transcript(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(directory)
            conversation = store.create()
            conversation_id = conversation["conversation_id"]
            store.append_message(conversation_id, "assistant", "provider failed", status="failed")
            self.assertEqual(store.context(conversation_id)["messages"], [])
            self.assertEqual(store.get(conversation_id)["message_count"], 1)

    def test_delete_removes_conversation(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(directory)
            conversation_id = store.create()["conversation_id"]
            self.assertTrue(store.delete(conversation_id))
            self.assertIsNone(store.get(conversation_id))


if __name__ == "__main__":
    unittest.main()
