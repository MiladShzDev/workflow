import unittest

from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetError,
    ChatVideoAssetManager,
)


def _avi() -> bytes:
    return (
        b"RIFF"
        + (12).to_bytes(4, "little")
        + b"AVI "
        + b"JUNK"
        + (0).to_bytes(4, "little")
    )


class ChatVideoAssetManagerTests(unittest.TestCase):
    def setUp(self):
        self.manager = ChatVideoAssetManager()
        self.owner = {"request_id": "req-1", "conversation_id": "conv-1"}

    def test_create_and_read_transient_video_with_exact_owner(self):
        asset = self.manager.create_transient(
            _avi(),
            "video/x-msvideo",
            **self.owner,
            model_id="wan-model",
            duration_seconds=33 / 16,
            width=480,
            height=832,
            fps=16,
            frame_count=33,
        )
        self.assertFalse(asset["saved"])
        profile = {
            "schema_version": 1,
            "resolution_preset": "480p",
            "native_width": 480,
            "native_height": 864,
            "fps": 16,
            "frame_count": 33,
            "duration_seconds": 33 / 16,
        }
        asset_with_profile = self.manager.create_transient(
            _avi(),
            "video/x-msvideo",
            request_id="req-profile",
            conversation_id="conv-profile",
            model_id="wan-model",
            duration_seconds=33 / 16,
            width=480,
            height=864,
            fps=16,
            frame_count=33,
            generation_profile=profile,
        )
        self.assertEqual(asset_with_profile["generation_profile"], profile)
        data, media_type = self.manager.get_bytes(asset["asset_id"], **self.owner)
        self.assertEqual(data, _avi())
        self.assertEqual(media_type, "video/x-msvideo")

    def test_accepts_comfyui_scale_dimensions_fps_and_fractional_timing(self):
        fps = 23.976
        frame_count = 240
        duration = frame_count / fps
        asset = self.manager.create_transient(
            _avi(),
            "video/x-msvideo",
            request_id="req-comfyui",
            conversation_id="conv-comfyui",
            model_id="comfyui-native-workflow",
            duration_seconds=duration,
            width=3840,
            height=2160,
            fps=fps,
            frame_count=frame_count,
            generation_profile={
                "schema_version": 1,
                "native_width": 3840,
                "native_height": 2160,
                "fps": fps,
                "frame_count": frame_count,
                "duration_seconds": duration,
            },
        )
        self.assertEqual(asset["width"], 3840)
        self.assertEqual(asset["height"], 2160)
        self.assertEqual(asset["fps"], fps)
        self.assertEqual(asset["frame_count"], frame_count)

    def test_generation_diagnostics_are_persisted_with_asset_metadata(self):
        diagnostics = {
            "schema_version": 1,
            "selected_backend": "cpu",
            "output_inspection": {"visual_content_signal": "varied"},
        }
        asset = self.manager.create_transient(
            _avi(),
            "video/x-msvideo",
            **self.owner,
            model_id="wan-model",
            duration_seconds=33 / 16,
            width=480,
            height=832,
            fps=16,
            frame_count=33,
            generation_diagnostics=diagnostics,
        )
        self.assertEqual(asset["generation_diagnostics"], diagnostics)
        metadata = self.manager.get_metadata(asset["asset_id"], **self.owner)
        self.assertEqual(metadata["generation_diagnostics"], diagnostics)

    def test_rejects_unbounded_generation_diagnostics(self):
        with self.assertRaisesRegex(ChatVideoAssetError, "diagnostics_too_large"):
            self.manager.create_transient(
                _avi(),
                "video/x-msvideo",
                **self.owner,
                model_id="wan-model",
                duration_seconds=33 / 16,
                width=480,
                height=832,
                fps=16,
                frame_count=33,
                generation_diagnostics={"detail": "x" * (33 * 1024)},
            )

    def test_rejects_overflowing_numeric_metadata_without_leaking_conversion_errors(
        self,
    ):
        with self.assertRaisesRegex(ChatVideoAssetError, "metadata_invalid"):
            self.manager.create_transient(
                _avi(),
                "video/x-msvideo",
                **self.owner,
                model_id="comfyui-native-workflow",
                duration_seconds=1.0,
                width=3840,
                height=2160,
                fps=10**10000,
                frame_count=1,
            )

    def test_rejects_duration_that_does_not_match_frame_count_and_fps(self):
        with self.assertRaisesRegex(ChatVideoAssetError, "metadata_invalid"):
            self.manager.create_transient(
                _avi(),
                "video/x-msvideo",
                **self.owner,
                model_id="wan-model",
                duration_seconds=2.0,
                width=480,
                height=832,
                fps=16,
                frame_count=33,
            )

    def test_rejects_profile_metadata_that_differs_from_asset_metadata(self):
        profile = {
            "schema_version": 1,
            "native_width": 640,
            "native_height": 832,
            "fps": 16,
            "frame_count": 33,
            "duration_seconds": 33 / 16,
        }
        with self.assertRaisesRegex(ChatVideoAssetError, "profile_metadata_mismatch"):
            self.manager.create_transient(
                _avi(),
                "video/x-msvideo",
                **self.owner,
                model_id="wan-model",
                duration_seconds=33 / 16,
                width=480,
                height=832,
                fps=16,
                frame_count=33,
                generation_profile=profile,
            )

    def test_video_asset_is_not_visible_to_another_conversation(self):
        asset = self.manager.create_transient(
            _avi(),
            "video/x-msvideo",
            **self.owner,
            model_id="wan-model",
            duration_seconds=33 / 16,
            width=480,
            height=832,
            fps=16,
            frame_count=33,
        )
        with self.assertRaises(ChatVideoAssetError):
            self.manager.get_bytes(
                asset["asset_id"],
                request_id="req-2",
                conversation_id="conv-2",
            )

    def test_rejects_non_avi_payload_and_wrong_media_type(self):
        with self.assertRaises(ChatVideoAssetError):
            self.manager.create_transient(
                b"not an avi video payload",
                "video/mp4",
                **self.owner,
                model_id="wan-model",
                duration_seconds=33 / 16,
                width=480,
                height=832,
                fps=16,
                frame_count=33,
            )

    def test_create_and_read_transient_mp4_with_exact_owner(self):
        mp4 = b"\x00\x00\x00\x10ftypisom\x00\x00\x00\x00"
        asset = self.manager.create_transient(
            mp4,
            "video/mp4",
            **self.owner,
            model_id="cogvideox",
            duration_seconds=33 / 16,
            width=480,
            height=832,
            fps=16,
            frame_count=33,
        )
        self.assertEqual(asset["extension"], ".mp4")
        data, media_type = self.manager.get_bytes(asset["asset_id"], **self.owner)
        self.assertEqual(data, mp4)
        self.assertEqual(media_type, "video/mp4")

    def test_rejects_video_container_media_type_mismatch(self):
        with self.assertRaises(ChatVideoAssetError):
            self.manager.create_transient(
                b"\x00\x00\x00\x10ftypisom\x00\x00\x00\x00",
                "video/x-msvideo",
                **self.owner,
                model_id="cogvideox",
                duration_seconds=33 / 16,
                width=480,
                height=832,
                fps=16,
                frame_count=33,
            )

    def test_delete_transient_releases_only_one_exactly_owned_asset(self):
        first = self.manager.create_transient(
            _avi(),
            "video/x-msvideo",
            **self.owner,
            model_id="wan-model",
            duration_seconds=33 / 16,
            width=480,
            height=832,
            fps=16,
            frame_count=33,
        )
        second = self.manager.create_transient(
            _avi(),
            "video/x-msvideo",
            **self.owner,
            model_id="wan-model",
            duration_seconds=33 / 16,
            width=480,
            height=832,
            fps=16,
            frame_count=33,
        )
        self.assertTrue(self.manager.delete_transient(first["asset_id"], **self.owner))
        self.assertEqual(
            self.manager.get_bytes(second["asset_id"], **self.owner)[0], _avi()
        )
        with self.assertRaises(ChatVideoAssetError):
            self.manager.delete_transient(
                second["asset_id"],
                request_id="req-1",
                conversation_id="other-conversation",
            )
        self.assertEqual(
            self.manager.get_bytes(second["asset_id"], **self.owner)[0], _avi()
        )
        self.assertTrue(self.manager.delete_transient(second["asset_id"], **self.owner))
        self.assertFalse(
            self.manager.delete_transient(second["asset_id"], **self.owner)
        )

    def test_release_request_clears_only_matching_owner(self):
        first = self.manager.create_transient(
            _avi(),
            "video/x-msvideo",
            **self.owner,
            model_id="wan-model",
            duration_seconds=33 / 16,
            width=480,
            height=832,
            fps=16,
            frame_count=33,
        )
        second = self.manager.create_transient(
            _avi(),
            "video/x-msvideo",
            request_id="req-2",
            conversation_id="conv-2",
            model_id="wan-model",
            duration_seconds=33 / 16,
            width=480,
            height=832,
            fps=16,
            frame_count=33,
        )
        self.assertEqual(self.manager.release_request(**self.owner), 1)
        with self.assertRaises(ChatVideoAssetError):
            self.manager.get_bytes(first["asset_id"], **self.owner)
        self.assertEqual(
            self.manager.get_bytes(
                second["asset_id"], request_id="req-2", conversation_id="conv-2"
            )[0],
            _avi(),
        )


if __name__ == "__main__":
    unittest.main()
