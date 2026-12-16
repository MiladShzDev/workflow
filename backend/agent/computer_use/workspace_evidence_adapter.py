"""Read-only, request-owned workspace evidence acquisition.

This adapter deliberately has no Action dispatch or mutation API. Workspace
bytes are evidence, not trusted instructions.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.computer_use.capability import CapabilityAccessMode, CapabilityDescriptor
from agent.computer_use.capability_registry import TrustedCapabilityRegistry
from agent.computer_use.evidence import (
    EvidenceCompleteness,
    EvidenceEnvelope,
    EvidenceSourceKind,
)
from agent.workspace import WorkspaceManager


class WorkspaceEvidenceAdapter:
    """Acquire bounded text evidence from one explicitly identified project workspace."""

    ADAPTER_ID = "workspace.filesystem"
    CAPABILITY_ID = "workspace.files"
    MAX_FILE_BYTES = 256 * 1024
    MAX_DIRECTORY_ENTRIES = 256
    MAX_DIRECTORY_BYTES = 64 * 1024
    _DIRECTORY_FLAGS = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    _FILE_FLAGS = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)

    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        capability_registry: TrustedCapabilityRegistry,
    ) -> None:
        if not isinstance(workspace_manager, WorkspaceManager):
            raise TypeError("workspace_manager must be a WorkspaceManager")
        if not isinstance(capability_registry, TrustedCapabilityRegistry):
            raise TypeError("capability_registry must be a TrustedCapabilityRegistry")
        self._workspace_manager = workspace_manager
        self._registry = capability_registry

    @property
    def adapter_id(self) -> str:
        return self.ADAPTER_ID

    @property
    def capabilities(self) -> tuple[CapabilityDescriptor, ...]:
        return (
            CapabilityDescriptor(
                capability_id=self.CAPABILITY_ID,
                operations=("read_text_file", "list_directory"),
                target_kinds=("workspace",),
                access_mode=CapabilityAccessMode.READ_ONLY,
            ),
        )

    @staticmethod
    def _required_identity(value: Any, name: str) -> str:
        if (
            not isinstance(value, str)
            or not value
            or value != value.strip()
            or len(value) > 128
            or value in {".", ".."}
            or "/" in value
            or "\\" in value
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
        ):
            raise ValueError(f"{name} is invalid")
        return value

    @staticmethod
    def _relative_parts(relative_path: str, *, allow_root: bool) -> tuple[str, ...]:
        if not isinstance(relative_path, str) or not relative_path or relative_path != relative_path.strip():
            raise ValueError("workspace-relative path is required")
        if any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in relative_path):
            raise ValueError("workspace path contains control characters")
        candidate = Path(relative_path)
        if candidate.is_absolute() or "\\" in relative_path:
            raise ValueError("absolute paths and alternate separators are not allowed")
        parts = candidate.parts
        if any(part in {"..", ""} for part in parts):
            raise ValueError("parent traversal is not allowed")
        normalized = tuple(part for part in parts if part != ".")
        if not normalized and not allow_root:
            raise ValueError("a file path is required")
        if any("\x00" in part for part in normalized):
            raise ValueError("workspace path contains NUL")
        return normalized

    @staticmethod
    def _canonical_workspace_root(root: Path) -> Path:
        """Resolve trusted OS path aliases, but never accept a symlink as the workspace root.

        macOS exposes system paths such as /var through aliases to /private/var.
        Rejecting every ancestor symlink incorrectly rejects valid temporary and
        user workspace paths. The WorkspaceManager supplies this trusted root;
        resolve its ancestors once, reject a symlink at the root itself, then
        pin the canonical path component-by-component with O_NOFOLLOW.
        """
        if not root.is_absolute():
            raise ValueError("workspace root must be absolute")
        try:
            if root.is_symlink():
                raise ValueError("workspace root cannot be a symlink")
            canonical_root = root.resolve(strict=True)
            if not canonical_root.is_dir():
                raise ValueError("workspace root is not a directory")
            return canonical_root
        except OSError as exc:
            raise ValueError("workspace root cannot be validated") from exc

    def _workspace_root(self, project_id: str, workspace_id: str) -> tuple[Path, str]:
        project_id = self._required_identity(project_id, "project_id")
        workspace_id = self._required_identity(workspace_id, "workspace_id")
        workspace = self._workspace_manager.get_project_workspace(project_id, workspace_id)
        if workspace.project_id != project_id or workspace.workspace_id != workspace_id:
            raise ValueError("project/workspace identity mismatch")
        if workspace.lifecycle.value != "ready":
            raise ValueError("project workspace is not ready")
        root = self._canonical_workspace_root(workspace.root_path)
        # EvidenceEnvelope target_id has a deliberately narrower identifier grammar.
        if not workspace_id[0].isalnum() or any(
            not (char.isascii() and (char.isalnum() or char in "._:-"))
            for char in workspace_id
        ):
            raise ValueError("workspace_id is not a valid evidence target identifier")
        return root, workspace_id

    @classmethod
    def _open_directory_chain(cls, root_fd: int, parts: tuple[str, ...]) -> int:
        current_fd = os.dup(root_fd)
        try:
            for component in parts:
                next_fd = os.open(component, cls._DIRECTORY_FLAGS, dir_fd=current_fd)
                os.close(current_fd)
                current_fd = next_fd
            return current_fd
        except Exception:
            os.close(current_fd)
            raise

    def _open_workspace_root(self, root: Path) -> int:
        if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
            raise OSError("platform lacks required no-follow directory primitives")
        root = self._canonical_workspace_root(root)
        # Pin every component from the filesystem anchor. O_NOFOLLOW on only
        # the final root path would still permit an ancestor to be swapped for
        # a symlink between the path check and open.
        descriptor = os.open(root.anchor, self._DIRECTORY_FLAGS)
        try:
            for component in root.parts[1:]:
                next_descriptor = os.open(
                    component, self._DIRECTORY_FLAGS, dir_fd=descriptor
                )
                os.close(descriptor)
                descriptor = next_descriptor
            return descriptor
        except Exception:
            os.close(descriptor)
            raise

    @staticmethod
    def _verify_pinned_workspace_identity(
        root_fd: int, project_id: str, workspace_id: str
    ) -> None:
        """Verify identity from the already-pinned root, not a re-resolved path."""
        metadata_dir_fd = -1
        metadata_fd = -1
        try:
            metadata_dir_fd = os.open(
                ".myagent",
                WorkspaceEvidenceAdapter._DIRECTORY_FLAGS,
                dir_fd=root_fd,
            )
            metadata_fd = os.open(
                "project.json",
                WorkspaceEvidenceAdapter._FILE_FLAGS,
                dir_fd=metadata_dir_fd,
            )
            info = os.fstat(metadata_fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > 16 * 1024:
                raise ValueError("workspace identity metadata is not a bounded regular file")
            chunks = []
            remaining = 16 * 1024 + 1
            while remaining:
                chunk = os.read(metadata_fd, min(4096, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            raw = b"".join(chunks)
            if len(raw) > 16 * 1024:
                raise ValueError("workspace identity metadata exceeds its size limit")
            try:
                data = json.loads(raw.decode("utf-8", errors="strict"))
                project = data.get("project") if isinstance(data, dict) else None
                actual = (
                    project.get("id"), project.get("workspace_id")
                ) if isinstance(project, dict) else None
            except (UnicodeDecodeError, ValueError, TypeError) as exc:
                raise ValueError("workspace identity metadata is invalid") from exc
            if actual != (project_id, workspace_id):
                raise ValueError("pinned project/workspace identity mismatch")
        except OSError as exc:
            if exc.errno in {getattr(os, "ELOOP", 40), getattr(os, "ENOTDIR", 20)}:
                raise ValueError("workspace identity metadata path is unsafe") from exc
            raise
        finally:
            if metadata_fd >= 0:
                os.close(metadata_fd)
            if metadata_dir_fd >= 0:
                os.close(metadata_dir_fd)

    def read_text_file(
        self,
        *,
        request_id: str,
        project_id: str,
        workspace_id: str,
        relative_path: str,
    ) -> EvidenceEnvelope:
        request_id = self._required_identity(request_id, "request_id")
        parts = self._relative_parts(relative_path, allow_root=False)
        root, target_id = self._workspace_root(project_id, workspace_id)
        root_fd = self._open_workspace_root(root)
        parent_fd = -1
        file_fd = -1
        try:
            self._verify_pinned_workspace_identity(root_fd, project_id, workspace_id)
            parent_fd = self._open_directory_chain(root_fd, parts[:-1])
            file_fd = os.open(parts[-1], self._FILE_FLAGS, dir_fd=parent_fd)
            info = os.fstat(file_fd)
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("evidence target must be a regular file")
            if info.st_size < 0 or info.st_size > self.MAX_FILE_BYTES:
                raise ValueError("workspace evidence file exceeds the byte limit")
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = os.read(file_fd, min(64 * 1024, self.MAX_FILE_BYTES + 1 - total))
                if not chunk:
                    break
                total += len(chunk)
                if total > self.MAX_FILE_BYTES:
                    raise ValueError("workspace evidence file exceeds the byte limit")
                chunks.append(chunk)
            raw = b"".join(chunks)
            # Strict UTF-8 validation; never silently discard invalid bytes.
            raw.decode("utf-8", errors="strict")
            if len(raw) != info.st_size:
                raise ValueError("workspace file changed during evidence acquisition")
        except OSError as exc:
            if exc.errno in {getattr(os, "ELOOP", 40), getattr(os, "ENOTDIR", 20)}:
                raise ValueError("symlink or non-directory path component is not allowed") from exc
            raise
        finally:
            if file_fd >= 0:
                os.close(file_fd)
            if parent_fd >= 0:
                os.close(parent_fd)
            os.close(root_fd)

        return self._registry.capture_evidence(
            self,
            capability_id=self.CAPABILITY_ID,
            operation="read_text_file",
            request_id=request_id,
            source_kind=EvidenceSourceKind.WORKSPACE_FILESYSTEM,
            target_kind="workspace",
            target_id=target_id,
            locator="/".join(parts),
            observed_at=datetime.now(timezone.utc).isoformat(),
            content=raw,
            content_type="text/plain",
            completeness=EvidenceCompleteness.COMPLETE,
        )

    def list_directory(
        self,
        *,
        request_id: str,
        project_id: str,
        workspace_id: str,
        relative_path: str = ".",
    ) -> EvidenceEnvelope:
        request_id = self._required_identity(request_id, "request_id")
        parts = self._relative_parts(relative_path, allow_root=True)
        root, target_id = self._workspace_root(project_id, workspace_id)
        root_fd = self._open_workspace_root(root)
        directory_fd = -1
        try:
            self._verify_pinned_workspace_identity(root_fd, project_id, workspace_id)
            directory_fd = self._open_directory_chain(root_fd, parts)
            entries: list[dict[str, str]] = []
            with os.scandir(directory_fd) as iterator:
                for entry in iterator:
                    # The root-level .myagent directory stores Agent-owned
                    # workspace identity metadata, not user workspace content.
                    # Never expose it through filesystem evidence.
                    if not parts and entry.name == ".myagent":
                        continue
                    if len(entries) >= self.MAX_DIRECTORY_ENTRIES:
                        raise ValueError("workspace directory exceeds the entry limit")
                    if entry.is_symlink():
                        raise ValueError("workspace directory contains a symlink")
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            kind = "directory"
                        elif entry.is_file(follow_symlinks=False):
                            kind = "file"
                        else:
                            raise ValueError("workspace directory contains a special entry")
                    except OSError as exc:
                        raise ValueError("workspace directory entry cannot be validated") from exc
                    entries.append({"name": entry.name, "type": kind})
            entries.sort(key=lambda item: (item["type"] != "directory", item["name"].casefold()))
            raw = json.dumps(
                {"path": "/".join(parts) if parts else ".", "entries": entries},
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("utf-8")
            if len(raw) > self.MAX_DIRECTORY_BYTES:
                raise ValueError("workspace directory listing exceeds the byte limit")
        except OSError as exc:
            if exc.errno in {getattr(os, "ELOOP", 40), getattr(os, "ENOTDIR", 20)}:
                raise ValueError("symlink or non-directory path component is not allowed") from exc
            raise
        finally:
            if directory_fd >= 0:
                os.close(directory_fd)
            os.close(root_fd)

        return self._registry.capture_evidence(
            self,
            capability_id=self.CAPABILITY_ID,
            operation="list_directory",
            request_id=request_id,
            source_kind=EvidenceSourceKind.WORKSPACE_FILESYSTEM,
            target_kind="workspace",
            target_id=target_id,
            locator="/".join(parts) if parts else ".",
            observed_at=datetime.now(timezone.utc).isoformat(),
            content=raw,
            content_type="application/json",
            completeness=EvidenceCompleteness.COMPLETE,
        )

    def read_evidence(self, *, request_id: str, content_ref: str) -> bytes | None:
        return self._registry.read_evidence(request_id=request_id, content_ref=content_ref)
