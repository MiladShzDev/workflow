import hashlib
import json
import unittest
from unittest.mock import Mock

from agent.computer_use.capability import CapabilityAccessMode
from agent.computer_use.capability_registry import TrustedCapabilityRegistry
from agent.computer_use.evidence import EvidenceCompleteness, EvidenceSourceKind
from agent.computer_use.process_evidence_adapter import ProcessEvidenceAdapter
from agent.process_manager import ManagedProcessSnapshot, TerminalResultSnapshot


class ProcessEvidenceAdapterTests(unittest.TestCase):
    def setUp(self):
        self.manager = Mock()
        self.registry = TrustedCapabilityRegistry()
        self.adapter = ProcessEvidenceAdapter(self.manager, self.registry)
        self.registry.register(self.adapter)

    def test_declares_read_only_process_capability_without_dispatch(self):
        descriptor, = self.adapter.capabilities
        self.assertEqual(self.adapter.adapter_id, "process.manager")
        self.assertEqual(descriptor.capability_id, "process.terminal")
        self.assertEqual(descriptor.access_mode, CapabilityAccessMode.READ_ONLY)
        self.assertEqual(
            descriptor.operations,
            ("list_managed_processes", "read_terminal_results"),
        )
        self.assertEqual(descriptor.target_kinds, ("request",))
        self.assertFalse(hasattr(self.adapter, "execute"))

    def test_lists_only_request_owned_managed_process_metadata(self):
        self.manager.snapshot_active_processes.return_value = (
            ManagedProcessSnapshot(1234, "flutter", "running", "2026-11-05T12:00:00+00:00"),
        )
        envelope = self.adapter.list_managed_processes(request_id="request-1")
        raw = self.adapter.read_evidence(
            request_id="request-1", content_ref=envelope.content_ref
        )
        self.assertEqual(envelope.source_kind, EvidenceSourceKind.PROCESS_TERMINAL)
        self.assertEqual(envelope.target_kind, "request")
        self.assertEqual(envelope.target_id, "request-1")
        self.assertEqual(envelope.locator, "managed-processes")
        self.assertEqual(envelope.content_sha256, hashlib.sha256(raw).hexdigest())
        self.assertEqual(
            json.loads(raw),
            {
                "processes": [
                    {
                        "process_id": 1234,
                        "executable": "flutter",
                        "state": "running",
                        "started_at": "2026-11-05T12:00:00+00:00",
                    }
                ]
            },
        )
        self.manager.snapshot_active_processes.assert_called_once_with("request-1")
        self.assertIsNone(
            self.adapter.read_evidence(
                request_id="request-2", content_ref=envelope.content_ref
            )
        )

    def test_reads_bounded_terminal_results_as_untrusted_evidence(self):
        self.manager.read_terminal_results.return_value = (
            TerminalResultSnapshot(
                1234, "flutter", 1, "test output", "warning", False, False,
                True, "2026-11-05T12:00:01+00:00",
            ),
        )
        envelope = self.adapter.read_terminal_results(request_id="request-1")
        payload = json.loads(
            self.adapter.read_evidence(
                request_id="request-1", content_ref=envelope.content_ref
            )
        )
        self.assertEqual(envelope.completeness, EvidenceCompleteness.TRUNCATED)
        self.assertEqual(payload["results"][0]["stdout"], "test output")
        self.assertEqual(payload["results"][0]["stderr"], "warning")
        self.assertTrue(payload["results"][0]["output_truncated"])
        self.manager.read_terminal_results.assert_called_once_with("request-1")

    def test_rejects_invalid_request_identity_before_reading_manager(self):
        for request_id in ("", " request-1", "../other", "bad\x00id"):
            with self.subTest(request_id=request_id), self.assertRaises(ValueError):
                self.adapter.list_managed_processes(request_id=request_id)
        self.manager.snapshot_active_processes.assert_not_called()

    def test_rejects_invalid_or_oversized_manager_snapshot(self):
        self.manager.snapshot_active_processes.return_value = [object()]
        with self.assertRaises(ValueError):
            self.adapter.list_managed_processes(request_id="request-1")
        self.manager.snapshot_active_processes.return_value = (
            ManagedProcessSnapshot(1, "one", "running", "2026-11-05T12:00:00+00:00"),
            ManagedProcessSnapshot(2, "two", "running", "2026-11-05T12:00:00+00:00"),
            ManagedProcessSnapshot(3, "three", "running", "2026-11-05T12:00:00+00:00"),
        )
        with self.assertRaises(ValueError):
            self.adapter.list_managed_processes(request_id="request-1")


if __name__ == "__main__":
    unittest.main()
