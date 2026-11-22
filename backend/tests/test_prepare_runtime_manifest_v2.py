import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from zipfile import ZipFile

from agent.inference.runtime_manifest_contract import RuntimeManifestContract
from scripts.prepare_runtime_manifest_v2 import build_manifest_draft


class PrepareRuntimeManifestV2Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = self.root / "runtime.zip"
        with ZipFile(self.archive, "w") as archive:
            archive.writestr("bin/llama-cli", b"test-binary")
            archive.writestr("LICENSE", b"MIT")

    def _args(self, **overrides):
        values = {
            "archive": self.archive,
            "format": "zip",
            "entrypoint": "bin/llama-cli",
            "artifact_url": "https://downloads.example.test/runtime.zip",
            "allowed_host": ["downloads.example.test"],
            "runtime_id": "llama.cpp-cli",
            "version": "1.2.3",
            "release_id": "llama-release-123",
            "os": "darwin",
            "architecture": "arm64",
            "backend": "metal",
            "abi": "macos-arm64",
            "minimum_app_version": "1.0.0",
            "minimum_ram_bytes": 1073741824,
            "rollback_reserve_bytes": 4096,
            "required_capability": ["gguf-inference"],
            "license_id": "MIT",
            "source_url": "https://github.com/ggml-org/llama.cpp",
            "source_revision": "a" * 40,
            "provenance_url": "https://github.com/ggml-org/llama.cpp/releases",
            "sequence": 1,
            "expires_days": 7,
            "max_entries": 20000,
            "max_unpacked_bytes": 8 * 1024**3,
        }
        values.update(overrides)
        return Namespace(**values)

    def test_builds_contract_valid_unsigned_manifest_draft(self):
        payload = build_manifest_draft(self._args())
        manifest = json.loads(payload)
        contract = RuntimeManifestContract.from_json_bytes(
            payload, allowed_hosts=("downloads.example.test",)
        )
        self.assertEqual(contract.schema_version, 2)
        package = manifest["packages"][0]
        self.assertEqual(package["archive"]["size_bytes"], self.archive.stat().st_size)
        self.assertEqual(package["archive"]["unpacked_size_bytes"], len(b"test-binary") + len(b"MIT"))
        self.assertEqual(package["entrypoint"]["path"], "bin/llama-cli")
        self.assertFalse("signature" in manifest)

    def test_builds_optional_signed_model_compatibility_profile(self):
        payload = build_manifest_draft(self._args(
            model_format=["gguf"],
            model_architecture=["llama", "mistral"],
            model_task=["text_generation"],
            health_argument=["--health"],
            capability_argument=["--capabilities", "--format=json"],
        ))
        manifest = json.loads(payload)
        profile = manifest["packages"][0]["model_compatibility"]
        self.assertEqual(profile["formats"], ["gguf"])
        self.assertEqual(profile["architectures"], ["llama", "mistral"])
        self.assertEqual(profile["tasks"], ["text_generation"])
        self.assertEqual(manifest["packages"][0]["probe_policy"]["health_arguments"], ["--health"])
        self.assertEqual(
            manifest["packages"][0]["probe_policy"]["capability_arguments"],
            ["--capabilities", "--format=json"],
        )
        self.assertEqual(
            set(profile["capabilities"]),
            {"model.format.gguf", "model.task.text_generation"},
        )

    def test_model_compatibility_profile_requires_health_and_capability_probe(self):
        with self.assertRaisesRegex(
            ValueError,
            "model_compatibility_profile_requires_probe_policy",
        ):
            build_manifest_draft(self._args(
                model_format=["gguf"],
                model_architecture=["llama"],
                model_task=["text_generation"],
            ))

    def test_rejects_partial_model_compatibility_profile(self):
        with self.assertRaisesRegex(
            ValueError,
            "model_compatibility_profile_requires_format_architecture_and_task",
        ):
            build_manifest_draft(self._args(model_format=["gguf"]))

    def test_rejects_artifact_host_not_in_allowlist(self):
        args = self._args(allowed_host=["different.example.test"])
        with self.assertRaisesRegex(ValueError, "artifact_host_not_allowed"):
            build_manifest_draft(args)


if __name__ == "__main__":
    unittest.main()
