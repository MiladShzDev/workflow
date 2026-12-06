## 2026-12-06 — ADR-137 T1 embedded-tokenizer continuation and parity limitation

T1 feasibility analysis continues using tokenizer arrays and metadata embedded in the selected Gemma 3 4B IT GGUF because the original Google tokenizer.model, tokenizer.json and model config.json are not available in the current investigation. The enriched inventory records 262,144 tokens, scores and token types; BOS=2/EOS=1/padding=0/unknown=3; add_bos_token=true; add_eos_token=false; and a chat-template fingerprint. The inventory's tokenizer_model=llama label is not evidence of canonical Gemma tokenizer equivalence. Structural/internal-consistency analysis may proceed, but exact token-ID, normalization/pre-tokenization, special-token and chat-template behavioral parity remain BLOCKED until an independently authenticated canonical reference is available. No converter or Core ML/ANE eligibility is implied.

---

## 2026-12-06 — ADR-137 T1 reference model decision: Gemma 3 4B IT

The selected representative reference artifact is `gemma-3-4b-it-q4_0.gguf` (Gemma 3 4B IT, `gemma3`, Q4_0 filename profile), replacing Phi-4-mini Q8_0. The developer-reported inventory and digest are recorded in the compatibility matrix. This decision selects the target for feasibility work only; it does not admit a converter, establish tokenizer behavioral parity, prove Core ML conversion or enable ANE execution. LGCF-ANE-T1 remains PARTIAL / BLOCKED.

---

## 2026-12-06 — LGCF-ANE-T1 bounded GGUF inventory focused local validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact commands:**
```bash
python -m pytest tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py -q
ruff check agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
python -m compileall -q agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
```

**Reported result:** pytest **16 passed, 1 warning, 6 subtests passed in 0.15s**; Ruff **All checks passed!**; compileall completed with no diagnostics. The sole warning is the third-party AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias; it is non-failing and outside the changed project files.

**Scope:** closes the focused synthetic GGUF inspector/package-inventory pytest, targeted Ruff and compileall gate for the committed implementation, including tensor-data offset accounting, known GGML storage extents, unknown-type handling, serialized type labels and completion-marker persistence. Evidence is developer-reported; commands were not executed by the documentation environment. This does not establish inspection of a real model artifact, converter feasibility, Core ML conversion, model loading, inference, or ANE execution. LGCF-ANE-T1 remains PARTIAL / BLOCKED pending the separately documented real-artifact and converter feasibility gates.

---

## 2026-12-06 — LGCF-ANE-T1 GGUF tensor-data offset and Ruff correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused output reported **2 failed, 14 passed, 6 subtests passed**. Both failures came from the inspector adding the fixed 24-byte GGUF header twice: the metadata reader begins at file offset zero, so its `bytes_read` already includes magic, version, tensor count and metadata count. The aligned data offset now uses that absolute consumed-byte count plus tensor descriptors, counting the header exactly once. Existing exact-offset coverage exercises this boundary. Ruff's six RUF012 findings are addressed with explicit `ClassVar` annotations, and RUF007 with `itertools.pairwise`. Developer-local Ruff/pytest revalidation is pending; compileall was reported to complete without diagnostics before these corrections. No model/converter/Core ML/ANE acceptance is claimed.

---

# Local GGUF to Core ML / Apple Neural Engine Inference Contract

**Contract ID:** LGCF-ANE-1  
**Status:** ACCEPTED DESIGN / LGCF-ANE-T1 PARTIAL — FEASIBILITY BLOCKED  
**Architecture decision:** ADR-137  
**Platform scope:** Apple Silicon macOS (darwin/arm64) for the Core ML route  
**Primary task scope:** Local text generation from compatible GGUF-origin models

## 1. Purpose

Define two explicit execution routes for a locally managed GGUF model while preserving the original model package and existing inference behavior:

1. **Native GGUF route:** execute the original GGUF artifact through the existing llama.cpp path, using CPU and, when supported, GPU/Metal offload.
2. **Core ML route:** perform an explicit, model-specific conversion/import workflow that produces a separately identified Core ML artifact, then execute that artifact through a native Core ML adapter with the requested compute-unit policy.

The Core ML route is an additional route, not a replacement for the Native GGUF route. A GGUF file is not itself a Core ML model and MUST NOT be represented as directly executable by ANE.

## 2. Normative language

The terms MUST, MUST NOT, SHOULD and MAY express requirements of this contract.

