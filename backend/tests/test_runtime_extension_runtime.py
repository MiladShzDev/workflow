from __future__ import annotations

import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_extension_composition import (
    configure_runtime_extension_dispatcher,
)
from agent.inference.runtime_extension_host import (
    EXTENSION_ABI,
    RuntimeExtensionHost,
    RuntimeExtensionTrustPolicy,
)
from agent.inference.runtime_extension_runtime import (
    RuntimeExtensionBinding,
    RuntimeExtensionModelAdapterBinding,
    RuntimeExtensionProtocolDispatcher,
    RuntimeExtensionStateError,
    RuntimeExtensionStateStore,
)
from agent.inference.runtime_inference_adapters import (
    ManagedRuntimeInferenceAdapterRegistry,
)
from agent.inference.runtime_manifest_trust import RuntimeManifestTrustStore
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import ManagedRuntimeRegistry, RuntimeRecord


class RuntimeExtensionCompositionTests(unittest.TestCase):
    def test_composition_registers_dispatcher_with_existing_adapter_registry(self):
        with tempfile.TemporaryDirectory() as temporary:
            adapters = ManagedRuntimeInferenceAdapterRegistry()
            app = SimpleNamespace(state=SimpleNamespace(
                runtime_activation_lifecycle_started=False,
                managed_runtime_inference_adapters=adapters,
                runtime_extension_protocol_dispatcher=None,
            ))
            private_key = Ed25519PrivateKey.generate()
            public_key = private_key.public_key().public_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PublicFormat.Raw,
            )
            encoded_key = base64.urlsafe_b64encode(public_key).decode().rstrip("=")
            trust_store = RuntimeManifestTrustStore.from_mapping({
                "schema_version": 1,
                "trust_domain": "runtime-extension-test",
                "keys": [{
                    "key_id": "publisher-key",
                    "algorithm": "Ed25519",
                    "public_key": encoded_key,
                }],
                "revoked_key_ids": [],
            })
            host = RuntimeExtensionHost(trust_policy=RuntimeExtensionTrustPolicy(
                trust_store=trust_store,
                publisher_by_key_id={"publisher-key": "acme"},
            ))
            dispatcher = configure_runtime_extension_dispatcher(
                app, app_state_root=Path(temporary), extension_host=host
            )
            self.assertIs(app.state.runtime_extension_protocol_dispatcher, dispatcher)
            self.assertEqual(adapters.protocol_ids, ("extension",))
            self.assertFalse((Path(temporary) / "runtime-extensions.json").exists())

    def test_composition_is_forbidden_after_lifecycle_start(self):
        app = SimpleNamespace(state=SimpleNamespace(
            runtime_activation_lifecycle_started=True,
            managed_runtime_inference_adapters=ManagedRuntimeInferenceAdapterRegistry(),
            runtime_extension_protocol_dispatcher=None,
        ))
        with tempfile.TemporaryDirectory() as temporary:
            host = object()
            with self.assertRaisesRegex(
                RuntimeError, "runtime_extension_composition_after_startup_forbidden"
            ):
                configure_runtime_extension_dispatcher(
                    app, app_state_root=Path(temporary), extension_host=host
                )


class _Sandbox:
    isolation_guarantees = frozenset({
        "no_filesystem", "no_network", "no_process", "no_environment",
        "bounded_memory", "bounded_fuel", "no_wasi", "no_host_imports",
    })

    async def execute(self, *, module, input_payload, capabilities, policy):
        self.received = (module, input_payload, capabilities)
        return b"extension-result"


class RuntimeExtensionRuntimeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        self.runtime_registry = ManagedRuntimeRegistry(self.root)
        self.runtime_record = RuntimeRecord(
            runtime_id="llama.cpp-cli",
            version="1.2.3",
            target=self.target,
            package_sha256="a" * 64,
            manifest_sequence=7,
            manifest_sha256="b" * 64,
            candidate_fingerprint="c" * 64,
            package_directory="llama.cpp-cli/1.2.3",
            entrypoint="bin/llama-cli",
            installed_at="2026-11-20T10:30:00+00:00",
            active=True,
        )
        self.runtime_registry.register(self.runtime_record)
        self.state = RuntimeExtensionStateStore(self.root)
        self.private_key = Ed25519PrivateKey.generate()
        public_key = self.private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        encoded_key = base64.urlsafe_b64encode(public_key).decode().rstrip("=")
        trust_store = RuntimeManifestTrustStore.from_mapping({
            "schema_version": 1,
            "trust_domain": "runtime-extension-test",
            "keys": [{
                "key_id": "publisher-key",
                "algorithm": "Ed25519",
                "public_key": encoded_key,
            }],
            "revoked_key_ids": [],
        })
        trust_policy = RuntimeExtensionTrustPolicy(
            trust_store=trust_store,
            publisher_by_key_id={"publisher-key": "acme"},
        )
        self.host = RuntimeExtensionHost(trust_policy=trust_policy, sandbox=_Sandbox())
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
        self.envelope = {
            "algorithm": "Ed25519",
            "key_id": "publisher-key",
            "signature": base64.urlsafe_b64encode(
                self.private_key.sign(self.payload)
            ).decode().rstrip("="),
        }
        self.extension = self.host.admit(
            manifest_payload=self.payload,
            signature_envelope=self.envelope,
            module=self.module,
            granted_capabilities=frozenset({"inference.custom_protocol"}),
        )

    def tearDown(self):
        self.temporary.cleanup()

    def _grant(self):
        self.state.record_consent(
            self.extension,
            consent_id="consent-001",
            approved=True,
            capabilities=frozenset({"inference.custom_protocol"}),
        )

    def _dispatcher(self, state=None):
        return RuntimeExtensionProtocolDispatcher(
            runtime_registry=self.runtime_registry,
            state_store=state or self.state,
            extension_host=self.host,
        )

    async def test_durable_consent_binds_exact_extension_digest_and_survives_restart(self):
        self._grant()
        reopened = RuntimeExtensionStateStore(self.root)
        self.assertEqual(
            reopened.granted_capabilities(
                "acme.protocol", "1.0.0", "acme", "publisher-key", hashlib.sha256(self.module).hexdigest()
            ),
            frozenset({"inference.custom_protocol"}),
        )
        self.assertEqual(
            reopened.granted_capabilities(
                "acme.protocol", "1.0.0", "acme", "publisher-key", "d" * 64
            ),
            frozenset(),
        )
        self.assertEqual(
            reopened.granted_capabilities(
                "acme.protocol", "1.0.0", "acme", "rotated-key",
                hashlib.sha256(self.module).hexdigest(),
            ),
            frozenset(),
        )

    async def test_capability_revocation_is_durable_and_cannot_be_regranted(self):
        self._grant()
        digest = hashlib.sha256(self.module).hexdigest()
        self.state.revoke_capability(
            "acme.protocol", "1.0.0", "acme", "publisher-key", digest,
            "inference.custom_protocol", reason="user withdrew permission",
        )
        reopened = RuntimeExtensionStateStore(self.root)
        self.assertEqual(
            reopened.granted_capabilities("acme.protocol", "1.0.0", "acme", "publisher-key", digest),
            frozenset(),
        )
        with self.assertRaisesRegex(RuntimeExtensionStateError, "extension_capability_revoked"):
            reopened.record_consent(
                self.extension,
                consent_id="consent-after-revoke",
                approved=True,
                capabilities=frozenset({"inference.custom_protocol"}),
            )

    async def test_latest_declined_consent_removes_effective_grant(self):
        self._grant()
        self.state.record_consent(
            self.extension,
            consent_id="consent-002",
            approved=False,
            capabilities=frozenset(),
        )
        self.assertEqual(
            self.state.granted_capabilities(
                "acme.protocol", "1.0.0", "acme", "publisher-key", hashlib.sha256(self.module).hexdigest()
            ),
            frozenset(),
        )

    async def test_protocol_dispatch_requires_active_runtime_and_persisted_consent(self):
        dispatcher = self._dispatcher()
        with self.assertRaisesRegex(
            RuntimeExtensionStateError, "extension_protocol_consent_required"
        ):
            dispatcher.bind_verified_extension(
                self.extension,
                runtime_id="llama.cpp-cli",
                runtime_version="1.2.3",
                target=self.target,
                protocol_id="extension",
            )

        self._grant()
        dispatcher.bind_verified_extension(
            self.extension,
            runtime_id="llama.cpp-cli",
            runtime_version="1.2.3",
            target=self.target,
            protocol_id="extension",
        )
        adapter_registry = ManagedRuntimeInferenceAdapterRegistry()
        adapter_registry.register_protocol_dispatcher("extension", dispatcher)
        result = await adapter_registry.dispatch_protocol(
            "extension",
            runtime_id="llama.cpp-cli",
            target=self.target,
            protocol_id="extension",
            manifest_payload=self.payload,
            signature_envelope=self.envelope,
            module=self.module,
            input_payload=b'{"prompt":"hello"}',
        )
        self.assertEqual(result, b"extension-result")

    async def test_revocation_is_durable_and_blocks_existing_binding(self):
        self._grant()
        dispatcher = self._dispatcher()
        dispatcher.bind_verified_extension(
            self.extension,
            runtime_id="llama.cpp-cli",
            runtime_version="1.2.3",
            target=self.target,
            protocol_id="extension",
        )
        self.state.revoke_extension("acme.protocol", reason="publisher compromise")
        reopened = RuntimeExtensionStateStore(self.root)
        self.assertTrue(reopened.is_revoked("acme.protocol"))
        with self.assertRaisesRegex(RuntimeExtensionStateError, "extension_revoked"):
            await self._dispatcher(reopened).dispatch(
                runtime_id="llama.cpp-cli",
                target=self.target,
                protocol_id="extension",
                manifest_payload=self.payload,
                signature_envelope=self.envelope,
                module=self.module,
                input_payload=b"request",
            )

    async def test_dispatch_rejects_manifest_identity_drift(self):
        self._grant()
        dispatcher = self._dispatcher()
        dispatcher.bind_verified_extension(
            self.extension,
            runtime_id="llama.cpp-cli",
            runtime_version="1.2.3",
            target=self.target,
            protocol_id="extension",
        )
        changed = dict(self.manifest, version="2.0.0")
        changed_payload = json.dumps(changed, separators=(",", ":")).encode()
        changed_envelope = {
            "algorithm": "Ed25519",
            "key_id": "publisher-key",
            "signature": base64.urlsafe_b64encode(
                self.private_key.sign(changed_payload)
            ).decode().rstrip("="),
        }
        with self.assertRaisesRegex(RuntimeExtensionStateError, "extension_identity_mismatch"):
            await dispatcher.dispatch(
                runtime_id="llama.cpp-cli",
                target=self.target,
                protocol_id="extension",
                manifest_payload=changed_payload,
                signature_envelope=changed_envelope,
                module=self.module,
                input_payload=b"request",
            )

    async def test_inactive_runtime_cannot_dispatch_extension(self):
        inactive = RuntimeRecord(
            runtime_id="inactive.runtime",
            version="1.0.0",
            target=self.target,
            package_sha256="d" * 64,
            manifest_sequence=8,
            manifest_sha256="e" * 64,
            candidate_fingerprint="f" * 64,
            package_directory="inactive.runtime/1.0.0",
            entrypoint="bin/runtime",
            installed_at="2026-11-20T10:30:00+00:00",
            active=False,
        )
        self.runtime_registry.register(inactive)
        self._grant()
        with self.assertRaisesRegex(RuntimeExtensionStateError, "extension_runtime_not_active"):
            self._dispatcher().bind_verified_extension(
                self.extension,
                runtime_id="inactive.runtime",
                runtime_version="1.0.0",
                target=self.target,
                protocol_id="extension",
            )
        with self.assertRaisesRegex(RuntimeExtensionStateError, "extension_runtime_not_active"):
            await self._dispatcher().dispatch(
                runtime_id="inactive.runtime",
                target=self.target,
                protocol_id="extension",
                manifest_payload=self.payload,
                signature_envelope=self.envelope,
                module=self.module,
                input_payload=b"request",
            )


    def _model_adapter_extension(self):
        manifest = {
            "schema_version": 1,
            "extension_id": "acme.model-policy",
            "version": "2.0.0",
            "publisher_id": "acme",
            "abi": EXTENSION_ABI,
            "module_size_bytes": len(self.module),
            "module_sha256": hashlib.sha256(self.module).hexdigest(),
            "capabilities": ["inference.model_adapter"],
            "model_adapter": {
                "abi": "myagent-model-adapter/1",
                "supported_formats": ["gguf"],
                "supported_tasks": ["text_generation"],
            },
        }
        payload = json.dumps(manifest, separators=(",", ":")).encode()
        envelope = {
            "algorithm": "Ed25519",
            "key_id": "publisher-key",
            "signature": base64.urlsafe_b64encode(
                self.private_key.sign(payload)
            ).decode().rstrip("="),
        }
        extension = self.host.admit(
            manifest_payload=payload,
            signature_envelope=envelope,
            module=self.module,
            granted_capabilities=frozenset({"inference.model_adapter"}),
        )
        return extension

    def _model_adapter_binding(self, extension, *, fingerprint=None, model_format="gguf", task="text_generation"):
        return RuntimeExtensionModelAdapterBinding(
            runtime_id=self.runtime_record.runtime_id,
            runtime_version=self.runtime_record.version,
            target=self.target,
            candidate_fingerprint=fingerprint or self.runtime_record.candidate_fingerprint,
            extension_id=extension.manifest.extension_id,
            extension_version=extension.manifest.version,
            publisher_id=extension.manifest.publisher_id,
            module_sha256=extension.manifest.module_sha256,
            package_sha256="e" * 64,
            signing_key_id=extension.signing_key_id,
            abi=extension.manifest.model_adapter.abi,
            model_format=model_format,
            task=task,
        )

    async def test_model_adapter_binding_persists_exact_candidate_and_is_separate(self):
        extension = self._model_adapter_extension()
        binding = self._model_adapter_binding(extension)
        with self.assertRaisesRegex(RuntimeExtensionStateError, "extension_model_adapter_consent_required"):
            self.state.bind_model_adapter(binding, self.runtime_record, extension, package_sha256=binding.package_sha256)
        self.state.record_consent(
            extension,
            consent_id="model-consent-001",
            approved=True,
            capabilities=frozenset({"inference.model_adapter"}),
        )
        self.state.bind_model_adapter(
            binding, self.runtime_record, extension,
            package_sha256=binding.package_sha256,
        )
        reopened = RuntimeExtensionStateStore(self.root)
        self.assertEqual(
            reopened.model_adapter_binding(
                self.runtime_record.runtime_id,
                self.runtime_record.version,
                self.target,
                self.runtime_record.candidate_fingerprint,
                "gguf",
                "text_generation",
            ),
            binding,
        )
        self.assertIsNone(reopened.model_adapter_binding(
            self.runtime_record.runtime_id,
            self.runtime_record.version,
            self.target,
            "d" * 64,
            "gguf",
            "text_generation",
        ))
        self.assertIsNone(reopened.binding(
            self.runtime_record.runtime_id,
            self.runtime_record.version,
            self.target,
            "extension",
        ))

    async def test_model_adapter_binding_rejects_inactive_runtime_record(self):
        extension = self._model_adapter_extension()
        self.state.record_consent(
            extension,
            consent_id="model-consent-inactive",
            approved=True,
            capabilities=frozenset({"inference.model_adapter"}),
        )
        inactive = RuntimeRecord(
            runtime_id=self.runtime_record.runtime_id,
            version=self.runtime_record.version,
            target=self.target,
            package_sha256=self.runtime_record.package_sha256,
            manifest_sequence=self.runtime_record.manifest_sequence,
            manifest_sha256=self.runtime_record.manifest_sha256,
            candidate_fingerprint=self.runtime_record.candidate_fingerprint,
            package_directory=self.runtime_record.package_directory,
            entrypoint=self.runtime_record.entrypoint,
            installed_at=self.runtime_record.installed_at,
            active=False,
        )
        with self.assertRaisesRegex(RuntimeExtensionStateError, "model_adapter_binding_runtime_mismatch"):
            self.state.bind_model_adapter(
                self._model_adapter_binding(extension), inactive, extension,
                package_sha256=self._model_adapter_binding(extension).package_sha256,
            )

    async def test_model_adapter_binding_rejects_candidate_and_manifest_mismatch(self):
        extension = self._model_adapter_extension()
        self.state.record_consent(
            extension,
            consent_id="model-consent-002",
            approved=True,
            capabilities=frozenset({"inference.model_adapter"}),
        )
        with self.assertRaisesRegex(RuntimeExtensionStateError, "model_adapter_binding_inputs_invalid"):
            self.state.bind_model_adapter(
                self._model_adapter_binding(extension),
                self.runtime_record,
                extension,
                package_sha256="f" * 64,
            )
        with self.assertRaisesRegex(RuntimeExtensionStateError, "model_adapter_binding_runtime_mismatch"):
            self.state.bind_model_adapter(
                self._model_adapter_binding(extension, fingerprint="d" * 64),
                self.runtime_record,
                extension,
                package_sha256=self._model_adapter_binding(extension).package_sha256,
            )
        with self.assertRaisesRegex(RuntimeExtensionStateError, "model_adapter_binding_extension_mismatch"):
            self.state.bind_model_adapter(
                self._model_adapter_binding(extension, model_format="safetensors"),
                self.runtime_record,
                extension,
                package_sha256=self._model_adapter_binding(extension).package_sha256,
            )
        with self.assertRaisesRegex(RuntimeExtensionStateError, "model_adapter_binding_extension_mismatch"):
            self.state.bind_model_adapter(
                self._model_adapter_binding(extension, task="embeddings"),
                self.runtime_record,
                extension,
                package_sha256=self._model_adapter_binding(extension).package_sha256,
            )

    async def test_model_adapter_binding_is_blocked_by_capability_revocation(self):
        extension = self._model_adapter_extension()
        digest = extension.manifest.module_sha256
        self.state.record_consent(
            extension,
            consent_id="model-consent-003",
            approved=True,
            capabilities=frozenset({"inference.model_adapter"}),
        )
        self.state.revoke_capability(
            extension.manifest.extension_id,
            extension.manifest.version,
            extension.manifest.publisher_id,
            extension.signing_key_id,
            digest,
            "inference.model_adapter",
            reason="user withdrew model adapter permission",
        )
        with self.assertRaisesRegex(RuntimeExtensionStateError, "extension_model_adapter_consent_required"):
            self.state.bind_model_adapter(
                self._model_adapter_binding(extension),
                self.runtime_record,
                extension,
                package_sha256=self._model_adapter_binding(extension).package_sha256,
            )

    async def test_schema_v1_state_migrates_in_memory_without_losing_protocol_bindings(self):
        protocol_binding = RuntimeExtensionBinding(
            runtime_id="llama.cpp-cli",
            runtime_version="1.2.3",
            target=self.target,
            extension_id="acme.protocol",
            extension_version="1.0.0",
            publisher_id="acme",
            module_sha256="a" * 64,
            signing_key_id="publisher-key",
            protocol_id="extension",
        )
        legacy = {
            "schema_version": 1,
            "consents": [],
            "revocations": [],
            "capability_revocations": [],
            "bindings": [protocol_binding.to_dict()],
        }
        (self.root / "runtime-extensions.json").write_text(json.dumps(legacy), encoding="utf-8")
        state = self.state._load()
        self.assertEqual(state["schema_version"], 2)
        self.assertEqual(state["model_adapter_bindings"], [])
        self.assertEqual(state["bindings"], [protocol_binding.to_dict()])



if __name__ == "__main__":
    unittest.main()
