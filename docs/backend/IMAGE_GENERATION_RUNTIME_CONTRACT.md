# Batch 3 — Local Apple Silicon Image Generation Runtime

**Implementation state:** source committed on `main`; local validation and real-device generation are pending.  
**Selected engine:** MLX-Gen `0.38.0`, through its public `mlxgen` CLI.  
**Execution target:** macOS Apple Silicon with Metal explicitly reported as supported.  
**Original Batch 3 scope:** text-to-image only. Batch 4 extends the same pinned runtime with capability-gated image-to-image and inpainting; LoRA UX, video, automatic routing and remote execution remain excluded.

## Engine decision

MLX-Gen is selected because it provides a unified public `mlxgen generate` command, a model capability inspection command, local-path model support, JSONL runtime events, and Apple MLX-backed model execution. The adapter intentionally uses the CLI integration boundary documented by MLX-Gen rather than importing model-family internals. Its documented Python API remains available for a later warm-worker optimization, but is not used in this first integration. The selected release is published as an Apple Silicon/MLX package on PyPI and the public CLI documents local model paths, capability inspection and JSONL generation events: https://pypi.org/project/mlx-gen/0.38.0/ and https://www.lpalbou.info/mlx-gen/api/.

The adapter pins `mlx-gen==0.38.0` and rejects any other runtime release. It requires the executable at:

```text
<MYAGENT_APP_STATE_ROOT>/runtimes/mlx-gen/bin/mlxgen
```

The optional `MYAGENT_MLXGEN_EXECUTABLE` override is accepted only when the resolved executable remains inside the managed runtime root. No executable is resolved from arbitrary PATH entries.

## Runtime provisioning

Runtime provisioning is separate from model acquisition. It is deliberately not performed at application startup or implicitly by a generation request.

After the user has provisioned Managed Inference Storage, install the pinned runtime into the managed runtime directory on an Apple Silicon Mac:

```bash
RUNTIME_ROOT="$HOME/.myagent/runtimes/mlx-gen"
python3 -m venv "$RUNTIME_ROOT"
"$RUNTIME_ROOT/bin/python" -m pip install --upgrade pip
"$RUNTIME_ROOT/bin/python" -m pip install "mlx-gen==0.38.0"
"$RUNTIME_ROOT/bin/mlxgen" --help
```

The default macOS app-state root is `$HOME/.myagent`; if the user configured another app-state root in Local AI Setup, replace the path above with that root's `runtimes/mlx-gen` child. The runtime must print the pinned MLX-Gen release label in `mlxgen --help`. A runtime that is absent, outside the managed root, not executable, or on another version fails closed.

The runtime package itself is not downloaded by the Hugging Face model package task. This avoids confusing executable/runtime installation with model download consent.

## Reuse of Local AI Setup model acquisition

Image models use the existing Hugging Face model package lifecycle. No second downloader, progress journal, credential store, resume implementation, or model directory is introduced.

- Existing endpoint: `POST /api/v1/native-inference/hugging-face/model-download-tasks`.
- Existing task manager and journal: `HuggingFaceModelPackageTaskManager`.
- Existing downloader and managed destination: `HuggingFaceModelPackageDownloader` under `ManagedInferenceStorage.model_root`.
- New optional request field: `package_type: "mlx_image"`; omitted/default remains `"gguf"`.
- Existing explicit consent, pinned revision, metadata review, Keychain/OAuth credential handling, bounded package size, resumable partial files, task cancellation, progress and restart recovery remain shared.
- The package downloader keeps the GGUF parser gate for GGUF packages. MLX image packages skip GGUF parsing and publish a distinct completion marker status: `downloaded_and_digest_verified`.
- Hugging Face files backed by Git blobs (for example small JSON configs) can be reviewed by their pinned `blobId`; the downloader verifies the Git object SHA-1 header and also records the computed SHA-256. LFS files continue to use source SHA-256. Nested relative paths are accepted with traversal and symlink protections.
- Only a completed marker with `package_type=mlx_image` appears in `GET /api/v1/image-generation/models`.

The Local AI Setup service exposes `packageType: 'mlx_image'` for callers that select an image model. Existing GGUF callers omit it and retain their existing payload and behavior.

## Model activation and capability evidence