## 3. Core ML compute-unit semantics

- The Core ML execution request for the hybrid route MUST use MLComputeUnits.all by default, allowing Core ML / the operating system to schedule supported work across CPU, GPU and Neural Engine.
- The UI and diagnostics MUST describe this as an **all-available compute-units request**, not as proof that all three processors were used.
- Core ML owns device placement and partitioning. The application MUST NOT promise simultaneous use, a fixed split, or guaranteed ANE execution for every model.
- The public Core ML compute-unit API does not provide an ANE-only mode. cpuAndNeuralEngine is CPU + ANE, while all permits CPU + GPU + ANE.
- The system MUST distinguish requested compute policy from observed/verified execution evidence. If actual unit usage cannot be established from supported telemetry, report it as unknown rather than infer it.

## 4. Model and artifact identity

- The imported GGUF source package MUST remain unchanged by conversion.
- A converted Core ML model MUST be stored as a separate derived artifact and MUST retain a durable reference to the source model identity and cryptographic digest.
- The derived artifact record MUST include, where available: source digest, source format, architecture/model family, quantization, tokenizer/vocabulary identity, converter identity/version, conversion options, Core ML package format, target OS/architecture, creation time, compatibility result and validation status.
- Supported execution forms are Core ML package artifacts such as .mlpackage and compiled .mlmodelc. Compilation from package to compiled form MUST be treated as a build/derivation step, not as a mutation of the original GGUF.
- A derived artifact MUST NOT be marked ready merely because conversion produced files. Structural validation, model-load validation and generation smoke are separate states.

## 5. Conversion eligibility and safety

- Conversion MUST be model-family-specific and based on an explicit compatibility allowlist/matrix. Generic GGUF-to-Core-ML compatibility MUST NOT be assumed.
- Conversion MUST reject unsupported architectures, operators, tensor layouts, tokenizer contracts, quantization schemes or unsupported model features with a stable reason code.
- Conversion MUST use a fixed, reviewed converter implementation and bounded options. It MUST NOT execute model-supplied scripts, arbitrary custom code, or unreviewed remote code.
- Conversion MUST be an explicit user-visible operation (or an explicitly approved setup operation), with progress, cancellation, bounded resource use and cleanup of incomplete temporary artifacts.
- The initial implementation MUST NOT silently download model weights or converter dependencies. Any future dependency acquisition must follow the repository's existing managed runtime, provenance, consent and installation contracts.
- Conversion output MUST be validated against path traversal, symlink escape, file-count/size limits and incomplete/corrupt package states before publication.

## 6. Route selection and fallback

The route identity is one of:

- native_gguf
- coreml_all

The route resolver MUST consider host OS/architecture, detected hardware capabilities, model format, model architecture, conversion artifact identity/readiness, runtime readiness and the requested route.

- Explicit native_gguf selection MUST use the original GGUF through the existing llama.cpp path.
- Explicit coreml_all selection MUST use a validated Core ML derivative. If unavailable or incompatible, the request MUST fail closed with a stable, user-visible reason; it MUST NOT silently execute via llama.cpp.
- An auto policy MAY select a validated Core ML derivative when all eligibility and readiness checks pass; otherwise it MAY select Native GGUF. The selected route and reason MUST be disclosed for each inference request.
- Core ML route unavailability MUST NOT disable or corrupt the Native GGUF route.
- Existing Ollama behavior and its independent runtime options MUST remain unchanged.

## 7. Runtime execution contract

- Core ML execution MUST be implemented behind a dedicated native macOS adapter boundary. Flutter UI and generic Backend code MUST NOT directly own Core ML model loading or compute-unit selection.
- The adapter MUST accept a typed, versioned request containing model artifact identity, prompt/input, bounded generation options, compute-unit policy, request identity and deadline/cancellation context.
- The adapter MUST return a typed response containing generated output, selected route, artifact identity, bounded timing/resource diagnostics and a stable failure code when unsuccessful.
- Model loading, warmup, generation, cancellation and unload lifecycle MUST be explicit. Concurrent requests and memory use MUST be bounded.
- Timeout, cancellation, process/native bridge failure and model-load failure MUST clean up request-owned resources and MUST NOT leave orphaned work.
- The initial Core ML route is limited to text generation. Vision, audio, embeddings, training and generic arbitrary Core ML model execution are out of scope unless separately contracted.

## 8. Desktop tuning and capability presentation

The Local AI Setup > Hardware & Model Tuning experience MUST expose route choice separately from hardware capability:

