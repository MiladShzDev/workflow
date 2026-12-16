# Native model source contract — Batch 2: Ollama discovery

## Behavior

`GET /api/v1/native-inference/ollama/models` lists models already installed in a local Ollama
service. The service endpoint defaults to `http://127.0.0.1:11434`; an optional
`MYAGENT_OLLAMA_BASE_URL` override is accepted only when it points to a loopback host.
The HTTP client ignores proxy environment variables and uses a short timeout.

Returned model entries are classified as `user_supplied`. Discovery does not imply that the
model is safe, licensed for a particular use, compatible with the runtime, or approved for
generation. Invalid responses and invalid model identifiers fail closed.

## Explicit non-goals

This endpoint does not call Ollama `/api/pull` or `/api/generate`, does not download/install
anything, and does not enable Provider routing. The endpoint reports these disabled states
explicitly. Hugging Face acquisition and candidate-bound consent remain separate pending work.

## Local validation

From `backend/`:

```bash
python -m unittest tests.test_model_source_contract tests.test_ollama_discovery -v
python -m compileall -q agent/inference api tests
```

Tests mock HTTP and do not require an Ollama daemon. Run them locally before treating this
batch as validated. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.
