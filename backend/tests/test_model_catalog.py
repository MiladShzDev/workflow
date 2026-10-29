import unittest
from unittest.mock import AsyncMock, patch
from agent.inference.model_catalog import (
    HuggingFaceModelCatalog, OllamaPublicCatalog, _OLLAMA_SEARCH,
    _OllamaModelLinks, _size, _sha256,
)


class ModelCatalogParsingTests(unittest.TestCase):
    def test_ollama_search_uses_accessible_registry_host(self):
        self.assertEqual(_OLLAMA_SEARCH, "https://registry.ollama.com/search")

    def test_ollama_parser_only_accepts_safe_library_slugs(self):
        parser = _OllamaModelLinks()
        parser.feed('<a href="/library/llama3.2">Llama</a><a href="/library/../settings">bad</a><a href="https://attacker.invalid/library/evil">bad</a><a href="https://ollama.com/library/deepseek-r1">DeepSeek</a><a href="/library/qwen2.5/">Qwen</a>')
        self.assertEqual(list(parser.models.items()), [("llama3.2", "https://ollama.com/library/llama3.2"), ("deepseek-r1", "https://ollama.com/library/deepseek-r1"), ("qwen2.5", "https://ollama.com/library/qwen2.5")])
 
    def test_ollama_parser_reads_serialized_result_routes(self):
        parser = _OllamaModelLinks()
        parser.feed('<script>window.__data = { "href": "/library/qwen2.5", "bad": "/library/../settings" }</script>')
        self.assertEqual(list(parser.models.items()), [("qwen2.5", "https://ollama.com/library/qwen2.5")])

    def test_lfs_digest_and_size_are_validated(self):
        self.assertEqual(_sha256({"lfs": {"oid": "sha256:" + "A" * 64}}), "a" * 64)
        self.assertIsNone(_sha256({"lfs": {"oid": "x" * 64}}))
        self.assertEqual(_size({"size": 12}), 12)
        self.assertEqual(_size({"lfs": {"size": 13}}), 13)
        self.assertIsNone(_size({"size": True}))


class HuggingFaceSearchTests(unittest.IsolatedAsyncioTestCase):
    async def test_search_keeps_valid_repo_when_revision_is_not_expanded(self):
        service = HuggingFaceModelCatalog()
        with patch("agent.inference.model_catalog._json_get", new_callable=AsyncMock, return_value=[
            {"id": "meta-llama/Llama-3.2-1B", "downloads": 1000},
            {"id": "../unsafe", "downloads": 5},
        ]):
            results = await service.search("llama", limit=8)
        self.assertEqual([item["model_id"] for item in results], ["meta-llama/Llama-3.2-1B"])
        self.assertIsNone(results[0]["revision"])
        self.assertIsNone(results[0]["provenance_url"])


class ModelRecommendationTests(unittest.IsolatedAsyncioTestCase):
    async def test_recommendations_prioritize_fitting_size_verified_artifact(self):
        service = HuggingFaceModelCatalog()
        candidates = [{"model_id": "org/small", "downloads": 100}, {"model_id": "org/large", "downloads": 10000}]
        details = {"org/small": {"gguf_files": [{"filename": "small.gguf", "size_bytes": 100, "sha256": "a" * 64, "downloadable": True}]},
                   "org/large": {"gguf_files": [{"filename": "large.gguf", "size_bytes": 10**12, "sha256": "b" * 64, "downloadable": True}]}}
        with patch.object(service, "search", new_callable=AsyncMock, return_value=candidates), patch.object(service, "detail", new_callable=AsyncMock, side_effect=lambda repo: details[repo]):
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


if __name__ == "__main__":
    unittest.main()
