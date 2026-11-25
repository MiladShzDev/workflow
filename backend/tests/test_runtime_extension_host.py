from __future__ import annotations

import base64
import hashlib
import json
import unittest

import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_extension_host import (
    EXTENSION_ABI,
    RuntimeExtensionError,
    RuntimeExtensionHost,
    RuntimeExtensionTrustPolicy,
    parse_runtime_extension_manifest,
)
from agent.inference.runtime_manifest_trust import RuntimeManifestTrustStore
from agent.inference.runtime_openai_protocol import (
    OpenAICompatibleInferenceAdapter,
    OpenAIProtocolError,
)


class _Sandbox:
    isolation_guarantees = frozenset({
        "no_filesystem", "no_network", "no_process", "no_environment",
        "bounded_memory", "bounded_fuel", "no_wasi", "no_host_imports",
    })

    async def execute(self, *, module, input_payload, capabilities, policy):
        self.received = (module, input_payload, capabilities, policy)
        return b"ok"


class RuntimeExtensionHostTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.private_key = Ed25519PrivateKey.generate()
        public_key = self.private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        encoded_key = base64.urlsafe_b64encode(public_key).decode().rstrip("=")
        self.trust_store = RuntimeManifestTrustStore.from_mapping({
            "schema_version": 1,
            "trust_domain": "runtime-extension-test",
            "keys": [{
                "key_id": "publisher-key",
                "algorithm": "Ed25519",
                "public_key": encoded_key,
            }],
            "revoked_key_ids": [],
        })
        self.policy = RuntimeExtensionTrustPolicy(
            trust_store=self.trust_store,
            publisher_by_key_id={"publisher-key": "acme"},
        )
        self.module = b"\x00asm\x01\x00\x00\x00module"
        self.manifest = {
            "schema_version": 1,
            "extension_id": "acme.protocol",
            "version": "1.0.0",
            "publisher_id": "acme",
            "abi": EXTENSION_ABI,
            "module_size_bytes": len(self.module),
            "module_sha256": hashlib.sha256(self.module).hexdigest(),
            "capabilities": ["inference.custom_protocol"],
        }
        self.payload = json.dumps(self.manifest, separators=(",", ":")).encode()
        signature = self.private_key.sign(self.payload)
        self.envelope = {
            "algorithm": "Ed25519",
            "key_id": "publisher-key",
            "signature": base64.urlsafe_b64encode(signature).decode().rstrip("="),
        }

    def _host(self, sandbox=None):
        return RuntimeExtensionHost(trust_policy=self.policy, sandbox=sandbox)

    def _admit(self, host=None):
        return (host or self._host()).admit(
            manifest_payload=self.payload,
            signature_envelope=self.envelope,
            module=self.module,
            granted_capabilities=frozenset({"inference.custom_protocol"}),
        )

    def test_admits_signed_wasm_with_publisher_bound_key(self):
        extension = self._admit()
        self.assertEqual(extension.manifest.extension_id, "acme.protocol")
        self.assertEqual(extension.signing_key_id, "publisher-key")

    def test_model_adapter_capability_requires_signed_abi_and_support_matrix(self):
        manifest = dict(
            self.manifest,
            capabilities=["inference.model_adapter"],
            model_adapter={
                "abi": "myagent-model-adapter/1",
                "supported_formats": ["gguf"],
                "supported_tasks": ["text_generation"],
            },
        )
        payload = json.dumps(manifest, separators=(",", ":")).encode()
        envelope = dict(
            self.envelope,
            signature=base64.urlsafe_b64encode(self.private_key.sign(payload)).decode().rstrip("="),
        )
        extension = self._host().admit(
            manifest_payload=payload,
            signature_envelope=envelope,
            module=self.module,
            granted_capabilities=frozenset({"inference.model_adapter"}),
        )
        self.assertEqual(extension.manifest.model_adapter.abi, "myagent-model-adapter/1")
        self.assertEqual(extension.manifest.model_adapter.supported_formats, ("gguf",))
        self.assertEqual(extension.manifest.model_adapter.supported_tasks, ("text_generation",))

    def test_model_adapter_capability_without_contract_is_rejected(self):
        manifest = dict(self.manifest, capabilities=["inference.model_adapter"])
        payload = json.dumps(manifest, separators=(",", ":")).encode()
        envelope = dict(
            self.envelope,
            signature=base64.urlsafe_b64encode(self.private_key.sign(payload)).decode().rstrip("="),
        )
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_model_adapter_contract_invalid"):
            self._host().admit(
                manifest_payload=payload,
                signature_envelope=envelope,
                module=self.module,
                granted_capabilities=frozenset(),
            )

    def test_model_adapter_contract_without_capability_is_rejected(self):
        manifest = dict(
            self.manifest,
            model_adapter={
                "abi": "myagent-model-adapter/1",
                "supported_formats": ["gguf"],
                "supported_tasks": ["text_generation"],
            },
        )
        payload = json.dumps(manifest, separators=(",", ":")).encode()
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_model_adapter_capability_required"):
            parse_runtime_extension_manifest(payload)

    def test_rejects_invalid_model_adapter_support_matrix(self):
        manifest = dict(
            self.manifest,
            capabilities=["inference.model_adapter"],
            model_adapter={
                "abi": "myagent-model-adapter/1",
                "supported_formats": ["gguf", "gguf"],
                "supported_tasks": ["text_generation"],
            },
        )
        payload = json.dumps(manifest, separators=(",", ":")).encode()
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_model_adapter_supported_formats_invalid"):
            parse_runtime_extension_manifest(payload)

    def test_rejects_tampered_manifest_signature(self):
        changed = self.payload.replace(b"1.0.0", b"2.0.0")
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_signature_invalid"):
            self._host().admit(
                manifest_payload=changed,
                signature_envelope=self.envelope,
                module=self.module,
                granted_capabilities=frozenset(),
            )

    def test_rejects_key_bound_to_different_publisher(self):
        policy = RuntimeExtensionTrustPolicy(
            trust_store=self.trust_store,
            publisher_by_key_id={"publisher-key": "other-publisher"},
        )
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_publisher_key_mismatch"):
            RuntimeExtensionHost(trust_policy=policy).admit(
                manifest_payload=self.payload,
                signature_envelope=self.envelope,
                module=self.module,
                granted_capabilities=frozenset(),
            )

    def test_rejects_module_digest_mismatch(self):
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_module_digest_mismatch"):
            self._host().admit(
                manifest_payload=self.payload,
                signature_envelope=self.envelope,
                module=self.module + b"x",
                granted_capabilities=frozenset(),
            )

    def test_rejects_non_wasm_module(self):
        module = b"not-wasm"
        manifest = dict(self.manifest, module_size_bytes=len(module),
                        module_sha256=hashlib.sha256(module).hexdigest())
        payload = json.dumps(manifest, separators=(",", ":")).encode()
        envelope = dict(self.envelope, signature=base64.urlsafe_b64encode(
            self.private_key.sign(payload)).decode().rstrip("="))
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_module_format_unsupported"):
            self._host().admit(
                manifest_payload=payload, signature_envelope=envelope, module=module,
                granted_capabilities=frozenset(),
            )

    def test_rejects_unknown_capability(self):
        manifest = dict(self.manifest, capabilities=["filesystem.write"])
        payload = json.dumps(manifest, separators=(",", ":")).encode()
        envelope = dict(self.envelope, signature=base64.urlsafe_b64encode(
            self.private_key.sign(payload)).decode().rstrip("="))
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_capabilities_invalid"):
            self._host().admit(
                manifest_payload=payload, signature_envelope=envelope, module=self.module,
                granted_capabilities=frozenset(),
            )

    def test_rejects_ungranted_capability(self):
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_capability_grant_invalid"):
            self._host().admit(
                manifest_payload=self.payload, signature_envelope=self.envelope,
                module=self.module, granted_capabilities=frozenset({"source.metadata_read"}),
            )

    async def test_execution_fails_closed_without_sandbox(self):
        extension = self._admit()
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_sandbox_unavailable"):
            await self._host().invoke(
                extension, input_payload=b"{}", required_capability="inference.custom_protocol"
            )

    async def test_execution_requires_complete_isolation_profile(self):
        extension = self._admit()
        sandbox = _Sandbox()
        sandbox.isolation_guarantees = frozenset({"no_network"})
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_sandbox_isolation_insufficient"):
            await self._host(sandbox).invoke(
                extension, input_payload=b"{}", required_capability="inference.custom_protocol"
            )

    async def test_dispatches_only_with_granted_capability_and_isolated_sandbox(self):
        sandbox = _Sandbox()
        host = self._host(sandbox)
        extension = self._admit(host)
        result = await host.invoke(
            extension, input_payload=b"{}", required_capability="inference.custom_protocol"
        )
        self.assertEqual(result, b"ok")
        self.assertEqual(sandbox.received[1], b"{}")

    async def test_rejects_missing_capability_and_oversized_input(self):
        host = self._host(_Sandbox())
        extension = self._admit(host)
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_capability_not_granted"):
            await host.invoke(extension, input_payload=b"{}", required_capability="source.metadata_read")
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_input_size_invalid"):
            await host.invoke(
                extension, input_payload=b"x" * (256 * 1024 + 1),
                required_capability="inference.custom_protocol",
            )


    def test_rejects_revoked_extension_id(self):
        policy = RuntimeExtensionTrustPolicy(
            trust_store=self.trust_store,
            publisher_by_key_id={"publisher-key": "acme"},
            revoked_extension_ids=frozenset({"acme.protocol"}),
        )
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_revoked"):
            RuntimeExtensionHost(trust_policy=policy).admit(
                manifest_payload=self.payload,
                signature_envelope=self.envelope,
                module=self.module,
                granted_capabilities=frozenset(),
            )

    def test_rejects_duplicate_manifest_keys(self):
        duplicate = self.payload.replace(
            b'"schema_version":1,',
            b'"schema_version":1,"schema_version":1,',
            1,
        )
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_manifest_duplicate_key"):
            self._host().admit(
                manifest_payload=duplicate,
                signature_envelope=self.envelope,
                module=self.module,
                granted_capabilities=frozenset(),
            )

class OpenAICompatibleInferenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_generates_from_allowlisted_openai_compatible_endpoint(self):
        async def handler(request):
            body = json.loads(request.content)
            self.assertEqual(body["model"], "local-model")
            return httpx.Response(200, json={
                "choices": [{"message": {"content": "hello"}}]
            })

        transport = httpx.MockTransport(handler)
        adapter = OpenAICompatibleInferenceAdapter(
            allowed_origins=("http://127.0.0.1:8080",), transport=transport
        )
        result = await adapter.generate(
            endpoint_origin="http://127.0.0.1:8080",
            model="local-model", prompt="hi",
        )
        self.assertEqual(result, "hello")

    async def test_rejects_non_allowlisted_endpoint(self):
        adapter = OpenAICompatibleInferenceAdapter(
            allowed_origins=("http://127.0.0.1:8080",)
        )
        with self.assertRaisesRegex(OpenAIProtocolError, "inference_endpoint_not_allowed"):
            await adapter.generate(
                endpoint_origin="http://127.0.0.1:8081",
                model="local", prompt="hi",
            )

    async def test_rejects_non_loopback_http_endpoint(self):
        with self.assertRaisesRegex(OpenAIProtocolError, "inference_http_requires_loopback"):
            OpenAICompatibleInferenceAdapter(allowed_origins=("http://example.com",))

    async def test_rejects_redirects(self):
        async def handler(_request):
            return httpx.Response(302, headers={"location": "http://127.0.0.1:8081"})
        adapter = OpenAICompatibleInferenceAdapter(
            allowed_origins=("http://127.0.0.1:8080",),
            transport=httpx.MockTransport(handler),
        )
        with self.assertRaisesRegex(OpenAIProtocolError, "inference_endpoint_request_failed"):
            await adapter.generate(
                endpoint_origin="http://127.0.0.1:8080", model="local", prompt="hi"
            )

    async def test_rejects_oversized_response(self):
        async def handler(_request):
            return httpx.Response(200, headers={"content-type": "application/json"},
                                  content=b" " * (4 * 1024 * 1024 + 1))
        adapter = OpenAICompatibleInferenceAdapter(
            allowed_origins=("http://127.0.0.1:8080",),
            transport=httpx.MockTransport(handler),
        )
        with self.assertRaisesRegex(OpenAIProtocolError, "inference_response_too_large"):
            await adapter.generate(
                endpoint_origin="http://127.0.0.1:8080", model="local", prompt="hi"
            )




if __name__ == "__main__":
    unittest.main()
