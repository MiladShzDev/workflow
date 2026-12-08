import unittest
from unittest.mock import AsyncMock, patch

from agent.inference.model_catalog import (
    _OLLAMA_SEARCH,
    _TRUSTED_HF_PUBLISHERS,
    HuggingFaceModelCatalog,
    OllamaPublicCatalog,
    _hugging_face_gguf_size_summary,
    _human_size_bytes,
    _is_gated,
    _model_card_description,
    _OllamaModelImage,
    _OllamaModelLinks,
    _publisher_trust,
    _sha256,
    _size,
)


class ModelCatalogParsingTests(unittest.TestCase):
    def test_gated_flag_normalizes_supported_hub_values(self):
        self.assertTrue(_is_gated(True))
        self.assertTrue(_is_gated("auto"))
        self.assertTrue(_is_gated("manual"))
        self.assertFalse(_is_gated(False))
        self.assertFalse(_is_gated(None))
        self.assertFalse(_is_gated("unknown"))

    def test_model_task_label_prefers_pipeline_tag(self):
        from agent.inference.model_catalog import _infer_task_label
        self.assertEqual(_infer_task_label("text-to-image", [], "org/model"), "Text To Image")

    def test_model_task_label_detects_code_from_tags(self):
        from agent.inference.model_catalog import _infer_task_label
        self.assertEqual(_infer_task_label(None, ["code"], "org/model"), "Task unspecified")
        self.assertEqual(
            _infer_task_label("text-generation", ["code"], "org/model"),
            "Text Generation",
        )

    def test_unknown_model_task_is_not_guessed(self):
        from agent.inference.model_catalog import _infer_task_label
        self.assertEqual(_infer_task_label(None, [], "org/model"), "Task unspecified")

    def test_compact_popularity_counts_are_parsed(self):
        from agent.inference.model_catalog import _parse_compact_count, _published_count
        self.assertEqual(_parse_compact_count("1.2K"), 1200)
        self.assertEqual(_parse_compact_count("2.5M"), 2500000)
        self.assertEqual(_parse_compact_count("1,234"), 1234)
        self.assertIsNone(_parse_compact_count("unknown"))
        self.assertIsNone(_parse_compact_count("NaN"))
        self.assertEqual(_published_count("1.2K pulls 240 likes", "pulls"), 1200)
        self.assertEqual(_published_count("1,234 pulls 240 likes", "pulls"), 1234)
        self.assertEqual(_published_count("1.2K pulls 240 likes", "likes"), 240)

    def test_verified_publisher_badge_uses_allowlist(self):
        self.assertEqual(_publisher_trust("meta-llama/model", _TRUSTED_HF_PUBLISHERS)[0], "verified_publisher")
        self.assertEqual(_publisher_trust("openai/model", _TRUSTED_HF_PUBLISHERS)[0], "verified_publisher")
        self.assertEqual(_publisher_trust("unlisted/model", _TRUSTED_HF_PUBLISHERS)[0], "community")

    def test_ollama_search_uses_official_library_host(self):
        self.assertEqual(_OLLAMA_SEARCH, "https://ollama.com/search")

    def test_ollama_parser_only_accepts_safe_library_slugs(self):
        parser = _OllamaModelLinks()
        parser.feed('<a href="/library/llama3.2">Llama</a><a href="/library/../settings">bad</a><a href="https://attacker.invalid/library/evil">bad</a><a href="https://ollama.com/library/deepseek-r1">DeepSeek</a><a href="/library/qwen2.5/">Qwen</a>')
        self.assertEqual(list(parser.models.items()), [("llama3.2", "https://ollama.com/library/llama3.2"), ("deepseek-r1", "https://ollama.com/library/deepseek-r1"), ("qwen2.5", "https://ollama.com/library/qwen2.5")])
 
    def test_ollama_parser_reads_serialized_result_routes(self):
        parser = _OllamaModelLinks()
        parser.feed('<script>window.__data = { "href": "/library/qwen2.5", "bad": "/library/../settings" }</script>')
        self.assertEqual(list(parser.models.items()), [("qwen2.5", "https://ollama.com/library/qwen2.5")])

    def test_model_card_image_parser_reads_html_and_open_graph_metadata(self):
        from agent.inference.model_catalog import _ModelCardImage
        parser = _ModelCardImage("https://huggingface.co/org/model/raw/main/README.md")
        parser.feed('<meta property="og:image" content="https://cdn.example/model.png">')
        self.assertEqual(parser.image_url, "https://cdn.example/model.png")

    def test_model_card_image_parser_resolves_relative_html_images(self):
        from agent.inference.model_catalog import _ModelCardImage
        parser = _ModelCardImage("https://huggingface.co/org/model/raw/main/README.md")
        parser.feed('<img src="./assets/preview.png">')
        self.assertEqual(
            parser.image_url,
            "https://huggingface.co/org/model/raw/main/assets/preview.png",
        )

    def test_ollama_image_parser_accepts_only_model_scoped_library_assets(self):
        parser = _OllamaModelImage("llava-llama3")
        parser.feed('<img src="/assets/library/llava-llama3/image-id">')
        self.assertEqual(
            parser.image_url,
            "https://ollama.com/assets/library/llava-llama3/image-id",
        )
        external = _OllamaModelImage("llava-llama3")
        external.feed('<img src="https://attacker.invalid/assets/library/llava-llama3/evil">')
        self.assertIsNone(external.image_url)

    def test_model_card_description_skips_frontmatter_and_extracts_prose(self):
        readme = (
            "---\nlicense: apache-2.0\n---\n"
            "# Model title\n\n"
            "A helpful [open model](https://example.com) designed for local reasoning tasks."
        )
        self.assertEqual(
            _model_card_description(readme),
            "A helpful open model designed for local reasoning tasks.",
        )

    def test_human_size_parser_reads_binary_display_units(self):
        self.assertEqual(_human_size_bytes("4.7 GB"), int(4.7 * 1024**3))
        self.assertEqual(_human_size_bytes("850 MB"), 850 * 1024**2)
        self.assertIsNone(_human_size_bytes("7B parameters"))

    def test_ollama_model_metadata_parser_reads_readme_and_split_size_text(self):
        parser = _OllamaModelImage("llama3.2")
        parser.feed(
            '<h2>Readme</h2><p>The Meta Llama 3.2 collection is a compact multilingual '
            'model family designed for local assistant tasks.</p>'
            '<h2>Sizes</h2><a>llama3.2:latest <span>2.0</span><span>GB</span></a>'
        )
        parser.close()
        parser.finalize_metadata()
        self.assertEqual(
            parser.description,
            "The Meta Llama 3.2 collection is a compact multilingual model family designed for local assistant tasks.",
        )
        self.assertEqual(parser.size_bytes, 2 * 1024**3)

    def test_ollama_page_parser_exposes_published_downloads_and_likes(self):
        parser = _OllamaModelImage("llama3.2")
        parser.feed("1.4K pulls 240 likes")
        parser.close()
        parser.finalize_metadata()
        self.assertEqual(parser.downloads, 1400)
        self.assertEqual(parser.likes, 240)

    def test_ollama_model_metadata_prefers_explicit_description_metadata(self):
        parser = _OllamaModelImage("llama3.2")
        parser.feed('<meta name="description" content="A compact model"><div>2.0 GB</div>')
        parser.close()
        parser.finalize_metadata()
        self.assertEqual(parser.description, "A compact model")
        self.assertEqual(parser.size_bytes, 2 * 1024**3)

    def test_lfs_digest_and_size_are_validated(self):
        self.assertEqual(_sha256({"lfs": {"oid": "sha256:" + "A" * 64}}), "a" * 64)
        self.assertIsNone(_sha256({"lfs": {"oid": "x" * 64}}))
        self.assertEqual(_size({"size": 12}), 12)
        self.assertEqual(_size({"lfs": {"size": 13}}), 13)
        self.assertIsNone(_size({"size": True}))


