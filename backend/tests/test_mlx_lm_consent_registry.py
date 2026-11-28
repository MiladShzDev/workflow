import asyncio
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, patch

from agent.inference.mlx_lm_pypi_acquisition import (
    MlxLmPyPiReleaseSet,
    MlxLmPyPiWheel,
)
from agent.inference.mlx_lm_runtime_candidate import MlxLmDirectUpstreamCandidate
from agent.inference.runtime_consent_provider import (
    RuntimeConsentCandidateProvider,
    RuntimeConsentCandidateProviderError,
)
from agent.inference.runtime_consent_workflow import (
    RuntimeConsentDecisionStore,
    RuntimeConsentIdentity,
    RuntimeConsentReview,
    RuntimeConsentWorkflowError,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistryError,
    RuntimeRecord,
)


class MlxLmDirectUpstreamConsentTests(unittest.TestCase):
    def setUp(self):
        self.wheel = MlxLmPyPiWheel(
            project="mlx-lm",
            version="0.32.2",
            filename="mlx_lm-0.32.2-py3-none-any.whl",
            url="https://files.pythonhosted.org/packages/aa/bb/mlx_lm-0.32.2-py3-none-any.whl",
            size_bytes=1024,
            sha256="a" * 64,
            requires_python=">=3.11",
            requires_dist=(),
        )
        self.release_set = MlxLmPyPiReleaseSet(
            python_version="3.14",
            wheels=(self.wheel,),
            wheelhouse_fingerprint="b" * 64,
        )
        self.candidate = MlxLmDirectUpstreamCandidate(
            python_version="3.14",
            wheelhouse_id="b" * 64,
            packages=(("mlx-lm", "0.32.2", 1024, "a" * 64),),
            candidate_fingerprint="c" * 64,
        )

    def test_review_binds_exact_mlx_lm_candidate_and_metal_target(self):
        review = RuntimeConsentReview.from_mlx_lm_direct_candidate(
            self.candidate,
            self.release_set,
        )

        self.assertTrue(review.approval_ready)
        self.assertEqual(review.identity.runtime_id, "mlx-lm")
        self.assertEqual(
            review.identity.target,
            ("darwin", "arm64", "metal", "macos-arm64"),
        )
        self.assertIsNone(review.identity.manifest_sequence)
        self.assertIsNone(review.identity.manifest_sha256)
        self.assertEqual(
            review.package_artifacts[0].digest_source,
            "pypi_release_metadata_unverified",
        )

    def test_provider_includes_mlx_lm_direct_review_without_signed_manifest(self):
        review = RuntimeConsentReview.from_mlx_lm_direct_candidate(
            self.candidate,
            self.release_set,
        )
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")

        async def exercise():
            with (
                patch.object(
                    provider,
                    "_resolve_reviews",
                    side_effect=RuntimeConsentCandidateProviderError(
                        "runtime_acquisition_config_unavailable"
                    ),
                ),
                patch.object(
                    provider,
                    "_resolve_openvino_direct_review",
                    new=AsyncMock(return_value=None),
                ),
                patch.object(
                    provider,
                    "_resolve_mlx_lm_direct_review",
                    new=AsyncMock(return_value=review),
                ),
            ):
                return await provider.list_reviews()

        self.assertEqual(asyncio.run(exercise()), (review,))

    def test_mlx_lm_metal_identity_survives_durable_consent_round_trip(self):
        review = RuntimeConsentReview.from_mlx_lm_direct_candidate(
            self.candidate,
            self.release_set,
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "state"
            root.mkdir(mode=0o700)
            store = RuntimeConsentDecisionStore(root)
            decision = store.decide(
                reviewed=review,
                current=review,
                submitted_identity=review.identity,
                action="approve",
            )
            restored = store.get(decision.decision_id)

        self.assertIsNotNone(restored)
        self.assertEqual(restored.identity, review.identity)
        self.assertEqual(restored.identity.target[2], "metal")

    def test_direct_identity_rejects_cpu_target(self):
        with self.assertRaises(RuntimeConsentWorkflowError):
            RuntimeConsentIdentity(
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint="c" * 64,
                runtime_id="mlx-lm",
                version="0.32.2",
                target=("darwin", "arm64", "cpu", "macos-arm64"),
                source_kind="direct_upstream_pypi",
                upstream_source="https://pypi.org",
                wheelhouse_fingerprint="b" * 64,
                python_version="3.14",
            )

    def test_registry_accepts_only_inactive_mlx_lm_metal_package_inventory(self):
        record = RuntimeRecord(
            runtime_id="mlx-lm",
            version="0.32.2",
            target=PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint="c" * 64,
            package_directory="mlx-lm-0.32.2-cccccccccccccccc",
            entrypoint="venv/bin/python",
            installed_at=datetime.now(UTC).isoformat(),
            active=False,
            installed_packages=(("mlx", "0.32.5"), ("mlx-lm", "0.32.2")),
            source_kind="direct_upstream_pypi",
            upstream_source="https://pypi.org",
            wheelhouse_fingerprint="b" * 64,
            python_version="3.14",
        )

        self.assertFalse(record.active)
        self.assertEqual(record.to_dict()["source_kind"], "direct_upstream_pypi")

    def test_registry_rejects_mlx_lm_cpu_record(self):
        with self.assertRaises(ManagedRuntimeRegistryError):
            RuntimeRecord(
                runtime_id="mlx-lm",
                version="0.32.2",
                target=PlatformTarget("darwin", "arm64", "cpu", "macos-arm64"),
                package_sha256=None,
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint="c" * 64,
                package_directory="mlx-lm-0.32.2-cccccccccccccccc",
                entrypoint="venv/bin/python",
                installed_at=datetime.now(UTC).isoformat(),
                active=False,
                installed_packages=(("mlx-lm", "0.32.2"),),
                source_kind="direct_upstream_pypi",
                upstream_source="https://pypi.org",
                wheelhouse_fingerprint="b" * 64,
                python_version="3.14",
            )


if __name__ == "__main__":
    unittest.main()
