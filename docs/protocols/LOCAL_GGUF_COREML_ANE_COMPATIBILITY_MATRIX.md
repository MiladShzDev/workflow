## 2026-12-06 — Bounded tokenizer sample and inert template extraction (TOOLING PASS; MANUAL REVIEW PENDING)

Developer-reported local macOS evidence: the bounded tokenizer extraction command completed against the selected Gemma 3 4B IT Q4_0 GGUF and wrote a 1,461-byte JSON sample with 16 initial vocabulary entries, 4 special-token entries and vocabulary count 262,144. The inert chat-template extractor completed and wrote 1,322 UTF-8 bytes; its SHA-256 matches the enriched inventory fingerprint. The template was not executed. The reported parser unittest selection passed 10 tests; targeted Ruff and compileall passed.

The generated sample JSON and template text have not yet been reviewed here. This establishes that the bounded extraction tooling runs against the real artifact, not tokenizer behavior or equivalence with Google's canonical tokenizer. The original tokenizer.model, tokenizer.json and config.json remain unavailable. Canonical token-ID/normalization/pre-tokenization/special-token/chat-template parity remains BLOCKED; provenance/license, converter feasibility, Core ML conversion/load/generation parity and ANE execution remain unaccepted. LGCF-ANE-T1 remains PARTIAL / BLOCKED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — Embedded tokenizer inventory internal-consistency check (PASS; metadata-only)

A local Python check against the supplied base inventory JSON passed 10 conditions: architecture gemma3; equal 262,144 counts for tokens, scores and token types; all four special-token IDs within the vocabulary range; add_bos_token=true; add_eos_token=false; no Hugging Face tokenizer JSON fingerprint; and null merges/added-token inventory fields. This verifies consistency of the reported inventory summary only. The inventory stores array counts and SHA-256 fingerprints rather than the underlying token values; the raw GGUF was not available to this check. No tokenization execution or canonical tokenizer comparison was performed. Behavioral parity remains BLOCKED.

---

## 2026-12-06 — Gemma 3 4B IT embedded tokenizer evidence and source-asset limitation

**Available source:** only the selected gemma-3-4b-it-q4_0.gguf artifact is available to the developer for this investigation. The original Google tokenizer.model, tokenizer.json and model config.json were not supplied. The investigation therefore continues from tokenizer data embedded in GGUF; it does not treat the absence of those external files as a blocker to structural inventory work.

**Developer-generated enriched-inventory evidence:**

- GGUF tokenizer model: llama; pre-tokenizer: default.
- tokenizer.ggml.tokens: 262,144 entries, element type 8; SHA-256 0f5f28467b50e7d88480a68038cc9522ecc35035ff760a13e067c91c0994588b.
- tokenizer.ggml.scores: 262,144 entries, element type 6; SHA-256 0165197854ff1db71b553f9fcccbfa7eae8d7ef6af5b7108dae7a2890ce8509d.
- tokenizer.ggml.token_type: 262,144 entries, element type 5; SHA-256 79d78b4150e065afd795b84d973fa6fa37757c85d1dbb16fea32b6345b137f02.
- Special token IDs: BOS=2, EOS=1, padding=0, unknown=3; add_bos_token=true, add_eos_token=false.
- Chat-template SHA-256: 6d2d8fdb903d7014b50a7c1430dff8e61b21d6a861d81e196197ccd6ac855d59.
- tokenizer_merges=null, tokenizer_added_tokens=null, huggingface_tokenizer_json_sha256=null in the supplied inventory.
- Enriched architecture metadata source revision: c8abb2d842ab729f9a5fb819f6348fd0d62518ef.

**Interpretation:** these fields permit continued analysis of the embedded vocabulary/token arrays, scores, token types, special-token configuration and template fingerprint. The tokenizer_model=llama field is only the GGUF metadata label; it does not prove equivalence with Google's canonical Gemma tokenizer. Since the canonical source assets are unavailable, independent comparison of token IDs, normalization/pre-tokenization, added/special tokens and chat-template behavior is not possible. Hashes identify the embedded arrays/template but do not establish semantic parity.

**Next T1 work:** validate internal consistency and reconstruct/test only the behavior supported by the embedded GGUF metadata, while keeping canonical tokenizer parity explicitly BLOCKED. Do not invent missing merge/added-token data, infer values from the tokenizer label, or claim equivalence from matching vocabulary size alone. An independently authenticated canonical tokenizer/config reference is required to close the comparison gate.

