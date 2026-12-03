from __future__ import annotations

import hashlib
import json
import os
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

    def _client(self) -> DiffusersOfflineXPCStageClient:
        return DiffusersOfflineXPCStageClient(
            helper_path=self.helper,
            app_group_path=self.app_group,
            expected_team_identifier="ABCDE12345",
            app_bundle_path=self.app_bundle,
        )

    def test_transfer_copies_exact_wheel_and_validates_helper_response(self) -> None:
        self._write_helper(
            'if [ "$1" = "--transfer-wheelhouse" ]; then '
            'printf \'{"schema_version":1,"stage_id":"%s","status":"verified"}\\n\' "$2"; exit 0; fi\n'
        )
        result = self._client().transfer_wheelhouse(
            [self.wheel],
            bundle_fingerprint="c" * 64,
            request_id="a" * 32,
            stage_id="b" * 32,
        )
        self.assertEqual(result.stage_id, "b" * 32)
        self.assertEqual(result.wheels[0]["filename"], self.wheel.name)
        self.assertEqual(result.wheels[0]["size_bytes"], len(b"offline wheel payload"))
        self.assertEqual(
            result.wheels[0]["sha256"],
            hashlib.sha256(b"offline wheel payload").hexdigest(),
        )
        self.assertEqual(json.loads(result.request_data)["stage_id"], "b" * 32)
        self.assertFalse((self.app_group / "offline-runtime-transfer" / ("b" * 32)).exists())

    def test_helper_failure_attempts_stage_discard_and_cleans_source(self) -> None:
        self._write_helper(
            'if [ "$1" = "--transfer-wheelhouse" ]; then exit 67; fi\n'
            'if [ "$1" = "--discard-stage" ]; then '
            'printf \'{"schema_version":1,"stage_id":"%s","status":"discarded"}\\n\' "$2"; '
            'exit 0; fi\n'
            'exit 64\n'
        )
        with self.assertRaises(OfflineRuntimeXPCStageError):
            self._client().transfer_wheelhouse(
                [self.wheel],
                bundle_fingerprint="c" * 64,
                request_id="a" * 32,
                stage_id="b" * 32,
            )
        self.assertFalse((self.app_group / "offline-runtime-transfer" / ("b" * 32)).exists())

    def test_rejects_symlinked_wheel_source(self) -> None:
        self._write_helper('exit 0\n')
        link = self.wheelhouse / "linked.whl"
        link.symlink_to(self.wheel)
        with self.assertRaises(OfflineRuntimeXPCStageError):
            self._client().transfer_wheelhouse([link], bundle_fingerprint="c" * 64)

    def test_rejects_symlinked_helper_and_app_group_root(self) -> None:
        self._write_helper('exit 0\n')
        real_helper = self.root / "real-helper"
        real_helper.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        os.chmod(real_helper, 0o755)
        self.helper.unlink()
        self.helper.symlink_to(real_helper)
        with self.assertRaises(OfflineRuntimeXPCStageError):
            self._client().transfer_wheelhouse([self.wheel], bundle_fingerprint="c" * 64)

        self.helper.unlink()
        self._write_helper('exit 0\n')
        group_link = self.root / "group-link"
        group_link.symlink_to(self.app_group, target_is_directory=True)
        client = DiffusersOfflineXPCStageClient(
            helper_path=self.helper,
            app_group_path=group_link,
            expected_team_identifier="ABCDE12345",
            app_bundle_path=self.app_bundle,
        )
        with self.assertRaises(OfflineRuntimeXPCStageError):
            client.transfer_wheelhouse([self.wheel], bundle_fingerprint="c" * 64)

    def test_rejects_invalid_team_identifier_and_group_permissions(self) -> None:
        self._write_helper('exit 0\n')
        client = DiffusersOfflineXPCStageClient(
            helper_path=self.helper,
            app_group_path=self.app_group,
            expected_team_identifier="not-a-team",
            app_bundle_path=self.app_bundle,
        )
        with self.assertRaises(OfflineRuntimeXPCStageError):
            client.transfer_wheelhouse([self.wheel], bundle_fingerprint="c" * 64)

        os.chmod(self.app_group, 0o777)
        with self.assertRaises(OfflineRuntimeXPCStageError):
            self._client().transfer_wheelhouse([self.wheel], bundle_fingerprint="c" * 64)

    def test_rejects_invalid_bundle_fingerprint_and_duplicate_wheels(self) -> None:
        self._write_helper('exit 0\n')
        client = self._client()
        with self.assertRaises(OfflineRuntimeXPCStageError):
            client.transfer_wheelhouse([self.wheel], bundle_fingerprint="invalid")
        with self.assertRaises(OfflineRuntimeXPCStageError):
            client.transfer_wheelhouse(
                [self.wheel, self.wheel],
                bundle_fingerprint="c" * 64,
            )


    def test_cancellation_during_wheel_copy_cleans_partial_source_stage(self) -> None:
        self.wheel.write_bytes(b"x" * (2 * 1024 * 1024 + 1))
        os.chmod(self.wheel, 0o600)
        self._write_helper(
            'if [ "$1" = "--discard-stage" ]; then '
            'printf \'{\"schema_version\":1,\"stage_id\":\"%s\",\"status\":\"discarded\"}\\n\' "$2"; '
            'exit 0; fi\n'
            'exit 64\n'
        )
        cancellation_checks = 0

        def cancelled() -> bool:
            nonlocal cancellation_checks
            cancellation_checks += 1
            return cancellation_checks >= 7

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

        self.assertEqual(cancellation_checks, 7)
        self.assertFalse(
            (self.app_group / "offline-runtime-transfer" / ("b" * 32)).exists()
        )

    def test_transfer_timeout_uses_per_request_deadline(self) -> None:
        self._write_helper(
            'if [ "$1" = "--transfer-wheelhouse" ]; then sleep 5; exit 0; fi\n'
            'if [ "$1" = "--discard-stage" ]; then '
            'printf \'{\"schema_version\":1,\"stage_id\":\"%s\",\"status\":\"discarded\"}\\n\' "$2"; '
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
            'printf \'{\"schema_version\":1,\"stage_id\":\"%s\",\"status\":\"discarded\"}\\n\' "$2"; '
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


if __name__ == "__main__":
    unittest.main()
