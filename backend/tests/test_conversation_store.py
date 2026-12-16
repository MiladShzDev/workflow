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

    def test_empty_conversations_are_not_listed_until_a_message_is_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(directory)
            empty = store.create()
            active = store.create()
            store.append_message(active["conversation_id"], "user", "first operation")

            listed_ids = [item["conversation_id"] for item in store.list()]

            self.assertNotIn(empty["conversation_id"], listed_ids)
            self.assertIn(active["conversation_id"], listed_ids)
            self.assertIsNotNone(store.get(empty["conversation_id"]))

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

    def test_request_id_makes_message_append_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(directory)
            conversation_id = store.create()["conversation_id"]
            first = store.append_message(conversation_id, "user", "hello", request_id="request-1")
            duplicate = store.append_message(conversation_id, "user", "hello again", request_id="request-1")
            self.assertNotEqual(first["appended_message"]["message_id"], "")
            self.assertTrue(duplicate["duplicate"])
            self.assertEqual(store.get(conversation_id)["message_count"], 1)
            self.assertEqual(store.find_request_conversation("request-1"), conversation_id)

    def test_correlated_user_message_status_can_be_finalized(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(directory)
            conversation_id = store.create()["conversation_id"]
            store.append_message(conversation_id, "user", "question", status="pending", request_id="request-2")
            self.assertTrue(store.set_request_message_status("request-2", "user", "complete"))
            context = store.context(conversation_id)
            self.assertEqual([message["content"] for message in context["messages"]], ["question"])

    def test_truncate_from_user_message_replaces_turn_and_removes_following_messages(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(directory)
            conversation_id = store.create()["conversation_id"]
            store.append_message(conversation_id, "user", "keep this turn")
            target = store.append_message(conversation_id, "user", "old prompt")
            target_id = target["appended_message"]["message_id"]
            store.append_message(conversation_id, "assistant", "old answer")
            store.append_message(conversation_id, "user", "later prompt")
            store.append_message(conversation_id, "assistant", "later answer")

            result = store.truncate_from_user_message(conversation_id, target_id)

            self.assertEqual(
                [(message["role"], message["content"]) for message in result["messages"]],
                [("user", "keep this turn")],
            )
            store.append_message(conversation_id, "user", "edited prompt")
            self.assertEqual(
                [message["content"] for message in store.get_transcript(conversation_id)["messages"]],
                ["keep this turn", "edited prompt"],
            )

    def test_truncate_rejects_assistant_message(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(directory)
            conversation_id = store.create()["conversation_id"]
            result = store.append_message(conversation_id, "assistant", "not editable")
            with self.assertRaises(ValueError):
                store.truncate_from_user_message(
                    conversation_id,
                    result["appended_message"]["message_id"],
                )

    def test_delete_removes_conversation_and_its_future_context(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConversationStore(directory)
            conversation_id = store.create()["conversation_id"]
            store.append_message(conversation_id, "user", "private context")

            self.assertTrue(store.delete(conversation_id))
            self.assertIsNone(store.get(conversation_id))
            self.assertIsNone(store.get_transcript(conversation_id))
            self.assertIsNone(store.context(conversation_id))
            self.assertFalse(store.delete(conversation_id))


if __name__ == "__main__":
    unittest.main()