class HuggingFaceSearchTests(unittest.IsolatedAsyncioTestCase):
    async def test_search_keeps_valid_repo_when_revision_is_not_expanded(self):
        service = HuggingFaceModelCatalog()
        with patch("agent.inference.model_catalog._json_get_response", new_callable=AsyncMock, return_value=([
            {"id": "meta-llama/Llama-3.2-1B", "downloads": 1000},
            {"id": "../unsafe", "downloads": 5},
        ], {})), patch(
            "agent.inference.model_catalog._hugging_face_model_card_image",
            new_callable=AsyncMock, return_value=None,
        ), patch.object(
            service, "detail", new_callable=AsyncMock,
            return_value={"revision": None, "gguf_files": []},
        ):
            results = await service.search("llama", limit=8)
        self.assertEqual([item["model_id"] for item in results], ["meta-llama/Llama-3.2-1B"])
        self.assertIsNone(results[0]["revision"])
        self.assertIsNone(results[0]["provenance_url"])
        self.assertIsNone(results[0]["size_bytes"])


    async def test_search_exposes_valid_model_card_thumbnail(self):
        service = HuggingFaceModelCatalog()
        with patch(
            "agent.inference.model_catalog._json_get_response",
            new_callable=AsyncMock,
            return_value=([{
                "id": "org/model",
                "cardData": {"thumbnail": "https://cdn-uploads.huggingface.co/model.png"},
            }], {}),
        ), patch.object(
            service, "detail", new_callable=AsyncMock,
            return_value={"revision": None, "gguf_files": []},
        ):
            results = await service.search("llama", limit=8)
        self.assertEqual(
            results[0]["thumbnail_url"],
            "https://cdn-uploads.huggingface.co/model.png",
        )
        self.assertIsNone(results[0]["size_bytes"])

    async def test_search_exposes_task_popularity_and_publisher_metadata(self):
        service = HuggingFaceModelCatalog()
        with patch(
            "agent.inference.model_catalog._json_get_response",
            new_callable=AsyncMock,
            return_value=([{
                "id": "meta-llama/model",
                "sha": "a" * 40,
                "description": "An image generation model",
                "pipeline_tag": "text-to-image",
                "tags": ["text-to-image"],
                "downloads": 1200,
                "likes": 35,
                "gated": "auto",
                "cardData": {"thumbnail": "https://cdn.example/model.png"},
            }], {}),
        ), patch(
            "agent.inference.model_catalog._hugging_face_gguf_size_summary",
            new_callable=AsyncMock,
            return_value=(None, 0),
        ), patch.object(
            service, "detail", new_callable=AsyncMock,
            return_value={"revision": "a" * 40, "gguf_files": []},
        ):
            results = await service.search("image", limit=8)
        self.assertEqual(results[0]["task_label"], "Text To Image")
        self.assertEqual(results[0]["downloads"], 1200)
        self.assertEqual(results[0]["likes"], 35)
        self.assertTrue(results[0]["gated"])
        self.assertEqual(results[0]["trust_tier"], "verified_publisher")

    async def test_search_ignores_non_https_model_card_thumbnail(self):
        service = HuggingFaceModelCatalog()
        with patch(
            "agent.inference.model_catalog._json_get_response",
            new_callable=AsyncMock,
            return_value=([{
                "id": "org/model",
                "cardData": {"thumbnail": "http://example.com/model.png"},
            }], {}),
        ), patch(
            "agent.inference.model_catalog._hugging_face_model_card_image",
            new_callable=AsyncMock, return_value=None,
        ), patch.object(
            service, "detail", new_callable=AsyncMock,
            return_value={"revision": None, "gguf_files": []},
        ):
            results = await service.search("llama", limit=8)
        self.assertIsNone(results[0]["thumbnail_url"])

    async def test_detail_exposes_generic_pinned_model_package_files(self):
        revision = "c" * 40
        payload = {
            "sha": revision,
            "pipeline_tag": "text-to-video",
            "config": {"architectures": ["VideoTransformerV2"]},
            "siblings": [
                {"rfilename": "model.safetensors", "size": 1024,
                 "lfs": {"oid": "sha256:" + "a" * 64}},
                {"rfilename": "config.json", "size": 64, "blobId": "b" * 40},
                {"rfilename": "tokenizer.json", "size": 128, "blobId": "c" * 40},
            ],
        }
        with patch(
            "agent.inference.model_catalog._json_get",
            new_callable=AsyncMock,
            return_value=payload,
        ):
            detail = await HuggingFaceModelCatalog().detail("org/video-model", revision)
        self.assertEqual(detail["package_type"], "model_package")
        self.assertEqual(
            {item["filename"] for item in detail["model_files"]},
            {"model.safetensors", "config.json", "tokenizer.json"},
        )
        self.assertTrue(all(item["downloadable"] for item in detail["model_files"]))
        self.assertEqual(detail["pipeline_tag"], "text-to-video")

    async def test_detail_fetches_the_exact_catalog_revision(self):
        revision = "b" * 40
        with patch(
            "agent.inference.model_catalog._json_get",
            new_callable=AsyncMock,
            return_value={
                "sha": revision,
                "siblings": [],
                "cardData": {"description": "Pinned revision"},
                "gated": "manual",
            },
        ) as request:
            detail = await HuggingFaceModelCatalog().detail("org/model", revision=revision)
        self.assertEqual(detail["revision"], revision)
        self.assertTrue(detail["gated"])
        self.assertIn(f"/api/models/org/model/revision/{revision}?blobs=true", request.await_args.args[0])

    async def test_search_page_enriches_description_and_smallest_gguf_download_size(self):
        revision = "a" * 40
        service = HuggingFaceModelCatalog()
        with patch(
            "agent.inference.model_catalog._json_get_response",
            new_callable=AsyncMock,
            return_value=([{
                "id": "org/model",
                "sha": revision,
                "cardData": {"description": "A useful model summary"},
            }], {}),
        ), patch(
            "agent.inference.model_catalog._hugging_face_model_card_image",
            new_callable=AsyncMock,
            return_value=None,
        ), patch(
            "agent.inference.model_catalog._hugging_face_gguf_size_summary",
            new_callable=AsyncMock, return_value=(1000, 2),
        ) as size_summary:
            results, _ = await service.search_page("model", limit=8)
        self.assertEqual(results[0]["description"], "A useful model summary")
        self.assertEqual(results[0]["size_bytes"], 1000)
        self.assertEqual(results[0]["size_label"], "Total size")
        size_summary.assert_awaited_once_with("org/model", revision)

    async def test_search_page_resolves_missing_revision_and_reads_pinned_readme(self):
        service = HuggingFaceModelCatalog()
        revision = "d" * 40
        with patch(
            "agent.inference.model_catalog._json_get_response",
            new_callable=AsyncMock,
            return_value=([{
                "id": "org/model",
                "cardData": {"thumbnail": "https://cdn.example/model.png"},
            }], {}),
        ), patch(
            "agent.inference.model_catalog._hugging_face_model_card_description",
            new_callable=AsyncMock,
            return_value="Model description from its pinned README.",
        ) as readme, patch.object(
            service, "detail", new_callable=AsyncMock,
            return_value={"revision": revision, "gguf_files": []},
        ), patch(
            "agent.inference.model_catalog._hugging_face_gguf_size_summary",
            new_callable=AsyncMock, return_value=(1234, 1),
        ):
            results, _ = await service.search_page("model", limit=8)
        self.assertEqual(results[0]["revision"], revision)
        self.assertEqual(results[0]["description"], "Model description from its pinned README.")
        self.assertEqual(results[0]["size_bytes"], 1234)
        readme.assert_awaited_once_with("org/model", revision)

    async def test_search_page_requests_revision_fields_explicitly(self):
        service = HuggingFaceModelCatalog()
        with patch(
            "agent.inference.model_catalog._json_get_response",
            new_callable=AsyncMock,
            return_value=([{"id": "org/model", "cardData": {"thumbnail": "https://cdn.example/model.png"}}], {}),
        ) as request, patch.object(
            service, "detail", new_callable=AsyncMock,
            return_value={"revision": None, "gguf_files": []},
        ):
            await service.search_page("model", limit=8)
        params = request.await_args.args[1]
        self.assertEqual(params["expand"], ["sha", "cardData", "downloads", "likes", "pipeline_tag", "tags", "lastModified"])
        self.assertEqual(params["filter"], "gguf")

    async def test_hugging_face_tree_api_returns_total_downloadable_gguf_size(self):
        revision = "c" * 40
        with patch(
            "agent.inference.model_catalog._json_get",
            new_callable=AsyncMock,
            return_value=[
                {"path": "model-Q4.gguf", "size": 2_000},
                {"path": "model-Q8.gguf", "lfs": {"size": 4_000}},
                {"path": "README.md", "size": 10},
                {"path": "subdir/mmproj.gguf"},
            ],
        ) as request:
            size, count = await _hugging_face_gguf_size_summary("org/model", revision)
        self.assertEqual((size, count), (6_000, 2))
        self.assertIn(f"/api/models/org/model/tree/{revision}", request.await_args.args[0])

    async def test_search_page_extracts_next_cursor_from_hub_link_header(self):
        service = HuggingFaceModelCatalog()
        payload = [{"id": "org/model", "downloads": 10}]
        headers = {
            "link": '<https://huggingface.co/api/models?search=llama&cursor=opaque-next>; rel="next"'
        }
        with patch(
            "agent.inference.model_catalog._json_get_response",
            new_callable=AsyncMock,
            return_value=(payload, headers),
        ) as request, patch(
            "agent.inference.model_catalog._hugging_face_model_card_image",
            new_callable=AsyncMock, return_value=None,
        ), patch.object(
            service, "detail", new_callable=AsyncMock,
            return_value={"revision": None, "gguf_files": []},
        ):
            results, next_cursor = await service.search_page("llama", limit=9)
        self.assertEqual([item["model_id"] for item in results], ["org/model"])
        self.assertEqual(next_cursor, "opaque-next")
        self.assertEqual(request.await_args.args[0], "https://huggingface.co/api/models")
        self.assertEqual(request.await_args.args[1]["limit"], 9)

    async def test_search_page_rejects_invalid_cursor(self):
        with self.assertRaises(ValueError):
            await HuggingFaceModelCatalog().search_page("llama", cursor="x" * 2049)


    async def test_image_generation_search_uses_text_to_image_pipeline_filter(self):
        service = HuggingFaceModelCatalog()
        revision = "d" * 40
        with patch(
            "agent.inference.model_catalog._json_get_response",
            new_callable=AsyncMock,
            return_value=([{
                "id": "org/image-model", "sha": revision,
                "pipeline_tag": "text-to-image", "tags": ["text-to-image"],
                "description": "Local image generation model",
            }], {}),
        ) as request, patch(
            "agent.inference.model_catalog._hugging_face_model_card_image",
            new_callable=AsyncMock, return_value=None,
        ), patch.object(
            service, "detail", new_callable=AsyncMock,
            return_value={"revision": revision, "image_files": [
                {"filename": "model.safetensors", "size_bytes": 100, "downloadable": True},
                {"filename": "config.json", "size_bytes": 20, "downloadable": True},
            ]},
        ):
            results, _ = await service.search_page(
                "image model", limit=8, task="image_generation",
            )
        params = request.await_args.args[1]
        self.assertEqual(params["pipeline_tag"], "text-to-image")
        self.assertNotIn("filter", params)
        self.assertEqual(results[0]["package_type"], "model_package")
        self.assertEqual(results[0]["size_bytes"], 120)
        self.assertEqual(results[0]["image_file_count"], 2)

    async def test_detail_lists_only_safe_digest_verified_image_package_files(self):
        revision = "e" * 40
        payload = {
            "sha": revision,
            "pipeline_tag": "text-to-image",
            "tags": ["text-to-image"],
            "siblings": [
                {"rfilename": "transformer/model.safetensors", "size": 100,
                 "lfs": {"oid": "sha256:" + "a" * 64}},
                {"rfilename": "tokenizer/config.json", "size": 20, "blobId": "b" * 40},
                {"rfilename": "custom.py", "size": 10, "blobId": "c" * 40},
                {"rfilename": "../escape.safetensors", "size": 10, "blobId": "d" * 40},
                {"rfilename": "README.md", "size": 10, "blobId": "f" * 40},
            ],
        }
        with patch(
            "agent.inference.model_catalog._json_get",
            new_callable=AsyncMock, return_value=payload,
        ):
            detail = await HuggingFaceModelCatalog().detail("org/image-model", revision)
        self.assertEqual(detail["package_type"], "model_package")
        self.assertEqual(
            [item["filename"] for item in detail["image_files"]],
            ["tokenizer/config.json", "transformer/model.safetensors"],
        )
        config = next(item for item in detail["image_files"] if item["filename"].endswith("config.json"))
        weights = next(item for item in detail["image_files"] if item["filename"].endswith(".safetensors"))
        self.assertEqual(config["git_sha1"], "b" * 40)
        self.assertTrue(config["downloadable"])
        self.assertEqual(weights["sha256"], "a" * 64)
        self.assertTrue(weights["downloadable"])

    async def test_whisper_cpp_detail_exposes_only_root_level_digest_verified_bin_artifacts(self):
        revision = "f" * 40
        payload = {
            "sha": revision,
            "pipeline_tag": "automatic-speech-recognition",
            "siblings": [
                {"rfilename": "ggml-base.bin", "size": 1024,
                 "lfs": {"oid": "sha256:" + "a" * 64}},
                {"rfilename": "ggml-small.bin", "size": 2048, "blobId": "b" * 40},
                {"rfilename": "nested/ggml-large.bin", "size": 4096,
                 "lfs": {"oid": "sha256:" + "c" * 64}},
                {"rfilename": "../ggml-escape.bin", "size": 4096,
                 "lfs": {"oid": "sha256:" + "d" * 64}},
                {"rfilename": "README.md", "size": 10, "blobId": "e" * 40},
            ],
        }
        with patch(
            "agent.inference.model_catalog._json_get",
            new_callable=AsyncMock,
            return_value=payload,
        ):
            detail = await HuggingFaceModelCatalog().detail(
                "ggerganov/whisper.cpp", revision,
            )
        self.assertEqual(detail["package_type"], "whisper_cpp")
        self.assertEqual(
            [item["filename"] for item in detail["whisper_cpp_files"]],
            ["ggml-base.bin", "ggml-small.bin"],
        )
        self.assertTrue(all(item["downloadable"] for item in detail["whisper_cpp_files"]))
        self.assertEqual(detail["whisper_cpp_files"][0]["sha256"], "a" * 64)
        self.assertEqual(detail["whisper_cpp_files"][1]["git_sha1"], "b" * 40)

    async def test_whisper_cpp_package_identity_is_not_inferred_for_other_repositories(self):
        revision = "a" * 40
        payload = {
            "sha": revision,
            "pipeline_tag": "automatic-speech-recognition",
            "siblings": [
                {"rfilename": "ggml-base.bin", "size": 1024,
                 "lfs": {"oid": "sha256:" + "b" * 64}},
            ],
        }
        with patch(
            "agent.inference.model_catalog._json_get",
            new_callable=AsyncMock,
            return_value=payload,
        ):
            detail = await HuggingFaceModelCatalog().detail("community/whisper", revision)
        self.assertEqual(detail["package_type"], "model_package")
        self.assertEqual(detail["whisper_cpp_files"], [])

        payload["pipeline_tag"] = "text-to-speech"
        with patch(
            "agent.inference.model_catalog._json_get",
            new_callable=AsyncMock,
            return_value=payload,
        ):
            wrong_task = await HuggingFaceModelCatalog().detail(
                "ggerganov/whisper.cpp", revision,
            )
        self.assertEqual(wrong_task["package_type"], "model_package")
        self.assertEqual(wrong_task["whisper_cpp_files"], [])


