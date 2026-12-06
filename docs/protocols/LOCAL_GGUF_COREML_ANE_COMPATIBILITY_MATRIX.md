## 2026-12-06 — Developer-reported real Gemma 3 4B IT GGUF inventory (OBSERVATION ONLY; NOT T1 ACCEPTANCE)

A developer-local artifact inspection was supplied for `gemma-3-4b-it-q4_0.gguf`. The script compared the computed SHA-256 with the expected digest, inspected the GGUF with `GGUFCompatibilityInspector`, checked that file size and modification time did not change during inspection, and exported a JSON inventory.

- SHA-256: `76aed0a8285b83102f18b5d60e53c70d09eb4e9917a20ce8956bd546452b56e2` (matched the developer-provided expected digest).
- File size: 3,155,051,328 bytes; GGUF version 3; architecture `gemma3`.
- Tensor inventory: 444 tensors — F32: 205, F16: 1, Q4_0: 238.
- Tensor payload layout: complete according to the inspector; unknown type codes: none.
- Tokenizer metadata: model `llama`, pre-tokenizer `default`, vocabulary count 262,144; BOS=2, EOS=1, padding=0, unknown=3.
- Inventory JSON was written to the developer's external model volume as `gemma-3-4b-it-q4_0.inventory.json`.

**Evidence classification:** developer-reported local output; the documentation environment did not independently access or re-hash the model file. This artifact is Gemma 3, not the Phi-4-mini Q8_0 exploratory candidate currently described in this matrix. The inventory does not establish model provenance/license, converter compatibility, tokenizer behavioral parity, operator/graph reconstruction, Core ML conversion, model loading, generation parity, or ANE execution. The `tokenizer_model=llama` field is recorded as GGUF metadata only and must not be interpreted as proof of tokenizer equivalence.

**Disposition:** real-artifact inventory evidence is now available for this Gemma 3 file, but it is not an admitted T1 representative model. No architecture/quantization profile or converter is approved; LGCF-ANE-T1 remains PARTIAL / BLOCKED.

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
**Status:** PARTIAL / BLOCKED — bounded inspector integrated with managed GGUF package validation; no model family or converter admitted  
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
| Architecture | `general.architecture` string; no converter allowlist | Architecture-specific graph/export support must be proven | UNKNOWN; llama exploratory |
| Model-family variants | Parser's context/block/embedding keys are hard-coded to `llama.*` | Llama-derived architecture IDs are not interchangeable by assumption | UNKNOWN |
| Quantization | Inspector reports raw GGML type codes/histogram and computes expected byte extents for known block layouts; unknown codes remain unmeasurable | Payload contents, mixed-layout semantics, numerical fidelity and converter acceptance remain unproven | PARTIALLY INSPECTABLE; BLOCKED |
| Tokenizer | Inspector fingerprints tokens/scores/types/merges/added tokens and records model/pre, special IDs, BOS/EOS flags and template/embedded JSON digests | Fingerprints do not prove tokenizer implementation behavior, external tokenizer equivalence or prompt-generation parity | PARTIALLY INSPECTABLE; BLOCKED |
| Operators / graph | Tensor descriptors are inventoried; GGUF does not supply an executable graph in this path | Architecture-specific graph reconstruction and Core ML MIL/operator coverage remain unproven | BLOCKED |
| Source weights / provenance | Local GGUF artifact identity; no validated inverse/export bridge | Converting unrelated upstream PyTorch weights is not conversion of the exact selected GGUF | BLOCKED |
| Converter | No GGUF-to-Core-ML converter pinned or registered | Core ML Tools alone consumes TensorFlow/PyTorch graph forms | BLOCKED |
| Conversion fixture | Existing parser fixtures are synthetic header-only GGUF files | No real conversion fixture or output package exists | NOT AVAILABLE |
| Runtime / generation | Existing adapter is llama.cpp CLI; no Core ML Swift adapter | Model load, tokenizer loop, KV-cache/state and generation are unproven | BLOCKED |
| ANE placement | No Core ML execution or telemetry | All-compute-units request does not prove ANE placement | NOT VERIFIED |

## 4. Initial candidate policy

- **Exploratory family:** Phi-4-mini-instruct / GGUF architecture metadata expected to identify a Phi-3-family implementation; exact artifact metadata is not yet inspected.
- **Approved families:** none.
- **Representative candidate (not admitted):** bartowski/microsoft_Phi-4-mini-instruct-GGUF, file microsoft_Phi-4-mini-instruct-Q8_0.gguf.
- **Reported artifact identity:** file commit a77779a2c9afa2596e34e5bef6518e1bea6ee408; size 4,084,611,456 bytes; SHA-256 a12f242c4ee379b9da91673e5d78b30bfacfe4fd86a0b2259d2ecad5d93cb6c7. This is source-page metadata only; bytes and digest have not been locally verified.
- **Approved quantizations/tokenizer profiles/operator layouts:** none.
- **Pinned converter review target (not approved):** videlalvaro/ane-book@3cf5969eda414832e0cb6c58e3372400fc3c6277, MIT license.

The earlier unsloth/Phi-4-mini-instruct-GGUF candidate recorded in the initial research note is superseded: the external converter's Phi-4-mini model README explicitly points to the bartowski repository and the differently named Q8_0 file above. The converter snapshot has an immutable commit and an MIT license, but source review found unsafe/unbounded GGUF parsing, architecture fallbacks, partial tensor-type handling and no pinned dependency lock in the reviewed root. It is not approved for use.

