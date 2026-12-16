import unittest

from agent.inference.runtime_manifest_contract import (
    RuntimeArchiveContract,
    RuntimeContractPackage,
    RuntimeDependency,
    RuntimeEntrypoint,
    RuntimeManifestContract,
    RuntimeResourceRequirements,
)
from agent.inference.runtime_manifest_v2_dependencies import (
    RuntimeDependencyResolutionError,
    resolve_required_dependency_closure,
)


TARGET = ("darwin", "arm64", "metal", "macos-arm64")


def package(runtime_id, version="1.0.0", dependencies=(), target=TARGET):
    os_name, architecture, backend, abi = target
    return RuntimeContractPackage(
        runtime_id=runtime_id,
        version=version,
        release_id=f"{runtime_id}-{version}",
        os_name=os_name,
        architecture=architecture,
        backend=backend,
        abi=abi,
        minimum_app_version="1.0.0",
        artifact_url=f"https://runtime.example.test/{runtime_id}-{version}.zip",
        archive=RuntimeArchiveContract(
            format="zip",
            size_bytes=1,
            unpacked_size_bytes=1,
            sha256="a" * 64,
            max_entries=10,
            allow_symlinks=False,
        ),
        entrypoint=RuntimeEntrypoint(path="bin/runtime", kind="native_executable"),
        resources=RuntimeResourceRequirements(
            minimum_ram_bytes=1,
            download_bytes=1,
            unpacked_bytes=1,
            rollback_reserve_bytes=1,
        ),
        dependencies=tuple(dependencies),
        required_capabilities=(),
    )


class RuntimeManifestV2DependencyTests(unittest.TestCase):
    def test_resolves_required_dependencies_in_dependency_first_order(self):
        base = package("base")
        helper = package("helper", dependencies=(RuntimeDependency("base", "1.0.0", True),))
        root = package(
            "engine",
            dependencies=(
                RuntimeDependency("helper", "1.0.0", True),
                RuntimeDependency("optional-tool", "9.0.0", False),
            ),
        )
        contract = RuntimeManifestContract(schema_version=2, packages=(root, helper, base))

        result = resolve_required_dependency_closure(
            contract, runtime_id="engine", target=TARGET
        )

        self.assertEqual([item.runtime_id for item in result], ["base", "helper", "engine"])

    def test_rejects_missing_required_dependency(self):
        root = package("engine", dependencies=(RuntimeDependency("base", "1.0.0", True),))
        contract = RuntimeManifestContract(schema_version=2, packages=(root,))
        with self.assertRaisesRegex(RuntimeDependencyResolutionError, "runtime_dependency_missing"):
            resolve_required_dependency_closure(contract, runtime_id="engine", target=TARGET)

    def test_rejects_dependency_version_mismatch(self):
        base = package("base", version="2.0.0")
        root = package("engine", dependencies=(RuntimeDependency("base", "1.0.0", True),))
        contract = RuntimeManifestContract(schema_version=2, packages=(root, base))
        with self.assertRaisesRegex(RuntimeDependencyResolutionError, "runtime_dependency_version_mismatch"):
            resolve_required_dependency_closure(contract, runtime_id="engine", target=TARGET)

    def test_rejects_dependency_cycle(self):
        left = package("left", dependencies=(RuntimeDependency("right", "1.0.0", True),))
        right = package("right", dependencies=(RuntimeDependency("left", "1.0.0", True),))
        contract = RuntimeManifestContract(schema_version=2, packages=(left, right))
        with self.assertRaisesRegex(RuntimeDependencyResolutionError, "runtime_dependency_cycle"):
            resolve_required_dependency_closure(contract, runtime_id="left", target=TARGET)

    def test_rejects_ambiguous_root_without_explicit_version(self):
        first = package("engine", version="1.0.0")
        second = package("engine", version="2.0.0")
        contract = RuntimeManifestContract(schema_version=2, packages=(first, second))
        with self.assertRaisesRegex(RuntimeDependencyResolutionError, "runtime_candidate_ambiguous"):
            resolve_required_dependency_closure(contract, runtime_id="engine", target=TARGET)

    def test_selects_exact_root_version(self):
        first = package("engine", version="1.0.0")
        second = package("engine", version="2.0.0")
        contract = RuntimeManifestContract(schema_version=2, packages=(first, second))
        result = resolve_required_dependency_closure(
            contract, runtime_id="engine", version="2.0.0", target=TARGET
        )
        self.assertEqual([(item.runtime_id, item.version) for item in result], [("engine", "2.0.0")])


if __name__ == "__main__":
    unittest.main()
