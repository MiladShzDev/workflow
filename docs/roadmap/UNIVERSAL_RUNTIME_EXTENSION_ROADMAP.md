## 2026-11-25 — ADR-119 slice 1: typed durable model-adapter binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing Extension state store now persists a separate typed model-adapter binding scoped to exact active Runtime candidate identity (including `candidate_fingerprint`), exact signed Extension identity, immutable ZIP digest, ABI, format and task. New binding creation requires durable `inference.model_adapter` consent and a matching signed declaration. Existing schema-v1 state migrates in memory to schema v2 without dropping custom-protocol bindings. Regression tests were added; developer-local Ruff, focused tests, compileall and diff-check are pending. This is a persistence primitive only: no binding API, execution lease, WASM phase invocation or `generate-managed` integration is enabled yet.

---

## 2026-11-24 — T6 managed Runtime → native adapter → inference (SOURCE WIRED; LOCAL VALIDATION PENDING)

The Backend's managed generation path already revalidates startup activation recovery, resolves the exact active signed Runtime closure, verifies model compatibility and dispatches through the registered adapter. Desktop now has a prompt/result panel gated on `model_ready=true` for the supported `llama.cpp-cli` + GGUF + `text_generation` vertical. This reuses the existing installer, Registry, activation controller and managed generation API; no second installer, bundled-runtime fallback or Ollama daemon substitution is added.

New Desktop panel/widget tests are committed. Developer-local Backend/Flutter validation is pending. T6 is not accepted until those suites pass and a real signed Development candidate is installed, activated and produces actual model output. Production release gates and Windows acceptance remain separate. See `docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T5 Real installable Candidate binding (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

T5 source now connects the exact Downloaded Models source selector to the current signed UMRP v2 candidate review path. The Backend reuses the T3 inventory resolver, approved-root inspector, signed compatibility profiles and measured host target; it creates a review session only when the exact signed Manifest sequence/digest plus runtime/version/target/candidate-fingerprint tuple matches a current signed catalog review and both installability and registered inference-adapter gates are true. Desktop forwards and verifies source kind/model/revision/artifact/task and binds approval to that complete selector. The existing one-time consent, fresh signed-manifest/replay/candidate revalidation and UMRP installer remain authoritative.

Ollama daemon-owned payloads remain outside managed UMRP installation. Homebrew remains system-managed. Extension discovery remains non-installable until real publisher-signed descriptor envelopes and release-owned descriptor trust are available; no trust material or signatures are fabricated. Installation remains inactive and does not imply activation or readiness.

**Status:** source and regression additions are committed to `main`; developer-local Backend Ruff/unittest/compileall, Desktop Flutter tests/analyzer and root diff-check are pending. T5 is not validation-accepted yet. See `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Local AI Setup T3 Compatibility-backed Runtime Recommendation (FOCUSED SCOPE ACCEPTED)

T1 Unified Model Inventory and T2 source-aware Downloaded Models → Runtime Discovery are accepted on the reported focused local evidence. T3 now connects that exact source identity to approved-root model inspection, the verified signed Manifest v2 compatibility profiles and measured host target. The API exposes compatible/incompatible/unknown/requirements-incomplete; no task or architecture is inferred. Ollama daemon-owned payloads and empty signed profile sets remain unknown. Adapter availability, installability, installation, activation and readiness remain separate. Desktop forwards source identity and displays the result; candidate review remains gated on exact installability.

**T3 status:** accepted within its focused source-aware recommendation scope on developer-reported local evidence. T4 Unified Discovery is also accepted within its focused Desktop scope. T5 — Real installable Candidate binding is source-implemented on `main`; developer-local Backend/Desktop validation is pending. No T5 validation PASS or real signed installation is claimed.

---

## 2026-11-24 — PRIORITY BATCH REGISTERED: Local AI Setup — Model-to-Runtime Integration Audit & Completion

