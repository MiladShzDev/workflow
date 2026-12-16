from __future__ import annotations

import asyncio
import hashlib
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import AsyncMock, Mock, patch

from agent.inference.comfyui_catalog import (
    ComfyUICatalogError,
    ComfyUIInstalledNodePackageIdentity,
    ComfyUINodeAdmissionCatalog,
    ComfyUINodeClassAdmission,
    ComfyUINodePackageAdmission,
    ComfyUINodePackageDependency,
    ComfyUINodePackageFile,
)
from agent.inference.comfyui_umrp_binding import (
    ComfyUIRuntimeNodeSetBinding,
    ComfyUIRuntimeNodeSetPlanBinding,
    ComfyUIUMRPBindingError,
    build_comfyui_node_set_consent_review,
)
from agent.inference.comfyui_umrp_service import (
    ComfyUIUMRPService,
    ComfyUIUMRPServiceError,
)
from agent.inference.runtime_catalog import RuntimeCatalogCandidate
from agent.inference.runtime_consent_workflow import RuntimeConsentDecisionStore
from agent.inference.runtime_manifest_contract import (
    RuntimeArchiveContract,
    RuntimeContractPackage,
    RuntimeEntrypoint,
    RuntimeProbePolicyContract,
    RuntimeResourceRequirements,
)


class ComfyUIRuntimeNodeSetBindingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dependency = self._node_package("node-dependency", b"dependency")
        self.root = self._node_package(
            "node-root",
            b"root",
            dependencies=(
                ComfyUINodePackageDependency(
                    package_id=self.dependency.package_id,
                    version=self.dependency.version,
                    package_fingerprint=self.dependency.fingerprint,
                ),
            ),
        )
        self.catalog = self._catalog(self.root, self.dependency)
        self.installed = {
            item.package_id: ComfyUIInstalledNodePackageIdentity(
                item.package_id, item.version, item.fingerprint
            )
            for item in (self.root, self.dependency)
        }
        self.candidate = self._runtime_candidate()

    @staticmethod
    def _node_package(
        package_id: str,
        data: bytes,
        *,
        dependencies: tuple[ComfyUINodePackageDependency, ...] = (),
        review_status: str = "approved",
    ) -> ComfyUINodePackageAdmission:
        return ComfyUINodePackageAdmission(
            package_id=package_id,
            version="1.0.0",
            source_repository=f"https://github.com/example/{package_id}",
            source_revision="a" * 40,
            license_id="MIT",
            provenance_url=(
                f"https://github.com/example/{package_id}/commit/" + "a" * 40
            ),
            files=(
                ComfyUINodePackageFile(
                    relative_path="nodes.py",
                    size_bytes=len(data),
                    sha256=hashlib.sha256(data).hexdigest(),
                ),
            ),
            dependencies=dependencies,
            declared_capabilities=("models.read",),
            node_classes=(
                ComfyUINodeClassAdmission(
                    class_type=f"{package_id}Node",
                    tasks=("video",),
                    required_input_schema_json=(),
                    optional_input_schema_json=(),
                    output_types=("VIDEO",),
                    output_node=True,
                ),
            ),
            review_status=review_status,
            review_evidence_id=f"review-{package_id}",
        )

    @staticmethod
    def _catalog(*packages: ComfyUINodePackageAdmission) -> ComfyUINodeAdmissionCatalog:
        return ComfyUINodeAdmissionCatalog(
            catalog_id="comfyui-node-admissions",
            version="1.0.0",
            packages=tuple(sorted(packages, key=lambda item: item.package_id)),
        )

    @staticmethod
    def _runtime_candidate(
        *,
        runtime_id: str = "comfyui",
        candidate_fingerprint: str = "c" * 64,
        manifest_sha256: str = "b" * 64,
    ) -> RuntimeCatalogCandidate:
        probe = RuntimeProbePolicyContract(
            health_arguments=("--version",),
            capability_arguments=("--help",),
            timeout_seconds=5.0,
            environment=(),
        )
        package = RuntimeContractPackage(
            runtime_id=runtime_id,
            version="1.2.3",
            release_id="comfyui-1.2.3",
            os_name="darwin",
            architecture="arm64",
            backend="metal",
            abi="macos-arm64",
            minimum_app_version="0.1.0",
            artifact_url="https://example.com/comfyui.zip",
            archive=RuntimeArchiveContract(
                format="zip",
                size_bytes=100,
                unpacked_size_bytes=200,
                sha256="d" * 64,
                max_entries=10,
                allow_symlinks=False,
            ),
            entrypoint=RuntimeEntrypoint(
                path="bin/comfyui",
                kind="native_executable",
            ),
            resources=RuntimeResourceRequirements(
                minimum_ram_bytes=1024,
                download_bytes=100,
                unpacked_bytes=200,
                rollback_reserve_bytes=100,
            ),
            dependencies=(),
            required_capabilities=("comfyui-workflow",),
            license_id="MIT",
            source_url="https://github.com/example/comfyui",
            source_revision="e" * 40,
            provenance_url="https://github.com/example/comfyui/commit/" + "e" * 40,
            probe_policy=probe,
        )
        return RuntimeCatalogCandidate(
            runtime_id=runtime_id,
            version="1.2.3",
            target=("darwin", "arm64", "metal", "macos-arm64"),
            manifest_sequence=7,
            manifest_sha256=manifest_sha256,
            candidate_fingerprint=candidate_fingerprint,
            package=package,
            dependency_closure=(package,),
            review_metadata_complete=True,
        )

    def _resolve(self, **overrides) -> ComfyUIRuntimeNodeSetBinding:
        values = {
            "candidate": self.candidate,
            "expected_runtime_id": "comfyui",
            "node_catalog": self.catalog,
            "root_package_ids": ("node-root",),
            "installed_packages": self.installed,
        }
        values.update(overrides)
        return ComfyUIRuntimeNodeSetBinding.resolve(**values)

    def test_preinstall_package_plan_resolves_exact_recursive_closure(self):
        plan = self.catalog.resolve_package_set(("node-root",))
        self.assertEqual(
            plan.root_package_ids,
            ("node-root",),
        )
        self.assertEqual(
            tuple(item.package_id for item in plan.packages),
            ("node-dependency", "node-root"),
        )
        plan.verify_installed(self.installed)

    def test_preinstall_plan_rejects_unapproved_package(self):
        blocked = self._node_package("node-root", b"root", review_status="blocked")
        catalog = self._catalog(blocked, self.dependency)
        with self.assertRaises(ComfyUICatalogError) as raised:
            catalog.resolve_package_set(("node-root",))
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_NOT_ADMITTED",
        )

    def test_preinstall_plan_rejects_missing_dependency(self):
        catalog = self._catalog(self.root)
        with self.assertRaises(ComfyUICatalogError) as raised:
            catalog.resolve_package_set(("node-root",))
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_DEPENDENCY_CLOSURE_INVALID",
        )

    def test_preinstall_plan_detects_dependency_cycle_before_fingerprint_drift(self):
        first = self._node_package(
            "node-root",
            b"root",
            dependencies=(
                ComfyUINodePackageDependency(
                    "node-dependency", "1.0.0", self.dependency.fingerprint
                ),
            ),
        )
        second = self._node_package(
            "node-dependency",
            b"dependency",
            dependencies=(
                ComfyUINodePackageDependency(
                    "node-root", "1.0.0", first.fingerprint
                ),
            ),
        )
        catalog = self._catalog(first, second)
        with self.assertRaises(ComfyUICatalogError) as raised:
            catalog.resolve_package_set(("node-root",))
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_DEPENDENCY_CYCLE",
        )

    def test_preinstall_plan_rejects_duplicate_roots(self):
        with self.assertRaises(ComfyUICatalogError) as raised:
            self.catalog.resolve_package_set(("node-root", "node-root"))
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_SET_PLAN_INPUT_INVALID",
        )

    def test_preinstall_plan_fingerprint_changes_with_catalog_revision(self):
        first = self.catalog.resolve_package_set(("node-root",))
        revised = ComfyUINodeAdmissionCatalog(
            catalog_id=self.catalog.catalog_id,
            version="1.0.1",
            packages=self.catalog.packages,
        )
        second = revised.resolve_package_set(("node-root",))
        self.assertNotEqual(first.plan_fingerprint, second.plan_fingerprint)

    def test_preinstall_plan_verifies_exact_measured_inventory(self):
        plan = self.catalog.resolve_package_set(("node-root",))
        plan.verify_installed(self.installed)
        with self.assertRaises(ComfyUICatalogError) as raised:
            plan.verify_installed({"node-root": self.installed["node-root"]})
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_SET_MISMATCH",
        )
        drifted = dict(self.installed)
        drifted["node-root"] = ComfyUIInstalledNodePackageIdentity(
            "node-root", "1.0.0", "f" * 64
        )
        with self.assertRaises(ComfyUICatalogError) as raised:
            plan.verify_installed(drifted)
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_FINGERPRINT_MISMATCH",
        )

    def test_runtime_plan_binding_joins_candidate_to_uninstalled_node_set(self):
        plan = self.catalog.resolve_package_set(("node-root",))
        binding = ComfyUIRuntimeNodeSetPlanBinding.resolve(
            candidate=self.candidate,
            expected_runtime_id="comfyui",
            node_package_set_plan=plan,
        )
        self.assertEqual(binding.runtime_id, "comfyui")
        self.assertEqual(
            binding.node_package_set_plan.plan_fingerprint,
            plan.plan_fingerprint,
        )
        binding.verify_installed_packages(self.installed)

    def test_composite_node_set_review_binds_exact_runtime_and_package_plan(self):
        plan = self.catalog.resolve_package_set(("node-root",))
        binding = ComfyUIRuntimeNodeSetPlanBinding.resolve(
            candidate=self.candidate,
            expected_runtime_id="comfyui",
            node_package_set_plan=plan,
        )
        review = build_comfyui_node_set_consent_review(binding, self.catalog)
        self.assertTrue(review.approval_ready)
        self.assertEqual(
            review.identity.candidate_fingerprint,
            binding.binding_fingerprint,
        )
        self.assertEqual(
            review.dependency_ids,
            tuple(
                f"{item.package_id}@{item.version}#{item.package_fingerprint}"
                for item in plan.packages
            ),
        )
        self.assertEqual(len(review.review_details), 2)
        self.assertIn("source=https://github.com/example/node-root@", review.review_details[1])

    def test_composite_node_set_uses_existing_durable_one_use_consent(self):
        plan = self.catalog.resolve_package_set(("node-root",))
        binding = ComfyUIRuntimeNodeSetPlanBinding.resolve(
            candidate=self.candidate,
            expected_runtime_id="comfyui",
            node_package_set_plan=plan,
        )
        review = build_comfyui_node_set_consent_review(binding, self.catalog)
        with tempfile.TemporaryDirectory() as temporary:
            store = RuntimeConsentDecisionStore(temporary)
            decision = store.decide(
                reviewed=review,
                current=review,
                submitted_identity=review.identity,
                action="approve",
            )
            consumed = store.consume_approval(
                decision.decision_id,
                identity=review.identity,
                installed_version=None,
            )
            self.assertIsNotNone(consumed)
            self.assertTrue(consumed.consumed)
            self.assertIsNone(
                store.consume_approval(
                    decision.decision_id,
                    identity=review.identity,
                    installed_version=None,
                )
            )

    def test_runtime_plan_binding_rejects_wrong_runtime_id(self):
        plan = self.catalog.resolve_package_set(("node-root",))
        with self.assertRaises(ComfyUIUMRPBindingError) as raised:
            ComfyUIRuntimeNodeSetPlanBinding.resolve(
                candidate=self.candidate,
                expected_runtime_id="other-runtime",
                node_package_set_plan=plan,
            )
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_UMRP_PLAN_BINDING_INPUT_INVALID",
        )

    def test_runtime_plan_binding_fingerprint_changes_for_candidate_or_plan(self):
        plan = self.catalog.resolve_package_set(("node-root",))
        first = ComfyUIRuntimeNodeSetPlanBinding.resolve(
            candidate=self.candidate,
            expected_runtime_id="comfyui",
            node_package_set_plan=plan,
        )
        changed_candidate = self._runtime_candidate(
            candidate_fingerprint="9" * 64
        )
        second = ComfyUIRuntimeNodeSetPlanBinding.resolve(
            candidate=changed_candidate,
            expected_runtime_id="comfyui",
            node_package_set_plan=plan,
        )
        revised_catalog = ComfyUINodeAdmissionCatalog(
            catalog_id=self.catalog.catalog_id,
            version="1.0.1",
            packages=self.catalog.packages,
        )
        revised_plan = revised_catalog.resolve_package_set(("node-root",))
        third = ComfyUIRuntimeNodeSetPlanBinding.resolve(
            candidate=self.candidate,
            expected_runtime_id="comfyui",
            node_package_set_plan=revised_plan,
        )
        self.assertNotEqual(first.binding_fingerprint, second.binding_fingerprint)
        self.assertNotEqual(first.binding_fingerprint, third.binding_fingerprint)

    def test_binds_runtime_candidate_to_exact_recursive_node_closure(self):
        binding = self._resolve()
        self.assertEqual(binding.runtime_id, "comfyui")
        self.assertEqual(
            tuple(item.package_id for item in binding.node_packages),
            ("node-dependency", "node-root"),
        )
        self.assertEqual(len(binding.binding_fingerprint), 64)

    def test_wrong_runtime_identity_is_rejected(self):
        with self.assertRaises(ComfyUIUMRPBindingError) as raised:
            self._resolve(expected_runtime_id="another-runtime")
        self.assertEqual(
            raised.exception.code, "COMFYUI_UMRP_BINDING_INPUT_INVALID"
        )

    def test_unapproved_node_package_is_rejected(self):
        blocked = self._node_package("node-root", b"root", review_status="blocked")
        catalog = self._catalog(blocked, self.dependency)
        with self.assertRaises(ComfyUIUMRPBindingError) as raised:
            self._resolve(node_catalog=catalog)
        self.assertEqual(
            raised.exception.code, "COMFYUI_UMRP_NODE_PACKAGE_NOT_ADMITTED"
        )

    def test_missing_dependency_is_rejected(self):
        catalog = self._catalog(self.root)
        with self.assertRaises(ComfyUIUMRPBindingError) as raised:
            self._resolve(node_catalog=catalog)
        self.assertEqual(
            raised.exception.code, "COMFYUI_UMRP_NODE_DEPENDENCY_DRIFT"
        )

    def test_dependency_fingerprint_drift_is_rejected(self):
        changed = self._node_package("node-dependency", b"changed")
        catalog = self._catalog(self.root, changed)
        with self.assertRaises(ComfyUIUMRPBindingError) as raised:
            self._resolve(node_catalog=catalog)
        self.assertEqual(
            raised.exception.code, "COMFYUI_UMRP_NODE_DEPENDENCY_DRIFT"
        )

    def test_extra_measured_package_is_rejected(self):
        extra = self._node_package("node-extra", b"extra")
        installed = dict(self.installed)
        installed["node-extra"] = ComfyUIInstalledNodePackageIdentity(
            "node-extra", extra.version, extra.fingerprint
        )
        with self.assertRaises(ComfyUIUMRPBindingError) as raised:
            self._resolve(installed_packages=installed)
        self.assertEqual(
            raised.exception.code, "COMFYUI_UMRP_NODE_PACKAGE_SET_MISMATCH"
        )

    def test_measured_fingerprint_drift_is_rejected(self):
        installed = dict(self.installed)
        installed["node-root"] = ComfyUIInstalledNodePackageIdentity(
            "node-root", "1.0.0", "f" * 64
        )
        with self.assertRaises(ComfyUIUMRPBindingError) as raised:
            self._resolve(installed_packages=installed)
        self.assertEqual(
            raised.exception.code, "COMFYUI_UMRP_NODE_PACKAGE_FINGERPRINT_MISMATCH"
        )

    def test_dependency_cycle_is_rejected(self):
        first = self._node_package(
            "node-root",
            b"root",
            dependencies=(
                ComfyUINodePackageDependency(
                    "node-dependency", "1.0.0", self.dependency.fingerprint
                ),
            ),
        )
        second = self._node_package(
            "node-dependency",
            b"dependency",
            dependencies=(
                ComfyUINodePackageDependency(
                    "node-root", "1.0.0", first.fingerprint
                ),
            ),
        )
        catalog = self._catalog(first, second)
        with self.assertRaises(ComfyUIUMRPBindingError) as raised:
            self._resolve(node_catalog=catalog)
        self.assertEqual(
            raised.exception.code, "COMFYUI_UMRP_NODE_DEPENDENCY_CYCLE"
        )

    def test_duplicate_root_package_ids_are_rejected(self):
        with self.assertRaises(ComfyUIUMRPBindingError) as raised:
            self._resolve(root_package_ids=("node-root", "node-root"))
        self.assertEqual(
            raised.exception.code, "COMFYUI_UMRP_BINDING_INPUT_INVALID"
        )

    def test_runtime_candidate_must_have_signed_review_and_probe_evidence(self):
        candidate = self._runtime_candidate()
        candidate = RuntimeCatalogCandidate(
            runtime_id=candidate.runtime_id,
            version=candidate.version,
            target=candidate.target,
            manifest_sequence=candidate.manifest_sequence,
            manifest_sha256=candidate.manifest_sha256,
            candidate_fingerprint=candidate.candidate_fingerprint,
            package=candidate.package,
            dependency_closure=candidate.dependency_closure,
            review_metadata_complete=False,
        )
        with self.assertRaises(ComfyUIUMRPBindingError) as raised:
            self._resolve(candidate=candidate)
        self.assertEqual(
            raised.exception.code, "COMFYUI_UMRP_RUNTIME_CANDIDATE_NOT_INSTALLABLE"
        )

    def test_runtime_candidate_change_changes_binding_fingerprint(self):
        first = self._resolve()
        changed_candidate = self._runtime_candidate(
            candidate_fingerprint="9" * 64
        )
        second = self._resolve(candidate=changed_candidate)
        self.assertNotEqual(first.binding_fingerprint, second.binding_fingerprint)

    def test_node_catalog_revision_changes_binding_fingerprint(self):
        first = self._resolve()
        revised = self._catalog(self.root, self.dependency)
        revised = ComfyUINodeAdmissionCatalog(
            catalog_id=revised.catalog_id,
            version="1.0.1",
            packages=revised.packages,
        )
        second = self._resolve(node_catalog=revised)
        self.assertNotEqual(first.binding_fingerprint, second.binding_fingerprint)


class ComfyUIUMRPServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = ComfyUIRuntimeNodeSetBindingTests()
        self.fixture.setUp()
        self.plan = self.fixture.catalog.resolve_package_set(("node-root",))
        self.binding = ComfyUIRuntimeNodeSetPlanBinding.resolve(
            candidate=self.fixture.candidate,
            expected_runtime_id="comfyui",
            node_package_set_plan=self.plan,
        )
        self.provider = Mock()
        self.provider.resolve_trusted_candidate.return_value = self.fixture.candidate
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.service = ComfyUIUMRPService(
            candidate_provider=self.provider,
            node_catalog=self.fixture.catalog,
            package_store_root=Path(self.temp.name) / "comfyui-node-packages",
        )

    def test_create_review_binds_exact_catalog_and_runtime_candidate(self):
        review, context = self.service.create_review(
            runtime_version="1.2.3",
            root_package_ids=("node-root",),
        )

        self.assertEqual(review.identity.candidate_fingerprint, self.binding.binding_fingerprint)
        self.assertEqual(context.binding, self.binding)
        self.assertEqual(context.root_package_ids, ("node-root",))
        self.provider.resolve_trusted_candidate.assert_called_once_with("comfyui", "1.2.3")

    def test_resolve_current_rejects_runtime_candidate_drift(self):
        review, context = self.service.create_review(
            runtime_version="1.2.3",
            root_package_ids=("node-root",),
        )
        self.assertEqual(self.service.resolve_current(context), review)

        self.provider.resolve_trusted_candidate.return_value = (
            ComfyUIRuntimeNodeSetBindingTests._runtime_candidate(
                candidate_fingerprint="9" * 64
            )
        )
        self.assertIsNone(self.service.resolve_current(context))

    def test_package_store_is_created_private_under_private_app_state(self):
        self.service._ensure_package_store()
        info = self.service._package_store_root.lstat()
        self.assertTrue(info.st_mode & 0o170000 == 0o040000)
        self.assertEqual(info.st_mode & 0o777, 0o700)

    def test_package_cancellation_maps_to_durable_operation_cancelled_code(self):
        error = ComfyUIUMRPServiceError("COMFYUI_NODE_PACKAGE_INSTALL_CANCELLED")
        self.assertEqual(error.operation_error_code, "RUNTIME_INSTALL_CANCELLED")


    def test_package_store_rejects_symlink(self):
        root = Path(self.temp.name) / "comfyui-node-packages"
        target = Path(self.temp.name) / "target"
        target.mkdir(mode=0o700)
        root.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ComfyUIUMRPServiceError) as raised:
            self.service._ensure_package_store()
        self.assertEqual(raised.exception.code, "COMFYUI_NODE_PACKAGE_STORE_INVALID")

    def test_approved_install_uses_existing_installer_and_closes_transport(self):
        review, context = self.service.create_review(
            runtime_version="1.2.3",
            root_package_ids=("node-root",),
        )
        decision_store = RuntimeConsentDecisionStore(self.temp.name)
        fake_installer = Mock()
        fake_installer.install_approved = AsyncMock(return_value={"status": "installed"})
        fake_installer.close = AsyncMock()
        with patch(
            "agent.inference.comfyui_umrp_service.ComfyUINodePackageSetInstaller",
            return_value=fake_installer,
        ):
            result = asyncio.run(
                self.service.install_approved(
                    context=context,
                    decision_id="a" * 32,
                    decision_store=decision_store,
                    cancel_event=Event(),
                    progress=lambda _event: None,
                )
            )
        self.assertEqual(result, {"status": "installed"})
        fake_installer.install_approved.assert_awaited_once()
        fake_installer.close.assert_awaited_once()
        self.assertEqual(context.review, review)


if __name__ == "__main__":
    unittest.main()
