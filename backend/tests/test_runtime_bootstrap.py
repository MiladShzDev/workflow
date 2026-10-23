import tempfile
import unittest
from pathlib import Path

from agent.inference.runtime_bootstrap import (
    EXECUTABLE_ENV,
    MANAGED_ROOT_ENV,
    build_runtime_registry,
)


class RuntimeBootstrapTests(unittest.TestCase):
    def test_empty_configuration_leaves_runtime_unavailable(self):
        registry = build_runtime_registry({})
        self.assertIsNone(registry._executable)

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

    def test_whitespace_configuration_is_treated_as_unset(self):
        registry = build_runtime_registry({
            EXECUTABLE_ENV: "   ",
            MANAGED_ROOT_ENV: "\t",
        })
        self.assertIsNone(registry._executable)


if __name__ == "__main__":
    unittest.main()