- Native GGUF (CPU / Metal)
- Core ML (all available compute units; ANE eligible)

The UI MUST show whether the host is Apple Silicon, whether the Core ML runtime is available, whether the selected model has a validated Core ML derivative, and whether the selected route is currently executable. It MUST distinguish unavailable, converting, converted, model-load-validated and inference-smoke-validated states.

CPU thread budget and llama.cpp GPU-layer controls apply only to Native GGUF. They MUST NOT be presented as controls for Core ML execution. Core ML compute-unit policy is controlled by the native adapter.

Persisted tuning schema changes MUST be versioned and backward-compatible with existing auto, cpu and gpu values. Existing settings MUST continue to resolve to the established Native GGUF behavior until the user selects or explicitly enables the new route.

## 9. Observability and error taxonomy

Each inference attempt MUST disclose the actual selected route and source/derived model identity. At minimum, stable error namespaces SHOULD distinguish:

- unsupported host or hardware
- unsupported model architecture/features
- conversion unavailable/failed/cancelled
- derived artifact invalid or stale
- Core ML runtime unavailable
- model load or warmup failed
- generation failed, timed out or cancelled
- requested route unavailable

Logs MUST be bounded and MUST NOT contain prompts, secrets, arbitrary model metadata blobs or unredacted filesystem paths unless existing project logging policy explicitly permits them.

## 10. Compatibility and migration

- Existing GGUF packages, Provider identities, llama.cpp command options and saved tuning files MUST remain usable.
- The current Native GGUF path remains the fallback for auto when no validated Core ML derivative exists.
- No existing GGUF is automatically converted merely because the new software version is installed.
- No Ollama request receives GGUF- or Core-ML-specific tuning fields.
- Unsupported platforms retain the existing Native GGUF behavior and MUST report Core ML as unavailable.

## 11. Acceptance criteria

The contract is implementation-accepted only when all of the following are demonstrated:

1. Existing GGUF CPU/Metal inference remains regression-clean.
2. Conversion eligibility is deterministic and rejects unsupported model families safely.
3. A supported GGUF model can produce a separately identified Core ML artifact without modifying the source package.
4. The Core ML adapter loads and generates from a validated .mlpackage or .mlmodelc artifact on Apple Silicon.
5. The adapter requests MLComputeUnits.all and diagnostics do not overstate actual ANE/CPU/GPU utilization.
6. Explicit route selection, Auto resolution, unsupported-model errors, cancellation, timeout and cleanup are covered by tests.
7. Desktop presents route availability and validation states accurately.
8. Flutter tests/analyzer/formatting and native macOS build/XCTest plus real Apple Silicon model-backed smoke are run locally and recorded.
9. Performance and memory comparisons are recorded for the same supported model/input under Native GGUF and Core ML routes. No performance superiority is assumed in advance.

## 12. Implementation tasks

Tasks are ordered to reduce architectural and model-compatibility risk. Each task is a bounded implementation batch.

### LGCF-ANE-T1 — Compatibility and feasibility matrix
- Inventory current GGUF model metadata/parser and architecture identification.
- Select one initial text-generation model family and one representative test model.
- Verify conversion feasibility, tokenizer compatibility, supported operators and quantization constraints.
- Define fixed converter/toolchain versions and explicit rejection reason codes.
- The existing managed package_type=gguf acquisition now runs GGUFCompatibilityInspector after the legacy parser gate, persists the bounded descriptor/tokenizer inventory in the completion marker, and fails closed before marker publication if inspection fails. This does not initiate a download, approve a model, or enable inference.
- Deliverable: reviewed compatibility matrix, synthetic acquisition/inventory integration regressions, representative real-artifact evidence and explicit unsupported-model rejection.
- The inspector does not read tensor payload bytes or alter the existing GGUFMetadataParser. It computes expected storage extents only for known GGML type/block layouts pinned to an immutable upstream revision, rejects measurable out-of-bounds/overlapping ranges, and reports unknown types as incomplete rather than guessing. It now also captures a bounded selected Gemma 3 architecture-metadata set and fingerprints the boolean sliding-window pattern using pinned llama.cpp revision `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`; this is inventory only, not architecture approval or conversion eligibility. Local validation for this latest source batch is pending. See docs/backend/GGUF_COMPATIBILITY_INSPECTOR.md.
- **Selected LGCF-ANE-T1 reference model:** Gemma 3 4B IT, local GGUF artifact `gemma-3-4b-it-q4_0.gguf`, architecture `gemma3`, Q4_0 filename profile. Developer-reported artifact SHA-256 `76aed0a8285b83102f18b5d60e53c70d09eb4e9917a20ce8956bd546452b56e2`, size 3,155,051,328 bytes; the inventory reports 444 tensors (F32:205, F16:1, Q4_0:238), complete known tensor layout, no unknown type codes, tokenizer metadata model `llama`, vocabulary 262,144, BOS=2/EOS=1/padding=0/unknown=3. These are developer-reported observations, not independently verified by this documentation environment. Model selection does not approve the architecture/quantization for conversion or any converter.
- The previous Phi-4-mini Q8_0 candidate is superseded and is no longer the LGCF-ANE-T1 reference model; its earlier research remains historical only.
- External converter review target videlalvaro/ane-book@3cf5969eda414832e0cb6c58e3372400fc3c6277 has an MIT license but is NOT approved: unbounded custom GGUF parsing, unbounded array materialization, model-dimension fallbacks, incomplete tensor-type coverage, and no reviewed dependency lock.
- T1 remains PARTIAL / BLOCKED: a developer-reported local inventory exists for the selected artifact, but provenance and complete architecture/tensor reconciliation remain open; a Gemma 3-specific converter and pinned dependency/toolchain must be reviewed; tokenizer behavior, graph/operator mapping, Apple Silicon Core ML conversion/load, numerical/generation parity and ANE telemetry remain unvalidated.

