from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import httpx
from agent.inference.runtime_upstream_acquisition import (
    OfficialGitHubRuntimeAcquirer,
    RuntimeUpstreamAcquisitionError,
)


class OfficialGitHubRuntimeAcquirerTests(unittest.IsolatedAsyncioTestCase):
    async def test_resolves_exact_host_asset_and_downloads_with_publisher_digest(self):
        payload = b"official runtime archive bytes"
        digest = hashlib.sha256(payload).hexdigest()
        asset_url = "https://github.com/ggml-org/llama.cpp/releases/download/b5000/llama-macos-arm64.tar.gz"
        release = {
            "tag_name": "b5000",
            "html_url": "https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
            "draft": False,
            "prerelease": False,
            "assets": [{
                "name": "llama-macos-arm64.tar.gz",
                "browser_download_url": asset_url,
                "size": len(payload),
                "digest": f"sha256:{digest}",
            }],
        }

        def handler(request: httpx.Request):
            if request.url.host == "api.github.com":
                return httpx.Response(200, json=[release])
            if request.url.host == "github.com":
                return httpx.Response(
                    302,
                    headers={"Location": "https://release-assets.githubusercontent.com/asset"},
                )
            if request.url.host == "release-assets.githubusercontent.com":
                return httpx.Response(
                    200,
                    content=payload,
                    headers={"Content-Length": str(len(payload))},
                )
            raise AssertionError(f"Unexpected host: {request.url.host}")

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)
        self.addAsyncCleanup(client.aclose)
        acquirer = OfficialGitHubRuntimeAcquirer(client=client)
        asset = await acquirer.resolve_latest("ggml-org/llama.cpp", os_name="darwin", architecture="arm64")
        self.assertEqual(asset.tag_name, "b5000")
        self.assertEqual(asset.publisher_sha256, digest)

        with tempfile.TemporaryDirectory() as temp:
            result = await acquirer.download(asset, destination_root=temp, consent=True)
            installed_bytes = Path(result["path"]).read_bytes()
        self.assertEqual(installed_bytes, payload)
        self.assertEqual(result["sha256"], digest)
        self.assertEqual(result["publisher_digest_status"], "verified")

    async def test_accepts_bounded_release_metadata_larger_than_two_megabytes(self):
        release = {
            "tag_name": "b5001",
            "html_url": "https://github.com/ggml-org/llama.cpp/releases/tag/b5001",
            "draft": False,
            "prerelease": True,
            "assets": [{
                "name": "llama-b5001-bin-macos-arm64.tar.gz",
                "browser_download_url": (
                    "https://github.com/ggml-org/llama.cpp/releases/download/"
                    "b5001/llama-b5001-bin-macos-arm64.tar.gz"
                ),
                "size": 1024,
            }],
            "release_notes_padding": "x" * (3 * 1024 * 1024),
        }
        body = json.dumps([release]).encode("utf-8")

        def handler(_request: httpx.Request):
            return httpx.Response(
                200,
                content=body,
                headers={"Content-Type": "application/json"},
            )

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        asset = await OfficialGitHubRuntimeAcquirer(client=client).resolve_latest(
            "ggml-org/llama.cpp",
            os_name="darwin",
            architecture="arm64",
        )
        self.assertEqual(asset.tag_name, "b5001")

    async def test_rejects_release_metadata_above_sixteen_megabytes(self):
        def handler(_request: httpx.Request):
            return httpx.Response(
                200,
                content=b"[]",
                headers={
                    "Content-Type": "application/json",
                    "Content-Length": str(16 * 1024 * 1024 + 1),
                },
            )

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(
            RuntimeUpstreamAcquisitionError,
            "runtime_upstream_release_size_limit",
        ):
            await OfficialGitHubRuntimeAcquirer(client=client).resolve_latest(
                "ggml-org/llama.cpp",
                os_name="darwin",
                architecture="arm64",
            )

    async def test_reports_github_api_rate_limit_without_hiding_http_status(self):
        def handler(_request: httpx.Request):
            return httpx.Response(
                403,
                headers={"X-RateLimit-Remaining": "0"},
                json={"message": "API rate limit exceeded"},
            )

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(
            RuntimeUpstreamAcquisitionError,
            "runtime_upstream_github_rate_limited",
        ):
            await OfficialGitHubRuntimeAcquirer(client=client).resolve_latest(
                "ggml-org/llama.cpp",
                os_name="darwin",
                architecture="arm64",
            )

    async def test_refuses_ambiguous_host_assets(self):
        release = {
            "tag_name": "b5000",
            "html_url": "https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
            "draft": False,
            "prerelease": False,
            "assets": [
                {"name": f"llama-macos-arm64-{index}.tar.gz",
                 "browser_download_url": f"https://github.com/ggml-org/llama.cpp/releases/download/b5000/llama-macos-arm64-{index}.tar.gz",
                 "size": 10}
                for index in (1, 2)
            ],
        }
        client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _request: httpx.Response(200, json=[release])))
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(RuntimeUpstreamAcquisitionError, "asset_ambiguous"):
            await OfficialGitHubRuntimeAcquirer(client=client).resolve_latest(
                "ggml-org/llama.cpp", os_name="darwin", architecture="arm64"
            )

    async def test_llama_cpp_selects_latest_official_prerelease_with_matching_macos_asset(self):
        stable = {
            "tag_name": "v0.8.0",
            "html_url": "https://github.com/ggml-org/llama.cpp/releases/tag/v0.8.0",
            "draft": False,
            "prerelease": False,
            "assets": [{
                "name": "nightly-tag.txt",
                "browser_download_url": "https://github.com/ggml-org/llama.cpp/releases/download/v0.8.0/nightly-tag.txt",
                "size": 7,
            }],
        }
        prerelease = {
            "tag_name": "b12791",
            "html_url": "https://github.com/ggml-org/llama.cpp/releases/tag/b12791",
            "draft": False,
            "prerelease": True,
            "assets": [{
                "name": "llama-b12791-bin-macos-arm64.tar.gz",
                "browser_download_url": (
                    "https://github.com/ggml-org/llama.cpp/releases/download/"
                    "b12791/llama-b12791-bin-macos-arm64.tar.gz"
                ),
                "size": 1024,
                "digest": "sha256:" + "a" * 64,
            }],
        }

        def handler(request: httpx.Request):
            if request.url.host == "api.github.com":
                self.assertEqual(request.url.path, "/repos/ggml-org/llama.cpp/releases")
                self.assertEqual(request.url.params.get("per_page"), "30")
                return httpx.Response(200, json=[stable, prerelease])
            raise AssertionError(f"Unexpected request: {request.url}")

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        asset = await OfficialGitHubRuntimeAcquirer(client=client).resolve_latest(
            "ggml-org/llama.cpp", os_name="darwin", architecture="arm64"
        )
        self.assertEqual(asset.tag_name, "b12791")
        self.assertTrue(asset.is_prerelease)
        self.assertEqual(asset.name, "llama-b12791-bin-macos-arm64.tar.gz")

    async def test_ollama_resolves_only_windows_x64_standalone_archive_and_downloads(self):
        payload = b"ollama standalone windows runtime archive"
        digest = hashlib.sha256(payload).hexdigest()
        tag = "v0.40.18"
        base_url = "https://github.com/ollama/ollama/releases/download/" + tag + "/"
        asset_name = "ollama-windows-amd64.zip"
        asset_url = base_url + asset_name
        release = {
            "tag_name": tag,
            "html_url": "https://github.com/ollama/ollama/releases/tag/" + tag,
            "draft": False,
            "prerelease": False,
            "assets": [
                {
                    "name": "install.ps1",
                    "browser_download_url": base_url + "install.ps1",
                    "size": 20,
                },
                {
                    "name": "OllamaSetup.exe",
                    "browser_download_url": base_url + "OllamaSetup.exe",
                    "size": 20,
                },
                {
                    "name": "ollama-windows-amd64-mlx.zip",
                    "browser_download_url": base_url + "ollama-windows-amd64-mlx.zip",
                    "size": 20,
                },
                {
                    "name": "ollama-windows-amd64-rocm.zip",
                    "browser_download_url": base_url + "ollama-windows-amd64-rocm.zip",
                    "size": 20,
                },
                {
                    "name": "ollama-windows-arm64.zip",
                    "browser_download_url": base_url + "ollama-windows-arm64.zip",
                    "size": 20,
                },
                {
                    "name": asset_name,
                    "browser_download_url": asset_url,
                    "size": len(payload),
                    "digest": "sha256:" + digest,
                },
            ],
        }

        def handler(request: httpx.Request):
            if request.url.host == "api.github.com":
                return httpx.Response(200, json=release)
            if request.url.host == "github.com" and request.url.path.endswith(asset_name):
                return httpx.Response(
                    200,
                    content=payload,
                    headers={"Content-Length": str(len(payload))},
                )
            raise AssertionError(f"Unexpected request: {request.url}")

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)
        self.addAsyncCleanup(client.aclose)
        acquirer = OfficialGitHubRuntimeAcquirer(client=client)
        asset = await acquirer.resolve_latest(
            "ollama/ollama", os_name="windows", architecture="x86_64"
        )
        self.assertEqual(asset.name, asset_name)
        self.assertEqual(asset.publisher_sha256, digest)

        with tempfile.TemporaryDirectory() as temp:
            result = await acquirer.download(asset, destination_root=temp, consent=True)
            downloaded = Path(result["path"]).read_bytes()
        self.assertEqual(downloaded, payload)
        self.assertEqual(result["publisher_digest_status"], "verified")

    async def test_ollama_rejects_unimplemented_host_targets(self):
        acquirer = OfficialGitHubRuntimeAcquirer()
        targets = (("darwin", "arm64"), ("darwin", "x86_64"), ("windows", "arm64"))
        for os_name, architecture in targets:
            with (
                self.subTest(os_name=os_name, architecture=architecture),
                self.assertRaisesRegex(RuntimeUpstreamAcquisitionError, "target_unsupported"),
            ):
                    await acquirer.resolve_latest(
                        "ollama/ollama", os_name=os_name, architecture=architecture
                    )

    async def test_ollama_download_rejects_forged_gpu_variant_asset(self):
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset

        acquirer = OfficialGitHubRuntimeAcquirer()
        for asset_name in (
            "ollama-windows-amd64-rocm.zip",
            "ollama-windows-amd64-mlx.zip",
        ):
            with self.subTest(asset_name=asset_name):
                asset = OfficialReleaseAsset(
                    repository="ollama/ollama",
                    tag_name="v0.40.18",
                    release_url="https://github.com/ollama/ollama/releases/tag/v0.40.18",
                    name=asset_name,
                    download_url=(
                        "https://github.com/ollama/ollama/releases/download/"
                        "v0.40.18/" + asset_name
                    ),
                    size_bytes=1,
                    publisher_sha256=None,
                    target_os="windows",
                    target_architecture="x86_64",
                )
                with (
                    tempfile.TemporaryDirectory() as temp,
                    self.assertRaisesRegex(
                        RuntimeUpstreamAcquisitionError,
                        "asset_url_rejected",
                    ),
                ):
                        await acquirer.download(
                            asset,
                            destination_root=temp,
                            consent=True,
                        )

    async def test_rejects_official_repository_without_registered_release_adapter(self):
        with self.assertRaisesRegex(
            RuntimeUpstreamAcquisitionError,
            "source_adapter_not_registered",
        ):
            await OfficialGitHubRuntimeAcquirer().resolve_latest(
                "openvinotoolkit/openvino", os_name="windows", architecture="x86_64"
            )


    async def test_download_preserves_safe_connect_failure_category_and_cleans_partial_file(self):
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset

        def handler(request: httpx.Request):
            raise httpx.ConnectError("sensitive transport detail", request=request)

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        acquirer = OfficialGitHubRuntimeAcquirer(client=client)
        asset = OfficialReleaseAsset(
            repository="ggml-org/llama.cpp",
            tag_name="b5000",
            release_url="https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
            name="llama-b5000-bin-macos-arm64.tar.gz",
            download_url=(
                "https://github.com/ggml-org/llama.cpp/releases/download/"
                "b5000/llama-b5000-bin-macos-arm64.tar.gz"
            ),
            size_bytes=128,
            publisher_sha256=None,
            target_os="darwin",
            target_architecture="arm64",
        )

        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(
                RuntimeUpstreamAcquisitionError,
                "runtime_upstream_download_connect_failed",
            ) as raised:
                await acquirer.download(
                    asset,
                    destination_root=temp,
                    consent=True,
                )

            self.assertNotIn("sensitive transport detail", str(raised.exception))
            self.assertEqual(list(Path(temp).iterdir()), [])

    async def test_download_requires_explicit_consent(self):
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset

        asset = OfficialReleaseAsset(
            repository="ggml-org/llama.cpp",
            tag_name="b5000",
            release_url="https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
            name="llama-macos-arm64.tar.gz",
            download_url="https://github.com/ggml-org/llama.cpp/releases/download/b5000/llama-macos-arm64.tar.gz",
            size_bytes=1,
            publisher_sha256=None,
            target_os="darwin",
            target_architecture="arm64",
        )
        with (
            tempfile.TemporaryDirectory() as temp,
            self.assertRaisesRegex(RuntimeUpstreamAcquisitionError, "consent_required"),
        ):
                await OfficialGitHubRuntimeAcquirer().download(asset, destination_root=temp, consent=False)