class ModelRecommendationTests(unittest.IsolatedAsyncioTestCase):
    async def test_recommendations_prioritize_fitting_size_verified_artifact(self):
        service = HuggingFaceModelCatalog()
        candidates = [{"model_id": "org/small", "downloads": 100}, {"model_id": "org/large", "downloads": 10000}]
        details = {"org/small": {"gguf_files": [{"filename": "small.gguf", "size_bytes": 100, "sha256": "a" * 64, "downloadable": True}]},
                   "org/large": {"gguf_files": [{"filename": "large.gguf", "size_bytes": 10**12, "sha256": "b" * 64, "downloadable": True}]}}
        with patch.object(service, "search", new_callable=AsyncMock, return_value=candidates), patch.object(service, "detail", new_callable=AsyncMock, side_effect=lambda repo, revision=None: details[repo]):
            results = await service.recommendations("small", total_ram_bytes=8 * 1024**3, available_ram_bytes=6 * 1024**3, limit=2)
        self.assertEqual(results[0]["model_id"], "org/small")
        self.assertTrue(results[0]["recommended"])
        self.assertFalse(results[1]["recommended"])
        self.assertTrue(all(item["resource_estimate_advisory"] for item in results))

    async def test_recommendations_reject_artifact_when_storage_is_insufficient(self):
        service = HuggingFaceModelCatalog()
        candidate = {"model_id": "org/model", "downloads": 100}
        detail = {"gguf_files": [{
            "filename": "model.gguf", "size_bytes": 100 * 1024**2,
            "sha256": "a" * 64, "downloadable": True,
        }]}
        with patch.object(service, "search", new_callable=AsyncMock, return_value=[candidate]), patch.object(
            service, "detail", new_callable=AsyncMock, return_value=detail
        ):
            results = await service.recommendations(
                "small",
                total_ram_bytes=16 * 1024**3,
                available_ram_bytes=12 * 1024**3,
                available_storage_bytes=200 * 1024**2,
            )
        self.assertFalse(results[0]["recommended"])
        self.assertFalse(results[0]["recommended_artifact"]["fits_available_storage"])
        self.assertTrue(results[0]["recommended_artifact"]["fits_available_ram"])

    async def test_recommendations_reject_invalid_memory(self):
        with self.assertRaises(ValueError):
            await HuggingFaceModelCatalog().recommendations("small", total_ram_bytes=100, available_ram_bytes=101)

    async def test_recommendations_reject_invalid_storage(self):
        with self.assertRaises(ValueError):
            await HuggingFaceModelCatalog().recommendations(
                "small", total_ram_bytes=100, available_ram_bytes=50,
                available_storage_bytes=-1,
            )





