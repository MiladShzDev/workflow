from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from agent.inference.comfyui_process_config import (
    materialize_extra_model_paths_config,
)
from agent.inference.comfyui_process_launch_plan import (
    build_comfyui_process_launch_plan,
)
from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessError,
    ComfyUIProcessLaunchSpec,
)


class ComfyUIProcessConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.runtime_root = self.root / "runtime"
        self.runtime_root.mkdir()
        (self.runtime_root / "main.py").write_text("entrypoint")
        self.executable = self.root / "python"
        self.executable.write_text("#!/bin/sh\nexit 0\n")
        self.executable.chmod(0o700)
        self.data_root = self.root / "comfyui-data"
        for namespace in ("models", "input", "output"):
            (self.data_root / namespace).mkdir(parents=True)
        self.model_root = self.root / "additional-models"
        self.model_root.mkdir()
        self.spec = ComfyUIProcessLaunchSpec(
            runtime_version="0.46.4",
            runtime_fingerprint=hashlib.sha256(b"runtime").hexdigest(),
            package_set_fingerprint=hashlib.sha256(b"packages").hexdigest(),
            executable=self.executable,
            runtime_root=self.runtime_root,
            package_store_root=self.root / "packages",
            comfyui_data_root=self.data_root,
            model_roots=(self.model_root,),
            package_ids=(),
            enable_custom_nodes=False,
            execution_mode="trusted_local",
        )
        self.plan = build_comfyui_process_launch_plan(self.spec, port=8188)

    def tearDown(self):
        self.temp.cleanup()

    def test_atomically_materializes_exact_compiler_config(self):
        path = materialize_extra_model_paths_config(self.plan)
        self.assertEqual(path, self.data_root / "myagent-extra-model-paths.yaml")
        self.assertEqual(path.read_bytes(), self.plan.extra_model_paths_config)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(json.loads(path.read_text()), json.loads(self.plan.extra_model_paths_config))

    def test_rejects_symlink_destination_without_touching_target(self):
        outside = self.root / "outside.yaml"
        outside.write_text("untouched")
        destination = self.data_root / "myagent-extra-model-paths.yaml"
        destination.symlink_to(outside)
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_CONFIG_DESTINATION_INVALID"
        ):
            materialize_extra_model_paths_config(self.plan)
        self.assertEqual(outside.read_text(), "untouched")
        self.assertTrue(destination.is_symlink())

    def test_rejects_config_path_outside_managed_data_root(self):
        forged = replace(
            self.plan,
            extra_model_paths_config_path=self.root / "outside.yaml",
        )
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_CONFIG_PLAN_INVALID"
        ):
            materialize_extra_model_paths_config(forged)

    def test_rejects_non_object_config_payload(self):
        forged = replace(self.plan, extra_model_paths_config=b"[]")
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_CONFIG_CONTENT_INVALID"
        ):
            materialize_extra_model_paths_config(forged)

    def test_no_extra_model_config_is_a_noop(self):
        spec = replace(self.spec, model_roots=())
        plan = build_comfyui_process_launch_plan(spec, port=8188)
        self.assertIsNone(materialize_extra_model_paths_config(plan))


if __name__ == "__main__":
    unittest.main()
