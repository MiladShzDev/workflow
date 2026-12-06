# GGUF Compatibility Inspector

**Status:** Source correction committed; developer-local pytest/Ruff revalidation pending (compileall passed on the pre-correction source). Real-model inspection and Apple Silicon conversion validation remain pending.  
**Contract:** LGCF-ANE-1 / LGCF-ANE-T1

## Purpose and boundary

GGUFCompatibilityInspector provides the additional bounded inventory required by T1 without changing GGUFMetadataParser. It reads the GGUF header, selected metadata values and tensor-info descriptors. For recognized GGML types it derives expected tensor storage extents from a block-layout table pinned to llama.cpp revision `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`, computes the aligned tensor-data section offset from the reader's absolute byte count (which already includes the fixed 24-byte header) plus tensor descriptors, counting the fixed header exactly once, then validates in-region bounds and non-overlap. It never seeks into or reads tensor payload bytes, loads a model runtime, imports model-supplied code, or produces a conversion-eligibility decision.

The API is available from agent.inference:

    from agent.inference import GGUFCompatibilityInspector
    inventory = GGUFCompatibilityInspector().inspect("/approved/models/model.gguf")

The caller remains responsible for approved-root path inspection before passing a model path, following the existing ModelInspector boundary.

## Returned inventory

- Container: resolved path, file size, GGUF version, architecture, model name, file type and declared alignment.
- Tensor descriptors: every tensor's name, dimensions, raw GGML type code and relative data offset, plus a type-code histogram and known type labels. Recognized types also include computed `storage_size_bytes`; the inventory reports whether every tensor type was measurable and lists unknown type codes.
- Tokenizer identity: model/pre-tokenizer, counts and SHA-256 fingerprints for tokens, scores, token types, merges and added tokens.
- Special-token contract: BOS/EOS/unknown/separator/padding IDs, add-BOS/add-EOS flags, and a computed in-range check when vocabulary and IDs are present.
- Prompt/tokenizer assets: SHA-256 of tokenizer.chat_template and embedded tokenizer.huggingface.json, when present.

Array fingerprints hash the original encoded array element representation in order; the inspector does not retain the vocabulary/merge arrays in memory.

## Defensive limits and rejection behavior

| Boundary | Limit |
|---|---:|
| Metadata/header read budget | 16 MiB |
| Tensor-info read budget | 32 MiB |
| Metadata keys | 4,096 |
| Tensor descriptors | 100,000 |
| Individual strings | 1 MiB (tensor names: 64 bytes; metadata keys: 65,535 bytes) |
| Array elements | 1,000,000 |
| Tensor rank | 1–4 dimensions |
| Declared alignment | power of two, 1–4,096 bytes |

Rejects non-.gguf suffixes, symlinks/non-regular paths, malformed/truncated data, invalid UTF-8, duplicate metadata keys/tensor names, unsupported value types, invalid boolean encodings, wrong tokenizer array element types, invalid alignment, zero tensor dimensions, misaligned tensor offsets, known-type dimensions that are not block-aligned, known tensor storage ranges outside the tensor-data region, and overlaps between measurable tensor ranges.

Unknown GGML tensor type codes are preserved as numeric codes and labeled UNKNOWN_<code>; the inspector does not reject them merely because its display-name map is older than GGML. Their storage size remains null and `tensor_payload_layout_complete` is false, so unknown types cannot be treated as fully layout-validated.

## Managed package acquisition integration

For the existing explicit-consent package_type=gguf workflow, HuggingFaceModelPackageDownloader runs GGUFCompatibilityInspector after GGUFMetadataParser for each downloaded .gguf file. The completion marker and task result persist tensor names, dimensions, raw GGML type codes/labels, offsets, computed storage sizes where known, layout-completeness/unknown-type indicators, type counts and tokenizer fingerprints/special-token/template digests. The serialized report is limited to 16 MiB and records the exact GGML layout source revision. Inspection or report-size failure prevents completion-marker publication. Existing completion status and non-ready/non-generation semantics remain unchanged.

This is diagnostic inventory only. It does not approve model families or converters, read or dequantize tensor payload bytes, verify payload contents/checksums per tensor, or enable inference. Exact extents are derived only for the pinned known-type table; an unknown type makes the overall layout incomplete. No model is downloaded merely by invoking this inspector; acquisition still requires the existing explicit-consent workflow.

## Explicit non-goals / remaining validation

- Does not inspect tensor payload contents, dequantize weights, validate per-block numerical encodings or establish mixed-quantization semantics.
- Does not read/dequantize weight blocks or infer all mixed-quantization semantics from the filename or general.file_type.
- Does not reconstruct the computation graph or prove Core ML operator support.
- Does not prove tokenizer runtime equivalence, chat-template execution semantics or generation parity.
- Does not admit any model family/quantization or approve a converter.

A successful inventory is evidence for compatibility review only, not a conversion-ready/ready state.

## Focused tests

backend/tests/test_gguf_compatibility_inspector.py covers descriptor and tokenizer inventory, deterministic tokenizer fingerprinting, duplicate names/keys, invalid alignment/offsets, excessive tensor count, tokenizer array cardinality/type errors, invalid boolean encoding, out-of-range special IDs, symlink rejection and suffix validation. The new storage-layout regressions cover computed Q8_0/F16 extents, out-of-bounds ranges, overlaps, block-dimension divisibility and unknown-type fail-closed reporting. Local execution of the expanded suite is pending.

The existing GGUFMetadataParser implementation and its behavior remain unchanged.