**Disposition:** embedded inventory analysis may proceed; tokenizer behavioral parity remains BLOCKED; converter and Core ML/ANE eligibility remain unapproved. LGCF-ANE-T1 remains PARTIAL / BLOCKED.

---

## 2026-12-06 — Gemma 3 architecture metadata inventory implementation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The GGUF inspector and managed package report now preserve selected Gemma 3 loader metadata and the sliding-window pattern fingerprint from pinned llama.cpp revision `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`. Synthetic inspector and package-marker regressions were added. No model conversion or compatibility approval is implied; LGCF-ANE-T1 remains PARTIAL / BLOCKED until local validation and the remaining converter/tokenizer/graph/Core ML gates pass.

---

## 2026-12-06 — Gemma 3 4B IT selected as LGCF-ANE-T1 reference model

Gemma 3 4B IT Q4_0 replaces Phi-4-mini Q8_0 as the sole selected T1 reference target. The developer-reported GGUF inventory remains observational evidence; no converter, conversion profile, tokenizer parity, Core ML load or ANE execution is approved. T1 remains PARTIAL / BLOCKED.

---

## 2026-12-06 — ADR-137 T1 reference model decision: Gemma 3 4B IT (SELECTED; FEASIBILITY NOT ACCEPTED)

A developer-local artifact inspection was supplied for `gemma-3-4b-it-q4_0.gguf`. The script compared the computed SHA-256 with the expected digest, inspected the GGUF with `GGUFCompatibilityInspector`, checked that file size and modification time did not change during inspection, and exported a JSON inventory.

- SHA-256: `76aed0a8285b83102f18b5d60e53c70d09eb4e9917a20ce8956bd546452b56e2` (matched the developer-provided expected digest).
- File size: 3,155,051,328 bytes; GGUF version 3; architecture `gemma3`.
- Tensor inventory: 444 tensors — F32: 205, F16: 1, Q4_0: 238.
- Tensor payload layout: complete according to the inspector; unknown type codes: none.
- Tokenizer metadata: model `llama`, pre-tokenizer `default`, vocabulary count 262,144; BOS=2, EOS=1, padding=0, unknown=3.
- Inventory JSON was written to the developer's external model volume as `gemma-3-4b-it-q4_0.inventory.json`.

**Decision:** Gemma 3 4B IT Q4_0 replaces Phi-4-mini Q8_0 as the selected LGCF-ANE-T1 reference model. This is a target-selection decision for the feasibility workstream, not conversion approval or model-family admission.

**Evidence classification:** developer-reported local output; the documentation environment did not independently access or re-hash the model file. The inventory does not establish model provenance/license, converter compatibility, tokenizer behavioral parity, operator/graph reconstruction, Core ML conversion, model loading, generation parity, or ANE execution. The `tokenizer_model=llama` field is recorded as GGUF metadata only and must not be interpreted as proof of tokenizer equivalence.

**Disposition:** selected reference model: Gemma 3 4B IT Q4_0. Approved conversion profile: none. Approved converter: none. LGCF-ANE-T1 remains PARTIAL / BLOCKED.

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

## 2026-12-06 — LGCF-ANE-T1 serialized GGML type-label mapping correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused validation reported **1 failed, 15 passed, 6 subtests passed**. Ruff passed and targeted compileall completed without diagnostics. The remaining integration failure exposed a serializer-only mapping defect: `tensor_type_labels` is an ordered tuple of display-label/count pairs, but the downloader treated it as a code-to-label mapping. The serializer now builds its mapping directly from raw `tensor_type_counts` and the inspector's canonical `GGML_TYPES` table. The package integration regression now checks the label on both the tensor entry and the histogram entry. Re-run the focused pytest, Ruff and compileall commands before claiming PASS. No real-model/converter/Core ML/ANE acceptance is claimed.

---

## 2026-12-06 — LGCF-ANE-T1 GGUF tensor-data offset and Ruff correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused output reported **2 failed, 14 passed, 6 subtests passed**. Both failures came from the inspector adding the fixed 24-byte GGUF header twice: the metadata reader begins at file offset zero, so its `bytes_read` already includes magic, version, tensor count and metadata count. The aligned data offset now uses that absolute consumed-byte count plus tensor descriptors, counting the header exactly once. Existing exact-offset coverage exercises this boundary. Ruff's six RUF012 findings are addressed with explicit `ClassVar` annotations, and RUF007 with `itertools.pairwise`. Developer-local Ruff/pytest revalidation is pending; compileall was reported to complete without diagnostics before these corrections. No model/converter/Core ML/ANE acceptance is claimed.

