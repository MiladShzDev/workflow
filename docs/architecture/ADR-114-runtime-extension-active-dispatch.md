# ADR-114 — Explicit active-Runtime Extension protocol binding and invocation (2026-11-24)

## Context

The signed Extension Host, durable package-scoped capability consent, Runtime binding store and protocol dispatcher existed, but the Backend exposed no authenticated operation that could explicitly bind a consented package to the active managed Runtime or invoke its protocol through the app-owned inference adapter registry. The dispatcher therefore remained reachable only through in-process composition/tests.

## Decision

1. Add authenticated local-client `POST /api/v1/runtime-extensions/bindings` and `POST /api/v1/runtime-extensions/dispatch` operations.
2. The client supplies a signed ZIP package and protocol ID, but never supplies Runtime ID, version, target, executable path, filesystem path or capability grants. The Backend resolves the active Runtime through its activation controller.
3. Binding is an explicit operation, separate from consent. It re-admits the signed package, requires the durable exact-package `inference.custom_protocol` grant and persists the binding for the active Runtime identity.
4. Binding itself must reject a Runtime that is not currently active or whose version does not match the requested binding identity. Dispatch independently rechecks the active Runtime, exact binding, durable grant, revocation state, publisher signature and module digest before Wasmtime invocation.
5. Route invocation only through `ManagedRuntimeInferenceAdapterRegistry.dispatch_protocol("extension", ...)`; do not add a fallback from the normal managed GGUF generation path.
6. Bound request JSON, package archive, protocol identifier and input payload. Reject duplicate JSON keys, unknown fields, malformed/non-canonical base64 and missing trust/consent/dispatcher state. Serialize Extension bind/dispatch operations through a per-app semaphore.
7. Re-supply the signed ZIP package on each bind/dispatch call. These endpoints do not persist package bytes, install a Runtime, activate a Runtime or claim model readiness.

## Rationale

This closes the application/API boundary around an existing trusted dispatcher without creating a second package installation lifecycle or allowing callers to select executable identities. Separate binding preserves the distinction between granting a capability and associating it with a particular active Runtime. Re-admission on each call avoids trusting stale client-side package state.

## Consequences

A local Desktop client can explicitly bind and invoke a signed custom protocol for the currently active managed Runtime. The normal managed GGUF adapter route remains unchanged. Re-supplying the package adds request overhead; a future package-store lifecycle would require its own bounded immutable storage, retention and revocation design. A real signed package + active Runtime smoke test and production trust provisioning remain required. Wasmtime remains in-process WASM isolation, not separate OS-process/kernel isolation.

## Status

Source implementation committed on `main`; developer-local Ruff, focused Backend tests and compileall are pending. Batch 3 remains OPEN until local validation and real signed-package/active-Runtime integration evidence are supplied.

## Contract

`docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md` and `docs/protocols/RUNTIME_EXTENSION_CONSENT_CONTRACT.md`.
