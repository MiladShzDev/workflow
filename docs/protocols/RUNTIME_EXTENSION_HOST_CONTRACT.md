## Live Host-backed Descriptor Discovery API — focused Backend validation PASS

The Backend composes a read-only `GET /api/v1/runtime-extensions/discovery` route. It runs the existing local `SystemProfiler`, resolves the exact platform target only where the platform detector has explicit evidence, maps measured facts through `build_host_capability_inventory()`, queries the app-owned `RuntimeSourceConnectorRegistry`, and evaluates descriptor target/dependency/requirement plans with `compile_runtime_install_plan()`.

The authenticated route runs blocking profiling/connector work in a worker thread. Its response separates compatibility from trust and installability: discovered records remain `unverified`, `installable=false`, and installation authorization is always false. The app exposes a pre-startup registration hook for trusted-core source connectors. Registry identity is `(source_kind, connector_id)`, so multiple app-owned connectors can share a protocol family such as `github_release`; result limits are enforced across connectors selected for that source kind.

The default registry now includes `OfficialLlamaCppRuntimeExtensionConnector`, pinned to the single `ggml-org/llama.cpp` entry in `runtime_source_catalog.json`. It fetches only the latest stable release from the exact GitHub API URL, disables ambient proxies and redirects, bounds the response, rejects duplicate JSON keys, validates the release identity and asset host/path, and emits Descriptor v1 records only for archive assets carrying a valid SHA-256 value reported by the upstream API. Target matching remains conservative: accelerator assets are not re-labelled as CPU assets. A missing upstream digest means the asset is omitted rather than assigned a synthetic digest.

The emitted digest is still an upstream assertion, not locally verified artifact integrity or a publisher signature. Connector output remains `unverified`, read-only and non-installable. The catalog still contains only the one llama.cpp source; Ollama, whisper.cpp, OpenVINO, MLX-LM and other sources are not included in this connector batch.

The preceding Host Collector → Discovery → Resolver slice passed developer-reported focused validation (Ruff, 30/30 tests, compileall). The new official connector source and tests are committed but local validation is pending. This batch does not implement descriptor signature/publisher verification, signed catalog admission, UMRMP Manifest v2 conversion or installation.

---

# Runtime Extension Host & OpenAI Protocol Contract — Batch 3

**Status:** Source implementation committed; developer-local validation pending. The extension execution boundary is fail-closed unless a trusted application-owned sandbox implementation is supplied.

## Signed extension package v1

An extension package consists of exact manifest bytes, a detached Ed25519 signature envelope, and one raw WebAssembly module. The manifest is bounded to 64 KiB and contains schema version, Extension identity/version, publisher identity, Extension ABI, module size/SHA-256, declared capabilities, and an optional signed `model_adapter` declaration. Existing manifests without this field remain valid. When `inference.model_adapter` is requested, the signed declaration is mandatory and must contain exactly the `abi`, `supported_formats` and `supported_tasks` fields; the ABI is `myagent-model-adapter/1`, and both lists are bounded to 1–8 unique lowercase tokens. The module is bounded to 64 MiB and must begin with the WebAssembly v1 magic/version header.

The signature covers the exact manifest bytes. The signing key must be active in a release-owned `RuntimeManifestTrustStore`, its trust domain must begin with `runtime-extension-`, and the configured key-to-publisher binding must match the manifest publisher. Existing revoked-key handling is reused: revoked keys are absent from active trusted keys.

## Capability grants and sandbox boundary

Declared capabilities are restricted to:
- `inference.custom_protocol`
- `inference.model_adapter`
- `source.metadata_read`
- `installer.plan_contribute`

Admission verifies signature, publisher binding, module digest/size/format, ABI and the explicit grant subset. Admission is not execution authorization. Runtime execution requires an app-owned sandbox implementation that declares and enforces all of: no filesystem, no network, no subprocess, no environment access, bounded memory and bounded fuel. Missing or incomplete isolation fails closed. Input/output and resource policies are bounded. No in-process Python import, arbitrary shell, host path, environment inheritance or implicit network grant exists.