**Priority:** Current Local AI Setup integration priority. Track: [GitHub issue #339](https://github.com/MiladShzDev/workflow/issues/339).

**Execution order (do not reorder without an evidence-based dependency reason):**
1. **T1 — Unified Model Inventory Contract:** audit and define one source-aware inventory contract for Hugging Face and Ollama; include stable model/source identity, revision, format, architecture, task, artifact references and inspection/validation state. Include models present only in the Ollama daemon. Unknown metadata remains unknown.
2. **T2 — Install engine entry flow:** preserve model ID, source kind and task from Downloaded Models into Runtime Discovery for both providers; handle stale model references, unavailable Ollama daemon and incomplete metadata.
3. **T3 — Compatibility-backed Runtime Recommendation:** derive recommendations from inspected model requirements and measured host capabilities; expose compatible, incompatible, unknown and requirements-incomplete outcomes.
4. **T4 — Unified Discovery:** converge Legacy Runtime Discovery and Runtime Extension Discovery into one Desktop-consumable flow without erasing provenance, trust or installability distinctions.
5. **T5 — Real installable Candidate binding:** map discovery results only to exact, trust-verified candidates with immutable artifacts, target and dependency closure; use signed Manifest v2, explicit consent and UMRP for installation.
6. **T6 — Managed Runtime → Native Adapter → Inference:** connect install, Registry publication, activation, health/readiness and the matching native inference adapter; keep Installed, Active and Ready distinct.
7. **T7 — End-to-End acceptance:** validate Hugging Face and Ollama from model acquisition/discovery through real inference, including preinstalled Runtime, incompatible Runtime, untrusted candidate and install/activation/readiness failure cases.

**Acceptance:** both model sources must reach actual inference through the managed lifecycle; search visibility or Homebrew system installation alone is not acceptance. Discovery, trust, compatibility, installability, installation, activation and readiness remain separate states. No fabricated signing keys, signatures, manifests or artifact digests.

**Execution discipline:** repository/context and contract audit precedes implementation; each task receives focused regression tests; final acceptance requires local validation evidence. After validated milestones, sync domain docs, validation log, changelog, project context and this root index. Do not expand Connector/Adapter catalog work unless the integration audit proves it necessary.

**Current status:** T1–T4 accepted within their documented focused scopes. T5 source-implemented with developer-local validation pending. The current release trust/acquisition configuration remains fail-closed; no real signed candidate is available from the default connector, and Extension discovery remains unverified until publisher signatures and release trust are provisioned. The wider UMRP connector/installer roadmap remains separately open.

---

## 2026-11-24 — Host collector / resolver application wiring (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS)

Added a read-only Backend discovery endpoint at `GET /api/v1/runtime-extensions/discovery`. It composes measured `SystemProfiler` facts into `HostCapabilityInventory`, resolves an explicit platform target only when supported by the existing detector, queries the app-owned source connector registry and evaluates target/dependency/requirement plans. A pre-startup composition hook accepts trusted-core source connectors.

Security posture is unchanged: connector records are still unverified until descriptor signature admission; compatible plans are not installable; the endpoint never downloads, stages, registers or activates a Runtime. The default connector registry is empty. Official connector implementations, publisher-bound descriptor signatures, Manifest v2 mapping and real release trust inputs remain open. Local Ruff, focused tests and compileall are pending.

---

# Universal Runtime Extension & Management Platform

**Status:** Batch 1 and Batch 2 focused validation PASS (developer-reported); Batch 3 Wasmtime sandbox, durable consent/revocation and Runtime protocol-dispatch source committed, developer-local validation and app-composition integration pending. This roadmap supersedes the assumption that the approved four engines form a fixed product catalog.

## Product objective

MYAGENT must support Runtime engines discovered from official sources without requiring a hardcoded Runtime entry or a core application release for every new engine, provided the Runtime conforms to an existing trusted source, installer, inference and probe contract.

The core remains responsible for policy, trust, host assessment, installation orchestration, Registry, activation, probes and lifecycle. Runtime-specific facts and supported behaviors are supplied through signed, versioned descriptors and, only when necessary, signed sandboxed extensions.

The target is an extensible platform, not an unrestricted executor. Unknown or unsupported installation semantics must fail closed and request a compatible Extension; they must never fall back to arbitrary shell execution.

## Core architecture

1. Runtime Catalog & Source Registry: discover descriptors from configured official/trusted registries; preserve publisher identity, source identity, version and trust state.
2. Descriptor Contract: describe targets, artifacts, requirements, dependencies, installer operations, inference protocol, formats/tasks and probes.
3. Trust & Provenance: verify publisher signatures and trust-domain origin policy; bind immutable artifact digests and dependency closure into the signed UMRMP Manifest v2.
4. Host Capability Inventory: collect OS, architecture, ABI, CPU features, GPU/device, driver versions, RAM/VRAM and storage with bounded, privacy-aware probes.
5. Requirement & Dependency Resolver: evaluate version constraints and dependency graphs deterministically; isolate Python/Conda/OCI environments where declared; report missing, conflicting and unsupported prerequisites.
6. Install Plan Compiler: compile only allowlisted declarative operations into a reviewable plan. Each operation has explicit inputs, outputs, bounds, cancellation semantics and required capabilities.
7. Extension Host: load only signed, versioned, ABI-compatible extensions in a sandbox with explicit capability grants. No arbitrary shell, dynamic imports from descriptors or unrestricted filesystem/network access.
8. Inference Protocol Host: provide standard protocol adapters and sandboxed extension adapters. Capability claims are not readiness evidence.
9. UMRMP Lifecycle: reuse signed Manifest v2 review, consent, downloader, installer, inactive Registry publication, activation, signed probes, rollback and recovery.
10. Desktop Management UI: render descriptor and plan data dynamically; distinguish discovered, verified, compatible, installable, installed, active and ready states.

## Non-negotiable invariants

- Discovery is not trust; trust is not compatibility; compatibility is not installability; installation is not activation; activation is not readiness.
- Descriptor and extension metadata are untrusted until cryptographically verified against configured trust roots.
- No descriptor-supplied arbitrary command, script, executable path, URL or environment variable is executed.
- Artifact and dependency identity must be immutable and digest-verified; publisher claims are not local verification.
- Runtime packages are installed under Runtime Storage; registry, consent, replay and operation state remain under Application State.
- Runtime registration and activation occur only through the existing UMRMP transaction/lifecycle boundaries.
- Every operation is bounded by timeout, output, disk, memory and concurrency policy and supports cancellation/recovery.
- Unsupported OS, ABI, accelerator, protocol or dependency constraints are explicit outcomes, never guessed.
- New Runtime descriptors should work without changing the core when their behavior is expressible by already implemented operations and protocols.

## Batch plan

### Batch 1 — Descriptor Contract & Runtime Catalog Foundation
- Define Descriptor v1 and strict bounded parser.
- Define trust-state separation: untrusted metadata vs verified publisher descriptor vs signed UMRMP install candidate.
- Record the code gap analysis against current discovery, source installer, static catalog, inference registry, dependency resolver, Manifest v2 lifecycle and Desktop.
- Add parser fixtures and validation.
- Current delivery: contract and parser source plus tests added; remote catalog synchronization and signature integration remain open.

### Batch 2 — Dynamic Source Connectors & Host/Dependency Resolver
- Replace static source lookup with a registry of source connector implementations and signed source metadata.
- Support bounded source metadata resolution for official GitHub releases and package registries.
- Build host capability inventory and declarative requirement evaluation.
- Resolve dependency graphs and produce deterministic install plans.
- Preserve exact source origin allowlists and immutable artifact identities.
- Acceptance: a Runtime not compiled into the app is discovered and gets a correct host-specific plan, without executing installation.

### Batch 3 — Sandboxed Extension Host & Standard Inference Protocols
- Define signed Extension package/manifest, ABI, capabilities, revocation and sandbox lifecycle.
- Implement standard inference adapters (OpenAI-compatible HTTP first; additional protocols only with real fixtures).
- Allow a trusted Extension to contribute source/installer/inference behavior without importing arbitrary code into Backend process.
- Acceptance: a Runtime with a previously unknown protocol can be supported by installing a signed Extension, without core code changes.

### Batch 4 — UMRMP Integration & Dynamic Desktop
- Bind publisher-verified Descriptor v1 plans and their exact artifact/dependency closure to a separately trust-verified signed Manifest v2 candidate. Never synthesize a Manifest or signature from Descriptor fields.
- Reuse review, consent, durable install operations, installer, inactive Registry, activation, signed probes, rollback and recovery.
- Add dynamic UI for requirements, dependencies, operation plan, extension grants and lifecycle states.
- Acceptance: install a new Runtime absent from compiled catalogs, register/activate/probe it, run a compatible model, update it and rollback it without direct Registry mutation.

**2026-11-24 source progress:** the Descriptor → trusted UMRMP candidate binding bridge and authenticated extension-review endpoint are implemented. The endpoint verifies a bounded signed descriptor set, checks registered source origins and measured host requirements, matches exact package/dependency/artifact claims to the current signed Manifest v2 catalog, then creates a normal UMRMP consent review session. Existing decision/operation/downloader/installer paths remain authoritative. Source implementation is committed; local Ruff/unit/compile validation is pending. The live llama.cpp connector still supplies no descriptor signature and Release trust configuration remains empty, so live admission is not enabled. Batch 4 acceptance remains OPEN.

## Acceptance matrix

| Capability | Required proof |
|---|---|
| Dynamic discovery | Runtime identity and descriptor supplied by trusted catalog, not a compiled list |
| Dynamic requirements | Unknown requirement values evaluated from descriptor against host inventory |
| Dynamic dependencies | Dependency closure and conflicts resolved deterministically |
| Dynamic installation | Reviewable plan and bounded allowlisted operations; no shell fallback |
| Dynamic adapter | Standard protocol or separately signed sandboxed Extension |
| Managed lifecycle | Signed Manifest v2 candidate and existing UMRMP path |
| Readiness | Signed runtime probes plus model-specific inference smoke test |
| Extensibility | New Runtime accepted without modifying core source catalogs |

## Dependencies and blockers

Production managed installation remains blocked until real trust roots, signed descriptor/catalog, signed Manifest v2 package, artifact hosting/digests, dependency closure and signed probe policies are provisioned. The empty Release acquisition configuration is not a trust root. No signing material or production values are generated by this roadmap.

See docs/protocols/RUNTIME_EXTENSION_CONTRACT.md and docs/roadmap/RUNTIME_EXTENSION_GAP_ANALYSIS.md.


## Implementation status update — 2026-11-24

- Batch 1 Descriptor v1 parser: developer-reported focused validation PASS (13/13 tests, Ruff, compileall).
- Batch 2 source registry and host/dependency planning primitives: source committed; local validation pending.
- Batch 2 now includes the first trusted-core network connector: official llama.cpp GitHub Releases → Descriptor v1. The connector is read-only and unverified; no third-party connector loading is enabled. Other official sources and descriptor publisher-signature admission remain open.

 
## Implementation status update — 2026-11-24

- Batch 1 Descriptor v1 parser: focused local validation PASS (13/13 tests; targeted Ruff and compileall).
- Batch 2 dynamic source registry and host/dependency planning: focused local validation PASS (combined 24/24 tests; targeted Ruff and compileall).
- Batch 3 source foundations are now committed: signed Extension manifest/package admission, publisher-bound Ed25519 trust, extension/key revocation checks, capability grant validation, a fail-closed sandbox dispatch contract, and a bounded OpenAI-compatible HTTP adapter. Local validation is pending. A concrete WASM sandbox engine, durable consent-backed grants, runtime registry dispatch integration and real sandbox tests remain required before Batch 3 acceptance.

 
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

**Still open before Batch 3 acceptance:** integrate a concrete maintained WASM runtime with enforceable fuel/memory/time limits and no WASI filesystem/network/process capabilities; persist consent-backed capability grants and extension revocations; connect extension identity and protocol dispatch to the runtime registry/adapter lifecycle; add real sandbox integration tests. Batch 4 descriptor-to-Manifest-v2 mapping and managed lifecycle remain separate. No local validation PASS is claimed.


## 2026-11-24 — Batch 3 focused validation status

- Signed Extension admission and bounded OpenAI-compatible protocol host source: focused local Ruff **PASS**, unit tests **18/18 PASS**, targeted compileall completed without diagnostics (developer-reported on corrective commit `5fb1bc04f8cbc4d77da3c8216c1f3c79838dde13`).
- This closes the focused source-validation gate only; **Batch 3 is not accepted**.
- Remaining Batch 3 acceptance: integrate a concrete maintained WASM engine with enforceable memory/fuel/time limits and no filesystem/network/process/WASI capabilities; persist consent-backed capability grants and extension revocations; integrate extension identity and protocol dispatch with the runtime registry/adapter lifecycle; add real sandbox integration tests.
- Batch 4 descriptor-to-signed-Manifest-v2 mapping and managed lifecycle remain not started by this validation checkpoint.


## 2026-11-24 — Concrete Wasmtime sandbox implementation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a Wasmtime-backed sandbox adapter with zero imported host APIs/WASI, fresh Store/Instance per invocation, bounded memory/tables/instances, fuel accounting and epoch interruption.
- Defined Extension ABI v1 (`memory`, `alloc(i32)->i32`, `invoke(i32,i32)->i64`) with host-side pointer, output-size and function-signature checks.
- Added real-WASM integration tests for signed-host dispatch, successful execution, forbidden WASI import, invalid ABI, output bounds and fuel exhaustion.
- Added the pinned `wasmtime==51.0.0` dependency.
- Local Ruff, focused unit tests and compileall are pending. This source slice does not close durable consent/revocation, runtime-registry dispatch, separate OS-process isolation or Batch 4 Manifest v2 mapping.


## 2026-11-24 — Batch 3 Wasmtime sandbox focused validation update

- Concrete Wasmtime sandbox source is now locally validated: targeted Ruff PASS; combined Extension Host and Wasmtime sandbox tests **29/29 PASS**; targeted compileall completed without diagnostics; pinned Wasmtime 51.0.0 installation succeeded (developer-reported).
- The epoch watchdog regression test explicitly triggers the watchdog to avoid nondeterministic competition with fuel exhaustion.
- The validation closes the focused sandbox/host source gate only. Batch 3 remains OPEN pending durable consent-backed grants/revocations and runtime-registry/protocol dispatch integration. The sandbox provides WASM capability isolation inside the Backend process, not separate OS-process/kernel isolation. Batch 4 signed Manifest v2 mapping and managed lifecycle remain separate.


## 2026-11-24 — Batch 3 durable authorization and Runtime dispatch source update

Source now adds a bounded durable Extension state store, exact-package consent records, permanent Extension-ID and package-scoped capability revocation tombstones, exact Runtime Registry bindings, and an Extension protocol dispatcher. Dispatch requires the exact managed Runtime version/target to be active, reloads durable grants, re-verifies the signed manifest and module digest, and invokes the existing sandbox host. The application-owned inference adapter registry now accepts explicitly composed protocol dispatchers.

The state store shares the managed Runtime cross-process lock and uses private atomic file publication. It does not store Extension binaries or provision trust. The dispatcher is not automatically enabled at FastAPI startup. The explicit main.configure_runtime_extension_protocol_dispatch(extension_host=...) hook composes it from the existing ManagedInferenceStorage root; release composition must supply a Host built from real Extension trust configuration. No HTTP consent UI/API or Batch 4 descriptor-to-Manifest-v2 integration is included.

Source commits: 47882611dc7bf0bab1cc4572f20c4fec398cdde2, cd415134a16fc470930e2f511a0b5c7ab2998c24 and 05fc6cadf5f876a7b6a6a9481ac33927a65acac7. Developer-local Ruff, focused tests and compileall are pending. Batch 3 remains OPEN until those checks pass and the app-composition path is connected and validated. Batch 4 remains separate.


## 2026-11-24 — Durable Extension authorization and Runtime dispatch validation checkpoint

The durable consent/grant/revocation store, exact Extension package identity binding (including publisher signing-key ID), managed Runtime Registry check, inference protocol dispatcher registration and explicit FastAPI composition hook have passed focused developer-local validation on `c707ebf60131ee93dae7fb84655d972ca19b6639`: Ruff PASS, combined focused suites **45/45 PASS**, targeted compileall without diagnostics. This closes the focused source-validation gate for this slice, not all of Batch 3. Remaining work includes release-owned Extension trust configuration, user-facing consent workflow, signed descriptor-to-Manifest-v2 mapping, managed installation/activation integration, Desktop integration and end-to-end inference. Wasmtime provides in-process WASM capability isolation, not separate OS-process/kernel isolation.


## 2026-11-24 — Release-owned Extension trust and Desktop capability-consent source update

Implemented source path:
- Release macOS Runner reads a dedicated bounded `runtime-extension-trust-config.json` resource and injects it into the child Backend through an explicit environment handoff. Release rejects Debug trust domains. Debug accepts only a selected external config in `runtime-extension-myagent-debug-*`; caller environment is not inherited.
- Backend strictly validates trust-store keys, publisher bindings, revoked Extension IDs and trust-domain separation, then composes the pinned Wasmtime Host before the Runtime lifecycle starts.
- Added a bounded ZIP package format (manifest, detached signature, WASM module), package review API, signature/digest re-verification at decision time, short-lived one-use server-side review sessions and durable approve/decline, effective-grant listing and exact-package capability revocation through the existing Extension State Store.
- Added the authenticated Desktop package picker and capability review panel, current-grant list and per-capability revocation controls. Only `inference.custom_protocol` is grantable; capabilities without implemented host APIs are explicitly non-grantable.
- Consent remains authorization metadata only. It does not install, bind, activate or execute an Extension.

**Important Release gate:** `desktop/macos/Runner/runtime-extension-trust-config.json` is intentionally `{}`. No production key or publisher mapping was invented. The Release delivery mechanism is in source, but packaged consent remains disabled until Release/Security owners supply reviewed public-key and publisher-binding values. Debug requires a separately supplied external trust config and provisioned local app state.

Changed source includes `backend/agent/inference/runtime_extension_release.py`, `backend/agent/inference/runtime_extension_package.py`, `backend/api/runtime_extensions.py`, focused Backend tests, `main.py`, macOS Runner config reader/resource/launch handoff, Desktop service/panel and focused tests. Local Ruff, Backend unittest/compileall, Flutter tests/analyzer and Runner XCTest are pending. Batch 3 remains OPEN; Batch 4 descriptor-to-Manifest-v2 mapping and managed lifecycle remain separate.


## 2026-11-24 — Host capability mapping source slice

A pure `SystemProfile` → `HostCapabilityInventory` mapper has been committed and regression tests added. It normalizes OS/architecture aliases and carries measured RAM/storage/GPU memory in bytes and GiB. ABI and accelerator/backend must be explicit trusted inputs; the mapper does not infer them. This is not yet a live host collector, API integration, or Batch 2 acceptance. Local Ruff, unittest and compileall are pending. See `docs/history/VALIDATION_LOG.md`.


The Batch 2 source registry has been extended to support multiple trusted-core connector IDs per source kind with aggregate result limits. The first registered network implementation is the read-only llama.cpp GitHub Releases → Descriptor v1 connector; local validation remains pending.

## 2026-11-24 — Descriptor signature admission foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a bounded detached Ed25519 verifier for exact Descriptor v1 bytes. Admission requires structural parser success, an active release-owned key, an exact signing-key-to-publisher binding and a non-revoked descriptor ID. The existing Runtime Extension release trust document accepts optional descriptor-specific publisher bindings and descriptor revocations; app composition exposes the policy only when explicit bindings are provisioned. Extension package publisher bindings and Extension revocation remain separate.

This is a trust/admission primitive, not live source verification. The checked-in Release trust resource is still `{}` and the llama.cpp GitHub connector does not receive a publisher-signed descriptor envelope. Its results therefore remain unverified and non-installable. No key or publisher mapping was fabricated. Local Ruff, focused tests and compileall are pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Active Runtime Extension protocol API source update (LOCAL VALIDATION PENDING)

Added explicit authenticated Backend routes for Extension protocol binding and invocation. Binding requires a durable package-scoped `inference.custom_protocol` grant and resolves the active Runtime server-side; the dispatcher now rejects binding to an inactive or version-mismatched Runtime. Invocation re-admits the signed ZIP package, reloads durable grants, resolves the active Runtime and routes through the app-owned protocol dispatcher, which rechecks binding, revocation, signature and module digest before Wasmtime execution.

The signed package is re-supplied per request and is not persisted by this API slice. The ordinary managed GGUF generation route is unchanged; no automatic fallback or model-engine adapter is claimed. New API regression tests cover explicit binding, consent gating, active Runtime identity, dispatch routing and malformed payload rejection. Developer-local validation confirmed on 2026-11-24: Ruff clean, 62 focused tests passed, compileall and `git diff --check` clean. Batch 3 remains OPEN until a real signed package/active Runtime integration smoke test is supplied; the Release trust resource remains unprovisioned.

## 2026-11-24 — T4 Unified Discovery (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

T4 source now composes Legacy Runtime Discovery and Runtime Extension Discovery into one Desktop-consumable search/result flow. The Desktop service preserves the source-aware model context from Legacy Discovery and independently queries the measured-host Extension descriptor endpoint. Both result types are shown in one list with explicit discovery provenance.

Security/state boundaries remain intact: Extension descriptors are marked unverified and non-installable regardless of host-plan compatibility; Extension discovery failure is isolated from Legacy results; no discovery response authorizes installation. Signed descriptor admission, exact signed UMRMP candidate binding, consent, installation, activation and readiness remain downstream, separate operations.

Changed files are listed in `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`. Focused local Desktop tests, analyzer and diff-check are pending. T4 is source-implemented but not yet validation-accepted. T5 remains blocked on the separate exact trust-verified candidate binding work and must not be inferred from this merge.

## 2026-11-24 — T6 validation follow-up

The first developer-local focused Backend run reported 130 passed, 2 failed and 42 passing subtests, with one Ruff import-order finding. Corrective source changes defer Wasmtime sandbox import until Extension host composition, make the Ollama dispatch-cancellation fixture resilient to lifecycle reads, and sort imports. Local rerun is pending; this does not change T6 acceptance status. T6 remains OPEN until focused Backend/Desktop validation and the genuine signed-candidate installation/activation/recovery/model-inference smoke evidence are complete.

## 2026-11-24 — T6 Backend validation milestone

Developer-local focused Backend validation is PASS: 132 pytest tests, 42 subtests, Ruff, compileall and git diff --check all passed. Desktop validation is the next pending gate. T6 remains operationally OPEN until genuine signed-candidate installation, activation/probes, restart recovery and real managed-adapter model inference are demonstrated.


## 2026-11-24 — T6 focused validation complete; operational acceptance open

**Focused validation:** PASS on source HEAD `191ebc2d66988406fb8856993200982fbb8ad9fb`. Developer-reported Backend evidence: 132 tests + 42 subtests passed, Ruff passed, and compileall/diff-check completed without diagnostics. Developer-reported Desktop evidence: 118 focused Flutter tests passed; targeted analyzer completed with 79 info-level findings and no warning/error diagnostics; diff-check completed without diagnostics. Dart formatting was not run and is not an acceptance gate.

**T6 status:** source wiring and focused Backend/Desktop validation are complete. Operational acceptance remains OPEN pending genuine signed Development Candidate and provisioned replay checkpoint, actual UMRP installation, activation and signed probes, Backend restart/startup recovery, and real inference from a real model artifact through the active managed adapter. No mocked trust material or fallback path may satisfy these gates.
