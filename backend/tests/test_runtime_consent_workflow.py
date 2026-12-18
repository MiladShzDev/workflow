import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import PropertyMock, patch

from agent.inference.diffusers_offline_bundle_candidate import (
    DiffusersOfflineRuntimeCandidate,
)
from agent.inference.openvino_pypi_acquisition import (
    OPENVINO_PYPI_VERSIONS,
    OpenVinoPyPiReleaseSet,
    OpenVinoPyPiWheel,
)
from agent.inference.openvino_runtime_candidate import OpenVinoDirectUpstreamCandidate
from agent.inference.runtime_consent_workflow import (
    RuntimeConsentDecisionStore,
    RuntimeConsentIdentity,
    RuntimeConsentReview,
    RuntimeConsentWorkflowError,
)


def identity(*, fingerprint="a" * 64, version="1.2.3"):
    return RuntimeConsentIdentity(
        manifest_sequence=7,
        manifest_sha256="b" * 64,
        candidate_fingerprint=fingerprint,
        runtime_id="runtime.test",
        version=version,
        target=("darwin", "arm64", "metal", "macos-arm64"),
    )


def review(*, fingerprint="a" * 64, version="1.2.3", installed_version=None):
    return RuntimeConsentReview(
        identity=identity(fingerprint=fingerprint, version=version),
        package_size_bytes=1024,
        package_sha256="c" * 64,
        artifact_url="https://downloads.example.test/runtime.zip",
        license_id="apache-2.0",
        source_url="https://github.com/example/runtime",
        source_revision="d" * 40,
        provenance_url="https://github.com/example/runtime/attestations",
        dependency_ids=("dependency.test@1.0.0",),
        review_metadata_complete=True,
        is_update=installed_version is not None and installed_version != version,
        installed_version=installed_version,
    )


def direct_upstream_review(*, installed_version=None):
    wheels = tuple(
        OpenVinoPyPiWheel(
            project=project,
            version=version,
            filename=f"{project}-{version}-cp311-cp311-macosx_14_0_arm64.whl",
            url=f"https://files.pythonhosted.org/packages/test/{project}-{version}-cp311-cp311-macosx_14_0_arm64.whl",
            size_bytes=100 + index,
            sha256=chr(ord("a") + index) * 64,
            requires_python=">=3.11",
            requires_dist=(),
        )
        for index, (project, version) in enumerate(OPENVINO_PYPI_VERSIONS.items())
    )
    release_set = OpenVinoPyPiReleaseSet(
        python_version="3.11",
        wheels=wheels,
        wheelhouse_fingerprint="d" * 64,
    )
    candidate = OpenVinoDirectUpstreamCandidate(
        python_version="3.11",
        wheelhouse_id=release_set.wheelhouse_fingerprint,
        packages=tuple(
            (wheel.project, wheel.version, wheel.size_bytes, wheel.sha256)
            for wheel in wheels
        ),
        candidate_fingerprint="e" * 64,
    )
    return RuntimeConsentReview.from_openvino_direct_candidate(
        candidate,
        release_set,
        installed_version=installed_version,
    )


class RuntimeConsentDecisionStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "app-state"
        self.root.mkdir()
        self.store = RuntimeConsentDecisionStore(self.root)
        self.now = datetime(2026, 11, 21, 12, 0, tzinfo=UTC)

    def decide(self, action, *, candidate=None, current=None, explicit_update_approval=False):
        candidate = candidate or review()
        current = current or candidate
        return self.store.decide(
            reviewed=candidate,
            current=current,
            submitted_identity=candidate.identity,
            action=action,
            explicit_update_approval=explicit_update_approval,
            now=self.now,
        )

    def test_direct_upstream_review_preserves_per_wheel_metadata_without_fake_archive_digest(self):
        reviewed = direct_upstream_review()
        self.assertEqual(reviewed.identity.source_kind, "direct_upstream_pypi")
        self.assertIsNone(reviewed.identity.manifest_sequence)
        self.assertIsNone(reviewed.identity.manifest_sha256)
        self.assertIsNone(reviewed.package_sha256)
        self.assertIsNone(reviewed.artifact_url)
        self.assertFalse(reviewed.review_metadata_complete)
        self.assertEqual(len(reviewed.package_artifacts), 3)
        self.assertTrue(all(
            item.digest_source == "pypi_release_metadata_unverified"
            for item in reviewed.package_artifacts
        ))

    def test_direct_upstream_review_is_approvable_when_exact_wheelhouse_is_complete(self):
        reviewed = direct_upstream_review()
        self.assertTrue(reviewed.approval_ready)
        decision = self.store.decide(
            reviewed=reviewed,
            current=reviewed,
            submitted_identity=reviewed.identity,
            action="approve",
            now=self.now,
        )
        self.assertEqual(decision.action, "approve")
        self.assertEqual(decision.identity.source_kind, "direct_upstream_pypi")
        self.assertIsNone(decision.identity.manifest_sequence)
        self.assertIsNone(decision.identity.manifest_sha256)

    def test_construction_is_read_only_and_decision_creates_only_private_security_state(self):
        self.assertFalse(self.store.path.parent.exists())
        decision = self.decide("approve")
        self.assertEqual(decision.action, "approve")
        self.assertTrue(self.store.path.is_file())
        self.assertEqual(self.store.path.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o600)
        self.assertFalse((self.root / "runtimes").exists())

    def test_decision_survives_store_reconstruction(self):
        decision = self.decide("approve")
        reopened = RuntimeConsentDecisionStore(self.root)
        restored = reopened.get(decision.decision_id, now=self.now + timedelta(seconds=1))
        self.assertIsNotNone(restored)
        self.assertEqual(restored.identity, decision.identity)
        self.assertEqual(restored.action, "approve")

    def test_approval_is_bound_to_exact_candidate_and_single_use(self):
        decision = self.decide("approve")
        consumed = self.store.consume_approval(
            decision.decision_id, identity=identity(), now=self.now + timedelta(seconds=1)
        )
        self.assertIsNotNone(consumed)
        self.assertTrue(consumed.consumed)
        self.assertIsNone(self.store.consume_approval(
            decision.decision_id, identity=identity(), now=self.now + timedelta(seconds=2)
        ))

    def test_candidate_drift_requires_new_review_without_persisting_approval(self):
        changed = review(fingerprint="e" * 64)
        decision = self.decide("approve", current=changed)
        self.assertEqual(decision.action, "review_required")
        self.assertFalse(self.store.path.exists())

    def test_update_baseline_drift_requires_new_review(self):
        reviewed = review(version="2.0.0", installed_version="1.2.3")
        changed_baseline = review(version="2.0.0", installed_version="1.5.0")
        decision = self.store.decide(
            reviewed=reviewed,
            current=changed_baseline,
            submitted_identity=reviewed.identity,
            action="approve",
            explicit_update_approval=True,
            now=self.now,
        )
        self.assertEqual(decision.action, "review_required")
        self.assertFalse(self.store.path.exists())

    def test_candidate_removed_from_current_catalog_requires_new_review(self):
        candidate = review()
        decision = self.store.decide(
            reviewed=candidate,
            current=None,
            submitted_identity=candidate.identity,
            action="approve",
            now=self.now,
        )
        self.assertEqual(decision.action, "review_required")
        self.assertFalse(self.store.path.exists())

    def test_decline_and_defer_are_explicit_non_approval_decisions(self):
        declined = self.decide("decline")
        deferred = self.decide("defer")
        self.assertEqual(declined.action, "decline")
        self.assertEqual(deferred.action, "defer")
        self.assertIsNone(self.store.consume_approval(
            declined.decision_id, identity=identity(), now=self.now
        ))
        self.assertIsNone(self.store.consume_approval(
            deferred.decision_id, identity=identity(), now=self.now
        ))
        self.assertFalse((self.root / "runtimes").exists())

    def test_expired_approval_cannot_be_consumed(self):
        decision = self.decide("approve")
        expired = self.store.get(
            decision.decision_id, now=self.now + timedelta(minutes=16)
        )
        self.assertEqual(expired.action, "expired")
        self.assertIsNone(self.store.consume_approval(
            decision.decision_id, identity=identity(), now=self.now + timedelta(minutes=16)
        ))

    def test_update_requires_separate_explicit_approval(self):
        update = review(version="2.0.0", installed_version="1.2.3")
        with self.assertRaisesRegex(RuntimeConsentWorkflowError, "explicit_update_approval_required"):
            self.decide("approve", candidate=update)
        approved = self.decide(
            "approve", candidate=update, explicit_update_approval=True
        )
        self.assertTrue(approved.explicit_update_approval)
        self.assertEqual(approved.installed_version, "1.2.3")

    def test_update_approval_consumption_requires_same_installed_baseline(self):
        update = review(version="2.0.0", installed_version="1.2.3")
        decision = self.decide(
            "approve", candidate=update, explicit_update_approval=True
        )
        self.assertIsNone(self.store.consume_approval(
            decision.decision_id,
            identity=update.identity,
            installed_version="1.5.0",
            now=self.now + timedelta(seconds=1),
        ))
        consumed = self.store.consume_approval(
            decision.decision_id,
            identity=update.identity,
            installed_version="1.2.3",
            now=self.now + timedelta(seconds=2),
        )
        self.assertIsNotNone(consumed)
        self.assertEqual(consumed.installed_version, "1.2.3")

    def test_update_flag_is_rejected_for_initial_install(self):
        with self.assertRaisesRegex(RuntimeConsentWorkflowError, "unexpected_update_approval_flag"):
            self.decide("approve", explicit_update_approval=True)

    def test_store_rejects_symlinked_state_file(self):
        decision = self.decide("defer")
        self.store.path.unlink()
        target = self.root / "elsewhere.json"
        target.write_text("{}", encoding="utf-8")
        self.store.path.symlink_to(target)
        with self.assertRaisesRegex(RuntimeConsentWorkflowError, "runtime_consent_store_symlink_forbidden"):
            self.store.get(decision.decision_id)

    def test_store_rejects_symlinked_app_state_root(self):
        alternate = Path(self.temp.name) / "alternate"
        alternate.mkdir()
        linked_root = Path(self.temp.name) / "linked-root"
        linked_root.symlink_to(alternate, target_is_directory=True)
        with self.assertRaisesRegex(RuntimeConsentWorkflowError, "unsafe_app_state_root"):
            RuntimeConsentDecisionStore(linked_root)

    def test_ttl_is_bounded(self):
        with self.assertRaisesRegex(RuntimeConsentWorkflowError, "invalid_runtime_consent_ttl"):
            RuntimeConsentDecisionStore(self.root, ttl=timedelta(days=1))


class DirectUpstreamRuntimeConsentIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "app-state"
        self.root.mkdir()
        self.now = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)

    @staticmethod
    def candidate():
        return OpenVinoDirectUpstreamCandidate(
            python_version="3.11",
            wheelhouse_id="d" * 64,
            packages=(
                ("openvino", "2026.4.1", 100, "a" * 64),
                ("openvino-genai", "2026.4.1.0", 200, "b" * 64),
                ("openvino-tokenizers", "2026.4.1.0", 300, "c" * 64),
            ),
            candidate_fingerprint="e" * 64,
        )

    def test_direct_upstream_identity_does_not_fabricate_manifest_fields(self):
        identity_value = RuntimeConsentIdentity.from_openvino_direct_candidate(
            self.candidate()
        )
        document = identity_value.to_document()
        self.assertEqual(identity_value.source_kind, "direct_upstream_pypi")
        self.assertIsNone(identity_value.manifest_sequence)
        self.assertIsNone(identity_value.manifest_sha256)
        self.assertNotIn("manifest_sequence", document)
        self.assertNotIn("manifest_sha256", document)
        self.assertEqual(document["wheelhouse_fingerprint"], "d" * 64)
        self.assertEqual(document["upstream_source"], "https://pypi.org")

    def test_diffusers_pypi_approval_stays_closed_until_xpc_acceptance(self):
        identity_value = RuntimeConsentIdentity(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint="e" * 64,
            runtime_id="diffusers",
            version="0.43.0",
            target=("darwin", "arm64", "metal", "macos-arm64"),
            source_kind="direct_upstream_pypi",
            upstream_source="https://pypi.org",
            wheelhouse_fingerprint="d" * 64,
            python_version="3.14",
        )
        reviewed = RuntimeConsentReview(
            identity=identity_value,
            package_size_bytes=4096,
            package_sha256=None,
            artifact_url=None,
            license_id="Apache-2.0",
            source_url="https://pypi.org",
            source_revision="",
            provenance_url="",
            dependency_ids=(),
            review_metadata_complete=False,
            is_update=False,
            installed_version=None,
            package_artifacts=(),
        )
        self.assertFalse(reviewed.approval_ready)
        store = RuntimeConsentDecisionStore(self.root)
        with self.assertRaisesRegex(
            RuntimeConsentWorkflowError,
            "runtime_candidate_review_metadata_incomplete",
        ):
            store.decide(
                reviewed=reviewed,
                current=reviewed,
                submitted_identity=identity_value,
                action="approve",
                now=self.now,
            )

    def test_direct_upstream_decline_round_trips_and_cannot_be_consumed_as_approval(self):
        reviewed = direct_upstream_review()
        identity_value = reviewed.identity
        store = RuntimeConsentDecisionStore(self.root)
        decision = store.decide(
            reviewed=reviewed,
            current=reviewed,
            submitted_identity=identity_value,
            action="decline",
            now=self.now,
        )
        reopened = RuntimeConsentDecisionStore(self.root)
        restored = reopened.get(
            decision.decision_id, now=self.now + timedelta(seconds=1)
        )
        self.assertEqual(restored.identity, identity_value)
        self.assertEqual(restored.action, "decline")
        self.assertIsNone(reopened.consume_approval(
            decision.decision_id,
            identity=identity_value,
            now=self.now + timedelta(seconds=2),
        ))

    def test_direct_upstream_identity_rejects_incomplete_package_closure(self):
        candidate = self.candidate()
        incomplete = OpenVinoDirectUpstreamCandidate(
            python_version=candidate.python_version,
            wheelhouse_id=candidate.wheelhouse_id,
            packages=candidate.packages[:-1],
            candidate_fingerprint=candidate.candidate_fingerprint,
        )
        with self.assertRaisesRegex(
            RuntimeConsentWorkflowError, "openvino_direct_upstream_candidate_invalid"
        ):
            RuntimeConsentIdentity.from_openvino_direct_candidate(incomplete)

    def test_direct_upstream_identity_rejects_manifest_substitution(self):
        candidate = self.candidate()
        identity_value = RuntimeConsentIdentity.from_openvino_direct_candidate(
            candidate
        )
        with self.assertRaisesRegex(
            RuntimeConsentWorkflowError, "invalid_runtime_consent_identity"
        ):
            RuntimeConsentIdentity(
                manifest_sequence=1,
                manifest_sha256="a" * 64,
                candidate_fingerprint=identity_value.candidate_fingerprint,
                runtime_id="openvino",
                version="2026.4.1",
                target=("darwin", "arm64", "cpu", "macos-arm64"),
                source_kind="direct_upstream_pypi",
                upstream_source="https://pypi.org",
                wheelhouse_fingerprint="d" * 64,
                python_version="3.11",
            )

    def test_direct_upstream_identity_rejects_target_substitution(self):
        with self.assertRaisesRegex(
            RuntimeConsentWorkflowError, "invalid_runtime_consent_identity"
        ):
            RuntimeConsentIdentity(
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint="e" * 64,
                runtime_id="openvino",
                version="2026.4.1",
                target=("darwin", "arm64", "metal", "macos-arm64"),
                source_kind="direct_upstream_pypi",
                upstream_source="https://pypi.org",
                wheelhouse_fingerprint="d" * 64,
                python_version="3.11",
            )


    def test_llama_cpp_release_identity_is_asset_bound_and_approval_ready(self):
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        asset = OfficialReleaseAsset(
            repository="ggml-org/llama.cpp",
            tag_name="b5000",
            release_url="https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
            name="llama-b5000-bin-macos-arm64.tar.gz",
            download_url=(
                "https://github.com/ggml-org/llama.cpp/releases/download/"
                "b5000/llama-b5000-bin-macos-arm64.tar.gz"
            ),
            size_bytes=4096,
            publisher_sha256=None,
            target_os="darwin",
            target_architecture="arm64",
        )
        reviewed = RuntimeConsentReview.from_llama_cpp_release_review(
            OfficialRuntimeReleaseReview(asset)
        )
        self.assertTrue(reviewed.approval_ready)
        self.assertEqual(reviewed.identity.source_kind, "direct_upstream_release")
        self.assertEqual(reviewed.identity.runtime_id, "llama.cpp-cli")
        self.assertIsNone(reviewed.identity.manifest_sequence)
        self.assertIsNone(reviewed.identity.manifest_sha256)
        self.assertEqual(
            reviewed.identity.to_document()["release_repository"],
            "ggml-org/llama.cpp",
        )
        self.assertFalse(reviewed.identity.to_document().get("publisher_identity_verified", False))

    def test_stable_diffusion_cpp_release_identity_is_asset_bound_and_approval_ready(self):
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        asset = OfficialReleaseAsset(
            repository="leejet/stable-diffusion.cpp",
            tag_name="b5000",
            release_url="https://github.com/leejet/stable-diffusion.cpp/releases/tag/b5000",
            name="sd-master-1-bin-Darwin-macOS-27.0-arm64.zip",
            download_url=(
                "https://github.com/leejet/stable-diffusion.cpp/releases/download/"
                "b5000/sd-master-1-bin-Darwin-macOS-27.0-arm64.zip"
            ),
            size_bytes=4096,
            publisher_sha256=None,
            target_os="darwin",
            target_architecture="arm64",
        )
        reviewed = RuntimeConsentReview.from_stable_diffusion_cpp_release_review(
            OfficialRuntimeReleaseReview(asset)
        )
        self.assertTrue(reviewed.approval_ready)
        self.assertEqual(reviewed.identity.source_kind, "direct_upstream_release")
        self.assertEqual(reviewed.identity.runtime_id, "stable-diffusion.cpp")
        self.assertIsNone(reviewed.identity.manifest_sequence)
        self.assertIsNone(reviewed.identity.manifest_sha256)
        self.assertEqual(
            reviewed.identity.to_document()["release_repository"],
            "leejet/stable-diffusion.cpp",
        )
        self.assertFalse(reviewed.identity.to_document().get("publisher_identity_verified", False))

    def test_llama_cpp_release_approval_round_trips_exact_asset_identity(self):
        from agent.inference.runtime_upstream_acquisition import OfficialReleaseAsset
        from agent.inference.runtime_upstream_candidate import (
            OfficialRuntimeReleaseReview,
        )

        asset = OfficialReleaseAsset(
            repository="ggml-org/llama.cpp",
            tag_name="b5000",
            release_url="https://github.com/ggml-org/llama.cpp/releases/tag/b5000",
            name="llama-b5000-bin-macos-arm64.tar.gz",
            download_url=(
                "https://github.com/ggml-org/llama.cpp/releases/download/"
                "b5000/llama-b5000-bin-macos-arm64.tar.gz"
            ),
            size_bytes=4096,
            publisher_sha256="a" * 64,
            target_os="darwin",
            target_architecture="arm64",
        )
        reviewed = RuntimeConsentReview.from_llama_cpp_release_review(
            OfficialRuntimeReleaseReview(asset)
        )
        store = RuntimeConsentDecisionStore(self.root)
        decision = store.decide(
            reviewed=reviewed,
            current=reviewed,
            submitted_identity=reviewed.identity,
            action="approve",
            now=self.now,
        )
        restored = RuntimeConsentDecisionStore(self.root).get(
            decision.decision_id,
            now=self.now + timedelta(seconds=1),
        )
        self.assertEqual(restored.identity, reviewed.identity)
        self.assertEqual(restored.identity.asset_name, asset.name)
        self.assertEqual(restored.identity.publisher_sha256, "a" * 64)

    def test_llama_cpp_release_identity_rejects_non_official_repository_and_target(self):
        with self.assertRaisesRegex(
            RuntimeConsentWorkflowError, "invalid_runtime_consent_identity"
        ):
            RuntimeConsentIdentity(
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint="e" * 64,
                runtime_id="llama.cpp-cli",
                version="b5000",
                target=("darwin", "arm64", "metal", "macos-arm64"),
                source_kind="direct_upstream_release",
                upstream_source="https://github.com/attacker/llama.cpp",
                release_repository="attacker/llama.cpp",
                release_tag="b5000",
                asset_name="llama-macos-arm64.tar.gz",
                asset_url=(
                    "https://github.com/attacker/llama.cpp/releases/download/"
                    "b5000/llama-macos-arm64.tar.gz"
                ),
                asset_size_bytes=4096,
            )

class DiffusersOfflineConsentWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "app-state"
        self.root.mkdir(mode=0o700)
        self.store = RuntimeConsentDecisionStore(self.root)
        self.now = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)

    @staticmethod
    def candidate(*, archive_sha256="e" * 64, candidate_fingerprint="f" * 64):
        packages = (
            ("torch", "2.15.0", 100, "a" * 64),
            ("diffusers", "0.43.0", 100, "b" * 64),
            ("transformers", "5.24.1", 100, "c" * 64),
            ("accelerate", "1.16.0", 100, "d" * 64),
        )
        return DiffusersOfflineRuntimeCandidate(
            python_version="3.14",
            bundle_fingerprint="1" * 64,
            archive_sha256=archive_sha256,
            archive_size_bytes=2048,
            packages=packages,
            candidate_fingerprint=candidate_fingerprint,
        )

    def test_offline_review_binds_archive_digest_size_and_bundle_fingerprint(self):
        candidate = self.candidate()
        reviewed = RuntimeConsentReview.from_diffusers_offline_candidate(candidate)
        identity = reviewed.identity

        self.assertFalse(reviewed.approval_ready)
        self.assertEqual(identity.source_kind, "offline_bundle")
        self.assertEqual(identity.archive_sha256, candidate.archive_sha256)
        self.assertEqual(identity.archive_size_bytes, candidate.archive_size_bytes)
        self.assertEqual(identity.bundle_fingerprint, candidate.bundle_fingerprint)
        self.assertEqual(identity.python_version, "3.14")
        self.assertIsNone(identity.manifest_sequence)
        self.assertIsNone(identity.wheelhouse_fingerprint)
        self.assertIsNone(reviewed.artifact_url)
        self.assertFalse(reviewed.review_metadata_complete)

    def test_offline_approval_is_blocked_without_security_review(self):
        reviewed = RuntimeConsentReview.from_diffusers_offline_candidate(
            self.candidate()
        )
        with self.assertRaisesRegex(
            RuntimeConsentWorkflowError,
            "diffusers_offline_security_review_required",
        ):
            self.store.decide(
                reviewed=reviewed,
                current=reviewed,
                submitted_identity=reviewed.identity,
                action="approve",
                now=self.now,
            )
        self.assertFalse(
            (self.root / "runtime-security" / "runtime-consent-decisions.json").exists()
        )

    def test_offline_approval_round_trips_and_is_single_use(self):
        reviewed = RuntimeConsentReview.from_diffusers_offline_candidate(
            self.candidate()
        )
        # Isolate durable journal semantics from the separate security gate.
        with patch.object(
            RuntimeConsentReview,
            "approval_ready",
            new_callable=PropertyMock,
            return_value=True,
        ):
            decision = self.store.decide(
                reviewed=reviewed,
                current=reviewed,
                submitted_identity=reviewed.identity,
                action="approve",
                now=self.now,
            )
        loaded = self.store.get(decision.decision_id, now=self.now)
        self.assertEqual(loaded.identity, reviewed.identity)
        self.assertEqual(loaded.identity.to_document(), reviewed.identity.to_document())

        consumed = self.store.consume_approval(
            decision.decision_id,
            identity=reviewed.identity,
            now=self.now + timedelta(seconds=1),
        )
        self.assertIsNotNone(consumed)
        self.assertTrue(consumed.consumed)
        self.assertIsNone(self.store.consume_approval(
            decision.decision_id,
            identity=reviewed.identity,
            now=self.now + timedelta(seconds=2),
        ))

    def test_replaced_archive_cannot_reuse_reviewed_approval(self):
        reviewed = RuntimeConsentReview.from_diffusers_offline_candidate(
            self.candidate()
        )
        replacement = RuntimeConsentReview.from_diffusers_offline_candidate(
            self.candidate(
                archive_sha256="9" * 64,
                candidate_fingerprint="8" * 64,
            )
        )
        decision = self.store.decide(
            reviewed=reviewed,
            current=replacement,
            submitted_identity=reviewed.identity,
            action="approve",
            now=self.now,
        )
        self.assertEqual(decision.action, "review_required")

    def test_direct_pypi_identity_rejects_offline_bundle_fields(self):
        with self.assertRaises(RuntimeConsentWorkflowError):
            RuntimeConsentIdentity(
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint="a" * 64,
                runtime_id="diffusers",
                version="0.43.0",
                target=("darwin", "arm64", "metal", "macos-arm64"),
                source_kind="direct_upstream_pypi",
                upstream_source="https://pypi.org",
                wheelhouse_fingerprint="b" * 64,
                python_version="3.14",
                bundle_fingerprint="c" * 64,
            )


