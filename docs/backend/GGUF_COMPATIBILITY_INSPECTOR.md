## 2026-12-06 — Gemma 3 architecture metadata inventory added (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The bounded inspector now captures a selected Gemma 3 metadata set used by the pinned llama.cpp Gemma 3 loader/writer snapshot `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`: core dimensions, attention head/key/value dimensions, RMS epsilon, sliding-window configuration, RoPE dimensions/frequencies and final-logit soft-capping. Integer-valued dimensions/configuration keys and floating-point scale/epsilon keys are type-checked separately; non-finite values and invalid ranges are rejected. Zero is preserved for `gemma3.attention.sliding_window` because the pinned Gemma 3 loader treats a zero window as disabled. The sliding-window pattern is retained as a bounded type/count/SHA-256 fingerprint for boolean arrays; the supported positive scalar pattern form is retained as a scalar. Values are persisted in the managed GGUF package compatibility report and completion marker.

This is architecture metadata inventory only. It does not validate the complete Gemma 3 metadata schema, tensor-to-operator mapping, graph reconstruction, Q4_0 numerical decoding, tokenizer behavior, Core ML conversion or ANE execution. The selected metadata list is pinned to the source revision above and must be expanded only with reviewed upstream evidence. Local pytest/Ruff/compileall for this batch are pending.

---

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

# GGUF Compatibility Inspector

**Status:** Focused synthetic pytest/Ruff/compileall validation PASS (developer-reported). A developer-reported Gemma 3 real-artifact inventory is recorded above; converter feasibility and Apple Silicon conversion validation remain pending.  
**Contract:** LGCF-ANE-1 / LGCF-ANE-T1

## Purpose and boundary

GGUFCompatibilityInspector provides the additional bounded inventory required by T1 without changing GGUFMetadataParser. It reads the GGUF header, selected metadata values and tensor-info descriptors. For recognized GGML types it derives expected tensor storage extents from a block-layout table pinned to llama.cpp revision `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`, computes the aligned tensor-data section offset from the reader's absolute byte count (which already includes the fixed 24-byte header) plus tensor descriptors, counting the fixed header exactly once, then validates in-region bounds and non-overlap. It never seeks into or reads tensor payload bytes, loads a model runtime, imports model-supplied code, or produces a conversion-eligibility decision.

The API is available from agent.inference:

    from agent.inference import GGUFCompatibilityInspector
    inventory = GGUFCompatibilityInspector().inspect("/approved/models/model.gguf")

The caller remains responsible for approved-root path inspection before passing a model path, following the existing ModelInspector boundary.

## Returned inventory

- Container: resolved path, file size, GGUF version, architecture, model name, file type and declared alignment.
- Gemma 3 architecture metadata: selected dimensions, attention head/key/value parameters, RMS epsilon, sliding-window/SWA pattern, RoPE dimensions/frequencies and final-logit soft-capping. Integer and float metadata types are validated separately; the pattern is represented as a scalar or a boolean-array fingerprint. Source revision is recorded. These fields are not a full model-profile validator.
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
