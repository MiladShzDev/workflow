import asyncio
import tempfile
import unittest
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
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
                patch.object(
                    provider,
                    "_resolve_llama_cpp_direct_review",
                    new=AsyncMock(return_value=None),
                ),
                patch.object(
                    provider,
                    "_resolve_stable_diffusion_cpp_direct_review",
                    new=AsyncMock(return_value=None),
                ),
            ):
                return await provider.list_reviews()

        self.assertEqual(asyncio.run(exercise()), (review,))

    def test_direct_review_re_resolves_pyPI_and_requires_metal_wheelhouse(self):
        with tempfile.TemporaryDirectory() as temporary:
            app_state_root = Path(temporary)
            wheelhouse_root = app_state_root / "mlx-lm-wheelhouses"
            wheelhouse_root.mkdir(mode=0o700)
            (wheelhouse_root / self.release_set.wheelhouse_fingerprint).mkdir(
                mode=0o700
            )
            provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
            with (
                patch(
                    "agent.inference.runtime_consent_provider.sys.version_info",
                    SimpleNamespace(major=3, minor=14),
                ),
                patch(
                    "agent.inference.runtime_consent_provider.ManagedInferenceStorage.from_environment",
                    return_value=SimpleNamespace(app_state_root=app_state_root),
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                    return_value=SimpleNamespace(os_name="macos", architecture="arm64"),
                ),
                patch(
                    "agent.inference.runtime_consent_provider.SystemProfiler._metal_support",
                    return_value=True,
                ),
                patch(
                    "agent.inference.runtime_consent_provider.PlatformCapabilityDetector.detect_profile",
                    return_value=PlatformTarget(
                        "darwin", "arm64", "metal", "macos-arm64"
                    ),
                ),
                patch(
                    "agent.inference.mlx_lm_pypi_acquisition.MlxLmPyPiReleaseResolver.resolve",
                    new=AsyncMock(return_value=self.release_set),
                ) as resolve,
                patch(
                    "agent.inference.mlx_lm_runtime_candidate.MlxLmDirectUpstreamCandidate.from_acquired_wheelhouse",
                    return_value=self.candidate,
                ) as verify,
                patch(
                    "agent.inference.runtime_consent_provider.ManagedRuntimeRegistry.list",
                    return_value=[],
                ),
            ):
                result = asyncio.run(provider._resolve_mlx_lm_direct_review())

        self.assertIsNotNone(result)
        self.assertEqual(result.identity.runtime_id, "mlx-lm")
        self.assertEqual(result.identity.target[2], "metal")
        resolve.assert_awaited_once_with(
            os_name="darwin",
            architecture="arm64",
            python_version="3.14",
            python_implementation="cpython",
        )
        verify.assert_called_once()
        self.assertEqual(
            verify.call_args.kwargs["wheelhouse_root"],
            wheelhouse_root,
        )

    def test_direct_upstream_approval_dispatches_to_mlx_lm_installer(self):
        reviewed = RuntimeConsentReview.from_mlx_lm_direct_candidate(
            self.candidate,
            self.release_set,
        )
        decision = SimpleNamespace(
            action="approve",
            identity=reviewed.identity,
            consumed=False,
            usable_approval=True,
            installed_version=None,
        )
        decision_store = SimpleNamespace(get=lambda _decision_id: decision)
        with tempfile.TemporaryDirectory() as temporary:
            storage = SimpleNamespace(
                app_state_root=Path(temporary),
                runtime_root=Path(temporary) / "runtimes",
            )
            provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
            installed = (SimpleNamespace(runtime_id="mlx-lm", version="0.32.2"),)
            with (
                patch(
                    "agent.inference.runtime_consent_provider.ManagedInferenceStorage.from_environment",
                    return_value=storage,
                ),
                patch(
                    "agent.inference.runtime_consent_workflow.RuntimeConsentDecisionStore",
                    return_value=decision_store,
                ),
                patch.object(
                    provider,
                    "_install_mlx_lm_approved",
                    return_value=installed,
                ) as install,
                patch.object(provider, "_ensure_acquisition_context") as signed_context,
            ):
                result = asyncio.run(provider.install_approved("d" * 32))

        self.assertEqual(result, installed)
        install.assert_called_once_with(
            "d" * 32,
            decision_store=decision_store,
            decision=decision,
            storage=storage,
            checkpoint=None,
            cancelled=None,
        )
        signed_context.assert_not_called()

    def test_resolve_current_revalidates_only_exact_mlx_lm_identity(self):
        review = RuntimeConsentReview.from_mlx_lm_direct_candidate(
            self.candidate,
            self.release_set,
        )
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        with patch.object(
            provider,
            "_resolve_mlx_lm_direct_review",
            new=AsyncMock(side_effect=(review, review)),
        ) as resolve:
            exact = asyncio.run(provider.resolve_current(review.identity))
            changed = asyncio.run(
                provider.resolve_current(
                    replace(review.identity, candidate_fingerprint="d" * 64)
                )
            )

        self.assertEqual(exact, review)
        self.assertIsNone(changed)
        self.assertEqual(resolve.await_count, 2)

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
