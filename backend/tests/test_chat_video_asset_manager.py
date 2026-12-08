import unittest

from agent.inference.chat_video_asset_manager import (
    ChatVideoAssetError,
    ChatVideoAssetManager,
)


def _avi() -> bytes:
    body = b"AVI " + b"00" + b"\x00\x00"
    return b"RIFF" + (len(body) + 4).to_bytes(4, "little") + body


class ChatVideoAssetManagerTests(unittest.TestCase):
    def setUp(self):
        self.manager = ChatVideoAssetManager()
        self.owner = {"request_id": "req-1", "conversation_id": "conv-1"}

    def test_create_and_read_transient_video_with_exact_owner(self):
        asset = self.manager.create_transient(
            _avi(), "video/x-msvideo", **self.owner,
            model_id="wan-model", duration_seconds=2.0,
            width=480, height=832, fps=16, frame_count=33,
        )
        self.assertFalse(asset["saved"])
        data, media_type = self.manager.get_bytes(asset["asset_id"], **self.owner)
        self.assertEqual(data, _avi())
        self.assertEqual(media_type, "video/x-msvideo")

    def test_video_asset_is_not_visible_to_another_conversation(self):
        asset = self.manager.create_transient(
            _avi(), "video/x-msvideo", **self.owner,
            model_id="wan-model", duration_seconds=2.0,
            width=480, height=832, fps=16, frame_count=33,
        )
        with self.assertRaises(ChatVideoAssetError):
            self.manager.get_bytes(
                asset["asset_id"], request_id="req-2", conversation_id="conv-2",
            )

    def test_rejects_non_avi_payload_and_wrong_media_type(self):
        with self.assertRaises(ChatVideoAssetError):
            self.manager.create_transient(
                b"not an avi video payload", "video/mp4", **self.owner,
                model_id="wan-model", duration_seconds=2.0,
                width=480, height=832, fps=16, frame_count=33,
            )

    def test_release_request_clears_only_matching_owner(self):
        first = self.manager.create_transient(
            _avi(), "video/x-msvideo", **self.owner,
            model_id="wan-model", duration_seconds=2.0,
            width=480, height=832, fps=16, frame_count=33,
        )
        second = self.manager.create_transient(
            _avi(), "video/x-msvideo", request_id="req-2", conversation_id="conv-2",
            model_id="wan-model", duration_seconds=2.0,
            width=480, height=832, fps=16, frame_count=33,
        )
        self.assertEqual(self.manager.release_request(**self.owner), 1)
        with self.assertRaises(ChatVideoAssetError):
            self.manager.get_bytes(first["asset_id"], **self.owner)
        self.assertEqual(
            self.manager.get_bytes(second["asset_id"], request_id="req-2", conversation_id="conv-2")[0],
            _avi(),
        )


if __name__ == "__main__":
    unittest.main()
