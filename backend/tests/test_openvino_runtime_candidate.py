from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import httpx

from agent.inference.openvino_runtime_candidate import (
    OpenVinoDirectUpstreamCandidate,
    OpenVinoRuntimeCandidateError,
)
from agent.inference.openvino_wheelhouse_acquisition import OpenVinoWheelhouseAcquirer
from tests.test_openvino_wheelhouse_acquisition import (
    _AsyncBytes,
    make_release_set,
)


class OpenVinoDirectUpstreamCandidateTests(unittest.IsolatedAsyncioTestCase):
    async def _acquire(self, release_set, contents, root):
        def handler(request):
            filename = request.url.path.rsplit("/", 1)[-1]
            return httpx.Response(200, stream=_AsyncBytes(contents[filename]))

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            follow_redirects=False,
            trust_env=False,
        )
        self.addAsyncCleanup(client.aclose)
        result = await OpenVinoWheelhouseAcquirer(client=client).acquire(
            release_set, destination_root=root, consent=True
        )
        return result

    async def test_candidate_binds_exact_verified_wheelhouse_and_remains_non_installable(self):
        release_set, contents = make_release_set()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "wheelhouses"
            acquired = await self._acquire(release_set, contents, root)
            candidate = OpenVinoDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set, wheelhouse_root=root, acquisition_result=acquired
            )
            document = candidate.to_dict()
            self.assertEqual(document["runtime_id"], "openvino")
            self.assertEqual(document["wheelhouse_id"], release_set.wheelhouse_fingerprint)
            self.assertEqual(len(document["packages"]), len(release_set.wheels))
            self.assertRegex(document["candidate_fingerprint"], r"^[0-9a-f]{64}$")
            self.assertEqual(document["trust_status"], "pypi_release_metadata_only")
            self.assertFalse(document["publisher_identity_verified"])
            self.assertFalse(document["signed_candidate_bound"])
            self.assertFalse(candidate.installable)
            self.assertEqual(document["installation_status"], "not_installed")

    async def test_candidate_fingerprint_is_deterministic(self):
        release_set, contents = make_release_set()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "wheelhouses"
            acquired = await self._acquire(release_set, contents, root)
            first = OpenVinoDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set, wheelhouse_root=root, acquisition_result=acquired
            )
            second = OpenVinoDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set, wheelhouse_root=root, acquisition_result=dict(acquired)
            )
            self.assertEqual(first.candidate_fingerprint, second.candidate_fingerprint)

    async def test_rejects_tampered_wheel_bytes_after_acquisition(self):
        release_set, contents = make_release_set()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "wheelhouses"
            acquired = await self._acquire(release_set, contents, root)
            wheel = release_set.wheels[0]
            (root / release_set.wheelhouse_fingerprint / wheel.filename).write_bytes(b"tampered")
            with self.assertRaisesRegex(OpenVinoRuntimeCandidateError, "size_mismatch|digest_mismatch"):
                OpenVinoDirectUpstreamCandidate.from_acquired_wheelhouse(
                    release_set, wheelhouse_root=root, acquisition_result=acquired
                )

    async def test_rejects_forged_acquisition_status_and_extra_files(self):
        release_set, contents = make_release_set()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "wheelhouses"
            acquired = await self._acquire(release_set, contents, root)
            forged = dict(acquired, installable=True)
            with self.assertRaisesRegex(OpenVinoRuntimeCandidateError, "acquisition_mismatch"):
                OpenVinoDirectUpstreamCandidate.from_acquired_wheelhouse(
                    release_set, wheelhouse_root=root, acquisition_result=forged
                )
            (root / release_set.wheelhouse_fingerprint / "unexpected.txt").write_text("x")
            with self.assertRaisesRegex(OpenVinoRuntimeCandidateError, "contents_mismatch"):
                OpenVinoDirectUpstreamCandidate.from_acquired_wheelhouse(
                    release_set, wheelhouse_root=root, acquisition_result=acquired
                )


if __name__ == "__main__":
    unittest.main()
