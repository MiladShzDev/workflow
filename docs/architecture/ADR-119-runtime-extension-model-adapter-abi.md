# ADR-119 — Host-mediated Runtime Extension Model Adapter ABI

**Date:** 2026-11-25
**Status:** Source implementation and focused developer-local validation PASS on main; operational signed-package/model-backed smoke pending
**Related:** ADR-111, ADR-114, `RUNTIME_EXTENSION_HOST_CONTRACT.md`, `RUNTIME_EXTENSION_CONSENT_CONTRACT.md`

## Implementation progress — typed durable binding (SOURCE COMMITTED; FOCUSED VALIDATION PASS)

The first bounded implementation slice adds a distinct `RuntimeExtensionModelAdapterBinding` to the existing `RuntimeExtensionStateStore`. The typed record includes the complete Runtime candidate identity (including `candidate_fingerprint`), exact Extension signing/module identity, immutable ZIP `package_sha256`, model-adapter ABI, model format and task. Persistence is separate from protocol bindings and requires the exact durable `inference.model_adapter` grant, a matching signed declaration, declared format/task support and an active Runtime record. State schema v1 is read through an in-memory migration to schema v2; existing protocol bindings are retained. The model-adapter binding collection is bounded by the existing binding capacity.

This slice does not yet expose an HTTP bind operation, re-admit packages from the package store, provide an execution lease, invoke prepare/finalize or alter `generate-managed`. The focused validation evidence is recorded in `docs/history/VALIDATION_LOG.md`; see the final Validation section below.

## Context

The signed `inference.model_adapter` capability currently authenticates a declaration of supported model formats and tasks and records explicit package-scoped consent. It does not register executable behavior. The managed generation route independently resolves an exact active `RuntimeRecord`, checks model compatibility including `candidate_fingerprint`, resolves a trusted application-owned adapter from `ManagedRuntimeInferenceAdapterRegistry`, and calls its `generate()` method.

The current Extension sandbox accepts bounded bytes and runs a no-import WASM module with the fixed `memory` / `alloc` / `invoke` ABI. Each invocation gets a fresh Wasmtime Engine, Store and Instance. It has no filesystem, network, process, environment, WASI or host imports. Consequently, a WASM Extension cannot safely act as a native engine driver: it cannot read the model file, access the executable, or launch a process. Giving it those capabilities would defeat the current isolation boundary.

## Decision

### 1. Extension role: constrained policy/transform adapter

An `inference.model_adapter` Extension is a deterministic, bounded pre/post-processing component around an existing trusted, application-owned `ManagedRuntimeInferenceAdapter`. It is **not** a Runtime engine, process launcher, model-file reader, executable selector or replacement for the trusted driver.

The trusted driver remains responsible for model access, executable selection, process lifecycle, engine-specific option validation, inference execution, cancellation and native resource limits. A Runtime without an app-owned driver remains unsupported; a signed Extension declaration cannot make an otherwise unsupported Runtime executable.

### 2. Two-phase host-mediated invocation

The host invokes the same signed module through the existing WASM `invoke(i32, i32) -> i64` ABI twice, using a strict JSON envelope with ABI `myagent-model-adapter/1`:

1. **prepare** — receives bounded, non-secret request data: model format, task, prompt, caller-approved generation options and non-sensitive exact Runtime identity metadata. It returns a bounded transformed prompt and proposed generation options.
2. **finalize** — after the trusted driver completes, receives bounded generated text and non-sensitive result metadata. It returns a bounded transformed response text.

Each phase is a separate sandbox execution with a fresh Store/Instance. The host does not expose a callback, host function, WASI import or shared guest memory between phases. The phase field is part of the JSON envelope; the existing low-level WASM ABI remains unchanged.

The exact JSON field sets, bounds, duplicate-key policy and error behavior are normative in `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`.

### 3. Host authority and immutable execution identity

The host, not the Extension, owns the active Runtime, model path, executable, task, format, model identity and inference lifecycle. Neither phase receives filesystem paths, executable paths, file descriptors, environment variables, credentials, network addresses or process arguments.

The prepare result may change only the prompt and a bounded subset of generation options. The host/driver validates every proposed option against the original request, the driver's supported option schema and hard limits; it rejects unknown fields and cannot permit the Extension to increase a caller limit. The Extension cannot change model selection, Runtime selection, model format, task or execution identity.

The finalize result may change only the response text. Status, token accounting, timings, Runtime/model identity and other engine-owned metadata remain host/driver-owned and are not guest-editable.

### 4. Separate authorization and exact binding

`inference.model_adapter` remains distinct from `inference.custom_protocol`. Model-adapter bindings must use a separate typed state record and lifecycle; they must not be encoded as a custom protocol ID or authorized by a custom-protocol grant.

A binding is scoped to the complete active Runtime candidate identity: Runtime ID, version, target and `candidate_fingerprint`, plus Extension ID/version, publisher, signing key ID, module SHA-256, immutable ZIP package SHA-256, ABI, model format and task. The binding API does not accept a caller-selected Runtime identity. The Backend derives it from the active Runtime Registry/controller.

