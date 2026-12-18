from __future__ import annotations

import asyncio
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from threading import Event

import httpx

from agent.inference import comfyui_runtime_source as source
from agent.inference.comfyui_runtime_source import (
    ComfyUISourceAcquirer,
    ComfyUISourceError,
    ComfyUISourceFile,
    ComfyUISourceInventory,
    verify_comfyui_source_tree,
)

_CONTENT = {
    "main.py": b"print('main')\n",
    "nodes.py": b"NODES = {}\n",
    "requirements.txt": b"torch\n",
    "comfy/model_management.py": b"MM = 1\n",
    "blueprints/Brightness and Contrast.json": b"{}\n",
}


def _inventory_document(content: dict[str, bytes] | None = None) -> dict[str, object]:
    content = content or _CONTENT
    files = [
        ComfyUISourceFile(path, len(data), hashlib.sha256(data).hexdigest())
        for path, data in sorted(content.items())
    ]
    return {
        "schema": source.COMFYUI_SOURCE_INVENTORY_SCHEMA,
        "repository": source.COMFYUI_SOURCE_REPOSITORY,
        "version": source.COMFYUI_SOURCE_VERSION,
        "commit": source.COMFYUI_SOURCE_COMMIT,
        "inventory_fingerprint": source._fingerprint(
            source.COMFYUI_SOURCE_COMMIT, tuple(files)
        ),
        "files": [
            {"path": item.path, "size": item.size, "sha256": item.sha256}
            for item in files
        ],
    }


def _inventory(content: dict[str, bytes] | None = None) -> ComfyUISourceInventory:
    return ComfyUISourceInventory.from_bytes(
        json.dumps(_inventory_document(content)).encode("utf-8")
    )


def _transport(content: dict[str, bytes], *, tamper: str | None = None, status: int = 200):
    base = f"/{source.COMFYUI_SOURCE_REPOSITORY}/{source.COMFYUI_SOURCE_COMMIT}/"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "raw.githubusercontent.com"
        assert request.url.path.startswith(base)
        from urllib.parse import unquote

        path = unquote(request.url.path[len(base):])
        data = content[path]
        if path == tamper:
            data = b"X" * len(data)
        return httpx.Response(status, content=data)

    return httpx.MockTransport(handler)


class ComfyUISourceInventoryTests(unittest.TestCase):
    def test_bundled_inventory_is_valid_and_pinned(self) -> None:
        inventory = ComfyUISourceInventory.load()
        self.assertEqual(inventory.commit, source.COMFYUI_SOURCE_COMMIT)
        self.assertEqual(inventory.version, "0.46.4")
        self.assertGreater(len(inventory.files), 500)
        paths = {item.path for item in inventory.files}
        self.assertTrue({"main.py", "nodes.py", "requirements.txt"} <= paths)
        self.assertFalse(any(path.startswith(("tests/", ".github/")) for path in paths))

    def test_rejects_traversal_and_hidden_git_paths(self) -> None:
        for bad in ("../x.py", "/abs.py", "a//b.py", ".git/config", "a/.git/hooks", "a\\b.py", "tests/x.py"):
            content = {**_CONTENT, bad: b"x"}
            with self.subTest(path=bad), self.assertRaises(ComfyUISourceError):
                _inventory(content)

    def test_rejects_fingerprint_drift_and_missing_core_files(self) -> None:
        document = _inventory_document()
        document["files"][0]["sha256"] = "0" * 64  # type: ignore[index]
        with self.assertRaises(ComfyUISourceError):
            ComfyUISourceInventory.from_bytes(json.dumps(document).encode())
        incomplete = {k: v for k, v in _CONTENT.items() if k != "main.py"}
        with self.assertRaises(ComfyUISourceError):
            _inventory(incomplete)

    def test_rejects_wrong_commit_and_duplicate_keys(self) -> None:
        document = _inventory_document()
        document["commit"] = "0" * 40
        with self.assertRaises(ComfyUISourceError):
            ComfyUISourceInventory.from_bytes(json.dumps(document).encode())
        with self.assertRaises(ComfyUISourceError):
            ComfyUISourceInventory.from_bytes(b'{"schema":"a","schema":"b"}')

    def test_file_url_quotes_path_components(self) -> None:
        inventory = _inventory()
        item = next(i for i in inventory.files if " " in i.path)
        url = inventory.file_url(item)
        self.assertIn("blueprints/Brightness%20and%20Contrast.json", url)
        self.assertTrue(url.startswith("https://raw.githubusercontent.com/Comfy-Org/ComfyUI/4fcb66"))