---

# LGCF-ANE-T1 — Local GGUF / Core ML Compatibility and Feasibility Matrix

**Contract:** LGCF-ANE-1  
**Architecture decision:** ADR-137  
**Status:** PARTIAL / BLOCKED — Gemma 3 4B IT Q4_0 selected as reference target; conversion feasibility and converter admission remain blocked  
**Date:** 2026-12-06

## 1. Decision summary

The repository now has a separate bounded inspector for GGUF tensor descriptors and tokenizer metadata fingerprints. For recognized GGML types it derives expected tensor storage extents from a block-layout table pinned to llama.cpp revision `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`, computes the tensor-data start from the complete fixed header/metadata/descriptor length, and rejects known extents outside the data region or overlapping measurable ranges. Unknown/deprecated codes remain unmeasurable and make the overall layout incomplete. The inspector still does not read tensor payload bytes, reconstruct an executable graph, or prove tokenizer/model semantics. No verified conversion path is admitted.

Apple Core ML Tools Unified Conversion API documents TensorFlow and PyTorch graph/model inputs (including TorchScript and ExportedProgram), not GGUF as a source format. Core ML Tools alone is therefore not a GGUF-to-Core-ML converter. A reviewed bridge from the exact GGUF artifact to a supported source representation, preserving semantics and provenance, is missing.

**No architecture/quantization combination is approved.** GGUF architecture `llama` is the first exploratory family because the parser has limited `llama.*` metadata keys; this does not prove that all Llama variants or any quantization can be converted. No representative model fixture or converter version is selected.

## 2. Existing parser inventory

Source: `backend/agent/inference/gguf_parser.py`  
Tests: `backend/tests/test_gguf_metadata_parser.py`  
Domain documentation: `docs/backend/GGUF_METADATA_PARSER.md`

The existing GGUFMetadataParser remains unchanged and continues to read only selected bounded metadata (8 MiB budget); it does not inspect tensor descriptors.

The new GGUFCompatibilityInspector is separate and:
- Accepts GGUF versions 2 and 3, with a 16 MiB metadata budget and 32 MiB tensor-info budget.
- Limits metadata keys to 4,096, tensor descriptors to 100,000, strings to 1 MiB, arrays to 1,000,000 elements and tensor rank to four.
- Rejects symlink/non-regular paths, duplicate metadata keys/tensor names, invalid alignment, malformed/truncated metadata, invalid tokenizer-array element types and out-of-range tensor offsets.
- Inventories each tensor name, dimensions, raw GGML type code and relative offset; returns a per-type histogram/label list.
- Computes `storage_size_bytes` for known GGML types using the pinned layout table; checks block-dimension divisibility, data-region bounds and overlap between measurable ranges.
- Reports `tensor_payload_layout_complete` and unknown type codes. Unknown/deprecated codes are preserved but not assigned guessed storage sizes.
- Fingerprints tokenizer tokens, scores, types, merges and added tokens; captures tokenizer model/pre-tokenizer, special-token IDs, BOS/EOS flags, chat-template digest and embedded HF tokenizer JSON digest.
- Never reads tensor payload bytes. It does not verify block contents, dequantize weights, validate numerical encodings or establish conversion compatibility.

For managed package_type=gguf downloads, the downloader now invokes the inspector after the existing parser gate and stores the bounded inventory in both the task result and completion marker. The serialized report has a 16 MiB ceiling and includes computed storage sizes, explicit incomplete-layout markers and the exact GGML layout source revision; an inspection or report-bound failure prevents completion-marker publication. Synthetic integration regressions cover successful inventory persistence and fail-closed rejection of duplicate tensor names.

This is bounded compatibility inventory, not conversion eligibility or model validation.

This is adequate for bounded inspection/planning; it is not a conversion-eligibility inspector.

## 3. Compatibility matrix

