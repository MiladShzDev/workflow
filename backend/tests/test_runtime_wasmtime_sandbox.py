from __future__ import annotations

import base64
import hashlib
import json
import unittest
from unittest.mock import patch

import wasmtime
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_extension_host import (
    EXTENSION_ABI,
    RuntimeExtensionError,
    RuntimeExtensionHost,
    RuntimeExtensionSandboxPolicy,
    RuntimeExtensionTrustPolicy,
)
from agent.inference.runtime_manifest_trust import RuntimeManifestTrustStore
from agent.inference.runtime_wasmtime_sandbox import WasmtimeRuntimeExtensionSandbox


class WasmtimeRuntimeExtensionSandboxTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.sandbox = WasmtimeRuntimeExtensionSandbox()
        self.policy = RuntimeExtensionSandboxPolicy(
            max_memory_bytes=2 * 64 * 1024,
            max_fuel=100_000,
            max_execution_seconds=2,
            max_input_bytes=1024,
            max_output_bytes=128,
        )

    async def test_executes_real_wasm_module_using_declared_abi(self):
        module = bytes(wasmtime.wat2wasm(
            """
            (module
              (memory (export "memory") 1 2)
              (func (export "alloc") (param i32) (result i32) (i32.const 1024))
              (func (export "invoke") (param i32 i32) (result i64)
                (i64.or
                  (i64.shl (i64.extend_i32_u (i32.const 2048)) (i64.const 32))
                  (i64.const 2)))
              (data (i32.const 2048) "ok"))
            """
        ))
        result = await self.sandbox.execute(
            module=module, input_payload=b"request",
            capabilities=frozenset({"inference.custom_protocol"}), policy=self.policy,
        )
        self.assertEqual(result, b"ok")

    async def test_rejects_any_host_or_wasi_import(self):
        module = bytes(wasmtime.wat2wasm(
            """
            (module
              (import "wasi_snapshot_preview1" "proc_exit" (func (param i32)))
              (memory (export "memory") 1)
              (func (export "alloc") (param i32) (result i32) (i32.const 0))
              (func (export "invoke") (param i32 i32) (result i64) (i64.const 0)))
            """
        ))
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_sandbox_imports_forbidden"):
            await self.sandbox.execute(
                module=module, input_payload=b"", capabilities=frozenset(), policy=self.policy
            )

    async def test_rejects_missing_abi_exports(self):
        module = bytes(wasmtime.wat2wasm('(module (memory (export "memory") 1))'))
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_sandbox_abi_exports_missing"):
            await self.sandbox.execute(
                module=module, input_payload=b"", capabilities=frozenset(), policy=self.policy
            )

    async def test_rejects_wrong_function_signature(self):
        module = bytes(wasmtime.wat2wasm(
            """
            (module
              (memory (export "memory") 1)
              (func (export "alloc") (param i64) (result i32) (i32.const 0))
              (func (export "invoke") (param i32 i32) (result i64) (i64.const 0)))
            """
        ))
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_sandbox_abi_alloc_invalid"):
            await self.sandbox.execute(
                module=module, input_payload=b"", capabilities=frozenset(), policy=self.policy
            )

    async def test_rejects_output_outside_linear_memory(self):
        module = bytes(wasmtime.wat2wasm(
            """
            (module
              (memory (export "memory") 1)
              (func (export "alloc") (param i32) (result i32) (i32.const 0))
              (func (export "invoke") (param i32 i32) (result i64)
                (i64.or
                  (i64.shl (i64.extend_i32_u (i32.const 65530)) (i64.const 32))
                  (i64.const 16))))
            """
        ))
        with self.assertRaisesRegex(RuntimeExtensionError, "extension_sandbox_output_bounds_invalid"):
            await self.sandbox.execute(
                module=module, input_payload=b"", capabilities=frozenset(), policy=self.policy
            )

    async def test_fuel_exhaustion_traps_guest(self):
        module = bytes(wasmtime.wat2wasm(
            """
            (module
              (memory (export "memory") 1)
              (func (export "alloc") (param i32) (result i32) (i32.const 0))
              (func (export "invoke") (param i32 i32) (result i64)
                (loop $forever (br $forever))
                (i64.const 0)))
            """
        ))
        low_fuel_policy = RuntimeExtensionSandboxPolicy(
            max_memory_bytes=64 * 1024, max_fuel=100, max_execution_seconds=2,
            max_input_bytes=1024, max_output_bytes=128,
        )
        with self.assertRaisesRegex(
            RuntimeExtensionError, "extension_sandbox_resource_limit_or_guest_trap"
        ):
            await self.sandbox.execute(
                module=module, input_payload=b"", capabilities=frozenset(), policy=low_fuel_policy
            )

    async def test_host_dispatches_verified_extension_through_real_wasmtime(self):
        private_key = Ed25519PrivateKey.generate()
        public_key = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        encoded_key = base64.urlsafe_b64encode(public_key).decode().rstrip("=")
        trust_store = RuntimeManifestTrustStore.from_mapping({
            "schema_version": 1,
            "trust_domain": "runtime-extension-test",
            "keys": [{
                "key_id": "publisher-key", "algorithm": "Ed25519", "public_key": encoded_key,
            }],
            "revoked_key_ids": [],
        })
        trust_policy = RuntimeExtensionTrustPolicy(
            trust_store=trust_store, publisher_by_key_id={"publisher-key": "acme"},
        )
        module = bytes(wasmtime.wat2wasm(
            """
            (module
              (memory (export "memory") 1 2)
              (func (export "alloc") (param i32) (result i32) (i32.const 1024))
              (func (export "invoke") (param i32 i32) (result i64)
                (i64.or
                  (i64.shl (i64.extend_i32_u (i32.const 2048)) (i64.const 32))
                  (i64.const 2)))
              (data (i32.const 2048) "ok"))
            """
        ))
        manifest = {
            "schema_version": 1, "extension_id": "acme.wasm", "version": "1.0.0",
            "publisher_id": "acme", "abi": EXTENSION_ABI, "module_size_bytes": len(module),
            "module_sha256": hashlib.sha256(module).hexdigest(),
            "capabilities": ["inference.custom_protocol"],
        }
        payload = json.dumps(manifest, separators=(",", ":")).encode()
        signature = private_key.sign(payload)
        envelope = {
            "algorithm": "Ed25519", "key_id": "publisher-key",
            "signature": base64.urlsafe_b64encode(signature).decode().rstrip("="),
        }
        host = RuntimeExtensionHost(
            trust_policy=trust_policy, sandbox=self.sandbox, sandbox_policy=self.policy,
        )
        extension = host.admit(
            manifest_payload=payload, signature_envelope=envelope, module=module,
            granted_capabilities=frozenset({"inference.custom_protocol"}),
        )
        result = await host.invoke(
            extension, input_payload=b"request", required_capability="inference.custom_protocol",
        )
        self.assertEqual(result, b"ok")

    async def test_memory_growth_is_limited_by_store_policy(self):
        module = bytes(wasmtime.wat2wasm(
            """
            (module
              (memory (export "memory") 1 10)
              (func (export "alloc") (param i32) (result i32) (i32.const 0))
              (func (export "invoke") (param i32 i32) (result i64)
                (i64.extend_i32_s (memory.grow (i32.const 2)))))
            """
        ))
        with self.assertRaisesRegex(
            RuntimeExtensionError, "extension_sandbox_output_descriptor_invalid"
        ):
            await self.sandbox.execute(
                module=module, input_payload=b"", capabilities=frozenset(), policy=self.policy
            )

    async def test_epoch_interrupt_is_mapped_to_timeout(self):
        module = bytes(wasmtime.wat2wasm(
            """
            (module
              (memory (export "memory") 1)
              (func (export "alloc") (param i32) (result i32) (i32.const 0))
              (func (export "invoke") (param i32 i32) (result i64)
                (loop $forever (br $forever))
                (i64.const 0)))
            """
        ))
        timeout_policy = RuntimeExtensionSandboxPolicy(
            max_memory_bytes=64 * 1024, max_fuel=100_000_000,
            max_execution_seconds=1, max_input_bytes=1024, max_output_bytes=128,
        )
        # Trigger the watchdog deterministically: the fuel ceiling can be reached
        # before a one-second wall-clock deadline on fast hosts.
        with patch("agent.inference.runtime_wasmtime_sandbox.threading.Timer") as timer_class:
            timer = timer_class.return_value
            timer.start.side_effect = lambda: timer_class.call_args.args[1]()
            with self.assertRaisesRegex(RuntimeExtensionError, "extension_sandbox_timeout"):
                await self.sandbox.execute(
                    module=module, input_payload=b"", capabilities=frozenset(), policy=timeout_policy
                )

    def test_rejects_invalid_concurrency_limit(self):
        with self.assertRaisesRegex(
            RuntimeExtensionError, "extension_sandbox_concurrency_limit_invalid"
        ):
            WasmtimeRuntimeExtensionSandbox(max_concurrent_executions=0)

    def test_declares_no_host_capability_isolation_profile(self):
        self.assertTrue({
            "no_filesystem", "no_network", "no_process", "no_environment",
            "no_wasi", "no_host_imports", "bounded_memory", "bounded_fuel",
        }.issubset(self.sandbox.isolation_guarantees))


if __name__ == "__main__":
    unittest.main()