A model may be selected only after the exact GGUF bytes and SHA-256 are verified, the new inspector inventories that artifact, tensor byte sizes/layouts and architecture variant are reconciled, tokenizer fingerprints and behavior are compared, and a reviewed converter/toolchain produces a Core ML artifact with deterministic parity. An upstream HF checkpoint with similar branding is not an acceptable substitute.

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

### 8.2 Concrete Phi-4-mini Q8_0 artifact lead (not admitted)

| Field | Candidate | Evidence / limitation |
|---|---|---|
| Model family | Microsoft Phi-4-mini-instruct; GGUF card identifies phi3 architecture | Does not establish compatibility of every Phi-3-family variant |
| Artifact | bartowski/microsoft_Phi-4-mini-instruct-GGUF / microsoft_Phi-4-mini-instruct-Q8_0.gguf | File commit a77779a2c9afa2596e34e5bef6518e1bea6ee408; 4,084,611,456 bytes; reported SHA-256 a12f242c4ee379b9da91673e5d78b30bfacfe4fd86a0b2259d2ecad5d93cb6c7; not downloaded/rehashed locally |
| Quantization | Q8_0 file label | Tensor-level mix/layout must be read from the exact artifact; Q8_0 filename alone is not proof every tensor is Q8_0 |
| Tokenizer | Phi-4-mini GGUF tokenizer/template | Not inspected on the actual file; tokenizer parity not run |
| Converter | videlalvaro/ane-book@3cf5969eda414832e0cb6c58e3372400fc3c6277 | Immutable revision and MIT license inspected; rejected for adoption pending hardening and dependency pinning |
| Toolchain | README says macOS 15+, Xcode 16+, Core ML Tools 9 and Xcode Python | Exact versions/builds and dependency hashes are not pinned |
| Status | EXPLORATORY ONLY | No model family, quantization or converter is approved |

### 8.3 Review findings that block adoption

1. The converter's GGUFModel parser uses a custom reader without comparable byte/count budgets, strict short-read checks or tensor-info bounds; metadata arrays are materialized as Python lists. This is not acceptable for untrusted model input without a hardened parsing boundary.
2. GGUFModel.config supplies fallback architecture dimensions and tokenizer IDs when metadata is absent. Silent fallback can build a structurally plausible but semantically incorrect model; MYAGENT requires explicit required metadata and fail-closed rejection.
3. The reviewed get_tensor implementation handles only a subset of GGML tensor type codes (F32, F16, Q8_0, Q4_K, Q6_K and Q1_0 branches). This does not establish support for all tensors in the selected artifact or for mixed quantization.
4. The Phi model README distinguishes a 32-head / 96-dimension-head / 100,352-vocabulary export profile from a checked-in runtime manifest with 24 heads / 128-dimension-head / 200,064 vocabulary. The README says these profiles must not be mixed. The exact candidate GGUF must be inspected before selecting a graph profile.
5. The reviewed repository root does not expose a dependency lock for the converter path. The Phi export script imports NumPy, PyTorch and Core ML Tools and invokes xcrun coremlcompiler; exact Python packages, Xcode build and toolchain hashes are not pinned.
6. The external project's ANE-residency and performance statements remain third-party claims. They are not MYAGENT validation evidence and do not replace ADR-137's MLComputeUnits.all request/observed-placement distinction.

### 8.4 Core ML boundary and acceptance

Apple's Unified Conversion API lists TensorFlow/PyTorch graph/model representations (including TorchScript and ExportedProgram), not GGUF. A model-specific bridge must reconstruct the graph and map the exact GGUF tensors. The first spike must prove source identity, tensor mapping, tokenizer/chat-template identity, numerical/logit parity, Core ML package load and generation against the same source GGUF. ANE use remains unknown unless supported telemetry proves it.

### 8.5 Stable rejection reason-code baseline

The reason codes in Section 5 remain documentation proposals, not runtime constants or public API responses. Reconcile them with the Backend error taxonomy before any runtime route or converter API is added.

## 9. Next bounded action

1. Complete local Backend validation of the synthetic package-acquisition integration; no real model acquisition is required for this source/test milestone.
2. When real-artifact evidence is explicitly scheduled, acquire the exact candidate only through the existing consent-gated local model-acquisition workflow and verify byte count/SHA-256 before inspecting it.
3. Export the bounded inventory from the completion marker for tensor/tokenizer comparison; do not retain model payload bytes in test fixtures.
4. Compare every tensor type/name/shape against the pinned converter's supported mapping and explicitly reject unsupported or mixed layouts. Resolve the two documented Phi shape profiles from GGUF metadata rather than README defaults.
5. Do not execute the external converter until its parser is replaced/hardened, architecture defaults are removed, dependency versions are locked and source/license/security review is complete. Any later Apple Silicon conversion/parity experiment remains a separate acceptance gate.

**Acceptance:** T1 remains PARTIAL / BLOCKED. The inspector implementation, managed acquisition integration and converter source review are source-level work only. No exact model file was downloaded/inspected locally, no converter is approved, no conversion fixture/package exists, and no Core ML load/generation or ANE claim is made.

## 10. MYAGENT bounded inspector implementation

Source: backend/agent/inference/gguf_compatibility_inspector.py  
Tests: backend/tests/test_gguf_compatibility_inspector.py  
Detailed contract: docs/backend/GGUF_COMPATIBILITY_INSPECTOR.md

The inspector is separate from the existing metadata parser and is exported through agent.inference. It reads only header metadata and tensor descriptors, applies independent metadata/tensor-info byte budgets, and returns immutable tensor inventory and tokenizer fingerprints. It deliberately does not calculate quantized tensor byte lengths or deserialize weight payloads. A successful inspection is not a compatibility approval.
