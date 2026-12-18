"""Pinned, hash-verified acquisition of the ComfyUI core source tree.

ComfyUI is not distributed as a PyPI wheel. The application therefore pins one
upstream commit and an application-owned per-file inventory (path, size,
SHA-256). Files are fetched individually from the immutable commit URL and are
accepted only when size and digest match the inventory. This module never
executes downloaded code, never installs Python packages and never activates a
Runtime; it only materializes an inert source tree.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import stat
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from urllib.parse import quote

import httpx

COMFYUI_SOURCE_REPOSITORY = "Comfy-Org/ComfyUI"
COMFYUI_SOURCE_VERSION = "0.46.4"
COMFYUI_SOURCE_COMMIT = "4fcb66254e833ef1f22a81f8bcdd033b57579618"
COMFYUI_SOURCE_INVENTORY_SCHEMA = "myagent.comfyui-source-inventory.v1"
_INVENTORY_PATH = Path(__file__).with_name("comfyui_source_inventory.json")
_MAX_FILES = 2_000
_MAX_FILE_BYTES = 32 * 1024**2
_MAX_TOTAL_BYTES = 128 * 1024**2
_MAX_INVENTORY_BYTES = 4 * 1024**2
_CHUNK_BYTES = 1024 * 1024
_CONCURRENCY = 4
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_EXCLUDED_PREFIXES = (".github/", "tests/", "tests-unit/")


class ComfyUISourceError(RuntimeError):
    """Stable failure from pinned ComfyUI source inventory handling."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class ComfyUISourceFile:
    path: str
    size: int
    sha256: str


def _safe_relative_path(path: object) -> str:
    if (
        not isinstance(path, str)
        or not path
        or len(path) > 240
        or path.startswith("/")
        or path.endswith("/")
        or "\\" in path
        or "\0" in path
        or path.startswith(_EXCLUDED_PREFIXES)
    ):
        raise ComfyUISourceError("COMFYUI_SOURCE_PATH_INVALID")
    parts = path.split("/")
    if any(part in {"", ".", "..", ".git"} for part in parts):
        raise ComfyUISourceError("COMFYUI_SOURCE_PATH_INVALID")
    return path


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_DUPLICATE_KEY")
        result[key] = value
    return result


