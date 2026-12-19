import hashlib
import tempfile
import time
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.diffusers_offline_bundle_candidate import (
    DiffusersOfflineRuntimeCandidate,
)
from agent.inference.diffusers_pypi_acquisition import (
    DiffusersPyPiReleaseSet,
    DiffusersPyPiWheel,
)
from agent.inference.diffusers_runtime_candidate import (
    DiffusersDirectUpstreamCandidate,
)
from agent.inference.diffusers_wheelhouse_contract import (
    DiffusersWheelhouseContract,
    DiffusersWheelhousePackage,
)
from agent.inference.managed_storage import ManagedInferenceStorage
from agent.inference.mlx_lm_pypi_acquisition import (
    MlxLmPyPiReleaseSet,
    MlxLmPyPiWheel,
)
from agent.inference.mlx_lm_runtime_candidate import MlxLmDirectUpstreamCandidate
from agent.inference.runtime_consent_workflow import (
    RuntimeConsentIdentity,
    RuntimeConsentReview,
)
from agent.inference.runtime_install_operations import RuntimeInstallOperationManager
from api.local_client_auth import require_local_desktop_client
from api.runtime_consent import RuntimeConsentSessionManager, router
from tests.test_runtime_consent_workflow import direct_upstream_review


def make_review(
    *,
    fingerprint="a" * 64,
    version="1.2.3",
    installed_version=None,
    runtime_id="runtime.test",
):
    return RuntimeConsentReview(
        identity=RuntimeConsentIdentity(
            manifest_sequence=3,
            manifest_sha256="b" * 64,
            candidate_fingerprint=fingerprint,
            runtime_id=runtime_id,
            version=version,
            target=("darwin", "arm64", "metal", "macos-arm64"),
        ),
        package_size_bytes=2048,
        package_sha256="c" * 64,
        artifact_url="https://downloads.example.test/runtime.zip",
        license_id="apache-2.0",
        source_url="https://github.com/example/runtime",
        source_revision="d" * 40,
        provenance_url="https://github.com/example/runtime/attestations",
        dependency_ids=(),
        review_metadata_complete=True,
        is_update=installed_version is not None and installed_version != version,
        installed_version=installed_version,
    )


class FakeCandidateProvider:
    def __init__(self, current=None):
        self.current = current or make_review()
        self.install_calls = []

    async def list_reviews(self):
        return (self.current,)

    async def resolve_current(self, _identity):
        return self.current

    async def review_diffusers_offline_bundle(self, archive_path, archive_sha256):
        self.offline_review_request = (archive_path, archive_sha256)
        return self.current

    async def install_approved(self, decision_id, *, checkpoint=None, cancelled=None):
        from types import SimpleNamespace

        self.install_calls.append(decision_id)
        if checkpoint is not None:
            checkpoint(
                {
                    "stage": (
                        "installing"
                        if self.current.identity.source_kind
                        in {"direct_upstream_pypi", "offline_bundle"}
                        else "downloading"
                    ),
                    "completed": 1,
                    "total": 1,
                }
            )
        identity = self.current.identity
        packages = tuple(
            sorted(
                (item.project, item.version) for item in self.current.package_artifacts
            )
        )
        record = SimpleNamespace(
            runtime_id=identity.runtime_id,
            version=identity.version,
            candidate_fingerprint=identity.candidate_fingerprint,
            source_kind=identity.source_kind,
            installed_packages=packages,
        )
        if identity.source_kind == "offline_bundle":
            record.bundle_fingerprint = identity.bundle_fingerprint
            record.bundle_sha256 = identity.archive_sha256
            record.bundle_size_bytes = identity.archive_size_bytes
            record.python_version = identity.python_version
            record.installed_packages = (
                ("torch", "2.15.0"),
                ("diffusers", identity.version),
                ("transformers", "5.24.1"),
                ("accelerate", "1.16.0"),
            )
        return (record,)


def mlx_lm_direct_upstream_review():
    wheel = MlxLmPyPiWheel(
        project="mlx-lm",
        version="0.32.2",
        filename="mlx_lm-0.32.2-py3-none-any.whl",
        url="https://files.pythonhosted.org/packages/test/mlx_lm-0.32.2-py3-none-any.whl",
        size_bytes=100,
        sha256="a" * 64,
        requires_python=">=3.11",
        requires_dist=(),
    )
    release_set = MlxLmPyPiReleaseSet(
        python_version="3.14",
        wheels=(wheel,),
        wheelhouse_fingerprint="b" * 64,
    )
    candidate = MlxLmDirectUpstreamCandidate(
        python_version="3.14",
        wheelhouse_id="b" * 64,
        packages=(("mlx-lm", "0.32.2", 100, "a" * 64),),
        candidate_fingerprint="c" * 64,
    )
    return RuntimeConsentReview.from_mlx_lm_direct_candidate(
        candidate,
        release_set,
    )


