## 2026-11-16 — Local GGUF image analysis path (SOURCE COMMITTED; APP BUILD + LOCAL VALIDATION PENDING)

Ordinary Local Chat now has an image-attachment route for GGUF Providers. The Desktop composer accepts JPEG, PNG and WebP images up to 4 MiB and sends them only to the local Backend. The new `POST /api/v1/native-inference/gguf/vision-generate` endpoint validates the image payload, requires the verified app-bundled `llama-server`, and resolves exactly one auxiliary `mmproj` GGUF beside the selected main model. Missing or ambiguous projectors fail closed. The image is sent as a base64 data URL to a one-request `llama-server` bound to 127.0.0.1; the process is terminated after the response/cancellation. Image bytes are not written to a temporary file or added to conversation history. The existing text-only `/gguf/generate` → `llama-cli` path is unchanged. This feature is ordinary Local Chat only; it does not change the text-only Computer Use model boundary.

The macOS candidate build, candidate preflight, app staging, signed inventory and bundled-runtime verifier now include an optional `llama-server` executable. Its digest, nested code signature and arm64 architecture are checked independently. If the current installed .app does not contain a verified `llama-server`, text generation remains available and image analysis returns `MULTIMODAL_RUNTIME_NOT_AVAILABLE`. Rebuild and sign the .app after producing a fresh candidate before testing image analysis.

The pinned llama.cpp revision's own `docs/multimodal/gemma3.md` labels Gemma 3 vision support as very experimental/demo-only. The source path is implemented but not accepted as production-ready: local tests, a fresh signed app build, and a real Gemma 3 4B image smoke test remain pending. The image adapter requires exactly one mmproj sidecar in the same directory as the selected model; multiple sidecars are rejected rather than guessed.

## 2026-11-16 — GGUF model inventory excludes projector sidecars (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Hugging Face packages may contain both a text-generation model and an auxiliary multimodal projector (for example, `mmproj-model-f16-4B.gguf`). A projector is a sidecar consumed together with a compatible main model by a multimodal runtime; it is not a standalone chat model. The managed-model inventory therefore excludes filenames containing a delimited `mmproj` or `projector` marker, while retaining the downloaded bytes and package manifest. Desktop also excludes these paths from Local Provider creation and the chat provider selector, including previously saved Provider definitions. Manual GGUF file selection rejects projector sidecars. Backend inference rejects a projector path with `AUXILIARY_GGUF_ARTIFACT_NOT_RUNNABLE` rather than passing it to llama.cpp as the primary model.

This is a text-chat inventory rule, not deletion of the sidecar or implementation of multimodal inference. The main GGUF remains independently selectable. Existing projector Provider definitions are preserved in configuration but hidden from the chat selector; users may remove obsolete definitions from Provider management. Local Backend/Flutter validation and a real Gemma generation check remain pending; no PASS is claimed.

## 2026-10-28 — Bundled runtime verification integrated (LOCAL VALIDATION REQUIRED)

The macOS Desktop passes its own `.app` path to Backend. Runtime bootstrap selects only the bundled llama.cpp entrypoint, and the generation API checks pinned source metadata, inventory digest/size, nested/outer code signatures, and arm64 before invoking GGUFInferenceService. `ready_for_generation` remains false until a real non-empty response is produced. These source changes have not yet been validated by local Python tests, an Xcode build, or real-model generation. Publisher Team ID trust pin/notarization and the complete four-engine release gate remain open.

---

## 2026-10-25 — Explicit Ollama model pull path added (VALIDATION PENDING)

The Native Inference screen now offers an explicit-consent action to request a model pull from the already-running loopback Ollama daemon through `POST /api/v1/native-inference/ollama/pull`. The backend validates the model identifier, restricts the target to the configured loopback Ollama endpoint, and waits for Ollama's successful pull response. Focused service tests were added but have not been executed locally. This downloads a model only when Ollama is already installed and running; it does not install the Ollama runtime, provide streaming progress/cancellation, or close the app-managed runtime acquisition gap. Runtime/llama.cpp acquisition remains blocked by the empty trusted runtime config and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

# Local GGUF inference contract (development path)

**Required follow-up:** this is a transitional adapter, not the accepted user setup flow. MYAGENT must acquire/install its runtime and create managed storage from the Desktop UI; users must not be instructed to install llama.cpp separately or pre-create/configure model directories. Follow `docs/protocols/APP_MANAGED_DEPENDENCY_SETUP.md` and `docs/protocols/RUNTIME_DEPENDENCY_LIFECYCLE.md`.

## Status

Implementation source is committed on `main`; local validation is pending. This path is for explicit developer-selected local files and an already-installed `llama.cpp` CLI. It does not make runtime acquisition or installation available and does not change Phase 25.7 acceptance.

## Desktop flow

1. The user selects one `.gguf` file through the native file picker.
2. Desktop submits the exact selected absolute path and prompt to `POST /api/v1/native-inference/gguf/generate`.
3. Backend validates that the path is absolute, resolves to a readable regular non-symlink file, has a `.gguf` suffix, and is non-empty and no larger than 64 GiB.
4. When launched by the macOS Desktop app, Backend resolves only `Contents/Frameworks/InferenceEngines/llama.cpp/bin/llama-cli` from `MYAGENT_APP_BUNDLE_PATH`; it does not fall back to `MYAGENT_LLAMA_CPP_EXECUTABLE`, PATH, or a managed external runtime.
5. Before invocation, Backend validates the staged inventory and candidate metadata, the pinned llama.cpp source revision, exact executable path, SHA-256 and size, nested and outer `codesign` verification, and arm64 architecture. Any failed check returns HTTP 503 `BUNDLED_RUNTIME_NOT_VERIFIED` without launching inference.
6. After those gates pass, Backend invokes the executable with an argument list (no shell), bounded prompt/token counts and a 10-minute generation timeout. A timeout kills the child process. A non-empty response marks the in-process real-generation verification flag; it resets on backend restart.
6. Desktop displays the returned response or a stable error code.

