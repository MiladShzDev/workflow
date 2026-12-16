import unittest

from agent.inference.video_generation_profile import (
    PROFILE_SCHEMA_VERSION,
    VideoGenerationProfileError,
    frames_for_duration,
    resolve_video_generation_profile,
)


class VideoGenerationProfileTests(unittest.TestCase):
    def test_native_resolution_mapping_is_deterministic_and_aligned(self):
        profile = resolve_video_generation_profile(
            resolution_preset="480p", aspect_ratio="9:16"
        )
        self.assertEqual(profile["schema_version"], PROFILE_SCHEMA_VERSION)
        self.assertEqual((profile["native_width"], profile["native_height"]), (480, 864))
        self.assertEqual(profile["pipeline"], "native_only")
        self.assertEqual((profile["final_width"], profile["final_height"]), (480, 864))
        self.assertEqual(profile["post_processing"]["required"], False)

    def test_native_resolution_mapping_covers_supported_presets(self):
        for preset in ("320p", "480p", "540p", "720p"):
            with self.subTest(preset=preset):
                profile = resolve_video_generation_profile(
                    resolution_preset=preset, aspect_ratio="16:9"
                )
                self.assertTrue(profile["supported"])
                self.assertEqual(profile["native_width"] % 32, 0)
                self.assertEqual(profile["native_height"] % 32, 0)
                self.assertLessEqual(profile["native_width"], 1280)
                self.assertLessEqual(profile["native_height"], 1280)

    def test_native_dimensions_balance_aspect_ratio_and_target_resolution(self):
        landscape = resolve_video_generation_profile(
            resolution_preset="480p", aspect_ratio="16:9"
        )
        self.assertEqual((landscape["native_width"], landscape["native_height"]), (864, 480))
        self.assertLess(
            abs(landscape["native_width"] / landscape["native_height"] - 16 / 9),
            0.03,
        )
        near_720 = resolve_video_generation_profile(
            resolution_preset="720p", aspect_ratio="16:9"
        )
        self.assertEqual((near_720["native_width"], near_720["native_height"]), (1248, 704))
        self.assertTrue(near_720["supported"])
        self.assertLess(near_720["resolution_error_ratio"], 0.03)

    def test_144p_requires_a_validated_downscale_stage(self):
        profile = resolve_video_generation_profile(
            resolution_preset="144p", aspect_ratio="16:9"
        )
        self.assertFalse(profile["supported"])
        self.assertEqual(profile["pipeline"], "requires_downscale")
        self.assertEqual(profile["unsupported_reason"], "downscale_not_available")
        self.assertEqual((profile["requested_width"], profile["requested_height"]), (256, 144))
        self.assertEqual((profile["native_width"], profile["native_height"]), (448, 256))

    def test_high_resolution_requires_explicit_upscale_capability(self):
        for preset in ("1080p", "2k", "4k"):
            with self.subTest(preset=preset):
                profile = resolve_video_generation_profile(
                    resolution_preset=preset, aspect_ratio="16:9"
                )
                self.assertFalse(profile["supported"])
                self.assertEqual(profile["pipeline"], "requires_upscale")
                self.assertIsNone(profile["final_width"])
                self.assertTrue(profile["post_processing"]["required"])

    def test_duration_must_map_to_exact_wan_frame_count(self):
        self.assertEqual(frames_for_duration(33 / 16, 16), 33)
        with self.assertRaisesRegex(VideoGenerationProfileError, "duration_not_representable"):
            frames_for_duration(2.01, 16)
        with self.assertRaisesRegex(VideoGenerationProfileError, "wan_frame_count"):
            frames_for_duration(32 / 16, 16)

    def test_profile_uses_exact_frame_count_and_reports_duration(self):
        profile = resolve_video_generation_profile(
            resolution_preset="320p", aspect_ratio="16:9",
            duration_frames=17, fps=12,
        )
        self.assertEqual(profile["frame_count"], 17)
        self.assertEqual(profile["duration_seconds"], 17 / 12)
        with self.assertRaisesRegex(VideoGenerationProfileError, "duration_or_fps_invalid"):
            resolve_video_generation_profile(duration_frames=17, fps=0)

    def test_invalid_profile_values_fail_closed(self):
        cases = (
            {"profile_version": 2},
            {"resolution_preset": "8k"},
            {"aspect_ratio": "21:9"},
            {"detail_preset": "ultra"},
            {"cfg_scale": 99.0},
            {"seed": -1},
            {"negative_prompt": "x" * 1001},
        )
        for kwargs in cases:
            with (
                self.subTest(kwargs=kwargs),
                self.assertRaises(VideoGenerationProfileError),
            ):
                resolve_video_generation_profile(**kwargs)


if __name__ == "__main__":
    unittest.main()
