from __future__ import annotations

import hashlib
import unittest

import httpx

from agent.inference.openvino_pypi_acquisition import (
    OPENVINO_PYPI_VERSIONS,
    OpenVinoPyPiReleaseResolver,
    OpenVinoPyPiResolutionError,
)


def release(project: str, python_version: str = "3.11") -> dict:
    compact = python_version.replace(".", "")
    if project == "openvino":
        filename = f"openvino-{OPENVINO_PYPI_VERSIONS[project]}-22982-cp{compact}-cp{compact}-macosx_11_0_arm64.whl"
    elif project == "openvino-genai":
        filename = f"openvino_genai-{OPENVINO_PYPI_VERSIONS[project]}-2636-cp{compact}-cp{compact}-macosx_11_0_arm64.whl"
    else:
        filename = f"openvino_tokenizers-{OPENVINO_PYPI_VERSIONS[project]}-py3-none-macosx_11_0_arm64.whl"
    digest = hashlib.sha256(filename.encode()).hexdigest()
    return {
        "info": {
            "name": project,
            "version": OPENVINO_PYPI_VERSIONS[project],
            "requires_python": ">=3.10",
            "requires_dist": ["openvino==2026.4.1"] if project == "openvino-genai" else [],
        },
        "urls": [{
            "filename": filename,
            "packagetype": "bdist_wheel",
            "yanked": False,
            "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
            "size": 1024,
            "digests": {"sha256": digest},
        }],
    }


class OpenVinoPyPiReleaseResolverTests(unittest.IsolatedAsyncioTestCase):
    async def test_resolves_exact_three_wheel_set_without_install_authority(self):
        def handler(request: httpx.Request):
            project = request.url.path.split("/")[-3]
            return httpx.Response(200, json=release(project))
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)
        self.addAsyncCleanup(client.aclose)

        result = await OpenVinoPyPiReleaseResolver(client=client).resolve(
            os_name="darwin", architecture="arm64", python_version="3.11"
        )
        self.assertEqual([wheel.project for wheel in result.wheels], [
            "openvino", "openvino-tokenizers", "openvino-genai"
        ])
        self.assertEqual(result.wheels[0].version, "2026.4.1")
        self.assertEqual(result.wheels[1].version, "2026.4.1.0")
        self.assertEqual(result.wheels[2].version, "2026.4.1.0")
        document = result.to_dict()
        self.assertFalse(document["installable"])
        self.assertFalse(document["dependency_closure_complete"])
        self.assertEqual(document["trust_status"], "pypi_release_metadata_only")

    async def test_rejects_non_macos_arm64_target(self):
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "target_unsupported"):
            await OpenVinoPyPiReleaseResolver().resolve(
                os_name="windows", architecture="x86_64", python_version="3.11"
            )

    async def test_rejects_python_versions_without_pinned_genai_wheel_contract(self):
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "python_version_unsupported"):
            await OpenVinoPyPiReleaseResolver().resolve(
                os_name="darwin", architecture="arm64", python_version="3.10"
            )

    async def test_rejects_missing_or_ambiguous_wheels(self):
        def missing(request: httpx.Request):
            project = request.url.path.split("/")[-3]
            payload = release(project)
            payload["urls"] = []
            return httpx.Response(200, json=payload)
        client = httpx.AsyncClient(transport=httpx.MockTransport(missing))
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "wheel_not_found"):
            await OpenVinoPyPiReleaseResolver(client=client).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )

        def ambiguous(request: httpx.Request):
            project = request.url.path.split("/")[-3]
            payload = release(project)
            payload["urls"].append(dict(payload["urls"][0]))
            return httpx.Response(200, json=payload)
        client2 = httpx.AsyncClient(transport=httpx.MockTransport(ambiguous))
        self.addAsyncCleanup(client2.aclose)
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "wheel_ambiguous"):
            await OpenVinoPyPiReleaseResolver(client=client2).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )

    async def test_rejects_forged_wheel_host_and_invalid_digest(self):
        def handler(request: httpx.Request):
            project = request.url.path.split("/")[-3]
            payload = release(project)
            payload["urls"][0]["url"] = payload["urls"][0]["url"].replace(
                "files.pythonhosted.org", "attacker.example"
            )
            return httpx.Response(200, json=payload)
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "wheel_metadata_invalid"):
            await OpenVinoPyPiReleaseResolver(client=client).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )

        def bad_digest(request: httpx.Request):
            project = request.url.path.split("/")[-3]
            payload = release(project)
            payload["urls"][0]["digests"]["sha256"] = "x" * 64
            return httpx.Response(200, json=payload)
        client2 = httpx.AsyncClient(transport=httpx.MockTransport(bad_digest))
        self.addAsyncCleanup(client2.aclose)
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "wheel_metadata_invalid"):
            await OpenVinoPyPiReleaseResolver(client=client2).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )

    async def test_rejects_redirects_and_oversized_metadata(self):
        client = httpx.AsyncClient(transport=httpx.MockTransport(
            lambda _request: httpx.Response(302, headers={"Location": "https://attacker.example"})
        ), follow_redirects=False)
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "metadata_unavailable"):
            await OpenVinoPyPiReleaseResolver(client=client).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )

        client2 = httpx.AsyncClient(transport=httpx.MockTransport(
            lambda _request: httpx.Response(200, content=b"x" * 1024)
        ))
        self.addAsyncCleanup(client2.aclose)
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "metadata_size_limit"):
            await OpenVinoPyPiReleaseResolver(
                client=client2, max_metadata_bytes=100
            ).resolve(os_name="darwin", architecture="arm64", python_version="3.11")

    async def test_rejects_yanked_release_wheel(self):
        def handler(request: httpx.Request):
            project = request.url.path.split("/")[-3]
            payload = release(project)
            payload["urls"][0]["yanked"] = True
            return httpx.Response(200, json=payload)
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "wheel_not_found"):
            await OpenVinoPyPiReleaseResolver(client=client).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )



    async def test_rejects_wheel_filename_with_unexpected_build_tag(self):
        def handler(request: httpx.Request):
            project = request.url.path.split("/")[-3]
            payload = release(project)
            payload["urls"][0]["filename"] = payload["urls"][0]["filename"].replace(
                "-22982-", "-untrusted-"
            ).replace("-2636-", "-untrusted-")
            return httpx.Response(200, json=payload)
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "wheel_not_found"):
            await OpenVinoPyPiReleaseResolver(client=client).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )

if __name__ == "__main__":
    unittest.main()
