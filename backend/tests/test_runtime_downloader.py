import io
import unittest
from email.message import Message
from urllib.error import HTTPError

from agent.inference.runtime_downloader import RuntimeDownloadError, RuntimePackageDownloader
from agent.inference.runtime_packages import RuntimePackage


class FakeResponse:
    def __init__(self, payload, *, status=200, url="https://downloads.example.test/runtime.zip", headers=None):
        self._stream = io.BytesIO(payload)
        self.status = status
        self._url = url
        self.headers = Message()
        if headers:
            for key, value in headers.items():
                self.headers[key] = value
        self.closed = False

    def read(self, size=-1):
        return self._stream.read(size)

    def geturl(self):
        return self._url

    def close(self):
        self.closed = True


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.timeout = None

    def open(self, request, timeout):
        self.timeout = timeout
        if self.error:
            raise self.error
        return self.response


class RuntimePackageDownloaderTests(unittest.TestCase):
    def setUp(self):
        self.payload = b"safe-runtime-zip"
        self.package = RuntimePackage(
            runtime_id="llama.cpp-cli", version="1.0.0", os_name="darwin",
            architecture="arm64", url="https://downloads.example.test/runtime.zip",
            sha256="a" * 64, size_bytes=len(self.payload),
        )

    def _downloader(self, opener):
        return RuntimePackageDownloader(
            timeout_seconds=3.0, chunk_size=4,
            opener_factory=lambda *_handlers: opener,
        )

    def test_downloads_exact_declared_bytes_with_timeout_and_closes_response(self):
        response = FakeResponse(
            self.payload, headers={"Content-Length": str(len(self.payload))}
        )
        opener = FakeOpener(response=response)
        result = self._downloader(opener).download(self.package, self.package.size_bytes)
        self.assertEqual(result, self.payload)
        self.assertEqual(opener.timeout, 3.0)
        self.assertTrue(response.closed)

    def test_rejects_content_length_mismatch(self):
        response = FakeResponse(self.payload, headers={"Content-Length": "1"})
        with self.assertRaisesRegex(RuntimeDownloadError, "content_length_mismatch"):
            self._downloader(FakeOpener(response=response)).download(
                self.package, self.package.size_bytes
            )
        self.assertTrue(response.closed)

    def test_rejects_truncated_response(self):
        response = FakeResponse(self.payload[:-1])
        with self.assertRaisesRegex(RuntimeDownloadError, "size_mismatch"):
            self._downloader(FakeOpener(response=response)).download(
                self.package, self.package.size_bytes
            )

    def test_rejects_oversized_response(self):
        response = FakeResponse(self.payload + b"x")
        with self.assertRaisesRegex(RuntimeDownloadError, "size_limit"):
            self._downloader(FakeOpener(response=response)).download(
                self.package, self.package.size_bytes
            )

    def test_rejects_changed_final_url(self):
        response = FakeResponse(self.payload, url="https://other.example.test/runtime.zip")
        with self.assertRaisesRegex(RuntimeDownloadError, "redirect_rejected"):
            self._downloader(FakeOpener(response=response)).download(
                self.package, self.package.size_bytes
            )

    def test_rejects_http_errors_including_refused_redirects(self):
        redirect_body = io.BytesIO(b"redirect response body")
        error = HTTPError(self.package.url, 302, "redirect", {}, redirect_body)
        with self.assertRaisesRegex(RuntimeDownloadError, "http_rejected"):
            self._downloader(FakeOpener(error=error)).download(
                self.package, self.package.size_bytes
            )
        self.assertTrue(redirect_body.closed)

    def test_rejects_non_https_url(self):
        package = RuntimePackage(
            runtime_id="llama.cpp-cli", version="1.0.0", os_name="darwin",
            architecture="arm64", url="http://downloads.example.test/runtime.zip",
            sha256="a" * 64, size_bytes=len(self.payload),
        )
        with self.assertRaisesRegex(RuntimeDownloadError, "https_required"):
            self._downloader(FakeOpener(response=FakeResponse(self.payload))).download(
                package, package.size_bytes
            )

    def test_requires_exact_declared_limit(self):
        with self.assertRaisesRegex(RuntimeDownloadError, "limit_mismatch"):
            self._downloader(FakeOpener(response=FakeResponse(self.payload))).download(
                self.package, self.package.size_bytes + 1
            )


if __name__ == "__main__":
    unittest.main()
