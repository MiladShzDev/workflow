# LGCF-ANE-T1 — Local GGUF / Core ML Compatibility and Feasibility Matrix

**Contract:** LGCF-ANE-1  
**Architecture decision:** ADR-137  
**Status:** PARTIAL / BLOCKED — inventory and rejection policy documented; no model family admitted  
**Date:** 2026-12-06

## 1. Decision summary

The repository does not yet provide enough source-model metadata or a verified conversion path to admit any GGUF-origin model for Core ML conversion. The bounded GGUF parser does not inspect tensor payloads, per-tensor quantization layouts, tokenizer vocabularies, special-token IDs, chat templates, or an executable model graph.

Apple Core ML Tools Unified Conversion API documents TensorFlow and PyTorch graph/model inputs (including TorchScript and ExportedProgram), not GGUF as a source format. Core ML Tools alone is therefore not a GGUF-to-Core-ML converter. A reviewed bridge from the exact GGUF artifact to a supported source representation, preserving semantics and provenance, is missing.

**No architecture/quantization combination is approved.** GGUF architecture `llama` is the first exploratory family because the parser has limited `llama.*` metadata keys; this does not prove that all Llama variants or any quantization can be converted. No representative model fixture or converter version is selected.

## 2. Existing parser inventory

Source: `backend/agent/inference/gguf_parser.py`  
Tests: `backend/tests/test_gguf_metadata_parser.py`  
Domain documentation: `docs/backend/GGUF_METADATA_PARSER.md`

The parser:
- Accepts GGUF versions 2 and 3.
- Reads at most 8 MiB of header/metadata, up to 4,096 metadata keys, 1 MiB strings and 1,000,000 array elements.
- Rejects symlink/non-regular paths, malformed/truncated metadata, unsupported value types and unsupported versions.
- Never reads tensor payloads.
- Extracts only `general.architecture`, `general.name`, `llama.context_length`, `llama.block_count`, `llama.embedding_length`, `general.file_type`, and `tokenizer.ggml.model`.
- Exposes tensor count and metadata key count, but not tensor names, shapes, tensor-level types, or quantization variants.

This is adequate for bounded inspection/planning; it is not a conversion-eligibility inspector.

## 3. Compatibility matrix

| Dimension | Evidence in repository | Core ML feasibility | Disposition |
|---|---|---|---|
| Host platform | Apple Silicon macOS scope; no Core ML adapter or host probe | Requires native macOS integration and target-host validation | BLOCKED |
| GGUF container | Parser supports v2/v3 and bounded metadata only | Container recognition does not provide a Core ML source graph | INSPECTABLE, NOT CONVERTIBLE |
| Architecture | `general.architecture` string; no converter allowlist | Architecture-specific graph/export support must be proven | UNKNOWN; llama exploratory |
| Model-family variants | Parser's context/block/embedding keys are hard-coded to `llama.*` | Llama-derived architecture IDs are not interchangeable by assumption | UNKNOWN |
| Quantization | `general.file_type` integer only; no tensor-level inspection | File-level enum cannot prove per-tensor quantization/layout or numeric fidelity | BLOCKED |
| Tokenizer | `tokenizer.ggml.model` string only | Vocabulary, merges, added tokens, token IDs, BOS/EOS, special tokens and chat template are unverified | BLOCKED |
| Operators / graph | Parser does not inspect tensors or build an operator graph | Core ML MIL/operator coverage cannot be assessed | BLOCKED |
| Source weights / provenance | Local GGUF artifact identity; no validated inverse/export bridge | Converting unrelated upstream PyTorch weights is not conversion of the exact selected GGUF | BLOCKED |
| Converter | No GGUF-to-Core-ML converter pinned or registered | Core ML Tools alone consumes TensorFlow/PyTorch graph forms | BLOCKED |
| Conversion fixture | Existing parser fixtures are synthetic header-only GGUF files | No real conversion fixture or output package exists | NOT AVAILABLE |
| Runtime / generation | Existing adapter is llama.cpp CLI; no Core ML Swift adapter | Model load, tokenizer loop, KV-cache/state and generation are unproven | BLOCKED |
| ANE placement | No Core ML execution or telemetry | All-compute-units request does not prove ANE placement | NOT VERIFIED |

## 4. Initial candidate policy

- **Exploratory family:** GGUF architecture `llama` only.
- **Approved families:** none.
- **Representative model:** not selected.
- **Approved quantizations/tokenizer profiles/operator layouts:** none.
- **Pinned converter/toolchain:** none.

A model may be selected only after conversion is demonstrated against the exact GGUF source artifact. Evidence must bind source identity and SHA-256, GGUF version, precise architecture variant, tensor-level quantization, tokenizer assets/IDs/template, converter source revision and dependencies, conversion options, Core ML package digest, target macOS/Xcode versions and deterministic generation comparison. An upstream HF checkpoint with similar branding is not an acceptable substitute unless equivalence and provenance are independently proven.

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
2. Add a separate bounded inspector for tokenizer identity/assets, special-token IDs, chat template, tensor names/shapes/types and quantization layout. Do not weaken the current parser or read arbitrary unbounded tensor data.
3. Identify a fixed, reviewed converter that consumes the exact GGUF artifact (or a rigorously verified derivative); pin immutable source revision and dependencies.
4. Demonstrate operator/tensor-layout compatibility and deterministic rejection of unsupported features.
5. Produce a conversion fixture and `.mlpackage` on Apple Silicon macOS without modifying source GGUF.
6. Verify tokenizer and generation equivalence against Native GGUF on fixed prompts and documented tolerances.
7. Record model load/generation smoke. ANE use remains unknown unless supported telemetry proves it.

