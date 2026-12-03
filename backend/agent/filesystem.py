import ctypes
import errno
import hashlib
import os
import stat
import sys
import uuid
from pathlib import Path

from agent.process_manager import ProcessManager
from agent.workspace import WorkspaceManager


class WorkspacePublicationConflictError(FileExistsError):
    """A fail-closed publication failure with a stable machine-readable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class FileSystemManager:
    MAX_PUBLISH_BYTES = 1_048_576
    WRITE_CHUNK_BYTES = 65_536

    def __init__(self, workspace_manager: WorkspaceManager):
        self._workspace_manager = workspace_manager

    @property
    def workspace_manager(self) -> WorkspaceManager:
        """Expose the bound Workspace manager for identity checks at integration boundaries."""
        return self._workspace_manager

    def _workspace_root(self) -> Path:
        workspace = self._workspace_manager.get_workspace()
        if workspace is None:
            raise RuntimeError("Workspace is not configured")
        resolved = workspace.resolve()
        if resolved.is_symlink():
            raise ValueError("Workspace symlink is not allowed")
        return resolved

    def _resolve_safe_path(self, relative_path: str) -> Path:
        parts = self._relative_parts(relative_path)
        workspace = self._workspace_root()
        requested = workspace.joinpath(*parts) if parts else workspace
        self._reject_symlink_components(requested, workspace)
        return requested

    @staticmethod
    def _relative_parts(relative_path: str) -> tuple[str, ...]:
        if not isinstance(relative_path, str) or not relative_path.strip():
            raise ValueError("Path is required")
        candidate = Path(relative_path)
        if candidate.is_absolute():
            raise ValueError("Path is outside workspace")
        parts = tuple(part for part in candidate.parts if part not in {"", "."})
        if any(part == ".." for part in parts):
            raise ValueError("Path is outside workspace")
        return parts

    @staticmethod
    def _reject_symlink_components(path: Path, workspace: Path) -> None:
        try:
            relative = path.relative_to(workspace)
        except ValueError:
            raise ValueError("Path is outside workspace")
        current = workspace
        for component in relative.parts:
            current = current / component
            try:
                if current.is_symlink():
                    raise ValueError("Symlink paths are not allowed")
            except OSError as exc:
                raise ValueError("Unable to validate workspace path") from exc

    @staticmethod
    def _open_directory_chain(workspace: Path, parts: tuple[str, ...], create_missing: bool = False) -> int:
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(workspace, flags)
        try:
            for component in parts:
                try:
                    next_descriptor = os.open(component, flags, dir_fd=descriptor)
                except FileNotFoundError:
                    if not create_missing:
                        raise
                    ProcessManager.run_current_mutation_step(
                        lambda component=component, descriptor=descriptor: os.mkdir(
                            component, mode=0o755, dir_fd=descriptor,
                        )
                    )
                    next_descriptor = os.open(component, flags, dir_fd=descriptor)
                os.close(descriptor)
                descriptor = next_descriptor
            return descriptor
        except Exception:
            os.close(descriptor)
            raise

    def _open_parent_directory(self, path: Path, create_missing: bool = False) -> tuple[int, str]:
        workspace = self._workspace_root()
        relative = path.relative_to(workspace)
        parts = relative.parts
        if not parts:
            raise ValueError("A file path is required")
        parent_fd = self._open_directory_chain(workspace, parts[:-1], create_missing=create_missing)
        return parent_fd, parts[-1]

    def _open_scan_directory(self, workspace: Path, target: Path) -> int:
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        relative = target.relative_to(workspace)
        if not relative.parts:
            return os.open(workspace, flags)
        parent_fd, name = self._open_parent_directory(target)
        try:
            return os.open(name, flags, dir_fd=parent_fd)
        finally:
            os.close(parent_fd)

    def scan(self, relative_path: str = "."):
        workspace = self._workspace_root()
        target = self._resolve_safe_path(relative_path)
        try:
            target_fd = self._open_scan_directory(workspace, target)
        except FileNotFoundError:
            raise FileNotFoundError("Directory not found")
        except NotADirectoryError:
            raise NotADirectoryError("Path is not a directory")
        except OSError as exc:
            if exc.errno in {getattr(os, "ELOOP", 40), getattr(os, "ENOTDIR", 20)}:
                raise ValueError("Workspace path cannot contain symlinks") from exc
            raise
        ignored = {".git", ".venv", "node_modules", ".dart_tool", "build", ".idea", ".DS_Store"}
        try:
            entries = []
            for entry in os.scandir(target_fd):
                if entry.name in ignored or entry.is_symlink():
                    continue
                relative = target.relative_to(workspace) / entry.name
                entries.append({"name": entry.name, "path": str(relative), "type": "directory" if entry.is_dir(follow_symlinks=False) else "file"})
            return sorted(entries, key=lambda item: (item["type"] != "directory", item["path"].lower()))
        finally:
            os.close(target_fd)

    def search(self, query: str, relative_path: str = ".", search_content: bool = True) -> list[dict]:
        workspace = self._workspace_root()
        query = query.strip()
        if not query:
            raise ValueError("Search query cannot be empty")
        target = self._resolve_safe_path(relative_path)
        if not target.exists():
            raise FileNotFoundError("Search path not found")
        if not target.is_dir():
            raise NotADirectoryError("Search path is not a directory")
        ignored = {".git", ".venv", "node_modules", ".dart_tool", "build", ".idea", ".DS_Store"}
        query_lower = query.lower()
        results = []
        for path in target.rglob("*"):
            if any(part in ignored for part in path.parts) or path.is_symlink() or not path.is_file():
                continue
            relative_string = str(path.relative_to(workspace))
            if query_lower in path.name.lower():
                results.append({"path": relative_string, "type": "filename"})
                continue
            if not search_content:
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except (OSError, UnicodeError):
                continue
            for line_number, line in enumerate(content.splitlines(), start=1):
                if query_lower in line.lower():
                    results.append({"path": relative_string, "type": "content", "line": line_number, "text": line.strip()})
        return results

    def read_file(self, relative_path: str) -> dict:
        path = self._resolve_safe_path(relative_path)
        workspace = self._workspace_root()
        parent_fd, name = self._open_parent_directory(path)
        descriptor = -1
        try:
            descriptor = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
            with os.fdopen(descriptor, "r", encoding="utf-8") as handle:
                descriptor = -1
                content = handle.read()
        finally:
            if descriptor >= 0:
                os.close(descriptor)
            os.close(parent_fd)
        return {"path": str(path.relative_to(workspace)), "content": content, "size": len(content)}

    def file_metadata(self, relative_path: str) -> dict:
        """Return artifact metadata without loading file content into memory."""
        path = self._resolve_safe_path(relative_path)
        workspace = self._workspace_root()
        parent_fd, name = self._open_parent_directory(path)
        descriptor = -1
        try:
            descriptor = os.open(
                name,
                os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=parent_fd,
            )
            stat_result = os.fstat(descriptor)
            if not stat.S_ISREG(stat_result.st_mode):
                raise ValueError("Artifact path must be a regular file")
            digest = hashlib.sha256()
            with os.fdopen(descriptor, "rb") as handle:
                descriptor = -1
                while True:
                    chunk = handle.read(1024 * 1024)
                    if not chunk:
                        break
                    digest.update(chunk)
            return {
                "path": str(path.relative_to(workspace)),
                "size": stat_result.st_size,
                "sha256": digest.hexdigest(),
            }
        except OSError as exc:
            if exc.errno == getattr(os, "ELOOP", 40):
                raise ValueError("Symlink paths are not allowed") from exc
            raise
        finally:
            if descriptor >= 0:
                os.close(descriptor)
            os.close(parent_fd)

    def directory_exists(self, relative_path: str) -> bool:
        """Observe directory existence without following symlinks."""
        path = self._resolve_safe_path(relative_path)
        workspace = self._workspace_root()
        try:
            descriptor = self._open_scan_directory(workspace, path)
        except FileNotFoundError:
            return False
        except (NotADirectoryError, OSError, ValueError):
            return False
        os.close(descriptor)
        return True

    def path_kind(self, relative_path: str) -> str:
        """Classify a workspace entry without following symlinks."""
        path = self._resolve_safe_path(relative_path)
        workspace = self._workspace_root()
        try:
            relative = path.relative_to(workspace)
            if not relative.parts:
                return "directory"
            parent_fd, name = self._open_parent_directory(path)
            descriptor = -1
            try:
                descriptor = os.open(
                    name,
                    os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
                    dir_fd=parent_fd,
                )
                mode = os.fstat(descriptor).st_mode
            finally:
                if descriptor >= 0:
                    os.close(descriptor)
                os.close(parent_fd)
            if stat.S_ISREG(mode):
                return "file"
            if stat.S_ISDIR(mode):
                return "directory"
            return "other"
        except FileNotFoundError:
            return "missing"
        except OSError as exc:
            if exc.errno == getattr(os, "ELOOP", 40):
                return "other"
            raise

    def publish_text(
        self,
        relative_path: str,
        content: str,
        *,
        expected_prior_sha256: str | None = None,
    ) -> dict:
        """Publish UTF-8 text only when the target is provably absent.

        A digest can describe the caller's expected prior version, but this
        backend deliberately fails closed for replacement even when that
        digest matches: portable filesystems do not provide a content-based
        atomic compare-and-swap for a path. A read/check followed by os.replace
        would permit a concurrent or foreign writer to be overwritten.
        """
        if not isinstance(content, str):
            raise TypeError("File content must be a string")
        if len(content) > self.MAX_PUBLISH_BYTES:
            raise ValueError("File content exceeds the 1 MiB publication limit")
        payload = content.encode("utf-8")
        if len(payload) > self.MAX_PUBLISH_BYTES:
            raise ValueError("File content exceeds the 1 MiB publication limit")
        if expected_prior_sha256 is not None and (
            not isinstance(expected_prior_sha256, str)
            or len(expected_prior_sha256) != 64
            or any(char not in "0123456789abcdef" for char in expected_prior_sha256)
        ):
            raise ValueError("expected_prior_sha256 must be a lowercase SHA-256 digest")

        path = self._resolve_safe_path(relative_path)
        workspace = self._workspace_root()
        parent_fd, name = self._open_parent_directory(path, create_missing=True)
        temporary_name = f".myagent-publish-{uuid.uuid4().hex}.tmp"
        descriptor = -1
        try:
            try:
                existing = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            except FileNotFoundError:
                existing = None

            if existing is not None:
                if stat.S_ISLNK(existing.st_mode):
                    raise ValueError("Symlink paths are not allowed")
                if not stat.S_ISREG(existing.st_mode):
                    raise IsADirectoryError(relative_path)
                if expected_prior_sha256 is not None:
                    observed = self.file_metadata(relative_path)
                    if observed.get("sha256") != expected_prior_sha256:
                        raise WorkspacePublicationConflictError(
                            "PRECONDITION_FAILED",
                            "Workspace publication conflict: prior file fingerprint changed",
                        )
                    raise WorkspacePublicationConflictError(
                        "UNSUPPORTED_ATOMIC_CAS",
                        "Workspace publication conflict: atomic compare-and-swap replacement "
                        "is unavailable; existing file was left unchanged",
                    )
                raise WorkspacePublicationConflictError(
                    "TARGET_EXISTS",
                    "Workspace publication conflict: target already exists",
                )

            if expected_prior_sha256 is not None:
                raise WorkspacePublicationConflictError(
                    "TARGET_MISSING",
                    "Workspace publication conflict: expected prior file is missing",
                )

            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
            descriptor = ProcessManager.run_current_mutation_step(
                lambda: os.open(
                    temporary_name,
                    flags,
                    stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH,
                    dir_fd=parent_fd,
                )
            )
            offset = 0
            while offset < len(payload):
                chunk = payload[offset:offset + self.WRITE_CHUNK_BYTES]
                written = ProcessManager.run_current_mutation_step(
                    lambda descriptor=descriptor, chunk=chunk: os.write(descriptor, chunk)
                )
                if written <= 0:
                    raise OSError(errno.EIO, "Workspace file write made no progress")
                offset += written
            ProcessManager.run_current_mutation_step(lambda: os.fsync(descriptor))
            completed_descriptor = descriptor
            descriptor = -1
            os.close(completed_descriptor)

            # Atomic no-replace publication: link fails if any writer created
            # the target after our initial observation.
            try:
                ProcessManager.run_current_mutation_step(
                    lambda: os.link(
                        temporary_name,
                        name,
                        src_dir_fd=parent_fd,
                        dst_dir_fd=parent_fd,
                        follow_symlinks=False,
                    )
                )
            except FileExistsError as exc:
                raise WorkspacePublicationConflictError(
                    "TARGET_EXISTS",
                    "Workspace publication conflict: target appeared during publication",
                ) from exc

            ProcessManager.run_current_mutation_step(lambda: os.fsync(parent_fd))
            return {
                "path": str(path.relative_to(workspace)),
                "size": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
        finally:
            if descriptor >= 0:
                os.close(descriptor)
            # Best-effort removal of the private staging entry is cleanup, not
            # publication; it must still run after cancellation/deadline failure.
            try:
                os.unlink(temporary_name, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
            finally:
                os.close(parent_fd)

    def create_file(self, relative_path: str, content: str) -> None:
        self.publish_text(relative_path, content)

    def write_text(
        self,
        relative_path: str,
        content: str,
        *,
        expected_prior_sha256: str | None = None,
    ) -> None:
        """Fail-closed text publication; replacing existing files is not yet supported.

        Callers that intend to create a file may omit expected_prior_sha256.
        Callers that intend to replace a file must provide its expected digest;
        until the backend has a portable atomic compare-and-swap primitive, even
        a matching digest is rejected rather than risking a concurrent overwrite.
        """
        self.publish_text(
            relative_path,
            content,
            expected_prior_sha256=expected_prior_sha256,
        )

    def delete_file(self, relative_path: str) -> None:
        path = self._resolve_safe_path(relative_path)
        parent_fd, name = self._open_parent_directory(path)
        try:
            ProcessManager.run_current_mutation_step(
                lambda: os.unlink(name, dir_fd=parent_fd)
            )
        finally:
            os.close(parent_fd)

    def delete_directory(self, relative_path: str) -> None:
        path = self._resolve_safe_path(relative_path)
        workspace = self._workspace_root()
        if path == workspace:
            raise ValueError("Workspace root cannot be deleted")
        parent_fd, name = self._open_parent_directory(path)
        try:
            ProcessManager.run_current_mutation_step(
                lambda: os.rmdir(name, dir_fd=parent_fd)
            )
        finally:
            os.close(parent_fd)

    @staticmethod
    def _rename_no_replace(
        source_name: str,
        destination_name: str,
        source_parent_fd: int,
        destination_parent_fd: int,
        destination: str,
    ) -> None:
        """Atomically rename without replacement on explicitly supported OSes."""
        if sys.platform == "linux":
            symbol_name = "renameat2"
            flags = 1  # Linux RENAME_NOREPLACE
        elif sys.platform == "darwin":
            symbol_name = "renameatx_np"
            flags = 4  # macOS RENAME_EXCL
        else:
            raise OSError(
                errno.ENOTSUP,
                "Atomic no-replace rename is unsupported on this platform",
                destination,
            )

        try:
            native_rename = getattr(ctypes.CDLL(None, use_errno=True), symbol_name)
        except (AttributeError, OSError) as exc:
            raise OSError(
                errno.ENOTSUP,
                "Atomic no-replace rename is unavailable on this platform",
                destination,
            ) from exc

        native_rename.argtypes = [
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_uint,
        ]
        native_rename.restype = ctypes.c_int
        def rename() -> int:
            ctypes.set_errno(0)
            return native_rename(
                source_parent_fd,
                os.fsencode(source_name),
                destination_parent_fd,
                os.fsencode(destination_name),
                flags,
            )

        result = ProcessManager.run_current_mutation_step(rename)
        if result == 0:
            return

        error = ctypes.get_errno()
        if error == errno.EEXIST:
            raise FileExistsError(error, os.strerror(error), destination)
        raise OSError(
            error or errno.EIO,
            os.strerror(error or errno.EIO),
            destination,
        )

    def move_file(self, source: str, destination: str) -> None:
        source_path = self._resolve_safe_path(source)
        destination_path = self._resolve_safe_path(destination)
        source_parent_fd, source_name = self._open_parent_directory(source_path)
        destination_parent_fd = -1
        try:
            destination_parent_fd, destination_name = self._open_parent_directory(destination_path, create_missing=True)
            self._rename_no_replace(
                source_name,
                destination_name,
                source_parent_fd,
                destination_parent_fd,
                destination,
            )
        finally:
            os.close(source_parent_fd)
            if destination_parent_fd >= 0:
                os.close(destination_parent_fd)

    def create_directory(self, relative_path: str) -> None:
        path = self._resolve_safe_path(relative_path)
        workspace = self._workspace_root()
        relative = path.relative_to(workspace)
        if not relative.parts:
            return
        parent_fd = self._open_directory_chain(workspace, relative.parts[:-1], create_missing=True)
        try:
            try:
                ProcessManager.run_current_mutation_step(
                    lambda: os.mkdir(relative.parts[-1], mode=0o755, dir_fd=parent_fd)
                )
            except FileExistsError:
                descriptor = os.open(relative.parts[-1], os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
                os.close(descriptor)
        finally:
            os.close(parent_fd)
