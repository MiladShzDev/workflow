"""Focused contract tests for the pinned FFmpeg output conversion policy."""
import platform
import struct
import unittest
from io import BytesIO

from PIL import Image

from agent.inference.video_transcoder import (
    VideoTranscodeError,
    _target_args,
    _verify_probe_line,
    transcode_video_output,
)


def _avi(width=64, height=64, fps=8, frames=8):
    def chunk(tag, payload):
        padding = b"\x00" if len(payload) & 1 else b""
        return tag + struct.pack("<I", len(payload)) + payload + padding

    def list_chunk(kind, *children):
        return chunk(b"LIST", kind + b"".join(children))

    main_header = struct.pack(
        "<14I", 1_000_000 // fps, 0, 0, 0, frames, 0, 1, 0,
        width, height, 0, 0, 0, 0,
    )
    stream_header = struct.pack(
        "<4s4sIHH8I4h", b"vids", b"MJPG", 0, 0, 0,
        0, 1, fps, 0, frames, 0, 0, 0, 0, 0, width, height,
    )
    bitmap_header = struct.pack(
        "<IiiHH4sIiiII", 40, width, height, 1, 24, b"MJPG", 0, 0, 0, 0, 0,
    )
    headers = list_chunk(
        b"hdrl",
        chunk(b"avih", main_header),
        list_chunk(
            b"strl",
            chunk(b"strh", stream_header),
            chunk(b"strf", bitmap_header),
        ),
    )
    frame_buffer = BytesIO()
    Image.new("RGB", (width, height), (128, 128, 128)).save(
        frame_buffer, format="JPEG", quality=75,
    )
    jpeg_frame = frame_buffer.getvalue()
    frame_chunks = tuple(chunk(b"00dc", jpeg_frame) for _ in range(frames))
    body = b"AVI " + headers + list_chunk(b"movi", *frame_chunks)
    return b"RIFF" + struct.pack("<I", len(body)) + body


class VideoTranscoderContractTests(unittest.TestCase):
    def test_h264_mp4_uses_eight_bit_yuv420(self):
        args = _target_args("mp4", "h264")
        self.assertIn("libx264", args)
        self.assertIn("yuv420p", args)
        self.assertIn("scale=out_range=tv,format=yuv420p", args)
        self.assertIn("-color_range", args)
        self.assertEqual(args[args.index("-color_range") + 1], "tv")
        self.assertIn("avc1", args)

    def test_h265_main10_mp4_uses_ten_bit_hevc(self):
        args = _target_args("mp4", "h265_main10")
        self.assertIn("libx265", args)
        self.assertIn("yuv420p10le", args)
        self.assertIn("main10", args)
        self.assertIn("hvc1", args)

    def test_avi_is_mjpeg_eight_bit(self):
        args = _target_args("avi", "mjpeg")
        self.assertIn("mjpeg", args)
        self.assertIn("yuvj420p", args)
        self.assertIn("avi", args)

    def test_invalid_container_codec_pairs_fail_closed(self):
        for container, codec in (
            ("avi", "h264"), ("avi", "h265_main10"),
            ("mp4", "mjpeg"), ("webm", "h264"),
        ):
            with (
                self.subTest(container=container, codec=codec),
                self.assertRaises(VideoTranscodeError),
            ):
                _target_args(container, codec)

    def test_h264_probe_requires_high_profile_and_eight_bit_pixel_format(self):
        pixel_format, bit_depth, profile = _verify_probe_line(
            "Stream #0:0: Video: h264 (High) (avc1), yuv420p, 480x864",
            "h264",
        )
        self.assertEqual((pixel_format, bit_depth, profile), ("yuv420p", 8, "High"))

    def test_h264_probe_accepts_ffmpeg_high_420_profile_annotation(self):
        pixel_format, bit_depth, profile = _verify_probe_line(
            "Stream #0:0: Video: h264 (High 4:2:0) (avc1), yuv420p(tv), 480x864",
            "h264",
        )
        self.assertEqual((pixel_format, bit_depth, profile), ("yuv420p", 8, "High"))

    def test_h264_probe_rejects_baseline_profile(self):
        with self.assertRaises(VideoTranscodeError):
            _verify_probe_line(
                "Stream #0:0: Video: h264 (Baseline) (avc1), yuv420p, 480x864",
                "h264",
            )

    def test_h265_probe_requires_main10_and_ten_bit_pixel_format(self):
        pixel_format, bit_depth, profile = _verify_probe_line(
            "Stream #0:0: Video: hevc (Main 10) (hvc1), yuv420p10le, 480x864",
            "h265_main10",
        )
        self.assertEqual((pixel_format, bit_depth, profile), ("yuv420p10le", 10, "Main 10"))

    def test_h265_probe_rejects_eight_bit_output(self):
        with self.assertRaises(VideoTranscodeError):
            _verify_probe_line(
                "Stream #0:0: Video: hevc (Main), yuv420p, 480x864",
                "h265_main10",
            )


class VideoTranscoderRuntimeSmokeTests(unittest.IsolatedAsyncioTestCase):
    @unittest.skipUnless(
        platform.system() == "Darwin" and platform.machine().lower() in {"arm64", "aarch64"},
        "The pinned FFmpeg binary is qualified only for macOS arm64.",
    )
    async def test_managed_ffmpeg_produces_all_three_verified_output_profiles(self):
        source_bytes = _avi()
        for container, codec, depth in (
            ("mp4", "h264", 8),
            ("mp4", "h265_main10", 10),
            ("avi", "mjpeg", 8),
        ):
            with self.subTest(container=container, codec=codec):
                result = await transcode_video_output(
                    source_bytes,
                    source_media_type="video/x-msvideo",
                    output_container=container,
                    output_codec=codec,
                    expected_width=64,
                    expected_height=64,
                    expected_frame_count=8,
                    expected_fps=8,
                    cpu_threads=2,
                )
                self.assertEqual(result["inspection"]["bit_depth"], depth)
                self.assertEqual(result["inspection"]["frame_count"], 8)
                self.assertEqual(result["inspection"]["width"], 64)
                self.assertEqual(result["inspection"]["height"], 64)


if __name__ == "__main__":
    unittest.main()