| Dimension | Evidence in repository | Core ML feasibility | Disposition |
|---|---|---|---|
| Host platform | Apple Silicon macOS scope; no Core ML adapter or host probe | Requires native macOS integration and target-host validation | BLOCKED |
| GGUF container | Parser supports v2/v3 and bounded metadata only | Container recognition does not provide a Core ML source graph | INSPECTABLE, NOT CONVERTIBLE |
| Architecture | Inspector now inventories a selected Gemma 3 metadata set (dimensions, attention, sliding-window and RoPE fields) against pinned llama.cpp snapshot `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`; tensor descriptors remain separate | Metadata presence does not prove architecture variant correctness, graph reconstruction, operator coverage or tensor mapping | PARTIALLY INVENTORIED; CONVERSION UNKNOWN / BLOCKED |
| Model-family variants | Selected GGUF reports `gemma3`; existing parser has limited `llama.*` keys | Gemma 3 variant-specific dimensions, attention/positioning and graph semantics require exact inspection | UNKNOWN / BLOCKED |
| Quantization | Inspector reports raw GGML type codes/histogram and computes expected byte extents for known block layouts; unknown codes remain unmeasurable | Payload contents, mixed-layout semantics, numerical fidelity and converter acceptance remain unproven | PARTIALLY INSPECTABLE; BLOCKED |
| Tokenizer | Inspector fingerprints tokens/scores/types/merges/added tokens and records model/pre, special IDs, BOS/EOS flags and template/embedded JSON digests | Fingerprints do not prove tokenizer implementation behavior, external tokenizer equivalence or prompt-generation parity | PARTIALLY INSPECTABLE; BLOCKED |
| Operators / graph | Tensor descriptors are inventoried; GGUF does not supply an executable graph in this path | Architecture-specific graph reconstruction and Core ML MIL/operator coverage remain unproven | BLOCKED |
| Source weights / provenance | Local GGUF artifact identity; no validated inverse/export bridge | Converting unrelated upstream PyTorch weights is not conversion of the exact selected GGUF | BLOCKED |
| Converter | No GGUF-to-Core-ML converter pinned or registered | Core ML Tools alone consumes TensorFlow/PyTorch graph forms | BLOCKED |
| Conversion fixture | Existing parser fixtures are synthetic header-only GGUF files | No real conversion fixture or output package exists | NOT AVAILABLE |
| Runtime / generation | Existing adapter is llama.cpp CLI; no Core ML Swift adapter | Model load, tokenizer loop, KV-cache/state and generation are unproven | BLOCKED |
| ANE placement | No Core ML execution or telemetry | All-compute-units request does not prove ANE placement | NOT VERIFIED |

## 4. Selected reference model policy

- **Selected T1 reference family:** Gemma 3 4B IT.
- **Selected representative artifact:** developer-local file `gemma-3-4b-it-q4_0.gguf`; architecture `gemma3`; Q4_0 in the filename.
- **Reported artifact identity:** 3,155,051,328 bytes; SHA-256 `76aed0a8285b83102f18b5d60e53c70d09eb4e9917a20ce8956bd546452b56e2`. These values are developer-reported and have not been independently re-hashed in this documentation environment.
- **Reported inventory:** GGUF v3; 444 tensors (F32:205, F16:1, Q4_0:238); inspector reports complete known tensor payload layout and no unknown type codes; tokenizer metadata model `llama`, pre-tokenizer `default`, vocabulary 262,144, BOS=2, EOS=1, padding=0, unknown=3.
- **Selection status:** selected as the sole reference target for LGCF-ANE-T1 feasibility work. This does not approve Gemma 3 conversion, a quantization profile, tokenizer equivalence, graph reconstruction or runtime support.
- **Approved model families / conversion profiles:** none until the exact artifact's provenance, architecture variant, tensor mapping, tokenizer behavior and numerical parity are independently reviewed.
- **Approved converters/toolchains:** none.

The previous Phi-4-mini Q8_0 candidate is superseded and must not be treated as the current T1 target. Its model-specific converter research below is retained only as historical evidence and is not evidence for Gemma 3. The previously reviewed `videlalvaro/ane-book` Phi-4 converter snapshot remains unapproved and is not assumed to support Gemma 3.

The inspector now persists the selected Gemma 3 architecture metadata values and a fingerprint for the sliding-window pattern, sourced from the pinned llama.cpp revision. Integer dimensions/configuration values and floating-point epsilon/scale values are validated as distinct GGUF scalar types; non-finite and invalid ranges fail closed. A zero sliding-window value is retained as the loader's disabled-SWA state. This narrows the inventory gap but is not a model-profile validator and does not certify all required metadata or model dimensions.

The selection does not waive the acceptance gates: verify exact artifact bytes and provenance, reconcile all tensor names/shapes/types and complete architecture metadata, compare tokenizer behavior and chat-template semantics, identify a reviewed Gemma 3 graph reconstruction/conversion path, pin dependencies/toolchain, then demonstrate numerical/logit and generation parity plus Core ML load on Apple Silicon. A similarly named upstream checkpoint is not a substitute for the selected GGUF source artifact.

