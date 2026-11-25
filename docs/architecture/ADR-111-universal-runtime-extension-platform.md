# ADR-111 — Universal Runtime Extension & Management Platform

**Date:** 2026-11-24  
**Status:** Accepted direction; phased implementation in progress  
**Related:** docs/protocols/RUNTIME_EXTENSION_CONTRACT.md, docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md

## Context

The current implementation recognizes a finite app-owned set of upstream repositories and four Homebrew formulae. runtime_source_catalog.json contains one static llama.cpp-cli record. ManagedRuntimeInferenceAdapterRegistry is an in-process registry with one GGUF/text-generation adapter. The Homebrew installer is macOS-only and system-managed. The existing Manifest v2 dependency resolver resolves Runtime package closure but does not evaluate host-level requirements declared by an upstream Runtime. This is insufficient for the product requirement to discover and install new official Runtime engines without adding a core code entry for each one.

## Decision

Adopt a Universal Runtime Extension & Management Platform with:
1. Versioned declarative Runtime Descriptors for source identity, publisher, target artifacts, requirements, dependencies, installer operations, inference protocols, capabilities and probes.
2. A dynamic Source Registry and bounded source connectors.
3. A host capability inventory and deterministic requirement/dependency resolver.
4. A declarative install-plan compiler whose operations are implemented by trusted core capabilities.
5. A signed, sandboxed Extension Host for source/installer/inference behavior not expressible by built-in operations or standard protocols.
6. Standard inference protocol adapters where possible.
7. The existing signed UMRMP Manifest v2 and lifecycle as the only managed installation, registration, activation, probe and rollback path.

No descriptor may provide arbitrary shell commands, scripts, dynamic imports, unrestricted URLs or filesystem paths. A descriptor parser does not grant trust. A signed Extension does not bypass Manifest v2, consent or lifecycle controls.

## Consequences

- New Runtime engines that use existing source, install and inference contracts can be added through signed catalog data without a core application release.
- Runtime-specific behavior requires a signed compatible Extension rather than a hardcoded adapter class.
- New source kinds, installer operations, inference protocols and probe kinds require explicit implementation and security review.
- Unsupported requirements or protocols are reported as unsupported; they are not guessed.
- The first implementation phase is the Descriptor v1 parser and gap analysis. Universal discovery, dependency planning, plugin sandboxing and dynamic UI remain subsequent batches.
- Existing Homebrew installation remains system-managed until a real signed Manifest v2 candidate path is available; it must not be represented as UMRMP-managed.

## Validation

The Descriptor v1 contract parser and tests have developer-reported focused validation PASS (13/13 tests, targeted Ruff and compileall without diagnostics). Batch 2 connector-registry and host/dependency-planning source is committed; its local validation remains pending. No managed Runtime installation or inference acceptance is claimed.


## Implementation progress — 2026-11-24

- **Batch 1:** Descriptor v1 structural parser and regression tests implemented. Developer-reported local validation: 13/13 tests, Ruff PASS, compileall completed without diagnostics.
- **Batch 2:** Source registry and host/dependency planning primitives implemented in source. The registry is Runtime-ID-independent and accepts only explicitly injected trusted-core connectors; discovered descriptors remain unverified/not assessed. Local validation is pending.
- **Still open:** production source connectors, descriptor/catalog signature verification, signed sandboxed Extension Host, standard inference protocol host, descriptor-to-Manifest-v2 mapping, artifact acquisition, dynamic Desktop and end-to-end managed Runtime acceptance.

 
## Implementation progress — Batch 2 validation update — 2026-11-24

- **Batch 2:** Developer-reported focused validation PASS: 24/24 combined Descriptor v1 and resolution tests; targeted Ruff reported `All checks passed!`; targeted compileall completed without diagnostics.
- The evidence is limited to focused parser/resolver unit, lint and compile checks. No production source, signature verification, sandbox, artifact, Manifest v2 installation, activation, readiness or inference E2E is claimed.
- **Next:** Batch 3 signed sandboxed Extension Host and standard inference protocol host.

 
## 2026-11-24 — Batch 3 implementation source update (LOCAL VALIDATION PENDING)

Implemented source foundations:
- Signed Extension Manifest v1 with strict bounded JSON parsing, duplicate-key rejection, ABI and capability validation.
- Detached Ed25519 signature verification against the existing release-owned Runtime Manifest Trust Store, using a separate `runtime-extension-*` trust domain, explicit signing-key-to-publisher binding and extension-ID revocation policy.
- Bounded raw WebAssembly package admission with exact module size/SHA-256 checks and an explicit capability-grant subset. Admission never imports or executes module code.
- A fail-closed sandbox dispatch boundary. Execution is denied unless an application-owned sandbox declares the complete isolation profile (no filesystem/network/process/environment plus bounded memory/fuel). The repository does not yet ship a concrete WASM sandbox engine; test doubles validate gating only and are not isolation evidence.
- A bounded OpenAI-compatible Chat Completions adapter with exact origin allowlisting, loopback-only cleartext HTTP, redirects and ambient proxy environment disabled, fixed request path, and prompt/token/timeout/response bounds.