**Current implementation:** the pinned Wasmtime 51.0.0 backend enforces the WASM isolation profile described below. The Extension Host itself remains stateless: durable user consent, revocation and Runtime/protocol bindings are owned by runtime_extension_runtime.py. The test-double sandbox validates dispatch wiring only; real WASM isolation evidence is provided by the Wasmtime integration suite.

## OpenAI-compatible inference protocol

The core adapter sends a bounded non-streaming Chat Completions request to the fixed `/v1/chat/completions` path. Origins must be explicitly allowlisted. Plain HTTP is accepted only for loopback endpoints; redirects and ambient proxy environment are disabled. Prompt, token count, timeout and response size are bounded. No credentials are sourced from descriptors or environment.

## Trust and lifecycle boundaries

- A descriptor or extension manifest is untrusted until exact-byte signature verification succeeds.
- Extension signature trust is publisher-bound and separate from Runtime Manifest v2 signing/replay state.
- Capability grants are explicit inputs and must be derived from user-reviewed consent by the caller.
- The Extension Host does not provision trust roots, fetch modules, map descriptors to Manifest v2, install packages, activate runtimes, or assert readiness. Durable Extension consent/revocation and protocol bindings are stored separately by RuntimeExtensionStateStore.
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
- The dispatcher does not provision or activate a Runtime. It requires an exact installed Runtime Registry record and dispatches only when that exact version/target is active. UMRMP descriptor-to-Manifest-v2 mapping remains separate.


### Bounded concurrency

The adapter uses an instance-local asynchronous semaphore with a default maximum of two active guest workers (configurable from one through eight). A cancelled caller waits for its bounded native worker to finish before releasing the slot; guest execution remains bounded by fuel and epoch interruption. This prevents request concurrency from creating an unbounded number of simultaneous Wasmtime Engines/Stores.


## Durable Extension authorization and Runtime protocol dispatch

RuntimeExtensionStateStore persists a bounded schema-v1 state document at runtime-extensions.json under the existing Application State Root. The store requires that root to pre-exist, rejects symlinks/duplicate JSON keys/unknown schema fields, uses the existing cross-process managed-runtime lock, publishes through a private temporary file plus atomic replace, and fsyncs the file and directory. It never stores module bytes, signing secrets or arbitrary paths.

A consent event is bound to the exact Extension ID, version, publisher, signing-key ID and module SHA-256. It records an explicit approved/declined decision, a unique consent ID, timestamp and the exact capability subset. The most recent decision for that exact package identity determines the effective grant. A different version, publisher or module digest receives no grant. A declined event clears the effective grant for that identity.

Extension revocation is a durable, permanent tombstone keyed by Extension ID. It blocks subsequent consent, binding and dispatch, including after process restart. A separate capability-revocation tombstone is bound to exact Extension ID/version/publisher/signing-key ID/module digest/capability; it subtracts only that capability from effective grants and prevents that exact package identity from re-granting it. Schema v1 intentionally has no un-revoke operation for either revocation type. Existing in-flight guest execution is not forcibly interrupted by a revocation; revocation prevents subsequent dispatches.

RuntimeExtensionProtocolDispatcher binds a verified Extension to an exact installed Runtime ID/version/target and a trusted application-composed protocol ID. Binding requires persisted inference.custom_protocol consent. Dispatch resolves the exact active record from ManagedRuntimeRegistry, checks the persistent binding and revocation state, re-parses the signed manifest, compares all bound identity fields, obtains grants from durable consent, and re-runs publisher signature/module digest admission before invoking the Wasmtime-backed host. The caller cannot pass a grant set.

The dispatcher is registered through ManagedRuntimeInferenceAdapterRegistry.register_protocol_dispatcher() and invoked through dispatch_protocol(). Dispatcher objects are trusted application-composition dependencies; descriptors and model metadata cannot register code. The API composition hook is main.configure_runtime_extension_protocol_dispatch(extension_host=...), which resolves the existing ManagedInferenceStorage root and registers the dispatcher before lifespan startup. The caller must provide a RuntimeExtensionHost built from release-owned Extension trust configuration; no trust root is invented or auto-enabled. No HTTP consent endpoint or automatic Extension enablement is introduced by this slice.

The state file is authorization metadata, not the UMRMP Runtime Registry itself. It references exact Runtime Registry identities and never marks a Runtime installed, active or ready.

