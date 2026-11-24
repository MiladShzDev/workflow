from __future__ import annotations

import unittest

import httpx

from agent.inference.runtime_discovery import RuntimeDiscoveryService


class RuntimeDiscoveryServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_empty_query_returns_only_exact_official_upstream_repositories(self):
        service = RuntimeDiscoveryService()
        result = await service.search()
        self.assertGreaterEqual(len(result.results), 8)
        self.assertTrue(all(item["source_verified"] for item in result.results))
        self.assertTrue(all(item["installable"] is False for item in result.results))
        self.assertTrue(all(item["verification_basis"] == "exact_official_repository_allowlist" for item in result.results))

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
        for query, limit in (("\x00", 10), ("x" * 101, 10), ("test", 21), ("test", True)):
            with self.subTest(query=query, limit=limit):
                with self.assertRaises(ValueError):
                    await service.search(query, limit=limit)

    async def test_untrusted_or_malformed_github_urls_are_not_returned(self):
        result = RuntimeDiscoveryService._community_result({
            "full_name": "bad/repo",
            "html_url": "https://evil.example/bad/repo",
        })
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
