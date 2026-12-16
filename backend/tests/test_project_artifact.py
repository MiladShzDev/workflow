import hashlib
import tempfile
import unittest
from pathlib import Path

from agent.domain.project_artifact import (
    MAX_ARTIFACTS_PER_MANAGER,
    ArtifactManager,
    ProjectArtifactKind,
)
from agent.domain.project_lifecycle import ProjectLifecycleIdentity
from agent.filesystem import FileSystemManager
from agent.workspace import WorkspaceManager


class ProjectArtifactTests(unittest.TestCase):
    def _manager(self, root: Path) -> ArtifactManager:
        workspace = WorkspaceManager()
        workspace.set_workspace(str(root))
        return ArtifactManager(
            ProjectLifecycleIdentity("project-1", "workspace-1"),
            FileSystemManager(workspace),
        )

    def test_registered_json_format_is_validated_at_registry_boundary(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            content = b'{"ok": true}'
            (root / "result.json").write_bytes(content)
            manager = self._manager(root)

            artifact = manager.register(
                "json-result",
                "operation-1",
                ProjectArtifactKind.SOURCE,
                "result.json",
            )

            self.assertEqual(artifact.byte_size, len(content))
            self.assertEqual(artifact.sha256, hashlib.sha256(content).hexdigest())
            self.assertEqual(manager.get("json-result"), artifact)

    def test_invalid_registered_json_is_not_registered(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "result.json").write_text("{invalid json", encoding="utf-8")
            manager = self._manager(root)

            with self.assertRaisesRegex(ValueError, "valid JSON"):
                manager.register(
                    "invalid-json",
                    "operation-1",
                    ProjectArtifactKind.SOURCE,
                    "result.json",
                )

            self.assertEqual(manager.list(), ())

    def test_binary_artifact_registration_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "bundle.bin").write_bytes(b"opaque binary")
            manager = self._manager(root)

            with self.assertRaisesRegex(ValueError, "binary artifact registration"):
                manager.register(
                    "binary-artifact",
                    "operation-1",
                    ProjectArtifactKind.BINARY,
                    "bundle.bin",
                )

            self.assertEqual(manager.list(), ())

    def test_registered_binary_format_is_rejected_even_for_source_kind(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "bundle.zip").write_bytes(b"not a zip")
            manager = self._manager(root)

            with self.assertRaisesRegex(ValueError, "binary artifact registration"):
                manager.register(
                    "zip-artifact",
                    "operation-1",
                    ProjectArtifactKind.SOURCE,
                    "bundle.zip",
                )

            self.assertEqual(manager.list(), ())

    def test_registers_bounded_metadata_without_content(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            content = b"build-output"
            (root / "build.txt").write_bytes(content)
            artifact = self._manager(root).register(
                "artifact-1",
                "op-1",
                ProjectArtifactKind.SOURCE,
                "build.txt",
            )
            self.assertEqual(artifact.byte_size, len(content))
            self.assertEqual(
                artifact.sha256,
                hashlib.sha256(content).hexdigest(),
            )
            self.assertFalse(hasattr(artifact, "content"))

    def test_unknown_extension_requires_valid_utf8_read_back(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "legacy.data").write_bytes(bytes([255, 254]))
            manager = self._manager(root)

            with self.assertRaisesRegex(ValueError, "valid UTF-8 text read-back"):
                manager.register(
                    "legacy-binary",
                    "operation-1",
                    ProjectArtifactKind.OTHER,
                    "legacy.data",
                )

            self.assertEqual(manager.list(), ())

    def test_metadata_mismatch_after_read_back_is_not_registered(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            content = b"verified text"
            (root / "legacy.data").write_bytes(content)
            manager = self._manager(root)
            observed_metadata = {
                "path": "legacy.data",
                "size": len(content) + 1,
                "sha256": hashlib.sha256(content).hexdigest(),
            }

            with patch.object(
                manager.filesystem,
                "file_metadata",
                return_value=observed_metadata,
            ):
                with self.assertRaisesRegex(ValueError, "byte size changed"):
                    manager.register(
                        "legacy-text",
                        "operation-1",
                        ProjectArtifactKind.OTHER,
                        "legacy.data",
                    )

            self.assertEqual(manager.list(), ())

    def test_rejects_path_escape_and_symlink(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "workspace"
            outside = Path(temp_dir) / "outside.txt"
            root.mkdir()
            outside.write_text("outside", encoding="utf-8")
            (root / "link.txt").symlink_to(outside)
            manager = self._manager(root)
            with self.assertRaises(ValueError):
                manager.register(
                    "escape",
                    "op-1",
                    ProjectArtifactKind.OTHER,
                    "../outside.txt",
                )
            with self.assertRaises(ValueError):
                manager.register(
                    "link",
                    "op-1",
                    ProjectArtifactKind.OTHER,
                    "link.txt",
                )

    def test_rejects_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "build").mkdir()
            with self.assertRaises(ValueError):
                self._manager(root).register(
                    "dir",
                    "op-1",
                    ProjectArtifactKind.OTHER,
                    "build",
                )

    def test_identity_and_operation_are_preserved(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "report.xml").write_text("<report/>", encoding="utf-8")
            artifact = self._manager(root).register(
                "report",
                "test-1",
                ProjectArtifactKind.TEST_REPORT,
                "report.xml",
            )
            self.assertEqual(
                artifact.identity,
                ProjectLifecycleIdentity("project-1", "workspace-1"),
            )
            self.assertEqual(artifact.operation_id, "test-1")

    def test_duplicate_artifact_id_requires_same_metadata(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "a.txt").write_text("a", encoding="utf-8")
            (root / "b.txt").write_text("b", encoding="utf-8")
            manager = self._manager(root)
            first = manager.register(
                "same",
                "op-1",
                ProjectArtifactKind.OTHER,
                "a.txt",
            )
            self.assertEqual(
                manager.register(
                    "same",
                    "op-1",
                    ProjectArtifactKind.OTHER,
                    "a.txt",
                ),
                first,
            )
            with self.assertRaises(ValueError):
                manager.register(
                    "same",
                    "op-1",
                    ProjectArtifactKind.OTHER,
                    "b.txt",
                )

    def test_capacity_is_bounded(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            manager = self._manager(root)
            for index in range(MAX_ARTIFACTS_PER_MANAGER):
                path = root / f"{index}.txt"
                path.write_text(str(index), encoding="utf-8")
                manager.register(
                    f"artifact-{index}",
                    "op-1",
                    ProjectArtifactKind.OTHER,
                    path.name,
                )
            overflow = root / "overflow.txt"
            overflow.write_text("overflow", encoding="utf-8")
            with self.assertRaises(ValueError):
                manager.register(
                    "overflow",
                    "op-1",
                    ProjectArtifactKind.OTHER,
                    overflow.name,
                )

    def test_list_and_remove_are_deterministic(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "a.txt").write_text("a", encoding="utf-8")
            (root / "b.txt").write_text("b", encoding="utf-8")
            manager = self._manager(root)
            manager.register(
                "a", "op-1", ProjectArtifactKind.SOURCE, "a.txt"
            )
            manager.register(
                "b", "op-1", ProjectArtifactKind.SOURCE, "b.txt"
            )
            self.assertEqual(
                [item.artifact_id for item in manager.list()],
                ["a", "b"],
            )
            self.assertEqual(manager.remove("a").artifact_id, "a")
            self.assertIsNone(manager.get("a"))


if __name__ == "__main__":
    unittest.main()
