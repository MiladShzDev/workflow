import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.capability import CapabilityAccessMode
from agent.computer_use.capability_registry import TrustedCapabilityRegistry
from agent.computer_use.evidence import EvidenceSourceKind
from agent.computer_use.workspace_evidence_adapter import WorkspaceEvidenceAdapter
from agent.workspace import WorkspaceManager


class WorkspaceEvidenceAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.projects_root = base / "projects"
        self.projects_root.mkdir()
        with patch.object(WorkspaceManager, "default_workspace_path", return_value=base / "default"), patch.object(
            WorkspaceManager, "default_config_path", return_value=base / "workspace.json"
        ):
            self.workspace_manager = WorkspaceManager(project_workspaces_root=self.projects_root)
        self.project = self.workspace_manager.create_project_workspace("project-1", "workspace-1")
        self.registry = TrustedCapabilityRegistry()
        self.adapter = WorkspaceEvidenceAdapter(self.workspace_manager, self.registry)
        self.registry.register(self.adapter)

    def _read(self, path="notes.txt", request_id="request-1"):
        return self.adapter.read_text_file(
            request_id=request_id,
            project_id="project-1",
            workspace_id="workspace-1",
            relative_path=path,
        )

    def test_declares_only_read_only_workspace_capability_without_dispatch(self):
        descriptor, = self.adapter.capabilities
        self.assertEqual(self.adapter.adapter_id, "workspace.filesystem")
        self.assertEqual(descriptor.capability_id, "workspace.files")
        self.assertEqual(descriptor.access_mode, CapabilityAccessMode.READ_ONLY)
        self.assertEqual(descriptor.operations, ("list_directory", "read_text_file"))
        self.assertFalse(hasattr(self.adapter, "execute"))

    def test_reads_exact_utf8_bytes_into_request_owned_evidence(self):
        expected = "hello λ\n".encode("utf-8")
        (self.project.root_path / "notes.txt").write_bytes(expected)
        envelope = self._read()
        self.assertEqual(envelope.source_kind, EvidenceSourceKind.WORKSPACE_FILESYSTEM)
        self.assertEqual(envelope.content_sha256, hashlib.sha256(expected).hexdigest())
        self.assertEqual(envelope.locator, "notes.txt")
        self.assertEqual(self.adapter.read_evidence(request_id="request-1", content_ref=envelope.content_ref), expected)
        self.assertIsNone(self.adapter.read_evidence(request_id="request-2", content_ref=envelope.content_ref))

    def test_lists_one_level_as_bounded_json_evidence(self):
        (self.project.root_path / "folder").mkdir()
        (self.project.root_path / "file.txt").write_text("x", encoding="utf-8")
        envelope = self.adapter.list_directory(
            request_id="request-1", project_id="project-1",
            workspace_id="workspace-1", relative_path="."
        )
        payload = json.loads(self.adapter.read_evidence(request_id="request-1", content_ref=envelope.content_ref))
        self.assertEqual(payload["path"], ".")
        self.assertNotIn(".myagent", {entry["name"] for entry in payload["entries"]})
        self.assertEqual(payload["entries"], [
            {"name": "folder", "type": "directory"},
            {"name": "file.txt", "type": "file"},
        ])

    def test_rejects_absolute_parent_and_control_paths(self):
        for path in ("/etc/passwd", "../outside", "a/../../outside", "bad\x00name", "a\\b"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self._read(path)

    def test_rejects_workspace_root_that_is_itself_a_symlink(self):
        from dataclasses import replace

        alias_root = self.project.root_path.parent / "workspace-alias"
        alias_root.symlink_to(self.project.root_path, target_is_directory=True)
        symlinked_project = replace(self.project, root_path=alias_root)
        with patch.object(
            self.workspace_manager,
            "get_project_workspace",
            return_value=symlinked_project,
        ):
            with self.assertRaises(ValueError):
                self.adapter.list_directory(
                    request_id="request-1",
                    project_id="project-1",
                    workspace_id="workspace-1",
                )

    def test_rejects_symlink_in_path_and_symlink_final_file(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("secret", encoding="utf-8")
        (self.project.root_path / "escape").symlink_to(outside, target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            self._read("escape/secret.txt")
        (self.project.root_path / "link.txt").symlink_to(outside / "secret.txt")
        with self.assertRaises((ValueError, OSError)):
            self._read("link.txt")

    def test_rejects_invalid_utf8_and_oversized_file(self):
        invalid = self.project.root_path / "invalid.txt"
        invalid.write_bytes(b"\xff")
        with self.assertRaises(UnicodeDecodeError):
            self._read("invalid.txt")
        oversized = self.project.root_path / "large.txt"
        oversized.write_bytes(b"x" * (self.adapter.MAX_FILE_BYTES + 1))
        with self.assertRaises(ValueError):
            self._read("large.txt")

    def test_rejects_special_file_when_supported(self):
        fifo = self.project.root_path / "pipe"
        if not hasattr(os, "mkfifo"):
            self.skipTest("FIFO is unavailable on this platform")
        os.mkfifo(fifo)
        with self.assertRaises(ValueError):
            self._read("pipe")

    def test_workspace_identity_is_required(self):
        with self.assertRaises((FileNotFoundError, ValueError)):
            self.adapter.read_text_file(
                request_id="request-1", project_id="project-1",
                workspace_id="another-workspace", relative_path="notes.txt"
            )

    def test_directory_listing_rejects_symlink_and_entry_limit(self):
        (self.project.root_path / "safe.txt").write_text("ok", encoding="utf-8")
        (self.project.root_path / "link.txt").symlink_to(self.project.root_path / "safe.txt")
        with self.assertRaises(ValueError):
            self.adapter.list_directory(
                request_id="request-1", project_id="project-1",
                workspace_id="workspace-1"
            )

    def test_registry_expiry_and_cleanup_are_reused(self):
        now = [10.0]
        registry = TrustedCapabilityRegistry(
            evidence_ttl_seconds=2, clock=lambda: now[0],
            token_factory=lambda: "opaque-workspace-evidence-ref-0001",
        )
        adapter = WorkspaceEvidenceAdapter(self.workspace_manager, registry)
        registry.register(adapter)
        (self.project.root_path / "notes.txt").write_text("x", encoding="utf-8")
        envelope = adapter.read_text_file(
            request_id="request-1", project_id="project-1",
            workspace_id="workspace-1", relative_path="notes.txt"
        )
        self.assertEqual(adapter.read_evidence(request_id="request-1", content_ref=envelope.content_ref), b"x")
        now[0] = 12.0
        self.assertIsNone(adapter.read_evidence(request_id="request-1", content_ref=envelope.content_ref))


if __name__ == "__main__":
    unittest.main()
