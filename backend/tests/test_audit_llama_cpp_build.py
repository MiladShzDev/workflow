import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.audit_llama_cpp_build import BuildAuditError, audit_llama_cpp_build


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
        (self.source / "README.md").write_text("fixture\\n", encoding="utf-8")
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

    def test_reports_pinned_clean_source_and_measured_archive_without_claiming_trust(self):
        result = self._audit()
        self.assertEqual(result["source"]["revision"], self.revision)
        self.assertTrue(result["source"]["checkout_clean"])
        self.assertEqual(result["artifact"]["size_bytes"], self.archive.stat().st_size)
        self.assertFalse(result["audit"]["source_artifact_linkage_verified"])
        self.assertFalse(result["audit"]["runtime_trust_established"])

    def test_rejects_revision_mismatch(self):
        with self.assertRaisesRegex(BuildAuditError, "source_revision_mismatch"):
            self._audit(expected_revision="0" * 40)

    def test_rejects_dirty_checkout(self):
        (self.source / "untracked.txt").write_text("untrusted\\n", encoding="utf-8")
        with self.assertRaisesRegex(BuildAuditError, "source_checkout_not_clean"):
            self._audit()

    def test_rejects_non_upstream_origin(self):
        self._git("remote", "set-url", "origin", "https://example.invalid/llama.cpp.git")
        with self.assertRaisesRegex(BuildAuditError, "source_origin_not_official_llama_cpp"):
            self._audit()


if __name__ == "__main__":
    unittest.main()
