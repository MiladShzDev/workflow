import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.runtime_consent_workflow import (
    RuntimeConsentIdentity,
    RuntimeConsentReview,
)
from api.local_client_auth import require_local_desktop_client
from api.runtime_consent import RuntimeConsentSessionManager, router


def make_review(*, fingerprint="a" * 64, version="1.2.3", installed_version=None):
    return RuntimeConsentReview(
        identity=RuntimeConsentIdentity(
            manifest_sequence=3,
            manifest_sha256="b" * 64,
            candidate_fingerprint=fingerprint,
            runtime_id="runtime.test",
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

    async def install_approved(self, decision_id):
        from types import SimpleNamespace
        self.install_calls.append(decision_id)
        return (SimpleNamespace(runtime_id="runtime.test", version="1.2.3"),)


class RuntimeConsentApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.provider = FakeCandidateProvider()
        self.app.state.runtime_consent_candidate_provider = self.provider
        self.client = TestClient(self.app)
        self.storage_patch = patch(
            "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
            return_value=type("Storage", (), {"app_state_root": Path(self.temp.name)})(),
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
        return body["candidates"][0]["review_id"]

    def test_main_app_registers_consent_routes_without_legacy_install_routes(self):
        from main import app

        paths = set(app.openapi()["paths"])
        self.assertIn("/api/v1/native-inference/runtime-consent/review", paths)
        self.assertIn("/api/v1/native-inference/runtime-consent/decisions", paths)
        self.assertNotIn("/api/v1/native-inference/runtime-catalog/check", paths)
        self.assertNotIn("/api/v1/native-inference/runtime/install", paths)

    def test_review_session_expires_after_fifteen_minutes(self):
        manager = RuntimeConsentSessionManager()
        review = make_review()
        review_id = manager.create((review,))[0]["review_id"]
        manager._sessions[review_id].expires_at = datetime.now(UTC) - timedelta(seconds=1)
        self.assertIsNone(manager.take(review_id))

    def test_review_requires_provider_and_returns_only_non_installing_candidate(self):
        review_id = self.review_id()
        self.assertEqual(len(review_id), 32)

    def test_approval_automatically_installs_only_after_candidate_revalidation(self):
        review_id = self.review_id()
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={"review_id": review_id, "action": "approve"},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "installed")
        self.assertTrue(body["download_started"])
        self.assertTrue(body["install_started"])
        self.assertFalse(body["activation_started"])
        self.assertEqual(body["installed_packages"], [
            {"runtime_id": "runtime.test", "version": "1.2.3"}
        ])
        self.assertEqual(len(self.provider.install_calls), 1)
        self.assertTrue((Path(self.temp.name) / "runtime-security" / "runtime-consent-decisions.json").is_file())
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
        self.assertFalse((Path(self.temp.name) / "runtime-security" / "runtime-consent-decisions.json").exists())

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
        self.assertFalse((Path(self.temp.name) / "runtime-security" / "runtime-consent-decisions.json").exists())

    def test_update_approval_requires_explicit_second_flag(self):
        self.provider.current = make_review(version="2.0.0", installed_version="1.2.3")
        review_id = self.review_id()
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={"review_id": review_id, "action": "approve"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "EXPLICIT_UPDATE_APPROVAL_REQUIRED")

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
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["explicit_update_approval"])
        self.assertEqual(response.json()["installed_version"], "1.2.3")

    def test_expired_or_unknown_review_session_is_rejected(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-consent/decisions",
            json={"review_id": "f" * 32, "action": "approve"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CONSENT_REVIEW_EXPIRED")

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
            json={"review_id": review_id, "action": "approve", "package_url": "https://evil.test/x"},
        )
        self.assertEqual(response.status_code, 422)

    def test_missing_provider_fails_closed(self):
        del self.app.state.runtime_consent_candidate_provider
        response = self.client.post("/api/v1/native-inference/runtime-consent/review")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "RUNTIME_CANDIDATE_REVIEW_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
