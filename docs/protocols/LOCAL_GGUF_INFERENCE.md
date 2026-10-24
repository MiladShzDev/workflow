# Local GGUF inference contract (development path)

## Status

Implementation source is committed on `main`; local validation is pending. This path is for explicit developer-selected local files and an already-installed `llama.cpp` CLI. It does not make runtime acquisition or installation available and does not change Phase 25.7 acceptance.

## Desktop flow

1. The user selects one `.gguf` file through the native file picker.
2. Desktop submits the exact selected absolute path and prompt to `POST /api/v1/native-inference/gguf/generate`.
3. Backend validates that the path is absolute, resolves to a readable regular non-symlink file, has a `.gguf` suffix, and is non-empty and no larger than 64 GiB.
4. Backend requires the already-resolved executable from `MYAGENT_LLAMA_CPP_EXECUTABLE` or the existing validated managed-runtime pointer. It never downloads or installs an executable.
5. Backend invokes the executable with an argument list (no shell), bounded prompt/token counts and a 10-minute generation timeout. A timeout kills the child process.
6. Desktop displays the returned response or a stable error code.

The CLI loads the selected GGUF for the request. This first implementation does not keep a model resident between prompts; each prompt starts a CLI process and may reload the model.

## Download-to-inference connection

After the existing Hugging Face download endpoint verifies the pinned commit metadata and SHA-256, the Desktop selects the returned local artifact path in the GGUF runner. The download store must already exist and be configured through `MYAGENT_MODEL_STORE_ROOT`; this feature does not create directories implicitly. The user must still have a configured, compatible llama.cpp executable.

## API contract

`POST /api/v1/native-inference/gguf/generate`

Request keys: `model_path` (absolute local path), `prompt` (1–100,000 characters), optional `max_tokens` (1–2,048; default 512).

Successful responses include `status=completed`, `model_loaded=true`, `generation_enabled=true`, `model_path`, `response`, and `runtime_acquisition_enabled=false`.

Errors return a stable `detail.code`; the API does not return raw subprocess stderr or execute prompt text through a shell.

## Boundaries and known limitations

- Local file access is explicit user intent; the backend revalidates every submitted path.
- This adapter does not prove model compatibility before process launch; the actual CLI exit/response is the smoke signal.
- CLI stdout is returned as the generated response; llama.cpp builds with different CLI behavior may require adapter adjustments.
- The model is not persistently resident, and no unload/cancel control is exposed in the UI yet.
- This path does not route model output into Agent Core actions or mutate Workspace.
- Runtime catalog acquisition, runtime installation/activation, production trust configuration, replay checkpoint provisioning, Provider Router integration and packaged E2E remain separate release gates.

## Validation

Added tests:
- `backend/tests/test_gguf_inference.py`
- GGUF generation API cases in `backend/tests/test_native_inference_api.py`

These tests have not yet been run locally. Do not claim generation works on a real model until local unit/API tests and a real local GGUF smoke test pass.
