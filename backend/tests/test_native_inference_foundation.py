import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from agent.inference import ModelFormat, ModelInspector, ResourcePlanner, RuntimeRegistry, SystemProfile, SystemProfiler


class NativeInferenceFoundationTests(unittest.TestCase):
    def test_recognizes_gguf_without_loading_it(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            model = root / "sample.gguf"
            model.write_bytes(b"GGUF" + b"\x00" * 16)
            result = ModelInspector([root]).inspect_model(model)
            self.assertEqual(result.format, ModelFormat.GGUF)
            self.assertTrue(result.runnable_candidate)
            resolution = RuntimeRegistry().resolve_runtime(result, "darwin")
            self.assertFalse(resolution.supported)
            self.assertEqual(resolution.reason_code, "RUNTIME_NOT_INSTALLED")

    def test_managed_runtime_registry_resolves_active_runtime(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "runtimes"
            executable = root / "version-1" / "bin" / "llama-cli"
            executable.parent.mkdir(parents=True)
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)
            (root / "active-runtime.txt").write_text("version-1\n", encoding="utf-8")
            registry = RuntimeRegistry(managed_runtime_root=root)
            self.assertEqual(registry._executable, executable.resolve())

    def test_managed_runtime_registry_rejects_pointer_traversal(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "runtimes"
            root.mkdir()
            outside = Path(temp) / "outside"
            (outside / "bin").mkdir(parents=True)
            executable = outside / "bin" / "llama-cli"
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)
            (root / "active-runtime.txt").write_text("../outside\n", encoding="utf-8")
            registry = RuntimeRegistry(managed_runtime_root=root)
            self.assertIsNone(registry._executable)

    def test_managed_runtime_registry_rejects_symlink_pointer(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "runtimes"
            root.mkdir()
            target = Path(temp) / "pointer.txt"
            target.write_text("version-1\n", encoding="utf-8")
            (root / "active-runtime.txt").symlink_to(target)
            registry = RuntimeRegistry(managed_runtime_root=root)
            self.assertIsNone(registry._executable)

    def test_rejects_path_outside_approved_root(self):
        with TemporaryDirectory() as temp:
            base = Path(temp)
            approved = base / "approved"
            approved.mkdir()
            outside = base / "outside.gguf"
            outside.write_bytes(b"GGUF" + b"\x00")
            result = ModelInspector([approved]).inspect_model(outside)
            self.assertEqual(result.reason_code, "PATH_OUTSIDE_APPROVED_ROOT")
            self.assertFalse(result.runnable_candidate)

    def test_rejects_symlink_model(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            real = root / "real.gguf"
            real.write_bytes(b"GGUF" + b"\x00")
            link = root / "link.gguf"
            try:
                link.symlink_to(real)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are not available in this environment")
            result = ModelInspector([root]).inspect_model(link)
            self.assertEqual(result.reason_code, "SYMLINK_REJECTED")

    def test_resource_planner_reserves_headroom_and_fails_closed(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            model_path = root / "sample.gguf"
            model_path.write_bytes(b"GGUF" + b"\x00" * 16)
            inspected = ModelInspector([root]).inspect_model(model_path)
            profile = SystemProfile("darwin", "arm64", 8 * 1024**3, 3 * 1024**3)
            estimate = ResourcePlanner().estimate_resources(inspected, profile)
            self.assertTrue(estimate.is_advisory)
            self.assertGreater(estimate.required_ram_bytes, estimate.model_bytes)
            self.assertFalse(estimate.fits_available_ram)

    def test_unknown_formats_never_resolve_to_runtime(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            model_path = root / "sample.bin"
            model_path.write_bytes(b"data")
            inspected = ModelInspector([root]).inspect_model(model_path)
            result = RuntimeRegistry().resolve_runtime(inspected, "windows")
            self.assertFalse(result.supported)
            self.assertEqual(result.reason_code, "UNSUPPORTED_MODEL_FORMAT")

    def test_rejects_invalid_resource_profiles(self):
        with self.assertRaises(ValueError):
            SystemProfile("darwin", "arm64", 4, 5)

    def test_profiler_reports_memory_and_optional_storage_without_guessing_accelerator(self):
        with TemporaryDirectory() as temp:
            with patch.object(SystemProfiler, "_memory_bytes", return_value=(16_000, 6_000)), patch.object(
                SystemProfiler, "_accelerator_info", return_value=(None, None)
            ):
                profile = SystemProfiler().profile_system(temp)
            self.assertEqual(profile.total_ram_bytes, 16_000)
            self.assertEqual(profile.available_ram_bytes, 6_000)
            self.assertIsNotNone(profile.available_storage_bytes)
            self.assertIsNone(profile.accelerator)
            self.assertIsNone(profile.available_device_memory_bytes)

    def test_macos_memory_probe_uses_sysctl_and_vm_stat(self):
        total = Mock(stdout="17179869184\n")
        vm = Mock(stdout=(
            "Mach Virtual Memory Statistics: (page size of 16384 bytes)\n"
            "Pages free:                              10.\n"
            "Pages inactive:                          20.\n"
            "Pages speculative:                        5.\n"
        ))
        with patch("agent.inference.system_profiler.subprocess.run", side_effect=[total, vm]) as run:
            total_bytes, available_bytes = SystemProfiler._macos_memory_bytes()
        self.assertEqual(total_bytes, 16 * 1024**3)
        self.assertEqual(available_bytes, 35 * 16384)
        self.assertEqual(run.call_count, 2)

    def test_profiler_clamps_available_memory_to_total(self):
        with patch.object(SystemProfiler, "_memory_bytes", return_value=(8_000, 12_000)):
            profile = SystemProfiler().profile_system()
        self.assertEqual(profile.available_ram_bytes, profile.total_ram_bytes)

    def test_inspector_does_not_create_missing_approved_root(self):
        with TemporaryDirectory() as temp:
            missing = Path(temp) / "not-created"
            with self.assertRaises(ValueError):
                ModelInspector([missing])
            self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
