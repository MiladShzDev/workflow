from __future__ import annotations

import hashlib
import json
import os
import plistlib
import shlex
import sys
import tempfile
import unittest
from pathlib import Path

from agent.inference.diffusers_offline_xpc_stage import (
    DiffusersOfflineXPCStageClient,
    OfflineRuntimeXPCStageError,
)


class DiffusersOfflineXPCStageClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="offline-xpc-stage-")
        self.root = Path(self.temporary.name)
        self.app_bundle = self.root / "MyAgent.app"
        self.helper = self.app_bundle / "Contents" / "MacOS" / "OfflineRuntimeClient"
        self.helper.parent.mkdir(parents=True)
        (self.app_bundle / "Contents" / "Info.plist").write_bytes(
            plistlib.dumps({"CFBundleExecutable": "desktop"})
        )
        self.runner = self.app_bundle / "Contents" / "MacOS" / "desktop"
        self.app_group = self.root / "app-group"
        self.app_group.mkdir(mode=0o700)
        os.chmod(self.app_group, 0o700)
        self.wheelhouse = self.root / "wheelhouse"
        self.wheelhouse.mkdir(mode=0o700)
        self.wheel = self.wheelhouse / "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl"
        self.wheel.write_bytes(b"offline wheel payload")
        os.chmod(self.wheel, 0o600)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _write_helper(self, script: str) -> None:
        self.helper.write_text("#!/bin/sh\n" + script, encoding="utf-8")
        os.chmod(self.helper, 0o755)
        helper = shlex.quote(str(self.helper))
        self.runner.write_text(
            "#!/bin/sh\n"
            'if [ "$1" = "--offline-runtime-capabilities" ]; then\n'
            f"  exec {helper} --capabilities\n"
            "fi\n"
            'if [ "$1" = "--offline-runtime-helper" ]; then shift; fi\n'
            f"exec {helper} \"$@\"\n",
            encoding="utf-8",
        )
        os.chmod(self.runner, 0o755)

    def _client(self) -> DiffusersOfflineXPCStageClient:
        return DiffusersOfflineXPCStageClient(
            helper_path=self.helper,
            app_group_path=self.app_group,
            expected_team_identifier="ABCDE12345",
            app_bundle_path=self.app_bundle,
        )

    def _write_capability_helper(self, payload: dict[str, object]) -> None:
        serialized = json.dumps(payload, separators=(",", ":"))
        self._write_helper(
            f'if [ "$1" = "--capabilities" ]; then '
            f"printf '%s\n' '{serialized}'; exit 0; fi\n"
            "exit 64\n"
        )

    @staticmethod
    def _debug_capability_payload() -> dict[str, object]:
        return {
            "schema_version": 1,
            "staging_available": True,
            "worker_ready": True,
            "execution_enabled": True,
            "status": "worker_verified_debug_execution_enabled",
            "diagnostics": {
                "failure_code": "none",
                "process_launch_succeeded": True,
                "process_timed_out": False,
                "process_exit_status": 0,
                "worker_response_received": True,
                "worker_response_valid": True,
                "entitlement_probe_available": True,
                "sandbox_enabled": True,
                "sandbox_inherited": True,
                "network_client_enabled": False,
                "managed_python_bundle_valid": True,
                "managed_python_probe_status": "ready",
            },
        }

    def test_capability_probe_accepts_only_flutter_vm_service_preamble(self) -> None:
        payload = self._debug_capability_payload()
        serialized = json.dumps(payload, separators=(",", ":"))
        self._write_helper(
            'if [ "$1" = "--capabilities" ]; then '
            'printf "%s\n" "flutter: The Dart VM service is listening on http://127.0.0.1:59761/abc123=/"; '
            f"printf '%s\n' '{serialized}'; exit 0; fi\n"
            "exit 64\n"
        )
        self.assertEqual(self._client().execution_diagnostic_code(), "none")
        self.assertTrue(self._client().execution_available())

        self._write_helper(
            'if [ "$1" = "--capabilities" ]; then '
            'printf "%s\n" "unexpected stdout noise"; '
            f"printf '%s\n' '{serialized}'; exit 0; fi\n"
            "exit 64\n"
        )
        self.assertEqual(
            self._client().execution_diagnostic_code(),
            "worker_capability_response_invalid",
        )

    def test_execution_available_requires_debug_gate_and_full_worker_confinement(self) -> None:
        payload = self._debug_capability_payload()
        self._write_capability_helper(payload)
        self.assertEqual(self._client().execution_diagnostic_code(), "none")
        self.assertTrue(self._client().execution_available())

        payload["execution_enabled"] = False
        payload["status"] = "worker_verified_execution_disabled"
        self._write_capability_helper(payload)
        self.assertEqual(
            self._client().execution_diagnostic_code(),
            "worker_execution_disabled",
        )
        self.assertFalse(self._client().execution_available())

    def test_execution_available_rejects_network_entitlement_and_incomplete_probe(self) -> None:
        payload = self._debug_capability_payload()
        payload["diagnostics"]["network_client_enabled"] = True
        self._write_capability_helper(payload)
        self.assertEqual(
            self._client().execution_diagnostic_code(),
            "worker_network_entitlement_enabled",
        )
        self.assertFalse(self._client().execution_available())

        payload = self._debug_capability_payload()
        payload["diagnostics"]["managed_python_probe_status"] = "not_run"
        self._write_capability_helper(payload)
        self.assertEqual(
            self._client().execution_diagnostic_code(),
            "managed_python_not_ready",
        )
        self.assertFalse(self._client().execution_available())

    def test_capability_probe_preserves_only_allowlisted_xpc_transport_reason(self) -> None:
        self._write_helper(
            'if [ "$1" = "--capabilities" ]; then '
            'echo xpc_capability_probe_connection_timed_out >&2; exit 68; fi\n'
            "exit 64\n"
        )
        self.assertEqual(
            self._client().execution_diagnostic_code(),
            "xpc_capability_probe_connection_timed_out",
        )

        self._write_helper(
            'if [ "$1" = "--capabilities" ]; then '
            'echo xpc_capability_probe_failed:connection_timed_out >&2; exit 68; fi\n'
            "exit 64\n"
        )
        self.assertEqual(
            self._client().execution_diagnostic_code(),
            "xpc_capability_probe_connection_timed_out",
        )

        self._write_helper(
            'if [ "$1" = "--capabilities" ]; then '
            'echo "/private/user/path" >&2; exit 68; fi\n'
            "exit 64\n"
        )
        self.assertEqual(
            self._client().execution_diagnostic_code(),
            "worker_capability_helper_failed",
        )

    def test_transfer_streams_wheels_without_opening_app_group(self) -> None:
        self._write_helper("exit 0\n")
        helper_script = f"""#!{sys.executable}
import hashlib, json, struct, sys
prefix = sys.stdin.buffer.read(4)
if len(prefix) != 4:
    sys.exit(65)
header_size = struct.unpack(">I", prefix)[0]
request = json.loads(sys.stdin.buffer.read(header_size))
for wheel in request["wheels"]:
    payload = sys.stdin.buffer.read(wheel["size_bytes"])
    if len(payload) != wheel["size_bytes"] or hashlib.sha256(payload).hexdigest() != wheel["sha256"]:
        sys.exit(66)
if sys.stdin.buffer.read(1):
    sys.exit(67)
print(json.dumps({{"schema_version": 1, "stage_id": sys.argv[2], "status": "verified"}}))
"""
        self.helper.write_text(helper_script, encoding="utf-8")
        os.chmod(self.helper, 0o755)
        client = self._client()
        from unittest.mock import patch
        with patch.object(client, "_open_app_group_root", side_effect=AssertionError("App Group must not be opened")):
            result = client.transfer_wheelhouse(
                [self.wheel], bundle_fingerprint="c" * 64,
                request_id="a" * 32, stage_id="b" * 32,
            )
        self.assertEqual(result.stage_id, "b" * 32)
        self.assertEqual(result.wheels[0]["filename"], self.wheel.name)
        self.assertEqual(result.wheels[0]["size_bytes"], len(b"offline wheel payload"))
        self.assertEqual(result.wheels[0]["sha256"], hashlib.sha256(b"offline wheel payload").hexdigest())
        self.assertEqual(json.loads(result.request_data)["stage_id"], "b" * 32)
        self.assertEqual(json.loads(result.request_data)["runtime_id"], "diffusers")
        self.assertEqual(json.loads(result.request_data)["python_version"], "3.14")
        comfyui_result = client.transfer_wheelhouse(
            [self.wheel],
            bundle_fingerprint="c" * 64,
            runtime_id="comfyui",
            python_version="3.13",
            request_id="d" * 32,
            stage_id="e" * 32,
        )
        comfyui_request = json.loads(comfyui_result.request_data)
        self.assertEqual(comfyui_request["runtime_id"], "comfyui")
        self.assertEqual(comfyui_request["python_version"], "3.13")
        self.assertFalse((self.app_group / "offline-runtime-transfer").exists())

    def test_helper_stderr_diagnostic_is_reduced_to_allowlisted_code(self) -> None:
        classify = DiffusersOfflineXPCStageClient._safe_helper_stderr_diagnostic_code
        self.assertEqual(
            classify(b"offline_runtime_runner_container_unavailable\n"),
            "offline_runtime_xpc_container_unavailable",
        )
        self.assertEqual(
            classify(b"xpc_stage_transfer_failed\n"),
            "offline_runtime_xpc_worker_stage_transfer_failed",
        )
        self.assertEqual(
            classify(b"xpc_execute_connection_interrupted\n"),
            "offline_runtime_xpc_worker_execute_connection_interrupted",
        )
        self.assertIsNone(classify(b"/Users/milad/private/path\n"))
        self.assertIsNone(classify(b"offline_runtime_runner_bad code\\n"))

    def test_helper_failure_attempts_xpc_stage_discard_without_app_group(self) -> None:
        self._write_helper(
            'if [ "$1" = "--transfer-wheelhouse" ]; then exit 67; fi\n'
            'if [ "$1" = "--discard-stage" ]; then '
            'printf \'{"schema_version":1,"stage_id":"%s","status":"discarded"}\n\' "$2"; exit 0; fi\n'
            'exit 64\n'
        )
        client = self._client()
        from unittest.mock import patch
        with (
            patch.object(client, "_open_app_group_root", side_effect=AssertionError("App Group must not be opened")),
            self.assertRaises(OfflineRuntimeXPCStageError),
        ):
            client.transfer_wheelhouse(
                [self.wheel], bundle_fingerprint="c" * 64,
                request_id="a" * 32, stage_id="b" * 32,
            )

    def test_rejects_symlinked_wheel_source(self) -> None:
        self._write_helper("exit 0\n")
        link = self.wheelhouse / "linked.whl"
        link.symlink_to(self.wheel)
        with self.assertRaises(OfflineRuntimeXPCStageError):
            self._client().transfer_wheelhouse([link], bundle_fingerprint="c" * 64)

    def test_rejects_symlinked_helper_but_does_not_open_app_group_root(self) -> None:
        self._write_helper("exit 0\n")
        real_helper = self.root / "real-helper"
        real_helper.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        os.chmod(real_helper, 0o755)
        self.helper.unlink()
        self.helper.symlink_to(real_helper)
        with self.assertRaises(OfflineRuntimeXPCStageError):
            self._client().transfer_wheelhouse([self.wheel], bundle_fingerprint="c" * 64)

        self.helper.unlink()
        self._write_helper(
            'if [ "$1" = "--transfer-wheelhouse" ]; then '
            'printf \'{"schema_version":1,"stage_id":"%s","status":"verified"}\n\' "$2"; exit 0; fi\n'
        )
        group_link = self.root / "group-link"
        group_link.symlink_to(self.app_group, target_is_directory=True)
        client = DiffusersOfflineXPCStageClient(
            helper_path=self.helper, app_group_path=group_link,
            expected_team_identifier="ABCDE12345", app_bundle_path=self.app_bundle,
        )
        result = client.transfer_wheelhouse([self.wheel], bundle_fingerprint="c" * 64)
        self.assertEqual(result.stage_id, json.loads(result.request_data)["stage_id"])

    def test_rejects_invalid_team_identifier(self) -> None:
        self._write_helper("exit 0\n")
        client = DiffusersOfflineXPCStageClient(
            helper_path=self.helper, app_group_path=self.app_group,
            expected_team_identifier="not-a-team", app_bundle_path=self.app_bundle,
        )
        with self.assertRaises(OfflineRuntimeXPCStageError):
            client.transfer_wheelhouse([self.wheel], bundle_fingerprint="c" * 64)

    def test_rejects_invalid_bundle_fingerprint_and_duplicate_wheels(self) -> None:
        self._write_helper("exit 0\n")
        client = self._client()
        with self.assertRaises(OfflineRuntimeXPCStageError):
            client.transfer_wheelhouse([self.wheel], bundle_fingerprint="invalid")
        with self.assertRaisesRegex(
            OfflineRuntimeXPCStageError,
            "runtime_interpreter_mismatch",
        ):
            client.transfer_wheelhouse(
                [self.wheel],
                bundle_fingerprint="c" * 64,
                runtime_id="comfyui",
                python_version="3.14",
            )
        with self.assertRaises(OfflineRuntimeXPCStageError):
            client.transfer_wheelhouse([self.wheel, self.wheel], bundle_fingerprint="c" * 64)

    def test_execute_install_sequence_uses_fixed_create_install_validate_order(self) -> None:
        from unittest.mock import patch

        from agent.inference.diffusers_offline_xpc_stage import (
            OfflineRuntimeXPCOutputResult,
            OfflineRuntimeXPCStageResult,
        )

        request = {
            "schema_version": 1,
            "request_id": "a" * 32,
            "command": "install_wheels",
            "stage_id": "b" * 32,
            "bundle_fingerprint": "c" * 64,
            "runtime_id": "diffusers",
            "python_version": "3.14",
            "timeout_seconds": 900,
            "wheels": [{
                "filename": self.wheel.name,
                "size_bytes": len(b"offline wheel payload"),
                "sha256": hashlib.sha256(b"offline wheel payload").hexdigest(),
            }],
        }
        request_data = json.dumps(
            request, sort_keys=True, separators=(",", ":")
        ).encode("ascii")
        stage = OfflineRuntimeXPCStageResult(
            request_id=request["request_id"],
            stage_id=request["stage_id"],
            bundle_fingerprint=request["bundle_fingerprint"],
            wheels=tuple(request["wheels"]),
            request_data=request_data,
        )
        output = OfflineRuntimeXPCOutputResult(
            request_id=request["request_id"],
            stage_id=request["stage_id"],
            bundle_fingerprint=request["bundle_fingerprint"],
            manifest_sha256="d" * 64,
            entry_count=1,
            total_bytes=1,
            manifest_entries=(("bin/python", "file", 0o700, 1, "e" * 64),),
            runtime_path=self.app_group / "offline-runtime-output" / request["stage_id"] / "venv",
        )
        commands: list[dict[str, object]] = []

        def execute(data: bytes, **kwargs):
            commands.append(json.loads(data.decode("ascii")))
            return {"status": "succeeded"}

        client = self._client()
        with (
            patch.object(client, "transfer_wheelhouse", return_value=stage),
            patch.object(client, "execute_command", side_effect=execute),
            patch.object(client, "collect_runtime_output", return_value=output) as collect,
        ):
            result = client.execute_install_sequence(
                [self.wheel],
                bundle_fingerprint=request["bundle_fingerprint"],
                expected_wheels=tuple(request["wheels"]),
            )

        self.assertEqual(
            [item["command"] for item in commands],
            ["create_environment", "install_wheels", "validate_environment"],
        )
        self.assertEqual(commands[0]["wheels"], [])
        self.assertEqual(commands[1]["wheels"], request["wheels"])
        self.assertEqual(commands[2]["wheels"], [])
        self.assertTrue(all(item["request_id"] == request["request_id"] for item in commands))
        self.assertTrue(all(item["stage_id"] == request["stage_id"] for item in commands))
        self.assertEqual(result.stage, stage)
        self.assertEqual(result.runtime_output, output)
        self.assertEqual(
            json.loads(collect.call_args.args[0].decode("ascii"))["command"],
            "validate_environment",
        )

    def test_sequence_rejects_transferred_wheel_drift_before_worker(self) -> None:
        from unittest.mock import patch

        from agent.inference.diffusers_offline_xpc_stage import (
            OfflineRuntimeXPCStageResult,
        )

        request = {
            "schema_version": 1,
            "request_id": "a" * 32,
            "command": "install_wheels",
            "stage_id": "b" * 32,
            "bundle_fingerprint": "c" * 64,
            "runtime_id": "diffusers",
            "python_version": "3.14",
            "timeout_seconds": 900,
            "wheels": [{
                "filename": self.wheel.name,
                "size_bytes": len(b"offline wheel payload"),
                "sha256": hashlib.sha256(b"offline wheel payload").hexdigest(),
            }],
        }
        request_data = json.dumps(
            request, sort_keys=True, separators=(",", ":")
        ).encode("ascii")
        stage = OfflineRuntimeXPCStageResult(
            request_id=request["request_id"],
            stage_id=request["stage_id"],
            bundle_fingerprint=request["bundle_fingerprint"],
            wheels=tuple(request["wheels"]),
            request_data=request_data,
        )
        client = self._client()
        with (
            patch.object(client, "transfer_wheelhouse", return_value=stage),
            patch.object(client, "discard_stage") as discard,
            patch.object(client, "execute_command") as execute,
            self.assertRaisesRegex(
                OfflineRuntimeXPCStageError,
                "offline_runtime_xpc_wheel_inventory_mismatch",
            ),
        ):
            client.execute_install_sequence(
                [self.wheel],
                bundle_fingerprint=request["bundle_fingerprint"],
                expected_wheels=({
                    "filename": self.wheel.name,
                    "size_bytes": len(b"offline wheel payload"),
                    "sha256": "0" * 64,
                },),
            )
        discard.assert_called_once_with(stage.request_data, stage.stage_id)
        execute.assert_not_called()

    def _output_request(self) -> tuple[bytes, str, str, str]:
        request_id = "a" * 32
        stage_id = "b" * 32
        fingerprint = "c" * 64
        request = {
            "schema_version": 1,
            "request_id": request_id,
            "command": "validate_environment",
            "stage_id": stage_id,
            "bundle_fingerprint": fingerprint,
            "runtime_id": "diffusers",
            "python_version": "3.14",
            "timeout_seconds": 60,
            "wheels": [],
        }
        return (
            json.dumps(request, sort_keys=True, separators=(",", ":")).encode("ascii"),
            request_id,
            stage_id,
            fingerprint,
        )

    def _write_runtime_output_helper(self, *, entries, payloads=None, exit_code: int = 0) -> None:
        _, request_id, stage_id, fingerprint = self._output_request()
        manifest = {
            "schema_version": 2, "request_id": request_id, "stage_id": stage_id,
            "bundle_fingerprint": fingerprint, "entries": entries,
            "total_bytes": sum(int(e["size_bytes"]) for e in entries if e["type"] == "file"),
        }
        manifest_data = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        prefix = len(manifest_data).to_bytes(4, "big")
        printf_prefix = "".join(f"\\{byte:03o}" for byte in prefix)
        script = (
            'if [ "$1" = "--collect-runtime-output" ]; then\n'
            f"printf '{printf_prefix}';\n"
            f"printf '%s' '{manifest_data.decode('ascii')}';\n"
        )
        payloads = payloads or {"bin/python": b"python"}
        for entry in entries:
            if entry["type"] == "file":
                data = payloads.get(entry["path"], b"")
                script += f"printf '%s' '{data.decode('ascii')}';\n"
        script += f"exit {exit_code}; fi\nexit 64\n"
        self._write_helper(script)

    def test_collect_runtime_output_streams_manifest_and_files_to_backend_temp(self) -> None:
        _, request_id, stage_id, fingerprint = self._output_request()
        entries = [
            {"path": "bin", "type": "directory", "mode": 0o700, "size_bytes": 0, "sha256": ""},
            {"path": "bin/python", "type": "file", "mode": 0o755, "size_bytes": 6,
             "sha256": hashlib.sha256(b"python").hexdigest()},
        ]
        self._write_runtime_output_helper(entries=entries)
        client = self._client()
        request_data, _, _, _ = self._output_request()
        from unittest.mock import patch
        with patch.object(client, "_open_app_group_root", side_effect=AssertionError("App Group must not be opened")):
            result = client.collect_runtime_output(
                request_data, request_id=request_id, stage_id=stage_id,
                bundle_fingerprint=fingerprint, timeout_seconds=60,
            )
        self.assertEqual(result.entry_count, 2)
        self.assertEqual(result.total_bytes, 6)
        self.assertEqual(result.runtime_path, Path(tempfile.gettempdir()) / f"myagent-offline-runtime-output-{request_id}" / "offline-runtime-output" / stage_id / "venv")
        self.assertEqual((result.runtime_path / "bin/python").read_bytes(), b"python")
        self.assertEqual((result.runtime_path / "bin/python").stat().st_mode & 0o777, 0o755)
        client.discard_runtime_output(request_data, stage_id)
        self.assertFalse(result.runtime_path.parent.exists())

    def test_collect_runtime_output_rejects_traversal_and_cleans_owned_temp(self) -> None:
        request_data, request_id, stage_id, fingerprint = self._output_request()
        self._write_runtime_output_helper(entries=[
            {"path": "../escape", "type": "file", "mode": 0o700, "size_bytes": 6,
             "sha256": hashlib.sha256(b"python").hexdigest()},
        ])
        with self.assertRaises(OfflineRuntimeXPCStageError):
            self._client().collect_runtime_output(
                request_data, request_id=request_id, stage_id=stage_id,
                bundle_fingerprint=fingerprint, timeout_seconds=60,
            )
        self.assertFalse((Path(tempfile.gettempdir()) / f"myagent-offline-runtime-output-{request_id}").exists())

    def test_collect_runtime_output_rejects_truncated_file_and_cleans_temp(self) -> None:
        request_data, request_id, stage_id, fingerprint = self._output_request()
        self._write_runtime_output_helper(entries=[
            {"path": "bin", "type": "directory", "mode": 0o700, "size_bytes": 0, "sha256": ""},
            {"path": "bin/python", "type": "file", "mode": 0o700, "size_bytes": 6,
             "sha256": hashlib.sha256(b"python").hexdigest()},
        ], payloads={"bin/python": b"py"})
        with self.assertRaises(OfflineRuntimeXPCStageError):
            self._client().collect_runtime_output(
                request_data, request_id=request_id, stage_id=stage_id,
                bundle_fingerprint=fingerprint, timeout_seconds=60,
            )
        self.assertFalse((Path(tempfile.gettempdir()) / f"myagent-offline-runtime-output-{request_id}").exists())

    def test_collect_runtime_output_cleans_partial_helper_failure(self) -> None:
        request_data, request_id, stage_id, fingerprint = self._output_request()
        self._write_runtime_output_helper(entries=[], payloads={}, exit_code=67)
        with self.assertRaises(OfflineRuntimeXPCStageError):
            self._client().collect_runtime_output(
                request_data, request_id=request_id, stage_id=stage_id,
                bundle_fingerprint=fingerprint, timeout_seconds=60,
            )
        self.assertFalse((Path(tempfile.gettempdir()) / f"myagent-offline-runtime-output-{request_id}").exists())

    def test_transfer_timeout_uses_per_request_deadline(self) -> None:
        self._write_helper(
            'if [ "$1" = "--transfer-wheelhouse" ]; then sleep 5; exit 0; fi\n'
            'if [ "$1" = "--discard-stage" ]; then '
            'printf \'{\"schema_version\":1,\"stage_id\":\"%s\",\"status\":\"discarded\"}\n\' "$2"; '
            'exit 0; fi\n'
            'exit 64\n'
        )

        with self.assertRaisesRegex(
            OfflineRuntimeXPCStageError,
            "offline_runtime_xpc_helper_timeout",
        ):
            self._client().transfer_wheelhouse(
                [self.wheel],
                bundle_fingerprint="c" * 64,
                request_id="a" * 32,
                stage_id="b" * 32,
                timeout_seconds=1,
            )

        self.assertFalse(
            (self.app_group / "offline-runtime-transfer" / ("b" * 32)).exists()
        )

    def test_cancellation_terminates_helper_and_cleans_both_stages(self) -> None:
        self._write_helper(
            'if [ "$1" = "--transfer-wheelhouse" ]; then sleep 10; exit 0; fi\n'
            'if [ "$1" = "--discard-stage" ]; then '
            'printf \'{\"schema_version\":1,\"stage_id\":\"%s\",\"status\":\"discarded\"}\n\' "$2"; '
            'exit 0; fi\n'
            'exit 64\n'
        )
        cancellation_checks = 0

        def cancelled() -> bool:
            nonlocal cancellation_checks
            cancellation_checks += 1
            return cancellation_checks >= 5

        with self.assertRaisesRegex(
            OfflineRuntimeXPCStageError,
            "offline_runtime_xpc_helper_cancelled",
        ):
            self._client().transfer_wheelhouse(
                [self.wheel],
                bundle_fingerprint="c" * 64,
                request_id="a" * 32,
                stage_id="b" * 32,
                cancelled=cancelled,
            )

        self.assertGreaterEqual(cancellation_checks, 5)
        self.assertFalse(
            (self.app_group / "offline-runtime-transfer" / ("b" * 32)).exists()
        )


    def test_collect_runtime_output_rejects_truncated_frame_prefix_and_cleans_temp(self) -> None:
        request_data, request_id, stage_id, fingerprint = self._output_request()
        self._write_helper(
            """if [ "$1" = "--collect-runtime-output" ]; then
printf '\\001\\002'
exit 0
fi
exit 64
"""
        )
        with self.assertRaisesRegex(
            OfflineRuntimeXPCStageError,
            "offline_runtime_xpc_output_frame_truncated",
        ):
            self._client().collect_runtime_output(
                request_data, request_id=request_id, stage_id=stage_id,
                bundle_fingerprint=fingerprint, timeout_seconds=60,
            )
        self.assertFalse(
            (Path(tempfile.gettempdir()) / f"myagent-offline-runtime-output-{request_id}").exists()
        )

    def test_collect_runtime_output_rejects_file_digest_mismatch_and_cleans_temp(self) -> None:
        request_data, request_id, stage_id, fingerprint = self._output_request()
        self._write_runtime_output_helper(entries=[
            {"path": "bin", "type": "directory", "mode": 0o700, "size_bytes": 0, "sha256": ""},
            {"path": "bin/python", "type": "file", "mode": 0o700, "size_bytes": 6,
             "sha256": hashlib.sha256(b"python").hexdigest()},
        ], payloads={"bin/python": b"pyth0n"})
        with self.assertRaises(OfflineRuntimeXPCStageError):
            self._client().collect_runtime_output(
                request_data, request_id=request_id, stage_id=stage_id,
                bundle_fingerprint=fingerprint, timeout_seconds=60,
            )
        self.assertFalse(
            (Path(tempfile.gettempdir()) / f"myagent-offline-runtime-output-{request_id}").exists()
        )

    def test_collect_runtime_output_rejects_trailing_bytes_and_cleans_temp(self) -> None:
        request_data, request_id, stage_id, fingerprint = self._output_request()
        manifest = {
            "schema_version": 2, "request_id": request_id, "stage_id": stage_id,
            "bundle_fingerprint": fingerprint, "entries": [
                {"path": "bin", "type": "directory", "mode": 0o700, "size_bytes": 0, "sha256": ""},
            ], "total_bytes": 0,
        }
        manifest_data = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("ascii")
        prefix = len(manifest_data).to_bytes(4, "big")
        printf_prefix = "".join(f"\\{byte:03o}" for byte in prefix)
        script = f"""if [ "$1" = "--collect-runtime-output" ]; then
printf '{printf_prefix}'
printf '%s' '{manifest_data.decode("ascii")}'
printf 'EXTRA'
exit 0
fi
exit 64
"""
        self._write_helper(script)
        with self.assertRaisesRegex(
            OfflineRuntimeXPCStageError,
            "offline_runtime_xpc_output_trailing_bytes",
        ):
            self._client().collect_runtime_output(
                request_data, request_id=request_id, stage_id=stage_id,
                bundle_fingerprint=fingerprint, timeout_seconds=60,
            )
        self.assertFalse(
            (Path(tempfile.gettempdir()) / f"myagent-offline-runtime-output-{request_id}").exists()
        )


    def test_execute_command_reports_worker_failure_and_install_stage(self) -> None:
        from subprocess import CompletedProcess
        from unittest.mock import patch

        request = {
            "schema_version": 1,
            "request_id": "a" * 32,
            "command": "install_wheels",
            "stage_id": "b" * 32,
            "bundle_fingerprint": "c" * 64,
            "runtime_id": "diffusers",
            "python_version": "3.14",
            "timeout_seconds": 60,
            "wheels": [{
                "filename": self.wheel.name,
                "size_bytes": len(b"offline wheel payload"),
                "sha256": hashlib.sha256(b"offline wheel payload").hexdigest(),
            }],
        }
        request_data = json.dumps(
            request, sort_keys=True, separators=(",", ":")
        ).encode("ascii")
        response = {
            "schema_version": 1,
            "request_id": request["request_id"],
            "worker": "managed-offline-runtime-worker",
            "command": "install_wheels",
            "status": "failed",
            "error_code": "worker_command_failed",
            "elapsed_ms": 1234,
        }
        completed = CompletedProcess(
            args=["offline-runtime-helper"],
            returncode=0,
            stdout=json.dumps(response).encode("utf-8"),
            stderr=b"",
        )
        client = self._client()
        with (
            patch.object(client, "_validate_helper"),
            patch.object(client, "_invoke_helper", return_value=completed),
            self.assertRaisesRegex(
                OfflineRuntimeXPCStageError,
                "offline_runtime_xpc_worker_install_wheels_worker_command_failed",
            ),
        ):
            client.execute_command(
                request_data,
                stage_id=request["stage_id"],
                timeout_seconds=60,
            )

    def test_execute_command_reports_worker_timeout_code(self) -> None:
        from subprocess import CompletedProcess
        from unittest.mock import patch

        request = {
            "schema_version": 1,
            "request_id": "a" * 32,
            "command": "create_environment",
            "stage_id": "b" * 32,
            "bundle_fingerprint": "c" * 64,
            "runtime_id": "diffusers",
            "python_version": "3.14",
            "timeout_seconds": 60,
            "wheels": [],
        }
        request_data = json.dumps(
            request, sort_keys=True, separators=(",", ":")
        ).encode("ascii")
        response = {
            "schema_version": 1,
            "request_id": request["request_id"],
            "worker": "managed-offline-runtime-worker",
            "command": "create_environment",
            "status": "failed",
            "error_code": "worker_command_timed_out",
            "elapsed_ms": 60000,
        }
        completed = CompletedProcess(
            args=["offline-runtime-helper"],
            returncode=0,
            stdout=json.dumps(response).encode("utf-8"),
            stderr=b"",
        )
        client = self._client()
        with (
            patch.object(client, "_validate_helper"),
            patch.object(client, "_invoke_helper", return_value=completed),
            self.assertRaisesRegex(
                OfflineRuntimeXPCStageError,
                "offline_runtime_xpc_worker_create_environment_worker_command_timed_out",
            ),
        ):
            client.execute_command(
                request_data,
                stage_id=request["stage_id"],
                timeout_seconds=60,
            )


    def test_execute_command_preserves_safe_xpc_transport_diagnostic(self) -> None:
        from subprocess import CompletedProcess
        from unittest.mock import patch

        request = {
            "schema_version": 1,
            "request_id": "a" * 32,
            "command": "install_wheels",
            "stage_id": "b" * 32,
            "bundle_fingerprint": "c" * 64,
            "runtime_id": "diffusers",
            "python_version": "3.14",
            "timeout_seconds": 60,
            "wheels": [{
                "filename": self.wheel.name,
                "size_bytes": len(b"offline wheel payload"),
                "sha256": hashlib.sha256(b"offline wheel payload").hexdigest(),
            }],
        }
        request_data = json.dumps(
            request, sort_keys=True, separators=(",", ":")
        ).encode("ascii")
        completed = CompletedProcess(
            args=["offline-runtime-helper"],
            returncode=67,
            stdout=b"",
            stderr=b"xpc_stage_transfer_failed\n",
        )
        client = self._client()
        with (
            patch.object(client, "_validate_helper"),
            patch.object(client, "_invoke_helper", return_value=completed),
            self.assertRaisesRegex(
                OfflineRuntimeXPCStageError,
                "offline_runtime_xpc_worker_stage_transfer_failed",
            ),
        ):
            client.execute_command(
                request_data,
                stage_id=request["stage_id"],
                timeout_seconds=60,
            )

    def test_execute_command_does_not_expose_untrusted_helper_stderr(self) -> None:
        from subprocess import CompletedProcess
        from unittest.mock import patch

        request = {
            "schema_version": 1,
            "request_id": "a" * 32,
            "command": "create_environment",
            "stage_id": "b" * 32,
            "bundle_fingerprint": "c" * 64,
            "runtime_id": "diffusers",
            "python_version": "3.14",
            "timeout_seconds": 60,
            "wheels": [],
        }
        request_data = json.dumps(
            request, sort_keys=True, separators=(",", ":")
        ).encode("ascii")
        completed = CompletedProcess(
            args=["offline-runtime-helper"],
            returncode=67,
            stdout=b"",
            stderr=b"/Users/private/secret/path\\n",
        )
        client = self._client()
        with (
            patch.object(client, "_validate_helper"),
            patch.object(client, "_invoke_helper", return_value=completed),
            self.assertRaisesRegex(
                OfflineRuntimeXPCStageError,
                "offline_runtime_xpc_worker_command_transport_failed",
            ) as raised,
        ):
            client.execute_command(
                request_data,
                stage_id=request["stage_id"],
                timeout_seconds=60,
            )
        self.assertNotIn("/Users/private/secret/path", str(raised.exception))

if __name__ == "__main__":
    unittest.main()
