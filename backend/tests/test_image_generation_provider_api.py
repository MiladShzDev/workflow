from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from agent.inference.image_generation_provider_store import ImageGenerationProviderStore
from agent.inference.multimodal_capabilities import (
    CapabilityEvidence,
    CapabilityEvidenceState,
    LocalModelCapabilityProfile,
    LocalModelRef,
    MultimodalCapabilityRegistry,
    MultimodalTask,
)
from api.image_generation import (\n    _activation_key,\n    _assert_image_provider_execution_allowed,\n    router,\n)


class ImageGenerationProviderApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.store = ImageGenerationProviderStore(Path(self.temporary.name))
        self.activation = {
            "runtime_id": "mlxgen_mlx",
            "model_id": "model-" + "a" * 24,
            "repo_id": "black-forest-labs/FLUX.2-klein",
            "revision": "b" * 40,
            "runtime_fingerprint": "c" * 64,
            "model_fingerprint": "d" * 64,
            "capability_state": "verified",
        }
        app = FastAPI()
        app.state.image_generation_activations = {
            _activation_key(
                self.activation["model_id"],
                self.activation["runtime_fingerprint"],
                self.activation["model_fingerprint"],
            ): self.activation,
        }
        registry = MultimodalCapabilityRegistry()
        model_ref = LocalModelRef(
            "mlxgen_mlx",
            self.activation["model_id"],
            self.activation["runtime_fingerprint"],
            self.activation["model_fingerprint"],
        )
        registry.register(LocalModelCapabilityProfile(
            model_ref,
            (CapabilityEvidence(
                MultimodalTask.IMAGE_GENERATION,
                CapabilityEvidenceState.VERIFIED,
                "successful_local_generation",
                "test-evidence",
            ),),
        ))
        app.state.multimodal_capability_registry = registry
        app.include_router(router)
        self.app = app
        self.client = TestClient(app)
        self.auth_patch = patch("api.local_client_auth._LOCAL_CLIENT_TOKEN", "e" * 64)
        self.store_patch = patch("api.image_generation._provider_store", return_value=self.store)
        self.inventory_patch = patch(
            "api.image_generation.list_downloaded_image_models",
            new=AsyncMock(return_value={"models": [{
                "model_id": self.activation["model_id"],
                "repo_id": self.activation["repo_id"],
                "revision": self.activation["revision"],
                "display_name": "FLUX.2 Klein",
            }]}),
        )
        self.auth_patch.start()
        self.store_patch.start()
        self.inventory_patch.start()
        self.headers = {"Authorization": "Bearer " + "e" * 64}

    def tearDown(self):
        self.inventory_patch.stop()
        self.store_patch.stop()
        self.auth_patch.stop()
        self.temporary.cleanup()

    def test_add_and_enable_require_exact_activation_and_verified_evidence(self):
        response = self.client.post(
            "/api/v1/image-generation/providers",
            headers=self.headers,
            json={
                "model_id": self.activation["model_id"],
                "repo_id": self.activation["repo_id"],
                "revision": self.activation["revision"],
            },
        )
        self.assertEqual(response.status_code, 201)
        provider = response.json()["provider"]
        self.assertFalse(provider["enabled"])
        enabled = self.client.patch(
            f"/api/v1/image-generation/providers/{provider['provider_id']}",
            headers=self.headers,
            json={"enabled": True},
        )
        self.assertEqual(enabled.status_code, 200)
        self.assertTrue(enabled.json()["provider"]["enabled"])

    def test_enable_fails_closed_until_generation_capability_is_verified(self):
        self.activation["capability_state"] = "declared"
        created = self.client.post(
            "/api/v1/image-generation/providers",
            headers=self.headers,
            json={
                "model_id": self.activation["model_id"],
                "repo_id": self.activation["repo_id"],
                "revision": self.activation["revision"],
            },
        )
        self.assertEqual(created.status_code, 201)
        provider_id = created.json()["provider"]["provider_id"]
        enabled = self.client.patch(
            f"/api/v1/image-generation/providers/{provider_id}",
            headers=self.headers,
            json={"enabled": True},
        )
        self.assertEqual(enabled.status_code, 409)
        self.assertEqual(
            enabled.json()["detail"]["code"],
            "IMAGE_CAPABILITY_NOT_VERIFIED",
        )

    def test_disabled_provider_allows_only_declared_first_generation_probe(self):
        self.activation["capability_state"] = "declared"
        self.store.add({
            "provider_id": "mlxgen-image-" + "f" * 24,
            "display_name": "FLUX.2 Klein",
            "runtime_id": "mlxgen_mlx",
            "model_id": self.activation["model_id"],
            "repo_id": self.activation["repo_id"],
            "revision": self.activation["revision"],
            "runtime_fingerprint": self.activation["runtime_fingerprint"],
            "model_fingerprint": self.activation["model_fingerprint"],
            "enabled": False,
        })
        _assert_image_provider_execution_allowed(
            self.activation,
            allow_initial_probe=True,
        )
        with self.assertRaises(HTTPException) as raised:
            _assert_image_provider_execution_allowed(
                self.activation,
                allow_initial_probe=False,
            )
        self.assertEqual(raised.exception.status_code, 409)
        self.assertEqual(
            raised.exception.detail["code"],
            "IMAGE_PROVIDER_DISABLED",
        )

    def test_provider_execution_rejects_changed_runtime_fingerprint(self):
        self.store.add({
            "provider_id": "mlxgen-image-" + "f" * 24,
            "display_name": "FLUX.2 Klein",
            "runtime_id": "mlxgen_mlx",
            "model_id": self.activation["model_id"],
            "repo_id": self.activation["repo_id"],
            "revision": self.activation["revision"],
            "runtime_fingerprint": "f" * 64,
            "model_fingerprint": self.activation["model_fingerprint"],
            "enabled": True,
        })
        with self.assertRaises(HTTPException) as raised:
            _assert_image_provider_execution_allowed(
                self.activation,
                allow_initial_probe=True,
            )
        self.assertEqual(
            raised.exception.detail["code"],
            "IMAGE_PROVIDER_FINGERPRINT_MISMATCH",
        )

    def test_add_rejects_model_without_activation(self):
        self.app.state.image_generation_activations = {}
        response = self.client.post(
            "/api/v1/image-generation/providers",
            headers=self.headers,
            json={
                "model_id": self.activation["model_id"],
                "repo_id": self.activation["repo_id"],
                "revision": self.activation["revision"],
            },
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "IMAGE_MODEL_ACTIVATION_REQUIRED")

    def test_remove_provider_does_not_remove_model_inventory(self):
        created = self.client.post(
            "/api/v1/image-generation/providers",
            headers=self.headers,
            json={
                "model_id": self.activation["model_id"],
                "repo_id": self.activation["repo_id"],
                "revision": self.activation["revision"],
            },
        ).json()["provider"]
        removed = self.client.delete(
            f"/api/v1/image-generation/providers/{created['provider_id']}",
            headers=self.headers,
        )
        self.assertEqual(removed.status_code, 204)
        self.assertEqual(self.store.list(), [])


if __name__ == "__main__":
    unittest.main()