### LGCF-ANE-T2 — Core ML artifact and conversion lifecycle
- Define a typed derived-artifact manifest bound to source digest and converter version.
- Implement bounded conversion staging, cancellation, cleanup and artifact validation.
- Preserve source GGUF and existing package identity.
- Deliverable: deterministic conversion service and artifact lifecycle tests.

### LGCF-ANE-T3 — Native Core ML inference adapter
- Define the versioned Flutter/Backend-to-native request/response boundary consistent with existing desktop native-service patterns.
- Implement macOS Core ML model loading and text generation for the initial supported model family.
- Request MLComputeUnits.all; expose requested policy separately from actual usage evidence.
- Deliverable: native adapter, lifecycle/error mapping and macOS XCTest coverage.

### LGCF-ANE-T4 — Capability detection and route resolver
- Detect Apple Silicon/macOS/Core ML readiness independently from Metal readiness.
- Resolve native_gguf, coreml_all and auto deterministically.
- Enforce fail-closed explicit-route behavior and disclosed Auto fallback.
- Deliverable: capability model, route resolver and decision-table tests.

### LGCF-ANE-T5 — Persisted tuning and Desktop UI
- Evolve the tuning schema without invalidating existing settings.
- Add the two execution-route choices and model-specific Core ML availability/status.
- Scope CPU threads and GPU layers to Native GGUF only.
- Deliverable: updated Local AI Setup controls, migration and widget/settings tests.

### LGCF-ANE-T6 — Inference dispatch integration
- Integrate both routes behind the existing local inference service boundary.
- Keep Ollama independent and preserve existing GGUF option forwarding.
- Propagate route, artifact identity, cancellation, deadline and bounded diagnostics.
- Deliverable: end-to-end dispatch and regression tests.

### LGCF-ANE-T7 — Apple Silicon acceptance and performance
- Run focused Flutter tests, analyzer, formatter and repository diff checks locally.
- Run native macOS build and XCTest on Apple Silicon.
- Execute real model-backed smoke for both routes with the same supported model and bounded prompt.
- Measure latency, throughput and peak memory; record actual available telemetry without inferring ANE use.
- Deliverable: local validation evidence and acceptance report.

### LGCF-ANE-T8 — Documentation and release readiness
- Update Local AI Setup documentation, project context, roadmap, changelog and validation log.
- Document supported model families, limitations, migration and user-visible failure states.
- Keep Core ML route disabled/unavailable by default until the acceptance gates pass.
- Deliverable: synchronized docs and release decision.

## 13. Out of scope

- Direct execution of GGUF bytes by Core ML/ANE without conversion.
- Guaranteed ANE-only execution or guaranteed simultaneous CPU+GPU+ANE utilization.
- Universal conversion support for arbitrary GGUF architectures/quantizations.
- Automatic destructive replacement of GGUF packages.
- Core ML support on non-Apple platforms.
- Vision/audio/embedding/training workloads in the initial text-generation slice.
- Automatic model/dependency download or installation outside existing managed acquisition contracts.
