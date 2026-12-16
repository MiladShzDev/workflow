from __future__ import annotations

import struct
import unittest
from io import BytesIO

from PIL import Image, ImageDraw

from agent.inference.avi_video_inspector import (
    AviVideoInspectionError,
    inspect_avi_video,
)


def _chunk(tag: bytes, payload: bytes) -> bytes:
    padding = b"\x00" if len(payload) & 1 else b""
    return tag + struct.pack("<I", len(payload)) + payload + padding


def _list_chunk(kind: bytes, *children: bytes) -> bytes:
    return _chunk(b"LIST", kind + b"".join(children))


def _jpeg(width: int, height: int, color: tuple[int, int, int]) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


def _avi(
    frames: tuple[bytes, ...],
    *,
    width: int = 32,
    height: int = 24,
    fps: int = 8,
    codec: bytes = b"MJPG",
    start: int = 0,
) -> bytes:
    count = len(frames)
    main_header = struct.pack(
        "<14I", 1_000_000 // fps, 0, 0, 0, count, 0, 1, 0,
        width, height, 0, 0, 0, 0,
    )
    stream_header = struct.pack(
        "<4s4sIHH8I4h", b"vids", codec, 0, 0, 0,
        0, 1, fps, start, count, 0, 0, 0, 0, 0, width, height,
    )
    bitmap_header = struct.pack(
        "<IiiHH4sIiiII", 40, width, height, 1, 24, codec, 0, 0, 0, 0, 0,
    )
    headers = _list_chunk(
        b"hdrl",
        _chunk(b"avih", main_header),
        _list_chunk(
            b"strl",
            _chunk(b"strh", stream_header),
            _chunk(b"strf", bitmap_header),
        ),
    )
    body = b"AVI " + headers + _list_chunk(
        b"movi", *(_chunk(b"00dc", frame) for frame in frames)
    )
    return b"RIFF" + struct.pack("<I", len(body)) + body


class AviVideoInspectorTests(unittest.TestCase):
    def test_decodes_every_frame_and_reports_rational_timestamps_and_uniform_signal(self):
        frame = _jpeg(32, 24, (128, 128, 128))
        metadata = inspect_avi_video(_avi((frame, frame, frame, frame)))

        self.assertEqual(metadata["decoded_frame_count"], 4)
        self.assertEqual(metadata["frame_count"], 4)
        self.assertEqual(metadata["timestamp_start_seconds"], 0.0)
        self.assertEqual(metadata["timestamp_end_seconds"], 3 / 8)
        self.assertEqual(metadata["timestamp_interval_seconds"], 1 / 8)
        self.assertTrue(metadata["timestamp_monotonic"])
        self.assertEqual(metadata["visual_content_signal"], "gray_near_uniform")
        self.assertEqual(metadata["near_uniform_frame_count"], 4)
        self.assertAlmostEqual(metadata["mean_red"], 128.0, delta=2.0)
        self.assertAlmostEqual(metadata["mean_green"], 128.0, delta=2.0)
        self.assertAlmostEqual(metadata["mean_blue"], 128.0, delta=2.0)

    def test_varied_frames_are_not_flagged_as_near_uniform(self):
        frames = []
        for base, accent in (
            ((240, 20, 20), (20, 240, 20)),
            ((20, 240, 20), (20, 20, 240)),
            ((20, 20, 240), (240, 240, 20)),
            ((240, 240, 20), (20, 20, 20)),
        ):
            image = Image.new("RGB", (32, 24), base)
            ImageDraw.Draw(image).rectangle((0, 0, 15, 23), fill=accent)
            buffer = BytesIO()
            image.save(buffer, format="JPEG", quality=85)
            frames.append(buffer.getvalue())
        metadata = inspect_avi_video(_avi(tuple(frames)))
        self.assertEqual(metadata["visual_content_signal"], "varied")
        self.assertEqual(metadata["decoded_frame_count"], 4)

    def test_black_and_white_frames_are_flagged_as_blank_visual_signal(self):
        frames = (
            _jpeg(32, 24, (0, 0, 0)),
            _jpeg(32, 24, (255, 255, 255)),
        )
        metadata = inspect_avi_video(_avi(frames))
        self.assertEqual(metadata["blank_frame_count"], 2)
        self.assertEqual(metadata["visual_content_signal"], "blank_or_near_uniform")

    def test_corrupt_frame_payload_is_rejected(self):
        with self.assertRaisesRegex(AviVideoInspectionError, "frame_decode_failed"):
            inspect_avi_video(_avi((b"not-a-jpeg",)))

    def test_nonzero_stream_start_is_rejected(self):
        frame = _jpeg(32, 24, (20, 40, 60))
        with self.assertRaisesRegex(AviVideoInspectionError, "metadata_inconsistent"):
            inspect_avi_video(_avi((frame,), start=1))

    def test_non_mjpeg_codec_is_rejected(self):
        frame = _jpeg(32, 24, (20, 40, 60))
        with self.assertRaisesRegex(AviVideoInspectionError, "metadata_inconsistent"):
            inspect_avi_video(_avi((frame,), codec=b"XVID"))


if __name__ == "__main__":
    unittest.main()
