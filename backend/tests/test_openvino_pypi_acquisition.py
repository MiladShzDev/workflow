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
        self.assertTrue(document["dependency_closure_complete"])
        self.assertEqual(len(document["wheelhouse_fingerprint"]), 64)
        self.assertEqual(document["trust_status"], "pypi_release_metadata_only")

    async def test_skips_optional_extra_requirements_for_base_install(self):
        def handler(request: httpx.Request):
            project = request.url.path.split("/")[-3]
            payload = release(project)
            if project == "openvino-genai":
                payload["info"]["requires_dist"] = [
                    "openvino==2026.4.1",
                    "pytest>=6.0; extra == 'testing'",
                ]
            elif project == "openvino-tokenizers":
                payload["info"]["requires_dist"] = [
                    "openvino~=2026.4.1.dev",
                    "transformers[sentencepiece]>=4.36.0; extra == 'transformers'",
                    "tiktoken>=0.3.0; extra == 'transformers'",
                ]
            return httpx.Response(200, json=payload)

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler), follow_redirects=False
        )
        self.addAsyncCleanup(client.aclose)

        result = await OpenVinoPyPiReleaseResolver(client=client).resolve(
            os_name="darwin", architecture="arm64", python_version="3.11"
        )

        projects = {wheel.project for wheel in result.wheels}
        self.assertEqual(projects, {
            "openvino", "openvino-genai", "openvino-tokenizers"
        })
        self.assertNotIn("pytest", projects)
        self.assertNotIn("transformers", projects)
        self.assertNotIn("tiktoken", projects)

    async def test_resolves_transitive_dependencies_and_applies_target_markers(self):
        def wheel_payload(project: str, version: str, requirements: list[str]) -> dict:
            filename = f"{project.replace('-', '_')}-{version}-py3-none-any.whl"
            return {
                "info": {
                    "name": project,
                    "version": version,
                    "requires_python": ">=3.11",
                    "requires_dist": requirements,
                },
                "urls": [{
                    "filename": filename,
                    "packagetype": "bdist_wheel",
                    "yanked": False,
                    "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                    "size": 2048,
                    "digests": {"sha256": hashlib.sha256(filename.encode()).hexdigest()},
                }],
            }

        def handler(request: httpx.Request):
            parts = request.url.path.strip("/").split("/")
            if len(parts) == 3 and parts[0] == "pypi":
                project = parts[1]
                if project in {"example-dep", "transitive-dep"}:
                    return httpx.Response(200, json={
                        "info": {"name": project, "version": "2.0"},
                        "releases": {"1.0": [], "2.0": [], "3.0rc1": []},
                    })
            if len(parts) == 4 and parts[0] == "pypi":
                project, version = parts[1], parts[2]
                if project == "example-dep" and version == "2.0":
                    return httpx.Response(200, json=wheel_payload(
                        project, version,
                        [
                            "transitive-dep>=1.0; sys_platform == 'darwin'",
                            "missing-on-windows>=1; sys_platform == 'win32'",
                        ],
                    ))
                if project == "transitive-dep" and version == "2.0":
                    return httpx.Response(200, json=wheel_payload(project, version, []))
            project = parts[1]
            payload = release(project)
            if project == "openvino":
                payload["info"]["requires_dist"] = ["example-dep"]
            return httpx.Response(200, json=payload)

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler), follow_redirects=False
        )
        self.addAsyncCleanup(client.aclose)
        result = await OpenVinoPyPiReleaseResolver(client=client).resolve(
            os_name="darwin", architecture="arm64", python_version="3.11"
        )
        versions = {wheel.project: wheel.version for wheel in result.wheels}
        self.assertEqual(versions["example-dep"], "2.0")
        self.assertEqual(versions["transitive-dep"], "2.0")
        self.assertNotIn("missing-on-windows", versions)
        self.assertTrue(result.to_dict()["dependency_closure_complete"])
        self.assertFalse(result.to_dict()["installable"])

    async def test_rejects_unsatisfied_dependency_constraints(self):
        def handler(request: httpx.Request):
            parts = request.url.path.strip("/").split("/")
            project = parts[1]
            if len(parts) == 4:
                payload = release(project)
            else:
                payload = {}
            if project == "openvino":
                payload["info"]["requires_dist"] = ["example-dep<2"]
            elif project == "openvino-genai":
                payload["info"]["requires_dist"] = [
                    "openvino==2026.4.1",
                    "example-dep>=2",
                ]
            if len(parts) == 3 and project == "example-dep":
                return httpx.Response(200, json={
                    "info": {"name": "example-dep", "version": "2.0"},
                    "releases": {"1.0": [], "2.0": []},
                })
            return httpx.Response(200, json=payload)

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler), follow_redirects=False
        )
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(
            OpenVinoPyPiResolutionError, "dependency_candidate_unavailable"
        ):
            await OpenVinoPyPiReleaseResolver(client=client).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )

    async def test_rejects_dependency_wheel_with_incompatible_file_python_tag(self):
        def handler(request: httpx.Request):
            parts = request.url.path.strip("/").split("/")
            project = parts[1]
            if len(parts) == 3 and project == "example-dep":
                return httpx.Response(200, json={
                    "info": {"name": project, "version": "2.0"},
                    "releases": {"2.0": []},
                })
            if len(parts) == 4 and project == "example-dep":
                filename = "example_dep-2.0-py3-none-any.whl"
                return httpx.Response(200, json={
                    "info": {
                        "name": project,
                        "version": "2.0",
                        "requires_python": ">=3.11",
                        "requires_dist": [],
                    },
                    "urls": [{
                        "filename": filename,
                        "packagetype": "bdist_wheel",
                        "yanked": False,
                        "requires_python": ">=3.12",
                        "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                        "size": 1024,
                        "digests": {"sha256": hashlib.sha256(filename.encode()).hexdigest()},
                    }],
                })
            payload = release(project)
            if project == "openvino":
                payload["info"]["requires_dist"] = ["example-dep>=2"]
            return httpx.Response(200, json=payload)

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler), follow_redirects=False
        )
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(
            OpenVinoPyPiResolutionError, "dependency_candidate_unavailable"
        ):
            await OpenVinoPyPiReleaseResolver(client=client).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )

    async def test_accepts_dependency_with_optional_python_and_requires_dist_metadata(self):
        def handler(request: httpx.Request):
            parts = request.url.path.strip("/").split("/")
            if len(parts) == 3 and parts[1] == "openvino-telemetry":
                return httpx.Response(200, json={
                    "info": {"name": "openvino-telemetry", "version": "2026.5.0"},
                    "releases": {"2026.5.0": []},
                })
            if len(parts) == 4 and parts[1] == "openvino-telemetry":
                filename = "openvino_telemetry-2026.5.0-py3-none-any.whl"
                return httpx.Response(200, json={
                    "info": {
                        "name": "openvino-telemetry",
                        "version": "2026.5.0",
                        "requires_python": None,
                        "requires_dist": None,
                    },
                    "urls": [
                        {
                            "filename": filename,
                            "packagetype": "bdist_wheel",
                            "yanked": False,
                            "requires_python": None,
                            "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                            "size": 1024,
                            "digests": {
                                "sha256": hashlib.sha256(filename.encode()).hexdigest()
                            },
                        },
                        {
                            "filename": "openvino_telemetry-2026.5.0.tar.gz",
                            "packagetype": "sdist",
                        },
                    ],
                })
            project = parts[1]
            payload = release(project, "3.14")
            if project == "openvino":
                payload["info"]["requires_dist"] = ["openvino-telemetry>=2026.5.0"]
            return httpx.Response(200, json=payload)

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler), follow_redirects=False
        )
        self.addAsyncCleanup(client.aclose)

        result = await OpenVinoPyPiReleaseResolver(client=client).resolve(
            os_name="darwin", architecture="arm64", python_version="3.14"
        )

        telemetry = next(
            wheel for wheel in result.wheels
            if wheel.project == "openvino-telemetry"
        )
        self.assertEqual(telemetry.version, "2026.5.0")
        self.assertIsNone(telemetry.requires_python)
        self.assertEqual(telemetry.requires_dist, ())
        package = next(
            item for item in result.to_dict()["packages"]
            if item["project"] == "openvino-telemetry"
        )
        self.assertIsNone(package["requires_python"])
        self.assertEqual(package["requires_dist"], [])

    async def test_rejects_missing_dependency_metadata(self):
        def handler(request: httpx.Request):
            project = request.url.path.split("/")[-3]
            payload = release(project)
            if project == "openvino":
                payload["info"].pop("requires_dist")
            return httpx.Response(200, json=payload)

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler), follow_redirects=False
        )
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(
            OpenVinoPyPiResolutionError, "release_identity_invalid"
        ):
            await OpenVinoPyPiReleaseResolver(client=client).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )

    async def test_rejects_non_macos_arm64_target(self):
        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "target_unsupported"):
            await OpenVinoPyPiReleaseResolver().resolve(
                os_name="windows", architecture="x86_64", python_version="3.11"
            )

    async def test_rejects_non_cpython_implementation(self):
        with self.assertRaisesRegex(
            OpenVinoPyPiResolutionError, "python_implementation_unsupported"
        ):
            await OpenVinoPyPiReleaseResolver().resolve(
                os_name="darwin",
                architecture="arm64",
                python_version="3.11",
                python_implementation="pypy",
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

    async def test_accepts_dependency_index_above_previous_two_mib_limit(self):
        def handler(request: httpx.Request):
            parts = request.url.path.strip("/").split("/")
            if parts[1] == "numpy" and len(parts) == 3:
                return httpx.Response(200, json={
                    "info": {"name": "numpy", "version": "1.0"},
                    "releases": {"1.0": []},
                    "padding": "x" * (2 * 1024 * 1024),
                })
            if parts[1] == "numpy" and len(parts) == 4:
                filename = "numpy-1.0-py3-none-any.whl"
                return httpx.Response(200, json={
                    "info": {
                        "name": "numpy",
                        "version": "1.0",
                        "requires_python": ">=3.11",
                        "requires_dist": [],
                    },
                    "urls": [{
                        "filename": filename,
                        "packagetype": "bdist_wheel",
                        "yanked": False,
                        "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                        "size": 1024,
                        "digests": {
                            "sha256": hashlib.sha256(filename.encode()).hexdigest()
                        },
                    }],
                })
            project = parts[-3]
            payload = release(project)
            if project == "openvino":
                payload["info"]["requires_dist"] = ["numpy>=1.0"]
            return httpx.Response(200, json=payload)

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler), follow_redirects=False
        )
        self.addAsyncCleanup(client.aclose)

        result = await OpenVinoPyPiReleaseResolver(client=client).resolve(
            os_name="darwin", architecture="arm64", python_version="3.11"
        )

        self.assertIn("numpy", {wheel.project for wheel in result.wheels})

    async def test_rejects_metadata_response_above_eight_mib_default_limit(self):
        client = httpx.AsyncClient(transport=httpx.MockTransport(
            lambda _request: httpx.Response(
                200, content=b"x" * (8 * 1024 * 1024 + 1)
            )
        ))
        self.addAsyncCleanup(client.aclose)

        with self.assertRaisesRegex(OpenVinoPyPiResolutionError, "metadata_size_limit"):
            await OpenVinoPyPiReleaseResolver(client=client).resolve(
                os_name="darwin", architecture="arm64", python_version="3.11"
            )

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
