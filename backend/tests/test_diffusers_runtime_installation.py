import asyncio
import unittest
from datetime import UTC, datetime

from agent.inference.diffusers_pypi_acquisition import (
    DIFFUSERS_PYPI_VERSIONS,
    DiffusersPyPiReleaseResolver,
    DiffusersPyPiReleaseSet,
    DiffusersPyPiWheel,
    DiffusersPyPiResolutionError,
)
from agent.inference.diffusers_runtime_candidate import DiffusersDirectUpstreamCandidate
from agent.inference.diffusers_wheelhouse_contract import (
    DIFFUSERS_WHEELHOUSE_ROOTS,
    DiffusersWheelhouseContract,
    DiffusersWheelhousePackage,
)
from agent.inference.runtime_consent_workflow import RuntimeConsentReview
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import RuntimeRecord


class DiffusersRuntimeInstallationContractTests(unittest.TestCase):
    def setUp(self):
        self.definitions = (
            (
                "torch",
                "2.15.0",
                "torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl",
                ">=3.10",
            ),
            (
                "diffusers",
                "0.43.0",
                "diffusers-0.43.0-py3-none-any.whl",
                ">=3.11",
            ),
            (
                "transformers",
                "5.24.1",
                "transformers-5.24.1-py3-none-any.whl",
                ">=3.10",
            ),
            (
                "accelerate",
                "1.16.0",
                "accelerate-1.16.0-py3-none-any.whl",
                ">=3.10",
            ),
        )
        self.packages = tuple(
            DiffusersWheelhousePackage(
                project=project,
                version=version,
                filename=filename,
                url=f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                size_bytes=1024,
                sha256="a" * 64,
                requires_python=requires_python,
                requires_dist=(),
            )
            for project, version, filename, requires_python in self.definitions
        )
        contract = DiffusersWheelhouseContract.validate(
            python_version="3.14",
            packages=self.packages,
        )
        self.release_set = DiffusersPyPiReleaseSet(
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
                for item in self.packages
            ),
            wheelhouse_fingerprint=contract.wheelhouse_fingerprint,
        )

    def test_official_root_versions_are_pinned(self):
        self.assertEqual(DIFFUSERS_PYPI_VERSIONS, DIFFUSERS_WHEELHOUSE_ROOTS)
        self.assertEqual(
            DIFFUSERS_PYPI_VERSIONS,
            {
                "torch": "2.15.0",
                "diffusers": "0.43.0",
                "transformers": "5.24.1",
                "accelerate": "1.16.0",
            },
        )

    def test_contract_accepts_exact_cpython_314_macos_arm64_roots(self):
        contract = DiffusersWheelhouseContract.validate(
            python_version="3.14",
            packages=self.packages,
        )
        self.assertTrue(contract.dependency_closure_complete)
        self.assertEqual(
            {item.project: item.version for item in contract.packages},
            DIFFUSERS_WHEELHOUSE_ROOTS,
        )

    def test_candidate_and_consent_review_bind_exact_py_pi_wheelhouse(self):
        candidate = DiffusersDirectUpstreamCandidate.from_release_set(
            self.release_set
        )
        review = RuntimeConsentReview.from_diffusers_direct_candidate(
            candidate,
            self.release_set,
        )
        self.assertTrue(review.approval_ready)
        self.assertEqual(review.identity.runtime_id, "diffusers")
        self.assertEqual(
            review.identity.target,
            ("darwin", "arm64", "metal", "macos-arm64"),
        )
        self.assertEqual(
            review.identity.wheelhouse_fingerprint,
            self.release_set.wheelhouse_fingerprint,
        )
        self.assertEqual(len(review.package_artifacts), 4)
        self.assertFalse(candidate.installable)
        self.assertEqual(review.source_url, "https://pypi.org")

    def test_registry_accepts_inactive_diffusers_pypi_runtime_record(self):
        record = RuntimeRecord(
            runtime_id="diffusers",
            version="0.43.0",
            target=PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint="c" * 64,
            package_directory="diffusers-0.43.0-candidate",
            entrypoint="venv/bin/python",
            installed_at=datetime.now(UTC).isoformat(),
            active=False,
            installed_packages=tuple(sorted(DIFFUSERS_WHEELHOUSE_ROOTS.items())),
            source_kind="direct_upstream_pypi",
            upstream_source="https://pypi.org",
            wheelhouse_fingerprint="b" * 64,
            python_version="3.14",
        )
        self.assertEqual(record.runtime_id, "diffusers")
        self.assertFalse(record.active)
        self.assertEqual(record.source_kind, "direct_upstream_pypi")

    def test_resolver_rejects_non_macos_target_before_network(self):
        with self.assertRaisesRegex(
            DiffusersPyPiResolutionError,
            "diffusers_pypi_target_unsupported",
        ):
            asyncio.run(
                DiffusersPyPiReleaseResolver().resolve(
                    os_name="linux",
                    architecture="x86_64",
                    python_version="3.14",
                )
            )

    def test_resolver_rejects_unsupported_python_before_network(self):
        with self.assertRaisesRegex(
            DiffusersPyPiResolutionError,
            "diffusers_pypi_python_version_unsupported",
        ):
            asyncio.run(
                DiffusersPyPiReleaseResolver().resolve(
                    os_name="darwin",
                    architecture="arm64",
                    python_version="3.10",
                )
            )


if __name__ == "__main__":
    unittest.main()
