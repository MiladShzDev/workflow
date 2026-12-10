import struct
import unittest
import zlib
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from agent.computer_use.visual_evidence_store import (
    VisualEvidenceStore,
    VisualEvidenceValidationError,
)


def _chunk(kind: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload)) + kind + payload
        + struct.pack(">I", zlib.crc32(kind + payload) & 0xffffffff)
    )


def _png(width: int = 1, height: int = 1) -> bytes:
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    raw = b"\x00" + b"\x00\x00\x00\xff"
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(raw)) + _chunk(b"IEND", b"")


class VisualEvidenceStoreTests(unittest.TestCase):
    def setUp(self):
        self.store = VisualEvidenceStore()
        self.identity = {
            "operation_id": "o" * 32,
            "approval_id": "a" * 32,
            "request_id": "request-1",
            "conversation_id": "c" * 32,
            "operation_digest": "d" * 64,
            "application_id": "com.example.editor",
            "window_id": 42,
            "window_frame": {"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0},
            "retention_seconds": 30,
        }

    def tearDown(self):
        self.store.clear_request(self.identity["request_id"])

    def _claim_attempt(self):
        identity = {
            key: self.identity[key]
            for key in (
                "operation_id", "approval_id", "request_id", "conversation_id",
                "operation_digest", "application_id",
            )
        }
        return self.store.claim_capture_attempt(**identity, retention_seconds=30)

    def test_stores_one_operation_bound_png_only_in_memory(self):
        self._claim_attempt()
        image = _png()
        metadata = self.store.put(image, **self.identity)
        self.assertEqual(len(metadata["sha256"]), 64)
        self.assertEqual(metadata["window_id"], 42)
        self.assertEqual(metadata["window_frame"], self.identity["window_frame"])
        self.assertEqual(
            self.store.get(
                metadata["reference"], operation_id=self.identity["operation_id"],
                approval_id=self.identity["approval_id"], request_id=self.identity["request_id"],
                conversation_id=self.identity["conversation_id"],
                operation_digest=self.identity["operation_digest"],
            ),
            image,
        )
        self.assertIsNone(self.store.get(
            metadata["reference"], operation_id=self.identity["operation_id"],
            approval_id=self.identity["approval_id"], request_id="foreign-request",
            conversation_id=self.identity["conversation_id"],
            operation_digest=self.identity["operation_digest"],
        ))

    def test_local_ocr_attempt_is_one_shot_and_bound_to_exact_evidence(self):
        self._claim_attempt()
        metadata = self.store.put(_png(), **self.identity)
        claim = {
            "reference": metadata["reference"],
            **{
                key: self.identity[key]
                for key in (
                    "operation_id",
                    "approval_id",
                    "request_id",
                    "conversation_id",
                    "operation_digest",
                    "application_id",
                )
            },
        }
        self.assertFalse(
            self.store.claim_local_ocr_attempt(
                **{**claim, "request_id": "foreign-request"}
            )
        )
        self.assertTrue(self.store.claim_local_ocr_attempt(**claim))
        self.assertFalse(self.store.claim_local_ocr_attempt(**claim))

    def test_local_ocr_attempt_claim_is_atomic_under_concurrency(self):
        self._claim_attempt()
        metadata = self.store.put(_png(), **self.identity)
        claim = {
            "reference": metadata["reference"],
            **{
                key: self.identity[key]
                for key in (
                    "operation_id",
                    "approval_id",
                    "request_id",
                    "conversation_id",
                    "operation_digest",
                    "application_id",
                )
            },
        }
        with ThreadPoolExecutor(max_workers=8) as executor:
            outcomes = list(
                executor.map(
                    lambda _index: self.store.claim_local_ocr_attempt(**claim),
                    range(8),
                )
            )
        self.assertEqual(sum(outcomes), 1)

    def test_local_ocr_attempt_rejects_missing_or_malformed_evidence_identity(self):
        self.assertFalse(
            self.store.claim_local_ocr_attempt(
                "missing-reference",
                operation_id=self.identity["operation_id"],
                approval_id=self.identity["approval_id"],
                request_id=self.identity["request_id"],
                conversation_id=self.identity["conversation_id"],
                operation_digest=self.identity["operation_digest"],
                application_id=self.identity["application_id"],
            )
        )
        self.assertFalse(
            self.store.claim_local_ocr_attempt(
                "x" * 129,
                operation_id=self.identity["operation_id"],
                approval_id=self.identity["approval_id"],
                request_id=self.identity["request_id"],
                conversation_id=self.identity["conversation_id"],
                operation_digest=self.identity["operation_digest"],
                application_id=self.identity["application_id"],
            )
        )

    def test_capture_attempt_is_consumed_even_when_no_image_is_stored(self):
        claim = {
            key: self.identity[key]
            for key in (
                "operation_id", "approval_id", "request_id", "conversation_id",
                "operation_digest", "application_id",
            )
        }
        claim["retention_seconds"] = 120
        self.assertTrue(self.store.claim_capture_attempt(**claim))
        self.assertFalse(self.store.claim_capture_attempt(**claim))

    def test_capture_attempt_is_released_with_its_request(self):
        claim = {
            key: self.identity[key]
            for key in (
                "operation_id", "approval_id", "request_id", "conversation_id",
                "operation_digest", "application_id",
            )
        }
        claim["retention_seconds"] = 120
        self.assertTrue(self.store.claim_capture_attempt(**claim))
        self.assertEqual(self.store.clear_request(self.identity["request_id"]), 0)
        self.assertTrue(self.store.claim_capture_attempt(**claim))

    def test_capture_attempt_rejects_invalid_retention_and_identity(self):
        claim = {
            key: self.identity[key]
            for key in (
                "operation_id", "approval_id", "request_id", "conversation_id",
                "operation_digest", "application_id",
            )
        }
        with self.assertRaises(VisualEvidenceValidationError):
            self.store.claim_capture_attempt(**claim, retention_seconds=0)
        with self.assertRaises(VisualEvidenceValidationError):
            self.store.claim_capture_attempt(
                **{**claim, "operation_digest": "not-a-digest"},
                retention_seconds=30,
            )

    def test_rejects_image_upload_without_a_capture_attempt_claim(self):
        with self.assertRaises(VisualEvidenceValidationError):
            self.store.put(_png(), **self.identity)

    def test_rejects_duplicate_capture_for_one_shot_operation(self):
        self._claim_attempt()
        self.store.put(_png(), **self.identity)
        with self.assertRaises(VisualEvidenceValidationError):
            self.store.put(_png(), **self.identity)

    def test_rejects_invalid_png_crc_and_oversized_pixel_dimensions(self):
        self._claim_attempt()
        image = bytearray(_png())
        image[29] ^= 0x01
        with self.assertRaises(VisualEvidenceValidationError):
            self.store.put(bytes(image), **self.identity)
        with self.assertRaises(VisualEvidenceValidationError):
            self.store.put(_png(4096, 4096), **self.identity)

    def test_rejects_animated_png_chunks(self):
        self._claim_attempt()
        header = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)
        animated = (
            b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", header)
            + _chunk(b"acTL", struct.pack(">II", 2, 0))
            + _chunk(b"IDAT", zlib.compress(b"\x00\x00\x00\x00\xff"))
            + _chunk(b"IEND", b"")
        )
        with self.assertRaises(VisualEvidenceValidationError):
            self.store.put(animated, **self.identity)

    def test_rejects_missing_or_invalid_capture_time_window_frame(self):
        self._claim_attempt()
        for frame in (
            None,
            {"x": 10.0, "y": 20.0, "width": 0.0, "height": 600.0},
            {"x": 10.0, "y": 20.0, "width": float("nan"), "height": 600.0},
            {"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0, "extra": 1.0},
        ):
            with (
                self.subTest(frame=frame),
                self.assertRaises(VisualEvidenceValidationError),
            ):
                self.store.put(_png(), **{**self.identity, "window_frame": frame})

    def test_rejects_invalid_retention_and_byte_limits(self):
        self._claim_attempt()
        with self.assertRaises(VisualEvidenceValidationError):
            self.store.put(_png(), **{**self.identity, "retention_seconds": 31})
        with self.assertRaises(VisualEvidenceValidationError):
            self.store.put(b"x" * (VisualEvidenceStore.MAX_IMAGE_BYTES + 1), **self.identity)

    def test_retention_timer_releases_memory_without_a_follow_up_read(self):
        self._claim_attempt()
        class ImmediateTimer:
            def __init__(self, interval, function, args=()):
                self.function = function
                self.args = args
                self.cancelled = False

            def start(self):
                self.function(*self.args)

            def cancel(self):
                self.cancelled = True

        with patch(
            "agent.computer_use.visual_evidence_store.threading.Timer",
            ImmediateTimer,
        ):
            metadata = self.store.put(
                _png(), **{**self.identity, "retention_seconds": 1}
            )
        self.assertNotIn(metadata["reference"], self.store._entries)
        self.assertEqual(self.store._total_bytes, 0)

    def test_clear_request_releases_operation_owned_image(self):
        self._claim_attempt()
        metadata = self.store.put(_png(), **self.identity)
        self.assertEqual(self.store.clear_request("request-1"), 1)
        self.assertIsNone(self.store.get(
            metadata["reference"], operation_id=self.identity["operation_id"],
            approval_id=self.identity["approval_id"], request_id=self.identity["request_id"],
            conversation_id=self.identity["conversation_id"],
            operation_digest=self.identity["operation_digest"],
        ))
        self.assertEqual(self.store.clear_request("request-1"), 0)


if __name__ == "__main__":
    unittest.main()
