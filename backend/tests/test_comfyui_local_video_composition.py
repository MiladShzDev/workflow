from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from agent.inference.comfyui_catalog import (
    ComfyUINodeAdmissionCatalog,
    ComfyUIWorkflowTemplateCatalog,
)
from agent.inference.comfyui_local_video_composition import (
    ComfyUILocalCompositionError,
    build_comfyui_local_video_driver_composition,
)
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_generation_execution_contract import VideoRuntimeIdentity


class ComfyUILocalVideoCompositionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.data_root = self.root / "data"
        for name in ("models", "input", "output"):
            (self.data_root / name).mkdir(parents=True)
        self.runtime_root = self.root / "runtime"
        self.runtime_root.mkdir()
        self.package_root = self.root / "packages"
        self.package_root.mkdir()
        self.executable = self.root / "python"
        self.executable.write_bytes(b"python")
        self.identity = VideoRuntimeIdentity(
            runtime_id="comfyui-local",
            version="0.46.4",
            target=PlatformTarget("darwin", "arm64", "cpu", "generic"),
            candidate_fingerprint=hashlib.sha256(b"candidate").hexdigest(),
            package_sha256=hashlib.sha256(b"package").hexdigest(),
            manifest_sequence=1,
            manifest_sha256=hashlib.sha256(b"manifest").hexdigest(),
        )
        self.node_catalog = ComfyUINodeAdmissionCatalog(
            "comfyui-core", "1.0.0", ()
        )
        self.template_catalog = ComfyUIWorkflowTemplateCatalog(
            "comfyui-workflows", "1.0.0", ()
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_builds_one_trusted_local_driver_with_fixed_loopback_endpoint(self):
        composition = build_comfyui_local_video_driver_composition(
            runtime_identity=self.identity,
            runtime_root=self.runtime_root,
            executable=self.executable,
            package_store_root=self.package_root,
            comfyui_data_root=self.data_root,
            model_roots=(self.data_root / "models",),
            node_admission_catalog=self.node_catalog,
            template_catalog=self.template_catalog,
            artifact_records_factory=lambda _request: ("model-ref", {}),
            port=8188,
        )

        self.assertEqual(composition.runtime_id, "comfyui-local")
        self.assertEqual(
            composition._execution_endpoint, "http://127.0.0.1:8188"
        )
        self.assertEqual(composition.driver.descriptor.tasks, ("video_generation",))

    def test_invalid_port_is_rejected_before_resource_construction(self):
        with self.assertRaisesRegex(
            ComfyUILocalCompositionError,
            "COMFYUI_LOCAL_COMPOSITION_CONFIGURATION_INVALID",
        ):
            build_comfyui_local_video_driver_composition(
                runtime_identity=self.identity,
                runtime_root=self.runtime_root,
                executable=self.executable,
                package_store_root=self.package_root,
                comfyui_data_root=self.data_root,
                model_roots=(),
                node_admission_catalog=self.node_catalog,
                template_catalog=self.template_catalog,
                artifact_records_factory=lambda _request: ("model-ref", {}),
                port=65536,
            )


if __name__ == "__main__":
    unittest.main()
