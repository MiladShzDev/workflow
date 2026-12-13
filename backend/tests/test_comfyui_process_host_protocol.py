from __future__ import annotations

import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from agent.inference.comfyui_process_host_protocol import (
    encode_comfyui_host_launch_request,
)
from agent.inference.comfyui_process_launch_plan import (
    build_comfyui_process_launch_plan,
)
from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessError,
    ComfyUIProcessLaunchSpec,
)


class ComfyUIHostLaunchProtocolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        runtime = self.root / "runtime"
        runtime.mkdir()
        (runtime / "main.py").write_text("# ComfyUI" + chr(10))
        executable = self.root / "python"
        executable.write_text("#!/bin/sh" + chr(10))
        executable.chmod(0o700)
        data = self.root / "data"
        for name in ("models", "input", "output"):
            (data / name).mkdir(parents=True)
        self.model_root = self.root / "additional-models"
        self.model_root.mkdir()
        self.spec_values = {
            "runtime_version": "0.46.4",
            "runtime_fingerprint": hashlib.sha256(b"runtime").hexdigest(),
            "package_set_fingerprint": hashlib.sha256(b"packages").hexdigest(),
            "executable": executable,
            "runtime_root": runtime,
            "package_store_root": self.root / "packages",
            "comfyui_data_root": data,
            "model_roots": (),
            "package_ids": (),
            "enable_custom_nodes": False,
            "execution_mode": "trusted_local",
        }

    def tearDown(self):
        self.temp.cleanup()

    def _plan(self, *, extra_model_roots=()):
        values = dict(self.spec_values)
        values["model_roots"] = extra_model_roots
        spec = ComfyUIProcessLaunchSpec(**values)
        return build_comfyui_process_launch_plan(spec, port=49152)

    def test_encodes_exact_compiled_plan_as_version_two_request(self):
        plan = self._plan()
        encoded = encode_comfyui_host_launch_request(
            plan, request_id="comfyui-start-001"
        )
        payload = json.loads(encoded)
        self.assertEqual(payload["schema_version"], 2)
        self.assertEqual(payload["request_id"], "comfyui-start-001")
        self.assertEqual(payload["executable"], str(plan.executable))
        self.assertEqual(payload["arguments"], list(plan.arguments))
        self.assertEqual(payload["working_directory"], str(plan.working_directory))
        self.assertEqual(payload["endpoint"], plan.endpoint)
        self.assertEqual(payload["data_root"], str(plan.comfyui_data_root))
        self.assertEqual(payload["runtime_fingerprint"], plan.runtime_fingerprint)
        self.assertEqual(payload["node_set_fingerprint"], plan.package_set_fingerprint)
        self.assertEqual(payload["filesystem_scope_fingerprint"], plan.filesystem_scope_fingerprint)
        self.assertEqual(payload["execution_mode"], "trusted_local")
        self.assertIsNone(payload["extra_model_paths_config_base64"])

    def test_encodes_generated_model_path_config_without_loss(self):
        plan = self._plan(extra_model_roots=(self.model_root,))
        payload = json.loads(encode_comfyui_host_launch_request(
            plan, request_id="comfyui-start-002"
        ))
        self.assertEqual(
            base64.b64decode(payload["extra_model_paths_config_base64"]),
            plan.extra_model_paths_config,
        )

    def test_rejects_invalid_request_ids(self):
        plan = self._plan()
        for request_id in ("", "../escape", "white space", "x" * 129):
            with self.subTest(request_id=request_id), self.assertRaisesRegex(
                ComfyUIProcessError, "COMFYUI_HOST_LAUNCH_REQUEST_INVALID"
            ):
                encode_comfyui_host_launch_request(plan, request_id=request_id)

    def test_rejects_non_launch_plan(self):
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_HOST_LAUNCH_PLAN_INVALID"
        ):
            encode_comfyui_host_launch_request(object(), request_id="start-1")


if __name__ == "__main__":
    unittest.main()
