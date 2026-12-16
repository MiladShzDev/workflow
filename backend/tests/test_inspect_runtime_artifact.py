import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.inspect_runtime_artifact import (
    ArtifactInspectionError,
    inspect_runtime_artifact,
)


class InspectRuntimeArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = self.root / "runtime.zip"

    def _zip(self, entries):
        with ZipFile(self.archive, "w") as archive:
            for name, data in entries:
                archive.writestr(name, data)

    def test_reports_measured_digest_size_and_entrypoint(self):
        self._zip([("bin/llama-cli", b"binary"), ("LICENSE", b"MIT")])
        result = inspect_runtime_artifact(
            self.archive, archive_format="zip", entrypoint="bin/llama-cli"
        )
        self.assertEqual(result["sha256"], hashlib.sha256(self.archive.read_bytes()).hexdigest())
        self.assertEqual(result["size_bytes"], self.archive.stat().st_size)
        self.assertEqual(result["unpacked_size_bytes"], len(b"binary") + len(b"MIT"))
        self.assertEqual(result["max_entries"], 20_000)
        self.assertEqual(result["entry_count"], 2)
        self.assertTrue(result["entrypoint_present"])
        self.assertFalse(result["trust_established"])
        self.assertFalse(result["provenance_verified"])

    def test_allows_managed_python_entrypoint_to_be_created_during_install(self):
        self._zip([("python/wheelhouse/sample_pkg-1.2.3-py3-none-any.whl", b"wheel")])
        result = inspect_runtime_artifact(
            self.archive,
            archive_format="zip",
            entrypoint="python/venv/bin/python",
            require_entrypoint=False,
        )
        self.assertFalse(result["entrypoint_present"])
        self.assertEqual(result["unpacked_size_bytes"], len(b"wheel"))

    def test_rejects_missing_entrypoint(self):
        self._zip([("bin/not-llama", b"binary")])
        with self.assertRaisesRegex(ArtifactInspectionError, "runtime_entrypoint_missing"):
            inspect_runtime_artifact(
                self.archive, archive_format="zip", entrypoint="bin/llama-cli"
            )

    def test_rejects_unpacked_size_limit(self):
        self._zip([("bin/llama-cli", b"12345")])
        with self.assertRaisesRegex(ArtifactInspectionError, "archive_unpacked_size_limit_exceeded"):
            inspect_runtime_artifact(
                self.archive, archive_format="zip", entrypoint="bin/llama-cli",
                max_unpacked_bytes=4,
            )

    def test_rejects_unsafe_entrypoint_path(self):
        self._zip([("bin/llama-cli", b"binary")])
        unsafe_entrypoint = "." + "." + "/llama-cli"
        with self.assertRaisesRegex(ArtifactInspectionError, "unsafe_archive_member_path"):
            inspect_runtime_artifact(
                self.archive, archive_format="zip", entrypoint=unsafe_entrypoint
            )


if __name__ == "__main__":
    unittest.main()
