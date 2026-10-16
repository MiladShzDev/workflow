import ctypes
import errno
import hashlib
import os
import stat
import sys
import uuid
from pathlib import Path

from agent.workspace import WorkspaceManager


class FileSystemManager:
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
                    os.mkdir(component, mode=0o755, dir_fd=descriptor)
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

    def create_file(self, relative_path: str, content: str) -> None:
        if not isinstance(content, str):
            raise ValueError("File content must be a string")
        path = self._resolve_safe_path(relative_path)
        parent_fd, name = self._open_parent_directory(path, create_missing=True)
        temporary_name = f".myagent-create-{uuid.uuid4().hex}.tmp"
        descriptor = -1
        try:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
            descriptor = os.open(temporary_name, flags, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH, dir_fd=parent_fd)
            with os.fdopen(descriptor, "wb") as handle:
                descriptor = -1
                handle.write(content.encode("utf-8"))
                handle.flush()
                os.fsync(handle.fileno())

            # Publish only after the complete content is written. A hard link
            # makes the final name appear atomically and fails if it exists.
            os.link(
                temporary_name,
                name,
                src_dir_fd=parent_fd,
                dst_dir_fd=parent_fd,
                follow_symlinks=False,
            )
        finally:
            if descriptor >= 0:
                os.close(descriptor)
            try:
                os.unlink(temporary_name, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
            finally:
                os.close(parent_fd)

    def write_text(self, relative_path: str, content: str) -> None:
        path = self._resolve_safe_path(relative_path)
        parent_fd, name = self._open_parent_directory(path, create_missing=True)
        temporary_name = f".myagent-write-{uuid.uuid4().hex}.tmp"
        descriptor = -1
        try:
            existing_mode = None
            try:
                existing = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                if stat.S_ISLNK(existing.st_mode):
                    raise ValueError("Symlink paths are not allowed")
                if not stat.S_ISREG(existing.st_mode):
                    raise IsADirectoryError(relative_path)
                existing_mode = stat.S_IMODE(existing.st_mode)

            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
            descriptor = os.open(
                temporary_name,
                flags,
                existing_mode if existing_mode is not None else 0o644,
                dir_fd=parent_fd,
            )
            if existing_mode is not None:
                os.fchmod(descriptor, existing_mode)
            with os.fdopen(descriptor, "wb") as handle:
                descriptor = -1
                handle.write(content.encode("utf-8"))
                handle.flush()
                os.fsync(handle.fileno())

            # Replace the destination only after the complete new content is durable.
            os.replace(
                temporary_name,
                name,
                src_dir_fd=parent_fd,
                dst_dir_fd=parent_fd,
            )
        finally:
            if descriptor >= 0:
                os.close(descriptor)
            try:
                os.unlink(temporary_name, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
            finally:
                os.close(parent_fd)

    def delete_file(self, relative_path: str) -> None:
        path = self._resolve_safe_path(relative_path)
        parent_fd, name = self._open_parent_directory(path)
        try:
            os.unlink(name, dir_fd=parent_fd)
        finally:
            os.close(parent_fd)

    def delete_directory(self, relative_path: str) -> None:
        path = self._resolve_safe_path(relative_path)
        workspace = self._workspace_root()
        if path == workspace:
            raise ValueError("Workspace root cannot be deleted")
        parent_fd, name = self._open_parent_directory(path)
        try:
            os.rmdir(name, dir_fd=parent_fd)
        finally:
            os.close(parent_fd)

    @staticmethod
    def _rename_no_replace(source_name: str, destination_name: str, source_parent_fd: int, destination_parent_fd: int, destination: str) -> None:
        """Rename without replacing an existing entry when the OS supports it atomically."""
        if sys.platform == "linux" and hasattr(os, "O_DIRECTORY"):
            try:
                renameat2 = getattr(ctypes.CDLL(None, use_errno=True), "renameat2")
            except (AttributeError, OSError):
                renameat2 = None

            if renameat2 is not None:
                renameat2.argtypes = [
                    ctypes.c_int,
                    ctypes.c_char_p,
                    ctypes.c_int,
                    ctypes.c_char_p,
                    ctypes.c_uint,
                ]
                renameat2.restype = ctypes.c_int
                result = renameat2(
                    source_parent_fd,
                    os.fsencode(source_name),
                    destination_parent_fd,
                    os.fsencode(destination_name),
                    1,  # Linux RENAME_NOREPLACE
                )
                if result == 0:
                    return

                error = ctypes.get_errno()
                unsupported = {
                    errno.ENOSYS,
                    errno.EINVAL,
                    getattr(errno, "EOPNOTSUPP", errno.ENOSYS),
                    getattr(errno, "ENOTSUP", errno.ENOSYS),
                }
                if error == errno.EEXIST:
                    raise FileExistsError(error, os.strerror(error), destination)
                if error not in unsupported:
                    raise OSError(error, os.strerror(error), destination)

        # Portable fallback: preserves non-overwrite behavior for an already
        # present target, but cannot close a concurrent check/rename race.
        try:
            os.stat(destination_name, dir_fd=destination_parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise FileExistsError(f"Destination already exists: {destination}")
        os.rename(source_name, destination_name, src_dir_fd=source_parent_fd, dst_dir_fd=destination_parent_fd)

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
                os.mkdir(relative.parts[-1], mode=0o755, dir_fd=parent_fd)
            except FileExistsError:
                descriptor = os.open(relative.parts[-1], os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
                os.close(descriptor)
        finally:
            os.close(parent_fd)