## 5. Proposed stable rejection reason codes

These are proposals, not runtime constants or API responses.

| Code | Meaning |
|---|---|
| `COREML_HOST_UNSUPPORTED` | Host is not supported Apple Silicon macOS |
| `COREML_GGUF_VERSION_UNSUPPORTED` | GGUF version is outside reviewed scope |
| `COREML_MODEL_ARCHITECTURE_NOT_ALLOWLISTED` | No reviewed converter profile for architecture |
| `COREML_MODEL_VARIANT_UNVERIFIED` | Architecture variant/config has not passed compatibility checks |
| `COREML_QUANTIZATION_LAYOUT_UNSUPPORTED` | Quantization scheme or tensor layout is unsupported |
| `COREML_TOKENIZER_CONTRACT_UNSUPPORTED` | Tokenizer/vocabulary/special-token/chat-template equivalence is unproven |
| `COREML_OPERATOR_SET_UNSUPPORTED` | Required operators or tensor layouts are unsupported |
| `COREML_SOURCE_PROVENANCE_UNAVAILABLE` | Exact source weights/provenance cannot be bound |
| `COREML_CONVERTER_NOT_PINNED` | No reviewed immutable converter/toolchain identity |
| `COREML_CONVERSION_FIXTURE_MISSING` | No representative source fixture |
| `COREML_CONVERSION_SMOKE_NOT_VERIFIED` | Conversion and target-host load/generation smoke have not passed |

Reconcile final names and public exposure with the existing API error taxonomy before T2/T4.

## 6. Core ML Tools boundary

Official Core ML Tools documentation describes TensorFlow/PyTorch models and graphs as Unified Conversion API inputs, including PyTorch TorchScript and ExportedProgram. It documents ML Program output and the `.mlpackage` format. This establishes target-side conversion capabilities, not a GGUF importer.

Primary references:
- Supported source/target formats: https://apple.github.io/coremltools/docs-guides/source/target-conversion-formats.html
- Unified Conversion API: https://apple.github.io/coremltools/docs/source/coremltools.converters.convert.html
- Conversion workflow: https://apple.github.io/coremltools/docs-guides/source/load-and-convert-model.html
- Quantization workflow: https://apple.github.io/coremltools/docs-guides/source/opt-quantization-api.html
- llama.cpp architecture implementation requirements: https://github.com/ggml-org/llama.cpp/blob/master/docs/development/HOWTO-add-model.md

The llama.cpp architecture guide documents its own GGUF conversion and graph/backend requirements. It is not a Core ML conversion specification.

## 7. Evidence required to close T1

1. Select one exact text-generation GGUF model and immutable digest; identify architecture variant and license/provenance.
2. Implement a separate bounded inspector for tokenizer identity/assets, special-token IDs, chat template, tensor names/shapes/types and quantization layout. **Source implemented** in backend/agent/inference/gguf_compatibility_inspector.py; the current source batch derives known-type storage extents and checks bounds/overlaps, with synthetic regressions added. Developer-local validation and real-model inspection remain pending; unknown GGML type codes still prevent a complete layout result.
3. Identify a fixed, reviewed converter that consumes the exact GGUF artifact (or a rigorously verified derivative); pin immutable source revision and dependencies.
4. Demonstrate operator/tensor-layout compatibility and deterministic rejection of unsupported features.
5. Produce a conversion fixture and `.mlpackage` on Apple Silicon macOS without modifying source GGUF.
6. Verify tokenizer and generation equivalence against Native GGUF on fixed prompts and documented tolerances.
7. Record model load/generation smoke. ANE use remains unknown unless supported telemetry proves it.

## 8. External converter feasibility evidence and source review (not approved)

### 8.1 Immutable source snapshot and license

- Repository: videlalvaro/ane-book
- Reviewed commit: 3cf5969eda414832e0cb6c58e3372400fc3c6277
- License file: MIT, copyright Alvaro Videla (2026)
- Relevant files: converters/gguf_to_ane.py, converters/phi4_mini_rangedim_export_shard.py, models/phi4-mini/README.md, models/phi4-mini/phi4mini_runtime_meta.json, book/02-porting-recipe.md

The pinned snapshot is suitable for reproducible further review, but it is **not approved as a MYAGENT converter** and no source was copied or executed.

### 8.2 Superseded Phi-4-mini Q8_0 research (historical; not current T1 target)