Release-owned Extension trust is loaded from the signed macOS app-bundle resource `runtime-extension-trust-config.json` and passed to Backend through the Runner-owned `MYAGENT_RUNTIME_EXTENSION_TRUST_CONFIG` environment handoff. Debug uses only an explicitly selected external config in the isolated `runtime-extension-myagent-debug-` trust domain. The checked-in Release resource is deliberately empty (`{}`), so production trust and consent remain disabled until reviewed public-key/publisher values are supplied by Release/Security owners. No private key is shipped.

The authenticated `/api/v1/runtime-extensions/consent` API and Desktop Signed Runtime Extensions panel now support bounded ZIP package review, signature/digest verification, explicit capability selection, approve/decline, effective-grant listing, per-capability revocation and durable package-scoped consent. The package review session is server-owned, one-use and short-lived; decision requests contain only the review ID, selected capability IDs and explicit identity acknowledgement. The current build grants only `inference.custom_protocol`; metadata-read and installer-plan capabilities remain non-grantable because their host APIs are not implemented. Consent does not install, bind, activate or execute the Extension.

See `docs/protocols/RUNTIME_EXTENSION_CONSENT_CONTRACT.md` for the package, trust-config, API, limits and validation contract. Batch 4 descriptor/Manifest v2 mapping and managed lifecycle remain separate.

## Signed Runtime Descriptor v1 admission

Descriptor trust uses the release-owned Runtime Extension trust domain and detached Ed25519 signatures. The signed input is the exact UTF-8 byte sequence of the complete Descriptor v1 JSON document; implementations must not parse and re-serialize before verification. The detached envelope is bounded to 16 KiB and has exactly `algorithm`, `key_id` and `signature`; algorithm is `Ed25519`, key IDs are release-trusted, and signatures use canonical unpadded base64url encoding of a 64-byte Ed25519 signature.

The verifier first applies the existing strict Descriptor v1 parser (512 KiB maximum, duplicate-key rejection and schema validation), then checks descriptor-ID revocation and the exact signing-key-to-`publisher_id` binding from release configuration, and finally verifies the signature over the original bytes. Successful admission returns the parsed immutable descriptor, signing-key ID and SHA-256 fingerprint of the signed descriptor bytes. Structural parsing alone never returns a verified object.

The existing `runtime-extension-trust-config.json` schema accepts two optional fields:
- `descriptor_publisher_by_key_id`: a non-empty map is required before descriptor verification can be enabled; every key must be active in the same release trust store and every value is the exact publisher ID allowed for Descriptor v1.
- `revoked_descriptor_ids`: unique descriptor IDs denied even when their signature is otherwise valid.

These descriptor bindings are independent of the Extension package publisher map and Extension-ID revocation list. Missing descriptor bindings leave descriptor admission unprovisioned. The checked-in Release trust resource remains `{}`; no publisher key or identity is fabricated. Consequently the official llama.cpp GitHub connector still emits `unverified` discovery records: GitHub's API-reported artifact digest is not a descriptor signature, and no upstream descriptor signature is currently supplied by that connector. This implementation adds the cryptographic admission primitive and release-policy composition, not a claim that live upstream discovery is now verified.

Validation from `backend/` (developer-local; pending):
```bash
ruff check agent/inference/runtime_extension_descriptor_trust.py agent/inference/runtime_extension_release.py main.py tests/test_runtime_extension_descriptor_trust.py tests/test_runtime_extension_release.py
python -m unittest tests.test_runtime_extension_descriptor_trust tests.test_runtime_extension_release tests.test_runtime_extension_contract tests.test_runtime_extension_official_sources
python -m compileall -q agent/inference/runtime_extension_descriptor_trust.py agent/inference/runtime_extension_release.py main.py tests/test_runtime_extension_descriptor_trust.py tests/test_runtime_extension_release.py
```

## Descriptor plan → trusted UMRMP v2 candidate binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The bridge deliberately does **not** synthesize a Runtime Manifest v2 from Descriptor v1. Descriptor v1 does not carry all Manifest v2 security policy fields (including unpacked archive limits, entrypoint, resource limits, app-version policy and signed probe policy), and it cannot mint the release-owned Manifest signature. Those fields must come from the independently signed Manifest v2.

