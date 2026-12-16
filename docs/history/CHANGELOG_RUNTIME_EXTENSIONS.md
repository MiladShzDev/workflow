## 2026-11-24 — Durable Extension consent/revocation and Runtime protocol dispatch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added runtime_extension_runtime.py: bounded durable consent events, exact package identity grants including the publisher signing-key ID, permanent Extension-ID revocation tombstones, and exact installed Runtime binding records under Application State Root.
- Consent is bound to Extension ID/version/publisher/module SHA-256. The latest decision for the exact package identity determines the effective capability set; decline clears it. Individual capability revocations are durable package-scoped tombstones and cannot be re-granted for the same package identity.
- Added an Extension protocol dispatcher that requires an exact installed Runtime Registry identity and exact active version/target, then re-verifies signed manifest, publisher signature and module digest before Wasmtime invocation.
- Added explicit protocol dispatcher registration and dispatch methods to ManagedRuntimeInferenceAdapterRegistry; dispatchers remain trusted application-composition objects and cannot be injected by model metadata.
- Added runtime_extension_composition.py and main.configure_runtime_extension_protocol_dispatch(...), an explicit pre-startup composition hook using the existing managed storage root. No default Extension trust configuration is invented or enabled.
- Durable writes reuse the managed Runtime cross-process lock, private temporary files, atomic replace and fsync. Revocation is a permanent tombstone; it blocks future dispatches but does not forcibly terminate an in-flight guest invocation.
- No module bytes, secrets, arbitrary paths, HTTP consent endpoint, automatic FastAPI startup wiring or Manifest v2 mapping were added.
- Source commits: 47882611dc7bf0bab1cc4572f20c4fec398cdde2, cd415134a16fc470930e2f511a0b5c7ab2998c24 and 05fc6cadf5f876a7b6a6a9481ac33927a65acac7.
- Local Ruff, focused tests and compileall are pending. Batch 3 remains OPEN.

# Runtime Extension Platform — Change History

## 2026-11-24 — ADR-111 and Descriptor v1 foundation

- Recorded the Universal Runtime Extension & Management Platform direction; the four approved Runtime engines are examples, not a fixed catalog.
- Audited current discovery, Homebrew installation, static Runtime source catalog, inference adapter registry, Manifest v2 dependency resolver, signed lifecycle and Desktop integration.
- Added the Runtime Extension Descriptor v1 contract and strict bounded JSON parser.
- Added parser regression tests for unknown fields, duplicate keys, unsupported operations, HTTPS origin validation, target/artifact binding, digest/size bounds and capability requirements.
- No remote descriptor registry, signature verification, host/dependency resolver, plugin sandbox, UMRMP descriptor mapping or dynamic Desktop integration is claimed.
- Local validation pending; see docs/roadmap/RUNTIME_EXTENSION_GAP_ANALYSIS.md.

 
## Batch 1 validation and Batch 2 — Dynamic source registry and host/dependency planning

- Developer-reported Descriptor v1 Batch 1 validation passed: 13/13 tests, targeted Ruff passed, and targeted compileall completed without diagnostics.
- Added a Runtime-ID-independent registry for explicitly injected trusted-core source connectors, with bounded registration, query and result limits, source-kind binding and HTTPS origin allowlists.
- Added explicit unverified/not-assessed discovery states; descriptor metadata does not confer trust or install authority.
- Added host capability and target matching, requirement evaluation, exact required dependency resolution, optional dependency warnings, cycle detection and deterministic dependency-first plans.
- No production network connector, signature verifier, installer, Manifest v2 bridge, extension loader or Desktop path is enabled by Batch 2.
- Batch 2 local validation is pending. No PASS is claimed.

 
## Batch 2 — Dynamic source registry and host/dependency planning — validation PASS

- Developer-reported local validation: targeted Ruff **PASS** (`All checks passed!`); combined focused unit suite **24/24 PASS**; targeted compileall completed without diagnostics.
- The validation covers Descriptor v1 and Runtime resolution modules/tests only. It is not evidence of production source networking, signature verification, signed Extension loading, artifact download, Manifest v2 integration, managed installation, activation, readiness or end-to-end inference.
- Batch 2 source and focused validation are complete. Proceed to Batch 3: signed sandboxed Extension Host and standard inference protocol host.

 
## Batch 3 — Signed Extension admission and standard inference protocol source

- Added strict bounded Extension Manifest v1 parsing with duplicate-key rejection, ABI/capability validation and immutable typed records.
- Added publisher-bound Ed25519 verification using the existing release-owned trust-store format under a dedicated `runtime-extension-*` trust domain; active key revocation and explicit extension-ID revocation fail closed.
- Added bounded raw WebAssembly module admission with exact size and SHA-256 verification. Signature/admission never executes code.
- Added a fail-closed sandbox dispatch boundary requiring no filesystem/network/process/environment and bounded memory/fuel guarantees. No concrete WASM runtime is shipped in this slice; execution remains unavailable unless a reviewed sandbox implementation is injected.
- Added an OpenAI-compatible Chat Completions adapter with exact origin allowlisting, loopback-only HTTP, disabled redirects/ambient proxies and bounded inputs, timeout and response.
- Added focused unit tests and the protocol contract. Local Ruff, unittest and compileall validation are pending.
- Remaining Batch 3 gates: concrete sandbox engine and real isolation tests, durable consent-backed grants/revocations, and runtime registry/adapter dispatch integration.


