from __future__ import annotations

import json
import unittest

from agent.inference.runtime_extension_contract import (
    parse_runtime_extension_descriptor,
)
from agent.inference.runtime_extension_resolution import (
    HostCapability,
    HostCapabilityInventory,
    RuntimePlanError,
    RuntimeSourceConnectorRegistry,
    RuntimeSourceRegistryError,
    build_host_capability_inventory,
    compile_runtime_install_plan,
)


def payload(runtime_id="acme-runtime", version="1.2.3", dependencies=None):
    return {
        "schema_version": 1, "descriptor_id": f"{runtime_id}.descriptor",
        "publisher": {"publisher_id": "acme", "display_name": "Acme", "homepage": "https://acme.example"},
        "runtime": {"runtime_id": runtime_id, "display_name": runtime_id, "version": version},
        "source": {"kind": "github_release", "origin": "https://github.com", "repository": "acme/runtime"},
        "targets": [{"target_id": "linux-x64", "operating_system": "linux", "architecture": "x86_64", "abi": "gnu"}],
        "artifacts": [{"artifact_id": "binary", "target_id": "linux-x64", "source_ref": "asset:binary",
                       "media_type": "application/zip", "size_bytes": 100, "sha256": "a" * 64}],
        "requirements": [{"requirement_id": "ram", "kind": "memory", "name": "ram_gib",
                          "constraint": ">=8", "required": True}],
        "dependencies": dependencies or [],
        "installation": {"adapter_id": "archive.v1", "operations": ["download_artifact", "verify_sha256",
                           "extract_archive", "register_runtime"]},
        "inference": {"protocol": "openai_http", "formats": ["gguf"], "tasks": ["text_generation"]},
        "probes": [{"probe_id": "health", "kind": "http_health", "timeout_seconds": 5}],
    }


class Connector:
    source_kind = "github_release"
    allowed_origins = ("https://github.com",)

    def __init__(self, values, connector_id="test_connector"):
        self.values = values
        self.connector_id = connector_id

    def discover(self, query, limit):
        return self.values


