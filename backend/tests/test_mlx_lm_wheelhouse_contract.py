import asyncio
import json
import unittest

import httpx

from agent.inference.mlx_lm_pypi_acquisition import (
    MlxLmPyPiReleaseResolver,
    MlxLmPyPiResolutionError,
)
from agent.inference.mlx_lm_wheelhouse_contract import (
    MlxLmWheelhouseContract,
    MlxLmWheelhouseContractError,
    MlxLmWheelhousePackage,
)


def package(
    project: str,
    version: str,
    filename: str,
    *,
    requires_dist: tuple[str, ...] = (),
    requires_python: str = ">=3.10",
) -> MlxLmWheelhousePackage:
    return MlxLmWheelhousePackage(
        project=project,
        version=version,
        filename=filename,
        url=f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
        size_bytes=1024,
        sha256="a" * 64,
        requires_python=requires_python,
        requires_dist=requires_dist,
    )


class MlxLmWheelhouseContractTests(unittest.TestCase):
    def test_accepts_complete_cpython_314_metal_dependency_closure(self):
        packages = (
            package(
                "mlx-lm",
                "0.32.2",
                "mlx_lm-0.32.2-py3-none-any.whl",
                requires_dist=("mlx>=0.32.2; platform_system == 'Darwin'",),
                requires_python=">=3.11",
            ),
            package(
                "mlx",
                "0.32.5",
                "mlx-0.32.5-cp314-cp314-macosx_14_0_arm64.whl",
            ),
        )

        contract = MlxLmWheelhouseContract.validate(
            python_version="3.14",
            packages=packages,
        )

        self.assertTrue(contract.dependency_closure_complete)
        self.assertEqual(
            contract.to_dict()["target"],
            {"os": "darwin", "architecture": "arm64", "backend": "metal"},
        )
        self.assertEqual(
            {item.project for item in contract.packages},
            {"mlx-lm", "mlx"},
        )

    def test_resolves_pinned_root_and_cpython_314_mlx_dependency_from_pypi_simple_index(self):
        root_filename = "mlx_lm-0.32.2-py3-none-any.whl"
        mlx_filename = "mlx-0.32.5-cp314-cp314-macosx_14_0_arm64.whl"

        def wheel_file(filename, digest, requires_python=">=3.10"):
            return {
                "filename": filename,
                "packagetype": "bdist_wheel",
                "yanked": False,
                "requires_python": requires_python,
                "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                "size": 1024,
                "digests": {"sha256": digest},
            }

        root_payload = {
            "info": {
                "name": "mlx-lm",
                "version": "0.32.2",
                "requires_python": ">=3.11",
                "requires_dist": [
                    "mlx>=0.32.2; platform_system == 'Darwin'",
                ],
            },
            "urls": [wheel_file(root_filename, "a" * 64, ">=3.11")],
        }
        mlx_index = {
            "name": "mlx",
            "files": [
                {"filename": "mlx-legacy-invalid-version.whl", "yanked": False},
                {"filename": mlx_filename, "yanked": False},
            ],
        }
        mlx_payload = {
            "info": {
                "name": "mlx",
                "version": "0.32.5",
                "requires_python": ">=3.10",
                "requires_dist": [],
            },
            "urls": [wheel_file(mlx_filename, "b" * 64)],
        }

        def handler(request):
            if request.url.path == "/pypi/mlx-lm/0.32.2/json":
                return httpx.Response(200, json=root_payload, request=request)
            if request.url.path == "/simple/mlx/":
                return httpx.Response(200, json=mlx_index, request=request)
            if request.url.path == "/pypi/mlx/0.32.5/json":
                return httpx.Response(200, json=mlx_payload, request=request)
            return httpx.Response(404, request=request)

        async def resolve():
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                return await MlxLmPyPiReleaseResolver(client=client).resolve(
                    os_name="darwin",
                    architecture="arm64",
                    python_version="3.14",
                    python_implementation="cpython",
                )

        release_set = asyncio.run(resolve())
        self.assertEqual(
            {wheel.project for wheel in release_set.wheels},
            {"mlx-lm", "mlx"},
        )
        self.assertEqual(release_set.python_version, "3.14")
        self.assertEqual(len(release_set.wheelhouse_fingerprint), 64)

    def test_reports_root_release_metadata_size_limit(self):
        async def resolve():
            def handler(request):
                return httpx.Response(200, content=b"x" * 256, request=request)

            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                resolver = MlxLmPyPiReleaseResolver(
                    client=client, max_metadata_bytes=128
                )
                await resolver._resolve_wheel(
                    client,
                    project="mlx-lm",
                    version="0.32.2",
                    python_version="3.14",
                )

        with self.assertRaisesRegex(
            MlxLmPyPiResolutionError,
            "mlx_lm_pypi_root_release_metadata_size_limit",
        ):
            asyncio.run(resolve())

    def test_reports_dependency_simple_index_metadata_size_limit(self):
        async def resolve():
            def handler(request):
                return httpx.Response(200, content=b"x" * 256, request=request)

            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                resolver = MlxLmPyPiReleaseResolver(
                    client=client,
                    max_metadata_bytes=128,
                    max_simple_index_metadata_bytes=128,
                )
                await resolver._resolve_dependency(
                    client,
                    project="mlx",
                    constraints=(),
                    python_version="3.14",
                    request_count=[0],
                )

        with self.assertRaises(MlxLmPyPiResolutionError) as raised:
            asyncio.run(resolve())

        self.assertEqual(
            str(raised.exception),
            "mlx_lm_pypi_simple_index_metadata_size_limit",
        )
        self.assertEqual(raised.exception.project, "mlx")
        self.assertEqual(raised.exception.observed_bytes, 256)
        self.assertEqual(raised.exception.limit_bytes, 128)

    def test_resolves_simple_index_metadata_above_default_metadata_limit(self):
        filename = "pydantic_core-1.0-py3-none-any.whl"
        index_payload = {
            "name": "pydantic-core",
            "files": [{"filename": filename, "yanked": False}],
        }
        index_body = json.dumps(index_payload, separators=(",", ":")).encode()
        index_body += b" " * (8_447_184 - len(index_body))
        self.assertEqual(len(index_body), 8_447_184)
        release_payload = {
            "info": {
                "name": "pydantic-core",
                "version": "1.0",
                "requires_python": ">=3.10",
                "requires_dist": [],
            },
            "urls": [
                {
                    "filename": filename,
                    "packagetype": "bdist_wheel",
                    "yanked": False,
                    "requires_python": ">=3.10",
                    "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                    "size": 1024,
                    "digests": {"sha256": "a" * 64},
                }
            ],
        }

        def handler(request):
            if request.url.path == "/simple/pydantic-core/":
                return httpx.Response(200, content=index_body, request=request)
            if request.url.path == "/pypi/pydantic-core/1.0/json":
                return httpx.Response(200, json=release_payload, request=request)
            return httpx.Response(404, request=request)

        async def resolve():
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                resolver = MlxLmPyPiReleaseResolver(client=client)
                return await resolver._resolve_dependency(
                    client,
                    project="pydantic-core",
                    constraints=(),
                    python_version="3.14",
                    request_count=[0],
                )

        wheel = asyncio.run(resolve())
        self.assertEqual(wheel.project, "pydantic-core")
        self.assertEqual(wheel.version, "1.0")

    def test_rejects_simple_index_metadata_above_dedicated_limit(self):
        index_body = b"x" * (16 * 1024 * 1024 + 1)

        async def resolve():
            def handler(request):
                return httpx.Response(200, content=index_body, request=request)

            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                resolver = MlxLmPyPiReleaseResolver(client=client)
                await resolver._resolve_dependency(
                    client,
                    project="pydantic-core",
                    constraints=(),
                    python_version="3.14",
                    request_count=[0],
                )

        with self.assertRaises(MlxLmPyPiResolutionError) as raised:
            asyncio.run(resolve())

        self.assertEqual(
            str(raised.exception),
            "mlx_lm_pypi_simple_index_metadata_size_limit",
        )
        self.assertEqual(raised.exception.project, "pydantic-core")
        self.assertEqual(raised.exception.observed_bytes, 16 * 1024 * 1024 + 1)
        self.assertEqual(raised.exception.limit_bytes, 16 * 1024 * 1024)

    def test_reports_dependency_release_metadata_size_limit(self):
        index_payload = {
            "name": "sample",
            "files": [
                {"filename": "sample-1.0-py3-none-any.whl", "yanked": False},
            ],
        }

        async def resolve():
            def handler(request):
                if request.url.path == "/simple/sample/":
                    return httpx.Response(200, json=index_payload, request=request)
                if request.url.path == "/pypi/sample/1.0/json":
                    return httpx.Response(200, content=b"x" * 256, request=request)
                return httpx.Response(404, request=request)

            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                resolver = MlxLmPyPiReleaseResolver(
                    client=client, max_metadata_bytes=128
                )
                await resolver._resolve_dependency(
                    client,
                    project="sample",
                    constraints=(),
                    python_version="3.14",
                    request_count=[0],
                )

        with self.assertRaisesRegex(
            MlxLmPyPiResolutionError,
            "mlx_lm_pypi_dependency_release_metadata_size_limit",
        ):
            asyncio.run(resolve())

    def test_rejects_missing_active_dependency(self):
        packages = (
            package(
                "mlx-lm",
                "0.32.2",
                "mlx_lm-0.32.2-py3-none-any.whl",
                requires_dist=("mlx>=0.32.2; platform_system == 'Darwin'",),
            ),
        )

        with self.assertRaisesRegex(
            MlxLmWheelhouseContractError,
            "wheelhouse_dependency_missing",
        ):
            MlxLmWheelhouseContract.validate(
                python_version="3.14",
                packages=packages,
            )

    def test_rejects_incompatible_native_wheel_tag(self):
        packages = (
            package(
                "mlx-lm",
                "0.32.2",
                "mlx_lm-0.32.2-py3-none-any.whl",
                requires_dist=("mlx>=0.32.2; platform_system == 'Darwin'",),
            ),
            package(
                "mlx",
                "0.32.5",
                "mlx-0.32.5-cp313-cp313-macosx_14_0_arm64.whl",
            ),
        )

        with self.assertRaisesRegex(
            MlxLmWheelhouseContractError,
            "wheelhouse_wheel_tag_incompatible",
        ):
            MlxLmWheelhouseContract.validate(
                python_version="3.14",
                packages=packages,
            )

    def test_rejects_wrong_pinned_root_version(self):
        packages = (
            package(
                "mlx-lm",
                "0.32.1",
                "mlx_lm-0.32.1-py3-none-any.whl",
            ),
        )

        with self.assertRaisesRegex(
            MlxLmWheelhouseContractError,
            "wheelhouse_root_package_missing_or_mismatched",
        ):
            MlxLmWheelhouseContract.validate(
                python_version="3.14",
                packages=packages,
            )


if __name__ == "__main__":
    unittest.main()
