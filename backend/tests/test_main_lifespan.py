import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient


class ApplicationLifespanTests(unittest.TestCase):
    def test_startup_reconciles_recovered_task_conversations(self):
        from main import app

        with patch("main.reconcile_terminal_conversation_turns") as reconcile, patch(
            "main.approval_store.recover_interrupted_executions", return_value=0
        ) as recover:
            with TestClient(app):
                pass

        recover.assert_called_once_with()
        reconcile.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
