import unittest

from agent.inference.video_component_sources import (
    SOURCES,
    VideoComponentSourceError,
    parse_component,
)


class VideoComponentSourceTests(unittest.TestCase):
    def test_publisher_digest_and_commit_are_required(self):
        path = SOURCES["vae"][1]
        payload = {
            "sha": "a" * 40,
            "siblings": [{"rfilename": path, "size": 10, "lfs": {"sha256": "b" * 64}}],
        }
        source = parse_component("vae", payload)
        self.assertEqual(source["filename"], "wan2.2_vae.safetensors")
        self.assertEqual(source["sha256"], "b" * 64)
        payload["siblings"][0]["lfs"] = {}
        with self.assertRaises(VideoComponentSourceError):
            parse_component("vae", payload)


if __name__ == "__main__":
    unittest.main()
