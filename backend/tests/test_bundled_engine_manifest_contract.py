import json
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = (
    REPOSITORY_ROOT
    / "desktop"
    / "assets"
    / "inference_engines"
    / "bundled_engines_manifest.json"
)
BUILD_LOCK_PATH = (
    REPOSITORY_ROOT / "desktop" / "macos" / "InferenceEngines" / "build-lock.json"
)


class BundledEngineManifestContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.lock = json.loads(BUILD_LOCK_PATH.read_text(encoding="utf-8"))
        cls.engines = {engine["id"]: engine for engine in cls.manifest["engines"]}

    def test_four_engines_have_immutable_source_pins_and_license_ids(self):
        self.assertEqual(
            set(self.engines),
            {"llama.cpp", "ONNX Runtime", "MLC LLM", "whisper.cpp"},
        )
        locked = self.lock["sources"]
        for engine_id, engine in self.engines.items():
            source_key = "onnxruntime" if engine_id == "ONNX Runtime" else (
                "mlc-llm" if engine_id == "MLC LLM" else engine_id
            )
            source = locked[source_key]
            self.assertEqual(engine["source_revision"], source["commit"])
            self.assertEqual(engine["version"], source["version"])
            self.assertEqual(engine["license_spdx"], source["license_spdx"])
            self.assertRegex(engine["source_revision"], r"^[0-9a-f]{40}$")

    def test_release_target_and_remote_acquisition_are_locked_down(self):
        self.assertEqual(self.manifest["target"]["architecture"], "arm64")
        self.assertEqual(self.manifest["target"]["minimum_macos_version"], "15.0")
        policy = self.manifest["policy"]
        self.assertIs(policy["runtime_engine_catalog_enabled"], False)
        self.assertIs(policy["runtime_engine_download_enabled"], False)
        self.assertIs(policy["build_must_run_on_apple_silicon"], True)
        self.assertIs(policy["external_path_executables_accepted"], False)

    def test_no_engine_is_ready_without_real_artifacts(self):
        for engine in self.engines.values():
            self.assertEqual(engine["package_status"], "not_packaged")
            self.assertIsNone(engine["integrity"]["artifact_sha256"])
            self.assertIs(engine["signature_verified"], False)
            self.assertIs(engine["digest_verified"], False)
            self.assertIs(engine["smoke_test_passed"], False)
            self.assertIs(engine["ready"], False)

    def test_mlc_requires_exact_model_specific_compatibility_profile(self):
        mlc = self.engines["MLC LLM"]
        compatibility = mlc["compatibility_contract"]
        self.assertEqual(compatibility["target_triple_must_equal"], "arm64-apple-darwin")
        self.assertEqual(compatibility["device_backend_must_equal"], "metal")
        self.assertIn("compiled_library_sha256", compatibility["required_model_fields"])
        self.assertIn("mlc_chat_config_sha256", compatibility["required_model_fields"])
        self.assertIn("tvm_gitlink_revision", compatibility["required_model_fields"])
        self.assertEqual(compatibility["current_supported_model_profiles"], [])


if __name__ == "__main__":
    unittest.main()
