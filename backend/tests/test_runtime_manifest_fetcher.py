import base64
import json
import unittest

from agent.inference.runtime_manifest_fetcher import (
    RuntimeAcquisitionConfig,
    RuntimeAcquisitionConfigError,
    RuntimeManifestFetchError,
    RuntimeManifestFetcher,
)


class _Response:
    def __init__(self, body, *, status=200, headers=None, url="https://updates.example.test/manifest.json"):
        self.body = body
        self.status = status
        self.headers = headers or {"Content-Type": "application/json", "Content-Length": str(len(body))}
        self.url = url
        self.closed = False

    def read(self, size=-1):
        return self.body[:size]

    def geturl(self):
        return self.url

    def close(self):
        self.closed = True


class _Opener:
    def __init__(self, response):
        self.response = response
        self.request = None
        self.timeout = None

    def open(self, request, timeout):
        self.request = request
        self.timeout = timeout
        return self.response


def _body(payload=b'{"schema_version":1}', envelope=None):
    return json.dumps({
        "payload_base64url": base64.urlsafe_b64encode(payload).decode().rstrip("="),
        "signature": envelope or {
            "algorithm": "Ed25519", "key_id": "release-1", "signature": "A" * 86
        },
    }, separators=(",", ":")).encode()


class RuntimeManifestFetcherTests(unittest.TestCase):
    def _fetcher(self, response, **kwargs):
        opener = _Opener(response)
        fetcher = RuntimeManifestFetcher(
            allowed_hosts={"updates.example.test"},
            opener_factory=lambda *_args: opener,
            **kwargs,
        )
        return fetcher, opener

    def test_fetches_payload_and_signature_without_interpreting_trust(self):
        payload = b'{"schema_version":1}'
        response = _Response(_body(payload))
        fetcher, opener = self._fetcher(response)
        result = fetcher.fetch("https://updates.example.test/manifest.json")
        self.assertEqual(result.payload, payload)
        self.assertEqual(result.envelope["algorithm"], "Ed25519")
        self.assertEqual(opener.timeout, 10.0)
        self.assertTrue(response.closed)

    def test_rejects_non_https_untrusted_host_credentials_and_nonstandard_port(self):
        fetcher, _ = self._fetcher(_Response(_body()))
        for url in (
            "http://updates.example.test/manifest.json",
            "https://attacker.example/manifest.json",
            "https://user@updates.example.test/manifest.json",
            "https://updates.example.test:8443/manifest.json",
            "https://updates.example.test:invalid/manifest.json",
        ):
            with self.subTest(url=url), self.assertRaises(RuntimeManifestFetchError):
                fetcher.fetch(url)

    def test_rejects_redirected_response_and_non_json_content_type(self):
        response = _Response(_body(), url="https://other.example/manifest.json")
        fetcher, _ = self._fetcher(response)
        with self.assertRaisesRegex(RuntimeManifestFetchError, "redirect"):
            fetcher.fetch("https://updates.example.test/manifest.json")
        response = _Response(_body(), headers={"Content-Type": "text/plain"})
        fetcher, _ = self._fetcher(response)
        with self.assertRaisesRegex(RuntimeManifestFetchError, "content_type"):
            fetcher.fetch("https://updates.example.test/manifest.json")
        self.assertTrue(response.closed)

    def test_rejects_oversized_response(self):
        response = _Response(b"x" * 20, headers={"Content-Type": "application/json"})
        fetcher, _ = self._fetcher(response, max_response_bytes=10)
        with self.assertRaisesRegex(RuntimeManifestFetchError, "response_limit"):
            fetcher.fetch("https://updates.example.test/manifest.json")
        self.assertTrue(response.closed)

    def test_rejects_duplicate_json_keys(self):
        response = _Response(b'{"payload_base64url":"YQ","payload_base64url":"Yg","signature":{"algorithm":"Ed25519","key_id":"k","signature":"x"}}')
        fetcher, _ = self._fetcher(response)
        with self.assertRaisesRegex(RuntimeManifestFetchError, "duplicate"):
            fetcher.fetch("https://updates.example.test/manifest.json")

    def test_rejects_wrong_schema_and_invalid_signature_envelope(self):
        for body in (
            b'{"payload_base64url":"YQ","signature":{"algorithm":"Ed25519","key_id":"k"}}',
            b'{"payload_base64url":"YQ","signature":{"algorithm":"Ed25519","key_id":"k","signature":"x"},"extra":1}',
            b'{"payload_base64url":"YQ","signature":[]}',
        ):
            fetcher, _ = self._fetcher(_Response(body))
            with self.assertRaises(RuntimeManifestFetchError):
                fetcher.fetch("https://updates.example.test/manifest.json")

    def test_rejects_invalid_or_empty_payload_encoding(self):
        for encoded in ("", "!!!", "YR"):
            body = json.dumps({
                "payload_base64url": encoded,
                "signature": {"algorithm": "Ed25519", "key_id": "k", "signature": "x"},
            }).encode()
            fetcher, _ = self._fetcher(_Response(body))
            with self.assertRaises(RuntimeManifestFetchError):
                fetcher.fetch("https://updates.example.test/manifest.json")

    def test_constructor_rejects_invalid_limits_and_missing_allowlist(self):
        with self.assertRaises(ValueError):
            RuntimeManifestFetcher(allowed_hosts=set())
        with self.assertRaises(ValueError):
            RuntimeManifestFetcher(allowed_hosts={"updates.example.test"}, timeout_seconds=0)
        with self.assertRaises(ValueError):
            RuntimeManifestFetcher(allowed_hosts={"updates.example.test"}, max_response_bytes=0)


    def _acquisition_config(self):
        public_key = base64.urlsafe_b64encode(bytes(range(32))).decode().rstrip("=")
        return {
            "schema_version": 1,
            "manifest_endpoint": "https://updates.example.test/runtime/manifest.json",
            "allowed_hosts": ["updates.example.test", "downloads.example.test"],
            "trust_store": {
                "schema_version": 1,
                "trust_domain": "native-runtime-production",
                "keys": [{
                    "key_id": "release-1",
                    "algorithm": "Ed25519",
                    "public_key": public_key,
                }],
                "revoked_key_ids": [],
            },
        }

    def test_release_acquisition_config_validates_and_freezes_host_allowlist(self):
        config = RuntimeAcquisitionConfig.from_mapping(self._acquisition_config())
        self.assertEqual(
            config.manifest_endpoint,
            "https://updates.example.test/runtime/manifest.json",
        )
        self.assertEqual(
            config.allowed_hosts,
            frozenset({"updates.example.test", "downloads.example.test"}),
        )
        self.assertEqual(config.trust_store.trust_domain, "native-runtime-production")

    def test_release_acquisition_config_binds_fetcher_to_configured_endpoint_and_hosts(self):
        config = RuntimeAcquisitionConfig.from_mapping(self._acquisition_config())
        endpoint = config.manifest_endpoint
        response = _Response(_body(b'{"schema_version":1}'), url=endpoint)
        opener = _Opener(response)
        fetched = config.fetch_manifest(opener_factory=lambda *_args: opener)
        self.assertEqual(fetched.payload, b'{"schema_version":1}')
        self.assertEqual(opener.request.full_url, endpoint)
        self.assertEqual(opener.timeout, 10.0)
        self.assertTrue(response.closed)

    def test_release_acquisition_config_rejects_schema_and_host_errors(self):
        base = self._acquisition_config()
        with self.assertRaisesRegex(RuntimeAcquisitionConfigError, "schema"):
            RuntimeAcquisitionConfig.from_mapping(dict(base, unexpected=True))
        with self.assertRaisesRegex(RuntimeAcquisitionConfigError, "duplicate"):
            RuntimeAcquisitionConfig.from_mapping(dict(base, allowed_hosts=[
                "updates.example.test", "updates.example.test"
            ]))
        for host in ("*.example.test", "Updates.example.test", "localhost", "updates.example.test.", "exämple.test"):
            with self.subTest(host=host), self.assertRaises(RuntimeAcquisitionConfigError):
                RuntimeAcquisitionConfig.from_mapping(dict(base, allowed_hosts=[host]))

    def test_release_acquisition_config_rejects_endpoint_mismatch_and_unsafe_url_parts(self):
        base = self._acquisition_config()
        for endpoint in (
            "http://updates.example.test/manifest.json",
            "https://attacker.example.test/manifest.json",
            "https://user@updates.example.test/manifest.json",
            "https://updates.example.test:8443/manifest.json",
            "https://updates.example.test/manifest.json?redirect=1",
            "https://updates.example.test/manifest.json#fragment",
            "https://updates.example.test:invalid/manifest.json",
        ):
            with self.subTest(endpoint=endpoint), self.assertRaises(RuntimeAcquisitionConfigError):
                RuntimeAcquisitionConfig.from_mapping(dict(base, manifest_endpoint=endpoint))

    def test_release_acquisition_config_rejects_malformed_trust_roots(self):
        base = self._acquisition_config()
        invalid_trust = dict(base, trust_store={"schema_version": 1})
        with self.assertRaisesRegex(RuntimeAcquisitionConfigError, "trust_store"):
            RuntimeAcquisitionConfig.from_mapping(invalid_trust)



if __name__ == "__main__":
    unittest.main()
