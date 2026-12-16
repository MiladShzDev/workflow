"""Concrete no-import Wasmtime sandbox for signed Runtime Extensions.

Extension ABI v1:
- exported memory named "memory";
- exported function alloc(i32) -> i32;
- exported function invoke(i32, i32) -> i64;
- invoke returns (output_pointer << 32) | output_length.

No host functions or WASI imports are linked. Each invocation receives a fresh
Engine, Store and Instance, so guest state is not shared across calls.
"""
from __future__ import annotations

import asyncio
import threading

import wasmtime

from agent.inference.runtime_extension_host import (
    RuntimeExtensionError,
    RuntimeExtensionSandboxPolicy,
)

_REQUIRED_EXPORTS = frozenset({"memory", "alloc", "invoke"})
_ISOLATION_GUARANTEES = frozenset({
    "no_filesystem",
    "no_network",
    "no_process",
    "no_environment",
    "no_wasi",
    "no_host_imports",
    "bounded_memory",
    "bounded_fuel",
})


def _signature(function: wasmtime.Func, store: wasmtime.Store) -> tuple[tuple[str, ...], tuple[str, ...]]:
    function_type = function.type(store)
    return (
        tuple(str(value) for value in function_type.params),
        tuple(str(value) for value in function_type.results),
    )


def _require_signature(
    function: wasmtime.Func,
    store: wasmtime.Store,
    *,
    params: tuple[str, ...],
    results: tuple[str, ...],
    export_name: str,
) -> None:
    if _signature(function, store) != (params, results):
        raise RuntimeExtensionError(f"extension_sandbox_abi_{export_name}_invalid")


class WasmtimeRuntimeExtensionSandbox:
    """Wasmtime-backed execution with no imports, WASI, or ambient host capabilities."""

    isolation_guarantees = _ISOLATION_GUARANTEES

    def __init__(self, *, max_concurrent_executions: int = 2) -> None:
        if (
            isinstance(max_concurrent_executions, bool)
            or not isinstance(max_concurrent_executions, int)
            or not 1 <= max_concurrent_executions <= 8
        ):
            raise RuntimeExtensionError("extension_sandbox_concurrency_limit_invalid")
        self._slots = asyncio.Semaphore(max_concurrent_executions)

    async def execute(
        self,
        *,
        module: bytes,
        input_payload: bytes,
        capabilities: frozenset[str],
        policy: RuntimeExtensionSandboxPolicy,
    ) -> bytes:
        del capabilities  # Capability-specific host APIs are deliberately not linked.
        if (
            not isinstance(module, bytes)
            or not isinstance(input_payload, bytes)
            or not isinstance(policy, RuntimeExtensionSandboxPolicy)
            or len(module) < 8
            or len(module) > 64 * 1024 * 1024
            or len(input_payload) > policy.max_input_bytes
        ):
            raise RuntimeExtensionError("extension_sandbox_input_invalid")
        async with self._slots:
            worker = asyncio.create_task(
                asyncio.to_thread(self._execute_guarded, module, input_payload, policy)
            )
            try:
                return await asyncio.shield(worker)
            except asyncio.CancelledError:
                # Retain the slot until the bounded native worker has stopped.
                try:
                    await asyncio.shield(worker)
                except RuntimeExtensionError:
                    pass
                raise

    @classmethod
    def _execute_guarded(
        cls,
        module_bytes: bytes,
        input_payload: bytes,
        policy: RuntimeExtensionSandboxPolicy,
    ) -> bytes:
        try:
            return cls._execute_sync(module_bytes, input_payload, policy)
        except RuntimeExtensionError:
            raise
        except (wasmtime.WasmtimeError, wasmtime.Trap, ValueError, TypeError, IndexError) as exc:
            raise RuntimeExtensionError("extension_sandbox_execution_failed") from exc

    @staticmethod
    def _execute_sync(
        module_bytes: bytes,
        input_payload: bytes,
        policy: RuntimeExtensionSandboxPolicy,
    ) -> bytes:
        config = wasmtime.Config()
        config.consume_fuel = True
        config.epoch_interruption = True
        engine = wasmtime.Engine(config)
        module = wasmtime.Module(engine, module_bytes)

        # Reject every import: no host APIs, WASI context, or ambient capabilities.
        if module.imports:
            raise RuntimeExtensionError("extension_sandbox_imports_forbidden")
        export_names = {item.name for item in module.exports}
        if not _REQUIRED_EXPORTS.issubset(export_names):
            raise RuntimeExtensionError("extension_sandbox_abi_exports_missing")

        store = wasmtime.Store(engine)
        store.set_limits(
            memory_size=policy.max_memory_bytes,
            table_elements=10_000,
            instances=1,
            tables=4,
            memories=1,
        )
        store.set_fuel(policy.max_fuel)
        store.set_epoch_deadline(1)

        timed_out = threading.Event()

        def interrupt_guest() -> None:
            timed_out.set()
            engine.increment_epoch()

        interrupt_timer = threading.Timer(policy.max_execution_seconds, interrupt_guest)
        interrupt_timer.daemon = True
        interrupt_timer.start()
        try:
            instance = wasmtime.Instance(store, module, [])
            exports = instance.exports(store)
            memory = exports["memory"]
            allocator = exports["alloc"]
            invoke = exports["invoke"]
            if not isinstance(memory, wasmtime.Memory):
                raise RuntimeExtensionError("extension_sandbox_abi_memory_invalid")
            if not isinstance(allocator, wasmtime.Func) or not isinstance(invoke, wasmtime.Func):
                raise RuntimeExtensionError("extension_sandbox_abi_function_invalid")
            _require_signature(
                allocator, store, params=("i32",), results=("i32",), export_name="alloc"
            )
            _require_signature(
                invoke, store, params=("i32", "i32"), results=("i64",), export_name="invoke"
            )

            input_pointer = allocator(store, len(input_payload))
            if (
                isinstance(input_pointer, bool)
                or not isinstance(input_pointer, int)
                or input_pointer < 0
                or input_pointer + len(input_payload) > memory.data_len(store)
            ):
                raise RuntimeExtensionError("extension_sandbox_input_pointer_invalid")
            if input_payload:
                memory.write(store, input_payload, start=input_pointer)

            packed_result = invoke(store, input_pointer, len(input_payload))
            if isinstance(packed_result, bool) or not isinstance(packed_result, int) or packed_result < 0:
                raise RuntimeExtensionError("extension_sandbox_output_descriptor_invalid")
            output_pointer = packed_result >> 32
            output_length = packed_result & 0xFFFFFFFF
            if (
                output_length > policy.max_output_bytes
                or output_pointer + output_length > memory.data_len(store)
            ):
                raise RuntimeExtensionError("extension_sandbox_output_bounds_invalid")
            return bytes(memory.read(store, output_pointer, output_pointer + output_length))
        except (wasmtime.WasmtimeError, wasmtime.Trap) as exc:
            if timed_out.is_set():
                raise RuntimeExtensionError("extension_sandbox_timeout") from exc
            raise RuntimeExtensionError("extension_sandbox_resource_limit_or_guest_trap") from exc
        finally:
            interrupt_timer.cancel()