1. The user downloads an exact Hugging Face `repo_id + revision` through Local AI Setup.
2. `GET /api/v1/image-generation/models` lists completed image packages in the same managed model store.
3. `POST /api/v1/image-generation/activate` accepts only `repo_id` and immutable 40-character revision.
4. Activation verifies macOS, arm64, Metal support, the pinned runtime version, the package completion marker, every model file's size and SHA-256, and the model's `text-to-image` capability via `mlxgen capabilities --model <local-path>`. Available RAM is recorded as diagnostic telemetry, not used as a hard admission gate.
5. Activation returns a fingerprinted model/runtime selection in `declared` state. It does not claim a model is loaded or that generation has already succeeded. Activation selections are held in Backend process memory; after a Backend restart, the model must be activated again.
6. The first successful generation registers `IMAGE_GENERATION` as `VERIFIED` in the existing `MultimodalCapabilityRegistry`, bound to the exact runtime and model fingerprints. Later requests must resolve that exact manual selection. A changed runtime or package invalidates the selection.

There is no fixed available-RAM admission threshold. Model-specific memory needs can exceed the device's available memory; generation may therefore fail with a runtime allocation/OOM error or timeout. The adapter still serializes generation, bounds image dimensions, enforces a timeout, and cleans up its temporary process/output lifecycle. It does not guarantee that a model fits in memory.

## Generation and asset lifecycle

`POST /api/v1/image-generation/generate` accepts the exact activated model/runtime fingerprints, prompt, request/conversation IDs, optional dimensions and optional seed.

- Offline subprocess execution: the adapter sets `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, disables telemetry and passes no Hugging Face credentials. This blocks the supported Hugging Face/Transformers download paths; it is not an OS-level network sandbox, so network-isolation acceptance remains mandatory.
- One generation at a time per Backend process; 30-minute hard timeout; subprocess is terminated/reaped on cancellation or timeout.
- Prompt is bounded to 8,000 characters. Width/height are bounded to 64–1,024 and at most 1,048,576 pixels. Seed is bounded to an unsigned 32-bit integer.
- The adapter uses the model-native default quality settings; it does not invent a universal steps/guidance preset across model families.
- Output is written only to a private temporary directory below app state, decoded/validated by the existing `ChatAssetManager`, and registered as a transient `purpose=generated` asset with request/conversation ownership. If the PNG exceeds the ChatAssetManager byte limit, it is normalized to WebP before registration.
- Generation does not persist the image. Existing authenticated Chat Asset save flow remains the only path to durable storage.


## Manually managed local model folders

The image inventory also discovers direct child folders copied into the configured managed model root. This path is intended for local MLX model layouts that are compatible with the pinned MLX-Gen 0.38.0 CLI; it is not a universal model-format adapter.

- Discovery accepts either a root `config.json` JSON object or the explicitly recognized FLUX.2 Klein Diffusers layout: `model_index.json` with `_class_name=Flux2KleinPipeline` plus `transformer/config.json` with `_class_name=Flux2Transformer2DModel`. Both layouts also require at least one non-empty `.safetensors` file. This structural admission is inventory-only; it does not assert MLX-Gen compatibility. Discovery is read-only and does not hash, move, rewrite or delete model content.
- Hidden/reserved directories, completed Hugging Face package folders, symlinks, special files and paths outside the canonical model root are rejected. Recursive inventory is capped at 20,000 regular files.
- The API returns a stable folder-derived `repo_id=local-folder:<folder-name>` and deterministic 40-character synthetic revision. Desktop uses the existing exact repo/revision activation payload; it never submits an absolute model path.
- Activation resolves the folder again under the managed root, validates its inventory and asks the pinned runtime for explicit `text-to-image` support. Only that runtime probe can admit the candidate; listing alone remains `generation_enabled=false`.
- The activation fingerprint binds sorted relative file names, sizes, mtime/ctime and inode. Generation and editing re-inventory the same folder and reject a changed fingerprint. Both paths share the existing adapter and process lock.
- Hugging Face manifest-backed model activation remains unchanged. Unsupported or incomplete folder layouts fail closed.

**Validation:** Regression source covers direct-folder discovery, stable identity, traversal/revision mismatch, hidden/reserved/package exclusions, incomplete layouts and symlink rejection. Local Backend test execution, compile checks and real FLUX activation/generation/editing remain pending. This is not an end-to-end acceptance claim.

## API surface

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/v1/image-generation/models` | List completed MLX image packages in shared model storage |
| POST | `/api/v1/image-generation/activate` | Verify and activate one exact model revision |
| POST | `/api/v1/image-generation/generate` | Generate one image and return an opaque transient asset |

