import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

from agent.inference.official_runtime_catalog import (
    OfficialLlamaCppReleaseCatalog,
    OfficialRuntimeDiscoveryError,
    _target_label,
    load_runtime_source_catalog,
)


class OfficialRuntimeCatalogTests(unittest.IsolatedAsyncioTestCase):
    def test_embedded_catalog_pins_official_repository_and_discovery_only_policy(self):
        runtime = load_runtime_source_catalog()["runtimes"][0]
        self.assertEqual(runtime["source_repository"], "ggml-org/llama.cpp")
        self.assertEqual(runtime["release_api_url"], "https://api.github.com/repos/ggml-org/llama.cpp/releases/latest")
        self.assertFalse(runtime["asset_policy"]["install_authorized_by_source_discovery"])

    def test_asset_name_matching_is_conservative(self):
        target = {"os": "darwin", "architecture": "arm64", "backend": "metal", "abi": "macos-arm64"}
        self.assertIsNone(_target_label("llama-bundle.zip", target))
        self.assertEqual(_target_label("llama-macos-arm64-metal.zip", target), "candidate_target_match")
        self.assertIsNone(_target_label("llama-macos-arm64-metal.sha256", target))

    async def test_release_candidate_is_never_installable(self):
        target = {"os": "darwin", "architecture": "arm64", "backend": "metal", "abi": "macos-arm64"}
        payload = {
            "tag_name": "b9999",
            "html_url": "https://github.com/ggml-org/llama.cpp/releases/tag/b9999",
            "draft": False, "prerelease": False,
            "assets": [{
                "name": "llama-macos-arm64-metal.zip",
                "browser_download_url": "https://github.com/ggml-org/llama.cpp/releases/download/b9999/llama-macos-arm64-metal.zip",
                "size": 100, "digest": "sha256:" + "a" * 64,
            }],
        }
        request = httpx.Request("GET", "https://api.github.com/repos/ggml-org/llama.cpp/releases/latest")
        response = httpx.Response(200, request=request, json=payload)
        mock_client = MagicMock()
        stream_context = MagicMock()
        stream_context.__aenter__ = AsyncMock(return_value=response)
        stream_context.__aexit__ = AsyncMock(return_value=False)
        mock_client.stream.return_value = stream_context
        factory = patch("agent.inference.official_runtime_catalog.httpx.AsyncClient").start()
        self.addCleanup(patch.stopall)
        factory.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        factory.return_value.__aexit__ = AsyncMock(return_value=False)

        result = await OfficialLlamaCppReleaseCatalog().candidates(target, client_factory=factory)
        self.assertFalse(result["install_authorized"])
        self.assertFalse(result["candidates"][0]["installable"])
        self.assertEqual(result["candidates"][0]["sha256"], "a" * 64)

    async def test_unsupported_target_does_not_make_network_request(self):
        factory = AsyncMock()
        result = await OfficialLlamaCppReleaseCatalog().candidates(
            {"os": "linux", "architecture": "x86_64", "backend": "cpu", "abi": "generic"},
            client_factory=factory,
        )
        self.assertEqual(result["status"], "unsupported_target")
        self.assertFalse(result["install_authorized"])
        factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
