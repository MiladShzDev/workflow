from __future__ import annotations

import unittest

import httpx

from agent.inference.runtime_discovery import RuntimeDiscoveryService


class RuntimeDiscoveryServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_empty_query_returns_only_exact_official_upstream_repositories(self):
        def handler(request: httpx.Request):
            raise AssertionError(f"Native catalog must not query package managers: {request.url}")

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        service = RuntimeDiscoveryService(client=client)
        result = await service.search()
        self.assertEqual(len(result.results), 30)
        self.assertTrue(all(item["source_verified"] for item in result.results))
        acquisition_repositories = {
            item["repository"]
            for item in result.results
            if item["acquisition_supported"]
        }
        self.assertEqual(
            acquisition_repositories,
            {"ggml-org/llama.cpp", "leejet/stable-diffusion.cpp"},
        )
        stable_diffusion = next(
            item for item in result.results
            if item["repository"] == "leejet/stable-diffusion.cpp"
        )
        self.assertEqual(stable_diffusion["vendor"], "leejet")
        self.assertTrue(stable_diffusion["source_verified"])
        self.assertFalse(stable_diffusion["installable"])
        self.assertTrue(all(item["installable"] is False for item in result.results))
        self.assertTrue(all(
            item["verification_basis"] == "exact_official_repository_allowlist"
            for item in result.results
        ))
        self.assertNotIn("homebrew_formulae", result.source_status)
        self.assertTrue(all(item["source"] == "github" for item in result.results))
        self.assertEqual(len({item["repository"] for item in result.results}), 30)

    async def test_query_combines_official_projects_and_unverified_github_results(self):
        def handler(request: httpx.Request):
            self.assertEqual(request.url.host, "api.github.com")
            return httpx.Response(200, json={
                "items": [
                    {
                        "full_name": "community/fast-engine",
                        "html_url": "https://github.com/community/fast-engine",
                        "description": "Fast inference runtime",
                        "owner": {"login": "community"},
                        "stargazers_count": 123,
                        "language": "Rust",
                        "archived": False,
                    },
                    {
                        "full_name": "ggml-org/llama.cpp",
                        "html_url": "https://github.com/ggml-org/llama.cpp",
                        "owner": {"login": "ggml-org"},
                        "stargazers_count": 999,
                        "archived": False,
                    },
                ]
            })

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        result = await RuntimeDiscoveryService(client=client).search("llama", limit=10)
        by_id = {item["runtime_id"]: item for item in result.results}
        self.assertIn("github:community/fast-engine", by_id)
        self.assertFalse(by_id["github:community/fast-engine"]["source_verified"])
        self.assertEqual(
            by_id["github:community/fast-engine"]["installability_reason_code"],
            "UPSTREAM_PUBLISHER_NOT_VERIFIED",
        )
        self.assertTrue(by_id["github:ggml-org/llama.cpp"]["source_verified"])
        self.assertEqual(result.source_status["github_public_search"], "available")

    async def test_rate_limited_github_search_keeps_curated_official_results(self):
        client = httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda _request: httpx.Response(
                    403, headers={"X-RateLimit-Remaining": "0"}, json={"message": "rate limit"}
                )
            )
        )
        self.addAsyncCleanup(client.aclose)
        result = await RuntimeDiscoveryService(client=client).search("ollama")
        self.assertEqual(result.source_status["github_public_search"], "rate_limited")
        self.assertTrue(any(item["repository"] == "ollama/ollama" for item in result.results))

    async def test_invalid_query_and_limit_are_rejected(self):
        service = RuntimeDiscoveryService()
        for query, limit in (("\x00", 10), ("x" * 101, 10), ("test", 31), ("test", True)):
            with self.subTest(query=query, limit=limit), self.assertRaises(ValueError):
                await service.search(query, limit=limit)

    async def test_untrusted_or_malformed_github_urls_are_not_returned(self):
        result = RuntimeDiscoveryService._community_result({
            "full_name": "bad/repo",
            "html_url": "https://evil.example/bad/repo",
        })
        self.assertIsNone(result)


    async def test_latest_release_returns_bounded_assets_as_unverified_metadata(self):
        def handler(request: httpx.Request):
            self.assertEqual(request.url.path, "/repos/ggml-org/llama.cpp/releases/latest")
            return httpx.Response(200, json={
                "tag_name": "b5000",
                "name": "Release b5000",
                "published_at": "2026-11-20T10:00:00Z",
                "html_url": "https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
                "draft": False,
                "prerelease": False,
                "assets": [
                    {
                        "name": "llama-macos-arm64.zip",
                        "browser_download_url": "https://github.com/ggml-org/llama.cpp/releases/download/b5000/llama-macos-arm64.zip",
                        "size": 12345,
                        "content_type": "application/zip",
                        "digest": "sha256:" + "a" * 64,
                    },
                    {
                        "name": "unsafe.zip",
                        "browser_download_url": "https://evil.example/ggml-org/llama.cpp/releases/download/b5000/unsafe.zip",
                        "size": 1,
                    },
                    {
                        "name": "credentialed.zip",
                        "browser_download_url": "https://user:pass@github.com/ggml-org/llama.cpp/releases/download/b5000/credentialed.zip",
                        "size": 1,
                    },
                ],
            })
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        result = await RuntimeDiscoveryService(client=client).latest_release("ggml-org/llama.cpp")
        self.assertEqual(result["source_status"], "available")
        self.assertEqual(result["release"]["tag_name"], "b5000")
        self.assertEqual(len(result["release"]["assets"]), 1)
        self.assertEqual(result["release"]["assets"][0]["name"], "llama-macos-arm64.zip")
        asset = result["release"]["assets"][0]
        self.assertEqual(asset["target_assessment"], "not_assessed")
        self.assertEqual(asset["digest_status"], "publisher_declared_unverified")
        self.assertTrue(result["installation_policy"]["assets_are_not_install_authorization"])

    async def test_latest_release_rejects_non_allowlisted_repository(self):
        with self.assertRaises(ValueError):
            await RuntimeDiscoveryService().latest_release("community/fast-engine")

    async def test_latest_release_reports_missing_stable_release(self):
        client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _request: httpx.Response(404)))
        self.addAsyncCleanup(client.aclose)
        result = await RuntimeDiscoveryService(client=client).latest_release("ollama/ollama")
        self.assertEqual(result["source_status"], "no_stable_release")
        self.assertIsNone(result["release"])

    async def test_stable_diffusion_cpp_is_exact_official_acquisition_source(self):
        def handler(request: httpx.Request):
            self.assertEqual(
                request.url.path,
                "/repos/leejet/stable-diffusion.cpp/releases/latest",
            )
            return httpx.Response(200, json={
                "tag_name": "master-825c96f",
                "html_url": (
                    "https://github.com/leejet/stable-diffusion.cpp/"
                    "releases/tag/master-825c96f"
                ),
                "draft": False,
                "prerelease": False,
                "assets": [{
                    "name": "sd-master-825c96f-bin-Darwin-macOS-27.0-arm64.zip",
                    "browser_download_url": (
                        "https://github.com/leejet/stable-diffusion.cpp/releases/"
                        "download/master-825c96f/"
                        "sd-master-825c96f-bin-Darwin-macOS-27.0-arm64.zip"
                    ),
                    "size": 12345,
                    "digest": "sha256:" + "a" * 64,
                }],
            })

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        from agent.inference.runtime_upstream_acquisition import (
            OfficialGitHubRuntimeAcquirer,
        )

        asset = await OfficialGitHubRuntimeAcquirer(
            client=client
        ).resolve_latest(
            "leejet/stable-diffusion.cpp",
            os_name="darwin",
            architecture="arm64",
        )
        self.assertEqual(asset.repository, "leejet/stable-diffusion.cpp")
        self.assertEqual(asset.target_os, "darwin")
        self.assertEqual(asset.target_architecture, "arm64")
        self.assertEqual(asset.publisher_sha256, "a" * 64)


    async def test_stable_diffusion_cpp_query_returns_curated_official_project(self):
        def handler(request: httpx.Request):
            raise AssertionError("A curated exact query must not require public GitHub search")

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        result = await RuntimeDiscoveryService(client=client).search(
            "leejet/stable-diffusion.cpp",
            limit=10,
        )
        self.assertEqual(len(result.results), 1)
        project = result.results[0]
        self.assertEqual(project["repository"], "leejet/stable-diffusion.cpp")
        self.assertTrue(project["source_verified"])
        self.assertTrue(project["acquisition_supported"])
        self.assertFalse(project["installable"])

    async def test_release_acquirer_rejects_non_allowlisted_fork_before_network(self):
        def handler(request: httpx.Request):
            raise AssertionError(f"Unexpected request: {request.url}")

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        from agent.inference.runtime_upstream_acquisition import (
            OfficialGitHubRuntimeAcquirer,
            RuntimeUpstreamAcquisitionError,
        )

        with self.assertRaisesRegex(
            RuntimeUpstreamAcquisitionError,
            "runtime_upstream_repository_not_allowlisted",
        ):
            await OfficialGitHubRuntimeAcquirer(
                client=client
            ).resolve_latest(
                "community/stable-diffusion.cpp",
                os_name="darwin",
                architecture="arm64",
            )

if __name__ == "__main__":
    unittest.main()
