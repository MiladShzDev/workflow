from __future__ import annotations

import json
import unittest

import httpx

from agent.inference.runtime_extension_contract import (
    parse_runtime_extension_descriptor,
)
from agent.inference.runtime_extension_official_sources import (
    OfficialLlamaCppRuntimeExtensionConnector,
    OfficialRuntimeConnectorError,
)


from agent.inference.runtime_extension_resolution import RuntimeSourceConnectorRegistry


_RELEASE_URL = "https://api.github.com/repos/ggml-org/llama.cpp/releases/latest"


def release_payload(*, digest: str | None = "sha256:" + "a" * 64) -> dict:
    asset = {
        "name": "llama-macos-arm64-metal.zip",
        "browser_download_url": (
            "https://github.com/ggml-org/llama.cpp/releases/download/b9999/"
            "llama-macos-arm64-metal.zip"
        ),
        "size": 1024,
    }
    if digest is not None:
        asset["digest"] = digest
    return {
        "tag_name": "b9999",
        "html_url": "https://github.com/ggml-org/llama.cpp/releases/tag/b9999",
        "draft": False,
        "prerelease": False,
        "assets": [asset],
    }


class OfficialLlamaCppConnectorTests(unittest.TestCase):
    def _connector(self, payload: dict, *, status: int = 200):
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(str(request.url), _RELEASE_URL)
            self.assertEqual(request.headers["Accept"], "application/vnd.github+json")
            return httpx.Response(status, request=request, json=payload)

        transport = httpx.MockTransport(handler)

        def factory(**kwargs):
            self.assertEqual(kwargs["timeout"], 8)
            self.assertFalse(kwargs["trust_env"])
            self.assertFalse(kwargs["follow_redirects"])
            return httpx.Client(transport=transport, **kwargs)

        return OfficialLlamaCppRuntimeExtensionConnector(client_factory=factory)

    def test_official_release_becomes_unverified_descriptor_and_never_installable(self):
        registry = RuntimeSourceConnectorRegistry()
        registry.register(self._connector(release_payload()))
        found = registry.discover(query="llama.cpp", limit_per_source=10)
        self.assertEqual(len(found), 1)
        descriptor = found[0].descriptor
        self.assertEqual(descriptor.runtime_id, "llama.cpp-cli")
        self.assertEqual(descriptor.version, "b9999")
        self.assertEqual(descriptor.publisher_id, "ggml-org")
        self.assertEqual(descriptor.source_kind, "github_release")
        self.assertEqual(descriptor.artifacts[0].sha256, "a" * 64)
        self.assertEqual(descriptor.targets[0].accelerator, "metal")
        self.assertEqual(found[0].trust_state, "unverified")
        self.assertEqual(found[0].compatibility_state, "not_assessed")

    def test_cpu_target_is_not_inferred_from_accelerator_asset_name(self):
        payload = release_payload()
        payload["assets"][0]["name"] = "llama-macos-arm64-metal.zip"
        connector = self._connector(payload)
        descriptors = connector.discover("", 20)
        parsed = [parse_runtime_extension_descriptor(item) for item in descriptors]
        accelerators = [
            target.accelerator for item in parsed for target in item.targets
        ]
        self.assertEqual(accelerators, ["metal"])

    def test_explicit_cpu_asset_does_not_become_metal_target(self):
        payload = release_payload()
        payload["assets"][0]["name"] = "llama-macos-arm64-cpu.zip"
        payload["assets"][0]["browser_download_url"] = (
            "https://github.com/ggml-org/llama.cpp/releases/download/b9999/"
            "llama-macos-arm64-cpu.zip"
        )
        connector = self._connector(payload)
        descriptors = connector.discover("", 20)
        parsed = [parse_runtime_extension_descriptor(item) for item in descriptors]
        accelerators = [
            target.accelerator for item in parsed for target in item.targets
        ]
        self.assertEqual(accelerators, ["cpu"])

    def test_missing_upstream_digest_is_not_synthesized(self):
        connector = self._connector(release_payload(digest=None))
        self.assertEqual(connector.discover("", 20), ())

    def test_query_without_match_does_not_contact_upstream(self):
        def forbidden_factory(**_kwargs):
            raise AssertionError("network_must_not_be_called")

        connector = OfficialLlamaCppRuntimeExtensionConnector(
            client_factory=forbidden_factory
        )
        self.assertEqual(connector.discover("ollama", 20), ())

    def test_redirect_is_rejected(self):
        connector = self._connector(release_payload(), status=302)
        with self.assertRaisesRegex(
            OfficialRuntimeConnectorError,
            "official_release_redirect_or_origin_rejected",
        ):
            connector.discover("", 20)

    def test_duplicate_json_keys_are_rejected(self):
        raw = json.dumps(release_payload()).replace(
            '"draft": false,', '"draft": false, "draft": false,', 1
        )

        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                request=request,
                content=raw.encode("utf-8"),
                headers={"content-type": "application/json"},
            )

        transport = httpx.MockTransport(handler)
        connector = OfficialLlamaCppRuntimeExtensionConnector(
            client_factory=lambda **kwargs: httpx.Client(transport=transport, **kwargs)
        )
        with self.assertRaisesRegex(
            OfficialRuntimeConnectorError,
            "official_release_duplicate_json_key",
        ):
            connector.discover("", 20)


if __name__ == "__main__":
    unittest.main()
