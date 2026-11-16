import hashlib, json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from agent.inference.bundled_runtime import BundledRuntimeVerifier

PINNED_LLAMA_REVISION = "620d2225cc436ab0b001e3200e590e3b286ef9ab"


class BundledRuntimeVerifierTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = Path(temp.name) / "desktop.app"
        self.exe = self.app / "Contents/Frameworks/InferenceEngines/llama-cli"
        self.vision_exe = self.app / "Contents/Frameworks/InferenceEngines/llama-server"
        self.resources = self.app / "Contents/Resources/InferenceEngines"
        self.exe.parent.mkdir(parents=True)
        self.resources.mkdir(parents=True)
        self.exe.write_bytes(b"test executable")
        self.exe.chmod(0o755)
        self.vision_exe.write_bytes(b"test multimodal executable")
        self.vision_exe.chmod(0o755)
        digest = hashlib.sha256(self.exe.read_bytes()).hexdigest()
        vision_digest = hashlib.sha256(self.vision_exe.read_bytes()).hexdigest()
        (self.resources / "staged-engine-payload.json").write_text(json.dumps({
            "schema_version": 1, "status": "staged_unsigned_not_ready",
            "target": {"os": "macos", "architecture": "arm64"},
            "artifacts": [
                {"path": "Contents/Frameworks/InferenceEngines/llama-cli",
                 "sha256": digest, "size_bytes": self.exe.stat().st_size},
                {"path": "Contents/Frameworks/InferenceEngines/llama-server",
                 "sha256": vision_digest, "size_bytes": self.vision_exe.stat().st_size},
            ],
            "engines": {"llama.cpp": {"packaged": True, "signature_verified": False, "digest_verified": True}},
            "generation_enabled": False,
        }), encoding="utf-8")
        (self.resources / "candidate-build-metadata.json").write_text(json.dumps({
            "schema_version": 1, "status": "unsigned_local_candidate_not_packaged",
            "target": {"os": "macos", "architecture": "arm64"},
            "source_revisions": {"llama.cpp": PINNED_LLAMA_REVISION},
            "acceptance": {"app_packaged": False, "signed_for_distribution": False,
                           "notarized": False, "smoke_tested": False, "ready": False},
        }), encoding="utf-8")
        self.verifier = BundledRuntimeVerifier(self.app, self.exe)

    def _successful_command(self, args, **kwargs):
        out = b"arm64" if args and args[0].endswith("/lipo") and len(args) == 3 and args[1] == "-archs" and Path(args[2]).resolve() in {self.exe.resolve(), self.vision_exe.resolve()} else b""
        return SimpleNamespace(returncode=0, stdout=out, stderr=b"")

    def test_verifies_digest_signatures_and_arm64(self):
        with patch("agent.inference.bundled_runtime.sys.platform", "darwin"), patch(
            "agent.inference.bundled_runtime.subprocess.run", side_effect=self._successful_command
        ) as run:
            result = self.verifier.verify()
        self.assertTrue(result.verified, result.reason_code)
        self.assertTrue(result.signature_verified)
        self.assertTrue(result.artifact_digest_verified)
        self.assertTrue(result.architecture_verified)
        self.assertTrue(result.executable_is_bundled)
        self.assertEqual(result.vision_executable_path, self.vision_exe.resolve())
        self.assertEqual(run.call_count, 5)

    def test_missing_optional_vision_server_preserves_verified_text_runtime(self):
        self.vision_exe.unlink()
        inventory_path = self.resources / "staged-engine-payload.json"
        inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
        inventory["artifacts"] = [
            item for item in inventory["artifacts"]
            if item["path"] != "Contents/Frameworks/InferenceEngines/llama-server"
        ]
        inventory_path.write_text(json.dumps(inventory), encoding="utf-8")
        with patch("agent.inference.bundled_runtime.sys.platform", "darwin"), patch(
            "agent.inference.bundled_runtime.subprocess.run", side_effect=self._successful_command
        ):
            result = self.verifier.verify()
        self.assertTrue(result.verified, result.reason_code)
        self.assertIsNone(result.vision_executable_path)

    def test_rejects_tampered_executable_before_signature_checks(self):
        self.exe.write_bytes(b"tampered")
        with patch("agent.inference.bundled_runtime.sys.platform", "darwin"), patch(
            "agent.inference.bundled_runtime.subprocess.run"
        ) as run:
            result = self.verifier.verify()
        self.assertEqual(result.reason_code, "RUNTIME_ARTIFACT_DIGEST_MISMATCH")
        run.assert_not_called()

    def test_rejects_wrong_source_revision(self):
        path = self.resources / "candidate-build-metadata.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["source_revisions"]["llama.cpp"] = "0" * 40
        path.write_text(json.dumps(data), encoding="utf-8")
        with patch("agent.inference.bundled_runtime.sys.platform", "darwin"):
            result = self.verifier.verify()
        self.assertEqual(result.reason_code, "RUNTIME_SOURCE_REVISION_MISMATCH")

    def test_desktop_bootstrap_ignores_external_executable_and_managed_runtime(self):
        from agent.inference.runtime_bootstrap import build_runtime_registry
        with tempfile.TemporaryDirectory() as temp:
            external = Path(temp) / "external-llama"
            external.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")
            external.chmod(0o755)
            app_without_engine = Path(temp) / "empty.app"
            app_without_engine.mkdir()
            registry = build_runtime_registry({
                "MYAGENT_APP_BUNDLE_PATH": str(app_without_engine),
                "MYAGENT_LLAMA_CPP_EXECUTABLE": str(external),
                "MYAGENT_MANAGED_RUNTIME_ROOT": str(Path(temp) / "managed-runtimes"),
            })
        self.assertIsNone(registry.executable_path)

    def test_desktop_bootstrap_selects_only_the_bundled_entrypoint(self):
        from agent.inference.runtime_bootstrap import build_runtime_registry
        with tempfile.TemporaryDirectory() as temp:
            external = Path(temp) / "external-llama"
            external.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")
            external.chmod(0o755)
            registry = build_runtime_registry({
                "MYAGENT_APP_BUNDLE_PATH": str(self.app),
                "MYAGENT_LLAMA_CPP_EXECUTABLE": str(external),
                "MYAGENT_MANAGED_RUNTIME_ROOT": str(Path(temp) / "managed-runtimes"),
            })
        self.assertEqual(registry.executable_path, self.exe.resolve())

    def test_source_manifest_matches_flat_staged_llama_cpp_paths(self):
        root = Path(__file__).resolve().parents[2]
        manifest = json.loads(
            (root / "desktop/assets/inference_engines/bundled_engines_manifest.json")
            .read_text(encoding="utf-8")
        )
        engine = next(item for item in manifest["engines"] if item["id"] == "llama.cpp")
        expected = [
            "Contents/Frameworks/InferenceEngines/llama-cli",
            "Contents/Frameworks/InferenceEngines/llama-server",
            "Contents/Frameworks/InferenceEngines/llama-gguf",
        ]
        self.assertEqual(engine["bundle_path"], "Contents/Frameworks/InferenceEngines")
        self.assertEqual(engine["integrity"]["expected_macho_paths"], expected)
        self.assertEqual(engine["build"]["output_paths"][:3], expected)
        self.assertEqual(
            engine["build"]["output_paths"][3],
            "Contents/Resources/InferenceEngines/candidate-build-metadata.json",
        )

    def test_xcode_staging_does_not_treat_payload_without_llama_server_as_complete(self):
        project = (
            Path(__file__).resolve().parents[2]
            / "desktop/macos/Runner.xcodeproj/project.pbxproj"
        )
        source = project.read_text(encoding="utf-8")
        marker = 'name = "Stage Inference Engine Candidates";'
        start = source.index(marker)
        end = source.index("\n\t\t};", start)
        phase = source[start:end].replace(r"\n", "\n").replace(r'\"', '"')
        preserve_guard = phase.split(
            'if [ -x "$APP_PATH/Contents/Frameworks/InferenceEngines/llama-cli" ]',
            1,
        )[1].split("elif [", 1)[0]
        self.assertIn(
            '[ -x "$APP_PATH/Contents/Frameworks/InferenceEngines/llama-server" ]',
            preserve_guard,
        )

    def test_rejects_missing_bundle_and_non_macos(self):
        with patch("agent.inference.bundled_runtime.sys.platform", "darwin"):
            self.assertEqual(BundledRuntimeVerifier(None, None).verify().reason_code, "APP_BUNDLE_PATH_UNAVAILABLE")
        with patch("agent.inference.bundled_runtime.sys.platform", "linux"):
            self.assertEqual(self.verifier.verify().reason_code, "UNSUPPORTED_PLATFORM")


if __name__ == "__main__":
    unittest.main()
