import tempfile
import unittest

from agent.computer_use.data_envelope import (
    ComputerUseDataDirection,
    ComputerUseDataSensitivity,
)
from agent.computer_use.operation_text_staging import (
    OperationTextStager,
    OperationTextStagingError,
)
from agent.computer_use.payload_store import ComputerUsePayloadStore


def _proposal(*, actions=None, bindings=None):
    return {
        "scope": {
            "allowed_action_types": actions or ["TYPE_TEXT"],
        },
        "content_bindings": bindings if bindings is not None else [{"text": "سلام"}],
    }


class OperationTextStagingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = ComputerUsePayloadStore(self.temp.name)
        self.addCleanup(self.store.close)
        self.stager = OperationTextStager(self.store)

    def test_stages_exact_text_as_request_owned_content(self):
        proposal = _proposal()
        prepared = self.stager.prepare(proposal, request_id="request-1")
        binding = prepared["content_bindings"][0]
        self.assertEqual(binding["media_type"], "text/plain")
        self.assertEqual(binding["encoding"], "utf-8")
        self.assertEqual(binding["binding_mode"], "exact")
        self.assertEqual(
            self.store.read(binding["content_id"], request_id="request-1"),
            "سلام".encode("utf-8"),
        )
        stored = self.store.describe(binding["content_id"], request_id="request-1")
        self.assertIs(stored.direction, ComputerUseDataDirection.COMPUTER_TO_AGENT)
        self.assertIs(stored.sensitivity, ComputerUseDataSensitivity.CONFIDENTIAL)
        self.assertEqual(proposal["content_bindings"], [{"text": "سلام"}])

    def test_rejects_text_outside_native_input_bounds(self):
        for text in ("", "x" * 21, "line\nbreak"):
            with self.subTest(text=text):
                with self.assertRaises(OperationTextStagingError):
                    self.stager.prepare(
                        _proposal(bindings=[{"text": text}]),
                        request_id="request-1",
                    )

    def test_rejects_forged_or_unowned_payload_metadata(self):
        binding = {
            "content_id": "unowned",
            "media_type": "text/plain",
            "encoding": "utf-8",
            "byte_length": 4,
            "sha256": "a" * 64,
            "binding_mode": "exact",
        }
        with self.assertRaises(OperationTextStagingError):
            self.stager.prepare(_proposal(bindings=[binding]), request_id="request-1")

    def test_non_text_operation_cannot_smuggle_content(self):
        with self.assertRaises(OperationTextStagingError):
            self.stager.prepare(
                _proposal(actions=["LAUNCH_APPLICATION"]),
                request_id="request-1",
            )

    def test_non_text_operation_without_content_is_unchanged(self):
        proposal = _proposal(actions=["LAUNCH_APPLICATION"], bindings=[])
        self.assertEqual(
            self.stager.prepare(proposal, request_id="request-1"),
            proposal,
        )


if __name__ == "__main__":
    unittest.main()
