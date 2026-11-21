import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from agent.inference.runtime_manifest_contract import (
    RuntimeArchiveContract,
    RuntimeContractPackage,
    RuntimeEntrypoint,
    RuntimeResourceRequirements,
)
from agent.inference.runtime_v2_downloader import (
    RuntimeV2DownloadError,
    RuntimeV2ResumableDownloader,
)


class _Response:
    def __init__(self, body, status, headers, url="https://downloads.example.test/runtime.zip"):
        self._body = body
        self.status = status
        self.headers = headers
        self._url = url

    def read(self, size=-1):
        if size < 0:
            result, self._body = self._body, b""
            return result
        result, self._body = self._body[:size], self._body[size:]
        return result

    def geturl(self):
        return self._url

    def close(self):
        pass


class _Opener:
    def __init__(self, response):
        self.response = response
        self.request = None

    def open(self, request, timeout):
        self.request = request
        return self.response


class RuntimeV2ResumableDownloaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.payload = b"runtime-artifact-payload"
        self.package = RuntimeContractPackage(
            runtime_id="llama.cpp-cli",
            version="1.2.3",
            release_id="release-1",
            os_name="darwin",
            architecture="arm64",
            backend="cpu",
            abi="macos-arm64",
            minimum_app_version="1.0.0",
            artifact_url="https://downloads.example.test/runtime.zip",
            archive=RuntimeArchiveContract(
                format="zip",
                size_bytes=len(self.payload),
                unpacked_size_bytes=1024,
                sha256=hashlib.sha256(self.payload).hexdigest(),
                max_entries=10,
                allow_symlinks=False,
            ),
            entrypoint=RuntimeEntrypoint("bin/runtime", "native_executable"),
            resources=RuntimeResourceRequirements(1, len(self.payload), 1024, 0),
            dependencies=(),
            required_capabilities=(),
        )

    def _downloader(self, response):
        opener = _Opener(response)
        return RuntimeV2ResumableDownloader(
            allowed_hosts={"downloads.example.test"},
            chunk_size=4,
            opener_factory=lambda *_handlers: opener,
        ), opener

    def test_resumes_exact_range_and_verifies_before_publish(self):
        destination = self.root / "runtime.archive"
        partial = destination.with_name(destination.name + ".partial")
        sidecar = destination.with_name(destination.name + ".partial.json")
        offset = 7
        partial.write_bytes(self.payload[:offset])
        sidecar.write_text(json.dumps({
            "schema_version": 1,
            "runtime_id": self.package.runtime_id,
            "version": self.package.version,
            "release_id": self.package.release_id,
            "target": list(self.package.target),
            "url": self.package.artifact_url,
            "size_bytes": len(self.payload),
            "sha256": self.package.archive.sha256,
        }))
        response = _Response(
            self.payload[offset:],
            206,
            {
                "Content-Range": f"bytes {offset}-{len(self.payload)-1}/{len(self.payload)}",
                "Content-Length": str(len(self.payload) - offset),
            },
        )
        downloader, opener = self._downloader(response)
        result = downloader.download(self.package, destination)
        self.assertEqual(result.read_bytes(), self.payload)
        self.assertEqual(opener.request.get_header("Range"), f"bytes={offset}-")
        self.assertFalse(partial.exists())
        self.assertFalse(sidecar.exists())

    def test_complete_partial_is_verified_and_published_without_network(self):
        destination = self.root / "runtime.archive"
        partial = destination.with_name(destination.name + ".partial")
        sidecar = destination.with_name(destination.name + ".partial.json")
        partial.write_bytes(self.payload)
        sidecar.write_text(json.dumps({
            "schema_version": 1,
            "runtime_id": self.package.runtime_id,
            "version": self.package.version,
            "release_id": self.package.release_id,
            "target": list(self.package.target),
            "url": self.package.artifact_url,
            "size_bytes": len(self.payload),
            "sha256": self.package.archive.sha256,
        }))
        downloader, _ = self._downloader(None)
        result = downloader.download(self.package, destination)
        self.assertEqual(result.read_bytes(), self.payload)
        self.assertFalse(partial.exists())
        self.assertFalse(sidecar.exists())

    def test_interrupted_download_preserves_partial_bytes(self):
        response = _Response(self.payload[:5], 200, {"Content-Length": str(len(self.payload))})
        downloader, _ = self._downloader(response)
        with self.assertRaisesRegex(RuntimeV2DownloadError, "runtime_download_incomplete"):
            downloader.download(self.package, self.root / "runtime.archive")
        self.assertEqual(
            (self.root / "runtime.archive.partial").read_bytes(),
            self.payload[:5],
        )

    def test_oversized_response_body_is_rejected(self):
        response = _Response(
            self.payload + b"extra",
            200,
            {},
        )
        downloader, _ = self._downloader(response)
        with self.assertRaisesRegex(RuntimeV2DownloadError, "runtime_download_size_limit"):
            downloader.download(self.package, self.root / "runtime.archive")
        self.assertFalse((self.root / "runtime.archive").exists())

    def test_digest_mismatch_is_not_published(self):
        response = _Response(b"x" * len(self.payload), 200, {"Content-Length": str(len(self.payload))})
        downloader, _ = self._downloader(response)
        with self.assertRaisesRegex(RuntimeV2DownloadError, "runtime_download_digest_mismatch"):
            downloader.download(self.package, self.root / "runtime.archive")
        self.assertFalse((self.root / "runtime.archive").exists())

    def test_candidate_mismatch_never_reuses_partial(self):
        destination = self.root / "runtime.archive"
        destination.with_name(destination.name + ".partial").write_bytes(b"partial")
        destination.with_name(destination.name + ".partial.json").write_text(json.dumps({
            "schema_version": 1,
            "runtime_id": self.package.runtime_id,
            "version": "9.9.9",
            "release_id": self.package.release_id,
            "target": list(self.package.target),
            "url": self.package.artifact_url,
            "size_bytes": len(self.payload),
            "sha256": self.package.archive.sha256,
        }))
        downloader, _ = self._downloader(_Response(b"", 200, {}))
        with self.assertRaisesRegex(RuntimeV2DownloadError, "runtime_partial_candidate_mismatch"):
            downloader.download(self.package, destination)

    def test_cancellation_retains_partial(self):
        response = _Response(self.payload, 200, {"Content-Length": str(len(self.payload))})
        downloader, _ = self._downloader(response)
        checks = {"count": 0}

        def cancelled():
            checks["count"] += 1
            return checks["count"] > 1

        with self.assertRaisesRegex(RuntimeV2DownloadError, "runtime_download_cancelled"):
            downloader.download(
                self.package,
                self.root / "runtime.archive",
                cancelled=cancelled,
            )
        self.assertFalse((self.root / "runtime.archive").exists())
        self.assertEqual(
            (self.root / "runtime.archive.partial").read_bytes(),
            self.payload[:4],
        )


if __name__ == "__main__":
    unittest.main()