def _fingerprint(commit: str, files: tuple[ComfyUISourceFile, ...]) -> str:
    canonical = json.dumps(
        {
            "commit": commit,
            "files": [
                {"path": item.path, "size": item.size, "sha256": item.sha256}
                for item in files
            ],
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


@dataclass(frozen=True, slots=True)
class ComfyUISourceInventory:
    """Immutable application-owned description of the exact ComfyUI tree."""

    repository: str
    version: str
    commit: str
    files: tuple[ComfyUISourceFile, ...]
    inventory_fingerprint: str

    @property
    def total_bytes(self) -> int:
        return sum(item.size for item in self.files)

    @classmethod
    def from_bytes(cls, payload: bytes) -> ComfyUISourceInventory:
        if not isinstance(payload, bytes) or not 1 <= len(payload) <= _MAX_INVENTORY_BYTES:
            raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_INVALID")
        try:
            document = json.loads(
                payload.decode("utf-8"), object_pairs_hook=_unique_object
            )
        except (UnicodeDecodeError, ValueError) as exc:
            raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_INVALID") from exc
        if (
            not isinstance(document, dict)
            or set(document)
            != {"schema", "repository", "version", "commit", "inventory_fingerprint", "files"}
            or document["schema"] != COMFYUI_SOURCE_INVENTORY_SCHEMA
            or document["repository"] != COMFYUI_SOURCE_REPOSITORY
            or document["version"] != COMFYUI_SOURCE_VERSION
            or document["commit"] != COMFYUI_SOURCE_COMMIT
            or not isinstance(document["inventory_fingerprint"], str)
            or not _SHA256.fullmatch(document["inventory_fingerprint"])
            or not isinstance(document["files"], list)
            or not 1 <= len(document["files"]) <= _MAX_FILES
        ):
            raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_INVALID")
        files: list[ComfyUISourceFile] = []
        seen: set[str] = set()
        total = 0
        for raw in document["files"]:
            if not isinstance(raw, dict) or set(raw) != {"path", "size", "sha256"}:
                raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_INVALID")
            path = _safe_relative_path(raw["path"])
            size = raw["size"]
            digest = raw["sha256"]
            if (
                path in seen
                or isinstance(size, bool)
                or not isinstance(size, int)
                or not 0 <= size <= _MAX_FILE_BYTES
                or not isinstance(digest, str)
                or not _SHA256.fullmatch(digest)
            ):
                raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_INVALID")
            seen.add(path)
            total += size
            files.append(ComfyUISourceFile(path, size, digest))
        if total > _MAX_TOTAL_BYTES:
            raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_TOO_LARGE")
        ordered = tuple(sorted(files, key=lambda item: item.path))
        if tuple(files) != ordered:
            raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_UNORDERED")
        # A directory/file collision would make the tree unmaterializable.
        directories = {
            "/".join(item.path.split("/")[:index])
            for item in ordered
            for index in range(1, len(item.path.split("/")))
        }
        if directories & seen:
            raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_INVALID")
        for required in ("main.py", "nodes.py", "requirements.txt", "comfy/model_management.py"):
            if required not in seen:
                raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_INCOMPLETE")
        fingerprint = _fingerprint(COMFYUI_SOURCE_COMMIT, ordered)
        if fingerprint != document["inventory_fingerprint"]:
            raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_FINGERPRINT_MISMATCH")
        return cls(
            repository=COMFYUI_SOURCE_REPOSITORY,
            version=COMFYUI_SOURCE_VERSION,
            commit=COMFYUI_SOURCE_COMMIT,
            files=ordered,
            inventory_fingerprint=fingerprint,
        )

    @classmethod
    def load(cls) -> ComfyUISourceInventory:
        try:
            with _INVENTORY_PATH.open("rb") as stream:
                payload = stream.read(_MAX_INVENTORY_BYTES + 1)
        except OSError as exc:
            raise ComfyUISourceError("COMFYUI_SOURCE_INVENTORY_UNAVAILABLE") from exc
        return cls.from_bytes(payload)

    def file_url(self, item: ComfyUISourceFile) -> str:
        path = "/".join(quote(part, safe="") for part in item.path.split("/"))
        return (
            f"https://raw.githubusercontent.com/{self.repository}/{self.commit}/{path}"
        )

    def to_review_dict(self) -> dict[str, object]:
        return {
            "repository": self.repository,
            "version": self.version,
            "commit": self.commit,
            "file_count": len(self.files),
            "total_bytes": self.total_bytes,
            "inventory_fingerprint": self.inventory_fingerprint,
            "digest_source": "application_pinned_inventory",
        }


def _cancelled(cancel_event: Event | None) -> bool:
    return cancel_event is not None and cancel_event.is_set()


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        written = os.write(fd, view)
        if written <= 0:
            raise OSError("short_write")
        view = view[written:]


def _open_directory_chain(root_fd: int, parts: list[str]) -> int:
    """Create/open nested directories relative to root_fd without following links."""
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    current = os.dup(root_fd)
    try:
        for part in parts:
            try:
                os.mkdir(part, 0o700, dir_fd=current)
            except FileExistsError:
                pass
            next_fd = os.open(part, flags, dir_fd=current)
            os.close(current)
            current = next_fd
        return current
    except BaseException:
        os.close(current)
        raise


class ComfyUISourceAcquirer:
    """Download and verify the pinned ComfyUI tree into an empty private directory."""

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        request_timeout_seconds: float = 60.0,
        inventory: ComfyUISourceInventory | None = None,
    ) -> None:
        if (
            isinstance(request_timeout_seconds, bool)
            or not isinstance(request_timeout_seconds, (int, float))
            or not 1 <= request_timeout_seconds <= 300
        ):
            raise ComfyUISourceError("COMFYUI_SOURCE_ACQUIRER_INPUT_INVALID")
        self._inventory = inventory or ComfyUISourceInventory.load()
        self._client = client
        self._timeout = float(request_timeout_seconds)

    async def acquire(
        self,
        destination: Path,
        *,
        cancel_event: Event | None = None,
        progress: Callable[[int, int], None] | None = None,
    ) -> ComfyUISourceInventory:
        if (
            not isinstance(destination, Path)
            or not destination.is_absolute()
            or destination.is_symlink()
            or not destination.is_dir()
            or any(destination.iterdir())
        ):
            raise ComfyUISourceError("COMFYUI_SOURCE_DESTINATION_INVALID")
        if not all(hasattr(os, flag) for flag in ("O_NOFOLLOW", "O_DIRECTORY")):
            raise ComfyUISourceError("COMFYUI_SOURCE_NOFOLLOW_UNAVAILABLE")
        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            trust_env=False,
            follow_redirects=False,
            limits=httpx.Limits(max_connections=_CONCURRENCY, max_keepalive_connections=2),
            headers={"Accept-Encoding": "identity", "User-Agent": "MYAGENT-ComfyUI-Source"},
        )
        files = self._inventory.files
        completed = [0]
        semaphore = asyncio.Semaphore(_CONCURRENCY)
        root_fd = os.open(
            destination, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        )

        async def fetch(item: ComfyUISourceFile) -> None:
            async with semaphore:
                if _cancelled(cancel_event):
                    raise ComfyUISourceError("COMFYUI_SOURCE_CANCELLED")
                await self._fetch_one(client, root_fd, item, cancel_event)
                completed[0] += 1
                if progress is not None:
                    progress(completed[0], len(files))

        try:
            if progress is not None:
                progress(0, len(files))
            tasks = [asyncio.create_task(fetch(item)) for item in files]
            try:
                await asyncio.gather(*tasks)
            except BaseException:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                raise
        except ComfyUISourceError:
            raise
        except (httpx.HTTPError, OSError) as exc:
            raise ComfyUISourceError("COMFYUI_SOURCE_DOWNLOAD_FAILED") from exc
        finally:
            os.close(root_fd)
            if owns_client:
                await client.aclose()
        verify_comfyui_source_tree(destination, self._inventory)
        return self._inventory

    async def _fetch_one(
        self,
        client: httpx.AsyncClient,
        root_fd: int,
        item: ComfyUISourceFile,
        cancel_event: Event | None,
    ) -> None:
        parts = item.path.split("/")
        directory_fd = _open_directory_chain(root_fd, parts[:-1])
        file_fd = -1
        created = False
        try:
            async with client.stream("GET", self._inventory.file_url(item)) as response:
                if response.status_code != 200:
                    raise ComfyUISourceError("COMFYUI_SOURCE_HTTP_STATUS_INVALID")
                declared = response.headers.get("content-length")
                if declared is not None and (
                    not declared.isdecimal() or int(declared) != item.size
                ):
                    raise ComfyUISourceError("COMFYUI_SOURCE_SIZE_MISMATCH")
                file_fd = os.open(
                    parts[-1],
                    os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0),
                    0o600,
                    dir_fd=directory_fd,
                )
                created = True
                digest = hashlib.sha256()
                received = 0
                async for chunk in response.aiter_bytes(_CHUNK_BYTES):
                    if _cancelled(cancel_event):
                        raise ComfyUISourceError("COMFYUI_SOURCE_CANCELLED")
                    received += len(chunk)
                    if received > item.size:
                        raise ComfyUISourceError("COMFYUI_SOURCE_SIZE_MISMATCH")
                    digest.update(chunk)
                    _write_all(file_fd, chunk)
                if received != item.size:
                    raise ComfyUISourceError("COMFYUI_SOURCE_SIZE_MISMATCH")
                if digest.hexdigest() != item.sha256:
                    raise ComfyUISourceError("COMFYUI_SOURCE_DIGEST_MISMATCH")
                os.fsync(file_fd)
        except BaseException:
            if created:
                try:
                    os.unlink(parts[-1], dir_fd=directory_fd)
                except OSError:
                    pass
            raise
        finally:
            if file_fd >= 0:
                os.close(file_fd)
            os.close(directory_fd)