Files added:
- `backend/agent/inference/runtime_extension_host.py`
- `backend/agent/inference/runtime_openai_protocol.py`
- `backend/tests/test_runtime_extension_host.py`
- `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`

**Still open before Batch 3 acceptance:** complete developer-local validation and real sandbox integration review for the Wasmtime implementation; persist consent-backed capability grants and extension revocations; connect extension identity and protocol dispatch to the runtime registry/adapter lifecycle. Batch 4 descriptor-to-Manifest-v2 mapping and managed lifecycle remain separate. No local validation PASS is claimed.


## Implementation decision — concrete WASM execution engine

For the first concrete sandbox backend, use the Bytecode Alliance Wasmtime Python embedding with a pinned dependency. The core instantiates each extension in a fresh Store with bounded linear memory, table/instance counts, fuel and epoch-based wall-clock interruption. The module ABI is fixed and versioned; no imports are linked and no WASI context is supplied. This deliberately exposes no host filesystem, network, process, environment or other host API surface.

This is a WebAssembly sandbox boundary, not an OS-process isolation boundary. Native Wasmtime/library vulnerabilities remain in the Backend process threat model. Persistent capability grants, revocations and runtime-registry dispatch remain separate lifecycle work.


## Implementation addendum — Release-owned Extension trust and capability consent (2026-11-24; SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Decision:** Keep Extension trust roots separate from Runtime Manifest v2 trust and deliver them only through the signed application release. macOS Release reads `runtime-extension-trust-config.json` from the app bundle; Debug accepts only an explicitly selected external configuration in the isolated `runtime-extension-myagent-debug-` trust domain. The Backend validates a strict bounded schema, Ed25519 public keys, complete key-to-publisher bindings and Extension revocation IDs. No private signing material is bundled or committed.

**Consent workflow:** Add an authenticated local API and a Desktop panel for reviewing a ZIP containing exactly `manifest.json`, `signature.json` and `module.wasm`. Backend verifies the signed manifest and exact module digest before creating a short-lived, one-use server-owned review. Desktop displays the verified package identity and requested permissions; the user explicitly acknowledges identity and selects supported capabilities. Approve/Decline is persisted through the existing durable Extension State Store and bound to Extension ID, version, publisher, signing key ID and module SHA-256. Desktop also lists effective grants and supports irreversible per-capability revocation for the exact package identity.

**Capability boundary:** `inference.custom_protocol` and the separately declared `inference.model_adapter` are grantable in this release. The latter is consent to the signed adapter support declaration only; it does not yet register an executable managed inference adapter. `source.metadata_read` and `installer.plan_contribute` remain visible but non-grantable until their host APIs exist. Consent does not create a Runtime binding, install or activate packages, or execute Extension code. Existing Runtime Registry and dispatcher checks remain authoritative.

**Release limitation:** The checked-in Release resource remains `{}` intentionally. The secure delivery and validation mechanism is implemented, but no production trust root/publisher value is supplied or invented. Packaged Extension consent therefore remains disabled until Release/Security owners provide reviewed public-key and publisher-binding inputs. Batch 4 descriptor-to-Manifest-v2 mapping and managed lifecycle remain separate.

**Status:** Source committed on `main`; focused Backend, Desktop and Runner local validation pending. See `docs/protocols/RUNTIME_EXTENSION_CONSENT_CONTRACT.md`.


## Addendum — Separate signed model-adapter capability (2026-11-25)

Introduce `inference.model_adapter` as a capability distinct from `inference.custom_protocol`. A package requesting it must carry a signed `model_adapter` object with ABI `myagent-model-adapter/1`, bounded duplicate-free `supported_formats` and `supported_tasks` lists. The exact manifest bytes remain covered by the publisher Ed25519 signature. Existing Manifest v1 packages without this optional field remain valid; a declaration without the capability, or the capability without a declaration, is rejected.

The first implementation slice adds strict admission, review display and package-scoped explicit consent only. It does **not** yet make the Extension a selectable managed inference adapter. A subsequent slice must define the host-mediated request/response ABI, exact active-Runtime binding and adapter-registry integration before any `generate-managed` execution. No WASM filesystem, network, process or model-file access is added.


## Addendum — Executable model-adapter boundary (2026-11-25)

The signed `inference.model_adapter` capability is implemented first as a declaration and explicit consent. ADR-119 defines its execution role as a bounded two-phase prompt/response transform around an existing trusted app-owned inference driver. It does not provide a native engine, process executor or model-file access. The existing no-import Wasmtime ABI is reused; model-adapter authorization/binding remains separate from `inference.custom_protocol`. See `docs/architecture/ADR-119-runtime-extension-model-adapter-abi.md` and the Managed model-adapter section of `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`.