Before prepare, before calling the native driver, and before finalize, the host rechecks the exact active Runtime identity and the package-scoped durable `inference.model_adapter` grant/revocation state. It reloads the immutable ZIP by digest and re-admits the exact signed manifest, publisher signature and module digest. If any check changes or cannot be completed, the request fails closed. The implementation must use an execution lease or equivalent lifecycle synchronization so activation/deactivation cannot silently swap the Runtime during a managed inference request.

### 5. Resource, error and compatibility policy

- Reuse the existing bounded package store, `RuntimeExtensionHost`, Wasmtime sandbox and `ManagedRuntimeInferenceAdapterRegistry`; do not create a parallel Runtime registry or package store.
- Enforce one overall request deadline across prepare, native generation and finalize, in addition to the existing per-phase WASM fuel/memory/time/output limits and trusted driver's own execution limits.
- Preserve cancellation and do not release a sandbox concurrency slot until its bounded worker has stopped.
- Validate JSON strictly (UTF-8, duplicate-key rejection, exact fields, finite numbers only); reject malformed, oversized or semantically invalid guest output.
- A failed prepare, native generation or finalize is an inference failure. There is no implicit fallback that skips the Extension or retries with different Runtime code.
- Existing `inference.custom_protocol` dispatch and packages without `model_adapter` remain unchanged.

## Consequences

- A signed Extension can contribute model-specific prompt/response policy without gaining host authority.
- The current trusted Runtime driver remains the only component that touches model files or starts native processes.
- The capability is not a mechanism for adding arbitrary new inference engines. Supporting a new engine still requires a reviewed app-owned driver and its Runtime registration.
- Model-adapter consent, immutable package storage, typed binding, package-backed binding API, execution lease, two-phase invocation and `generate-managed` integration are source-implemented and focused developer-local validation has passed. Real signed-package/model-backed operational smoke evidence remains pending.
- The no-host-import WASM threat boundary remains intact. Wasmtime is still in-process sandboxing, not a separate OS-process/kernel isolation boundary.

## Acceptance criteria for implementation

1. Parser/schema tests cover exact phase envelopes, duplicate keys, unknown fields, non-finite numbers, bounds and invalid output.
2. Sandbox tests prove two independent invocations use fresh instances and that no imports/WASI are accepted.
3. Dispatcher tests prove exact Runtime candidate binding and fail-closed behavior on Runtime drift, missing/revoked consent, changed signature, package/module digest mismatch and missing trusted driver.
4. Adapter tests prove Extension output cannot change model path, executable, model identity, Runtime identity, format, task or hard generation limits.
5. Cancellation, deadline, resource exhaustion and activation-race tests cover the complete request lifecycle.
6. Existing custom-protocol and ordinary managed GGUF paths remain regression-clean.
7. Developer-local Backend Ruff, focused pytest, compileall and root `git diff --check` pass. A real signed package + active Runtime + model-backed smoke test is required before claiming end-to-end acceptance.

## Validation

This ADR records the accepted design and its implementation status. Source implementation and focused developer-local validation are PASS. A real signed Extension bound to an active managed Runtime and a model-backed `generate-managed` smoke test remain required before operational acceptance. No E2E acceptance is claimed.


## Implementation progress — three execution batches (SOURCE COMMITTED TO MAIN; FOCUSED VALIDATION PASS)

The implementation now includes:
- An authenticated package-digest-based model-adapter binding endpoint. It reloads the immutable package object, verifies its digest, re-admits the exact signed package against current release trust, checks the durable package-scoped `inference.model_adapter` grant and signed format/task declaration, then binds it to the exact active Runtime candidate under an execution lease.
- A Runtime activation execution lease. Concurrent managed inference requests may hold leases; activation, rollback and recovery wait until all leases are released. Async acquisition is cancellation-safe so a cancelled waiter cannot leak a lease.
- A two-phase model-adapter executor. It re-loads and re-admits the bound package for each inference, rechecks full Runtime candidate identity (including `candidate_fingerprint`), consent and revocation, runs `prepare` and `finalize` in separate calls through the existing no-import Wasmtime host, and leaves executable/model-path/process authority with the trusted app-owned driver.
- `generate-managed` now holds the Runtime lease for the complete driver/Extension execution and invokes the Extension only when an exact model-adapter binding exists. No binding preserves the trusted app-owned adapter path.
- Focused regression coverage for lease/lifecycle exclusion, strict guest JSON/prepare validation, package-backed binding and the managed-generation lease fixture.

**Focused validation status: PASS (developer-reported, macOS, 2026-11-25).** On synchronized `main` at `b18cbe5de`, the focused Backend pytest suite reported `152 passed, 20 subtests passed` in 2.60s with one non-failing AnyIO/Pytest `CallSpec2` deprecation warning; root `git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD` completed without diagnostics. Ruff 0.17.6 and targeted compileall passed on source commit `2a85514c`; subsequent changes through `b18cbe5de` were documentation-only. Full command/result evidence is in `docs/history/VALIDATION_LOG.md`. This closes focused source validation, not end-to-end acceptance.
