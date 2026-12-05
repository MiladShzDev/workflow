import asyncio
import hashlib
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx

from agent.inference.diffusers_pypi_acquisition import (
    DIFFUSERS_PYPI_VERSIONS,
    DiffusersPyPiReleaseResolver,
    DiffusersPyPiReleaseSet,
    DiffusersPyPiResolutionError,
    DiffusersPyPiWheel,
)
from agent.inference.diffusers_runtime_candidate import DiffusersDirectUpstreamCandidate
from agent.inference.diffusers_wheelhouse_acquisition import (
    DiffusersWheelhouseAcquirer,
    DiffusersWheelhouseAcquisitionError,
)
from agent.inference.diffusers_wheelhouse_contract import (
    DIFFUSERS_WHEELHOUSE_ROOTS,
    DiffusersWheelhouseContract,
    DiffusersWheelhousePackage,
)
from agent.inference.runtime_consent_provider import RuntimeConsentCandidateProvider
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
            xpc_execution_available=True,
        )
        self.assertTrue(review.approval_ready)
        blocked_review = RuntimeConsentReview.from_diffusers_direct_candidate(
            candidate,
            self.release_set,
        )
        self.assertFalse(blocked_review.approval_ready)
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

    def test_acquirer_verifies_exact_official_wheel_bytes_and_reports_progress(self):
        payloads = {
            filename: f"verified-wheel:{project}:{version}".encode()
            for project, version, filename, _requires_python in self.definitions
        }
        packages = tuple(
            DiffusersWheelhousePackage(
                project=project,
                version=version,
                filename=filename,
                url=f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                size_bytes=len(payloads[filename]),
                sha256=hashlib.sha256(payloads[filename]).hexdigest(),
                requires_python=requires_python,
                requires_dist=(),
            )
            for project, version, filename, requires_python in self.definitions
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

        def handler(request):
            filename = request.url.path.rsplit("/", 1)[-1]
            payload = payloads[filename]
            return httpx.Response(
                200,
                headers={"Content-Length": str(len(payload))},
                content=payload,
                request=request,
            )

        async def acquire(root, events):
            client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
            try:
                return await DiffusersWheelhouseAcquirer(client=client).acquire(
                    release_set,
                    destination_root=root,
                    consent=True,
                    progress_callback=events.append,
                )
            finally:
                await client.aclose()

        with tempfile.TemporaryDirectory() as temporary:
            events = []
            result = asyncio.run(
                acquire(Path(temporary) / "wheelhouses", events)
            )
            self.assertEqual(result["wheelhouse_id"], contract.wheelhouse_fingerprint)
            self.assertEqual(result["package_count"], 4)
            self.assertEqual(
                result["byte_verification_status"],
                "verified_against_pypi_release_metadata",
            )
            self.assertTrue(events)
            self.assertTrue(all(event["stage"] == "downloading" for event in events))
            acquired = DiffusersDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set,
                wheelhouse_root=Path(temporary) / "wheelhouses",
                acquisition_result={
                    "wheelhouse_id": contract.wheelhouse_fingerprint,
                    "byte_verification_status": "verified_against_pypi_release_metadata",
                    "trust_status": "pypi_release_metadata_only",
                    "publisher_identity_verified": False,
                    "signed_candidate_bound": False,
                    "installable": False,
                    "installation_status": "not_installed",
                },
            )
            self.assertEqual(
                acquired,
                DiffusersDirectUpstreamCandidate.from_release_set(release_set),
            )

    def test_acquirer_honors_cancellation_before_downloading_bytes(self):
        async def acquire(root):
            client = httpx.AsyncClient(
                transport=httpx.MockTransport(
                    lambda request: httpx.Response(200, headers={"Content-Length": "1024"}, content=b"x" * 1024, request=request)
                )
            )
            try:
                return await DiffusersWheelhouseAcquirer(client=client).acquire(
                    self.release_set,
                    destination_root=root,
                    consent=True,
                    cancelled=lambda: True,
                )
            finally:
                await client.aclose()

        with tempfile.TemporaryDirectory() as temporary, self.assertRaisesRegex(
            DiffusersWheelhouseAcquisitionError,
            "runtime_install_cancelled",
        ):
            asyncio.run(acquire(Path(temporary) / "wheelhouses"))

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

    def test_provider_reviews_official_pypi_candidate_without_preexisting_wheelhouse(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        profile = SimpleNamespace(os_name="darwin", architecture="arm64")

        with (
            tempfile.TemporaryDirectory() as app_state_root,
            patch.object(
                provider,
                "_diffusers_xpc_execution_available",
                new=AsyncMock(return_value=True),
            ),
            patch(
                "agent.inference.managed_storage.ManagedInferenceStorage.from_environment",
                return_value=SimpleNamespace(app_state_root=Path(app_state_root)),
            ),
            patch(
                "agent.inference.runtime_consent_provider.SystemProfiler.profile_system",
                return_value=profile,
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
                "platform.mac_ver",
                return_value=("15.0", ("", "", ""), "arm64"),
            ),
            patch(
                "agent.inference.diffusers_pypi_acquisition.DiffusersPyPiReleaseResolver.resolve",
                new=AsyncMock(return_value=self.release_set),
            ),
            patch(
                "agent.inference.runtime_registry.ManagedRuntimeRegistry.list",
                return_value=[],
            ),
        ):
            review = asyncio.run(provider._resolve_diffusers_direct_review())

        self.assertIsNotNone(review)
        self.assertTrue(review.approval_ready)
        self.assertEqual(review.identity.runtime_id, "diffusers")
        self.assertEqual(review.identity.source_kind, "direct_upstream_pypi")
        self.assertEqual(len(review.package_artifacts), 4)

    def test_resolver_treats_empty_requires_python_as_unrestricted(self):
        filename = "mpmath-1.3.0-py3-none-any.whl"
        payload = {
            "info": {
                "name": "mpmath",
                "version": "1.3.0",
                "requires_python": "",
                "requires_dist": [],
            },
            "urls": [
                {
                    "filename": filename,
                    "packagetype": "bdist_wheel",
                    "yanked": False,
                    "requires_python": "",
                    "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                    "size": 128,
                    "digests": {"sha256": "a" * 64},
                }
            ],
        }

        dependency = DiffusersPyPiReleaseResolver()._select_dependency_wheel(
            payload,
            project="mpmath",
            version="1.3.0",
            python_version="3.14",
        )
        self.assertIsNone(dependency.requires_python)

        async def resolve_root():
            def handler(request):
                return httpx.Response(200, json=payload, request=request)

            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler)
            ) as client:
                return await DiffusersPyPiReleaseResolver(
                    client=client
                )._resolve_wheel(
                    client,
                    project="mpmath",
                    version="1.3.0",
                    python_version="3.14",
                )

        root = asyncio.run(resolve_root())
        self.assertIsNone(root.requires_python)

    def test_resolver_selects_pinned_wheels_for_all_four_root_projects(self):
        expected = {
            "torch": "torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl",
            "diffusers": "diffusers-0.43.0-py3-none-any.whl",
            "transformers": "transformers-5.24.1-py3-none-any.whl",
            "accelerate": "accelerate-1.16.0-py3-none-any.whl",
        }

        def handler(request):
            _empty, _pypi, project, version, _json = request.url.path.split("/")
            filename = expected[project]
            payload = {
                "info": {
                    "name": project,
                    "version": version,
                    "requires_python": ">=3.10",
                    "requires_dist": [],
                },
                "urls": [
                    {
                        "filename": filename,
                        "packagetype": "bdist_wheel",
                        "yanked": False,
                        "requires_python": ">=3.10",
                        "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                        "size": 128,
                        "digests": {"sha256": "a" * 64},
                    }
                ],
            }
            return httpx.Response(200, json=payload, request=request)

        async def resolve_roots():
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler)
            ) as client:
                return await DiffusersPyPiReleaseResolver(
                    client=client
                ).resolve(
                    os_name="darwin",
                    architecture="arm64",
                    python_version="3.14",
                )

        release_set = asyncio.run(resolve_roots())
        resolved = {wheel.project: wheel for wheel in release_set.wheels}
        self.assertEqual(
            {project: wheel.filename for project, wheel in resolved.items()},
            expected,
        )
        self.assertEqual(
            {project: wheel.version for project, wheel in resolved.items()},
            DIFFUSERS_PYPI_VERSIONS,
        )

    def test_resolver_rejects_root_wheel_with_incompatible_platform_tag(self):
        filename = "torch-2.15.0-cp314-cp314-manylinux_2_28_aarch64.whl"

        def handler(request):
            payload = {
                "info": {
                    "name": "torch",
                    "version": "2.15.0",
                    "requires_python": ">=3.10",
                    "requires_dist": [],
                },
                "urls": [
                    {
                        "filename": filename,
                        "packagetype": "bdist_wheel",
                        "yanked": False,
                        "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                        "size": 128,
                        "digests": {"sha256": "a" * 64},
                    }
                ],
            }
            return httpx.Response(200, json=payload, request=request)

        async def resolve():
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler)
            ) as client:
                return await DiffusersPyPiReleaseResolver(
                    client=client
                )._resolve_wheel(
                    client,
                    project="torch",
                    version="2.15.0",
                    python_version="3.14",
                )

        with self.assertRaisesRegex(
            DiffusersPyPiResolutionError,
            "diffusers_pypi_wheel_not_found",
        ):
            asyncio.run(resolve())

    def test_resolver_rejects_root_wheel_with_unpinned_version(self):
        filename = "torch-2.14.0-cp314-cp314-macosx_14_0_arm64.whl"

        def handler(request):
            payload = {
                "info": {
                    "name": "torch",
                    "version": "2.15.0",
                    "requires_python": ">=3.10",
                    "requires_dist": [],
                },
                "urls": [
                    {
                        "filename": filename,
                        "packagetype": "bdist_wheel",
                        "yanked": False,
                        "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                        "size": 128,
                        "digests": {"sha256": "a" * 64},
                    }
                ],
            }
            return httpx.Response(200, json=payload, request=request)

        async def resolve():
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler)
            ) as client:
                return await DiffusersPyPiReleaseResolver(
                    client=client
                )._resolve_wheel(
                    client,
                    project="torch",
                    version="2.15.0",
                    python_version="3.14",
                )

        with self.assertRaisesRegex(
            DiffusersPyPiResolutionError,
            "diffusers_pypi_wheel_not_found",
        ):
            asyncio.run(resolve())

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
