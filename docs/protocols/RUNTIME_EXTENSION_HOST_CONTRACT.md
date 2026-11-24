# Runtime Extension Host & OpenAI Protocol Contract — Batch 3

**Status:** Source implementation committed; developer-local validation pending. The extension execution boundary is fail-closed unless a trusted application-owned sandbox implementation is supplied.

## Signed extension package v1

An extension package consists of exact manifest bytes, a detached Ed25519 signature envelope, and one raw WebAssembly module. The manifest is bounded to 64 KiB and contains only schema version, extension identity/version, publisher identity, ABI, module size/SHA-256, and declared capabilities. The module is bounded to 64 MiB and must begin with the WebAssembly v1 magic/version header.

The signature covers the exact manifest bytes. The signing key must be active in a release-owned `RuntimeManifestTrustStore`, its trust domain must begin with `runtime-extension-`, and the configured key-to-publisher binding must match the manifest publisher. Existing revoked-key handling is reused: revoked keys are absent from active trusted keys.

## Capability grants and sandbox boundary

Declared capabilities are restricted to:
- `inference.custom_protocol`
- `source.metadata_read`
- `installer.plan_contribute`

Admission verifies signature, publisher binding, module digest/size/format, ABI and the explicit grant subset. Admission is not execution authorization. Runtime execution requires an app-owned sandbox implementation that declares and enforces all of: no filesystem, no network, no subprocess, no environment access, bounded memory and bounded fuel. Missing or incomplete isolation fails closed. Input/output and resource policies are bounded. No in-process Python import, arbitrary shell, host path, environment inheritance or implicit network grant exists.

**Current implementation limit:** this batch defines the signed admission and sandbox dispatch contract but does not ship a concrete WASM engine/runtime. Therefore extension modules can be verified and staged by a caller, but cannot execute until a reviewed sandbox backend is integrated. A fake sandbox in unit tests proves dispatch gating only, not OS/WASM isolation.

## OpenAI-compatible inference protocol

The core adapter sends a bounded non-streaming Chat Completions request to the fixed `/v1/chat/completions` path. Origins must be explicitly allowlisted. Plain HTTP is accepted only for loopback endpoints; redirects and ambient proxy environment are disabled. Prompt, token count, timeout and response size are bounded. No credentials are sourced from descriptors or environment.

## Trust and lifecycle boundaries

- A descriptor or extension manifest is untrusted until exact-byte signature verification succeeds.
- Extension signature trust is publisher-bound and separate from Runtime Manifest v2 signing/replay state.
- Capability grants are explicit inputs and must be derived from user-reviewed consent by the caller.
- This module does not provision trust roots, persist grants, fetch modules, map descriptors to Manifest v2, install packages, register runtimes, activate them, or assert readiness.
- Batch 4 must integrate verified extension identity and grants with UMRMP review/consent and durable lifecycle state before production use.

## Validation commands

Run from `backend/`:
```bash
ruff check agent/inference/runtime_extension_host.py agent/inference/runtime_openai_protocol.py tests/test_runtime_extension_host.py
python -m unittest tests.test_runtime_extension_host
python -m compileall agent/inference/runtime_extension_host.py agent/inference/runtime_openai_protocol.py
```


## Concrete Wasmtime sandbox — implementation slice

The concrete adapter is `backend/agent/inference/runtime_wasmtime_sandbox.py`, using the pinned Bytecode Alliance `wasmtime==51.0.0` Python binding. Each invocation creates a fresh Engine, Store and Instance.

A module is rejected if it imports **any** host function or object. This forbids WASI imports and all host APIs, including filesystem, sockets, process creation, environment access and clocks. No linker, WASI context, preopened directory, environment mapping or host callback is configured.

The Store enforces the policy memory ceiling and bounded table/instance/memory counts. Fuel accounting is enabled and initialized from the policy. Epoch interruption is enabled; a per-invocation timer increments the engine epoch to interrupt a guest that exceeds the wall-clock budget. Fuel is the deterministic instruction budget; epoch interruption is a coarse wall-clock backstop.

### Extension ABI v1

The module must export:
- `memory`: one linear memory;
- `alloc(i32) -> i32`: reserve guest memory for the input;
- `invoke(i32, i32) -> i64`: process input pointer/length and return a packed output descriptor.

The 64-bit result is `(output_pointer << 32) | output_length`. The host checks both input and output ranges against current linear-memory size, validates function signatures, and enforces the configured output cap.

Compilation, validation and guest execution run in a worker thread so synchronous Wasmtime calls do not block the FastAPI event loop. Guest state is not reused across invocations. No capabilities are currently mapped to host APIs; declared/granted capabilities remain authorization inputs, not a host API surface.

### Security boundary and limitations

- No WASM import is linked and no WASI context is supplied.
- Wasmtime memory/table/instance limits, fuel and epoch interruption are enforced by the engine, not asserted by a test double.
- This is a WebAssembly capability boundary, not a separate OS process or kernel sandbox. Native Wasmtime/library vulnerabilities remain in the Backend process threat model; keep Wasmtime patched and run the Backend under the application's normal OS account/sandbox policy.
- Module compilation is bounded by the signed-admission module-size limit but is not covered by the guest execution fuel budget.
- Cancellation of the awaiting coroutine does not forcibly terminate a native worker thread; the per-invocation epoch timer and fuel budget still bound guest execution.
- Persistent consent records, revocation storage, runtime-registry dispatch and UMRMP Manifest v2 mapping remain outside this slice.


### Bounded concurrency

The adapter uses an instance-local asynchronous semaphore with a default maximum of two active guest workers (configurable from one through eight). A cancelled caller waits for its bounded native worker to finish before releasing the slot; guest execution remains bounded by fuel and epoch interruption. This prevents request concurrency from creating an unbounded number of simultaneous Wasmtime Engines/Stores.
