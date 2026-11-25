## 2026-11-25 — ADR-119 implementation slice 1 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing durable `RuntimeExtensionStateStore` now has a distinct typed `RuntimeExtensionModelAdapterBinding` collection. Records bind the complete active Runtime candidate including `candidate_fingerprint`, exact signed Extension identity, immutable ZIP SHA-256, ABI, model format and task. Persistence requires active Runtime identity, signed declaration support and the package-scoped `inference.model_adapter` grant. State schema-v1 documents are migrated in memory to schema v2 while retaining protocol bindings. Focused regression tests cover durable round-trip, separation from custom-protocol bindings, missing/revoked consent, candidate/declaration mismatch, inactive Runtime records and schema migration. Developer-local validation is pending. This does not yet add an API binding route, lifecycle lease, WASM prepare/finalize or managed generation execution.

---

# Universal Runtime Extension — Code Gap Analysis

**Baseline:** main at 861e2db37186492b7438328715b582bcacb2a495  
**Audit date:** 2026-11-24  
**Status:** Repository inspection completed; Batch 1 contract/parser source added; local validation pending.

## 1. Existing implementation evidence

| Area | Existing code | Actual behavior | Gap |
|---|---|---|---|
| Runtime discovery | backend/agent/inference/runtime_discovery.py | GitHub official project list and Homebrew formula metadata are app-owned static collections | No remotely synchronized signed Runtime catalog or generic source registry |
| Release metadata | RuntimeDiscoveryService.latest_release | Latest stable GitHub release metadata for exact repositories in a static allowlist; assets remain unassessed | No generic source-specific artifact resolver or host target assessment |
| Installer | Existing UMRP v2 signed Manifest installer and candidate-consent flow | Managed install is fail-closed on signed trust, immutable artifacts, target, dependencies, probes and explicit consent | Native artifact acquisition/adapters and genuine signed Release inputs remain incomplete |
| Runtime catalog | runtime_discovery_catalog.json + runtime_source_catalog.json | Nine official discovery identities are catalog-driven; separate signed install catalog remains llama.cpp-specific | Broader signed native artifact catalog and trust provisioning remain open |
| Inference adapters | runtime_inference_adapters.py | In-process registry; only llama.cpp-cli / GGUF / text_generation implementation | No dynamically loaded adapter package or generic protocol adapters |
| Dependency planning | runtime_manifest_v2_dependencies.py | Resolves exact required package closure already represented in a trusted Manifest v2 contract | Does not resolve OS/driver/Python/library/hardware requirements from descriptors |
| Manifest trust | runtime_manifest_v2_loader.py, runtime_manifest_trust.py, runtime_manifest_signatures.py | Existing signed Manifest v2 trust boundary | Must remain canonical; descriptor trust is not yet connected |
| Install lifecycle | runtime_manifest_v2_installer.py and UMRMP lifecycle modules | Existing managed download/install/Registry/activation/rollback path when real signed release inputs are configured | No descriptor-to-manifest candidate mapping; actual production inputs remain absent |
| Desktop | desktop/lib/screens/native_inference_screen.dart, native_inference_service.dart | Model-scoped Runtime Discovery and signed candidate review; package-manager install action removed | Native release detail presentation and signed candidate availability remain open |
| Trust bootstrap | Debug external acquisition config + bundled Release config | Debug handoff exists; Release config remains empty unless provisioned | No production signing keys, signed descriptors/manifests, replay checkpoint or signed probe policy supplied |

## 2. Newly implemented Batch 1 slice

backend/agent/inference/runtime_extension_contract.py provides a bounded strict parser and immutable typed representation for Descriptor v1. It intentionally does not assert trust or installability.

backend/tests/test_runtime_extension_contract.py adds direct regression coverage for valid parsing, unknown fields, arbitrary install operations, insecure origins, undeclared targets, malformed digests, bool-as-integer rejection, duplicate JSON keys/IDs, missing capabilities and payload bounds.

## 3. Architecture gaps by priority

### P0 — required before any dynamic installation
- Publisher signature and trust-domain verification for descriptor/catalog metadata.
- Generic source connector registry with strict origin allowlists, response bounds, version pinning and immutable artifact identity.
- Host/environment inventory and deterministic requirement evaluator.
- Dependency graph resolution across OS packages, isolated language environments and Runtime packages.
- Declarative install-plan compiler with explicit consent and operation capability enforcement.
- Descriptor-to-signed-Manifest-v2 mapping; no parallel installer or direct Registry mutation.
- Durable operation, cancellation, timeout, output/resource bounds and crash recovery for every supported installer operation.

### P1 — required for dynamic execution
- Versioned inference protocol adapters, starting with standard protocols (OpenAI-compatible HTTP, HTTP JSON and gRPC where applicable).
- Sandboxed Extension Host for Runtime-specific source/installer/inference behavior.
- Signed extension package format, capability grants, ABI compatibility and revocation.
- Signed probe definitions and capability evidence; model-specific readiness must remain distinct from Runtime health.

### P2 — product and ecosystem completeness
- Dynamic Desktop UI for source, requirements, target, dependency plan, extension review, install progress and lifecycle.
- Catalog refresh/cache/rollback and publisher revocation.
- Cross-platform source and package-manager adapters.
- Upgrade/downgrade/rollback and garbage collection of shared dependencies.
- Observability, diagnostics export and offline recovery.

## 4. Explicit non-goals and safety boundaries

