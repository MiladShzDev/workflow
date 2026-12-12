from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from agent.inference.comfyui_api_client import ComfyUIReadOnlyApiClient
from agent.inference.comfyui_catalog import (
    ComfyUINodeAdmissionCatalog,
    ComfyUINodeClassAdmission,
    ComfyUINodePackageAdmission,
    ComfyUINodePackageDependency,
    ComfyUINodePackageFile,
    ComfyUIWorkflowTemplate,
    ComfyUIWorkflowTemplateCatalog,
    ComfyUIWorkflowTemplateNode,
)
from agent.inference.comfyui_package_verifier import (
    ComfyUINodePackageVerificationError,
    ComfyUINodePackageVerifier,
)


class ComfyUINodePackageVerifierTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.store = Path(self.temporary.name) / "packages"
        self.store.mkdir()
        self.verifier = ComfyUINodePackageVerifier(self.store)

    @staticmethod
    def _package(
        package_id: str,
        files: tuple[tuple[str, bytes], ...],
        *,
        dependencies: tuple[ComfyUINodePackageDependency, ...] = (),
    ) -> ComfyUINodePackageAdmission:
        manifest = tuple(
            ComfyUINodePackageFile(
                relative_path=relative_path,
                size_bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(),
            )
            for relative_path, data in sorted(files)
        )
        return ComfyUINodePackageAdmission(
            package_id=package_id,
            version="1.0.0",
            source_repository=f"https://github.com/example/{package_id}",
            source_revision="a" * 40,
            license_id="MIT",
            provenance_url=(
                f"https://github.com/example/{package_id}/commit/" + "a" * 40
            ),
            files=manifest,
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
            review_status="approved",
            review_evidence_id=f"review-{package_id}",
        )

    def _install(
        self, package_id: str, files: tuple[tuple[str, bytes], ...]
    ) -> Path:
        root = self.store / package_id
        root.mkdir()
        for relative_path, data in files:
            path = root / relative_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        return root

    @staticmethod
    def _catalog(
        *packages: ComfyUINodePackageAdmission,
    ) -> ComfyUINodeAdmissionCatalog:
        return ComfyUINodeAdmissionCatalog(
            catalog_id="comfyui-node-admissions",
            version="1.0.0",
            packages=tuple(sorted(packages, key=lambda item: item.package_id)),
        )

    def test_exact_nested_package_inventory_returns_measured_identity(self):
        files = (
            ("nodes.py", b"reviewed node source"),
            ("ops/video.py", b"reviewed video operation"),
        )
        package = self._package("example-core", files)
        self._install(package.package_id, files)

        identities = self.verifier.verify_closure(
            self._catalog(package), ("example-core",)
        )

        self.assertEqual(tuple(identities), ("example-core",))
        self.assertEqual(
            identities["example-core"].package_fingerprint,
            package.fingerprint,
        )

    def test_changed_file_digest_is_rejected(self):
        package = self._package("example-core", (("nodes.py", b"approved"),))
        self._install(package.package_id, (("nodes.py", b"tampered"),))

        with self.assertRaises(ComfyUINodePackageVerificationError) as raised:
            self.verifier.verify_closure(
                self._catalog(package), ("example-core",)
            )

        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_DIGEST_MISMATCH"
        )

    def test_unlisted_file_is_rejected(self):
        package = self._package("example-core", (("nodes.py", b"approved"),))
        root = self._install(package.package_id, (("nodes.py", b"approved"),))
        (root / "unexpected.py").write_bytes(b"extra")

        with self.assertRaises(ComfyUINodePackageVerificationError) as raised:
            self.verifier.verify_closure(
                self._catalog(package), ("example-core",)
            )

        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_FILE_INVENTORY_MISMATCH",
        )

    def test_missing_file_is_rejected(self):
        package = self._package("example-core", (("nodes.py", b"approved"),))
        self._install(package.package_id, ())

        with self.assertRaises(ComfyUINodePackageVerificationError) as raised:
            self.verifier.verify_closure(
                self._catalog(package), ("example-core",)
            )

        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_FILE_INVENTORY_MISMATCH",
        )

    def test_symlinked_file_is_rejected(self):
        package = self._package("example-core", (("nodes.py", b"approved"),))
        root = self._install(package.package_id, ())
        target = Path(self.temporary.name) / "outside.py"
        target.write_bytes(b"approved")
        (root / "nodes.py").symlink_to(target)

        with self.assertRaises(ComfyUINodePackageVerificationError) as raised:
            self.verifier.verify_closure(
                self._catalog(package), ("example-core",)
            )

        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_FILE_INVALID"
        )

    def test_hard_linked_file_is_rejected(self):
        package = self._package("example-core", (("nodes.py", b"approved"),))
        root = self._install(package.package_id, (("nodes.py", b"approved"),))
        outside = Path(self.temporary.name) / "outside.py"
        outside.hardlink_to(root / "nodes.py")

        with self.assertRaises(ComfyUINodePackageVerificationError) as raised:
            self.verifier.verify_closure(
                self._catalog(package), ("example-core",)
            )

        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_FILE_INVALID"
        )

    def test_symlinked_package_directory_is_rejected(self):
        package = self._package("example-core", (("nodes.py", b"approved"),))
        outside = Path(self.temporary.name) / "outside"
        outside.mkdir()
        (outside / "nodes.py").write_bytes(b"approved")
        (self.store / package.package_id).symlink_to(outside)

        with self.assertRaises(ComfyUINodePackageVerificationError) as raised:
            self.verifier.verify_closure(
                self._catalog(package), ("example-core",)
            )

        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_DIRECTORY_INVALID"
        )

    def test_exact_dependency_closure_is_verified(self):
        dependency_files = (("dependency.whl", b"wheel bytes"),)
        dependency = self._package("example-wheel", dependency_files)
        package_files = (("nodes.py", b"node bytes"),)
        package = self._package(
            "example-core",
            package_files,
            dependencies=(
                ComfyUINodePackageDependency(
                    package_id=dependency.package_id,
                    version=dependency.version,
                    package_fingerprint=dependency.fingerprint,
                ),
            ),
        )
        self._install(dependency.package_id, dependency_files)
        self._install(package.package_id, package_files)

        identities = self.verifier.verify_closure(
            self._catalog(package, dependency), ("example-core",)
        )

        self.assertEqual(
            set(identities), {"example-core", "example-wheel"}
        )
        self.assertEqual(
            identities["example-wheel"].package_fingerprint,
            dependency.fingerprint,
        )

    def test_missing_dependency_admission_fails_closed(self):
        dependency = ComfyUINodePackageDependency(
            package_id="example-wheel",
            version="1.0.0",
            package_fingerprint="b" * 64,
        )
        package = self._package(
            "example-core", (("nodes.py", b"node bytes"),),
            dependencies=(dependency,),
        )

        with self.assertRaises(ComfyUINodePackageVerificationError) as raised:
            self.verifier.verify_closure(
                self._catalog(package), ("example-core",)
            )

        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_DEPENDENCY_CLOSURE_INVALID",
        )

    def test_unapproved_package_is_not_measured(self):
        approved = self._package("example-core", (("nodes.py", b"approved"),))
        blocked = ComfyUINodePackageAdmission(
            package_id=approved.package_id,
            version=approved.version,
            source_repository=approved.source_repository,
            source_revision=approved.source_revision,
            license_id=approved.license_id,
            provenance_url=approved.provenance_url,
            files=approved.files,
            dependencies=approved.dependencies,
            declared_capabilities=approved.declared_capabilities,
            node_classes=approved.node_classes,
            review_status="blocked",
            review_evidence_id=approved.review_evidence_id,
        )
        self._install(blocked.package_id, (("nodes.py", b"approved"),))

        with self.assertRaises(ComfyUINodePackageVerificationError) as raised:
            self.verifier.verify_closure(
                self._catalog(blocked), ("example-core",)
            )

        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_NOT_ADMITTED"
        )

    def test_verified_inventory_feeds_existing_catalog_resolution(self):
        files = (("nodes.py", b"reviewed video node"),)
        package = self._package("example-core", files)
        self._install(package.package_id, files)
        installed = self.verifier.verify_closure(
            self._catalog(package), ("example-core",)
        )
        node_class = package.node_classes[0]
        inventory = ComfyUIReadOnlyApiClient.parse_node_inventory(
            {
                node_class.class_type: {
                    "input": {"required": {}},
                    "output": ["VIDEO"],
                    "output_node": True,
                }
            }
        )
        template = ComfyUIWorkflowTemplate(
            template_id="verified-video-template",
            version="1.0.0",
            task="video",
            required_node_package_ids=("example-core",),
            parameters=(),
            nodes=(
                ComfyUIWorkflowTemplateNode(
                    node_id="output",
                    class_type=node_class.class_type,
                    inputs={},
                ),
            ),
            output_node_ids=("output",),
        )
        catalog = ComfyUINodeAdmissionCatalog(
            catalog_id="comfyui-node-admissions",
            version="1.0.0",
            packages=(package,),
        )

        admissions = catalog.resolve_for_template(
            template, inventory=inventory, installed_packages=installed
        )

        self.assertEqual(tuple(admissions), (node_class.class_type,))
        self.assertEqual(
            admissions[node_class.class_type].package_fingerprint,
            package.fingerprint,
        )

    def test_duplicate_requested_package_ids_are_rejected(self):
        package = self._package("example-core", (("nodes.py", b"approved"),))

        with self.assertRaises(ComfyUINodePackageVerificationError) as raised:
            self.verifier.verify_closure(
                self._catalog(package), ("example-core", "example-core")
            )

        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_VERIFICATION_INPUT_INVALID",
        )


if __name__ == "__main__":
    unittest.main()
