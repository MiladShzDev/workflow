# GGUF Compatibility Inspector

**Status:** Source implemented; focused synthetic-fixture tests passed in an isolated local scratch harness. Real-model inspection and Apple Silicon conversion validation remain pending.  
**Contract:** LGCF-ANE-1 / LGCF-ANE-T1

## Purpose and boundary

GGUFCompatibilityInspector provides the additional bounded inventory required by T1 without changing GGUFMetadataParser. It reads the GGUF header, selected metadata values and tensor-info descriptors. It never seeks into or reads tensor payload bytes, loads a model runtime, imports model-supplied code, or produces a conversion-eligibility decision.

The API is available from agent.inference:

    from agent.inference import GGUFCompatibilityInspector
    inventory = GGUFCompatibilityInspector().inspect("/approved/models/model.gguf")

The caller remains responsible for approved-root path inspection before passing a model path, following the existing ModelInspector boundary.

## Returned inventory

- Container: resolved path, file size, GGUF version, architecture, model name, file type and declared alignment.
- Tensor descriptors: every tensor's name, dimensions, raw GGML type code and relative data offset, plus a type-code histogram and known type labels.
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

Rejects non-.gguf suffixes, symlinks/non-regular paths, malformed/truncated data, invalid UTF-8, duplicate metadata keys/tensor names, unsupported value types, invalid boolean encodings, wrong tokenizer array element types, invalid alignment, zero tensor dimensions, misaligned tensor offsets and offsets outside the tensor-data region.

Unknown GGML tensor type codes are preserved as numeric codes and labeled UNKNOWN_<code>; the inspector does not reject them merely because its display-name map is older than GGML.

## Managed package acquisition integration

For the existing explicit-consent package_type=gguf workflow, HuggingFaceModelPackageDownloader runs GGUFCompatibilityInspector after GGUFMetadataParser for each downloaded .gguf file. The completion marker and task result persist tensor names, dimensions, raw GGML type codes/labels, offsets, type counts and tokenizer fingerprints/special-token/template digests. The serialized report is limited to 16 MiB. Inspection or report-size failure prevents completion-marker publication. Existing completion status and non-ready/non-generation semantics remain unchanged.

This is diagnostic inventory only. It does not approve model families or converters, inspect tensor payload bytes, validate tensor storage lengths/overlap, or enable inference. No model is downloaded merely by invoking this inspector; acquisition still requires the existing explicit-consent workflow.

## Explicit non-goals / remaining validation

- Does not calculate each tensor's encoded byte length or prove that payload ranges are non-overlapping/in-bounds beyond validating each start offset.
- Does not read/dequantize weight blocks or infer all mixed-quantization semantics from the filename or general.file_type.
- Does not reconstruct the computation graph or prove Core ML operator support.
- Does not prove tokenizer runtime equivalence, chat-template execution semantics or generation parity.
- Does not admit any model family/quantization or approve a converter.

A successful inventory is evidence for compatibility review only, not a conversion-ready/ready state.

## Focused tests

backend/tests/test_gguf_compatibility_inspector.py covers descriptor and tokenizer inventory, deterministic tokenizer fingerprinting, duplicate names/keys, invalid alignment/offsets, excessive tensor count, tokenizer array cardinality/type errors, invalid boolean encoding, out-of-range special IDs, symlink rejection and suffix validation.

The existing GGUFMetadataParser implementation and its behavior remain unchanged.