## 8. External converter feasibility evidence (exploratory; not approved)

### 8.1 Candidate implementation

Public research identified `videlalvaro/ane-book` as a model-specific GGUF-to-Core-ML/ANE porting implementation. Its published Phi-4-mini workflow identifies the input as `Phi-4-mini-instruct.Q8_0.gguf` and describes these steps:

1. Read GGUF metadata and tensor inventory using the GGUF reader.
2. Reconstruct the model's PyTorch graph with model-specific tensor-name/shape mapping.
3. Dequantize Q8_0 blocks before assigning weights to the reconstructed graph.
4. Convert graph shards to Core ML `mlprogram` with Core ML Tools 9.
5. Compile packages with Xcode's `coremlcompiler`, then validate compute placement and numerical parity against a reference implementation.

This is a bespoke model port, not a generic GGUF importer. The source project README reports a Phi-4-mini Q8_0 conversion workflow and macOS 15 / Xcode 16 / Core ML Tools 9 environment. These are third-party claims and have not been independently reproduced in MYAGENT.

### 8.2 First controlled spike candidate (not admitted)

| Field | Candidate | Evidence / limitation |
|---|---|---|
| Model family | Microsoft Phi-4-mini-instruct (Phi-3-compatible GGUF architecture metadata) | External converter publishes a Phi-4-mini-specific path; does not prove all Phi-3/Phi-4 variants |
| Artifact | `unsloth/Phi-4-mini-instruct-GGUF` / `Phi-4-mini-instruct.Q8_0.gguf` | Hugging Face file page reports revision `78eb92a` and SHA-256 `26188c6050d525376a88b04514c236c5e28a36730f1e936f2a00314212b7ba42`; bytes/digest not locally verified |
| Quantization | Q8_0 only | External recipe explicitly dequantizes Q8_0; no Q4/Q5/Q6 or mixed-layout approval |
| Tokenizer | Phi-4-mini tokenizer and chat template | Not compared against GGUF metadata/token IDs/special tokens/template in a local fixture |
| Converter candidate | `videlalvaro/ane-book` Phi-4-mini-specific scripts | Public repository currently referenced by mutable `main`; immutable commit, full source review, dependency lock and license compatibility check remain outstanding |
| Core ML toolchain candidate | Xcode 16 / macOS 15 / Core ML Tools 9 | External recipe's stated environment only; exact Xcode build, Python runtime and package hashes are not pinned |
| Status | EXPLORATORY ONLY | No model family, quantization or converter is approved for product use |

### 8.3 Feasibility constraints discovered

- Apple's Unified Conversion API lists TensorFlow and PyTorch graph/model representations (including TorchScript and ExportedProgram) as source inputs; it does not list GGUF. The conversion bridge therefore includes architecture-specific graph reconstruction and exact tensor mapping, not merely a call to `coremltools.convert(GGUF)`.
- The external recipe's Q8_0 dequantization is quantization-specific. It cannot be used as evidence for other GGUF tensor types, mixed tensor layouts or arbitrary model variants.
- Successful package compilation alone is insufficient. The spike must prove tensor mapping, tokenizer/chat-template identity, deterministic logits/token parity against the exact source GGUF, package load, generation and supported compute-plan evidence.
- The published recipe's ANE placement claims are not adopted as MYAGENT acceptance criteria. MYAGENT's ADR-137 contract continues to request `MLComputeUnits.all` and must report observed placement only when supported telemetry establishes it.
- The external converter's source revision and dependencies have not yet been pinned or reviewed. Do not vendor or execute it in production paths before source/security/license review.

### 8.4 Stable rejection reason-code baseline

The matrix's proposed reason codes are retained as the T1 baseline for review. They remain documentation identifiers only; they are not runtime constants or public API responses until reconciled with the Backend error taxonomy in a later contract review. In particular, the first spike must deterministically distinguish unsupported host, architecture/variant, tensor quantization/layout, tokenizer contract, operator graph, provenance, converter pinning, missing fixture and failed conversion smoke.

## 9. Next bounded action

Do not start T2 artifact lifecycle or T3 native adapter. Run a time-boxed, isolated Apple Silicon feasibility spike for the Phi-4-mini Q8_0 candidate above. First pin an immutable converter commit and dependency set, review its source/license/security posture, and verify the exact GGUF artifact digest. Then inspect tokenizer/tensor metadata and run one deterministic conversion plus source-vs-Core-ML numerical/generation comparison. If any of those gates cannot be satisfied, retain the blocked status and revise ADR-137/contract scope before implementation rather than substituting an upstream checkpoint or another quantization silently.

**Acceptance:** T1 is PARTIAL / BLOCKED. Phi-4-mini Q8_0 is an exploratory spike candidate only; no Core ML model family is supported, no converter is approved or immutably pinned, no MYAGENT conversion fixture exists, and no local conversion/model-load/generation or ANE execution/performance claim is made.
