import unittest
from unittest.mock import AsyncMock, patch

from agent.inference import model_dependency_resolver, video_component_sources
from agent.inference.model_dependency_resolver import (
    ModelDependencyResolutionError,
    architecture_rule_names,
)


class ModelDependencyResolverTests(unittest.TestCase):
    def test_exact_repository_rule_resolves_wan_components(self):
        self.assertEqual(
            architecture_rule_names("off-grid-ai/Wan2.2-TI2V-5B-GGUF", None),
            ("vae", "text_encoder"),
        )

    def test_architecture_rule_resolves_known_wan_family(self):
        self.assertEqual(
            architecture_rule_names("publisher/model", "wan2.2_ti2v"),
            ("vae", "text_encoder"),
        )

    def test_unknown_architecture_does_not_guess(self):
        self.assertEqual(
            architecture_rule_names("publisher/model", "unknown_transformer"),
            (),
        )

    def test_wan_resolution_uses_model_revision_for_vae_and_companion_repo_for_encoder(self):
        async def run():
            model_revision = "a" * 40
            model_payload = {
                "sha": model_revision,
                "siblings": [{
                    "rfilename": "wan2.2_vae.safetensors",
                    "size": 123,
                    "lfs": {"sha256": "b" * 64},
                }],
            }
            encoder_payload = {
                "sha": "c" * 40,
                "siblings": [{
                    "rfilename": "umt5-xxl-encoder-Q4_K_M.gguf",
                    "size": 456,
                    "lfs": {"sha256": "d" * 64},
                }],
            }
            with (
                patch.object(
                    model_dependency_resolver,
                    "_metadata",
                    AsyncMock(return_value=model_payload),
                ) as model_metadata,
                patch.object(
                    video_component_sources,
                    "_metadata",
                    AsyncMock(return_value=encoder_payload),
                ) as companion_metadata,
            ):
                sources = await model_dependency_resolver.resolve_dependency_sources(
                    "off-grid-ai/Wan2.2-TI2V-5B-GGUF", model_revision, None
                )
            model_metadata.assert_awaited_once_with(
                "off-grid-ai/Wan2.2-TI2V-5B-GGUF", model_revision
            )
            companion_metadata.assert_awaited_once_with(
                "off-grid-ai/Video-Companions-GGUF"
            )
            by_role = {item["role"]: item for item in sources}
            self.assertEqual(by_role["vae"]["repo_id"], "off-grid-ai/Wan2.2-TI2V-5B-GGUF")
            self.assertEqual(by_role["vae"]["revision"], model_revision)
            self.assertEqual(by_role["vae"]["source_path"], "wan2.2_vae.safetensors")
            self.assertEqual(by_role["text_encoder"]["repo_id"], "off-grid-ai/Video-Companions-GGUF")
            self.assertEqual(by_role["text_encoder"]["source_path"], "umt5-xxl-encoder-Q4_K_M.gguf")

        import asyncio
        asyncio.run(run())

    def test_resolution_propagates_safe_metadata_failure_code(self):
        async def run():
            with (
                patch.object(
                    model_dependency_resolver,
                    "_metadata",
                    AsyncMock(side_effect=ModelDependencyResolutionError("metadata_not_found")),
                ),
                self.assertRaises(ModelDependencyResolutionError) as raised,
            ):
                await model_dependency_resolver.resolve_dependency_sources(
                    "off-grid-ai/Wan2.2-TI2V-5B-GGUF",
                    "a" * 40,
                    None,
                )
            self.assertEqual(raised.exception.reason_code, "metadata_not_found")

        import asyncio
        asyncio.run(run())

    def test_digest_entry_accepts_hub_lfs_oid_and_requires_publisher_digest(self):
        payload = {
            "siblings": [{
                "rfilename": "weights.gguf",
                "size": 123,
                "lfs": {"oid": "sha256:" + "b" * 64},
            }]
        }
        self.assertEqual(
            model_dependency_resolver._digest_entry(payload, "weights.gguf"),
            ("b" * 64, 123),
        )
        payload["siblings"][0]["lfs"] = {}
        with self.assertRaises(ModelDependencyResolutionError) as raised:
            model_dependency_resolver._digest_entry(payload, "weights.gguf")
        self.assertEqual(raised.exception.reason_code, "dependency_digest_or_size_missing")


if __name__ == "__main__":
    unittest.main()
