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

## 8. Next bounded action

Do not start T2 artifact lifecycle or T3 native adapter against an assumed model. Run a converter-feasibility spike on Apple Silicon for exploratory `llama`. If no exact-GGUF conversion toolchain can be verified, revise ADR-137/contract scope before implementation rather than silently converting a different checkpoint.

**Acceptance:** T1 is PARTIAL / BLOCKED. No Core ML model family is supported, no converter is approved, no conversion fixture exists, and no ANE execution/performance claim is made.