def verify_comfyui_source_tree(
    root: Path, inventory: ComfyUISourceInventory | None = None
) -> ComfyUISourceInventory:
    """Re-verify that a directory contains exactly the pinned tree, byte for byte."""
    inventory = inventory or ComfyUISourceInventory.load()
    if not isinstance(root, Path) or root.is_symlink() or not root.is_dir():
        raise ComfyUISourceError("COMFYUI_SOURCE_TREE_INVALID")
    expected = {item.path: item for item in inventory.files}
    seen: set[str] = set()

    def walk_error(error: OSError) -> None:
        raise ComfyUISourceError("COMFYUI_SOURCE_TREE_INVALID") from error

    for current, directories, names in os.walk(root, followlinks=False, onerror=walk_error):
        base = Path(current)
        for name in directories:
            if (base / name).is_symlink():
                raise ComfyUISourceError("COMFYUI_SOURCE_TREE_SYMLINK_REJECTED")
        for name in names:
            path = base / name
            relative = path.relative_to(root).as_posix()
            item = expected.get(relative)
            if item is None:
                raise ComfyUISourceError("COMFYUI_SOURCE_TREE_UNEXPECTED_FILE")
            try:
                descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            except OSError as exc:
                raise ComfyUISourceError("COMFYUI_SOURCE_TREE_INVALID") from exc
            with os.fdopen(descriptor, "rb") as stream:
                metadata = os.fstat(stream.fileno())
                if (
                    not stat.S_ISREG(metadata.st_mode)
                    or metadata.st_nlink != 1
                    or metadata.st_size != item.size
                ):
                    raise ComfyUISourceError("COMFYUI_SOURCE_TREE_FILE_INVALID")
                digest = hashlib.sha256()
                while chunk := stream.read(_CHUNK_BYTES):
                    digest.update(chunk)
            if digest.hexdigest() != item.sha256:
                raise ComfyUISourceError("COMFYUI_SOURCE_DIGEST_MISMATCH")
            seen.add(relative)
    if seen != set(expected):
        raise ComfyUISourceError("COMFYUI_SOURCE_TREE_INCOMPLETE")
    return inventory