if __name__ == "__main__":
    unittest.main()



class ComfyUIUnsignedConsentIdentityTests(unittest.TestCase):
    def test_unsigned_identity_is_source_commit_and_archive_bound(self):
        identity = RuntimeConsentIdentity(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint="a" * 64,
            runtime_id="comfyui",
            version="0.46.1",
            target=("darwin", "arm64", "metal", "macos-arm64"),
            source_kind="comfyui_offline_bundle",
            upstream_source="https://github.com/comfyanonymous/ComfyUI",
            upstream_commit="b" * 40,
            python_version="3.13",
            bundle_fingerprint="c" * 64,
            archive_sha256="d" * 64,
            archive_size_bytes=1024,
        )
        self.assertEqual(identity.to_document()["source_kind"], "comfyui_offline_bundle")
        self.assertEqual(identity.to_document()["upstream_commit"], "b" * 40)

    def test_unsigned_review_cannot_be_approved_before_installability_gates(self):
        identity = RuntimeConsentIdentity(
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint="a" * 64,
            runtime_id="comfyui",
            version="0.46.1",
            target=("darwin", "arm64", "metal", "macos-arm64"),
            source_kind="comfyui_offline_bundle",
            upstream_source="https://github.com/comfyanonymous/ComfyUI",
            upstream_commit="b" * 40,
            python_version="3.13",
            bundle_fingerprint="c" * 64,
            archive_sha256="d" * 64,
            archive_size_bytes=1024,
        )
        reviewed = RuntimeConsentReview(
            identity=identity,
            package_size_bytes=1024,
            package_sha256="d" * 64,
            artifact_url=None,
            license_id="NOASSERTION",
            source_url="https://github.com/comfyanonymous/ComfyUI",
            source_revision="b" * 40,
            provenance_url="https://github.com/comfyanonymous/ComfyUI/commit/" + "b" * 40,
            dependency_ids=("comfyui@0.46.1",),
            review_metadata_complete=False,
            is_update=False,
            installed_version=None,
        )
        self.assertFalse(reviewed.approval_ready)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "state"
            root.mkdir()
            store = RuntimeConsentDecisionStore(root)
            with self.assertRaisesRegex(
                RuntimeConsentWorkflowError,
                "comfyui_unsigned_bundle_installability_gates_incomplete",
            ):
                store.decide(
                    reviewed=reviewed,
                    current=reviewed,
                    submitted_identity=identity,
                    action="approve",
                )