The CLI loads the selected GGUF for the request. This first implementation does not keep a model resident between prompts; each prompt starts a CLI process and may reload the model.

## Download-to-inference connection

After the existing Hugging Face download endpoint verifies the pinned commit metadata and SHA-256, the Desktop selects the returned local artifact path in the GGUF runner. The macOS launcher configures `MYAGENT_MODEL_STORE_ROOT` under app-managed user storage. The llama.cpp executable must be staged and signed inside the app bundle; a shell-configured executable or managed external runtime cannot enable prompt generation from the Desktop app.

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


## In-screen local prompt runner (2026-10-25; VALIDATION PENDING)

The Native Inference setup screen now lists GGUF files in app-managed model storage, selects the just-downloaded artifact when it appears in that listing, and exposes a prompt/response panel that calls the existing `POST /api/v1/native-inference/gguf/generate` service. This avoids requiring the user to leave the setup screen just to test a downloaded model. The UI is still a one-prompt runner, not a persistent multi-turn conversation, and it uses only an already-configured runtime. If the runtime is unavailable, the action stays disabled; this UI change does not download/install dependencies or enable runtime acquisition.

Validation is pending. Run the focused Flutter service/screen tests, `flutter analyze`, full `flutter test`, and a real local GGUF smoke test. Do not infer real inference readiness from the source change alone.


## Opt-in real download-to-generation E2E (2026-10-25; VALIDATION PENDING)

Added `backend/tests/test_native_inference_real_model_e2e.py`. When explicitly enabled, it provisions app-managed storage, reviews one GGUF file at an immutable Hugging Face commit, downloads it through the real bounded downloader, asserts the returned SHA-256 matches the reviewed digest, then sends a real prompt through `POST /api/v1/native-inference/gguf/generate` using an already-configured executable. It does not install or acquire llama.cpp. The test is skipped unless `MYAGENT_RUN_REAL_MODEL_E2E=1` is set and requires `MYAGENT_E2E_HF_REPO_ID`, `MYAGENT_E2E_HF_REVISION`, `MYAGENT_E2E_HF_FILENAME`, and `MYAGENT_LLAMA_CPP_EXECUTABLE`. It can download a large model and requires sufficient disk/RAM and network access. Source commit: `154e662a85cfde1759767a5c6ef3531d3bc3181b`. The assistant has not run this test; real download/generation remains unverified, and Phase 25.7 remains OPEN / NOT ACCEPTED.

## Public model catalog and device recommendations (2026-10-25; VALIDATION PENDING)

Read-only catalog APIs:
- GET /api/v1/native-inference/hugging-face/catalog/search?q=... searches public GGUF model metadata.
- GET /api/v1/native-inference/hugging-face/catalog/detail?repo_id=... returns a pinned revision, metadata and GGUF file sizes/digests when upstream exposes them.
- GET /api/v1/native-inference/models/recommendations?q=... ranks candidates using reported GGUF size, measured RAM, conservative runtime headroom and upstream popularity.
- GET /api/v1/native-inference/ollama/catalog/search?q=... searches the public Ollama library page; it is distinct from /ollama/models, which lists locally installed models.

Catalog data is user-supplied metadata, not a trust decision. Search/detail/recommendation never download or load artifacts. Hugging Face artifacts still require immutable-revision review, explicit consent and SHA-256 verification through the existing downloader. Resource-fit estimates are advisory, not guarantees. Ollama catalog results currently provide public library metadata and do not pull models or install the Ollama runtime.

macOS profiling queries system_profiler -json SPDisplaysDataType with a timeout. GPU identity and explicitly reported dedicated VRAM totals are exposed separately from available device memory; Apple Silicon unified memory is not mislabeled as free VRAM. Backend/API and Flutter regression tests were added but have NOT been run by the assistant. GitHub Actions attempts failed before runner allocation (no steps executed), and local checkout is blocked by DNS in this environment. Actual macOS probing and real local model E2E remain unverified. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-11-16 — Saved Desktop hardware tuning applied to GGUF generation (SOURCE UPDATED; VALIDATION PENDING)

- The ProviderPanel GGUF path now loads the persisted Local AI Setup tuning before dispatch and supplies `max_tokens`, `threads`, `gpu_layers`, and `context_size` to the existing generation API.
- The API/backend already validates these numeric inputs and maps them to llama.cpp's `--threads`, `--n-gpu-layers`, and `--ctx-size` arguments. The new Desktop settings layer does not bypass those checks.
- First-run settings are CPU-only. Automatic GPU offload is resolved from the backend's Metal capability snapshot when the user saves the tuning. Ollama remains on its independent runtime path.
- Added focused settings-store tests. Local Flutter formatting, tests/analyzer and a real-model GGUF smoke test remain required; source wiring alone does not establish runtime acceptance.
