import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from agent.inference.runtime_resource_preflight import (
    ResourcePreflightError,
    RuntimeResourcePreflight,
)


class RuntimeResourcePreflightTests(unittest.TestCase):
    def evaluate(self, root, *, free=10_000, ram=8_000, min_ram=4_000,
                 download=1_000, unpacked=2_000, reserve=100):
        service = RuntimeResourcePreflight(
            disk_usage=lambda _path: SimpleNamespace(free=free),
            reserve_disk_bytes=reserve,
        )
        return service.evaluate(
            managed_root=root,
            download_bytes=download,
            unpacked_bytes=unpacked,
            available_ram_bytes=ram,
            minimum_ram_bytes=min_ram,
        )

    def test_ready_when_disk_and_ram_requirements_are_met(self):
        with tempfile.TemporaryDirectory() as raw:
            result = self.evaluate(Path(raw).resolve(strict=True))
        self.assertTrue(result.ready)
        self.assertEqual(result.required_disk_bytes, 3_100)
        self.assertEqual(result.reason_codes, ())

    def test_reports_disk_and_memory_shortfalls_deterministically(self):
        with tempfile.TemporaryDirectory() as raw:
            result = self.evaluate(Path(raw).resolve(strict=True), free=3_099, ram=3_999)
        self.assertFalse(result.ready)
        self.assertEqual(result.reason_codes, ("insufficient_disk_space", "insufficient_memory"))

    def test_rejects_relative_and_missing_roots(self):
        with self.assertRaisesRegex(ResourcePreflightError, "unsafe_managed_root"):
            self.evaluate("relative/path")
        with tempfile.TemporaryDirectory() as raw:
            with self.assertRaises(ResourcePreflightError):
                self.evaluate(Path(raw) / "missing")

    def test_rejects_symlink_root(self):
        with tempfile.TemporaryDirectory() as raw:
            parent = Path(raw)
            target = parent / "target"
            target.mkdir()
            link = parent / "link"
            link.symlink_to(target, target_is_directory=True)
            with self.assertRaisesRegex(ResourcePreflightError, "unsafe_managed_root"):
                self.evaluate(link)

    def test_rejects_invalid_or_empty_requirements(self):
        with tempfile.TemporaryDirectory() as raw:
            for overrides in (
                {"download": -1},
                {"unpacked": 0, "download": 0},
                {"min_ram": 0},
            ):
                with self.subTest(overrides=overrides):
                    with self.assertRaises(ResourcePreflightError):
                        self.evaluate(Path(raw), **overrides)

    def test_does_not_create_managed_root(self):
        with tempfile.TemporaryDirectory() as raw:
            missing = Path(raw) / "not-created"
            with self.assertRaises(ResourcePreflightError):
                self.evaluate(missing)
            self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
