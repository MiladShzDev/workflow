from __future__ import annotations

import unittest
from unittest.mock import AsyncMock, patch

from agent.inference.comfyui_local_process_host import ComfyUILocalProcessHost
from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessHostCapabilities,
    ComfyUIProcessError,
)


class ComfyUILocalProcessHostTests(unittest.IsolatedAsyncioTestCase):
    def test_capabilities_advertise_trusted_local_without_sandbox_claims(self):
        capabilities = ComfyUILocalProcessHost().capabilities()
        self.assertIsInstance(capabilities, ComfyUIProcessHostCapabilities)
        self.assertTrue(capabilities.trusted_local_execution_supported)
        self.assertFalse(capabilities.process_sandboxed)
        self.assertFalse(capabilities.network_egress_denied)
        self.assertFalse(capabilities.filesystem_scope_enforced)
        self.assertFalse(capabilities.custom_node_execution_supported)

    async def test_launch_rejects_sandboxed_mode(self):
        host = ComfyUILocalProcessHost()
        spec = unittest.mock.Mock()
        spec.execution_mode = "sandboxed"
        with self.assertRaisesRegex(ComfyUIProcessError, "COMFYUI_PROCESS_LAUNCH_SPEC_INVALID"):
            await host.launch(spec)

    async def test_terminate_is_idempotent_for_unknown_process(self):
        host = ComfyUILocalProcessHost()
        attestation = unittest.mock.Mock()
        await host.terminate(attestation, timeout_seconds=1)
        self.assertFalse(host.verify_ownership(attestation))

    async def test_readiness_failure_does_not_leave_process_registered(self):
        host = ComfyUILocalProcessHost(startup_timeout_seconds=1)
        process = unittest.mock.Mock()
        process.returncode = None
        with patch.object(host, "_wait_until_ready", new=AsyncMock(side_effect=ComfyUIProcessError("COMFYUI_LOCAL_HOST_READINESS_TIMEOUT"))):
            with patch("agent.inference.comfyui_local_process_host.build_comfyui_process_launch_plan") as build:
                build.return_value.executable = "/usr/bin/python3"
                build.return_value.arguments = ("main.py",)
                build.return_value.working_directory = "/tmp"
                build.return_value.endpoint = "http://127.0.0.1:8188"
                build.return_value.extra_model_paths_config = None
                build.return_value.extra_model_paths_config_path = None
                with patch("agent.inference.comfyui_local_process_host.materialize_extra_model_paths_config"):
                    with patch("agent.inference.comfyui_local_process_host.asyncio.create_subprocess_exec", new=AsyncMock(return_value=process)):
                        with patch.object(host, "_allocate_port", return_value=8188):
                            spec = unittest.mock.Mock()
                            spec.execution_mode = "trusted_local"
                            spec.enable_custom_nodes = False
                            spec.runtime_version = "1.0"
                            spec.runtime_fingerprint = "a" * 64
                            spec.package_set_fingerprint = "b" * 64
                            spec.filesystem_scope_fingerprint = "c" * 64
                            with self.assertRaisesRegex(ComfyUIProcessError, "COMFYUI_LOCAL_HOST_READINESS_TIMEOUT"):
                                await host.launch(spec)
        self.assertEqual(host._processes, {})


if __name__ == "__main__":
    unittest.main()
