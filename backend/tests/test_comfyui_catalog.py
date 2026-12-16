from __future__ import annotations

import hashlib
import json
import unittest
from dataclasses import replace

from agent.inference.comfyui_api_client import ComfyUIReadOnlyApiClient
from agent.inference.comfyui_catalog import (
    ComfyUICatalogError,
    ComfyUIInstalledNodePackageIdentity,
    ComfyUINodeAdmissionCatalog,
    ComfyUINodeClassAdmission,
    ComfyUINodePackageAdmission,
    ComfyUINodePackageDependency,
    ComfyUINodePackageFile,
    ComfyUITemplateParameterRef,
    ComfyUIWorkflowCatalog,
    ComfyUIWorkflowTemplate,
    ComfyUIWorkflowTemplateCatalog,
    ComfyUIWorkflowTemplateNode,
)
from agent.inference.comfyui_workflow_compiler import ComfyUIWorkflowCompiler


def _schema(socket_type: str) -> str:
    return json.dumps(
        {
            "socket_type": socket_type,
            "combo_options": [],
            "config": {},
        },
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    )


class ComfyUICatalogTests(unittest.TestCase):
    def setUp(self) -> None:
        self.payload = {
            "PromptNode": {
                "input": {"required": {"text": ["STRING"]}},
                "output": ["STRING"],
                "output_node": True,
            }
        }
        self.inventory = ComfyUIReadOnlyApiClient.parse_node_inventory(
            self.payload
        )
        self.node_class = {
            "class_type": "PromptNode",
            "tasks": ("image",),
            "required_input_schema_json": (("text", _schema("STRING")),),
            "optional_input_schema_json": (),
            "output_types": ("STRING",),
            "output_node": True,
        }
        self.package = self._package()
        self.node_catalog = ComfyUINodeAdmissionCatalog(
            catalog_id="comfyui-nodes",
            version="1.0.0",
            packages=(self.package,),
        )
        self.template = ComfyUIWorkflowTemplate(
            template_id="simple-prompt",
            version="1.0.0",
            task="image",
            required_node_package_ids=("example-core",),
            parameters=("prompt",),
            nodes=(
                ComfyUIWorkflowTemplateNode(
                    node_id="prompt",
                    class_type="PromptNode",
                    inputs={"text": ComfyUITemplateParameterRef("prompt")},
                ),
            ),
            output_node_ids=("prompt",),
            model_architectures=("diffusion-transformer",),
            artifact_formats=("safetensors",),
            modes=("text_to_image",),
        )
        self.template_catalog = ComfyUIWorkflowTemplateCatalog(
            catalog_id="comfyui-workflows",
            version="1.0.0",
            templates=(self.template,),
        )

    def _package(
        self,
        *,
        files: tuple[ComfyUINodePackageFile, ...] | None = None,
        review_status: str = "approved",
        prestartup_script_paths: tuple[str, ...] = (),
        review_evidence_id: str = "security-review-001",
        declared_capabilities: tuple[str, ...] = ("models.read",),
    ) -> ComfyUINodePackageAdmission:
        return ComfyUINodePackageAdmission(
            package_id="example-core",
            version="1.0.0",
            source_repository="https://github.com/example/comfy-node",
            source_revision="a" * 40,
            license_id="MIT",
            provenance_url="https://github.com/example/comfy-node/commit/" + "a" * 40,
            files=files or (
                ComfyUINodePackageFile(
                    relative_path="nodes.py",
                    size_bytes=32,
                    sha256=hashlib.sha256(b"reviewed node source").hexdigest(),
                ),
            ),
            dependencies=(),
            declared_capabilities=declared_capabilities,
            node_classes=(
                # The record is a reviewed schema declaration, not a live discovery.
                ComfyUINodeClassAdmission(**self.node_class),
            ),
            review_status=review_status,
            review_evidence_id=review_evidence_id,
            prestartup_script_paths=prestartup_script_paths,
        )

    def test_exact_package_and_node_schema_resolve_to_compiler_admission(self):
        admissions = self.node_catalog.resolve_for_template(
            self.template,
            inventory=self.inventory,
            installed_packages={
                "example-core": ComfyUIInstalledNodePackageIdentity(
                    "example-core", "1.0.0", self.package.fingerprint
                )
            },
        )
        self.assertEqual(tuple(admissions), ("PromptNode",))
        self.assertEqual(
            admissions["PromptNode"].package_fingerprint,
            self.package.fingerprint,
        )

    def test_noncanonical_or_duplicate_socket_schema_is_rejected(self):
        duplicate_key_schema = (
            '{"socket_type":"STRING","combo_options":[],'
            '"config":{},"config":{}}'
        )
        with self.assertRaises(ComfyUICatalogError) as raised:
            ComfyUINodeClassAdmission(
                class_type="PromptNode",
                tasks=("image",),
                required_input_schema_json=(("text", duplicate_key_schema),),
                optional_input_schema_json=(),
                output_types=("STRING",),
                output_node=True,
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_CLASS_ADMISSION_INVALID"
        )

    def test_package_fingerprint_mismatch_is_rejected(self):
        with self.assertRaises(ComfyUICatalogError) as raised:
            self.node_catalog.resolve_for_template(
                self.template,
                inventory=self.inventory,
                installed_packages={
                    "example-core": ComfyUIInstalledNodePackageIdentity(
                        "example-core", "1.0.0", "b" * 64
                    )
                },
            )
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_FINGERPRINT_MISMATCH",
        )

    def test_package_set_must_match_template_exactly(self):
        with self.assertRaises(ComfyUICatalogError) as raised:
            self.node_catalog.resolve_for_template(
                self.template,
                inventory=self.inventory,
                installed_packages={
                    "example-core": ComfyUIInstalledNodePackageIdentity(
                        "example-core", "1.0.0", self.package.fingerprint
                    ),
                    "unrelated": ComfyUIInstalledNodePackageIdentity(
                        "unrelated", "1.0.0", "c" * 64
                    ),
                },
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_SET_MISMATCH"
        )

    def test_exact_offline_dependency_closure_is_required(self):
        dependency_class = ComfyUINodeClassAdmission(
            class_type="DependencyNode",
            tasks=("image",),
            required_input_schema_json=(),
            optional_input_schema_json=(),
            output_types=("STRING",),
            output_node=False,
        )
        dependency_package = ComfyUINodePackageAdmission(
            package_id="example-wheel",
            version="2.1.0",
            source_repository="https://github.com/example/example-wheel",
            source_revision="b" * 40,
            license_id="MIT",
            provenance_url=(
                "https://github.com/example/example-wheel/commit/" + "b" * 40
            ),
            files=(
                ComfyUINodePackageFile(
                    relative_path="wheel.whl",
                    size_bytes=4,
                    sha256=hashlib.sha256(b"wheel").hexdigest(),
                ),
            ),
            dependencies=(),
            declared_capabilities=(),
            node_classes=(dependency_class,),
            review_status="approved",
            review_evidence_id="security-review-wheel",
        )
        dependency = ComfyUINodePackageDependency(
            package_id=dependency_package.package_id,
            version=dependency_package.version,
            package_fingerprint=dependency_package.fingerprint,
        )
        package = ComfyUINodePackageAdmission(
            package_id=self.package.package_id,
            version=self.package.version,
            source_repository=self.package.source_repository,
            source_revision=self.package.source_revision,
            license_id=self.package.license_id,
            provenance_url=self.package.provenance_url,
            files=self.package.files,
            dependencies=(dependency,),
            declared_capabilities=self.package.declared_capabilities,
            node_classes=self.package.node_classes,
            review_status="approved",
            review_evidence_id=self.package.review_evidence_id,
        )
        missing_dependency_catalog = ComfyUINodeAdmissionCatalog(
            catalog_id="comfyui-nodes",
            version="1.0.1",
            packages=(package,),
        )
        with self.assertRaises(ComfyUICatalogError) as raised:
            missing_dependency_catalog.resolve_for_template(
                self.template,
                inventory=self.inventory,
                installed_packages={
                    "example-core": ComfyUIInstalledNodePackageIdentity(
                        "example-core", "1.0.0", package.fingerprint
                    ),
                },
            )
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_DEPENDENCY_CLOSURE_INVALID",
        )
        catalog = ComfyUINodeAdmissionCatalog(
            catalog_id="comfyui-nodes",
            version="1.0.2",
            packages=(package, dependency_package),
        )
        with self.assertRaises(ComfyUICatalogError) as raised:
            catalog.resolve_for_template(
                self.template,
                inventory=self.inventory,
                installed_packages={
                    "example-core": ComfyUIInstalledNodePackageIdentity(
                        "example-core", "1.0.0", package.fingerprint
                    ),
                },
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_SET_MISMATCH"
        )
        admissions = catalog.resolve_for_template(
            self.template,
            inventory=self.inventory,
            installed_packages={
                "example-core": ComfyUIInstalledNodePackageIdentity(
                    "example-core", "1.0.0", package.fingerprint
                ),
                "example-wheel": ComfyUIInstalledNodePackageIdentity(
                    "example-wheel", "2.1.0", dependency_package.fingerprint
                ),
            },
        )
        self.assertIn("PromptNode", admissions)
        with self.assertRaises(ComfyUICatalogError) as raised:
            catalog.resolve_for_template(
                self.template,
                inventory=self.inventory,
                installed_packages={
                    "example-core": ComfyUIInstalledNodePackageIdentity(
                        "example-core", "1.0.0", package.fingerprint
                    ),
                    "example-wheel": ComfyUIInstalledNodePackageIdentity(
                        "example-wheel", "2.2.0", dependency_package.fingerprint
                    ),
                },
            )
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_NODE_PACKAGE_FINGERPRINT_MISMATCH",
        )

    def test_unapproved_or_revoked_package_is_not_resolved(self):
        blocked = self._package(review_status="revoked")
        catalog = ComfyUINodeAdmissionCatalog(
            catalog_id="comfyui-nodes",
            version="1.0.1",
            packages=(blocked,),
        )
        with self.assertRaises(ComfyUICatalogError) as raised:
            catalog.resolve_for_template(
                self.template,
                inventory=self.inventory,
                installed_packages={
                    "example-core": ComfyUIInstalledNodePackageIdentity(
                        "example-core", "1.0.0", blocked.fingerprint
                    )
                },
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_NOT_ADMITTED"
        )

    def test_live_schema_drift_is_rejected_by_catalog(self):
        altered = ComfyUIReadOnlyApiClient.parse_node_inventory({
            "PromptNode": {
                "input": {
                    "required": {
                        "text": ["STRING", {"default": "changed"}]
                    }
                },
                "output": ["STRING"],
                "output_node": True,
            }
        })
        with self.assertRaises(ComfyUICatalogError) as raised:
            self.node_catalog.resolve_for_template(
                self.template,
                inventory=altered,
                installed_packages={
                    "example-core": ComfyUIInstalledNodePackageIdentity(
                        "example-core", "1.0.0", self.package.fingerprint
                    )
                },
            )
        self.assertEqual(raised.exception.code, "COMFYUI_NODE_SCHEMA_DRIFT")

    def test_template_instantiation_binds_exact_version_and_fingerprint(self):
        catalog = ComfyUIWorkflowCatalog(
            node_admission_catalog=self.node_catalog,
            template_catalog=self.template_catalog,
        )
        resolution = catalog.resolve(
            "simple-prompt",
            "1.0.0",
            {"prompt": "hello"},
            inventory=self.inventory,
            installed_packages={
                "example-core": ComfyUIInstalledNodePackageIdentity(
                    "example-core", "1.0.0", self.package.fingerprint
                )
            },
        )
        spec = resolution.spec
        self.assertEqual(spec.workflow_id, "simple-prompt.v1_0_0")
        self.assertEqual(spec.template_fingerprint, self.template.fingerprint)
        self.assertEqual(spec.catalog_fingerprint, catalog.fingerprint)
        self.assertEqual(spec.nodes[0].inputs["text"], "hello")

    def test_template_requires_exact_parameter_set(self):
        for parameters in ({}, {"prompt": "hello", "extra": "value"}):
            with self.subTest(parameters=parameters), self.assertRaises(
                ComfyUICatalogError
            ):
                self.template.instantiate(
                    parameters, catalog_fingerprint=self.node_catalog.fingerprint
                )

    def test_compatible_template_resolution_uses_exact_model_capabilities(self):
        resolved = self.template_catalog.resolve_compatible(
            model_architecture="diffusion-transformer",
            task="image",
            artifact_format="safetensors",
            mode="text_to_image",
        )
        self.assertEqual(resolved, self.template)
        with self.assertRaises(ComfyUICatalogError) as raised:
            self.template_catalog.resolve_compatible(
                model_architecture="unknown-architecture",
                task="image",
                artifact_format="safetensors",
                mode="text_to_image",
            )
        self.assertEqual(raised.exception.code, "COMFYUI_WORKFLOW_TEMPLATE_NOT_FOUND")

    def test_compatible_template_resolution_rejects_ambiguous_catalog(self):
        second = replace(self.template, template_id="alternate-template")
        catalog = ComfyUIWorkflowTemplateCatalog(
            catalog_id="comfyui-workflows",
            version="1.0.1",
            templates=(self.template, second),
        )
        with self.assertRaises(ComfyUICatalogError) as raised:
            catalog.resolve_compatible(
                model_architecture="diffusion-transformer",
                task="image",
                artifact_format="safetensors",
                mode="text_to_image",
            )
        self.assertEqual(raised.exception.code, "COMFYUI_WORKFLOW_TEMPLATE_AMBIGUOUS")

    def test_template_fingerprint_binds_model_compatibility_declaration(self):
        changed = replace(
            self.template, model_architectures=("another-architecture",)
        )
        self.assertNotEqual(self.template.fingerprint, changed.fingerprint)

    def test_compatibility_resolution_rejects_malformed_task(self):
        with self.assertRaises(ComfyUICatalogError) as raised:
            self.template_catalog.resolve_compatible(
                model_architecture="diffusion-transformer",
                task=["image"],
                artifact_format="safetensors",
                mode="text_to_image",
            )
        self.assertEqual(
            raised.exception.code,
            "COMFYUI_WORKFLOW_TEMPLATE_COMPATIBILITY_INPUT_INVALID",
        )

    def test_template_requires_complete_compatibility_declaration(self):
        with self.assertRaises(ComfyUICatalogError) as raised:
            replace(self.template, modes=())
        self.assertEqual(
            raised.exception.code, "COMFYUI_WORKFLOW_TEMPLATE_INVALID"
        )

    def test_unknown_template_version_fails_closed(self):
        with self.assertRaises(ComfyUICatalogError) as raised:
            self.template_catalog.get("simple-prompt", "2.0.0")
        self.assertEqual(
            raised.exception.code, "COMFYUI_WORKFLOW_TEMPLATE_NOT_FOUND"
        )

    def test_compiler_fingerprint_binds_template_fingerprint(self):
        admissions = self.node_catalog.resolve_for_template(
            self.template,
            inventory=self.inventory,
            installed_packages={
                "example-core": ComfyUIInstalledNodePackageIdentity(
                    "example-core", "1.0.0", self.package.fingerprint
                )
            },
        )
        compiler = ComfyUIWorkflowCompiler()
        first = compiler.compile(
            self.template.instantiate(
                {"prompt": "hello"},
                catalog_fingerprint=self.node_catalog.fingerprint,
            ),
            inventory=self.inventory,
            admissions=admissions,
        )
        changed_template = ComfyUIWorkflowTemplate(
            template_id="simple-prompt",
            version="1.0.1",
            task="image",
            required_node_package_ids=("example-core",),
            parameters=("prompt",),
            nodes=(
                ComfyUIWorkflowTemplateNode(
                    node_id="prompt",
                    class_type="PromptNode",
                    inputs={"text": ComfyUITemplateParameterRef("prompt")},
                ),
            ),
            output_node_ids=("prompt",),
        )
        second = compiler.compile(
            changed_template.instantiate(
                {"prompt": "hello"},
                catalog_fingerprint=self.node_catalog.fingerprint,
            ),
            inventory=self.inventory,
            admissions=admissions,
        )
        self.assertNotEqual(first.fingerprint, second.fingerprint)

    def test_composed_catalog_revision_is_bound_into_compiled_graph(self):
        original_catalog = ComfyUIWorkflowCatalog(
            node_admission_catalog=self.node_catalog,
            template_catalog=self.template_catalog,
        )
        original = original_catalog.resolve(
            "simple-prompt",
            "1.0.0",
            {"prompt": "hello"},
            inventory=self.inventory,
            installed_packages={
                "example-core": ComfyUIInstalledNodePackageIdentity(
                    "example-core", "1.0.0", self.package.fingerprint
                )
            },
        )
        compiler = ComfyUIWorkflowCompiler()
        original_compiled = compiler.compile(
            original.spec,
            inventory=self.inventory,
            admissions=original.admissions,
        )

        re_reviewed_package = self._package(
            review_evidence_id="security-review-002"
        )
        re_reviewed_node_catalog = ComfyUINodeAdmissionCatalog(
            catalog_id="comfyui-nodes",
            version="1.0.1",
            packages=(re_reviewed_package,),
        )
        revised_catalog = ComfyUIWorkflowCatalog(
            node_admission_catalog=re_reviewed_node_catalog,
            template_catalog=self.template_catalog,
        )
        revised = revised_catalog.resolve(
            "simple-prompt",
            "1.0.0",
            {"prompt": "hello"},
            inventory=self.inventory,
            installed_packages={
                "example-core": ComfyUIInstalledNodePackageIdentity(
                    "example-core", "1.0.0", re_reviewed_package.fingerprint
                )
            },
        )
        revised_compiled = compiler.compile(
            revised.spec,
            inventory=self.inventory,
            admissions=revised.admissions,
        )
        self.assertNotEqual(
            original_catalog.fingerprint, revised_catalog.fingerprint
        )
        self.assertNotEqual(
            original_compiled.fingerprint, revised_compiled.fingerprint
        )

    def test_review_policy_changes_catalog_but_not_package_identity(self):
        revoked = self._package(review_status="revoked")
        self.assertEqual(self.package.fingerprint, revoked.fingerprint)
        revoked_catalog = ComfyUINodeAdmissionCatalog(
            catalog_id="comfyui-nodes",
            version="1.0.0",
            packages=(revoked,),
        )
        self.assertNotEqual(
            self.node_catalog.fingerprint, revoked_catalog.fingerprint
        )

    def test_package_file_inventory_changes_package_fingerprint(self):
        changed = self._package(files=(
            ComfyUINodePackageFile(
                relative_path="nodes.py",
                size_bytes=33,
                sha256=hashlib.sha256(b"changed node source").hexdigest(),
            ),
        ))
        self.assertNotEqual(self.package.fingerprint, changed.fingerprint)

    def test_approved_package_with_prestartup_script_is_rejected(self):
        with self.assertRaises(ComfyUICatalogError) as raised:
            self._package(
                files=(
                    ComfyUINodePackageFile(
                        relative_path="nodes.py",
                        size_bytes=32,
                        sha256=hashlib.sha256(b"reviewed node source").hexdigest(),
                    ),
                    ComfyUINodePackageFile(
                        relative_path="prestartup_script.py",
                        size_bytes=16,
                        sha256=hashlib.sha256(b"startup script").hexdigest(),
                    ),
                ),
                prestartup_script_paths=("prestartup_script.py",),
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_POLICY_BLOCKED"
        )

    def test_approved_package_with_network_capability_is_rejected(self):
        with self.assertRaises(ComfyUICatalogError) as raised:
            self._package(
                declared_capabilities=("models.read", "network.egress")
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_POLICY_BLOCKED"
        )

    def test_template_node_id_must_match_compiler_contract(self):
        with self.assertRaises(ComfyUICatalogError) as raised:
            ComfyUIWorkflowTemplateNode(
                node_id="invalid.node",
                class_type="PromptNode",
                inputs={"text": ComfyUITemplateParameterRef("prompt")},
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_WORKFLOW_TEMPLATE_NODE_INVALID"
        )

    def test_path_traversal_in_package_file_inventory_is_rejected(self):
        with self.assertRaises(ComfyUICatalogError) as raised:
            ComfyUINodePackageFile(
                relative_path="../escape.py",
                size_bytes=10,
                sha256="d" * 64,
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_PACKAGE_FILE_INVALID"
        )

    def test_resolved_node_admissions_mapping_is_immutable(self):
        self.assertEqual(
            self.node_catalog.fingerprint,
            self.node_catalog.fingerprint,
        )
        with self.assertRaises(TypeError):
            self.node_catalog.resolve_for_template(
                self.template,
                inventory=self.inventory,
                installed_packages={
                    "example-core": ComfyUIInstalledNodePackageIdentity(
                        "example-core", "1.0.0", self.package.fingerprint
                    )
                },
            )["PromptNode"] = None


if __name__ == "__main__":
    unittest.main()
