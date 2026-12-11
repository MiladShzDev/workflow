import unittest
from unittest.mock import AsyncMock, Mock, patch

import httpx

from agent.inference.hugging_face_review import (
    HuggingFaceMetadataReviewService,
    HuggingFaceReviewError,
)

REVISION = "a" * 40
DIGEST = "b" * 64


class HuggingFaceMetadataReviewTests(unittest.IsolatedAsyncioTestCase):
    def _manager(self, payload, status=200, headers=None):
        response = httpx.Response(
            status,
            json=payload,
            headers=headers,
            request=httpx.Request(
                "GET",
                f"https://huggingface.co/api/models/org/model/revision/{REVISION}?blobs=true",
            ),
        )
        stream_manager = AsyncMock()
        stream_manager.__aenter__.return_value = response
        stream_manager.__aexit__.return_value = False
        client = AsyncMock()
        client.stream = Mock(return_value=stream_manager)
        manager = AsyncMock()
        manager.__aenter__.return_value = client
        manager.__aexit__.return_value = False
        return client, manager

    async def test_returns_review_metadata_for_explicit_file_without_download(self):
        client, manager = self._manager({
            "sha": REVISION,
            "cardData": {"license": "apache-2.0"},
            "siblings": [
                {"rfilename": "model.gguf", "lfs": {"oid": f"sha256:{DIGEST}"}},
                {"rfilename": "README.md"},
            ],
        })
        with patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager):
            result = await HuggingFaceMetadataReviewService().review(
                "org/model", REVISION, "model.gguf"
            )
        self.assertEqual(result["expected_sha256"], DIGEST)
        self.assertEqual(result["license_id"], "apache-2.0")
        self.assertTrue(result["review_metadata_complete"])
        self.assertFalse(result["download_started"])
        self.assertFalse(result["generation_enabled"])
        client.stream.assert_called_once_with(
            "GET",
            f"https://huggingface.co/api/models/org/model/revision/{REVISION}?blobs=true",
            headers={"Accept": "application/json"},
        )

    async def test_engine_evidence_is_bounded_sanitized_and_pinned(self):
        client, manager = self._manager({
            "sha": REVISION,
            "pipeline_tag": "Text-Generation",
            "library_name": "transformers",
            "config": {"architectures": ["NewForCausalLM", "bad name!"], "model_type": "new"},
            "tags": ["gguf", "bad\x00tag"],
            "cardData": {"base_model": ["meta-llama/Llama-3.1-8B", "not a repo", 7]},
            "siblings": [
                {"rfilename": "model.gguf"},
                {"rfilename": "../escape.bin"},
                {"rfilename": "config.json"},
            ],
        })
        with patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager):
            evidence = await HuggingFaceMetadataReviewService().fetch_engine_evidence(
                "org/model", REVISION
            )
        self.assertEqual(evidence["pipeline_tag"], "text_generation")
        self.assertEqual(evidence["architectures"], ["NewForCausalLM"])
        self.assertEqual(evidence["tags"], ["gguf"])
        self.assertEqual(evidence["base_models"], ["meta-llama/Llama-3.1-8B"])
        self.assertEqual(evidence["file_names"], ["model.gguf", "config.json"])
        client.stream.assert_called_once_with(
            "GET",
            f"https://huggingface.co/api/models/org/model/revision/{REVISION}?blobs=true",
            headers={"Accept": "application/json"},
        )

    async def test_engine_evidence_rejects_an_unconfirmed_revision_and_reads_base_head(self):
        _, manager = self._manager({"sha": "c" * 40})
        with patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager):
            with self.assertRaises(HuggingFaceReviewError):
                await HuggingFaceMetadataReviewService().fetch_engine_evidence(
                    "org/model", REVISION
                )
        client, manager = self._manager({"pipeline_tag": "text-generation"})
        with patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager):
            evidence = await HuggingFaceMetadataReviewService().fetch_engine_evidence(
                "base/model", None
            )
        self.assertEqual(evidence["pipeline_tag"], "text_generation")
        client.stream.assert_called_once_with(
            "GET",
            "https://huggingface.co/api/models/base/model",
            headers={"Accept": "application/json"},
        )

    async def test_returns_dynamic_task_and_architecture_from_pinned_hub_metadata(self):
        _, manager = self._manager({
            "sha": REVISION,
            "pipeline_tag": "text-to-video",
            "library_name": "transformers",
            "config": {"architectures": ["VideoTransformerV2"], "model_type": "video_transformer"},
            "tags": ["video-generation"],
            "siblings": [{
                "rfilename": "model.safetensors",
                "lfs": {"oid": f"sha256:{DIGEST}"},
            }],
        })
        with patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager):
            result = await HuggingFaceMetadataReviewService().review(
                "org/model", REVISION, "model.safetensors"
            )
        self.assertEqual(result["model_metadata"]["pipeline_tag"], "text_to_video")
        self.assertEqual(result["model_metadata"]["architectures"], ["VideoTransformerV2"])
        self.assertEqual(result["model_metadata"]["model_type"], "video_transformer")

    async def test_accepts_lfs_sha256_field_for_xet_backed_file(self):
        _, manager = self._manager({
            "sha": REVISION,
            "cardData": {"license": "mit"},
            "siblings": [{
                "rfilename": "model.gguf",
                "lfs": {"sha256": DIGEST, "size": 1024},
                "xetHash": "c" * 64,
            }],
        })
        with patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager):
            result = await HuggingFaceMetadataReviewService().review(
                "org/model", REVISION, "model.gguf"
            )
        self.assertEqual(result["expected_sha256"], DIGEST)
        self.assertTrue(result["review_metadata_complete"])

    async def test_missing_license_or_lfs_digest_is_not_review_complete(self):
        _, manager = self._manager({
            "sha": REVISION,
            "cardData": {},
            "siblings": [{"rfilename": "model.gguf"}],
        })
        with patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager):
            result = await HuggingFaceMetadataReviewService().review(
                "org/model", REVISION, "model.gguf"
            )
        self.assertIsNone(result["expected_sha256"])
        self.assertIsNone(result["license_id"])
        self.assertFalse(result["review_metadata_complete"])

    async def test_revision_mismatch_and_missing_file_fail_closed(self):
        cases = [
            {"sha": "c" * 40, "siblings": [{"rfilename": "model.gguf"}]},
            {"sha": REVISION, "siblings": [{"rfilename": "other.gguf"}]},
        ]
        for payload in cases:
            _, manager = self._manager(payload)
            with (
                patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager),
                self.assertRaises(HuggingFaceReviewError),
            ):
                await HuggingFaceMetadataReviewService().review(
                    "org/model", REVISION, "model.gguf"
                )

    async def test_rejects_path_injection_before_network(self):
        with (
            patch("agent.inference.hugging_face_review.httpx.AsyncClient") as client,
            self.assertRaises(HuggingFaceReviewError),
        ):
            await HuggingFaceMetadataReviewService().review(
                "org/model", REVISION, "../model.gguf"
            )
        client.assert_not_called()

    async def test_rejects_declared_metadata_body_over_size_limit(self):
        _, manager = self._manager(
            {"sha": REVISION, "siblings": []},
            headers={"content-length": str(2 * 1024 * 1024 + 1)},
        )
        with (
            patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager),
            self.assertRaisesRegex(HuggingFaceReviewError, "size limit"),
        ):
            await HuggingFaceMetadataReviewService().review(
                "org/model", REVISION, "model.gguf"
            )
    async def test_http_error_fails_closed(self):
        _, manager = self._manager({"error": "not found"}, status=404)
        with (
            patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager),
            self.assertRaises(HuggingFaceReviewError),
        ):
            await HuggingFaceMetadataReviewService().review(
                "org/model", REVISION, "model.gguf"
            )


    async def test_sends_stored_token_for_gated_metadata_review(self):
        client, manager = self._manager({"error": "gated"}, status=401)
        with (
            patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager),
            self.assertRaisesRegex(HuggingFaceReviewError, "hugging_face_authentication_required"),
        ):
            await HuggingFaceMetadataReviewService().review(
                "org/model", REVISION, "model.gguf", hf_token="hf_oauth_" + "a" * 564
            )
        client.stream.assert_called_once_with(
            "GET",
            f"https://huggingface.co/api/models/org/model/revision/{REVISION}?blobs=true",
            headers={
                "Accept": "application/json",
                "Authorization": "Bearer " + "hf_oauth_" + "a" * 564,
            },
        )

    async def test_reviews_nested_non_lfs_file_using_git_blob_identity(self):
        _, manager = self._manager({
            "sha": REVISION,
            "cardData": {"license": "mit"},
            "siblings": [{
                "rfilename": "transformer/config/model_config.json",
                "blobId": "c" * 40,
            }],
        })
        with patch("agent.inference.hugging_face_review.httpx.AsyncClient", return_value=manager):
            result = await HuggingFaceMetadataReviewService().review(
                "org/model", REVISION, "transformer/config/model_config.json"
            )
        self.assertIsNone(result["expected_sha256"])
        self.assertEqual(result["expected_git_sha1"], "c" * 40)
        self.assertTrue(result["review_metadata_complete"])

    async def test_rejects_parent_traversal_inside_nested_model_file(self):
        with (
            patch("agent.inference.hugging_face_review.httpx.AsyncClient") as client,
            self.assertRaises(HuggingFaceReviewError),
        ):
            await HuggingFaceMetadataReviewService().review(
                "org/model", REVISION, "transformer/../outside.json"
            )
        client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