- Do not run arbitrary repository scripts, curl-pipe-shell, shell strings or package post-install commands on behalf of an untrusted descriptor.
- Do not infer platform compatibility from asset filenames.
- Do not treat GitHub release digest metadata as locally verified artifact integrity.
- Do not treat Homebrew system installation as UMRMP managed installation.
- Do not treat a Runtime health check as model compatibility or successful inference.
- Do not populate missing production keys, manifests, replay state, artifact digests or probes with fabricated values.

## 5. Acceptance evidence still required

No local test command was executed by this change. Developer-local validation is required for the new parser/test module and the existing discovery/manifest regression suites. End-to-end acceptance requires a new Runtime that is absent from compiled source lists, a real trusted descriptor and signed Manifest v2 package, verified artifact/dependency closure, explicit consent, successful installation, inactive Registry publication, activation, signed probes, model readiness and inference, followed by update and rollback.


## 2026-11-24 — Follow-up implementation checkpoint

A small source slice now provides `build_host_capability_inventory(profile, abi=..., accelerator=...)` and tests measured SystemProfile mapping. It is intentionally a pure mapper: there is still no production live host collector feeding this inventory into descriptor discovery/planning. It also does not close trusted source connector registration, descriptor signature/publisher verification, executable plan-to-Manifest-v2 conversion, or inference-dispatch invocation from the real generation path. See `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`; local validation is pending.


## 2026-11-24 — Official connector implementation addendum

The source-registry gap is partially closed: `RuntimeSourceConnectorRegistry` now keys trusted-core connectors by `(source_kind, connector_id)`, permits multiple connectors for one source family, and enforces a shared per-source-kind result cap. The default app composition registers one connector for the pinned llama.cpp GitHub Releases catalog entry. It emits unverified Descriptor v1 records only when the release API reports a valid SHA-256 for a supported archive.

The embedded catalog remains schema v1 with exactly one Runtime entry. This is not a remotely synchronized signed catalog. GitHub's reported digest is not local artifact verification or publisher signature. Additional source implementations, publisher-bound descriptor admission, signed catalog trust, Manifest v2 conversion and managed installation remain open. Focused local validation is pending.

## 2026-11-24 — Native-only catalog integration follow-up

ADR-118 supersedes the former Homebrew source-discovery/install slice. Official Runtime project discovery is now backed by the versioned nine-entry `backend/agent/inference/runtime_discovery_catalog.json`; public GitHub search remains an unverified discovery supplement. The Homebrew installer module, API route, Desktop client and UI action have been removed. This does not close native release asset target assessment, publisher trust, signed Manifest v2 provisioning, UMRP installability, adapter coverage, activation or inference.


## 2026-11-25 — Runtime Extension model-adapter capability

The roadmap separates model-adapter declaration/consent, durable binding and executable managed inference integration. Signed compatibility metadata and package-scoped consent are implemented, and the first typed durable binding primitive now persists the exact active Runtime candidate, signed Extension identity, package digest, ABI, format and task. The package-store-backed API, execution lease, host-mediated request/response ABI and dynamic adapter registry remain pending. No inference execution is enabled by the declaration or binding alone.


## 2026-11-25 — Model-adapter execution design accepted; implementation next

ADR-119 selects a host-mediated two-phase model-adapter design. The Extension is a constrained prompt/response transform around a trusted app-owned Runtime inference driver; it is not an engine or process executor. The existing no-import Wasmtime ABI is reused with separate fresh-instance `prepare` and `finalize` invocations. The driver alone owns model paths, executable access, native process lifecycle and engine-specific limits.

The next implementation batch is bounded to: typed model-adapter binding in the existing Extension state store; exact active Runtime candidate binding including `candidate_fingerprint`; package/consent/signature/revocation revalidation; registry composition around the existing trusted driver; and `generate-managed` integration with a request-wide deadline and activation execution lease. The custom-protocol dispatcher remains independent.

No production execution code changed in the design batch. Implementation and developer-local validation remain pending. A new Runtime engine still requires a trusted app-owned driver; this Extension ABI does not make arbitrary engines dynamically executable.


## 2026-11-25 — ADR-119 model-adapter execution source implementation (LOCAL VALIDATION PENDING)

All three planned implementation batches have source commits on `main`: package-backed active-candidate binding API; lifecycle execution lease and two-phase WASM executor; and managed generation integration with focused regressions. The implementation preserves the trusted app-owned driver as the only model-file/executable/process authority. No-extension requests continue through the existing adapter. Exact signed package, grant/revocation, module digest and complete candidate fingerprint are revalidated at execution.

**Status:** source implementation present; local Ruff/pytest/compileall/diff-check and real signed-package/model-backed smoke are pending. Do not mark ADR-119 accepted until developer-local validation succeeds and the operational smoke evidence is reviewed.

## 2026-11-25 — ADR-119 focused validation gate closed; operational smoke pending

All three ADR-119 source implementation batches on `main` have passed focused developer-local validation. On the synchronized macOS checkout at `b18cbe5de`, the focused Backend suite reported 152 passed and 20 subtests passed in 2.60s, with one non-failing AnyIO/Pytest `CallSpec2` deprecation warning. Ruff 0.17.6 and targeted compileall passed on source commit `2a85514c`; later commits through `b18cbe5de` were documentation-only. Root `git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD` completed without diagnostics. See `docs/history/VALIDATION_LOG.md` for command-level evidence.

**Remaining acceptance gate:** exercise a real signed model-adapter Extension package, bind it to the exact active managed Runtime candidate, and complete a model-backed `POST /api/v1/native-inference/models/generate-managed` smoke test. Do not infer this operational evidence from unit/regression tests.
