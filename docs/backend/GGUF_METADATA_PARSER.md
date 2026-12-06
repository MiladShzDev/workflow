# GGUF Metadata Parser

**Status:** Parser and planning pipeline implemented in source; bounded tokenizer extraction tests, Ruff, compileall and real-GGUF extraction commands PASS (developer-reported). Manual review of extracted artifacts and broader compatibility gates remain pending.

## Scope

`GGUFMetadataParser` reads the GGUF header and bounded metadata key/value entries. It does not load tensor payloads, import a model runtime, or activate a model. It extracts selected fields when present: architecture, model name, context length, block count, embedding length, file type, tokenizer model, format version, tensor count and metadata count.

## Safety limits

- Accepts GGUF versions 2 and 3 only.
- Reads at most 8 MiB per parse operation.
- Limits metadata keys to 4,096 and strings to 1 MiB.
- Limits array elements to 1,000,000 and tensor count to 10,000,000.
- Rejects malformed/truncated metadata, invalid UTF-8, unsupported value types, nested arrays, symlink paths and non-`.gguf` suffixes.
- Reads metadata only; it does not follow tensor offsets or deserialize tensor data.

These limits are defensive defaults, not a guarantee that every valid GGUF variant is accepted. Unknown metadata types fail closed.

## Tests added

`backend/tests/test_gguf_metadata_parser.py` covers selected metadata extraction, tensor-payload non-consumption, invalid magic/version, excessive metadata count, truncated input and suffix rejection.

## Validation

The implementation-session validation was initially pending. The developer subsequently reported the focused parser command passing locally: `python -m unittest tests.test_gguf_metadata_parser` (**10 passed**), with targeted Ruff and compileall also passing. The exact evidence and scope limits are recorded in `docs/history/VALIDATION_LOG.md`. The broader `tests.test_native_inference_foundation` selection was not part of this reported run.

## ADR-137 — bounded tokenizer sample extraction

GGUFMetadataParser.extract_tokenizer_sample(path, sample_ids=()) streams the embedded tokenizer vocabulary twice and retains only the first 16 entries, explicitly requested IDs and the special-token IDs declared in GGUF metadata. It returns exact token strings, vocabulary count, tokenizer model label, special-token IDs and add-BOS/add-EOS flags. The extractor enforces the existing 8 MiB metadata budget, 1 MiB per-string limit, 4 KiB per retained token, 64 retained entries and a 1,000,000-element array ceiling. It rejects duplicate metadata keys, non-string token arrays, invalid UTF-8, out-of-range requested/special IDs and a file that changes during inspection. It never reads tensor payloads or evaluates the chat template.

The command writes a new JSON file with mode 0600 on POSIX and refuses to overwrite an existing destination:

