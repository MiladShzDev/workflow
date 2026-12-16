from __future__ import annotations

import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from agent.computer_use.provider_tool_interaction_lifecycle import (
    ProviderToolInteractionLifecycle,
    ProviderToolInteractionLifecycleError,
)
from agent.computer_use.session_domain import (
    build_policy_fingerprint,
    create_session_snapshot,
)
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class ProviderToolMediatorLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.requests = RequestStateManager(RequestStore(str(root / "requests")))
        self.sessions = ComputerUseSessionStore(root / "sessions")
        now = datetime.now(UTC)
        snapshot = create_session_snapshot(
            session_id="a" * 32,
            request_id="request-1",
            conversation_id="b" * 32,
            provider_id="provider-primary",
            model_id="model-primary",
            provider_fingerprint="c" * 64,
            policy_fingerprint=build_policy_fingerprint(),
            created_at=now,
            deadline_at=now + timedelta(minutes=5),
        )
        self.sessions.create(snapshot, idempotency_key="session-create:request-1")
        self.requests.requests["request-1"] = {
            "request_id": "request-1",
            "conversation_id": "b" * 32,
            "computer_use_provider_id": "provider-primary",
            "computer_use_model_id": "model-primary",
            "computer_use_provider_fingerprint": "c" * 64,
            "computer_use_enabled": True,
            "computer_use_execution_admitted": False,
            "status": "running",
            "deadline_at": (now + timedelta(minutes=5)).isoformat(),
        }
        self.lifecycle = ProviderToolInteractionLifecycle(
            request_state_manager=self.requests,
            session_store=self.sessions,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_mediator_invocation_is_durably_one_shot_per_interaction(self):
        handle = self.lifecycle.begin_request_interaction("request-1")
        revision_before_claim = self.sessions.get(handle.session_id)["revision"]
        claimed = self.lifecycle.claim_mediator_invocation(
            handle,
            mediator_provider_id="provider-mediator",
            mediator_model_id="model-mediator",
            mediator_provider_fingerprint="d" * 64,
            mediator_config_revision="revision-1",
            task_projection_sha256="e" * 64,
        )
        self.assertEqual(claimed["revision"], revision_before_claim + 1)
        events = self.sessions.list_events(handle.session_id)
        attempts = [
            event for event in events
            if event["event_type"] == "MediatorInvocationStarted"
        ]
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0]["payload"]["task_projection_sha256"], "e" * 64)
        with self.assertRaises(ProviderToolInteractionLifecycleError):
            self.lifecycle.claim_mediator_invocation(
                handle,
                mediator_provider_id="provider-mediator",
                mediator_model_id="model-mediator",
                mediator_provider_fingerprint="d" * 64,
                mediator_config_revision="revision-1",
                task_projection_sha256="e" * 64,
            )
        self.assertEqual(
            len([
                event for event in self.sessions.list_events(handle.session_id)
                if event["event_type"] == "MediatorInvocationStarted"
            ]),
            1,
        )

    def test_mediator_claim_rejects_primary_identity_substitution(self):
        handle = self.lifecycle.begin_request_interaction("request-1")
        with self.assertRaises(ProviderToolInteractionLifecycleError):
            self.lifecycle.claim_mediator_invocation(
                handle,
                mediator_provider_id="provider-primary",
                mediator_model_id="other-model",
                mediator_provider_fingerprint="d" * 64,
                mediator_config_revision="revision-1",
                task_projection_sha256="e" * 64,
            )


if __name__ == "__main__":
    unittest.main()
