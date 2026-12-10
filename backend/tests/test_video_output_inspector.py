from __future__ import annotations

import struct
import unittest

from agent.inference.video_output_inspector import (
    VideoOutputInspectionError,
    inspect_video_output,
)


def _box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def _fullbox(kind: bytes, payload: bytes) -> bytes:
    return _box(kind, b"\\x00\\x00\\x00\\x00" + payload)


def _mp4(
    *, sample_count: int = 3, width: int = 64, height: int = 48,
    sample_size: int = 10,
) -> bytes:
    ftyp = _box(b"ftyp", b"isom" + struct.pack(">I", 0) + b"isom")
    mdat = _box(b"mdat", b"x" * (sample_count * 10))
    mvhd = _fullbox(
        b"mvhd",
        struct.pack(">IIII", 0, 0, 1000, sample_count * 125) + b"\\x00" * 80,
    )
    mdhd = _fullbox(
        b"mdhd",
        struct.pack(">IIII", 0, 0, 1000, sample_count * 125) + b"\\x00" * 4,
    )
    hdlr = _fullbox(b"hdlr", struct.pack(">I4s", 0, b"vide") + b"\\x00" * 12)
    sample_entry = _box(
        b"avc1",
        b"\\x00" * 24 + struct.pack(">HH", width, height) + b"\\x00" * 8,
    )
    stsd = _fullbox(b"stsd", struct.pack(">I", 1) + sample_entry)
    stts = _fullbox(
        b"stts", struct.pack(">III", 1, sample_count, 125)
    )
    stsz = _fullbox(b"stsz", struct.pack(">II", sample_size, sample_count))
    stbl = _box(b"stbl", stsd + stts + stsz)
    minf = _box(b"minf", stbl)
    mdia = _box(b"mdia", mdhd + hdlr + minf)
    trak = _box(b"trak", mdia)
    moov = _box(b"moov", mvhd + trak)
    return ftyp + mdat + moov


class VideoOutputInspectorTests(unittest.TestCase):
    def test_inspects_mp4_container_codec_dimensions_and_timing(self):
        result = inspect_video_output(_mp4(), media_type="video/mp4")
        self.assertEqual(result["container"], "mp4")
        self.assertEqual(result["codec"], "avc1")
        self.assertEqual((result["width"], result["height"]), (64, 48))
        self.assertEqual(result["frame_count"], 3)
        self.assertAlmostEqual(result["fps"], 8.0)
        self.assertAlmostEqual(result["duration_seconds"], 0.375)
        self.assertEqual(result["inspection_level"], "container_and_timing")
        self.assertIsNone(result["decoded_frame_count"])
        self.assertEqual(result["visual_content_signal"], "unavailable")

    def test_rejects_mismatched_media_type(self):
        with self.assertRaisesRegex(VideoOutputInspectionError, "media_type_mismatch"):
            inspect_video_output(_mp4(), media_type="video/x-msvideo")

    def test_rejects_sample_count_mismatch(self):
        malformed = _mp4()
        # The sample-size table's count is the final uint32 in the stsz payload.
        marker = _fullbox(b"stsz", struct.pack(">II", 10, 3))
        self.assertIn(marker, malformed)
        malformed = malformed.replace(marker, _fullbox(b"stsz", struct.pack(">II", 10, 4)), 1)
        with self.assertRaises(VideoOutputInspectionError):
            inspect_video_output(malformed, media_type="video/mp4")

    def test_rejects_sample_bytes_that_exceed_mdat_payload(self):
        with self.assertRaisesRegex(VideoOutputInspectionError, "sample_data_exceeds_mdat"):
            inspect_video_output(
                _mp4(sample_size=11), media_type="video/mp4"
            )

    def test_rejects_unsupported_container(self):
        with self.assertRaisesRegex(VideoOutputInspectionError, "format_unsupported"):
            inspect_video_output(b"\\x00" * 32)


if __name__ == "__main__":
    unittest.main()
