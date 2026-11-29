import json
import os
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import build_llama_cpp_runtime as builder


class LlamaCppRuntimeBuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "llama.cpp"
        self.source.mkdir()
        self._git("init", "-q")
        self._git("config", "user.email", "build-test@example.invalid")
        self._git("config", "user.name", "Build Test")
        (self.source / "README.md").write_text("fixture\n", encoding="utf-8")
        self._git("add", "README.md")
        self._git("commit", "-q", "-m", "fixture")
        self._git("remote", "add", "origin", "https://github.com/ggml-org/llama.cpp.git")
        self.revision = self._git("rev-parse", "HEAD")
        self.target_os, self.architecture = "darwin", "arm64"

    def _git(self, *args):
        result = subprocess.run(
            ["git", "-C", str(self.source), *args],
            check=True, capture_output=True, text=True, shell=False,
        )
        return result.stdout.strip()

    def _fake_build(self):
        stage = {}

        def run(command, timeout):
            if command[0] != "cmake":
                self.fail("unexpected build command")
            if command[1] == "-S":
                prefix = next(arg.split("=", 1)[1] for arg in command if arg.startswith("-DCMAKE_INSTALL_PREFIX="))
                stage["root"] = Path(prefix)
                build_dir = Path(command[command.index("-B") + 1])
                build_dir.mkdir(parents=True, exist_ok=True)
                options = {
                    arg[2:].split("=", 1)[0]: arg.split("=", 1)[1]
                    for arg in command if arg.startswith("-D") and "=" in arg
                }
                cache = [
                    "CMAKE_CACHE_MAJOR_VERSION:INTERNAL=3",
                    "CMAKE_CACHE_MINOR_VERSION:INTERNAL=30",
                    "CMAKE_CACHE_PATCH_VERSION:INTERNAL=1",
                    "CMAKE_BUILD_TYPE:STRING=Release",
                    "CMAKE_GENERATOR:INTERNAL=Ninja",
                    "CMAKE_CXX_COMPILER:FILEPATH=/usr/bin/clang++",
                    "CMAKE_CXX_COMPILER_ID:STRING=AppleClang",
                    "CMAKE_CXX_COMPILER_VERSION:STRING=16.0.0",
                    "CMAKE_MAKE_PROGRAM:FILEPATH=/usr/bin/ninja",
                ]
                cache.extend(
                    f"{key}:BOOL={value}"
                    for key, value in options.items()
                    if key != "CMAKE_INSTALL_PREFIX"
                )
                (build_dir / "CMakeCache.txt").write_text(
                    "\n".join(cache) + "\n", encoding="utf-8"
                )
            elif command[1] == "--install":
                install_root = stage["root"]
                binary_name = "llama-cli.exe" if self.target_os == "windows" else "llama-cli"
                binary = install_root / "bin" / binary_name
                binary.parent.mkdir(parents=True, exist_ok=True)
                binary.write_bytes(b"deterministic test executable")
                server = install_root / "bin" / "llama-server"
                server.write_bytes(b"deterministic multimodal server")
                server.chmod(0o755)
                (install_root / "lib").mkdir()
                (install_root / "lib" / "libllama.test").write_bytes(b"library fixture")
        return run

    def _build(self, suffix):
        build_dir = self.root / f"build-{suffix}"
        output_dir = self.root / f"output-{suffix}"
        output = output_dir / "runtime.tar.gz"
        with patch.object(builder, "_host_target", return_value=(self.target_os, self.architecture)), patch.object(builder, "_run_build_command", side_effect=self._fake_build()) as run:
            report = builder.build_runtime_archive(
                self.source, build_dir, output,
                expected_revision=self.revision,
                target_os=self.target_os,
                architecture=self.architecture,
                backend="cpu",
                jobs=2,
                timeout=30,
            )
        return report, output, run

    def test_builds_normalized_archive_without_claiming_reproducible_binary_or_trust(self):
        report, output, run = self._build("one")
        self.assertTrue(output.is_file())
        self.assertEqual(report["artifact"]["sha256"], builder.inspect_runtime_artifact(
            output,
            archive_format="tar.gz",
            entrypoint="bin/llama-cli.exe" if self.target_os == "windows" else "bin/llama-cli",
        )["sha256"])
        self.assertTrue(report["claims"]["archive_metadata_normalized"])
        self.assertFalse(report["claims"]["binary_bit_for_bit_reproducible"])
        self.assertFalse(report["claims"]["source_artifact_linkage_verified"])
        self.assertFalse(report["claims"]["runtime_trust_established"])
        self.assertEqual(report["schema_version"], 2)
        self.assertEqual(report["source"]["submodule_status"], [])
        self.assertEqual(report["build_evidence"]["selected_cache_values"]["CMAKE_CXX_COMPILER_ID"], "AppleClang")
        self.assertEqual(report["build_evidence"]["selected_cache_values"]["GGML_METAL"], "OFF")
        self.assertRegex(report["build_evidence"]["cache_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(report["build_evidence"]["cmake_version"], "3.30.1")
        self.assertEqual(report["build"]["multimodal_entrypoint"], "bin/llama-server")
        self.assertEqual(report["build"]["build_scope"], "all_enabled_tools_required_by_cmake_install")
        self.assertEqual(report["build"]["llama_openssl_option"], "OFF")
        self.assertEqual(report["build"]["https_support"], "disabled_by_builder")
        self.assertFalse(report["build"]["llama_build_examples"])
        self.assertTrue(report["build"]["llama_build_tools"])
        commands = [call.args[0] for call in run.call_args_list]
        configure = next(command for command in commands if command[1] == "-S")
        build = next(command for command in commands if command[1] == "--build")
        self.assertIn("-DLLAMA_BUILD_EXAMPLES=OFF", configure)
        self.assertIn("-DCMAKE_INSTALL_RPATH=@loader_path/../lib", configure)
        self.assertIn("-DLLAMA_OPENSSL=OFF", configure)
        self.assertIn("-DLLAMA_BUILD_TOOLS=ON", configure)
        self.assertIn("-DLLAMA_BUILD_SERVER=ON", configure)
        self.assertNotIn("--target", build)
        self.assertEqual(build[1], "--build")
        self.assertEqual(Path(build[2]).resolve(), (self.root / "build-one").resolve())
        with tarfile.open(output, "r:gz") as archive:
            self.assertIn("bin/llama-server", archive.getnames())
        self.assertEqual(run.call_count, 3)


    def test_rejects_effective_cmake_configuration_that_differs_from_requested_backend(self):
        _report, output, _ = self._build("cache-mismatch")
        build_dir = self.root / "build-cache-mismatch"
        cache_path = build_dir / "CMakeCache.txt"
        cache_path.write_text(
            cache_path.read_text(encoding="utf-8").replace(
                "GGML_METAL:BOOL=OFF", "GGML_METAL:BOOL=ON"
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(builder.RuntimeBuildError, "cmake_cache_configuration_mismatch:GGML_METAL"):
            builder._read_cmake_build_evidence(
                build_dir, target_os="darwin", backend="cpu"
            )
        self.assertTrue(output.is_file())

    def test_writes_private_json_report_without_overwriting_existing_file(self):
        path = self.root / "reports" / "build.json"
        builder._write_json_report(path, {"schema_version": 2, "status": "created"})
        self.assertEqual(
            json.loads(path.read_text(encoding="utf-8")),
            {"schema_version": 2, "status": "created"},
        )
        if os.name == "posix":
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        with self.assertRaisesRegex(builder.RuntimeBuildError, "report_output_must_not_already_exist"):
            builder._write_json_report(path, {"status": "replacement"})
        self.assertEqual(
            json.loads(path.read_text(encoding="utf-8"))["status"], "created"
        )

    def test_keeps_openssl_default_for_non_darwin_targets(self):
        self.target_os, self.architecture = "windows", "x86_64"
        report, _, run = self._build("windows")
        commands = [call.args[0] for call in run.call_args_list]
        configure = next(command for command in commands if command[1] == "-S")
        self.assertNotIn("-DLLAMA_OPENSSL=OFF", configure)
        self.assertEqual(report["build"]["llama_openssl_option"], "upstream_default")
        self.assertEqual(report["build"]["https_support"], "upstream_cmake_default")


    def test_archive_bytes_are_stable_for_identical_staged_files(self):
        _, first, _ = self._build("first")
        _, second, _ = self._build("second")
        self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_rejects_wrong_revision_before_invoking_build_tools(self):
        with (
            patch.object(builder, "_run_build_command") as run,
            self.assertRaisesRegex(builder.RuntimeBuildError, "source_revision_mismatch"),
        ):
            builder.build_runtime_archive(
                    self.source, self.root / "build", self.root / "output" / "runtime.tar.gz",
                    expected_revision="0" * 40,
                    target_os=self.target_os,
                    architecture=self.architecture,
                    backend="cpu",
                    jobs=2,
                    timeout=30,
                )
        run.assert_not_called()

    def test_rejects_dirty_source_before_invoking_build_tools(self):
        (self.source / "untracked.txt").write_text("unexpected\n", encoding="utf-8")
        with (
            patch.object(builder, "_run_build_command") as run,
            self.assertRaisesRegex(builder.RuntimeBuildError, "source_checkout_not_clean"),
        ):
            builder.build_runtime_archive(
                    self.source, self.root / "build", self.root / "output" / "runtime.tar.gz",
                    expected_revision=self.revision,
                    target_os=self.target_os,
                    architecture=self.architecture,
                    backend="cpu",
                    jobs=2,
                    timeout=30,
                )
        run.assert_not_called()

    def test_refuses_to_overwrite_existing_output(self):
        output_dir = self.root / "output"
        output_dir.mkdir()
        output = output_dir / "runtime.tar.gz"
        output.write_bytes(b"preserve me")
        with (
            patch.object(builder, "_host_target", return_value=(self.target_os, self.architecture)),
            patch.object(builder, "_run_build_command") as run,
            self.assertRaisesRegex(builder.RuntimeBuildError, "output_must_not_already_exist"),
        ):
            builder.build_runtime_archive(
                    self.source, self.root / "build", output,
                    expected_revision=self.revision,
                    target_os=self.target_os,
                    architecture=self.architecture,
                    backend="cpu",
                    jobs=2,
                    timeout=30,
                )
        run.assert_not_called()
        self.assertEqual(output.read_bytes(), b"preserve me")


if __name__ == "__main__":
    unittest.main()
