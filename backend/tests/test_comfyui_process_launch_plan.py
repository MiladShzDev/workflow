from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from agent.inference.comfyui_process_launch_plan import (
    build_comfyui_process_launch_plan,
)
from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessError,
    ComfyUIProcessLaunchSpec,
)


class ComfyUIProcessLaunchPlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.runtime_root = self.root / "runtime"
        self.runtime_root.mkdir()
        (self.runtime_root / "main.py").write_text(
            "# ComfyUI entrypoint" + chr(10)
        )
        self.executable = self.root / "python"
        self.executable.write_text(
            "#!/bin/sh" + chr(10) + "exit 0" + chr(10)
        )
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
            model_roots=(),
            package_ids=(),
            enable_custom_nodes=False,
            execution_mode="trusted_local",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_compiles_fixed_loopback_argv_without_shell(self):
        plan = build_comfyui_process_launch_plan(self.spec, port=49152)
        self.assertEqual(plan.executable, self.executable)
        self.assertEqual(plan.working_directory, self.runtime_root)
        self.assertEqual(plan.endpoint, "http://127.0.0.1:49152")
        self.assertEqual(plan.arguments[0], str(self.runtime_root / "main.py"))
        self.assertEqual(
            plan.arguments,
            (
                str(self.runtime_root / "main.py"),
                "--base-directory", str(self.data_root),
                "--input-directory", str(self.data_root / "input"),
                "--output-directory", str(self.data_root / "output"),
                "--listen", "127.0.0.1",
                "--port", "49152",
                "--disable-auto-launch",
                "--offline",
                "--disable-all-custom-nodes",
            ),
        )
        self.assertEqual(plan.execution_mode, "trusted_local")
        self.assertEqual(plan.runtime_version, self.spec.runtime_version)
        self.assertEqual(plan.package_ids, self.spec.package_ids)
        self.assertIsNone(plan.extra_model_paths_config_path)
        self.assertIsNone(plan.extra_model_paths_config)

    def test_rejects_invalid_or_boolean_port(self):
        for port in (True, 1, 65536, "8188"):
            with self.subTest(port=port), self.assertRaisesRegex(
                ComfyUIProcessError, "COMFYUI_PROCESS_LAUNCH_PLAN_INPUT_INVALID"
            ):
                build_comfyui_process_launch_plan(self.spec, port=port)

    def test_rejects_custom_nodes_until_activation_path_is_bound(self):
        spec = ComfyUIProcessLaunchSpec(
            runtime_version=self.spec.runtime_version,
            runtime_fingerprint=self.spec.runtime_fingerprint,
            package_set_fingerprint=self.spec.package_set_fingerprint,
            executable=self.spec.executable,
            runtime_root=self.spec.runtime_root,
            package_store_root=self.spec.package_store_root,
            comfyui_data_root=self.spec.comfyui_data_root,
            model_roots=(),
            package_ids=("reviewed-node",),
            enable_custom_nodes=True,
            execution_mode="trusted_local",
        )
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_CUSTOM_NODE_ACTIVATION_UNAVAILABLE"
        ):
            build_comfyui_process_launch_plan(spec, port=8188)

    def test_rejects_missing_comfyui_entrypoint(self):
        (self.runtime_root / "main.py").unlink()
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_LAUNCH_ARTIFACT_INVALID"
        ):
            build_comfyui_process_launch_plan(self.spec, port=8188)

    def test_maps_additional_model_roots_through_json_yaml_subset(self):
        spec = ComfyUIProcessLaunchSpec(
            runtime_version=self.spec.runtime_version,
            runtime_fingerprint=self.spec.runtime_fingerprint,
            package_set_fingerprint=self.spec.package_set_fingerprint,
            executable=self.spec.executable,
            runtime_root=self.runtime_root,
            package_store_root=self.spec.package_store_root,
            comfyui_data_root=self.data_root,
            model_roots=(self.model_root,),
            package_ids=(),
            enable_custom_nodes=False,
            execution_mode="trusted_local",
        )
        plan = build_comfyui_process_launch_plan(spec, port=8188)
        self.assertEqual(
            plan.extra_model_paths_config_path,
            self.data_root / "myagent-extra-model-paths.yaml",
        )
        self.assertEqual(
            json.loads(plan.extra_model_paths_config),
            {"myagent_model_root_0": {
                "base_path": str(self.model_root),
                **{category: category for category in (
                    "checkpoints", "diffusion_models", "unet", "text_encoders",
                    "clip", "vae", "loras", "controlnet", "upscale_models", "embeddings",
                )},
            }},
        )
        index = plan.arguments.index("--extra-model-paths-config")
        self.assertEqual(
            plan.arguments[index + 1],
            str(plan.extra_model_paths_config_path),
        )

    def test_rejects_symlink_model_root(self):
        link = self.root / "model-link"
        link.mkdir()
        spec = ComfyUIProcessLaunchSpec(
            runtime_version=self.spec.runtime_version,
            runtime_fingerprint=self.spec.runtime_fingerprint,
            package_set_fingerprint=self.spec.package_set_fingerprint,
            executable=self.executable,
            runtime_root=self.runtime_root,
            package_store_root=self.spec.package_store_root,
            comfyui_data_root=self.data_root,
            model_roots=(link,),
            package_ids=(),
            enable_custom_nodes=False,
        )
        link.rmdir()
        link.symlink_to(self.model_root, target_is_directory=True)
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_MODEL_ROOT_INVALID"
        ):
            build_comfyui_process_launch_plan(spec, port=8188)


if __name__ == "__main__":
    unittest.main()