## Batch 3 validation-feedback corrections (SOURCE FIX COMMITTED; REVALIDATION PENDING)

- Developer-local validation identified two misplaced Extension admission regression tests under the OpenAI protocol test class; moved them into `RuntimeExtensionHostTests`, where their fixture state is initialized.
- Applied Ruff SIM117 by combining the HTTP client and streaming response async context managers into one parenthesized `async with` statement.
- No behavior or acceptance scope was expanded. Re-run targeted Ruff, the focused unittest module and compileall on the corrective HEAD. Batch 3 remains unaccepted pending local validation and the documented concrete sandbox/lifecycle integration gates.


## Batch 3 — focused local validation PASS (2026-11-24)

- Developer-reported targeted Ruff passed for the Extension Host, OpenAI-compatible protocol adapter and focused test module.
- `tests.test_runtime_extension_host`: **18/18 PASS**.
- Targeted compileall for both implementation modules completed without diagnostics.
- This closes the focused source lint/unit/compile gate only. Batch 3 remains OPEN until a concrete maintained WASM sandbox with enforceable isolation and real integration tests, durable consent-backed capability grants/revocations, and runtime-registry/protocol dispatch integration are implemented and validated. Batch 4 remains separate.


## Batch 3 follow-up — concrete Wasmtime sandbox source (LOCAL VALIDATION PENDING)

- Added the pinned Wasmtime 51.0.0 Python runtime and a no-import/no-WASI sandbox adapter.
- Enforced per-invocation Store memory/table/instance limits, fuel and epoch interruption.
- Defined and validated Extension ABI v1; input/output pointer ranges and output size are checked.
- Added real-WASM integration tests, including signed Extension Host dispatch, forbidden WASI imports and fuel exhaustion.
- Local validation is pending. Persistent consent/revocation and runtime-registry dispatch remain open; this is not full Batch 3 acceptance.


## Batch 3 follow-up — Wasmtime sandbox focused local validation PASS (2026-11-24)

- Developer-reported installation of pinned `wasmtime==51.0.0` succeeded.
- Targeted Ruff passed for the Extension Host, Wasmtime sandbox, OpenAI-compatible protocol adapter and both focused test modules.
- Combined `tests.test_runtime_extension_host tests.test_runtime_wasmtime_sandbox`: **29/29 PASS**.
- Targeted compileall completed without diagnostics.
- The epoch-timeout regression test deterministically triggers the watchdog; this validates timeout error mapping without relying on CPU-speed-dependent timing.
- This is focused Backend validation, not complete Batch 3 acceptance. Separate OS-process isolation, durable consent-backed grants/revocations and runtime-registry/protocol dispatch integration remain open; Batch 4 Manifest v2 mapping remains separate.


## Batch 3 follow-up — durable authorization and Runtime Registry dispatch focused validation PASS (2026-11-24)

- Developer-reported Ruff passed for `runtime_extension_runtime.py`, `runtime_extension_composition.py`, `runtime_inference_adapters.py`, `main.py` and the two focused test modules.
- Combined `tests.test_runtime_extension_runtime tests.test_runtime_inference_adapters tests.test_runtime_extension_host tests.test_runtime_wasmtime_sandbox`: **45/45 PASS**.
- Targeted compileall completed without diagnostics.
- Local validation was performed after fast-forwarding to source commit `c707ebf60131ee93dae7fb84655d972ca19b6639`.
- The focused durable authorization/registry/dispatch gate is closed. Batch 3 remains OPEN for release-owned trust provisioning, user-facing consent workflow, signed descriptor-to-Manifest-v2 mapping, managed installation/activation integration and broader end-to-end acceptance. Wasmtime remains in-process WASM isolation, not separate OS-process isolation.


## Batch 3 follow-up — Release-owned trust and Desktop capability-consent source (LOCAL VALIDATION PENDING)

- Added strict Extension release trust configuration parsing with separate publisher-key binding, revoked Extension IDs and Release/Debug trust-domain isolation.
- Added the macOS Runner bundle-resource handoff. Release reads only the dedicated app-bundle resource; Debug reads only an explicit external Development config. The checked-in resource is intentionally empty and no production public keys/publisher values are fabricated.
- Added a bounded ZIP package container, authenticated review/decision API, server-owned one-use review sessions, signature/module digest re-verification and durable package-scoped approve/decline, effective-grant listing and exact-identity per-capability revocation.
- Added the Desktop Signed Runtime Extensions panel with explicit identity acknowledgement, capability selection, current-grant listing and per-capability revocation. Only `inference.custom_protocol` is currently grantable; capabilities without host API implementations remain disabled.
- Consent does not install, bind, activate or execute an Extension. Runtime Registry and dispatch checks remain separate.
- Backend, Desktop and macOS Runner local validation are pending. See `docs/protocols/RUNTIME_EXTENSION_CONSENT_CONTRACT.md`.