class ComfyUISourceAcquirerTests(unittest.TestCase):
    def _acquire(self, transport, *, cancel: Event | None = None, progress=None):
        inventory = _inventory()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        destination = Path(tmp.name) / "src"
        destination.mkdir(mode=0o700)

        async def run():
            async with httpx.AsyncClient(transport=transport, follow_redirects=False) as client:
                acquirer = ComfyUISourceAcquirer(client=client, inventory=inventory)
                return await acquirer.acquire(destination, cancel_event=cancel, progress=progress)

        return destination, run

    def test_downloads_and_verifies_exact_tree(self) -> None:
        events: list[tuple[int, int]] = []
        destination, run = self._acquire(
            _transport(_CONTENT), progress=lambda done, total: events.append((done, total))
        )
        result = asyncio.run(run())
        self.assertEqual(result.inventory_fingerprint, _inventory().inventory_fingerprint)
        for path, data in _CONTENT.items():
            self.assertEqual((destination / path).read_bytes(), data)
        self.assertEqual(events[-1], (len(_CONTENT), len(_CONTENT)))
        verify_comfyui_source_tree(destination, _inventory())

    def test_digest_mismatch_fails_closed_and_removes_partial_file(self) -> None:
        destination, run = self._acquire(_transport(_CONTENT, tamper="nodes.py"))
        with self.assertRaises(ComfyUISourceError) as caught:
            asyncio.run(run())
        self.assertEqual(caught.exception.code, "COMFYUI_SOURCE_DIGEST_MISMATCH")
        self.assertFalse((destination / "nodes.py").exists())

    def test_non_200_status_is_rejected(self) -> None:
        _destination, run = self._acquire(_transport(_CONTENT, status=302))
        with self.assertRaises(ComfyUISourceError) as caught:
            asyncio.run(run())
        self.assertEqual(caught.exception.code, "COMFYUI_SOURCE_HTTP_STATUS_INVALID")

    def test_cancellation_stops_before_download(self) -> None:
        event = Event()
        event.set()
        _destination, run = self._acquire(_transport(_CONTENT), cancel=event)
        with self.assertRaises(ComfyUISourceError) as caught:
            asyncio.run(run())
        self.assertEqual(caught.exception.code, "COMFYUI_SOURCE_CANCELLED")

    def test_requires_empty_private_destination(self) -> None:
        destination, run = self._acquire(_transport(_CONTENT))
        (destination / "stale.txt").write_text("x")
        with self.assertRaises(ComfyUISourceError) as caught:
            asyncio.run(run())
        self.assertEqual(caught.exception.code, "COMFYUI_SOURCE_DESTINATION_INVALID")


class ComfyUISourceTreeVerificationTests(unittest.TestCase):
    def _tree(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "tree"
        for path, data in _CONTENT.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        return root

    def test_detects_extra_missing_modified_and_symlink(self) -> None:
        inventory = _inventory()
        root = self._tree()
        verify_comfyui_source_tree(root, inventory)
        (root / "extra.py").write_text("x")
        with self.assertRaises(ComfyUISourceError):
            verify_comfyui_source_tree(root, inventory)
        (root / "extra.py").unlink()
        (root / "nodes.py").write_bytes(b"tampered\n")
        with self.assertRaises(ComfyUISourceError):
            verify_comfyui_source_tree(root, inventory)
        (root / "nodes.py").write_bytes(_CONTENT["nodes.py"])
        (root / "main.py").unlink()
        with self.assertRaises(ComfyUISourceError):
            verify_comfyui_source_tree(root, inventory)
        (root / "main.py").symlink_to(root / "nodes.py")
        with self.assertRaises(ComfyUISourceError):
            verify_comfyui_source_tree(root, inventory)


if __name__ == "__main__":
    unittest.main()
