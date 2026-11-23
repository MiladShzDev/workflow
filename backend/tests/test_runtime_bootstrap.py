import tempfile
import unittest
from pathlib import Path

from agent.inference.runtime_bootstrap import (
    APP_BUNDLE_ENV,
    EXECUTABLE_ENV,
    MANAGED_ROOT_ENV,
    build_runtime_registry,
)


class RuntimeBootstrapTests(unittest.TestCase):
    def test_empty_configuration_leaves_runtime_unavailable(self):
        registry = build_runtime_registry({})
        self.assertIsNone(registry._executable)

    def test_app_bundle_uses_flat_bundled_executable_path(self):
        with tempfile.TemporaryDirectory() as temp:
            app = Path(temp) / "desktop.app"
            executable = app / "Contents" / "Frameworks" / "InferenceEngines" / "llama-cli"
            executable.parent.mkdir(parents=True)
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)
            registry = build_runtime_registry({APP_BUNDLE_ENV: str(app)})
            self.assertEqual(registry._executable, executable.resolve())

    def test_app_bundle_prevents_managed_runtime_from_overriding_inference_engine(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            app = root / "desktop.app"
            bundled = app / "Contents" / "Frameworks" / "InferenceEngines" / "llama-cli"
            bundled.parent.mkdir(parents=True)
            bundled.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            bundled.chmod(0o700)

            managed_root = root / "managed-runtimes"
            managed = managed_root / "llama.cpp-cli-9.9.9" / "bin" / "llama-cli"
            managed.parent.mkdir(parents=True)
            managed.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            managed.chmod(0o700)
            (managed_root / "active-runtime.json").write_text(
                '{"schema_version":1,"runtime_id":"llama.cpp-cli","version":"9.9.9",'
                '"manifest_sequence":1,"manifest_sha256":"' + "a" * 64 + '",'
                '"packages":{"llama.cpp-cli":"llama.cpp-cli-9.9.9"},'
                '"entrypoints":{"llama.cpp-cli":"bin/llama-cli"}}\n',
                encoding="utf-8",
            )

            registry = build_runtime_registry({
                APP_BUNDLE_ENV: str(app),
                MANAGED_ROOT_ENV: str(managed_root),
                EXECUTABLE_ENV: str(managed),
            })

            self.assertEqual(registry.executable_path, bundled.resolve())
            self.assertNotEqual(registry.executable_path, managed.resolve())

    def test_app_bundle_keeps_managed_runtime_as_fallback_when_bundle_binary_is_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            app = root / "desktop.app"
            managed_root = root / "managed-runtimes"
            executable = managed_root / "runtime-1" / "bin" / "llama-cli"
            executable.parent.mkdir(parents=True)
            executable.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")
            executable.chmod(0o700)
            (managed_root / "active-runtime.txt").write_text("runtime-1\\n", encoding="utf-8")
            registry = build_runtime_registry({
                APP_BUNDLE_ENV: str(app),
                MANAGED_ROOT_ENV: str(managed_root),
            })
            self.assertEqual(registry.executable_path, executable.resolve())

    def test_explicit_executable_is_resolved(self):
        with tempfile.TemporaryDirectory() as temp:
            executable = Path(temp) / "llama-cli"
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)

            registry = build_runtime_registry({EXECUTABLE_ENV: str(executable)})

            self.assertEqual(registry._executable, executable.resolve())

    def test_managed_root_is_used_when_explicit_path_is_unset(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "managed"
            executable = root / "runtime-1" / "bin" / "llama-cli"
            executable.parent.mkdir(parents=True)
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)
            (root / "active-runtime.txt").write_text("runtime-1\n", encoding="utf-8")

            registry = build_runtime_registry({MANAGED_ROOT_ENV: str(root)})

            self.assertEqual(registry._executable, executable.resolve())

    def test_app_state_root_falls_back_to_managed_runtime_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            app_root = Path(temp) / "app-state"
            app_root.mkdir()
            runtime_root = app_root / "runtimes"
            executable = runtime_root / "llama.cpp-cli-1.0" / "bin" / "llama-cli"
            executable.parent.mkdir(parents=True)
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)
            (runtime_root / "active-runtime.json").write_text(
                '{"schema_version":1,"runtime_id":"llama.cpp-cli","version":"1.0",'
                '"manifest_sequence":1,"manifest_sha256":"' + "a" * 64 + '",'
                '"packages":{"llama.cpp-cli":"llama.cpp-cli-1.0"},'
                '"entrypoints":{"llama.cpp-cli":"bin/llama-cli"}}\n',
                encoding="utf-8",
            )

            registry = build_runtime_registry({"MYAGENT_APP_STATE_ROOT": str(app_root)})

            self.assertEqual(registry._executable, executable.resolve())

    def test_app_state_root_is_not_created_during_startup(self):
        with tempfile.TemporaryDirectory() as temp:
            missing_root = Path(temp) / "missing"
            registry = build_runtime_registry({"MYAGENT_APP_STATE_ROOT": str(missing_root)})
            self.assertIsNone(registry._executable)
            self.assertFalse(missing_root.exists())

    def test_whitespace_configuration_is_treated_as_unset(self):
        registry = build_runtime_registry({
            EXECUTABLE_ENV: "   ",
            MANAGED_ROOT_ENV: "\t",
        })
        self.assertIsNone(registry._executable)


if __name__ == "__main__":
    unittest.main()
