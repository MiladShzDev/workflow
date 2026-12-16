from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessAttestation,
    ComfyUIProcessHostCapabilities,
    ComfyUIProcessLaunchSpec,
    ComfyUIProcessSupervisor,
)
from agent.inference.comfyui_video_driver_composition import (
    ComfyUIVideoDriverComposition,
    ComfyUIVideoDriverCompositionError,
)
from agent.inference.runtime_inference_adapters import RuntimeInferenceHostTarget
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoModelArtifact,
    VideoModelIdentity,
    VideoRuntimeIdentity,
)


class _FakeHost:
    def __init__(
        self,
        *,
        trusted_local: bool = True,
        endpoint: str = "http://127.0.0.1:8188",
    ):
        self.endpoint = endpoint
        self.launch_count = 0
        self.terminate_count = 0
        self.attestation = None
        self.capability = ComfyUIProcessHostCapabilities(
            helper_verified=True,
            process_sandboxed=False,
            network_egress_denied=False,
            filesystem_scope_enforced=False,
            custom_node_execution_supported=False,
            trusted_local_execution_supported=trusted_local,
        )

    def capabilities(self):
        return self.capability

    async def launch(self, spec):
        self.launch_count += 1
        self.attestation = ComfyUIProcessAttestation(
            process_id=812,
            process_start_identity="comfyui-start-812",
            endpoint=self.endpoint,
            runtime_version=spec.runtime_version,
            runtime_fingerprint=spec.runtime_fingerprint,
            package_set_fingerprint=spec.package_set_fingerprint,
            filesystem_scope_fingerprint=spec.filesystem_scope_fingerprint,
            helper_identity="comfyui-host-xpc",
            sandbox_profile_id="trusted-local-no-sandbox",
            network_egress_denied=False,
            filesystem_scope_enforced=False,
            custom_nodes_enabled=spec.enable_custom_nodes,
            execution_mode="trusted_local",
        )
        return self.attestation

    def verify_ownership(self, attestation):
        return self.attestation == attestation

    async def terminate(self, attestation, *, timeout_seconds):
        self.terminate_count += 1
        if self.attestation == attestation:
            self.attestation = None


class ComfyUIVideoDriverCompositionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.data_root = self.root / "comfyui-data"
        for name in ("models", "input", "output"):
            (self.data_root / name).mkdir(parents=True, exist_ok=True)
        self.runtime_root = self.root / "runtime"
        self.runtime_root.mkdir()
        self.package_root = self.root / "packages"
        self.package_root.mkdir()
        self.executable = self.root / "python"
        self.executable.write_bytes(b"python")
        self.target = RuntimeInferenceHostTarget(
            "linux", "x86_64", "generic", "cpu"
        )
        self.runtime_identity = VideoRuntimeIdentity(
            runtime_id="comfyui-local",
            version="0.46.4",
            target=PlatformTarget("linux", "x86_64", "cpu", "generic"),
            candidate_fingerprint=hashlib.sha256(b"runtime").hexdigest(),
            package_sha256=hashlib.sha256(b"runtime-package").hexdigest(),
            manifest_sequence=1,
            manifest_sha256=hashlib.sha256(b"manifest").hexdigest(),
        )
        model_path = self.root / "model.safetensors"
        model_path.write_bytes(b"model")
        model_data = model_path.read_bytes()
        self.request = VideoExecutionRequest(
            request_id="comfyui-composition-test",
            runtime_id="comfyui-local",
            host_target=self.target,
            model=VideoModelIdentity(
                model_id="publisher/video",
                revision="revision-1",
                architecture="video-architecture",
                task="video_generation",
                artifact_format="safetensors",
                fingerprint=hashlib.sha256(b"model-identity").hexdigest(),
            ),
            mode="text_to_video",
            prompt="A moving landscape",
            parameters={},
            artifacts=(
                VideoModelArtifact(
                    role="primary_model",
                    path=model_path,
                    size_bytes=len(model_data),
                    sha256=hashlib.sha256(model_data).hexdigest(),
                ),
            ),
            timeout_seconds=120,
            runtime_identity=self.runtime_identity,
        )
        self.host = _FakeHost()
        self.supervisor = ComfyUIProcessSupervisor(self.host)
        self.workflow_service = SimpleNamespace(
            execute_compatible=AsyncMock(),
            _execution_client=SimpleNamespace(
                base_url="http://127.0.0.1:8188",
                _owned_process_check=self.supervisor.is_owned_process,
                close=AsyncMock(),
            ),
            _discovery_client=SimpleNamespace(
                base_url="http://127.0.0.1:8188",
                close=AsyncMock(),
            ),
        )

    def tearDown(self):
        self.temp.cleanup()

    def _spec(self, request):
        identity = request.runtime_identity
        return ComfyUIProcessLaunchSpec(
            runtime_version=identity.version,
            runtime_fingerprint=identity.candidate_fingerprint,
            package_set_fingerprint=hashlib.sha256(b"node-set").hexdigest(),
            executable=self.executable,
            runtime_root=self.runtime_root,
            package_store_root=self.package_root,
            comfyui_data_root=self.data_root,
            model_roots=(),
            package_ids=(),
            enable_custom_nodes=False,
            execution_mode="trusted_local",
        )

    def _composition(self, *, endpoint="http://127.0.0.1:8188"):
        self.workflow_service._execution_client.base_url = endpoint
        self.workflow_service._discovery_client.base_url = endpoint
        return ComfyUIVideoDriverComposition(
            runtime_id="comfyui-local",
            host_targets=(self.target,),
            workflow_execution_service=self.workflow_service,
            process_supervisor=self.supervisor,
            launch_spec_factory=self._spec,
            artifact_records_factory=lambda _request: ("model-main", {}),
            execution_mode="trusted_local",
        )

    async def test_process_readiness_binds_exact_runtime_and_shared_supervisor(self):
        composition = self._composition()

        await composition.ensure_process_ready(self.request)

        self.assertEqual(self.host.launch_count, 1)
        self.assertTrue(self.supervisor.is_owned_process())
        self.assertEqual(
            self.supervisor.attestation.runtime_fingerprint,
            self.runtime_identity.candidate_fingerprint,
        )

        await composition.close()
        self.assertEqual(self.host.terminate_count, 1)

    async def test_close_releases_clients_and_stops_process(self):
        composition = self._composition()
        await composition.ensure_process_ready(self.request)

        await composition.close()

        self.workflow_service._execution_client.close.assert_awaited_once()
        self.workflow_service._discovery_client.close.assert_awaited_once()
        self.assertEqual(self.host.terminate_count, 1)

    async def test_runtime_fingerprint_mismatch_is_rejected_before_launch(self):
        composition = self._composition()

        def mismatched_spec(request):
            spec = self._spec(request)
            return ComfyUIProcessLaunchSpec(
                runtime_version=spec.runtime_version,
                runtime_fingerprint=hashlib.sha256(b"other-runtime").hexdigest(),
                package_set_fingerprint=spec.package_set_fingerprint,
                executable=spec.executable,
                runtime_root=spec.runtime_root,
                package_store_root=spec.package_store_root,
                comfyui_data_root=spec.comfyui_data_root,
                model_roots=spec.model_roots,
                package_ids=spec.package_ids,
                execution_mode=spec.execution_mode,
            )

        composition._launch_spec_factory = mismatched_spec
        with self.assertRaisesRegex(
            RuntimeError, "COMFYUI_VIDEO_PROCESS_RUNTIME_IDENTITY_MISMATCH"
        ):
            await composition.ensure_process_ready(self.request)
        self.assertEqual(self.host.launch_count, 0)

    async def test_endpoint_mismatch_stops_unexpected_process(self):
        composition = self._composition(endpoint="http://127.0.0.1:8190")

        with self.assertRaisesRegex(
            RuntimeError, "COMFYUI_VIDEO_PROCESS_ATTESTATION_MISMATCH"
        ):
            await composition.ensure_process_ready(self.request)

        self.assertEqual(self.host.launch_count, 1)
        self.assertEqual(self.host.terminate_count, 1)
        self.assertFalse(self.supervisor.is_owned_process())

    def test_execution_api_must_share_supervisor_ownership_check(self):
        self.workflow_service._execution_client._owned_process_check = lambda: True
        with self.assertRaisesRegex(
            ComfyUIVideoDriverCompositionError,
            "COMFYUI_VIDEO_PROCESS_SUPERVISOR_BINDING_INVALID",
        ):
            self._composition()

    def test_trusted_local_requires_explicit_host_capability(self):
        self.host.capability = ComfyUIProcessHostCapabilities(
            helper_verified=False,
            process_sandboxed=False,
            network_egress_denied=False,
            filesystem_scope_enforced=False,
            custom_node_execution_supported=False,
            trusted_local_execution_supported=False,
        )
        with self.assertRaisesRegex(
            ComfyUIVideoDriverCompositionError,
            "COMFYUI_VIDEO_PROCESS_EXECUTION_MODE_UNAVAILABLE",
        ):
            self._composition()


if __name__ == "__main__":
    unittest.main()
