from __future__ import annotations

import asyncio
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from agent.inference.openvino_pypi_acquisition import (
    OpenVinoPyPiReleaseSet,
    OpenVinoPyPiWheel,
)
from agent.inference.openvino_wheelhouse_acquisition import (
    _MAX_ACQUISITION_SECONDS,
    OpenVinoWheelhouseAcquirer,
    OpenVinoWheelhouseAcquisitionError,
)
from agent.inference.openvino_wheelhouse_contract import (
    OpenVinoWheelhouseContract,
    OpenVinoWheelhousePackage,
)


class _AsyncBytes(httpx.AsyncByteStream):
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    async def __aiter__(self):
        yield self._payload

    async def aclose(self) -> None:
        return None


def make_release_set():
    specifications = (
        (
            "openvino",
            "2026.4.1",
            "openvino-2026.4.1-22982-cp311-cp311-macosx_11_0_arm64.whl",
            (),
        ),
        (
            "openvino-tokenizers",
            "2026.4.1.0",
            "openvino_tokenizers-2026.4.1.0-py3-none-macosx_11_0_arm64.whl",
            (),
        ),
        (
            "openvino-genai",
            "2026.4.1.0",
            "openvino_genai-2026.4.1.0-2636-cp311-cp311-macosx_11_0_arm64.whl",
            ("openvino==2026.4.1",),
        ),
    )
    wheels = []
    contents = {}
    for project, version, filename, requirements in specifications:
        payload = f"verified wheel bytes:{filename}".encode()
        contents[filename] = payload
        wheels.append(OpenVinoPyPiWheel(
            project=project,
            version=version,
            filename=filename,
            url=f"https://files.pythonhosted.org/packages/test/{filename}",
            size_bytes=len(payload),
            sha256=hashlib.sha256(payload).hexdigest(),
            requires_python=">=3.11",
            requires_dist=requirements,
        ))
    packages = tuple(OpenVinoWheelhousePackage.from_mapping({
        "project": wheel.project,
        "version": wheel.version,
        "filename": wheel.filename,
        "url": wheel.url,
        "size_bytes": wheel.size_bytes,
        "sha256": wheel.sha256,
        "requires_python": wheel.requires_python,
        "requires_dist": list(wheel.requires_dist),
    }) for wheel in wheels)
    contract = OpenVinoWheelhouseContract.validate(
        python_version="3.11", packages=packages
    )
    return OpenVinoPyPiReleaseSet(
        python_version="3.11",
        wheels=tuple(wheels),
        wheelhouse_fingerprint=contract.wheelhouse_fingerprint,
    ), contents


class OpenVinoWheelhouseAcquirerTests(unittest.IsolatedAsyncioTestCase):
    async def _acquire(self, release_set, contents, root, *, override=None):
        def handler(request):
            filename = request.url.path.rsplit("/", 1)[-1]
            if override is not None:
                return override(request, filename, contents[filename])
            return httpx.Response(200, stream=_AsyncBytes(contents[filename]))

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            follow_redirects=False,
            trust_env=False,
        )
        self.addAsyncCleanup(client.aclose)
        return await OpenVinoWheelhouseAcquirer(client=client).acquire(
            release_set, destination_root=root, consent=True
        )

    async def test_downloads_and_verifies_exact_wheel_bytes_without_install_authority(self):
        release_set, contents = make_release_set()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "wheelhouses"
            result = await self._acquire(release_set, contents, root)
            self.assertEqual(result["wheelhouse_id"], release_set.wheelhouse_fingerprint)
            self.assertEqual(result["package_count"], 3)
            self.assertTrue(all(item["digest_match"] for item in result["packages"]))
            self.assertEqual(result["byte_verification_status"], "verified_against_pypi_release_metadata")
            self.assertEqual(result["trust_status"], "pypi_release_metadata_only")
            self.assertFalse(result["publisher_identity_verified"])
            self.assertFalse(result["signed_candidate_bound"])
            self.assertFalse(result["installable"])
            self.assertEqual(result["installation_status"], "not_installed")
            marker = json.loads(
                (root / release_set.wheelhouse_fingerprint / "verification.json").read_text()
            )
            self.assertFalse(marker["publisher_identity_verified"])
            self.assertFalse(marker["signed_candidate_bound"])

    async def test_rejects_downloaded_bytes_with_digest_mismatch_and_cleans_staging(self):
        release_set, contents = make_release_set()

        def tampered(_request, _filename, payload):
            return httpx.Response(200, stream=_AsyncBytes(b"X" * len(payload)))

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "wheelhouses"
            with self.assertRaisesRegex(
                OpenVinoWheelhouseAcquisitionError, "digest_mismatch"
            ):
                await self._acquire(
                    release_set, contents, root, override=tampered
                )
            self.assertFalse((root / release_set.wheelhouse_fingerprint).exists())
            self.assertEqual(list(root.iterdir()), [])

    async def test_rejects_redirects(self):
        release_set, contents = make_release_set()

        def redirect(_request, _filename, _payload):
            return httpx.Response(
                302, headers={"Location": "https://attacker.example/wheel.whl"}
            )

        with (
            tempfile.TemporaryDirectory() as temporary,
            self.assertRaisesRegex(
                OpenVinoWheelhouseAcquisitionError, "download_response_rejected"
            ),
        ):
            await self._acquire(
                release_set, contents, Path(temporary) / "wheelhouses",
                override=redirect,
            )

    async def test_rejects_truncated_download(self):
        release_set, contents = make_release_set()

        def truncated(_request, _filename, payload):
            return httpx.Response(200, stream=_AsyncBytes(payload[:-1]))

        with (
            tempfile.TemporaryDirectory() as temporary,
            self.assertRaisesRegex(
                OpenVinoWheelhouseAcquisitionError, "download_size_mismatch"
            ),
        ):
            await self._acquire(
                release_set, contents, Path(temporary) / "wheelhouses",
                override=truncated,
            )

    async def test_requires_explicit_consent_before_creating_storage(self):
        release_set, _contents = make_release_set()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "wheelhouses"
            with self.assertRaisesRegex(
                OpenVinoWheelhouseAcquisitionError, "explicit_consent_required"
            ):
                await OpenVinoWheelhouseAcquirer().acquire(
                    release_set, destination_root=root, consent=False
                )
            self.assertFalse(root.exists())


    async def test_acquisition_deadline_is_bounded_to_five_minutes(self):
        self.assertEqual(_MAX_ACQUISITION_SECONDS, 300)
        with self.assertRaises(ValueError):
            OpenVinoWheelhouseAcquirer(timeout_seconds=121)

    async def test_total_acquisition_timeout_fails_closed_and_cleans_staging(self):
        release_set, contents = make_release_set()

        class SlowBytes(httpx.AsyncByteStream):
            async def __aiter__(self):
                await asyncio.sleep(0.05)
                yield b"late"

            async def aclose(self):
                return None

        def slow_response(_request, _filename, _payload):
            return httpx.Response(200, stream=SlowBytes())

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "wheelhouses"
            with (
                patch(
                    "agent.inference.openvino_wheelhouse_acquisition._MAX_ACQUISITION_SECONDS",
                    0.001,
                ),
                self.assertRaisesRegex(
                    OpenVinoWheelhouseAcquisitionError,
                    "acquisition_timeout",
                ),
            ):
                await self._acquire(
                    release_set, contents, root, override=slow_response
                )
            self.assertFalse((root / release_set.wheelhouse_fingerprint).exists())
            self.assertEqual(list(root.iterdir()), [])



if __name__ == "__main__":
    unittest.main()