class _FakeStreamResponse:
    def __init__(self, body: bytes):
        self.body = body
        self.headers = {}

    def raise_for_status(self):
        return None

    async def aiter_bytes(self):
        yield self.body


class _FakeStreamContext:
    def __init__(self, response):
        self.response = response

    async def __aenter__(self):
        return self.response

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class _FakeAsyncClient:
    def __init__(self, responses):
        self.responses = responses if isinstance(responses, list) else [responses]
        self.requests = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    def stream(self, method, url, *, params=None, headers=None):
        self.requests.append((method, url, params, headers))
        response_index = min(len(self.requests) - 1, len(self.responses) - 1)
        return _FakeStreamContext(self.responses[response_index])


class OllamaSearchPaginationTests(unittest.IsolatedAsyncioTestCase):
    async def test_search_uses_upstream_page_and_slices_absolute_offset(self):
        html = "".join(f'<a href="/library/model-{i}">Model {i}</a>' for i in range(20)).encode()
        client = _FakeAsyncClient(_FakeStreamResponse(html))
        with patch("agent.inference.model_catalog.httpx.AsyncClient", return_value=client):
            results = await OllamaPublicCatalog().search("llama", limit=9, offset=24)
        self.assertEqual(client.requests[0][0], "GET")
        self.assertEqual(client.requests[0][1], _OLLAMA_SEARCH)
        self.assertEqual(client.requests[0][2], {"q": "llama", "page": 2})
        self.assertEqual([item["model_id"] for item in results], [f"model-{i}" for i in range(4, 13)])

    async def test_search_adds_real_model_readme_image_when_available(self):
        search_html = b'<a href="/library/llava-llama3">LLaVA</a>'
        model_html = (
            b'<meta name="description" content="Vision model for images">'
            b'<img src="/assets/library/llava-llama3/model-image-id">'
            b'<div>7.3 GB</div>'
        )
        client = _FakeAsyncClient([
            _FakeStreamResponse(search_html),
            _FakeStreamResponse(model_html),
        ])
        with patch("agent.inference.model_catalog.httpx.AsyncClient", return_value=client):
            results = await OllamaPublicCatalog().search("llava", limit=1)
        self.assertEqual(
            results[0]["thumbnail_url"],
            "https://ollama.com/assets/library/llava-llama3/model-image-id",
        )
        self.assertEqual(results[0]["description"], "Vision model for images")
        self.assertEqual(results[0]["size_bytes"], int(7.3 * 1024**3))

    async def test_search_continues_on_next_upstream_page_when_ui_page_crosses_boundary(self):
        first_page = "".join(f'<a href="/library/first-{i}">First {i}</a>' for i in range(20)).encode()
        second_page = "".join(f'<a href="/library/second-{i}">Second {i}</a>' for i in range(20)).encode()
        client = _FakeAsyncClient([
            _FakeStreamResponse(first_page),
            _FakeStreamResponse(second_page),
        ])
        with patch("agent.inference.model_catalog.httpx.AsyncClient", return_value=client):
            results = await OllamaPublicCatalog().search("llama", limit=9, offset=16)
        self.assertEqual(
            [request[2]["page"] for request in client.requests if request[1] == _OLLAMA_SEARCH],
            [1, 2],
        )
        self.assertEqual(
            [item["model_id"] for item in results],
            ["first-16", "first-17", "first-18", "first-19", "second-0", "second-1", "second-2", "second-3", "second-4"],
        )



