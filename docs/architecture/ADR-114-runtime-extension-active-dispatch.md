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
7. After explicit approval of the `inference.custom_protocol` capability, persist the exact signed ZIP archive in a private, bounded, immutable SHA-256 content-addressed Extension Store under the existing Application State Root. Return the archive digest to the client. Binding and dispatch accept either the legacy package bytes or that digest; they never accept caller-selected Runtime identity, paths or grants.
8. The package store is not an authorization store. Every digest-based bind/dispatch rechecks the exact durable consent, current revocation state, publisher signature, manifest identity and module digest before execution. Declining consent never stores the package. Package objects are immutable and bounded; no automatic deletion is performed in this batch.

## Rationale

This closes the application/API boundary around an existing trusted dispatcher without creating a second package installation lifecycle or allowing callers to select executable identities. Separate binding preserves the distinction between granting a capability and associating it with a particular active Runtime. Re-admission on each call avoids trusting stale client-side package state.

## Consequences

A local Desktop client can approve a signed custom-protocol Extension once, retain its content-addressed package on the host, and bind/invoke it by digest without uploading the ZIP on every call. Existing clients remain compatible through the package-base64 request form. Consent and revocation remain authoritative and separate from immutable storage. The store is bounded to 128 objects and 256 MiB, with a 65 MiB per-package ceiling; package retention/deletion policy remains a separate future decision. A real signed package + active Runtime smoke test and production trust provisioning remain required. Wasmtime remains in-process WASM isolation, not separate OS-process/kernel isolation.

## Status

Source implementation committed on `main` in `00d85dd184375a0c813d993c3f7acc32c2567f47`, `8dde1b158ecc03ad5083a4ea99d664d77ab975f3` and `9218c3d852d3e6b4bc0cceafe1026f3e55601970`; developer-local Ruff, focused Backend tests and compileall are pending. The content-addressed store is included in this source batch; Batch 3 remains OPEN until local validation and real signed-package/active-Runtime integration evidence are supplied.

## Contract

`docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`, `docs/protocols/RUNTIME_EXTENSION_CONSENT_CONTRACT.md` and `docs/protocols/RUNTIME_EXTENSION_PACKAGE_STORE_CONTRACT.md`.