\`\`\`bash
python -m scripts.inspect_gguf_tokenizer \\
  --model "/path/to/gemma-3-4b-it-q4_0.gguf" \\
  --output-json "/path/to/gemma-3-4b-it-q4_0.tokenizer-sample.json" \\
  --token-id 100 \\
  --token-id 1000
\`\`\`

The first 16 vocabulary entries and all available special-token strings are included automatically. Add further IDs only when investigating a particular token. The separate inert chat-template command remains:

\`\`\`bash
python -m scripts.inspect_gguf_chat_template \\
  --model "/path/to/gemma-3-4b-it-q4_0.gguf" \\
  --output-template "/path/to/gemma-3-4b-it-q4_0.chat-template.txt"
\`\`\`

Review both outputs as data only. Do not execute Jinja, treat the GGUF tokenizer label as proof of canonical Gemma parity, or infer missing merges/added-token data.

Developer-reported local validation from backend/ is PASS for the following commands:

```bash
python -m unittest tests.test_gguf_metadata_parser
ruff check agent/inference/gguf_parser.py scripts/inspect_gguf_tokenizer.py tests/test_gguf_metadata_parser.py
python -m compileall -q agent/inference/gguf_parser.py scripts/inspect_gguf_tokenizer.py tests/test_gguf_metadata_parser.py
```

Reported result: 10 unittest tests passed, Ruff reported All checks passed!, and compileall exited without diagnostics. The tokenizer sample and inert chat-template extraction commands also completed successfully against the selected real GGUF. Exact output and remaining review limits are recorded in `docs/history/VALIDATION_LOG.md`. This is not a canonical tokenizer parity or Core ML/ANE validation PASS.

## Remaining work

- Validate against representative real GGUF files and the GGUF specification.
- Validate the planning pipeline against representative real GGUF files and the GGUF specification.
- Implement and validate the llama.cpp adapter as a separate milestone.
- Implement and validate the llama.cpp adapter as a separate milestone.


## Approved-root planning pipeline

`GGUFPlanningService` now enforces this order: `ModelInspector` checks approved-root containment and symlink policy; only the resolved path returned by inspection is passed to `GGUFMetadataParser`; the resulting metadata is passed to `ResourcePlanner`. Rejected inspection candidates fail before parsing.

The planner scales its configured context-memory reserve relative to a 4096-token baseline when a positive GGUF context length is available. This remains a coarse advisory heuristic, not a KV-cache calculation or runtime-compatibility proof. A metadata path mismatch is rejected.

Focused regression coverage is in `backend/tests/test_gguf_planning_pipeline.py`. From `backend/`, run:

```bash
python -m unittest tests.test_gguf_planning_pipeline tests.test_gguf_metadata_parser tests.test_native_inference_foundation
```

This command has not been run by the implementation session; record local output before treating the batch as validated.


## llama.cpp CLI adapter

`LlamaCppCliAdapter` is implemented in source but not yet locally validated. It requires an explicitly configured absolute executable path and uses the existing approved-root GGUF planning service before launch. It does not install runtime dependencies, call a shell, or integrate with the Provider Router. Generation runs in a child process with a timeout, bounded output capture, one active generation per adapter, and terminate/kill cancellation. The runtime process exiting is the current unload boundary.

The registry's `RUNTIME_AVAILABLE` result means only that the configured executable exists and is executable; it does not prove version compatibility, model compatibility, GPU/Metal support, or successful generation.

Run from `backend/`:

```bash
python -m unittest tests.test_llama_cpp_adapter tests.test_gguf_planning_pipeline tests.test_gguf_metadata_parser tests.test_native_inference_foundation
```

Then smoke-test with a real GGUF model and a verified llama.cpp build on macOS before enabling it in application routing.


## Related T1 compatibility inventory

The existing parser remains metadata-only. For the separate tensor-descriptor/tokenizer fingerprint inventory used by ADR-137 LGCF-ANE-T1, see docs/backend/GGUF_COMPATIBILITY_INSPECTOR.md. The compatibility inspector does not replace this parser and does not read tensor payloads.


## ADR-138 — bounded inert chat-template extraction

GGUFMetadataParser.extract_chat_template(path) extracts only the tokenizer.chat_template metadata string into a dedicated immutable result containing the resolved model path, GGUF version, exact template text, UTF-8 byte count and SHA-256 digest. It enforces the existing 8 MiB metadata budget, the metadata-key/string bounds, and an additional 256 KiB chat-template ceiling. Missing, duplicate, wrong-type, malformed or oversized template metadata fails closed.

The standalone command python -m scripts.inspect_gguf_chat_template writes the exact template to a new output file (no overwrite; mode 0600 on POSIX) and reports the digest. The template is treated strictly as inert text: no Jinja evaluation, model-code import, runtime launch or tensor-payload read occurs. A literal json_schema match is a review aid only and does not prove that the candidate llama.cpp parser applies the schema.

Focused regressions are in backend/tests/test_gguf_metadata_parser.py. Developer-reported local validation passed: 10 unittest tests, targeted Ruff and targeted compileall. The real-GGUF inert template extraction command also completed and its SHA-256 matched the inventoried fingerprint. This validates the extraction tooling only; it does not validate template execution, llama.cpp schema handling or model runtime acceptance. See `docs/history/VALIDATION_LOG.md`.
