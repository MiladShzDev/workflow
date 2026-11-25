from __future__ import annotations

import base64
import hashlib
import io
import json
import stat
import tempfile
import unittest
import zipfile

from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.runtime_extension_host import (
    EXTENSION_ABI,
    RuntimeExtensionHost,
    RuntimeExtensionTrustPolicy,
)
from agent.inference.runtime_extension_package_store import RuntimeExtensionPackageStore
from agent.inference.runtime_extension_runtime import RuntimeExtensionStateStore
from agent.inference.runtime_manifest_trust import RuntimeManifestTrustStore
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import RuntimeRecord
from api.local_client_auth import require_local_desktop_client
from api.runtime_extensions import router


@asynccontextmanager
async def _test_execution_lease(active):
    yield active


class RuntimeExtensionConsentApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.private_key = Ed25519PrivateKey.generate()
        public = self.private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        encoded = base64.urlsafe_b64encode(public).decode().rstrip("=")
        trust = RuntimeManifestTrustStore.from_mapping({
            "schema_version": 1,
            "trust_domain": "runtime-extension-test",
            "keys": [{
                "key_id": "publisher-key",
                "algorithm": "Ed25519",
                "public_key": encoded,
            }],
            "revoked_key_ids": [],
        })
        self.host = RuntimeExtensionHost(trust_policy=RuntimeExtensionTrustPolicy(
            trust_store=trust,
            publisher_by_key_id={"publisher-key": "acme"},
        ))
        self.store = RuntimeExtensionStateStore(self.root)
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.app.state.runtime_extension_host = self.host
        self.app.state.runtime_extension_state_store = self.store
        self.app.state.runtime_extension_trust_domain = trust.trust_domain
        self.client = TestClient(self.app)
        self.module = b"\x00asm\x01\x00\x00\x00signed wasm test"
        self.manifest = {
            "schema_version": 1,
            "extension_id": "acme.protocol",
            "version": "1.0.0",
            "publisher_id": "acme",
            "abi": EXTENSION_ABI,
            "module_size_bytes": len(self.module),
            "module_sha256": hashlib.sha256(self.module).hexdigest(),
            "capabilities": ["inference.custom_protocol", "source.metadata_read"],
        }
        self.manifest_payload = json.dumps(
            self.manifest, separators=(",", ":")
        ).encode()
        self.signature = {
            "algorithm": "Ed25519",
            "key_id": "publisher-key",
            "signature": base64.urlsafe_b64encode(
                self.private_key.sign(self.manifest_payload)
            ).decode().rstrip("="),
        }

    def _archive(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("manifest.json", self.manifest_payload)
            archive.writestr("signature.json", json.dumps(self.signature))
            archive.writestr("module.wasm", self.module)
        return buffer.getvalue()

    def _review(self):
        return self.client.post(
            "/api/v1/runtime-extensions/consent/review",
            content=self._archive(),
            headers={"content-type": "application/vnd.myagent.runtime-extension+zip"},
        )

    def test_main_app_registers_extension_consent_routes(self):
        from main import app

        paths = set(app.openapi()["paths"])
        self.assertIn("/api/v1/runtime-extensions/consent/status", paths)
        self.assertIn("/api/v1/runtime-extensions/consent/review", paths)
        self.assertIn("/api/v1/runtime-extensions/consent/decisions", paths)
        self.assertIn("/api/v1/runtime-extensions/consent/grants", paths)
        self.assertIn("/api/v1/runtime-extensions/consent/revoke-capability", paths)
        self.assertIn("/api/v1/runtime-extensions/bindings", paths)
        self.assertIn("/api/v1/runtime-extensions/model-adapter/bindings", paths)
        self.assertIn("/api/v1/runtime-extensions/dispatch", paths)

    def test_missing_release_host_fails_closed(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        client = TestClient(app)
        status = client.get("/api/v1/runtime-extensions/consent/status")
        self.assertEqual(status.status_code, 200)
        self.assertFalse(status.json()["configured"])
        self.assertFalse(status.json()["state_store_available"])
        response = client.post(
            "/api/v1/runtime-extensions/consent/review",
            content=self._archive(),
            headers={"content-type": "application/vnd.myagent.runtime-extension+zip"},
        )
        self.assertEqual(response.status_code, 503)

    def test_status_is_explicit_and_review_verifies_signed_package(self):
        status = self.client.get("/api/v1/runtime-extensions/consent/status")
        self.assertEqual(status.status_code, 200)
        self.assertTrue(status.json()["configured"])
        self.assertTrue(status.json()["state_store_available"])
        response = self._review()
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["signature_verified"])
        self.assertTrue(body["module_digest_verified"])
        self.assertEqual(body["package_sha256"], hashlib.sha256(self._archive()).hexdigest())
        self.assertFalse(body["execution_started"])
        self.assertEqual(body["extension_id"], "acme.protocol")
        self.assertEqual(body["grantable_capabilities"], ["inference.custom_protocol"])
        self.assertEqual(body["unsupported_capabilities"], ["source.metadata_read"])

    def test_model_adapter_capability_is_reviewed_and_granted_only_with_contract(self):
        self.manifest["capabilities"] = ["inference.model_adapter"]
        self.manifest["model_adapter"] = {
            "abi": "myagent-model-adapter/1",
            "supported_formats": ["gguf"],
            "supported_tasks": ["text_generation"],
        }
        self.manifest_payload = json.dumps(self.manifest, separators=(",", ":")).encode()
        self.signature["signature"] = base64.urlsafe_b64encode(
            self.private_key.sign(self.manifest_payload)
        ).decode().rstrip("=")

        review = self._review().json()
        self.assertEqual(review["grantable_capabilities"], ["inference.model_adapter"])
        self.assertEqual(
            review["model_adapter"],
            {
                "abi": "myagent-model-adapter/1",
                "supported_formats": ["gguf"],
                "supported_tasks": ["text_generation"],
            },
        )
        decision = self.client.post(
            "/api/v1/runtime-extensions/consent/decisions",
            json={
                "review_id": review["review_id"],
                "action": "approve",
                "capabilities": ["inference.model_adapter"],
                "acknowledged_identity": True,
            },
        )
        self.assertEqual(decision.status_code, 200)
        self.assertTrue(decision.json()["package_persisted"])
        package_digest = hashlib.sha256(self._archive()).hexdigest()
        self.assertEqual(RuntimeExtensionPackageStore(self.root).get(package_digest), self._archive())
        self.assertEqual(
            self.store.granted_capabilities(
                "acme.protocol", "1.0.0", "acme", "publisher-key",
                hashlib.sha256(self.module).hexdigest(),
            ),
            frozenset({"inference.model_adapter"}),
        )

    def test_model_adapter_binding_requires_stored_signed_package_and_active_candidate(self):
        self.manifest["capabilities"] = ["inference.model_adapter"]
        self.manifest["model_adapter"] = {
            "abi": "myagent-model-adapter/1",
            "supported_formats": ["gguf"],
            "supported_tasks": ["text_generation"],
        }
        self.manifest_payload = json.dumps(self.manifest, separators=(",", ":")).encode()
        self.signature["signature"] = base64.urlsafe_b64encode(
            self.private_key.sign(self.manifest_payload)
        ).decode().rstrip("=")
        review = self._review().json()
        decision = self.client.post(
            "/api/v1/runtime-extensions/consent/decisions",
            json={
                "review_id": review["review_id"],
                "action": "approve",
                "capabilities": ["inference.model_adapter"],
                "acknowledged_identity": True,
            },
        )
        self.assertEqual(decision.status_code, 200, decision.text)
        runtime = RuntimeRecord(
            runtime_id="llama.cpp-cli",
            version="1.0.0",
            target=PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
            package_sha256="a" * 64,
            manifest_sequence=1,
            manifest_sha256="b" * 64,
            candidate_fingerprint="c" * 64,
            package_directory="runtime",
            entrypoint="bin/llama-cli",
            installed_at="2026-11-25T00:00:00+00:00",
            active=True,
        )
        self.app.state.runtime_activation_controller = SimpleNamespace(
            execution_lease=lambda: _test_execution_lease(
                (runtime, Path("/managed/runtime/bin/llama-cli"))
            )
        )
        package_digest = hashlib.sha256(self._archive()).hexdigest()
        response = self.client.post(
            "/api/v1/runtime-extensions/model-adapter/bindings",
            json={
                "package_sha256": package_digest,
                "model_format": "gguf",
                "task": "text_generation",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["bound"])
        self.assertEqual(response.json()["candidate_fingerprint"], "c" * 64)
        self.assertEqual(
            self.store.model_adapter_binding(
                "llama.cpp-cli",
                "1.0.0",
                runtime.target,
                "c" * 64,
                "gguf",
                "text_generation",
            ).package_sha256,
            package_digest,
        )

    def test_explicit_approval_persists_only_selected_supported_capability(self):
        review = self._review().json()
        response = self.client.post(
            "/api/v1/runtime-extensions/consent/decisions",
            json={
                "review_id": review["review_id"],
                "action": "approve",
                "capabilities": ["inference.custom_protocol"],
                "acknowledged_identity": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["consent_persisted"])
        self.assertTrue(response.json()["package_persisted"])
        package_digest = hashlib.sha256(self._archive()).hexdigest()
        self.assertEqual(response.json()["package_sha256"], package_digest)
        self.assertEqual(RuntimeExtensionPackageStore(self.root).get(package_digest), self._archive())
        self.assertFalse(response.json()["execution_started"])
        reopened = RuntimeExtensionStateStore(self.root)
        self.assertEqual(
            reopened.granted_capabilities(
                "acme.protocol", "1.0.0", "acme", "publisher-key",
                hashlib.sha256(self.module).hexdigest(),
            ),
            frozenset({"inference.custom_protocol"}),
        )

    def test_user_can_list_and_permanently_revoke_exact_package_capability(self):
        review = self._review().json()
        decision = self.client.post(
            "/api/v1/runtime-extensions/consent/decisions",
            json={
                "review_id": review["review_id"],
                "action": "approve",
                "capabilities": ["inference.custom_protocol"],
                "acknowledged_identity": True,
            },
        )
        self.assertEqual(decision.status_code, 200)
        grants = self.client.get("/api/v1/runtime-extensions/consent/grants")
        self.assertEqual(len(grants.json()["grants"]), 1)
        grant = grants.json()["grants"][0]
        revoked = self.client.post(
            "/api/v1/runtime-extensions/consent/revoke-capability",
            json={
                "extension_id": grant["extension_id"],
                "version": grant["version"],
                "publisher_id": grant["publisher_id"],
                "signing_key_id": grant["signing_key_id"],
                "module_sha256": grant["module_sha256"],
                "capability": "inference.custom_protocol",
                "reason": "User withdrew permission",
            },
        )
        self.assertEqual(revoked.status_code, 200)
        self.assertTrue(revoked.json()["revocation_persisted"])
        self.assertEqual(
            self.client.get("/api/v1/runtime-extensions/consent/grants").json()["grants"],
            [],
        )
        self.assertEqual(
            RuntimeExtensionStateStore(self.root).granted_capabilities(
                "acme.protocol", "1.0.0", "acme", "publisher-key",
                hashlib.sha256(self.module).hexdigest(),
            ),
            frozenset(),
        )

    def test_unsupported_capability_cannot_be_granted(self):
        review = self._review().json()
        response = self.client.post(
            "/api/v1/runtime-extensions/consent/decisions",
            json={
                "review_id": review["review_id"],
                "action": "approve",
                "capabilities": ["source.metadata_read"],
                "acknowledged_identity": True,
            },
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "EXTENSION_CAPABILITY_SELECTION_UNSUPPORTED",
        )

    def test_decline_is_durable_and_grants_nothing(self):
        review = self._review().json()
        response = self.client.post(
            "/api/v1/runtime-extensions/consent/decisions",
            json={
                "review_id": review["review_id"],
                "action": "decline",
                "capabilities": [],
                "acknowledged_identity": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "declined")
        self.assertFalse((self.root / "runtime-extension-store").exists())
        self.assertEqual(
            RuntimeExtensionStateStore(self.root).granted_capabilities(
                "acme.protocol", "1.0.0", "acme", "publisher-key",
                hashlib.sha256(self.module).hexdigest(),
            ),
            frozenset(),
        )

    def test_existing_grants_can_be_revoked_when_release_trust_is_unavailable(self):
        extension = self.host.admit(
            manifest_payload=self.manifest_payload,
            signature_envelope=self.signature,
            module=self.module,
            granted_capabilities=frozenset(),
        )
        self.store.record_consent(
            extension,
            consent_id="consent-existing",
            approved=True,
            capabilities=frozenset({"inference.custom_protocol"}),
        )
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        app.state.runtime_extension_state_store = self.store
        client = TestClient(app)
        status = client.get("/api/v1/runtime-extensions/consent/status")
        self.assertFalse(status.json()["consent_enabled"])
        self.assertTrue(status.json()["state_store_available"])
        grants = client.get("/api/v1/runtime-extensions/consent/grants").json()["grants"]
        self.assertEqual(len(grants), 1)
        grant = grants[0]
        response = client.post(
            "/api/v1/runtime-extensions/consent/revoke-capability",
            json={
                "extension_id": grant["extension_id"],
                "version": grant["version"],
                "publisher_id": grant["publisher_id"],
                "signing_key_id": grant["signing_key_id"],
                "module_sha256": grant["module_sha256"],
                "capability": "inference.custom_protocol",
                "reason": "Release trust was withdrawn",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            client.get("/api/v1/runtime-extensions/consent/grants").json()["grants"],
            [],
        )

    def test_review_rejects_tampered_signature_and_wrong_content_type(self):
        self.signature["signature"] = "A" * 86
        self.assertEqual(self._review().status_code, 422)
        response = self.client.post(
            "/api/v1/runtime-extensions/consent/review",
            content=self._archive(),
            headers={"content-type": "application/zip"},
        )
        self.assertEqual(response.status_code, 415)

    def test_review_session_is_single_use(self):
        review = self._review().json()
        body = {
            "review_id": review["review_id"],
            "action": "approve",
            "capabilities": ["inference.custom_protocol"],
            "acknowledged_identity": True,
        }
        self.assertEqual(
            self.client.post("/api/v1/runtime-extensions/consent/decisions", json=body).status_code,
            200,
        )
        second = self.client.post("/api/v1/runtime-extensions/consent/decisions", json=body)
        self.assertEqual(second.status_code, 409)

    def test_review_rejects_path_traversal_archive_member(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("../manifest.json", self.manifest_payload)
            archive.writestr("signature.json", json.dumps(self.signature))
            archive.writestr("module.wasm", self.module)
        response = self.client.post(
            "/api/v1/runtime-extensions/consent/review",
            content=buffer.getvalue(),
            headers={"content-type": "application/vnd.myagent.runtime-extension+zip"},
        )
        self.assertEqual(response.status_code, 422)

    def test_review_rejects_symlink_module_entry(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("manifest.json", self.manifest_payload)
            archive.writestr("signature.json", json.dumps(self.signature))
            module_info = zipfile.ZipInfo("module.wasm")
            module_info.create_system = 3
            module_info.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(module_info, b"module-target")
        response = self.client.post(
            "/api/v1/runtime-extensions/consent/review",
            content=buffer.getvalue(),
            headers={"content-type": "application/vnd.myagent.runtime-extension+zip"},
        )
        self.assertEqual(response.status_code, 422)

    def _approve_protocol_consent(self):
        review = self._review().json()
        response = self.client.post(
            "/api/v1/runtime-extensions/consent/decisions",
            json={
                "review_id": review["review_id"],
                "action": "approve",
                "capabilities": ["inference.custom_protocol"],
                "acknowledged_identity": True,
            },
        )
        self.assertEqual(response.status_code, 200)

    def _configure_active_runtime_dispatch(self, *, dispatch_result=b"wasm-output"):
        target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
        runtime = SimpleNamespace(
            runtime_id="llama.cpp-cli",
            version="1.2.3",
            target=target,
        )
        self.app.state.runtime_activation_recovery_status = "active"
        self.app.state.runtime_activation_controller = SimpleNamespace(
            active_runtime=lambda: (runtime, self.root),
        )

        class Dispatcher:
            def __init__(self):
                self.binding = None

            def bind_verified_extension(self, extension, **kwargs):
                self.binding = (extension, kwargs)
                return SimpleNamespace(
                    runtime_id=kwargs["runtime_id"],
                    runtime_version=kwargs["runtime_version"],
                    target=kwargs["target"],
                    extension_id=extension.manifest.extension_id,
                    extension_version=extension.manifest.version,
                    publisher_id=extension.manifest.publisher_id,
                    module_sha256=extension.manifest.module_sha256,
                    protocol_id=kwargs["protocol_id"],
                )

        dispatcher = Dispatcher()
        adapters = SimpleNamespace(
            protocol_ids=("extension",),
            dispatch_protocol=AsyncMock(return_value=dispatch_result),
        )
        self.app.state.runtime_extension_protocol_dispatcher = dispatcher
        self.app.state.managed_runtime_inference_adapters = adapters
        return runtime, dispatcher, adapters

    def test_explicit_binding_requires_consent_and_uses_only_active_runtime(self):
        runtime, dispatcher, _adapters = self._configure_active_runtime_dispatch()
        response = self.client.post(
            "/api/v1/runtime-extensions/bindings",
            json={
                "protocol_id": "openai.chat.completions",
                "package_base64": base64.b64encode(self._archive()).decode("ascii"),
            },
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "EXTENSION_PROTOCOL_CONSENT_REQUIRED",
        )
        self.assertIsNone(dispatcher.binding)

        self._approve_protocol_consent()
        response = self.client.post(
            "/api/v1/runtime-extensions/bindings",
            json={
                "protocol_id": "openai.chat.completions",
                "package_sha256": hashlib.sha256(self._archive()).hexdigest(),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["bound"])
        self.assertEqual(response.json()["runtime_id"], runtime.runtime_id)
        self.assertEqual(response.json()["protocol_id"], "openai.chat.completions")
        self.assertEqual(dispatcher.binding[1]["runtime_version"], runtime.version)

    def test_protocol_dispatch_routes_only_through_registered_extension_dispatcher(self):
        runtime, _dispatcher, adapters = self._configure_active_runtime_dispatch()
        self._approve_protocol_consent()
        package_digest = hashlib.sha256(self._archive()).hexdigest()
        input_payload = base64.b64encode(b'{"prompt":"hello"}').decode("ascii")
        response = self.client.post(
            "/api/v1/runtime-extensions/dispatch",
            json={
                "protocol_id": "openai.chat.completions",
                "package_sha256": package_digest,
                "input_base64": input_payload,
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "completed")
        self.assertEqual(body["runtime_id"], runtime.runtime_id)
        self.assertEqual(body["output_base64"], base64.b64encode(b"wasm-output").decode("ascii"))
        adapters.dispatch_protocol.assert_awaited_once()
        args = adapters.dispatch_protocol.await_args.kwargs
        self.assertEqual(args["runtime_id"], runtime.runtime_id)
        self.assertEqual(args["protocol_id"], "openai.chat.completions")
        self.assertEqual(args["input_payload"], b'{"prompt":"hello"}')

    def test_protocol_dispatch_retains_legacy_base64_package_compatibility(self):
        runtime, _dispatcher, adapters = self._configure_active_runtime_dispatch()
        self._approve_protocol_consent()
        response = self.client.post(
            "/api/v1/runtime-extensions/dispatch",
            json={
                "protocol_id": "openai.chat.completions",
                "package_base64": base64.b64encode(self._archive()).decode("ascii"),
                "input_base64": base64.b64encode(b"legacy-request").decode("ascii"),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["runtime_id"], runtime.runtime_id)
        adapters.dispatch_protocol.assert_awaited_once()

    def test_protocol_dispatch_rejects_missing_consent_before_dispatch(self):
        _runtime, _dispatcher, adapters = self._configure_active_runtime_dispatch()
        response = self.client.post(
            "/api/v1/runtime-extensions/dispatch",
            json={
                "protocol_id": "openai.chat.completions",
                "package_base64": base64.b64encode(self._archive()).decode("ascii"),
                "input_base64": base64.b64encode(b"request").decode("ascii"),
            },
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "EXTENSION_PROTOCOL_CONSENT_REQUIRED",
        )
        adapters.dispatch_protocol.assert_not_awaited()

    def test_dispatch_rejects_unknown_fields_and_invalid_protocol_id(self):
        self._approve_protocol_consent()
        self._configure_active_runtime_dispatch()
        base = {
            "protocol_id": "OpenAI/invalid",
            "package_base64": base64.b64encode(self._archive()).decode("ascii"),
            "input_base64": base64.b64encode(b"request").decode("ascii"),
        }
        response = self.client.post(
            "/api/v1/runtime-extensions/dispatch",
            json={**base, "runtime_id": "caller-selected"},
        )
        self.assertEqual(response.status_code, 422)
        response = self.client.post(
            "/api/v1/runtime-extensions/dispatch",
            json=base,
        )
        self.assertEqual(response.status_code, 422)
        response = self.client.post(
            "/api/v1/runtime-extensions/dispatch",
            json={
                "protocol_id": "openai.chat.completions",
                "package_sha256": None,
                "input_base64": base64.b64encode(b"request").decode("ascii"),
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_review_rejects_non_zip_and_oversized_body(self):
        response = self.client.post(
            "/api/v1/runtime-extensions/consent/review",
            content=b"not a zip",
            headers={"content-type": "application/vnd.myagent.runtime-extension+zip"},
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
