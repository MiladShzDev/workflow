import io
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from scripts.audit_llama_cpp_build import (
    BuildAuditError,
    audit_llama_cpp_build,
    audit_macos_macho_portability,
)


class LlamaCppBuildAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "llama.cpp"
        self.source.mkdir()
        self._git("init", "-q")
        self._git("config", "user.email", "audit-test@example.invalid")
        self._git("config", "user.name", "Audit Test")
        (self.source / "README.md").write_text("fixture\n", encoding="utf-8")
        self._git("add", "README.md")
        self._git("commit", "-q", "-m", "fixture")
        self._git("remote", "add", "origin", "https://github.com/ggml-org/llama.cpp.git")
        self.revision = self._git("rev-parse", "HEAD")
        self.archive = self.root / "runtime.zip"
        with ZipFile(self.archive, "w") as zipped:
            zipped.writestr("bin/llama-cli", b"fixture executable")
            zipped.writestr("LICENSE", b"license text")

    def _git(self, *args):
        result = subprocess.run(
            ["git", "-C", str(self.source), *args],
            check=True, capture_output=True, text=True, shell=False,
        )
        return result.stdout.strip()

    def _audit(self, **overrides):
        values = {
            "source": self.source,
            "archive": self.archive,
            "expected_revision": self.revision,
            "archive_format": "zip",
            "entrypoint": "bin/llama-cli",
        }
        values.update(overrides)
        return audit_llama_cpp_build(**values)

    def _macho_archive(self):
        archive = self.root / "runtime-macho.tar.gz"
        members = {
            "bin/llama-cli": b"\xcf\xfa\xed\xfe" + b"cli-binary",
            "lib/libllama.dylib": b"\xcf\xfa\xed\xfe" + b"runtime-library",
            "share/LICENSE": b"license",
        }
        with tarfile.open(archive, "w:gz") as tar:
            for name, data in members.items():
                info = tarfile.TarInfo(name)
                info.size = len(data)
                info.mode = 0o755 if name.startswith("bin/") else 0o644
                tar.addfile(info, io.BytesIO(data))
        return archive

    def test_reports_pinned_clean_source_and_measured_archive_without_claiming_trust(self):
        result = self._audit()
        self.assertEqual(result["source"]["revision"], self.revision)
        self.assertTrue(result["source"]["checkout_clean"])
        self.assertTrue(result["source"]["submodules_initialized"])
        self.assertEqual(result["source"]["submodule_status"], [])
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["artifact"]["size_bytes"], self.archive.stat().st_size)
        self.assertFalse(result["audit"]["source_artifact_linkage_verified"])
        self.assertFalse(result["audit"]["runtime_trust_established"])

    def test_rejects_revision_mismatch(self):
        with self.assertRaisesRegex(BuildAuditError, "source_revision_mismatch"):
            self._audit(expected_revision="0" * 40)

    def test_rejects_dirty_checkout(self):
        (self.source / "untracked.txt").write_text("untrusted\n", encoding="utf-8")
        with self.assertRaisesRegex(BuildAuditError, "source_checkout_not_clean"):
            self._audit()

    def test_rejects_non_upstream_origin(self):
        self._git("remote", "set-url", "origin", "https://example.invalid/llama.cpp.git")
        with self.assertRaisesRegex(BuildAuditError, "source_origin_not_official_llama_cpp"):
            self._audit()

    def test_rejects_uninitialized_recursive_submodule(self):
        from scripts import audit_llama_cpp_build as audit_module

        original_git = audit_module._git

        def git_with_uninitialized_submodule(source, *args):
            if args == ("submodule", "status", "--recursive"):
                return "-" + "1" * 40 + " vendor/dependency"
            return original_git(source, *args)

        with patch("scripts.audit_llama_cpp_build._git", side_effect=git_with_uninitialized_submodule):
            with self.assertRaisesRegex(BuildAuditError, "source_submodule_state_invalid"):
                self._audit()

    def test_reports_recursive_submodule_status_verbatim(self):
        from scripts import audit_llama_cpp_build as audit_module

        original_git = audit_module._git
        expected = " " + "2" * 40 + " vendor/dependency (heads/main)"

        def git_with_submodule_status(source, *args):
            if args == ("submodule", "status", "--recursive"):
                return expected
            return original_git(source, *args)

        with patch("scripts.audit_llama_cpp_build._git", side_effect=git_with_submodule_status):
            result = self._audit()

        self.assertEqual(result["source"]["submodule_status"], [expected])

    @patch("scripts.audit_llama_cpp_build.platform.system", return_value="Darwin")
    @patch("scripts.audit_llama_cpp_build._run_otool")
    def test_macos_portability_audit_checks_every_macho_and_accepts_relocatable_paths(self, run_otool, _system):
        run_otool.side_effect = lambda _path, option: (
            "binary:\n\t@rpath/libllama.dylib (compatibility version 1.0.0)\n"
            "\t/usr/lib/libSystem.B.dylib (compatibility version 1.0.0)\n"
            if option == "-L"
            else "Load command 1\n cmd LC_RPATH\n path @loader_path/../lib (offset 12)\n"
        )
        report = audit_macos_macho_portability(
            self._macho_archive(), entrypoint="bin/llama-cli"
        )
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["macho_file_count"], 2)
        self.assertEqual({item["path"] for item in report["macho_files"]}, {
            "bin/llama-cli", "lib/libllama.dylib"
        })
        self.assertEqual(run_otool.call_count, 4)

    @patch("scripts.audit_llama_cpp_build.platform.system", return_value="Darwin")
    @patch("scripts.audit_llama_cpp_build._run_otool")
    def test_macos_portability_audit_rejects_homebrew_dependency(self, run_otool, _system):
        run_otool.side_effect = lambda _path, option: (
            "binary:\n\t/opt/homebrew/opt/openssl@4/lib/libssl.dylib (compatibility version 4.0.0)\n"
            if option == "-L"
            else "Load command 1\n cmd LC_RPATH\n path @loader_path/../lib (offset 12)\n"
        )
        with self.assertRaisesRegex(BuildAuditError, "nonportable_macos_dependency"):
            audit_macos_macho_portability(
                self._macho_archive(), entrypoint="bin/llama-cli"
            )

    @patch("scripts.audit_llama_cpp_build.platform.system", return_value="Darwin")
    @patch("scripts.audit_llama_cpp_build._run_otool")
    def test_macos_portability_audit_rejects_machine_local_rpath(self, run_otool, _system):
        run_otool.side_effect = lambda _path, option: (
            "binary:\n\t/usr/lib/libSystem.B.dylib (compatibility version 1.0.0)\n"
            if option == "-L"
            else "Load command 1\n cmd LC_RPATH\n path /usr/local/lib (offset 12)\n"
        )
        with self.assertRaisesRegex(BuildAuditError, "nonportable_macos_dependency"):
            audit_macos_macho_portability(
                self._macho_archive(), entrypoint="bin/llama-cli"
            )


if __name__ == "__main__":
    unittest.main()