All image-generation routes require the local Desktop client authentication dependency. No local filesystem path is returned to Desktop.

## Validation status and acceptance still required

Source regressions are committed for:
- MLX-Gen model identity and capability parsing;
- offline environment and credential exclusion;
- non-LFS Git blob and nested-file package acquisition;
- existing GGUF download behavior remains the default package type;
- the existing Local AI Setup package endpoint accepts the optional image package type.

**Not yet validated locally:** Python tests, Python compilation, Ruff/format checks, Desktop formatting/tests, runtime installation, model activation, a real generated image, asset retrieval/save, cancellation, timeout, low-memory runtime behavior and network isolation. Do not advertise image generation as accepted until these checks and a real Apple Silicon generation are completed.

Recommended focused Backend command (from `backend/`):

```bash
python -m unittest \
  tests.test_model_source_contract \
  tests.test_hugging_face_review \
  tests.test_hugging_face_model_package_download \
  tests.test_hugging_face_model_package_recovery \
  tests.test_native_inference_download_api \
  tests.test_image_generation_mlx -v
python -m compileall -q agent/inference/model_sources.py agent/inference/model_package_downloader.py agent/inference/hugging_face_model_package_tasks.py agent/inference/image_generation_mlx.py agent/inference/hugging_face_review.py api/native_inference.py api/image_generation.py main.py tests/test_model_source_contract.py tests/test_hugging_face_review.py tests/test_hugging_face_model_package_download.py tests/test_native_inference_download_api.py tests/test_image_generation_mlx.py
git diff --check
```

Desktop service regression and formatting (from `desktop/`):

```bash
dart format --set-exit-if-changed lib/services/native_inference_service.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart
```

Manual acceptance on the target Mac must install the pinned runtime, download one exact model through Local AI Setup, activate it, generate a PNG, confirm transient asset metadata/content, explicitly save it, and verify the saved asset after restart. Also verify no network requests occur during activation/generation and that cancellation leaves no child process or temporary output.

## Batch 4 — Local image editing extension

**Runtime:** The existing pinned MLX-Gen 0.38.0 managed CLI remains the only execution engine. Batch 4 adds image-to-image and conditional inpainting to the existing adapter; it does not add another runtime, downloader, model store or asset store.

### Capability admission

- Activation inspects the exact downloaded model's MLX-Gen capabilities JSON. Editing is declared only when the public task explicitly includes image-to-image.
- The selected model's advertised internal modes determine whether instruction/reference editing (edit-reference) and/or latent variation (latent-img2img) are available.
- Inpainting is offered only when the same capability response explicitly reports supports_mask=true (or an equivalent explicit inpaint/masked-edit support flag). No inference from model name, description or family is allowed.
- A successful local edit registers verified IMAGE_EDITING evidence for the exact runtime/model fingerprints. The capability registry merges distinct verified tasks for the same exact model while rejecting duplicate evidence for a task.

### Request and asset contract

- POST /api/v1/image-generation/edit accepts an opaque request-owned source_asset_id, exact activation fingerprints, prompt, explicit mode, and optional mask asset ID, strength and seed.
- Source and mask bytes are read from ChatAssetManager only after request/conversation ownership checks. No local path is returned to Desktop or Provider.
- Image-to-image uses the MLX-Gen public generate --image ... --i2i-mode contract. Latent variation accepts an optional bounded image_strength and otherwise uses the model/runtime default; edit/reference mode rejects it.
- Inpainting requires one source and one mask, exact matching raster dimensions, and an exact model capability with mask support. The mask is normalized to a one-channel binary PNG: white pixels are repainted and black pixels are preserved. Masked edit rejects latent strength.
- The source asset is never overwritten. The output is decoded and registered as a distinct transient generated asset with source_asset_id lineage. It remains unsaved until the existing explicit authenticated save action.
- The existing serial execution lock, offline environment, managed executable validation, 30-minute timeout, cancellation/reaping and temporary-directory cleanup are reused.

