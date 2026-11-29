from __future__ import annotations

import unittest
from dataclasses import replace
from datetime import UTC, datetime
from types import MappingProxyType

from agent.inference.runtime_catalog import (
    RuntimeCatalogResolutionError,
    TrustedRuntimeCatalogResolver,
)
from agent.inference.runtime_manifest_contract import (
    RuntimeArchiveContract,
    RuntimeContractPackage,
    RuntimeDependency,
    RuntimeEntrypoint,
    RuntimeManifestContract,
    RuntimeModelCompatibility,
    RuntimeProbePolicyContract,
    RuntimePythonEnvironmentContract,
    RuntimePythonWheelContract,
    RuntimeResourceRequirements,
)
from agent.inference.runtime_manifest_signatures import VerifiedRuntimeManifest
from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2

TARGET = ("darwin", "arm64", "metal", "macos-arm64")


def package(
    runtime_id: str,
    version: str = "1.0.0",
    *,
    dependencies: tuple[RuntimeDependency, ...] = (),
    target: tuple[str, str, str, str] = TARGET,
    license_id: str | None = "MIT",
    source_revision: str | None = "a" * 40,
) -> RuntimeContractPackage:
    os_name, architecture, backend, abi = target
    return RuntimeContractPackage(
        runtime_id=runtime_id,
        version=version,
        release_id=f"{runtime_id}-release",
        os_name=os_name,
        architecture=architecture,
        backend=backend,
        abi=abi,
        minimum_app_version="1.0.0",
        artifact_url="https://downloads.example.test/runtime.zip",
        archive=RuntimeArchiveContract(
            format="zip",
            size_bytes=1024,
            unpacked_size_bytes=2048,
            sha256=(runtime_id.encode().hex() + "0" * 64)[:64],
            max_entries=10,
            allow_symlinks=False,
        ),
        entrypoint=RuntimeEntrypoint("bin/runtime", "native_executable"),
        resources=RuntimeResourceRequirements(
            minimum_ram_bytes=1024,
            download_bytes=1024,
            unpacked_bytes=2048,
            rollback_reserve_bytes=0,
        ),
        dependencies=dependencies,
        required_capabilities=("gguf-inference",),
        license_id=license_id,
        source_url="https://github.com/example/runtime",
        source_revision=source_revision,
        provenance_url="https://github.com/example/runtime/attestations/1",
    )


def trusted_manifest(*packages: RuntimeContractPackage, digest: str = "a" * 64):
    now = datetime.now(UTC)
    verified = VerifiedRuntimeManifest(
        payload=b"signed-payload",
        manifest=MappingProxyType({}),
        manifest_sequence=7,
        payload_sha256=digest,
        issued_at=now,
        expires_at=now.replace(year=now.year + 1),
    )
    return TrustedRuntimeManifestV2(
        verified=verified,
        contract=RuntimeManifestContract(schema_version=2, packages=tuple(packages)),
    )


