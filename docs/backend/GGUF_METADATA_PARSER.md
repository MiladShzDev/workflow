# GGUF Metadata Parser

**Status:** Implemented in source; local validation pending.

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

No local tests were run in the implementation session. From `backend/`, run:

```bash
python -m unittest tests.test_gguf_metadata_parser tests.test_native_inference_foundation
```

Record the actual local command output in `docs/history/VALIDATION_LOG.md`. Do not treat source changes or automated remote checks as local validation evidence.

## Remaining work

- Validate against representative real GGUF files and the GGUF specification.
- Decide how parser calls are restricted to the approved model roots at the service/API boundary.
- Integrate parsed metadata with resource estimates without treating metadata as proof of runtime compatibility.
- Implement and validate the llama.cpp adapter as a separate milestone.