class DiffusionCompanionFileTests(unittest.IsolatedAsyncioTestCase):
    async def test_diffusion_gguf_package_includes_its_vae(self):
        def entry(name):
            return {"rfilename": name, "size": 10, "lfs": {"sha256": "a" * 64}}

        payload = {
            "sha": "b" * 40,
            "siblings": [
                entry("wan.gguf"), entry("wan2.2_vae.safetensors"),
                entry("model.safetensors"),
            ],
        }
        for pipeline, expected in (
            ("text-to-video", {"wan.gguf", "wan2.2_vae.safetensors"}),
            ("text-generation", {"wan.gguf"}),
        ):
            with patch(
                "agent.inference.model_catalog._json_get",
                AsyncMock(return_value={**payload, "pipeline_tag": pipeline}),
            ):
                detail = await HuggingFaceModelCatalog().detail("owner/repo")
            self.assertEqual({item["filename"] for item in detail["gguf_files"]}, expected)


    async def test_detail_uses_stored_hugging_face_token_for_gated_metadata(self):
        revision = "d" * 40
        payload = {
            "sha": revision,
            "siblings": [{
                "rfilename": "config.json",
                "size": 12,
                "blobId": "a" * 40,
            }],
            "cardData": {"license": "apache-2.0"},
            "tags": [],
            "gated": "auto",
        }
        token = "hf_abcdefghij123456"
        with patch(
            "agent.inference.model_catalog._json_get",
            new_callable=AsyncMock,
            return_value=payload,
        ) as json_get:
            detail = await HuggingFaceModelCatalog().detail(
                "org/model", revision=revision, hf_token=token
            )
        self.assertEqual(detail["revision"], revision)
        self.assertTrue(detail["gated"])
        self.assertEqual(
            json_get.await_args.kwargs["headers"],
            {"Authorization": "Bearer " + token},
        )

if __name__ == "__main__":
    unittest.main()
