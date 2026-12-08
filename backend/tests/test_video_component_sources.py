import unittest

from agent.inference.video_component_sources import (
    SOURCES,
    VideoComponentSourceError,
    parse_component,
)


class VideoComponentSourceTests(unittest.TestCase):
    def test_model_repository_vae_uses_root_path_and_pinned_model_revision(self):
        from agent.inference.video_component_sources import parse_component

        payload = {
            "sha": "a" * 40,
            "siblings": [{
                "rfilename": "wan2.2_vae.safetensors",
                "size": 123,
                "lfs": {"sha256": "b" * 64},
            }],
        }
        source = parse_component(
            "vae",
            payload,
            repo_id="off-grid-ai/Wan2.2-TI2V-5B-GGUF",
            source_path="wan2.2_vae.safetensors",
        )
        self.assertEqual(source["repo_id"], "off-grid-ai/Wan2.2-TI2V-5B-GGUF")
        self.assertEqual(source["revision"], "a" * 40)
        self.assertEqual(source["source_path"], "wan2.2_vae.safetensors")
        self.assertEqual(source["sha256"], "b" * 64)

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