class RuntimeExtensionResolutionTests(unittest.TestCase):
    def setUp(self):
        self.host = HostCapabilityInventory(
            operating_system="linux", architecture="x86_64", abi="gnu",
            accelerator=None, capabilities=(HostCapability("memory", "ram_gib", 16),),
        )

    def test_host_inventory_uses_measured_profile_without_guessing(self):
        from types import SimpleNamespace

        profile = SimpleNamespace(
            os_name="Darwin", architecture="aarch64",
            total_ram_bytes=16 * 1024**3, available_ram_bytes=8 * 1024**3,
            available_storage_bytes=100 * 1024**3, accelerator="Apple M-series",
            accelerator_memory_bytes=8 * 1024**3, available_device_memory_bytes=None,
        )
        inventory = build_host_capability_inventory(
            profile, abi="macos-arm64", accelerator="metal"
        )
        self.assertEqual(inventory.operating_system, "darwin")
        self.assertEqual(inventory.architecture, "arm64")
        self.assertEqual(inventory.accelerator, "metal")
        values = {(item.kind, item.name): item.value for item in inventory.capabilities}
        self.assertEqual(values[("memory", "total_bytes")], 16 * 1024**3)
        self.assertEqual(values[("memory", "ram_gib")], 16.0)
        self.assertEqual(values[("storage", "available_bytes")], 100 * 1024**3)
        self.assertEqual(values[("storage", "available_storage_gib")], 100.0)
        self.assertEqual(values[("gpu", "device_name")], "Apple M-series")

    def test_host_inventory_rejects_unsupported_architecture(self):
        from types import SimpleNamespace

        with self.assertRaisesRegex(RuntimePlanError, "host_architecture_unsupported"):
            build_host_capability_inventory(
                SimpleNamespace(os_name="linux", architecture="riscv64"),
                abi="gnu", accelerator="cpu",
            )

    def test_dynamic_connector_discovers_runtime_not_in_compiled_catalog(self):
        registry = RuntimeSourceConnectorRegistry()
        registry.register(Connector([json.dumps(payload("new-runtime"))]))
        results = registry.discover(query="new", limit_per_source=4)
        self.assertEqual(results[0].descriptor.runtime_id, "new-runtime")
        self.assertEqual(results[0].trust_state, "unverified")
        self.assertEqual(results[0].compatibility_state, "not_assessed")

    def test_source_admission_honors_registered_repository_pin(self):
        class PinnedConnector(Connector):
            allowed_repositories = ("acme/runtime",)

        registry = RuntimeSourceConnectorRegistry()
        registry.register(PinnedConnector([]))
        self.assertTrue(
            registry.allows_source(
                "github_release", "https://github.com", "acme/runtime"
            )
        )
        self.assertFalse(
            registry.allows_source(
                "github_release", "https://github.com", "other/runtime"
            )
        )
        self.assertFalse(
            registry.allows_source(
                "github_release", "https://example.com", "acme/runtime"
            )
        )

    def test_multiple_connectors_can_share_source_kind(self):
        registry = RuntimeSourceConnectorRegistry()
        registry.register(
            Connector([json.dumps(payload("first-runtime"))], "github_one")
        )
        registry.register(
            Connector([json.dumps(payload("second-runtime"))], "github_two")
        )
        results = registry.discover(
            source_kinds=("github_release",), limit_per_source=2
        )
        self.assertEqual(
            {item.descriptor.runtime_id for item in results},
            {"first-runtime", "second-runtime"},
        )

    def test_connector_rejects_unapproved_origin(self):
        raw = payload()
        raw["source"]["origin"] = "https://attacker.example"
        registry = RuntimeSourceConnectorRegistry()
        registry.register(Connector([json.dumps(raw)]))
        with self.assertRaisesRegex(RuntimeSourceRegistryError, "runtime_source_origin_not_allowed"):
            registry.discover()

    def test_connector_rejects_source_kind_mismatch(self):
        raw = payload()
        raw["source"]["kind"] = "pypi"
        registry = RuntimeSourceConnectorRegistry()
        registry.register(Connector([json.dumps(raw)]))
        with self.assertRaisesRegex(RuntimeSourceRegistryError, "runtime_source_kind_mismatch"):
            registry.discover()

    def test_connector_result_limit_is_enforced(self):
        registry = RuntimeSourceConnectorRegistry()
        registry.register(Connector([json.dumps(payload()), json.dumps(payload("other"))]))
        with self.assertRaisesRegex(RuntimeSourceRegistryError, "runtime_source_result_limit_exceeded"):
            registry.discover(limit_per_source=1)

    def test_dependency_first_plan_for_dynamic_runtime(self):
        root = payload(dependencies=[{"runtime_id": "helper", "version": "2.0", "required": True}])
        helper = payload("helper", "2.0")
        plan = compile_runtime_install_plan(
            [parse_runtime_extension_descriptor(json.dumps(root)),
             parse_runtime_extension_descriptor(json.dumps(helper))],
            runtime_id="acme-runtime", version="1.2.3", host=self.host,
        )
        self.assertTrue(plan.installable)
        self.assertEqual([item.descriptor.runtime_id for item in plan.runtimes],
                         ["helper", "acme-runtime"])

    def test_unsatisfied_requirement_blocks_plan(self):
        host = HostCapabilityInventory("linux", "x86_64", "gnu", None,
                                        (HostCapability("memory", "ram_gib", 4),))
        plan = compile_runtime_install_plan(
            [parse_runtime_extension_descriptor(json.dumps(payload()))],
            runtime_id="acme-runtime", version="1.2.3", host=host,
        )
        self.assertFalse(plan.installable)
        self.assertTrue(any("HOST_CAPABILITY_CONSTRAINT_UNSATISFIED" in item
                            for item in plan.blocking_reasons))

    def test_optional_dependency_is_warning(self):
        raw = payload(dependencies=[{"runtime_id": "optional-helper", "version": "1.0",
                                     "required": False}])
        plan = compile_runtime_install_plan(
            [parse_runtime_extension_descriptor(json.dumps(raw))],
            runtime_id="acme-runtime", version="1.2.3", host=self.host,
        )
        self.assertTrue(plan.installable)
        self.assertIn("OPTIONAL_RUNTIME_DEPENDENCY_MISSING:optional-helper", plan.warnings)

    def test_dependency_cycle_fails_closed(self):
        first = payload(dependencies=[{"runtime_id": "helper", "version": "1.0", "required": True}])
        second = payload("helper", "1.0", [{"runtime_id": "acme-runtime", "version": "1.2.3",
                                            "required": True}])
        with self.assertRaisesRegex(RuntimePlanError, "runtime_dependency_cycle"):
            compile_runtime_install_plan(
                [parse_runtime_extension_descriptor(json.dumps(first)),
                 parse_runtime_extension_descriptor(json.dumps(second))],
                runtime_id="acme-runtime", version="1.2.3", host=self.host,
            )


    def test_string_requirements_do_not_use_lexical_version_ordering(self):
        raw = payload()
        raw["requirements"] = [{"requirement_id": "driver", "kind": "gpu_driver",
                                "name": "driver_version", "constraint": ">=550",
                                "required": True}]
        host = HostCapabilityInventory("linux", "x86_64", "gnu", None,
                                       (HostCapability("gpu_driver", "driver_version", "550.80"),))
        plan = compile_runtime_install_plan(
            [parse_runtime_extension_descriptor(json.dumps(raw))],
            runtime_id="acme-runtime", version="1.2.3", host=host,
        )
        self.assertFalse(plan.installable)

    def test_non_finite_numeric_constraint_fails_closed(self):
        raw = payload()
        raw["requirements"][0]["constraint"] = ">=NaN"
        plan = compile_runtime_install_plan(
            [parse_runtime_extension_descriptor(json.dumps(raw))],
            runtime_id="acme-runtime", version="1.2.3", host=self.host,
        )
        self.assertFalse(plan.installable)

    def test_target_mismatch_fails_closed(self):
        host = HostCapabilityInventory("darwin", "arm64", "macos-arm64", "metal")
        with self.assertRaisesRegex(RuntimePlanError, "runtime_target_not_supported"):
            compile_runtime_install_plan(
                [parse_runtime_extension_descriptor(json.dumps(payload()))],
                runtime_id="acme-runtime", version="1.2.3", host=host,
            )


if __name__ == "__main__":
    unittest.main()
