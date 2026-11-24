from __future__ import annotations

import json
import unittest

from agent.inference.runtime_extension_contract import (
    MAX_DESCRIPTOR_BYTES,
    RuntimeExtensionContractError,
    parse_runtime_extension_descriptor,
)


def descriptor() -> dict:
    return {
        "schema_version": 1,
        "descriptor_id": "acme.runtime.v1",
        "publisher": {
            "publisher_id": "acme",
            "display_name": "Acme Runtime",
            "homepage": "https://acme.example",
        },
        "runtime": {
            "runtime_id": "acme-runtime",
            "display_name": "Acme Runtime",
            "version": "1.2.3",
        },
        "source": {
            "kind": "github_release",
            "origin": "https://github.com",
            "repository": "acme/runtime",
        },
        "targets": [{
            "target_id": "macos-arm64",
            "operating_system": "darwin",
            "architecture": "arm64",
            "abi": "macos-arm64",
            "accelerator": "metal",
        }],
        "artifacts": [{
            "artifact_id": "runtime-macos-arm64",
            "target_id": "macos-arm64",
            "source_ref": "release-asset:runtime-macos-arm64",
            "media_type": "application/zip",
            "size_bytes": 1024,
            "sha256": "a" * 64,
            "signature_ref": "release-signature:runtime-macos-arm64",
        }],
        "requirements": [{
            "requirement_id": "python",
            "kind": "python",
            "name": "Python",
            "constraint": ">=3.11,<3.13",
            "required": True,
        }],
        "dependencies": [],
        "installation": {
            "adapter_id": "archive-installer.v1",
            "operations": ["download_artifact", "verify_sha256", "extract_archive", "register_runtime"],
        },
        "inference": {
            "protocol": "openai_http",
            "formats": ["safetensors"],
            "tasks": ["text_generation"],
        },
        "probes": [{
            "probe_id": "health",
            "kind": "http_health",
            "timeout_seconds": 10,
            "capability": "text_generation",
        }],
    }


class RuntimeExtensionContractTests(unittest.TestCase):
    def test_parses_valid_descriptor_without_granting_trust(self):
        result = parse_runtime_extension_descriptor(json.dumps(descriptor()))
        self.assertEqual(result.runtime_id, "acme-runtime")
        self.assertEqual(result.targets[0].architecture, "arm64")
        self.assertEqual(result.artifacts[0].sha256, "a" * 64)
        self.assertEqual(result.install_operations[-1], "register_runtime")
        self.assertEqual(result.dependencies, ())

    def test_rejects_unknown_fields(self):
        payload = descriptor()
        payload["runtime"]["shell_command"] = "curl | sh"
        with self.assertRaisesRegex(RuntimeExtensionContractError, "unknown_runtime_fields"):
            parse_runtime_extension_descriptor(json.dumps(payload))

    def test_rejects_arbitrary_install_operations(self):
        payload = descriptor()
        payload["installation"]["operations"] = ["run_shell", "register_runtime"]
        with self.assertRaisesRegex(RuntimeExtensionContractError, "unsupported_install_operation"):
            parse_runtime_extension_descriptor(json.dumps(payload))

    def test_rejects_non_https_and_url_credentials(self):
        for origin in ("http://github.com", "https://user:secret@github.com", "https://github.com/path"):
            payload = descriptor()
            payload["source"]["origin"] = origin
            with self.subTest(origin=origin), self.assertRaises(RuntimeExtensionContractError):
                parse_runtime_extension_descriptor(json.dumps(payload))

    def test_rejects_artifact_without_declared_target(self):
        payload = descriptor()
        payload["artifacts"][0]["target_id"] = "windows-x64"
        with self.assertRaisesRegex(RuntimeExtensionContractError, "artifact_target_not_declared"):
            parse_runtime_extension_descriptor(json.dumps(payload))

    def test_rejects_bad_digest_and_bool_size(self):
        payload = descriptor()
        payload["artifacts"][0]["sha256"] = "not-a-digest"
        with self.assertRaisesRegex(RuntimeExtensionContractError, "invalid_artifact_sha256"):
            parse_runtime_extension_descriptor(json.dumps(payload))
        payload = descriptor()
        payload["artifacts"][0]["size_bytes"] = True
        with self.assertRaisesRegex(RuntimeExtensionContractError, "invalid_artifact_size_bytes"):
            parse_runtime_extension_descriptor(json.dumps(payload))

    def test_rejects_duplicate_json_keys(self):
        raw = json.dumps(descriptor())
        raw = raw.replace('"schema_version": 1,', '"schema_version": 1, "schema_version": 1,', 1)
        with self.assertRaisesRegex(RuntimeExtensionContractError, "duplicate_json_key"):
            parse_runtime_extension_descriptor(raw)

    def test_rejects_duplicate_ids(self):
        payload = descriptor()
        payload["targets"].append(dict(payload["targets"][0]))
        with self.assertRaisesRegex(RuntimeExtensionContractError, "duplicate_target_id"):
            parse_runtime_extension_descriptor(json.dumps(payload))


    def test_parses_declared_runtime_dependencies(self):
        payload = descriptor()
        payload["dependencies"] = [{
            "runtime_id": "acme-helper",
            "version": "2.0.0",
            "required": True,
        }]
        result = parse_runtime_extension_descriptor(json.dumps(payload))
        self.assertEqual(result.dependencies[0].runtime_id, "acme-helper")
        self.assertTrue(result.dependencies[0].required)

    def test_rejects_self_or_duplicate_runtime_dependencies(self):
        payload = descriptor()
        payload["dependencies"] = [
            {"runtime_id": "acme-runtime", "version": "1.0.0", "required": True},
        ]
        with self.assertRaisesRegex(RuntimeExtensionContractError, "duplicate_or_recursive_runtime_dependency"):
            parse_runtime_extension_descriptor(json.dumps(payload))


    def test_requires_dependency_declarations_even_when_empty(self):
        payload = descriptor()
        del payload["dependencies"]
        with self.assertRaisesRegex(RuntimeExtensionContractError, "missing_descriptor_fields"):
            parse_runtime_extension_descriptor(json.dumps(payload))

    def test_rejects_missing_inference_capabilities(self):
        payload = descriptor()
        payload["inference"]["tasks"] = []
        with self.assertRaisesRegex(RuntimeExtensionContractError, "inference_capabilities_required"):
            parse_runtime_extension_descriptor(json.dumps(payload))

    def test_rejects_unbounded_or_invalid_payload(self):
        with self.assertRaisesRegex(RuntimeExtensionContractError, "descriptor_payload_size_invalid"):
            parse_runtime_extension_descriptor(b"x" * (MAX_DESCRIPTOR_BYTES + 1))
        with self.assertRaises(RuntimeExtensionContractError):
            parse_runtime_extension_descriptor(b"\xff")


if __name__ == "__main__":
    unittest.main()