The authenticated endpoint `POST /api/v1/native-inference/runtime-consent/extension-review` accepts:
- `root_descriptor_id`;
- a bounded set of Descriptor v1 payloads, each as canonical unpadded base64url `payload_base64url` plus detached `signature` envelope (`algorithm`, `key_id`, `signature`).

Admission verifies every descriptor using the configured release-owned descriptor policy, checks each descriptor source kind/origin and any connector-pinned repository against an app-owned registered connector, rejects duplicate descriptor/runtime identities, and caps the descriptor set at 32 records / 4 MiB decoded total / 512 KiB per descriptor. The measured-host Requirement Resolver compiles the exact dependency plan.

`RuntimeExtensionUMRMPBridge` then resolves the current trust-verified Manifest v2 catalog and requires one exact root candidate. It binds every required dependency package to its verified descriptor and checks exact runtime/version, target, dependency metadata, source repository, artifact URL, upstream-declared SHA-256, size and supported archive media type. Only the existing `archive-installer.v1` operation sequence (`download_artifact`, `verify_sha256`, `extract_archive`, `register_runtime`) is admitted. Complete signed review metadata and signed probe policies are mandatory. Any mismatch or missing trust/catalog/replay state fails closed.

A successful response creates a normal server-owned `RuntimeConsentReview` session. The existing `POST /api/v1/native-inference/runtime-consent/decisions` endpoint performs fresh candidate resolution and durable one-time consent; approval invokes the existing install-operation manager and `RuntimeManifestV2Installer`. Review itself never downloads, installs, activates or executes a Runtime. Installed packages are published inactive as defined by the UMRMP contract.

Descriptor Publisher trust and Manifest trust remain separate cryptographic decisions. This bridge establishes exact package/closure agreement; it does not assert that the two trust domains represent the same legal publisher.

**Current release limitation:** the default llama.cpp connector still emits no signed descriptor envelope and the checked-in Release trust configuration remains `{}`. Therefore live upstream records remain unverified/non-installable, and this endpoint returns unavailable until a release-owned descriptor policy is provisioned and signed descriptors are supplied. No keys, signatures, manifests or missing installer metadata are fabricated.

Focused Backend validation is pending. Exact Ruff, unittest and compileall commands are recorded in `docs/history/VALIDATION_LOG.md`.

## Active Runtime protocol binding and invocation API

The authenticated local Desktop API now exposes two explicit operations:

- `POST /api/v1/runtime-extensions/bindings`: accepts the signed ZIP package and a bounded protocol ID. The Backend re-admits the package, requires the exact package-scoped durable `inference.custom_protocol` grant, resolves the currently active Runtime from the managed activation controller, and persists an immutable binding for that exact Runtime ID/version/target. The dispatcher independently requires that exact Runtime to be active when creating the binding.
- `POST /api/v1/runtime-extensions/dispatch`: accepts the signed ZIP package, protocol ID and a bounded base64 input payload. The Backend re-admits the package against current trust and durable grants, resolves the current active Runtime, then routes only through `ManagedRuntimeInferenceAdapterRegistry.dispatch_protocol("extension", ...)`. The dispatcher rechecks the durable binding, active Runtime identity, revocation, publisher signature and module digest before Wasmtime invocation.

Both routes are local-client authenticated. The request cannot select a Runtime ID, target, executable, grant set or module path. The ZIP package is re-supplied on each call; it is not persisted by these endpoints. This deliberately bounded first invocation surface avoids introducing a new package installation/storage lifecycle. The API is a protocol-extension execution boundary, not a claim that the Extension itself is a native model engine or that an inference-ready Runtime exists. The standard managed GGUF generation route remains unchanged and does not silently fall back to Extension dispatch.

Limits: the existing 65 MiB package archive cap remains in force; protocol input is capped at 256 KiB; protocol ID is a strict lowercase token. Unknown fields, duplicate JSON keys, malformed/non-canonical base64, missing consent, missing dispatcher, inactive Runtime and identity drift fail closed. Binding is a separate explicit operation; dispatch never creates a binding implicitly.


