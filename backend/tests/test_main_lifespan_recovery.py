import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import main


class MainLifespanRecoveryTests(unittest.TestCase):
    def test_operation_recovery_precedes_request_lifecycle_recovery(self):
        events = []
        with (
            patch.object(main.container, "start_computer_use_payload_resources"),
            patch.object(
                main.approval_store,
                "recover_interrupted_executions",
                side_effect=lambda: events.append("legacy_executions"),
            ),
            patch.object(
                main.workspace_operation_store,
                "recover_interrupted_executions",
                side_effect=lambda: events.append("workspace_operations"),
            ),
            patch.object(
                main.approval_store,
                "recover_interrupted_operations",
                side_effect=lambda: events.append("operations"),
            ),
            patch.object(
                main.container.request_manager,
                "recover_interrupted_requests",
                side_effect=lambda: events.append("requests"),
            ),
            patch.object(
                main.container.computer_use_disclosure_store,
                "recover_interrupted_releases",
            ),
            patch.object(main, "reconcile_terminal_conversation_turns"),
            patch.object(main.container, "cleanup_expired_computer_use_payloads"),
            patch.object(main.container, "close"),
        ):
            with TestClient(main.app):
                pass

        self.assertIn("operations", events)
        self.assertIn("workspace_operations", events)
        self.assertIn("requests", events)
        self.assertLess(events.index("operations"), events.index("requests"))
        self.assertLess(events.index("workspace_operations"), events.index("requests"))


if __name__ == "__main__":
    unittest.main()