class TrustedRuntimeCatalogResolverTests(unittest.TestCase):
    def setUp(self):
        self.resolver = TrustedRuntimeCatalogResolver()

    def resolve(self, manifest, *, target=TARGET, capabilities=("gguf-inference",)):
        return self.resolver.resolve(
            manifest,
            target=target,
            app_version="1.2.0",
            capabilities=capabilities,
        )

    def test_resolves_exact_target_and_required_dependency_closure(self):
        base = package("base")
        engine = package(
            "engine",
            dependencies=(RuntimeDependency("base", "1.0.0", True),),
        )
        result = self.resolve(trusted_manifest(engine, base))
        self.assertEqual(
            {candidate.runtime_id for candidate in result.candidates},
            {"base", "engine"},
        )
        candidate = next(
            candidate
            for candidate in result.candidates
            if candidate.runtime_id == "engine"
        )
        self.assertEqual(candidate.version, "1.0.0")
        self.assertEqual(
            [(item.runtime_id, item.version) for item in candidate.dependency_closure],
            [("base", "1.0.0"), ("engine", "1.0.0")],
        )
        self.assertTrue(candidate.version_pinned)
        self.assertTrue(candidate.review_metadata_complete)

    def test_excludes_wrong_target_and_missing_capabilities(self):
        other_target = ("windows", "x86_64", "cuda", "windows-amd64")
        result = self.resolve(
            trusted_manifest(
                package("wrong-target", target=other_target),
                replace(
                    package("missing-capability"),
                    required_capabilities=("cuda-inference",),
                ),
            )
        )
        self.assertEqual(result.candidates, ())

    def test_reports_missing_dependency_without_partial_candidate(self):
        engine = package(
            "engine",
            dependencies=(RuntimeDependency("base", "1.0.0", True),),
        )
        result = self.resolve(trusted_manifest(engine))
        self.assertEqual(result.candidates, ())
        self.assertEqual(result.rejections[0].reason_code, "runtime_dependency_missing")

    def test_rejects_dependency_missing_required_capability(self):
        base = replace(package("base"), required_capabilities=("gpu-inference",))
        engine = package(
            "engine",
            dependencies=(RuntimeDependency("base", "1.0.0", True),),
        )
        result = self.resolve(trusted_manifest(engine, base))
        self.assertEqual(result.candidates, ())
        self.assertEqual(
            result.rejections[0].reason_code,
            "runtime_dependency_not_compatible",
        )

    def test_rejects_dependency_with_higher_minimum_app_version(self):
        base = replace(package("base"), minimum_app_version="2.0.0")
        engine = package(
            "engine",
            dependencies=(RuntimeDependency("base", "1.0.0", True),),
        )
        result = self.resolve(trusted_manifest(engine, base))
        self.assertEqual(result.candidates, ())
        self.assertEqual(
            result.rejections[0].reason_code,
            "runtime_dependency_not_compatible",
        )

    def test_returns_each_exact_manifest_version_without_implicit_upgrade(self):
        result = self.resolve(
            trusted_manifest(package("engine", "1.0.0"), package("engine", "2.0.0"))
        )
        self.assertEqual(
            [candidate.version for candidate in result.candidates],
            ["1.0.0", "2.0.0"],
        )
        self.assertTrue(all(candidate.version_pinned for candidate in result.candidates))

    def test_fingerprint_binds_signed_package_provenance(self):
        first = self.resolve(
            trusted_manifest(package("engine", source_revision="a" * 40))
        ).candidates[0]
        second = self.resolve(
            trusted_manifest(package("engine", source_revision="b" * 40))
        ).candidates[0]
        self.assertNotEqual(first.candidate_fingerprint, second.candidate_fingerprint)

    def test_fingerprint_binds_signed_probe_policy(self):
        first_policy = RuntimeProbePolicyContract(
            health_arguments=("--health",),
            capability_arguments=("--capabilities",),
            timeout_seconds=5.0,
            environment=(),
        )
        second_policy = RuntimeProbePolicyContract(
            health_arguments=("--version",),
            capability_arguments=("--capabilities",),
            timeout_seconds=5.0,
            environment=(),
        )
        first = self.resolve(
            trusted_manifest(replace(package("engine"), probe_policy=first_policy))
        ).candidates[0]
        second = self.resolve(
            trusted_manifest(replace(package("engine"), probe_policy=second_policy))
        ).candidates[0]
        self.assertNotEqual(first.candidate_fingerprint, second.candidate_fingerprint)

    def test_fingerprint_binds_signed_model_compatibility_profile(self):
        first_profile = RuntimeModelCompatibility(
            formats=("gguf",),
            architectures=("llama",),
            tasks=("text_generation",),
            capabilities=("model.format.gguf", "model.task.text_generation"),
        )
        second_profile = RuntimeModelCompatibility(
            formats=("gguf",),
            architectures=("mistral",),
            tasks=("text_generation",),
            capabilities=("model.format.gguf", "model.task.text_generation"),
        )
        first = self.resolve(
            trusted_manifest(replace(package("engine"), model_compatibility=first_profile))
        ).candidates[0]
        second = self.resolve(
            trusted_manifest(replace(package("engine"), model_compatibility=second_profile))
        ).candidates[0]
        self.assertNotEqual(first.candidate_fingerprint, second.candidate_fingerprint)

    def test_fingerprint_binds_signed_python_environment_and_every_wheel_field(self):
        first_environment = RuntimePythonEnvironmentContract(
            implementation="cpython",
            version="3.14",
            wheelhouse_path="python/wheelhouse",
            venv_path="python/venv",
            max_installed_bytes=1024**3,
            wheels=(
                RuntimePythonWheelContract(
                    project="numpy",
                    version="2.3.1",
                    filename="numpy-2.3.1-py3-none-any.whl",
                    sha256="b" * 64,
                    size_bytes=1024,
                ),
            ),
        )
        changed_wheel = replace(
            first_environment,
            wheels=(
                replace(first_environment.wheels[0], sha256="c" * 64),
            ),
        )
        first = self.resolve(
            trusted_manifest(replace(package("engine"), python_environment=first_environment))
        ).candidates[0]
        second = self.resolve(
            trusted_manifest(replace(package("engine"), python_environment=changed_wheel))
        ).candidates[0]
        self.assertNotEqual(first.candidate_fingerprint, second.candidate_fingerprint)

    def test_python_environment_candidate_fails_closed_on_windows_target(self):
        environment = RuntimePythonEnvironmentContract(
            implementation="cpython",
            version="3.14",
            wheelhouse_path="python/wheelhouse",
            venv_path="python/venv",
            max_installed_bytes=1024**3,
            wheels=(
                RuntimePythonWheelContract(
                    project="numpy",
                    version="2.3.1",
                    filename="numpy-2.3.1-py3-none-any.whl",
                    sha256="b" * 64,
                    size_bytes=1024,
                ),
            ),
        )
        windows_package = replace(
            package("windows-engine", target=("windows", "x86_64", "cpu", "windows-amd64")),
            python_environment=environment,
        )
        result = self.resolve(
            trusted_manifest(windows_package),
            target=("windows", "x86_64", "cpu", "windows-amd64"),
        )
        self.assertEqual(result.candidates, ())
        self.assertEqual(
            result.rejections[0].reason_code,
            "runtime_python_environment_host_unsupported",
        )

    def test_candidate_fingerprint_is_deterministic(self):
        manifest = trusted_manifest(package("engine"))
        first = self.resolve(manifest).candidates[0].candidate_fingerprint
        second = self.resolve(manifest).candidates[0].candidate_fingerprint
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_fingerprint_binds_manifest_digest(self):
        package_record = package("engine")
        first = self.resolve(trusted_manifest(package_record, digest="a" * 64)).candidates[0]
        second = self.resolve(trusted_manifest(package_record, digest="b" * 64)).candidates[0]
        self.assertNotEqual(first.candidate_fingerprint, second.candidate_fingerprint)

    def test_incomplete_license_or_provenance_is_visible_but_not_review_ready(self):
        candidate = self.resolve(
            trusted_manifest(package("engine", license_id=None))
        ).candidates[0]
        self.assertFalse(candidate.review_metadata_complete)
        self.assertEqual(candidate.package.license_id, None)

    def test_rejects_untrusted_manifest_input(self):
        with self.assertRaisesRegex(
            RuntimeCatalogResolutionError, "trusted_v2_manifest_required"
        ):
            self.resolver.resolve(
                object(),
                target=TARGET,
                app_version="1.2.0",
                capabilities=("gguf-inference",),
            )

    def test_rejects_duplicate_capability_input(self):
        with self.assertRaisesRegex(
            RuntimeCatalogResolutionError, "invalid_runtime_capabilities"
        ):
            self.resolver.resolve(
                trusted_manifest(package("engine")),
                target=TARGET,
                app_version="1.2.0",
                capabilities=("gguf-inference", "gguf-inference"),
            )


if __name__ == "__main__":
    unittest.main()