## Signed model-adapter declaration — initial slice

`inference.model_adapter` is a distinct capability and is not an alias for `inference.custom_protocol`. Its signed manifest declaration advertises an adapter ABI and supported model formats/tasks. The Backend verifies that the declaration is present if and only if the capability is requested, rejects null/unknown/duplicate/malformed declarations, and exposes the verified support matrix during consent review. The declaration, explicit consent and typed binding were the first source slice. Package-store-backed binding, lifecycle lease, host-mediated prepare/finalize execution and `generate-managed` integration are now source-implemented; developer-local validation and operational smoke evidence remain pending.


## Durable typed model-adapter binding — first implementation slice

The existing `RuntimeExtensionStateStore` owns model-adapter binding persistence; no parallel registry or state store is introduced. Its schema-v2 document adds a bounded `model_adapter_bindings` collection distinct from protocol `bindings`. Existing schema-v1 documents are accepted through a read-time migration that preserves their consent, revocation and protocol-binding records and initializes the new collection empty. A subsequent state write publishes schema v2 atomically; older binaries that do not understand schema v2 must fail closed rather than discard the new records.

Each typed binding contains the exact Runtime ID/version/target/`candidate_fingerprint`, Extension ID/version/publisher/signing-key ID/module SHA-256, immutable ZIP package SHA-256, ABI, model format and task. A binding is accepted only when the supplied Runtime record is active and matches the full candidate identity, the verified Extension's signed declaration supports the ABI/format/task, the package digest is a valid SHA-256, and the durable effective grant includes `inference.model_adapter`. Capability and Extension revocations therefore block new bindings. The binding lookup key is Runtime candidate + model format + task; conflicting Extension identities for that key are rejected.

This implementation slice provides the typed durable state primitive only. It does not expose an API endpoint or claim that a package digest has been loaded/re-admitted; callers must obtain that digest from the existing immutable package store in the later binding API. Execution-time signature/revocation revalidation, lifecycle lease, two-phase WASM invocation and managed generation integration remain mandatory before execution is enabled.


## Managed model-adapter ABI — ADR-119 (accepted design; implementation pending)

The signed `inference.model_adapter` capability is a constrained pre/post-processing adapter around an existing trusted app-owned `ManagedRuntimeInferenceAdapter`. It is not a native Runtime driver and cannot read model files, select an executable, launch a process or add a new Runtime engine. A Runtime without a trusted app-owned generation driver remains unsupported.

### Invocation envelope

The host calls the existing no-import WASM `invoke(i32, i32) -> i64` ABI twice. Each call is a separate sandbox execution with a fresh Engine/Store/Instance. No host imports, WASI, filesystem, network, process, environment or shared guest memory are introduced.

Both inputs are UTF-8 JSON objects with exact fields:

- Common: `schema_version: 1`, `abi: "myagent-model-adapter/1"`, `phase: "prepare" | "finalize"`.
- Prepare input: `model_format`, `task`, `prompt`, `generation_options`, and `runtime` containing only `runtime_id`, `version`, `target` and `candidate_fingerprint`. No model ID, path, executable, file descriptor, secret or process argument is supplied.
- Prepare output: `schema_version: 1`, `phase: "prepare"`, `prompt`, `generation_options`. The output is a proposal, not authority. The host rejects unknown fields and validates every option against the original caller request, trusted driver's option schema and hard limits. It must not permit a guest to raise a caller-supplied limit or alter model/Runtime identity, format or task.
- Finalize input: `schema_version: 1`, `abi`, `phase: "finalize"`, `model_format`, `task`, `generated_text`, and the same non-sensitive Runtime identity metadata. Engine-owned usage/status metadata is not exposed unless a later ABI version explicitly defines a bounded, non-sensitive field.
- Finalize output: `schema_version: 1`, `phase: "finalize"`, `response`. Only response text is guest-editable; status, token counts, timings, model and Runtime identity remain host-owned.

The existing sandbox policy remains the upper bound: input payload at most 256 KiB and output at most 1 MiB, with the configured fuel, memory, execution-time and concurrency limits. The model-adapter contract must apply stricter field-specific limits where appropriate (including prompt and response bounds) and a single overall deadline across both guest calls and native generation. JSON parsing must reject duplicate keys, invalid UTF-8, non-finite numbers, unknown fields and malformed types. Exact implementation constants must be centralized rather than duplicated between API, dispatcher and driver.

