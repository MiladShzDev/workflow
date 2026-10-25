import json
import os
import tempfile
import unittest
from pathlib import Path

from agent.inference.runtime import RuntimeRegistry


class ManagedRuntimePointerTests(unittest.TestCase):
    def _pointer(self, root: Path, *, package_dir: str = "llama.cpp-cli-1.0", entrypoint: str = "bin/llama-cli") -> Path:
        package_root = root / package_dir
        executable = package_root / entrypoint
        executable.parent.mkdir(parents=True, exist_ok=True)
        executable.write_text("#!/bin/sh\necho ready\n", encoding="utf-8")
        executable.chmod(0o700)
        (root / "active-runtime.json").write_text(
            json.dumps({
                "schema_version": 1,
                "runtime_id": "llama.cpp-cli",
                "version": "1.0",
                "manifest_sequence": 1,
                "manifest_sha256": "a" * 64,
                "packages": {"llama.cpp-cli": package_dir},
                "entrypoints": {"llama.cpp-cli": entrypoint},
            }) + "\n",
            encoding="utf-8",
        )
        return executable.resolve()

    def test_resolves_v2_active_pointer_entrypoint(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "runtimes"
            root.mkdir()
            expected = self._pointer(root)
            registry = RuntimeRegistry(managed_runtime_root=root)
            self.assertEqual(registry.executable_path, expected)

    def test_rejects_pointer_path_traversal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "runtimes"
            root.mkdir()
            self._pointer(root, package_dir="../outside")
            registry = RuntimeRegistry(managed_runtime_root=root)
            self.assertIsNone(registry.executable_path)

    def test_rejects_entrypoint_escape(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "runtimes"
            root.mkdir()
            self._pointer(root, entrypoint="../../outside")
            registry = RuntimeRegistry(managed_runtime_root=root)
            self.assertIsNone(registry.executable_path)

    def test_rejects_symlinked_pointer(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "runtimes"
            root.mkdir()
            actual = root / "actual.json"
            actual.write_text("{}", encoding="utf-8")
            try:
                (root / "active-runtime.json").symlink_to(actual)
            except OSError:
                self.skipTest("symlink creation is not available")
            registry = RuntimeRegistry(managed_runtime_root=root)
            self.assertIsNone(registry.executable_path)


if __name__ == "__main__":
    unittest.main()
