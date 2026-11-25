from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from agent.inference.runtime_extension_package_store import (
    RuntimeExtensionPackageStore,
    RuntimeExtensionPackageStoreError,
)


class RuntimeExtensionPackageStoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.store = RuntimeExtensionPackageStore(self.root)
        self.package = b"immutable signed package bytes"

    def test_put_and_get_use_content_addressed_identity(self):
        digest = self.store.put(self.package)
        self.assertEqual(digest, hashlib.sha256(self.package).hexdigest())
        self.assertEqual(self.store.get(digest), self.package)
        self.assertEqual(self.store.put(self.package), digest)

    def test_get_rejects_invalid_digest_and_missing_object(self):
        with self.assertRaisesRegex(RuntimeExtensionPackageStoreError, "digest_invalid"):
            self.store.get("../" + "a" * 64)
        with self.assertRaisesRegex(RuntimeExtensionPackageStoreError, "not_found"):
            self.store.get("a" * 64)

    def test_get_detects_object_corruption(self):
        digest = self.store.put(self.package)
        path = self.root / "runtime-extension-store" / "sha256" / digest[:2] / f"{digest}.zip"
        path.write_bytes(b"tampered")
        with self.assertRaisesRegex(RuntimeExtensionPackageStoreError, "object_corrupt"):
            self.store.get(digest)

    def test_existing_object_is_not_overwritten(self):
        digest = self.store.put(self.package)
        path = self.root / "runtime-extension-store" / "sha256" / digest[:2] / f"{digest}.zip"
        original_inode = path.stat().st_ino
        self.assertEqual(self.store.put(self.package), digest)
        self.assertEqual(path.stat().st_ino, original_inode)


if __name__ == "__main__":
    unittest.main()