def diffusers_direct_upstream_review(
    *,
    backend_execution_available=True,
    backend_readiness_code=None,
):
    definitions = (
        (
            "torch",
            "2.15.0",
            "torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl",
        ),
        ("diffusers", "0.43.0", "diffusers-0.43.0-py3-none-any.whl"),
        ("transformers", "5.24.1", "transformers-5.24.1-py3-none-any.whl"),
        ("accelerate", "1.16.0", "accelerate-1.16.0-py3-none-any.whl"),
    )
    digests = {
        "torch": "a",
        "diffusers": "b",
        "transformers": "c",
        "accelerate": "d",
    }
    packages = tuple(
        DiffusersWheelhousePackage(
            project=project,
            version=version,
            filename=filename,
            url=f"https://files.pythonhosted.org/packages/test/{filename}",
            size_bytes=100,
            sha256=digests[project] * 64,
            requires_python=">=3.10",
            requires_dist=(),
        )
        for project, version, filename in definitions
    )
    contract = DiffusersWheelhouseContract.validate(
        python_version="3.14",
        packages=packages,
    )
    release_set = DiffusersPyPiReleaseSet(
        python_version="3.14",
        wheels=tuple(
            DiffusersPyPiWheel(
                project=item.project,
                version=item.version,
                filename=item.filename,
                url=item.url,
                size_bytes=item.size_bytes,
                sha256=item.sha256,
                requires_python=item.requires_python,
                requires_dist=item.requires_dist,
            )
            for item in packages
        ),
        wheelhouse_fingerprint=contract.wheelhouse_fingerprint,
    )
    candidate = DiffusersDirectUpstreamCandidate.from_release_set(release_set)
    return RuntimeConsentReview.from_diffusers_direct_candidate(
        candidate,
        release_set,
        backend_execution_available=backend_execution_available,
        backend_readiness_code=backend_readiness_code,
    )


def diffusers_offline_bundle_review():
    candidate = DiffusersOfflineRuntimeCandidate(
        python_version="3.14",
        bundle_fingerprint="1" * 64,
        archive_sha256="2" * 64,
        archive_size_bytes=2048,
        packages=(
            ("torch", "2.15.0", 100, "a" * 64),
            ("diffusers", "0.43.0", 100, "b" * 64),
            ("transformers", "5.24.1", 100, "c" * 64),
            ("accelerate", "1.16.0", 100, "d" * 64),
        ),
        candidate_fingerprint="3" * 64,
    )
    return RuntimeConsentReview.from_diffusers_offline_candidate(candidate)


class RuntimeConsentApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.provider = FakeCandidateProvider()
        self.app.state.runtime_consent_candidate_provider = self.provider
        from agent.inference.runtime_inference_adapters import (
            ManagedRuntimeInferenceAdapterRegistry,
        )

        class TestAdapter:
            runtime_id = "runtime.test"
            runtime_capabilities = ("test-inference",)

            def supports(self, *, model_format, task):
                return True

            async def generate(self, **kwargs):
                return {"status": "completed", "response": "ok"}

        adapters = ManagedRuntimeInferenceAdapterRegistry()
        adapters.register(TestAdapter())
        self.app.state.managed_runtime_inference_adapters = adapters
        self.app.state.runtime_install_operations = RuntimeInstallOperationManager()
        self.client = TestClient(self.app)
        self.storage_patch = patch(
            "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
            return_value=ManagedInferenceStorage(
                app_state_root=Path(self.temp.name),
                runtime_root=Path(self.temp.name) / "runtimes",
                model_root=Path(self.temp.name) / "models",
            ),
        )
        self.storage_patch.start()
        self.addCleanup(self.storage_patch.stop)

    def review_id(self):
        response = self.client.post("/api/v1/native-inference/runtime-consent/review")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertFalse(body["download_started"])
        self.assertFalse(body["install_started"])
        self.assertEqual(len(body["candidates"]), 1)
        self.assertTrue(body["candidates"][0]["installable"])
        return body["candidates"][0]["review_id"]

    def test_main_app_registers_consent_routes_without_legacy_install_routes(self):
        from main import app

        paths = set(app.openapi()["paths"])
        self.assertIn("/api/v1/native-inference/runtime-consent/review", paths)
        self.assertIn(
            "/api/v1/native-inference/runtime-consent/diffusers-offline-bundle-review",
            paths,
        )
        self.assertIn(
            "/api/v1/native-inference/runtime-consent/comfyui-direct-upstream-acquire",
            paths,
        )
        self.assertIn(
            "/api/v1/native-inference/runtime-consent/comfyui-direct-upstream-install",
            paths,
        )
        self.assertIn(
            "/api/v1/native-inference/runtime-consent/comfyui-direct-upstream-acquire/{operation_id}/result",
            paths,
        )
        self.assertIn("/api/v1/native-inference/runtime-consent/decisions", paths)
        self.assertIn(
            "/api/v1/native-inference/runtime-consent/comfyui/node-package-review",
            paths,
        )
        self.assertNotIn("/api/v1/native-inference/runtime-catalog/check", paths)
        self.assertNotIn("/api/v1/native-inference/runtime/install", paths)
        self.assertIn("/api/v1/native-inference/runtime-consent/operations", paths)
        self.assertIn(
            "/api/v1/native-inference/runtime-consent/operations/{operation_id}", paths
        )
        self.assertIn(
            "/api/v1/native-inference/runtime-consent/operations/{operation_id}/cancel",
            paths,
        )

    def test_comfyui_direct_install_requires_downloaded_bundle_digest(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/comfyui-direct-upstream-install",
            json={"bundle_path": "/tmp/comfyui-offline.zip"},
        )

        self.assertEqual(response.status_code, 422)

    def test_comfyui_direct_acquisition_starts_durable_operation(self):
        manager = RuntimeInstallOperationManager()
        self.app.state.runtime_install_operations = manager
        revision = "a" * 40
        bundle_path = (
            Path(self.temp.name)
            / "comfyui-upstream-bundles"
            / f"comfyui-{revision[:12]}-macos-arm64-offline.zip"
        )
        bundle_path.parent.mkdir(parents=True, exist_ok=True)
        bundle_path.write_bytes(b"verified-test-bundle")
        digest = hashlib.sha256(bundle_path.read_bytes()).hexdigest()

        async def fake_download(_root, *, progress_callback=None, cancel_event=None):
            progress_callback(
                {"stage": "downloading_source", "completed": 5, "total": 10}
            )
            return {
                "bundle_path": str(bundle_path),
                "bundle_sha256": digest,
                "revision": revision,
                "wheel_count": 2,
                "size_bytes": bundle_path.stat().st_size,
            }

        with patch(
            "agent.inference.comfyui_direct_upstream.download_offline_bundle",
            new=AsyncMock(side_effect=fake_download),
        ):
            response = self.client.post(
                "/api/v1/native-inference/runtime-consent/comfyui-direct-upstream-acquire"
            )
            self.assertEqual(response.status_code, 202)
            operation_id = response.json()["operation_id"]
            operation = None
            for _ in range(50):
                operation = self.client.get(
                    f"/api/v1/native-inference/runtime-consent/operations/{operation_id}"
                ).json()["operation"]
                if operation["status"] != "running":
                    break
                time.sleep(0.01)
            self.assertEqual(operation["status"], "completed")
            self.assertEqual(operation["result"]["revision"], revision)
            self.assertEqual(operation["completed"], 5)
            self.assertEqual(operation["total"], 10)
            result = self.client.get(
                f"/api/v1/native-inference/runtime-consent/comfyui-direct-upstream-acquire/{operation_id}/result"
            )
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json()["bundle_path"], str(bundle_path))
            self.assertEqual(result.json()["bundle_sha256"], digest)

    def test_comfyui_node_package_review_fails_closed_without_release_catalog(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/comfyui/node-package-review",
            json={
                "runtime_version": "1.2.3",
                "root_package_ids": ["approved-image-nodes"],
            },
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "COMFYUI_NODE_ADMISSION_CATALOG_UNAVAILABLE",
        )
        self.assertEqual(self.provider.install_calls, [])

    def test_diffusers_runtime_review_uses_signed_runtime_scoped_provider_path(self):
        self.provider.current = make_review(runtime_id="diffusers")
        self.provider.list_reviews = AsyncMock(return_value=())
        self.provider.list_reviews_for_runtime = AsyncMock(
            return_value=(self.provider.current,)
        )

        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/review",
            params={"runtime_id": "diffusers"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["candidates"]), 1)
        self.assertEqual(
            response.json()["candidates"][0]["runtime_id"],
            "diffusers",
        )
        self.provider.list_reviews_for_runtime.assert_awaited_once_with("diffusers")
        self.provider.list_reviews.assert_not_awaited()

    def test_diffusers_review_exposes_bounded_backend_readiness_code(self):
        self.provider.current = diffusers_direct_upstream_review(
            backend_execution_available=False,
            backend_readiness_code="backend_local_python_unavailable",
        )
        self.provider.list_reviews = AsyncMock(return_value=())
        self.provider.list_reviews_for_runtime = AsyncMock(
            return_value=(self.provider.current,)
        )

        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/review",
            params={"runtime_id": "diffusers"},
        )

        self.assertEqual(response.status_code, 200)
        candidate = response.json()["candidates"][0]
        self.assertFalse(candidate["installable"])
        self.assertEqual(
            candidate["backend_readiness_code"],
            "backend_local_python_unavailable",
        )
        self.assertFalse(candidate["download_started"])
        self.assertFalse(candidate["activation_started"])

    def test_model_specific_review_filters_candidates_by_signed_compatibility_identity(
        self,
    ):
        self.provider.inspect_model_compatibility = AsyncMock(
            return_value={
                "model": {"format": "gguf"},
                "candidates": [
                    {
                        "runtime_id": "runtime.test",
                        "version": "1.2.3",
                        "target": ["darwin", "arm64", "metal", "macos-arm64"],
                        "candidate_fingerprint": "a" * 64,
                    }
                ],
                "installable": True,
                "compatibility": "compatible",
                "reason_code": "COMPATIBLE_RUNTIME_CANDIDATES_FOUND",
            }
        )
        with patch(
            "api.native_inference.list_managed_gguf_models",
            new_callable=AsyncMock,
            return_value={
                "models": [
                    {
                        "model_id": "model.gguf",
                        "path": "/private/model.gguf",
                        "format": "gguf",
                    }
                ]
            },
        ):
            response = self.client.post(
                "/api/v1/native-inference/runtime-consent/review",
                params={"model_id": "model.gguf", "task": "video_generation"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["candidates"]), 1)
        self.assertEqual(
            response.json()["candidates"][0]["candidate_fingerprint"],
            "a" * 64,
        )
        self.provider.inspect_model_compatibility.assert_awaited_once_with(
            "/private/model.gguf",
            task="video_generation",
        )

    def test_source_aware_review_binds_exact_hugging_face_selector_to_installable_candidate(
        self,
    ):
        async def compatibility(payload, _request):
            self.assertEqual(payload.model_id, "org/model")
            self.assertEqual(payload.source_kind, "hugging_face")
            self.assertEqual(payload.revision, "a" * 40)
            self.assertEqual(payload.artifact_id, "model.gguf")
            self.assertEqual(payload.task, "text_generation")
            return {
                "source_identity": {
                    "source_kind": "hugging_face",
                    "revision": "a" * 40,
                    "artifact_id": "model.gguf",
                },
                "recommendation_status": "compatible",
                "candidates": [
                    {
                        "manifest_sequence": 3,
                        "manifest_sha256": "b" * 64,
                        "runtime_id": "runtime.test",
                        "version": "1.2.3",
                        "target": ["darwin", "arm64", "metal", "macos-arm64"],
                        "candidate_fingerprint": "a" * 64,
                        "installable": True,
                        "inference_adapter_available": True,
                    }
                ],
            }

        with patch(
            "api.native_inference.inspect_managed_model_runtime_compatibility",
            new_callable=AsyncMock,
            side_effect=compatibility,
        ):
            response = self.client.post(
                "/api/v1/native-inference/runtime-consent/review",
                params={
                    "model_id": "org/model",
                    "task": "text_generation",
                    "source_kind": "hugging_face",
                    "revision": "a" * 40,
                    "artifact_id": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body["candidates"]), 1)
        self.assertTrue(body["candidates"][0]["installable"])
        self.assertEqual(
            body["source_identity"],
            {
                "source_kind": "hugging_face",
                "model_id": "org/model",
                "revision": "a" * 40,
                "artifact_id": "model.gguf",
            },
        )

    def test_source_aware_review_never_returns_compatible_but_non_installable_candidate(
        self,
    ):
        with patch(
            "api.native_inference.inspect_managed_model_runtime_compatibility",
            new_callable=AsyncMock,
            return_value={
                "source_identity": {
                    "source_kind": "hugging_face",
                    "revision": "a" * 40,
                    "artifact_id": "model.gguf",
                },
                "recommendation_status": "compatible",
                "candidates": [
                    {
                        "manifest_sequence": 3,
                        "manifest_sha256": "b" * 64,
                        "runtime_id": "runtime.test",
                        "version": "1.2.3",
                        "target": ["darwin", "arm64", "metal", "macos-arm64"],
                        "candidate_fingerprint": "a" * 64,
                        "installable": False,
                        "inference_adapter_available": True,
                    }
                ],
            },
        ):
            response = self.client.post(
                "/api/v1/native-inference/runtime-consent/review",
                params={
                    "model_id": "org/model",
                    "source_kind": "hugging_face",
                    "revision": "a" * 40,
                    "artifact_id": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["candidates"], [])

    def test_source_aware_review_rejects_candidate_from_different_signed_manifest(self):
        with patch(
            "api.native_inference.inspect_managed_model_runtime_compatibility",
            new_callable=AsyncMock,
            return_value={
                "source_identity": {
                    "source_kind": "hugging_face",
                    "revision": "a" * 40,
                    "artifact_id": "model.gguf",
                },
                "recommendation_status": "compatible",
                "candidates": [
                    {
                        "manifest_sequence": 4,
                        "manifest_sha256": "f" * 64,
                        "runtime_id": "runtime.test",
                        "version": "1.2.3",
                        "target": ["darwin", "arm64", "metal", "macos-arm64"],
                        "candidate_fingerprint": "a" * 64,
                        "installable": True,
                        "inference_adapter_available": True,
                    }
                ],
            },
        ):
            response = self.client.post(
                "/api/v1/native-inference/runtime-consent/review",
                params={
                    "model_id": "org/model",
                    "source_kind": "hugging_face",
                    "revision": "a" * 40,
                    "artifact_id": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["candidates"], [])

    def test_source_scoped_approval_rechecks_compatibility_before_consuming_consent(
        self,
    ):
        exact_source = {
            "source_kind": "hugging_face",
            "revision": "a" * 40,
            "artifact_id": "model.gguf",
        }
        compatible = {
            "source_identity": exact_source,
            "recommendation_status": "compatible",
            "candidates": [
                {
                    "manifest_sequence": 3,
                    "manifest_sha256": "b" * 64,
                    "runtime_id": "runtime.test",
                    "version": "1.2.3",
                    "target": ["darwin", "arm64", "metal", "macos-arm64"],
                    "candidate_fingerprint": "a" * 64,
                    "installable": True,
                    "inference_adapter_available": True,
                }
            ],
        }
        with patch(
            "api.native_inference.inspect_managed_model_runtime_compatibility",
            new_callable=AsyncMock,
            return_value=compatible,
        ) as inspect_compatibility:
            review = self.client.post(
                "/api/v1/native-inference/runtime-consent/review",
                params={
                    "model_id": "org/model",
                    "source_kind": "hugging_face",
                    "revision": exact_source["revision"],
                    "artifact_id": exact_source["artifact_id"],
                },
            )
            self.assertEqual(review.status_code, 200)
            review_id = review.json()["candidates"][0]["review_id"]

            inspect_compatibility.return_value = {
                "source_identity": exact_source,
                "recommendation_status": "compatible",
                "candidates": [],
            }
            decision = self.client.post(
                "/api/v1/native-inference/runtime-consent/decisions",
                json={"review_id": review_id, "action": "approve"},
            )

        self.assertEqual(decision.status_code, 200)
        self.assertEqual(decision.json()["status"], "review_required")
        self.assertEqual(self.provider.install_calls, [])
        self.assertFalse(
            (
                Path(self.temp.name)
                / "runtime-security"
                / "runtime-consent-decisions.json"
            ).exists()
        )

    def test_source_aware_review_rejects_source_identity_drift(self):
        with patch(
            "api.native_inference.inspect_managed_model_runtime_compatibility",
            new_callable=AsyncMock,
            return_value={
                "source_identity": {
                    "source_kind": "hugging_face",
                    "revision": "b" * 40,
                    "artifact_id": "model.gguf",
                },
                "candidates": [],
            },
        ):
            response = self.client.post(
                "/api/v1/native-inference/runtime-consent/review",
                params={
                    "model_id": "org/model",
                    "source_kind": "hugging_face",
                    "revision": "a" * 40,
                    "artifact_id": "model.gguf",
                },
            )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "MODEL_SOURCE_IDENTITY_CHANGED",
        )

    def test_model_specific_review_returns_no_install_cta_for_nonmatching_profile(self):
        self.provider.inspect_model_compatibility = AsyncMock(
            return_value={
                "candidates": [],
                "installable": False,
                "compatibility": "no_compatible_runtime",
                "reason_code": "NO_RUNTIME_CANDIDATES",
            }
        )
        with patch(
            "api.native_inference.list_managed_gguf_models",
            new_callable=AsyncMock,
            return_value={
                "models": [
                    {
                        "model_id": "model.gguf",
                        "path": "/private/model.gguf",
                    }
                ]
            },
        ):
            response = self.client.post(
                "/api/v1/native-inference/runtime-consent/review",
                params={"model_id": "model.gguf", "task": "text_generation"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["candidates"], [])

    def test_review_session_expires_after_fifteen_minutes(self):
        manager = RuntimeConsentSessionManager()
        review = make_review()
        review_id = manager.create((review,))[0]["review_id"]
        manager._sessions[review_id].expires_at = datetime.now(UTC) - timedelta(
            seconds=1
        )
        self.assertIsNone(manager.take(review_id))

    def test_direct_upstream_review_exposes_wheelhouse_and_starts_install_operation(
        self,
    ):
        reviewed = direct_upstream_review()
        self.provider.current = reviewed
        review_response = self.client.post(
            "/api/v1/native-inference/runtime-consent/review?runtime_id=openvino"
        )
        self.assertEqual(review_response.status_code, 200)
        candidate = review_response.json()["candidates"][0]
        self.assertEqual(candidate["source_kind"], "direct_upstream_pypi")
        self.assertEqual(candidate["trust_status"], "pypi_release_metadata_only")
        self.assertFalse(candidate["publisher_identity_verified"])
        self.assertFalse(candidate["signed_candidate_bound"])
        self.assertEqual(candidate["installation_status"], "not_installed")
        self.assertTrue(candidate["installable"])
        self.assertIsNone(candidate["package_sha256"])
        self.assertIsNone(candidate["artifact_url"])
        self.assertEqual(len(candidate["package_artifacts"]), 3)

        app_state_root = Path(self.temp.name) / "app-state"
        app_state_root.mkdir(mode=0o700)
        with patch(
            "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
            return_value=ManagedInferenceStorage(
                app_state_root=app_state_root,
                runtime_root=Path(self.temp.name) / "runtimes",
                model_root=Path(self.temp.name) / "models",
            ),
        ):
            decision_response = self.client.post(
                "/api/v1/native-inference/runtime-consent/decisions",
                json={
                    "review_id": candidate["review_id"],
                    "action": "approve",
                    "explicit_update_approval": False,
                },
            )
        self.assertEqual(decision_response.status_code, 202)
        self.assertEqual(decision_response.json()["status"], "installing")
        self.assertFalse(decision_response.json()["download_started"])
        operation_id = decision_response.json()["operation_id"]
        for _ in range(100):
            operation = self.client.get(
                f"/api/v1/native-inference/runtime-consent/operations/{operation_id}"
            ).json()["operation"]
            if operation["status"] in {"completed", "failed", "cancelled"}:
                break
            time.sleep(0.01)
        self.assertEqual(operation["status"], "completed")
        self.assertEqual(len(self.provider.install_calls), 1)

    def test_mlx_lm_direct_upstream_install_operation_accepts_metal_package_inventory(
        self,
    ):
        self.provider.current = mlx_lm_direct_upstream_review()
        review_response = self.client.post(
            "/api/v1/native-inference/runtime-consent/review?runtime_id=mlx-lm"
        )
        self.assertEqual(review_response.status_code, 200)
        candidate = review_response.json()["candidates"][0]
        self.assertEqual(candidate["runtime_id"], "mlx-lm")
        self.assertEqual(
            candidate["target"], ["darwin", "arm64", "metal", "macos-arm64"]
        )
        self.assertTrue(candidate["installable"])
        self.assertEqual(len(candidate["package_artifacts"]), 1)

        app_state_root = Path(self.temp.name) / "mlx-app-state"
        app_state_root.mkdir(mode=0o700)
        with patch(
            "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
            return_value=ManagedInferenceStorage(
                app_state_root=app_state_root,
                runtime_root=Path(self.temp.name) / "mlx-runtimes",
                model_root=Path(self.temp.name) / "mlx-models",
            ),
        ):
            decision_response = self.client.post(
                "/api/v1/native-inference/runtime-consent/decisions",
                json={
                    "review_id": candidate["review_id"],
                    "action": "approve",
                    "explicit_update_approval": False,
                },
            )
        self.assertEqual(decision_response.status_code, 202)
        operation_id = decision_response.json()["operation_id"]
        for _ in range(100):
            operation = self.client.get(
                f"/api/v1/native-inference/runtime-consent/operations/{operation_id}"
            ).json()["operation"]
            if operation["status"] in {"completed", "failed", "cancelled"}:
                break
            time.sleep(0.01)
        self.assertEqual(operation["status"], "completed")
        self.assertEqual(operation["result"]["runtime_id"], "mlx-lm")
        self.assertEqual(len(self.provider.install_calls), 1)

    def test_offline_bundle_review_and_approval_bind_exact_archive_provenance(self):
        self.provider.current = diffusers_offline_bundle_review()
        review_response = self.client.post(
            "/api/v1/native-inference/runtime-consent/diffusers-offline-bundle-review",
            json={
                "archive_path": "/selected/diffusers-release.zip",
                "archive_sha256": "2" * 64,
            },
        )
        self.assertEqual(review_response.status_code, 200)
        candidate = review_response.json()["candidates"][0]
        self.assertEqual(candidate["source_kind"], "offline_bundle")
        self.assertEqual(candidate["bundle_fingerprint"], "1" * 64)
        self.assertEqual(candidate["archive_sha256"], "2" * 64)
        self.assertEqual(candidate["archive_size_bytes"], 2048)
        self.assertEqual(candidate["python_version"], "3.14")
        self.assertEqual(candidate["trust_status"], "bundle_integrity_verified_only")
        self.assertEqual(candidate["security_review_status"], "not_approved")
        self.assertEqual(candidate["execution_isolation_status"], "preflight_required")
        self.assertFalse(candidate["publisher_identity_verified"])
        self.assertFalse(candidate["signed_candidate_bound"])
        self.assertFalse(candidate["installable"])
        self.assertFalse(candidate["approval_ready"])
        self.assertEqual(
            self.provider.offline_review_request,
            ("/selected/diffusers-release.zip", "2" * 64),
        )

        decision_response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={
                "review_id": candidate["review_id"],
                "action": "approve",
            },
        )
        self.assertEqual(decision_response.status_code, 422)
        self.assertEqual(
            decision_response.json()["detail"]["code"],
            "DIFFUSERS_OFFLINE_SECURITY_REVIEW_REQUIRED",
        )
        self.assertEqual(self.provider.install_calls, [])
        self.assertFalse(
            (
                Path(self.temp.name)
                / "runtime-security"
                / "runtime-consent-decisions.json"
            ).exists()
        )

    def test_diffusers_direct_upstream_install_accepts_four_package_inventory(self):
        self.provider.current = diffusers_direct_upstream_review()
        review_response = self.client.post(
            "/api/v1/native-inference/runtime-consent/review?runtime_id=diffusers"
        )
        self.assertEqual(review_response.status_code, 200)
        candidate = review_response.json()["candidates"][0]
        self.assertEqual(candidate["runtime_id"], "diffusers")
        self.assertEqual(candidate["version"], "0.43.0")
        self.assertTrue(candidate["installable"])
        self.assertEqual(len(candidate["package_artifacts"]), 4)
        self.assertFalse(candidate["publisher_identity_verified"])

        app_state_root = Path(self.temp.name) / "diffusers-app-state"
        app_state_root.mkdir(mode=0o700)
        with patch(
            "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
            return_value=ManagedInferenceStorage(
                app_state_root=app_state_root,
                runtime_root=Path(self.temp.name) / "diffusers-runtimes",
                model_root=Path(self.temp.name) / "diffusers-models",
            ),
        ):
            decision_response = self.client.post(
                "/api/v1/native-inference/runtime-consent/decisions",
                json={
                    "review_id": candidate["review_id"],
                    "action": "approve",
                    "explicit_update_approval": False,
                },
            )
        self.assertEqual(decision_response.status_code, 202)
        operation_id = decision_response.json()["operation_id"]
        for _ in range(100):
            operation = self.client.get(
                f"/api/v1/native-inference/runtime-consent/operations/{operation_id}"
            ).json()["operation"]
            if operation["status"] in {"completed", "failed", "cancelled"}:
                break
            time.sleep(0.01)
        self.assertEqual(operation["status"], "completed")
        self.assertTrue(operation["result"]["download_started"])
        self.assertEqual(operation["result"]["runtime_id"], "diffusers")
        self.assertEqual(
            set(operation["result"]["installed_packages"][0]["packages"]),
            {"torch", "diffusers", "transformers", "accelerate"},
        )
        self.assertEqual(len(self.provider.install_calls), 1)

    def test_direct_upstream_install_click_is_explicit_update_consent(self):
        reviewed = direct_upstream_review(installed_version="2026.3.0")
        self.provider.current = reviewed
        review_response = self.client.post(
            "/api/v1/native-inference/runtime-consent/review?runtime_id=openvino"
        )
        self.assertEqual(review_response.status_code, 200)
        candidate = review_response.json()["candidates"][0]
        self.assertTrue(candidate["is_update"])
        app_state_root = Path(self.temp.name) / "app-state"
        app_state_root.mkdir(mode=0o700)
        with patch(
            "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
            return_value=ManagedInferenceStorage(
                app_state_root=app_state_root,
                runtime_root=Path(self.temp.name) / "runtimes",
                model_root=Path(self.temp.name) / "models",
            ),
        ):
            decision_response = self.client.post(
                "/api/v1/native-inference/runtime-consent/decisions",
                json={
                    "review_id": candidate["review_id"],
                    "action": "approve",
                    "explicit_update_approval": False,
                },
            )
        self.assertEqual(decision_response.status_code, 202)
        self.assertTrue(decision_response.json()["explicit_update_approval"])
        self.assertEqual(decision_response.json()["installed_version"], "2026.3.0")
        operation_id = decision_response.json()["operation_id"]
        for _ in range(100):
            operation = self.client.get(
                f"/api/v1/native-inference/runtime-consent/operations/{operation_id}"
            ).json()["operation"]
            if operation["status"] in {"completed", "failed", "cancelled"}:
                break
            time.sleep(0.01)
        self.assertEqual(operation["status"], "completed")
        self.assertEqual(len(self.provider.install_calls), 1)

    def test_review_requires_provider_and_returns_only_non_installing_candidate(self):
        review_id = self.review_id()
        self.assertEqual(len(review_id), 32)

    def test_approval_starts_durable_operation_after_candidate_revalidation(self):
        review_id = self.review_id()
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={"review_id": review_id, "action": "approve"},
        )
        self.assertEqual(response.status_code, 202)
        body = response.json()
        self.assertEqual(body["status"], "installing")
        self.assertTrue(body["operation_started"])
        self.assertFalse(body["download_started"])
        self.assertFalse(body["install_started"])
        self.assertFalse(body["activation_started"])
        operation_id = body["operation_id"]
        self.assertRegex(operation_id, r"^[0-9a-f-]{36}$")
        for _ in range(100):
            operation = self.client.get(
                f"/api/v1/native-inference/runtime-consent/operations/{operation_id}"
            ).json()["operation"]
            if operation["status"] in {"completed", "failed", "cancelled"}:
                break
            time.sleep(0.01)
        self.assertEqual(operation["status"], "completed")
        self.assertEqual(operation["result"]["status"], "installed")
        self.assertEqual(
            operation["result"]["installed_packages"],
            [{"runtime_id": "runtime.test", "version": "1.2.3"}],
        )
        self.assertEqual(len(self.provider.install_calls), 1)
        self.assertTrue(
            (
                Path(self.temp.name)
                / "runtime-security"
                / "runtime-consent-decisions.json"
            ).is_file()
        )
        latest = self.client.get("/api/v1/native-inference/runtime-consent/operations")
        self.assertEqual(latest.status_code, 200)
        self.assertEqual(latest.json()["operation"]["operation_id"], operation_id)
        replay = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={"review_id": review_id, "action": "approve"},
        )
        self.assertEqual(replay.status_code, 409)

    def test_decline_never_starts_download_or_install(self):
        review_id = self.review_id()
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={"review_id": review_id, "action": "decline"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "decline")
        self.assertFalse(response.json()["download_started"])
        self.assertFalse(response.json()["install_started"])
        self.assertEqual(self.provider.install_calls, [])

    def test_candidate_drift_returns_review_required(self):
        review_id = self.review_id()
        self.provider.current = make_review(fingerprint="e" * 64)
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={"review_id": review_id, "action": "approve"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "review_required")
        self.assertFalse(
            (
                Path(self.temp.name)
                / "runtime-security"
                / "runtime-consent-decisions.json"
            ).exists()
        )

    def test_removed_candidate_returns_review_required(self):
        review_id = self.review_id()
        self.provider.current = None
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={"review_id": review_id, "action": "approve"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "review_required")

    def test_installed_baseline_drift_requires_new_review(self):
        self.provider.current = make_review(version="2.0.0", installed_version="1.2.3")
        review_id = self.review_id()
        self.provider.current = make_review(version="2.0.0", installed_version="1.5.0")
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={
                "review_id": review_id,
                "action": "approve",
                "explicit_update_approval": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "review_required")
        self.assertFalse(
            (
                Path(self.temp.name)
                / "runtime-security"
                / "runtime-consent-decisions.json"
            ).exists()
        )

    def test_update_approval_requires_explicit_second_flag(self):
        self.provider.current = make_review(version="2.0.0", installed_version="1.2.3")
        review_id = self.review_id()
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={"review_id": review_id, "action": "approve"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"], "EXPLICIT_UPDATE_APPROVAL_REQUIRED"
        )

    def test_update_approval_is_accepted_only_with_explicit_flag(self):
        self.provider.current = make_review(version="2.0.0", installed_version="1.2.3")
        review_id = self.review_id()
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={
                "review_id": review_id,
                "action": "approve",
                "explicit_update_approval": True,
            },
        )
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()["status"], "installing")
        self.assertTrue(response.json()["explicit_update_approval"])
        self.assertEqual(response.json()["installed_version"], "1.2.3")

    def test_expired_or_unknown_review_session_is_rejected(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={"review_id": "f" * 32, "action": "approve"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"], "RUNTIME_CONSENT_REVIEW_EXPIRED"
        )

    def test_update_approval_flag_requires_strict_boolean(self):
        review_id = self.review_id()
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={
                "review_id": review_id,
                "action": "approve",
                "explicit_update_approval": 1,
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_unknown_fields_are_rejected(self):
        review_id = self.review_id()
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={
                "review_id": review_id,
                "action": "approve",
                "package_url": "https://evil.test/x",
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_extension_review_fails_closed_without_descriptor_release_trust(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/extension-review",
            json={
                "root_descriptor_id": "acme.runtime.v1",
                "descriptors": [
                    {
                        "payload_base64url": "e30",
                        "signature": {
                            "algorithm": "Ed25519",
                            "key_id": "release-key",
                            "signature": "A" * 86,
                        },
                    }
                ],
            },
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_EXTENSION_UMRMP_BRIDGE_UNAVAILABLE",
        )

    def test_comfyui_unsigned_bundle_review_route_is_registered(self):
        paths = set(self.app.openapi()["paths"])
        self.assertIn(
            "/api/v1/native-inference/runtime-consent/comfyui-unsigned-offline-bundle-review",
            paths,
        )

    def test_missing_provider_fails_closed(self):
        del self.app.state.runtime_consent_candidate_provider
        response = self.client.post("/api/v1/native-inference/runtime-consent/review")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"], "RUNTIME_CANDIDATE_REVIEW_UNAVAILABLE"
        )


if __name__ == "__main__":
    unittest.main()
