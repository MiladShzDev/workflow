from __future__ import annotations

import hashlib
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessAttestation,
    ComfyUIProcessError,
    ComfyUIProcessHostCapabilities,
    ComfyUIProcessLaunchSpec,
    ComfyUIProcessSupervisor,
)


class _FakeHost:
    def __init__(self, *, capabilities=None):
        self._capabilities = capabilities or ComfyUIProcessHostCapabilities(
            helper_verified=True,
            process_sandboxed=True,
            network_egress_denied=True,
            filesystem_scope_enforced=True,
            custom_node_execution_supported=True,
            trusted_local_execution_supported=False,
        )
        self.attestation = None
        self.owned = True
        self.launch_count = 0
        self.terminate_count = 0

    def capabilities(self):
        return self._capabilities

    async def launch(self, spec):
        self.launch_count += 1
        self.owned = True
        self.attestation = ComfyUIProcessAttestation(
            process_id=410,
            process_start_identity="proc-start-410",
            endpoint="http://127.0.0.1:8188",
            runtime_version=spec.runtime_version,
            runtime_fingerprint=spec.runtime_fingerprint,
            package_set_fingerprint=spec.package_set_fingerprint,
            filesystem_scope_fingerprint=spec.filesystem_scope_fingerprint,
            helper_identity="dev.example.comfyui.helper",
            sandbox_profile_id=(
                "comfyui-node-sandbox-v1"
                if spec.execution_mode == "sandboxed"
                else "trusted-local-no-sandbox"
            ),
            network_egress_denied=spec.execution_mode == "sandboxed",
            filesystem_scope_enforced=spec.execution_mode == "sandboxed",
            custom_nodes_enabled=spec.enable_custom_nodes,
            execution_mode=spec.execution_mode,
        )
        return self.attestation

    def verify_ownership(self, attestation):
        return self.owned and attestation == self.attestation

    async def terminate(self, attestation, *, timeout_seconds):
        self.terminate_count += 1
        if (
            self.attestation is not None
            and attestation.process_id == self.attestation.process_id
            and attestation.process_start_identity
            == self.attestation.process_start_identity
        ):
            self.attestation = None


class ComfyUIProcessSupervisorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        comfyui_data_root = root / "comfyui-data"
        for namespace in ("models", "input", "output"):
            (comfyui_data_root / namespace).mkdir(parents=True, exist_ok=True)
        self.spec = ComfyUIProcessLaunchSpec(
            runtime_version="0.46.4",
            runtime_fingerprint=hashlib.sha256(b"runtime").hexdigest(),
            package_set_fingerprint=hashlib.sha256(b"packages").hexdigest(),
            executable=root / "venv" / "bin" / "python",
            runtime_root=root / "runtime",
            package_store_root=root / "packages",
            comfyui_data_root=comfyui_data_root,
            model_roots=(root / "models",),
            package_ids=("comfyui-manager",),
            enable_custom_nodes=True,
        )
        for path in (
            self.spec.executable,
            self.spec.runtime_root,
            self.spec.package_store_root,
            *self.spec.model_roots,
        ):
            path.parent.mkdir(parents=True, exist_ok=True)
            if path == self.spec.executable:
                path.touch()
            else:
                path.mkdir(exist_ok=True)

    def tearDown(self):
        self.temp.cleanup()

    def test_managed_data_root_requires_models_input_and_output_directories(self):
        missing_root = Path(self.temp.name) / "incomplete-comfyui-data"
        missing_root.mkdir()
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_LAUNCH_SPEC_INVALID"
        ):
            replace(self.spec, comfyui_data_root=missing_root)

    def test_filesystem_scope_fingerprint_includes_managed_data_root(self):
        alternate_root = Path(self.temp.name) / "alternate-comfyui-data"
        for namespace in ("models", "input", "output"):
            (alternate_root / namespace).mkdir(parents=True)
        alternate = replace(self.spec, comfyui_data_root=alternate_root)
        self.assertNotEqual(
            self.spec.filesystem_scope_fingerprint,
            alternate.filesystem_scope_fingerprint,
        )

    async def test_starts_only_through_verified_isolation_host(self):
        host = _FakeHost()
        supervisor = ComfyUIProcessSupervisor(host)
        attestation = await supervisor.ensure_started(self.spec)
        self.assertEqual(attestation.endpoint, "http://127.0.0.1:8188")
        self.assertTrue(supervisor.is_owned_process())
        self.assertEqual(host.launch_count, 1)
        await supervisor.close()
        self.assertEqual(host.terminate_count, 1)
        self.assertFalse(supervisor.is_owned_process())

    async def test_reuses_exact_owned_process(self):
        host = _FakeHost()
        supervisor = ComfyUIProcessSupervisor(host)
        first = await supervisor.ensure_started(self.spec)
        second = await supervisor.ensure_started(self.spec)
        self.assertEqual(first, second)
        self.assertEqual(host.launch_count, 1)
        await supervisor.close()

    async def test_restarts_when_process_ownership_is_lost(self):
        host = _FakeHost()
        supervisor = ComfyUIProcessSupervisor(host)
        await supervisor.ensure_started(self.spec)
        host.owned = False
        await supervisor.ensure_started(self.spec)
        self.assertEqual(host.launch_count, 2)
        self.assertEqual(host.terminate_count, 1)
        await supervisor.close()

    async def test_trusted_local_mode_is_explicit_and_does_not_claim_sandboxing(self):
        host = _FakeHost(capabilities=ComfyUIProcessHostCapabilities(
            helper_verified=False,
            process_sandboxed=False,
            network_egress_denied=False,
            filesystem_scope_enforced=False,
            custom_node_execution_supported=True,
            trusted_local_execution_supported=True,
        ))
        spec = ComfyUIProcessLaunchSpec(
            runtime_version=self.spec.runtime_version,
            runtime_fingerprint=self.spec.runtime_fingerprint,
            package_set_fingerprint=self.spec.package_set_fingerprint,
            executable=self.spec.executable,
            runtime_root=self.spec.runtime_root,
            package_store_root=self.spec.package_store_root,
            comfyui_data_root=self.spec.comfyui_data_root,
            model_roots=self.spec.model_roots,
            package_ids=self.spec.package_ids,
            enable_custom_nodes=True,
            execution_mode="trusted_local",
        )
        supervisor = ComfyUIProcessSupervisor(host)
        attestation = await supervisor.ensure_started(spec)
        self.assertEqual(attestation.execution_mode, "trusted_local")
        self.assertFalse(attestation.network_egress_denied)
        self.assertFalse(attestation.filesystem_scope_enforced)
        self.assertEqual(attestation.sandbox_profile_id, "trusted-local-no-sandbox")
        await supervisor.close()

    async def test_trusted_local_mode_requires_explicit_host_capability(self):
        host = _FakeHost()
        spec = ComfyUIProcessLaunchSpec(
            runtime_version=self.spec.runtime_version,
            runtime_fingerprint=self.spec.runtime_fingerprint,
            package_set_fingerprint=self.spec.package_set_fingerprint,
            executable=self.spec.executable,
            runtime_root=self.spec.runtime_root,
            package_store_root=self.spec.package_store_root,
            comfyui_data_root=self.spec.comfyui_data_root,
            model_roots=self.spec.model_roots,
            package_ids=self.spec.package_ids,
            enable_custom_nodes=False,
            execution_mode="trusted_local",
        )
        supervisor = ComfyUIProcessSupervisor(host)
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_EXECUTION_MODE_UNAVAILABLE"
        ):
            await supervisor.ensure_started(spec)
        self.assertEqual(host.launch_count, 0)
        await supervisor.close()

    async def test_rejects_missing_isolation_capability_before_launch(self):
        host = _FakeHost(capabilities=ComfyUIProcessHostCapabilities(
            helper_verified=True,
            process_sandboxed=True,
            network_egress_denied=False,
            filesystem_scope_enforced=True,
            custom_node_execution_supported=True,
        ))
        supervisor = ComfyUIProcessSupervisor(host)
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_ISOLATION_UNAVAILABLE"
        ):
            await supervisor.ensure_started(self.spec)
        self.assertEqual(host.launch_count, 0)
        await supervisor.close()

    async def test_rejects_custom_nodes_when_host_does_not_support_them(self):
        host = _FakeHost(capabilities=ComfyUIProcessHostCapabilities(
            helper_verified=True,
            process_sandboxed=True,
            network_egress_denied=True,
            filesystem_scope_enforced=True,
            custom_node_execution_supported=False,
        ))
        supervisor = ComfyUIProcessSupervisor(host)
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_ISOLATION_UNAVAILABLE"
        ):
            await supervisor.ensure_started(self.spec)
        self.assertEqual(host.launch_count, 0)
        await supervisor.close()

    async def test_rejects_mismatched_runtime_or_package_attestation(self):
        host = _FakeHost()
        original = host.launch

        async def launch_with_drift(spec):
            attestation = await original(spec)
            return ComfyUIProcessAttestation(
                process_id=attestation.process_id,
                process_start_identity=attestation.process_start_identity,
                endpoint=attestation.endpoint,
                runtime_version=attestation.runtime_version,
                runtime_fingerprint=attestation.runtime_fingerprint,
                package_set_fingerprint=hashlib.sha256(b"other").hexdigest(),
                filesystem_scope_fingerprint=attestation.filesystem_scope_fingerprint,
                helper_identity=attestation.helper_identity,
                sandbox_profile_id=attestation.sandbox_profile_id,
                network_egress_denied=True,
                filesystem_scope_enforced=True,
                custom_nodes_enabled=True,
            )

        host.launch = launch_with_drift
        supervisor = ComfyUIProcessSupervisor(host)
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_ATTESTATION_MISMATCH"
        ):
            await supervisor.ensure_started(self.spec)
        self.assertEqual(host.terminate_count, 1)
        await supervisor.close()

    async def test_rejects_non_loopback_endpoint(self):
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_ATTESTATION_INVALID"
        ):
            ComfyUIProcessAttestation(
                process_id=410,
                process_start_identity="proc-start-410",
                endpoint="http://192.0.2.10:8188",
                runtime_version="0.46.4",
                runtime_fingerprint=hashlib.sha256(b"runtime").hexdigest(),
                package_set_fingerprint=hashlib.sha256(b"packages").hexdigest(),
                filesystem_scope_fingerprint=hashlib.sha256(b"paths").hexdigest(),
                helper_identity="dev.example.comfyui.helper",
                sandbox_profile_id="comfyui-node-sandbox-v1",
                network_egress_denied=True,
                filesystem_scope_enforced=True,
                custom_nodes_enabled=True,
            )

    async def test_close_prevents_future_start(self):
        supervisor = ComfyUIProcessSupervisor(_FakeHost())
        await supervisor.close()
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_SUPERVISOR_CLOSED"
        ):
            await supervisor.ensure_started(self.spec)

    async def test_close_remains_closed_if_termination_fails(self):
        host = _FakeHost()
        supervisor = ComfyUIProcessSupervisor(host)
        await supervisor.ensure_started(self.spec)

        async def fail_terminate(attestation, *, timeout_seconds):
            raise OSError("helper unavailable")

        host.terminate = fail_terminate
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_TERMINATION_FAILED"
        ):
            await supervisor.close()
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_SUPERVISOR_CLOSED"
        ):
            await supervisor.ensure_started(self.spec)

    async def test_rejects_endpoint_with_embedded_credentials(self):
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_ATTESTATION_INVALID"
        ):
            ComfyUIProcessAttestation(
                process_id=410,
                process_start_identity="proc-start-410",
                endpoint="http://user:pass@127.0.0.1:8188",
                runtime_version="0.46.4",
                runtime_fingerprint=hashlib.sha256(b"runtime").hexdigest(),
                package_set_fingerprint=hashlib.sha256(b"packages").hexdigest(),
                filesystem_scope_fingerprint=hashlib.sha256(b"paths").hexdigest(),
                helper_identity="dev.example.comfyui.helper",
                sandbox_profile_id="comfyui-node-sandbox-v1",
                network_egress_denied=True,
                filesystem_scope_enforced=True,
                custom_nodes_enabled=True,
            )

    async def test_process_start_identity_is_required(self):
        with self.assertRaisesRegex(
            ComfyUIProcessError, "COMFYUI_PROCESS_ATTESTATION_INVALID"
        ):
            ComfyUIProcessAttestation(
                process_id=410,
                process_start_identity="",
                endpoint="http://127.0.0.1:8188",
                runtime_version="0.46.4",
                runtime_fingerprint=hashlib.sha256(b"runtime").hexdigest(),
                package_set_fingerprint=hashlib.sha256(b"packages").hexdigest(),
                filesystem_scope_fingerprint=hashlib.sha256(b"paths").hexdigest(),
                helper_identity="dev.example.comfyui.helper",
                sandbox_profile_id="comfyui-node-sandbox-v1",
                network_egress_denied=True,
                filesystem_scope_enforced=True,
                custom_nodes_enabled=True,
            )


if __name__ == "__main__":
    unittest.main()
