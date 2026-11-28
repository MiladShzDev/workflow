import asyncio
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from agent.inference.mlx_lm_pypi_acquisition import (
    MlxLmPyPiReleaseSet,
    MlxLmPyPiWheel,
)
from agent.inference.mlx_lm_runtime_candidate import MlxLmDirectUpstreamCandidate
from agent.inference.mlx_lm_wheelhouse_acquisition import (
    MlxLmWheelhouseAcquirer,
    MlxLmWheelhouseAcquisitionError,
)
from agent.inference.mlx_lm_wheelhouse_contract import (
    MlxLmWheelhouseContract,
    MlxLmWheelhousePackage,
)


class _AsyncBytesStream(httpx.AsyncByteStream):
    def __init__(self, content: bytes) -> None:
        self._content = content

    async def __aiter__(self):
        yield self._content

    async def aclose(self) -> None:
        return None


class MlxLmWheelhouseAcquisitionTests(unittest.TestCase):
    def _release_set(self, contents, *, digest_overrides=None):
        definitions = (
            (
                "mlx-lm",
                "0.32.2",
                "mlx_lm-0.32.2-py3-none-any.whl",
                ">=3.11",
                ("mlx>=0.32.2; platform_system == 'Darwin'",),
            ),
            (
                "mlx",
                "0.32.5",
                "mlx-0.32.5-cp311-cp311-macosx_14_0_arm64.whl",
                ">=3.10",
                (),
            ),
        )
        packages = tuple(
            MlxLmWheelhousePackage(
                project=project,
                version=version,
                filename=filename,
                url=f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                size_bytes=len(contents[filename]),
                sha256=(digest_overrides or {}).get(
                    filename, hashlib.sha256(contents[filename]).hexdigest()
                ),
                requires_python=requires_python,
                requires_dist=requires_dist,
            )
            for (
                project,
                version,
                filename,
                requires_python,
                requires_dist,
            ) in definitions
        )
        contract = MlxLmWheelhouseContract.validate(
            python_version="3.11",
            packages=packages,
        )
        wheels = tuple(
            MlxLmPyPiWheel(
                project=item.project,
                version=item.version,
                filename=item.filename,
                url=item.url,
                size_bytes=item.size_bytes,
                sha256=item.sha256,
                requires_python=item.requires_python,
                requires_dist=item.requires_dist,
            )
            for item in packages
        )
        return MlxLmPyPiReleaseSet(
            python_version="3.11",
            wheels=wheels,
            wheelhouse_fingerprint=contract.wheelhouse_fingerprint,
        )

    def test_acquires_exact_bytes_and_emits_candidate_bound_verification_marker(self):
        contents = {
            "mlx_lm-0.32.2-py3-none-any.whl": b"mlx-lm-wheel",
            "mlx-0.32.5-cp311-cp311-macosx_14_0_arm64.whl": b"mlx-native-wheel",
        }
        release_set = self._release_set(contents)

        request_count = [0]

        def handler(request):
            request_count[0] += 1
            filename = request.url.path.rsplit("/", 1)[-1]
            data = contents[filename]
            return httpx.Response(
                200,
                stream=_AsyncBytesStream(data),
                headers={
                    "Content-Length": str(len(data)),
                    "Content-Encoding": "identity",
                },
                request=request,
            )

        async def acquire(root):
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                acquirer = MlxLmWheelhouseAcquirer(client=client)
                first = await acquirer.acquire(
                    release_set,
                    destination_root=root,
                    consent=True,
                )
                second = await acquirer.acquire(
                    release_set,
                    destination_root=root,
                    consent=True,
                )
                return first, second

        with tempfile.TemporaryDirectory() as temporary:
            destination_root = Path(temporary) / "wheelhouses"
            first_result, result = asyncio.run(acquire(destination_root))
            candidate = MlxLmDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set,
                wheelhouse_root=destination_root,
                acquisition_result=result,
            )

            self.assertEqual(request_count[0], 2)
            self.assertEqual(first_result["wheelhouse_id"], result["wheelhouse_id"])
            self.assertEqual(result["installation_status"], "not_installed")
            self.assertEqual(result["trust_status"], "pypi_release_metadata_only")
            self.assertFalse(result["publisher_identity_verified"])
            self.assertEqual(
                result["wheelhouse_id"],
                release_set.wheelhouse_fingerprint,
            )
            self.assertEqual(result["package_count"], 2)
            self.assertFalse(candidate.installable)
            self.assertEqual(len(candidate.candidate_fingerprint), 64)

    def test_rejects_downloaded_bytes_with_mismatched_digest_and_cleans_staging(self):
        contents = {
            "mlx_lm-0.32.2-py3-none-any.whl": b"root",
            "mlx-0.32.5-cp311-cp311-macosx_14_0_arm64.whl": b"native",
        }
        filename = "mlx_lm-0.32.2-py3-none-any.whl"
        release_set = self._release_set(
            contents,
            digest_overrides={filename: "a" * 64},
        )

        def handler(request):
            selected = request.url.path.rsplit("/", 1)[-1]
            data = contents[selected]
            return httpx.Response(
                200,
                stream=_AsyncBytesStream(data),
                headers={
                    "Content-Length": str(len(data)),
                    "Content-Encoding": "identity",
                },
                request=request,
            )

        async def acquire(root):
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                return await MlxLmWheelhouseAcquirer(client=client).acquire(
                    release_set,
                    destination_root=root,
                    consent=True,
                )

        with tempfile.TemporaryDirectory() as temporary:
            destination_root = Path(temporary) / "wheelhouses"
            with self.assertRaisesRegex(
                MlxLmWheelhouseAcquisitionError,
                "mlx_lm_wheelhouse_digest_mismatch",
            ):
                asyncio.run(acquire(destination_root))
            self.assertEqual(list(destination_root.iterdir()), [])

    def test_rejects_redirects_without_publishing_partial_wheelhouse(self):
        contents = {
            "mlx_lm-0.32.2-py3-none-any.whl": b"root",
            "mlx-0.32.5-cp311-cp311-macosx_14_0_arm64.whl": b"native",
        }
        release_set = self._release_set(contents)

        def handler(request):
            return httpx.Response(
                302,
                headers={"Location": "https://example.invalid/redirected.whl"},
                request=request,
            )

        async def acquire(root):
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                return await MlxLmWheelhouseAcquirer(client=client).acquire(
                    release_set,
                    destination_root=root,
                    consent=True,
                )

        with tempfile.TemporaryDirectory() as temporary:
            destination_root = Path(temporary) / "wheelhouses"
            with self.assertRaisesRegex(
                MlxLmWheelhouseAcquisitionError,
                "mlx_lm_wheelhouse_download_response_rejected",
            ):
                asyncio.run(acquire(destination_root))
            self.assertEqual(list(destination_root.iterdir()), [])

    def test_acquisition_requires_explicit_consent(self):
        contents = {
            "mlx_lm-0.32.2-py3-none-any.whl": b"root",
            "mlx-0.32.5-cp311-cp311-macosx_14_0_arm64.whl": b"native",
        }
        release_set = self._release_set(contents)

        async def acquire():
            return await MlxLmWheelhouseAcquirer().acquire(
                release_set,
                destination_root=Path("/tmp/unused-mlx-lm-wheelhouse"),
                consent=False,
            )

        with self.assertRaisesRegex(
            MlxLmWheelhouseAcquisitionError,
            "mlx_lm_wheelhouse_explicit_consent_required",
        ):
            asyncio.run(acquire())


    def test_timeout_reports_bounded_progress_and_cleans_staging(self):
        contents = {
            "mlx_lm-0.32.2-py3-none-any.whl": b"root",
            "mlx-0.32.5-cp311-cp311-macosx_14_0_arm64.whl": b"native",
        }
        release_set = self._release_set(contents)

        class _SlowStream(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b"r"
                await asyncio.sleep(0.05)

            async def aclose(self):
                return None

        def handler(request):
            filename = request.url.path.rsplit("/", 1)[-1]
            return httpx.Response(
                200,
                stream=_SlowStream(),
                headers={
                    "Content-Length": str(len(contents[filename])),
                    "Content-Encoding": "identity",
                },
                request=request,
            )

        async def acquire(root):
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                return await MlxLmWheelhouseAcquirer(client=client).acquire(
                    release_set,
                    destination_root=root,
                    consent=True,
                )

        with tempfile.TemporaryDirectory() as temporary:
            destination_root = Path(temporary) / "wheelhouses"
            with (
                patch(
                    "agent.inference.mlx_lm_wheelhouse_acquisition._MAX_ACQUISITION_SECONDS",
                    0.01,
                ),
                self.assertRaises(MlxLmWheelhouseAcquisitionError) as caught,
            ):
                asyncio.run(acquire(destination_root))

            self.assertEqual(
                str(caught.exception),
                "mlx_lm_wheelhouse_acquisition_timeout",
            )
            self.assertEqual(caught.exception.diagnostics["package_count"], 2)
            self.assertEqual(caught.exception.diagnostics["completed_packages"], 0)
            self.assertEqual(
                caught.exception.diagnostics["current_project"], "mlx-lm"
            )
            self.assertGreaterEqual(
                caught.exception.diagnostics["current_received_bytes"], 0
            )
            self.assertEqual(list(destination_root.iterdir()), [])
    def test_timeout_reports_bounded_progress_and_cleans_staging(self):
        contents = {
            "mlx_lm-0.32.2-py3-none-any.whl": b"root",
            "mlx-0.32.5-cp311-cp311-macosx_14_0_arm64.whl": b"native",
        }
        release_set = self._release_set(contents)

        class _SlowStream(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b"r"
                await asyncio.sleep(0.05)

            async def aclose(self):
                return None

        def handler(request):
            filename = request.url.path.rsplit("/", 1)[-1]
            return httpx.Response(
                200,
                stream=_SlowStream(),
                headers={
                    "Content-Length": str(len(contents[filename])),
                    "Content-Encoding": "identity",
                },
                request=request,
            )

        async def acquire(root):
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                return await MlxLmWheelhouseAcquirer(client=client).acquire(
                    release_set,
                    destination_root=root,
                    consent=True,
                )

        with tempfile.TemporaryDirectory() as temporary:
            destination_root = Path(temporary) / "wheelhouses"
            with (
                patch(
                    "agent.inference.mlx_lm_wheelhouse_acquisition._MAX_ACQUISITION_SECONDS",
                    0.01,
                ),
                self.assertRaises(MlxLmWheelhouseAcquisitionError) as caught,
            ):
                asyncio.run(acquire(destination_root))

            self.assertEqual(
                str(caught.exception),
                "mlx_lm_wheelhouse_acquisition_timeout",
            )
            self.assertEqual(caught.exception.diagnostics["package_count"], 2)
            self.assertEqual(caught.exception.diagnostics["completed_packages"], 0)
            self.assertEqual(
                caught.exception.diagnostics["current_project"], "mlx-lm"
            )
            self.assertGreaterEqual(
                caught.exception.diagnostics["current_received_bytes"], 0
            )
            self.assertEqual(list(destination_root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