### Authorization, binding and lifecycle

A model-adapter binding is a separate typed record, not a `RuntimeExtensionBinding.protocol_id` and not a custom-protocol binding. It is scoped to the complete active candidate tuple (`runtime_id`, `version`, `target`, `candidate_fingerprint`) and exact Extension identity (`extension_id`, `version`, `publisher_id`, `signing_key_id`, `module_sha256`), plus immutable ZIP package SHA-256, ABI, model format and task.

The Backend derives Runtime identity from the active Runtime Registry/controller; clients cannot choose it. Before prepare, immediately before native driver execution and before finalize, the host rechecks the exact active candidate and the durable package-scoped `inference.model_adapter` grant/revocation state, reloads the ZIP from the immutable digest store and re-admits signature, manifest and module digest. The implementation must hold an execution lease or equivalent activation lifecycle synchronization for the duration of managed inference; if that cannot be guaranteed, it must fail closed on detected Runtime drift.

### Host/driver ownership

The trusted app-owned driver alone receives the resolved executable and model path. It validates and clamps proposed generation options and owns process execution, cancellation, timeout, resource limits and engine-specific semantics. The Extension cannot return or modify executable paths, model paths, model selection, Runtime selection, process arguments, task or format. Finalize may transform only response text; all other response metadata is retained from the trusted driver.

A prepare/finalize failure is a request failure. There is no silent fallback to the unmodified prompt/result, no retry against another Runtime and no route through `inference.custom_protocol`. Existing custom-protocol packages and dispatch semantics are unchanged.

**Implementation status:** ADR-119 is accepted. The typed binding, package-store-backed binding API, execution-time revalidation/lease, two-phase host-mediated executor and `generate-managed` integration are source-implemented on `main`. Developer-local validation and a real signed-package/model-backed smoke test remain pending. Required regression and real signed-package/active-Runtime smoke evidence are listed in ADR-119.


## Model-adapter execution implementation status (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The three implementation slices are now present on `main`: (1) a package-store-backed `POST /api/v1/runtime-extensions/model-adapter/bindings` endpoint that accepts only the immutable package digest plus declared model format/task and derives the active Runtime identity server-side; (2) a Runtime execution lease that excludes activation, rollback and recovery for the full inference lifetime, plus a prepare/driver/finalize executor using the existing fresh-instance no-import Wasmtime invocation; and (3) integration in both managed generation route aliases.

At execution, the Backend reloads the immutable ZIP by its bound SHA-256, re-parses it, rechecks the signed Extension identity, publisher signature, module digest, current package-scoped consent and revocation, and checks the complete active Runtime candidate including `candidate_fingerprint`. Prepare and finalize use separate host invocations. The prepare output has an exact `prompt`/`options` schema; only existing generation options may be proposed and values cannot exceed caller-supplied limits. Finalize can change only response text. No model path, executable path, process arguments, credentials, environment or host callback are passed to WASM. A request-wide 180-second deadline bounds the Extension-wrapped request; underlying driver and sandbox limits remain in force.

When no exact model-adapter binding exists, managed inference continues through the existing trusted app-owned adapter. The custom-protocol dispatcher remains separate. Local validation and a real signed package + active Runtime + model-backed smoke test remain pending; no acceptance is claimed.

## 2026-11-25 — ADR-119 focused validation status

The three ADR-119 implementation batches are source-implemented on `main`, and focused developer-local validation is now PASS. On the synchronized macOS checkout at `b18cbe5de`, the focused Backend suite reported 152 passed and 20 subtests passed in 2.60s, with one non-failing AnyIO/Pytest `CallSpec2` deprecation warning. Ruff 0.17.6 and targeted compileall passed on source commit `2a85514c`; the subsequent changes through `b18cbe5de` were documentation-only. Root `git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD` completed without diagnostics. Full evidence is in `docs/history/VALIDATION_LOG.md`.

A real signed Extension bound to an active managed Runtime and a model-backed `generate-managed` smoke test remain mandatory before operational acceptance.
