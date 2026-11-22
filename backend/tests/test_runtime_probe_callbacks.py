from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from agent.inference.runtime_manifest_contract import RuntimeProbePolicyContract
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_probe_callbacks import (
    RuntimeProbeCallbacks,
    RuntimeProbePolicy,
    RuntimeProbePolicyError,
    TrustedRuntimeProbePolicyResolver,
    runtime_probe_record_identity,
)
from agent.inference.runtime_probe_runner import (
    RuntimeProbeExecutionError,
    RuntimeProbeRunner,
)
from agent.inference.runtime_registry import ManagedRuntimeRegistry, RuntimeRecord


@unittest.skipUnless(os.name == "posix", "POSIX runtime probe runner required")
class RuntimeProbeCallbacksTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.state_root = Path(self.temporary.name)
        self.runtime_root = self.state_root / "runtimes"
        self.runtime_root.mkdir(mode=0o700)
        self.registry = ManagedRuntimeRegistry(self.state_root)
        self.target = PlatformTarget("darwin", "arm64", "cpu", "generic")
        self.package_parent = self.runtime_root / "packages"
        self.package_parent.mkdir()
        self.package_root = self.package_parent / "llama-cli"
        self.package_root.mkdir()
        self.executable = self.package_root / "bin" / "llama-cli"
        self.executable.parent.mkdir()
        self._write_probe(
            '#!/bin/sh\n'
            'if [ "$1" = "--capabilities" ]; then\n'
            '  printf \'["gguf-inference","cpu"]\'\n'
            'else\n'
            '  exit 0\n'
            'fi\n'
        )
        self.record = RuntimeRecord(
            runtime_id="llama.cpp-cli",
            version="2.0.0",
            target=self.target,
            package_sha256="a" * 64,
            manifest_sequence=7,
            manifest_sha256="b" * 64,
            candidate_fingerprint="c" * 64,
            package_directory="packages/llama-cli",
            entrypoint="bin/llama-cli",
            installed_at="2026-11-21T00:00:00+00:00",
            active=False,
        )
        self.registry.register(self.record)
        self.policy = RuntimeProbePolicy(
            record_identity=runtime_probe_record_identity(self.record),
            health_arguments=("--health",),
            capability_arguments=("--capabilities",),
            timeout_seconds=10,
            environment={},
        )

    def _write_probe(self, content: str) -> None:
        self.executable.write_text(content, encoding="utf-8")
        self.executable.chmod(0o700)

    def _callbacks(self, policy_lookup=None) -> RuntimeProbeCallbacks:
        return RuntimeProbeCallbacks(
            registry=self.registry,
            runtime_root=self.runtime_root,
            policy_lookup=policy_lookup or (lambda _record: self.policy),
        )

    def test_trusted_policy_resolver_rechecks_provider_for_exact_identity(self) -> None:
        signed = RuntimeProbePolicyContract(
            health_arguments=("--health",),
            capability_arguments=("--capabilities",),
            timeout_seconds=3.5,
            environment=(("LANG", "C"),),
        )
        calls = []
        resolver = TrustedRuntimeProbePolicyResolver(
            policy_lookup=lambda record: calls.append(record) or signed,
        )

        first = resolver(self.record)
        second = resolver(self.record)

        self.assertIsNot(first, second)
        self.assertEqual(first.record_identity, runtime_probe_record_identity(self.record))
        self.assertEqual(first.health_arguments, ("--health",))
        self.assertEqual(first.capability_arguments, ("--capabilities",))
        self.assertEqual(first.timeout_seconds, 3.5)
        self.assertEqual(dict(first.environment), {"LANG": "C"})
        self.assertEqual(calls, [self.record, self.record])

    def test_trusted_policy_resolver_does_not_reuse_policy_after_provider_rejects(self) -> None:
        signed = RuntimeProbePolicyContract(
            health_arguments=("--health",),
            capability_arguments=("--capabilities",),
            timeout_seconds=3.5,
            environment=(),
        )
        calls = []

        def lookup(record):
            calls.append(record)
            if len(calls) == 1:
                return signed
            raise RuntimeError("verified_manifest_expired")

        resolver = TrustedRuntimeProbePolicyResolver(policy_lookup=lookup)
        self.assertIsNotNone(resolver(self.record))
        with self.assertRaisesRegex(
            RuntimeProbePolicyError,
            "runtime_probe_policy_unavailable",
        ):
            resolver(self.record)
        self.assertEqual(calls, [self.record, self.record])

    def test_trusted_policy_resolver_rechecks_missing_policy(self) -> None:
        signed = RuntimeProbePolicyContract(
            health_arguments=("--health",),
            capability_arguments=("--capabilities",),
            timeout_seconds=3.5,
            environment=(),
        )
        calls = []

        def lookup(record):
            calls.append(record)
            return None if len(calls) == 1 else signed

        resolver = TrustedRuntimeProbePolicyResolver(policy_lookup=lookup)
        self.assertIsNone(resolver(self.record))
        self.assertIsNotNone(resolver(self.record))
        self.assertEqual(calls, [self.record, self.record])

    def test_health_and_capability_callbacks_use_exact_release_policy(self) -> None:
        callbacks = self._callbacks()
        self.assertTrue(callbacks.health_check(self.executable))
        self.assertEqual(callbacks.capability_probe(self.executable), {
            "gguf-inference",
            "cpu",
        })

    def test_missing_policy_fails_closed(self) -> None:
        callbacks = self._callbacks(lambda _record: None)
        with self.assertRaisesRegex(
            RuntimeProbePolicyError,
            "runtime_probe_policy_identity_mismatch",
        ):
            callbacks.health_check(self.executable)

    def test_policy_bound_to_different_artifact_fails_closed(self) -> None:
        wrong_policy = RuntimeProbePolicy(
            record_identity=(
                self.record.runtime_id,
                self.record.version,
                self.record.target,
                "d" * 64,
                self.record.manifest_sequence,
                self.record.manifest_sha256,
                self.record.candidate_fingerprint,
            ),
            health_arguments=("--health",),
            capability_arguments=("--capabilities",),
            timeout_seconds=2,
            environment={},
        )
        callbacks = self._callbacks(lambda _record: wrong_policy)
        with self.assertRaisesRegex(
            RuntimeProbePolicyError,
            "runtime_probe_policy_identity_mismatch",
        ):
            callbacks.health_check(self.executable)

    def test_probe_rejects_symlinked_intermediate_package_directory(self) -> None:
        real_parent = self.runtime_root / "packages-real"
        self.package_parent.rename(real_parent)
        self.package_parent.symlink_to(real_parent.name, target_is_directory=True)

        with self.assertRaisesRegex(
            RuntimeProbePolicyError,
            "runtime_probe_executable_record_ambiguous",
        ):
            self._callbacks().health_check(self.executable)

    def test_probe_rejects_symlinked_intermediate_entrypoint_directory(self) -> None:
        original_bin = self.package_root / "bin"
        real_bin = self.package_root / "bin-real"
        original_bin.rename(real_bin)
        original_bin.symlink_to(real_bin.name, target_is_directory=True)

        with self.assertRaisesRegex(
            RuntimeProbePolicyError,
            "runtime_probe_executable_record_ambiguous",
        ):
            self._callbacks().health_check(self.executable)

    def test_executable_outside_registry_inventory_fails_closed(self) -> None:
        outside = self.state_root / "outside"
        outside.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        outside.chmod(0o700)
        with self.assertRaisesRegex(
            RuntimeProbePolicyError,
            "runtime_probe_executable_record_ambiguous",
        ):
            self._callbacks().health_check(outside)

    def test_capability_output_must_be_strict_json_array(self) -> None:
        self._write_probe('#!/bin/sh\nprintf \'{"capabilities":[]}\'\n')
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_capability_probe_output_invalid",
        ):
            self._callbacks().capability_probe(self.executable)

    def test_capability_output_rejects_duplicates_and_invalid_ids(self) -> None:
        for payload in ('["cpu","cpu"]', '["not valid"]'):
            self._write_probe(f"#!/bin/sh\nprintf '%s' '{payload}'\n")
            with self.subTest(payload=payload), self.assertRaisesRegex(
                RuntimeProbeExecutionError,
                "runtime_capability_probe_output_invalid",
            ):
                self._callbacks().capability_probe(self.executable)

    def test_nonzero_capability_probe_is_not_treated_as_evidence(self) -> None:
        self._write_probe("#!/bin/sh\nexit 9\n")
        with self.assertRaisesRegex(
            RuntimeProbeExecutionError,
            "runtime_capability_probe_exit_nonzero",
        ):
            self._callbacks().capability_probe(self.executable)

    def test_health_probe_nonzero_exit_returns_false(self) -> None:
        self._write_probe("#!/bin/sh\nexit 3\n")
        self.assertFalse(self._callbacks().health_check(self.executable))

    def test_policy_rejects_environment_keys_outside_signed_allowlist(self) -> None:
        with self.assertRaisesRegex(
            RuntimeProbePolicyError,
            "runtime_probe_policy_environment_invalid",
        ):
            RuntimeProbePolicy(
                record_identity=runtime_probe_record_identity(self.record),
                health_arguments=("--health",),
                capability_arguments=("--capabilities",),
                timeout_seconds=2,
                environment={"LD_PRELOAD": "/tmp/injected.dylib"},
            )

    def test_policy_rejects_environment_values_with_nul_or_invalid_utf8(self) -> None:
        for value in ("bad\x00value", "\ud800"):
            with self.subTest(value=repr(value)), self.assertRaisesRegex(
                RuntimeProbePolicyError,
                "runtime_probe_policy_environment_invalid",
            ):
                RuntimeProbePolicy(
                    record_identity=runtime_probe_record_identity(self.record),
                    health_arguments=("--health",),
                    capability_arguments=("--capabilities",),
                    timeout_seconds=2,
                    environment={"LANG": value},
                )

    def test_policy_rejects_oversized_environment_values_and_total(self) -> None:
        invalid_environments = (
            {"LANG": "x" * 4097},
            {
                "HOME": "h" * 4096,
                "LANG": "l" * 4096,
                "LC_ALL": "c" * 4096,
                "PATH": "p" * 4096,
                "TMPDIR": "t" * 4096,
            },
        )
        for environment in invalid_environments:
            with self.subTest(size=sum(map(len, environment.values()))), self.assertRaisesRegex(
                RuntimeProbePolicyError,
                "runtime_probe_policy_environment_invalid",
            ):
                RuntimeProbePolicy(
                    record_identity=runtime_probe_record_identity(self.record),
                    health_arguments=("--health",),
                    capability_arguments=("--capabilities",),
                    timeout_seconds=2,
                    environment=environment,
                )

    def test_policy_rejects_non_finite_and_unrepresentable_timeouts(self) -> None:
        invalid_timeouts = (float("nan"), float("inf"), float("-inf"), 10**10000)
        for timeout in invalid_timeouts:
            with self.subTest(timeout_type=type(timeout).__name__), self.assertRaisesRegex(
                RuntimeProbePolicyError,
                "runtime_probe_policy_invalid",
            ):
                RuntimeProbePolicy(
                    record_identity=runtime_probe_record_identity(self.record),
                    health_arguments=("--health",),
                    capability_arguments=("--capabilities",),
                    timeout_seconds=timeout,
                    environment={},
                )

    def test_policy_rejects_unbounded_or_empty_probe_arguments(self) -> None:
        with self.assertRaisesRegex(
            RuntimeProbePolicyError,
            "runtime_probe_policy_invalid",
        ):
            RuntimeProbePolicy(
                record_identity=runtime_probe_record_identity(self.record),
                health_arguments=(),
                capability_arguments=("--capabilities",),
                timeout_seconds=2,
                environment={},
            )

    def test_policy_rejects_malformed_or_oversized_probe_arguments(self) -> None:
        invalid_arguments = (
            ("--health\x00invalid",),
            ("\ud800",),
            ("x" * (RuntimeProbeRunner.MAX_ARGUMENT_BYTES + 1),),
            tuple(f"--arg-{index}" for index in range(RuntimeProbeRunner.MAX_ARGUMENTS + 1)),
            ("x" * RuntimeProbeRunner.MAX_ARGUMENT_BYTES,) * 17,
        )
        for arguments in invalid_arguments:
            with self.subTest(argument_count=len(arguments)), self.assertRaisesRegex(
                RuntimeProbePolicyError,
                "runtime_probe_policy_arguments_invalid",
            ):
                RuntimeProbePolicy(
                    record_identity=runtime_probe_record_identity(self.record),
                    health_arguments=arguments,
                    capability_arguments=("--capabilities",),
                    timeout_seconds=2,
                    environment={},
                )


if __name__ == "__main__":
    unittest.main()
