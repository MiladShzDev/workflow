"""Opt-in live macOS Preview import smoke test.

Run on a logged-in macOS desktop with Preview available:
MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v

The test verifies managed open dispatch and Preview's document list. A human
must additionally confirm that the PNG is visibly rendered without an error UI.
"""
import os
import struct
import tempfile
import time
import unittest
import zlib
from pathlib import Path

from agent.computer_use.data_envelope import ComputerUseDataDirection
from agent.computer_use.macos_payload_transfer import MacOSPayloadTransfer
from agent.computer_use.payload_store import ComputerUsePayloadStore
from agent.process_manager import ProcessManager


def _png_fixture() -> bytes:
    width = height = 64
    rows = b"".join(
        b"\\x00" + b"".join(
            bytes((255, 80, 0) if (x // 8 + y // 8) % 2 else (20, 80, 220))
            for x in range(width)
        )
        for y in range(height)
    )

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    return (
        b"\\x89PNG\\r\\n\\x1a\\n"
        + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )

@unittest.skipUnless(
    os.environ.get("MYAGENT_REAL_PAYLOAD_IMPORT") == "1" and os.name == "posix",
    "set MYAGENT_REAL_PAYLOAD_IMPORT=1 on macOS to run the live Preview smoke",
)
class MacOSPayloadTransferRealSmokeTests(unittest.TestCase):
    def test_opens_real_png_in_preview_and_registers_document(self):
        import platform
        if platform.system() != "Darwin":
            self.skipTest("live Preview import requires macOS")

        with tempfile.TemporaryDirectory(prefix="myagent-preview-smoke-") as root:
            root_path = Path(root)
            store = ComputerUsePayloadStore(root_path / "payloads")
            process_manager = ProcessManager()
            transfer = MacOSPayloadTransfer(
                store, process_manager, staging_dir=root_path / "staging",
                ttl_seconds=300,
            )
            request_id = "live-preview-smoke"
            try:
                envelope = store.stage(
                    data=_png_fixture(),
                    direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
                    media_type="image/png",
                    source="local-smoke-fixture",
                    destination="Preview",
                    request_id=request_id,
                )
                result = transfer.open_approved_payload(
                    payload_ref=envelope.payload_ref,
                    request_id=request_id,
                    expected_sha256=envelope.sha256,
                    expected_media_type="image/png",
                    target_application="Preview",
                    timeout_seconds=20,
                )
                self.assertTrue(result.success, result.message)
                self.assertEqual(result.status, "dispatched_unverified")
                staged_path = transfer._records[result.transfer_ref].path
                self.assertTrue(staged_path.is_file())
                self.assertEqual(staged_path.read_bytes(), _png_fixture())

                deadline = time.monotonic() + 15
                document_names = ""
                while time.monotonic() < deadline:
                    probe = process_manager.run(
                        "/usr/bin/osascript",
                        ["-e", 'tell application "Preview" to get name of every document'],
                        Path.cwd(),
                        5,
                    )
                    if probe.success:
                        document_names = probe.stdout
                        if staged_path.name in document_names:
                            break
                    time.sleep(0.5)
                self.assertIn(
                    staged_path.name,
                    document_names,
                    "Preview did not report the staged PNG as an open document",
                )
                print(
                    "LIVE CHECK: Preview lists the PNG. Confirm visually that the "
                    "64x64 checkerboard image is rendered and no import/error dialog is present."
                )
            finally:
                transfer.close()
                store.close()


if __name__ == "__main__":
    unittest.main()