### Validation status

Focused regression source covers explicit task/mode/mask capability parsing and registry evidence merging. Local Backend tests, compilation, real MLX-Gen 0.38.0 CLI capability probing, image-to-image visual QA, inpainting visual QA, cancellation/timeout and save/reload remain required. Runtime documentation describes these CLI routes, but this does not establish that a specific installed model supports them or that its visual quality passed local QA.

### Batch 4 focused local validation commands

From backend/:

```bash
python -m unittest tests.test_image_generation_mlx tests.test_image_generation_api tests.test_multimodal_capabilities tests.test_chat_asset_manager tests.test_chat_asset_api -v
python -m compileall -q agent/inference/image_generation_mlx.py agent/inference/multimodal_capabilities.py api/image_generation.py tests/test_image_generation_mlx.py tests/test_image_generation_api.py tests/test_multimodal_capabilities.py
ruff check agent/inference/image_generation_mlx.py agent/inference/multimodal_capabilities.py api/image_generation.py tests/test_image_generation_mlx.py tests/test_multimodal_capabilities.py
git diff --check 18461776f061470cd30122a1a6bfa10787f55015..HEAD
```

From desktop/:

```bash
dart format --set-exit-if-changed lib/services/native_inference_service.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart
```

Manual Apple Silicon acceptance must use one exact activated model whose capability output includes image-to-image and, for inpainting, supports_mask=true. Verify original-source bytes/digest are unchanged, output has a distinct asset ID and source_asset_id lineage, transient output remains unsaved, explicit save/reload succeeds, and cancellation/timeout leaves no child process or temporary directory. No acceptance is inferred from mocked tests or capability metadata alone.


## 2026-11-19 — Unified Local Provider inventory integration

- Completed MLX image packages and eligible direct model folders are reconciled into the same managed Local Provider registry used by other discovered local model artifacts.
- The image inventory includes the canonical managed path for safe Local Provider identity reconciliation. Direct local image folders also expose their resolved path; the existing synthetic repository/revision identity remains the activation contract and is unchanged.
- image-generation is an architecture-declared specialty only. It does not mark the Provider enabled, does not prove MLX-Gen compatibility and does not enable generation. The exact model still requires the existing explicit MLX-Gen Prepare/Activate probe and successful generation evidence.
- Desktop presents image models in the unified Downloaded Models card list rather than a separate image-model section.
- Local Backend tests, Flutter tests/format/analyzer and real Apple Silicon FLUX acceptance remain pending.

## Typed Image Generation Provider registry (ADR-090; local validation pending)

The MLX-Gen image Provider lifecycle is not a generic `ProviderDefinition` or `ProviderFactory` binding. It uses the dedicated persistent `ImageGenerationProviderStore` and the existing specialized `MlxGenImageGenerationAdapter`.

The authenticated API surface is:
- `GET /api/v1/image-generation/providers`
- `POST /api/v1/image-generation/providers`
- `PATCH /api/v1/image-generation/providers/{provider_id}`
- `DELETE /api/v1/image-generation/providers/{provider_id}`

Provider identity binds `mlxgen_mlx`, model ID, repository ID, pinned revision, runtime fingerprint and model fingerprint. The store contains no filesystem path. Add requires a matching downloaded artifact and live activation; records start disabled. Enable requires VERIFIED image-generation evidence for the same fingerprint pair. Disable/remove affect only Provider metadata; model packages and Chat assets are untouched.

The model inventory joins the typed Provider state and current in-process capability evidence for Desktop selection. Generate/Edit remain exclusively on the existing MLX-Gen adapter and ChatAssetManager paths. The focused local Backend and Desktop validation commands are recorded in the Validation Log; they have not yet been executed for this change.

**Execution-time enforcement:** Generate/Edit re-check the typed Provider registry. If a Provider record exists, execution must match its exact runtime/model fingerprints. A disabled Provider may pass only the declared first-generation verification probe; subsequent generation and all edits are rejected until the Provider is enabled. An enabled Provider with stale fingerprints is rejected rather than silently rebound. The model inventory marks a Provider executable only when its persisted enabled state, current activation fingerprints and VERIFIED capability evidence all match.