The Phi-4-mini Q8_0 artifact lead and its reported source-page identity belong to the prior exploratory direction. It is superseded by the explicit Gemma 3 4B IT reference-model decision recorded in Section 4. No Phi-4 artifact is to be used as the T1 representative fixture unless a future ADR amendment explicitly reselects it.

The reviewed `videlalvaro/ane-book` snapshot was a Phi-specific research target only. Its review findings do not establish Gemma 3 compatibility, and the repository remains unapproved for execution/adoption.

### 8.3 Phi-specific converter review findings (historical; not a Gemma 3 assessment)

1. In the reviewed Phi-specific converter, GGUFModel uses a custom reader without comparable byte/count budgets, strict short-read checks or tensor-info bounds; metadata arrays are materialized as Python lists. This is not acceptable for untrusted model input without a hardened parsing boundary.
2. In that Phi-specific converter, GGUFModel.config supplies fallback architecture dimensions and tokenizer IDs when metadata is absent. Silent fallback can build a structurally plausible but semantically incorrect model; MYAGENT requires explicit required metadata and fail-closed rejection.
3. The reviewed Phi converter's get_tensor implementation handles only a subset of GGML tensor type codes (F32, F16, Q8_0, Q4_K, Q6_K and Q1_0 branches). This provides no support evidence for Gemma 3 or its Q4_0 tensors.
4. The above architecture/profile mismatch is specific to the superseded Phi-4 research and must not be projected onto Gemma 3. Gemma 3 requires its own exact GGUF-derived graph/profile analysis; no dimensions may be inferred from the Phi README or manifest.
5. The reviewed repository root does not expose a dependency lock for the Phi-specific converter path. Its dependencies and toolchain are not transferable evidence for Gemma 3.
6. The external project's ANE-residency and performance statements remain third-party claims. They are not MYAGENT validation evidence and do not replace ADR-137's MLComputeUnits.all request/observed-placement distinction.

### 8.4 Core ML boundary and acceptance

Apple's Unified Conversion API lists TensorFlow/PyTorch graph/model representations (including TorchScript and ExportedProgram), not GGUF. A model-specific bridge must reconstruct the graph and map the exact GGUF tensors. The first spike must prove source identity, tensor mapping, tokenizer/chat-template identity, numerical/logit parity, Core ML package load and generation against the same source GGUF. ANE use remains unknown unless supported telemetry proves it.

### 8.5 Stable rejection reason-code baseline

The reason codes in Section 5 remain documentation proposals, not runtime constants or public API responses. Reconcile them with the Backend error taxonomy before any runtime route or converter API is added.

## 9. Next bounded action

1. Reconcile the selected Gemma 3 artifact's exact provenance and digest against the original source and preserve the local artifact unchanged.
2. Validate the current inspector's Gemma 3 architecture coverage and tensor descriptor/layout accounting against the exported inventory; do not infer parser support from `tokenizer_model=llama`.
3. Establish Gemma 3-specific tokenizer behavioral equivalence, special-token handling and chat-template parity; metadata fingerprints alone are insufficient.
4. Identify and review a Gemma 3-specific graph reconstruction/conversion implementation. Do not reuse the Phi-specific `ane-book` converter without a separate source, architecture, tensor-type and security review.
5. Pin and audit the complete converter/toolchain dependency set, then run a bounded Apple Silicon conversion, Core ML load, numerical/logit parity and generation smoke. Keep each gate separately evidenced.

**Acceptance:** T1 remains PARTIAL / BLOCKED. A developer-reported local inventory exists for the selected Gemma 3 artifact, but this documentation environment did not independently download or re-hash the file. Managed acquisition integration and the historical Phi converter review are source-level evidence only. No Gemma 3 converter is approved, no conversion fixture/package exists, and no Core ML load/generation or ANE claim is made.

## 10. MYAGENT bounded inspector implementation

Source: backend/agent/inference/gguf_compatibility_inspector.py  
Tests: backend/tests/test_gguf_compatibility_inspector.py  
Detailed contract: docs/backend/GGUF_COMPATIBILITY_INSPECTOR.md

The inspector is separate from the existing metadata parser and is exported through agent.inference. It reads only header metadata and tensor descriptors, applies independent metadata/tensor-info byte budgets, and returns immutable tensor inventory and tokenizer fingerprints. For known GGML block layouts it computes expected storage extents and validates measurable ranges without reading or dequantizing weight payloads. A successful inspection is not a compatibility approval.
