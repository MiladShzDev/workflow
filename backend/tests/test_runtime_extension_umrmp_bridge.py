from __future__ import annotations

import unittest
from dataclasses import replace

from agent.inference.runtime_catalog import RuntimeCatalogCandidate
from agent.inference.runtime_extension_contract import (
    RuntimeExtensionArtifact,
    RuntimeExtensionDependency,
    RuntimeExtensionDescriptor,
    RuntimeExtensionTarget,
)
from agent.inference.runtime_extension_descriptor_trust import (
    VerifiedRuntimeExtensionDescriptor,
)
from agent.inference.runtime_extension_resolution import (
    PlannedRuntime,
    RuntimeInstallPlan,
)
from agent.inference.runtime_extension_umrmp_bridge import (
    RuntimeExtensionUMRMPBridgeError,
    validate_runtime_extension_candidate_binding,
)
from agent.inference.runtime_manifest_contract import (
    RuntimeArchiveContract,
    RuntimeContractPackage,
    RuntimeEntrypoint,
    RuntimeProbePolicyContract,
    RuntimeResourceRequirements,
)


class RuntimeExtensionUMRMPBridgeTests(unittest.TestCase):
    def setUp(self):
        self.target = RuntimeExtensionTarget(
            target_id="darwin-arm64-metal",
            operating_system="darwin",
            architecture="arm64",
            abi="macos-arm64",
            accelerator="metal",
        )
        self.artifact = RuntimeExtensionArtifact(
            artifact_id="runtime-darwin-arm64",
            target_id=self.target.target_id,
            source_ref="https://github.com/acme/runtime/releases/download/v1.2.3/runtime.zip",
            media_type="application/zip",
            size_bytes=1024,
            sha256="a" * 64,
            signature_ref=None,
        )
        self.descriptor = RuntimeExtensionDescriptor(
            descriptor_id="acme.runtime.v1",
            publisher_id="acme",
            publisher_name="Acme",
            publisher_homepage="https://acme.example",
            runtime_id="acme-runtime",
            runtime_name="Acme Runtime",
            version="1.2.3",
            source_kind="github_release",
            source_origin="https://github.com",
            source_repository="acme/runtime",
            targets=(self.target,),
            artifacts=(self.artifact,),
            requirements=(),
            dependencies=(),
            installer_adapter_id="archive-installer.v1",
            install_operations=(
                "download_artifact",
                "verify_sha256",
                "extract_archive",
                "register_runtime",
            ),
            inference_protocol="openai_http",
            supported_formats=("gguf",),
            supported_tasks=("text_generation",),
            probes=(),
        )
        self.verified = VerifiedRuntimeExtensionDescriptor(
            descriptor=self.descriptor,
            signing_key_id="acme-release",
            payload_sha256="b" * 64,
        )
        self.plan = RuntimeInstallPlan(
            runtimes=(PlannedRuntime(self.descriptor, self.target, ()),),
            root_runtime_id=self.descriptor.runtime_id,
            root_version=self.descriptor.version,
            installable=True,
            blocking_reasons=(),
            warnings=(),
        )
        self.package = RuntimeContractPackage(
            runtime_id=self.descriptor.runtime_id,
            version=self.descriptor.version,
            release_id="release-1",
            os_name="darwin",
            architecture="arm64",
            backend="metal",
            abi="macos-arm64",
            minimum_app_version="0.1.0",
            artifact_url=self.artifact.source_ref,
            archive=RuntimeArchiveContract(
                format="zip",
                size_bytes=1024,
                unpacked_size_bytes=4096,
                sha256="a" * 64,
                max_entries=128,
                allow_symlinks=False,
            ),
            entrypoint=RuntimeEntrypoint(
                path="bin/runtime",
                kind="native_executable",
            ),
            resources=RuntimeResourceRequirements(
                minimum_ram_bytes=1024,
                download_bytes=1024,
                unpacked_bytes=4096,
                rollback_reserve_bytes=0,
            ),
            dependencies=(),
            required_capabilities=(),
            license_id="MIT",
            source_url="https://github.com/acme/runtime",
            source_revision="v1.2.3",
            provenance_url="https://github.com/acme/runtime/releases/tag/v1.2.3",
            probe_policy=RuntimeProbePolicyContract(
                health_arguments=("--version",),
                capability_arguments=(),
                timeout_seconds=10,
                environment=(),
            ),
        )
        self.candidate = RuntimeCatalogCandidate(
            runtime_id=self.package.runtime_id,
            version=self.package.version,
            target=self.package.target,
            manifest_sequence=7,
            manifest_sha256="c" * 64,
            candidate_fingerprint="d" * 64,
            package=self.package,
            dependency_closure=(self.package,),
            review_metadata_complete=True,
        )

    def test_binds_verified_descriptor_to_exact_signed_package(self):
        result = validate_runtime_extension_candidate_binding(
            verified_descriptor=self.verified,
            plan=self.plan,
            candidate=self.candidate,
        )
        self.assertIs(result, self.candidate)

    def test_rejects_artifact_digest_or_url_mismatch(self):
        changed_archive = replace(self.package.archive, sha256="e" * 64)
        changed_package = replace(self.package, archive=changed_archive)
        candidate = replace(
            self.candidate,
            package=changed_package,
            dependency_closure=(changed_package,),
        )
        with self.assertRaisesRegex(
            RuntimeExtensionUMRMPBridgeError,
            "signed_candidate_artifact_binding_mismatch",
        ):
            validate_runtime_extension_candidate_binding(
                verified_descriptor=self.verified,
                plan=self.plan,
                candidate=candidate,
            )

    def test_rejects_manifest_source_repository_mismatch(self):
        package = replace(
            self.package,
            source_url="https://github.com/other/runtime",
        )
        candidate = replace(
            self.candidate,
            package=package,
            dependency_closure=(package,),
        )
        with self.assertRaisesRegex(
            RuntimeExtensionUMRMPBridgeError,
            "signed_candidate_source_binding_mismatch",
        ):
            validate_runtime_extension_candidate_binding(
                verified_descriptor=self.verified,
                plan=self.plan,
                candidate=candidate,
            )

    def test_rejects_unsupported_installer_operations(self):
        descriptor = replace(
            self.descriptor,
            install_operations=("install_python_wheel", "register_runtime"),
        )
        verified = replace(self.verified, descriptor=descriptor)
        plan = replace(
            self.plan,
            runtimes=(PlannedRuntime(descriptor, self.target, ()),),
        )
        with self.assertRaisesRegex(
            RuntimeExtensionUMRMPBridgeError,
            "extension_installer_contract_unsupported",
        ):
            validate_runtime_extension_candidate_binding(
                verified_descriptor=verified,
                plan=plan,
                candidate=self.candidate,
            )

    def test_rejects_manifest_dependency_closure_not_matching_plan(self):
        descriptor = replace(
            self.descriptor,
            dependencies=(
                RuntimeExtensionDependency(
                    runtime_id="helper-runtime",
                    version="2.0.0",
                    required=True,
                ),
            ),
        )
        verified = replace(self.verified, descriptor=descriptor)
        plan = replace(
            self.plan,
            runtimes=(PlannedRuntime(descriptor, self.target, ()),),
        )
        with self.assertRaisesRegex(
            RuntimeExtensionUMRMPBridgeError,
            "extension_plan_dependency_missing",
        ):
            validate_runtime_extension_candidate_binding(
                verified_descriptor=verified,
                plan=plan,
                candidate=self.candidate,
            )

    def test_rejects_missing_signed_probe_policy(self):
        package = replace(self.package, probe_policy=None)
        candidate = replace(
            self.candidate,
            package=package,
            dependency_closure=(package,),
        )
        with self.assertRaisesRegex(
            RuntimeExtensionUMRMPBridgeError,
            "signed_candidate_install_policy_incomplete",
        ):
            validate_runtime_extension_candidate_binding(
                verified_descriptor=self.verified,
                plan=self.plan,
                candidate=candidate,
            )

    def test_rejects_candidate_target_mismatch(self):
        candidate = replace(
            self.candidate,
            target=("darwin", "arm64", "cpu", "macos-arm64"),
            package=replace(self.package, backend="cpu"),
            dependency_closure=(replace(self.package, backend="cpu"),),
        )
        with self.assertRaises(RuntimeExtensionUMRMPBridgeError):
            validate_runtime_extension_candidate_binding(
                verified_descriptor=self.verified,
                plan=self.plan,
                candidate=candidate,
            )


if __name__ == "__main__":
    unittest.main()
