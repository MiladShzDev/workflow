"""Focused contract tests for the pinned FFmpeg output conversion policy."""
import unittest

from agent.inference.video_transcoder import (
    VideoTranscodeError,
    _target_args,
    _verify_probe_line,
)


class VideoTranscoderContractTests(unittest.TestCase):
    def test_h264_mp4_uses_eight_bit_yuv420(self):
        args = _target_args("mp4", "h264")
        self.assertIn("libx264", args)
        self.assertIn("yuv420p", args)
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
            with self.subTest(container=container, codec=codec):
                with self.assertRaises(VideoTranscodeError):
                    _target_args(container, codec)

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


if __name__ == "__main__":
    unittest.main()
