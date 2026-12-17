from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from agent.inference.comfyui_local_process_host import ComfyUILocalProcessHost
from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessError,
    ComfyUIProcessHostCapabilities,
    ComfyUIProcessLaunchSpec,
)


class ComfyUILocalProcessHostTests(unittest.IsolatedAsyncioTestCase):
    def test_capabilities_advertise_trusted_local_without_sandbox_claims(self):
        capabilities = ComfyUILocalProcessHost().capabilities()
        self.assertIsInstance(capabilities, ComfyUIProcessHostCapabilities)
        self.assertTrue(capabilities.trusted_local_execution_supported)
        self.assertFalse(capabilities.process_sandboxed)
        self.assertFalse(capabilities.network_egress_denied)
        self.assertFalse(capabilities.filesystem_scope_enforced)
        self.assertTrue(capabilities.custom_node_execution_supported)

    def test_fixed_endpoint_is_available_before_process_launch(self):
        host = ComfyUILocalProcessHost(port=8188)
        self.assertEqual(host.endpoint, "http://127.0.0.1:8188")

    def test_fixed_port_rejects_invalid_values(self):
        for port in (True, 1023, 65536, "8188"):
            with (
                self.subTest(port=port),
                self.assertRaisesRegex(
                    ComfyUIProcessError,
                    "COMFYUI_LOCAL_HOST_CONFIGURATION_INVALID",
                ),
            ):
                ComfyUILocalProcessHost(port=port)

    async def test_launch_uses_configured_port_for_comfyui_endpoint(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime = root / "runtime"
            package_store = root / "packages"
            data = root / "data"
            for path in (
                runtime,
                package_store,
                data,
                data / "models",
                data / "input",
                data / "output",
            ):
                path.mkdir(parents=True, exist_ok=True)
            spec = ComfyUIProcessLaunchSpec(
                runtime_version="1.0.0",
                runtime_fingerprint="a" * 64,
                package_set_fingerprint="b" * 64,
                executable=Path(sys.executable).resolve(),
                runtime_root=runtime,
                package_store_root=package_store,
                comfyui_data_root=data,
                model_roots=(data / "models",),
                package_ids=(),
                enable_custom_nodes=True,
                execution_mode="trusted_local",
            )
            host = ComfyUILocalProcessHost(port=8188)
            process = Mock()
            process.pid = 123
            process.returncode = None
            process.wait = AsyncMock(return_value=0)
            plan = SimpleNamespace(
                executable=Path(sys.executable),
                arguments=(),
                working_directory=runtime,
                endpoint="http://127.0.0.1:8188",
            )
            spawn = AsyncMock(return_value=process)
            with (
                patch(
                    "agent.inference.comfyui_local_process_host.build_comfyui_process_launch_plan",
                    return_value=plan,
                ) as build_plan,
                patch(
                    "agent.inference.comfyui_local_process_host.materialize_extra_model_paths_config"
                ),
                patch(
                    "agent.inference.comfyui_local_process_host.asyncio.create_subprocess_exec",
                    new=spawn,
                ),
                patch.object(host, "_wait_until_ready", new=AsyncMock()),
            ):
                attestation = await host.launch(spec)

            build_plan.assert_called_once_with(spec, port=8188)
            spawn.assert_awaited_once()
            if os.name == "posix":
                self.assertIs(spawn.await_args.kwargs.get("start_new_session"), True)
            else:
                self.assertNotIn("start_new_session", spawn.await_args.kwargs)
            self.assertEqual(attestation.endpoint, "http://127.0.0.1:8188")
            self.assertTrue(attestation.custom_nodes_enabled)
            self.assertFalse(attestation.network_egress_denied)
            self.assertFalse(attestation.filesystem_scope_enforced)
            self.assertTrue(host.verify_ownership(attestation))
            with patch(
                "agent.inference.comfyui_local_process_host.terminate_process_group",
                new=AsyncMock(),
            ) as terminate_group:
                await host.terminate(attestation, timeout_seconds=1)
            if os.name == "posix":
                terminate_group.assert_awaited_once()
            self.assertFalse(host.verify_ownership(attestation))

    async def test_launch_rejects_non_launch_spec(self):
        host = ComfyUILocalProcessHost()
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_LAUNCH_SPEC_INVALID"
        ):
            await host.launch(Mock())

    async def test_terminate_is_idempotent_for_unknown_process(self):
        host = ComfyUILocalProcessHost()
        attestation = Mock()
        await host.terminate(attestation, timeout_seconds=1)
        self.assertFalse(host.verify_ownership(attestation))

    async def test_launch_rejects_sandboxed_mode(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime = root / "runtime"
            package_store = root / "packages"
            data = root / "data"
            for path in (
                runtime,
                package_store,
                data,
                data / "models",
                data / "input",
                data / "output",
            ):
                path.mkdir(parents=True, exist_ok=True)
            (runtime / "main.py").write_text("# ComfyUI entrypoint", encoding="utf-8")
            spec = ComfyUIProcessLaunchSpec(
                runtime_version="1.0.0",
                runtime_fingerprint="a" * 64,
                package_set_fingerprint="b" * 64,
                executable=Path(sys.executable).resolve(),
                runtime_root=runtime,
                package_store_root=package_store,
                comfyui_data_root=data,
                model_roots=(data / "models",),
                package_ids=(),
                execution_mode="sandboxed",
            )
            with self.assertRaisesRegex(
                ComfyUIProcessError, "COMFYUI_LOCAL_HOST_MODE_UNSUPPORTED"
            ):
                await ComfyUILocalProcessHost().launch(spec)

    async def test_readiness_failure_reaps_child_and_does_not_register_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runtime = root / "runtime"
            package_store = root / "packages"
            data = root / "data"
            for path in (
                runtime,
                package_store,
                data,
                data / "models",
                data / "input",
                data / "output",
            ):
                path.mkdir(parents=True, exist_ok=True)
            (runtime / "main.py").write_text("# ComfyUI entrypoint", encoding="utf-8")
            spec = ComfyUIProcessLaunchSpec(
                runtime_version="1.0.0",
                runtime_fingerprint="a" * 64,
                package_set_fingerprint="b" * 64,
                executable=Path(sys.executable).resolve(),
                runtime_root=runtime,
                package_store_root=package_store,
                comfyui_data_root=data,
                model_roots=(data / "models",),
                package_ids=(),
                execution_mode="trusted_local",
            )
            host = ComfyUILocalProcessHost(startup_timeout_seconds=1)
            process = Mock()
            process.pid = 123
            process.returncode = None
            process.wait = AsyncMock(return_value=0)
            with (
                patch.object(
                    host,
                    "_wait_until_ready",
                    new=AsyncMock(
                        side_effect=ComfyUIProcessError(
                            "COMFYUI_LOCAL_HOST_READINESS_TIMEOUT"
                        )
                    ),
                ),
                patch(
                    "agent.inference.comfyui_local_process_host.asyncio.create_subprocess_exec",
                    new=AsyncMock(return_value=process),
                ),
                patch.object(
                    host, "_terminate_process", new=AsyncMock()
                ) as terminate_process,
                patch.object(host, "_allocate_port", return_value=8188),
                self.assertRaisesRegex(
                    ComfyUIProcessError,
                    "COMFYUI_LOCAL_HOST_READINESS_TIMEOUT",
                ),
            ):
                await host.launch(spec)
            terminate_process.assert_awaited_once_with(process, timeout_seconds=5.0)
            self.assertEqual(host._processes, {})


if __name__ == "__main__":
    unittest.main()
