import os
import unittest
from unittest.mock import patch

from agent.inference.image_generation_mlx import (
    MlxGenError,
    MlxGenImageGenerationAdapter,
)


class MlxGenImageGenerationAdapterTests(unittest.TestCase):
    def test_model_identity_is_stable_and_revision_scoped(self):
        first = MlxGenImageGenerationAdapter._model_id("org/model", "a" * 40)
        same = MlxGenImageGenerationAdapter._model_id("org/model", "a" * 40)
        other = MlxGenImageGenerationAdapter._model_id("org/model", "b" * 40)
        self.assertEqual(first, same)
        self.assertEqual(
            first,
            MlxGenImageGenerationAdapter._model_id("org/model", "A" * 40),
        )
        self.assertNotEqual(first, other)
        self.assertEqual(len(first), 32)

    def test_rejects_malformed_model_identity(self):
        for repo, revision in (("../escape", "a" * 40), ("org/model", ""), ("org/model/extra", "a" * 40)):
            with self.subTest(repo=repo, revision=revision):
                with self.assertRaisesRegex(MlxGenError, "INVALID_IMAGE_MODEL_SELECTION"):
                    MlxGenImageGenerationAdapter._model_id(repo, revision)

    def test_capability_parser_requires_an_explicit_text_to_image_task(self):
        self.assertTrue(MlxGenImageGenerationAdapter._has_text_to_image({
            "capabilities": [{"task": "text-to-image"}],
        }))
        self.assertFalse(MlxGenImageGenerationAdapter._has_text_to_image({
            "description": "This runtime supports text-to-image",
            "tasks": ["image-to-image"],
        }))
        self.assertFalse(MlxGenImageGenerationAdapter._has_text_to_image({
            "tasks": ["image-to-image"],
        }))

    def test_generation_environment_forces_offline_and_drops_hub_credentials(self):
        with patch.dict(os.environ, {
            "HF_TOKEN": "secret-token",
            "HUGGING_FACE_HUB_TOKEN": "secret-token",
            "HF_HUB_OFFLINE": "0",
            "PATH": "/usr/bin",
        }, clear=True):
            env = MlxGenImageGenerationAdapter._offline_environment()
        self.assertEqual(env["HF_HUB_OFFLINE"], "1")
        self.assertEqual(env["TRANSFORMERS_OFFLINE"], "1")
        self.assertNotIn("HF_TOKEN", env)
        self.assertNotIn("HUGGING_FACE_HUB_TOKEN", env)


if __name__ == "__main__":
    unittest.main()
