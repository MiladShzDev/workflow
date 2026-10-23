# Native model source contract — Batch 1

## Scope

This batch establishes typed metadata and deterministic validation for two source families:
Ollama model identifiers and Hugging Face repository/revision/file references. Every source
also carries a trust tier (`curated` or `user_supplied`). This is a contract layer only:
it does not contact either service, download files, authenticate model content, or enable
generation.

## Safety rules

- Ollama references are identifiers, never arbitrary URLs or shell fragments.
- Hugging Face references require `owner/repository`, a full immutable 40-character commit
  SHA, and one explicit filename. Branches such as `main` are rejected to prevent a mutable
  reference from silently changing after review.
- SHA-256 values are syntax-checked and normalized. They are not evidence of authenticity
  until compared with independently trusted metadata.
- Metadata links must be HTTPS and cannot contain credentials or URL fragments.
- `curated` is a catalog classification, not a trust assertion by itself. A curated entry
  must still be backed by an independently reviewed catalog/signature policy before it can
  be presented as verified.
- `user_supplied` is allowed, but must not bypass file inspection, digest checks, license
  review, resource planning, consent, or runtime compatibility checks.
- This batch intentionally does not fetch model artifacts, call Ollama, install a runtime,
  load a model, or enable the provider generation route.

## Validation

Run from `backend/`:

```bash
python -m unittest tests.test_model_source_contract -v
```

This test suite validates identifier and metadata contracts only. Native Inference and Phase
25.7 remain OPEN / NOT ACCEPTED until source acquisition, candidate-bound consent, artifact
integrity, model lifecycle, provider routing, and end-to-end local validation are complete.
