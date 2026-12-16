## NeMo Speech ASR driver contract (2026-11-27; source implemented; local validation pending)

`nemo-speech` is implemented only for `nemo` + `automatic_speech_recognition` on `linux/x86_64/generic/cpu`. It requires an existing app-managed Python venv with NeMo Speech and PyTorch, a local `.nemo` archive containing `model_config.yaml` and `model_weights.ckpt`, and a local 16 kHz mono uncompressed PCM WAV file. The adapter preflights archive members without extraction, rejects traversal/absolute paths, links and special files, and bounds compressed and expanded sizes, member count, audio size and duration. It restores through `ASRModel.restore_from(..., map_location='cpu')`, forces CPU execution and calls `model.transcribe(audio=[...], batch_size=1)`. The child environment disables CUDA and network-backed Hugging Face/Transformers access; the process is serialized, deadline/output bounded and cancellation-safe. Health checks verify imports and CPU selection only, not model readiness. TTS, speaker recognition, text generation, GPU, non-Linux/non-x86_64 targets, model downloads and dependency provisioning are unsupported. Local source validation and real model-backed ASR smoke are pending. Official references: https://docs.nvidia.com/nemo/speech/nightly/asr/inference.html and https://docs.nvidia.com/nemo/speech/nightly/core/api.html.

## PaddleNLP embeddings driver contract (2026-11-27; focused source validation PASS; model smoke pending)

`paddlenlp` is implemented only for `paddle` + `embeddings` on `linux/x86_64/generic/cpu`. It requires an existing app-managed Python venv with PaddlePaddle and PaddleNLP, and a local model directory containing `model_config.json`, `model_state.pdparams`, `tokenizer_config.json` and at least one tokenizer asset (`tokenizer.json`, `vocab.txt` or `sentencepiece.bpe.model`). It loads through PaddleNLP's fixed `AutoModel.from_pretrained(local_path, from_hf_hub=False)` and `AutoTokenizer.from_pretrained(local_path, from_hf_hub=False)` APIs, sets the device to CPU, and attention-mask mean-pools a rank-3 hidden-state output. The adapter accepts the managed dispatch's default generation option placeholders only; it rejects non-default token-generation/GPU-layer controls and uses a bounded context length and thread count.

Model-directory traversal, symlinks, metadata, aggregate bytes, prompt, embedding dimension, subprocess output, deadline and concurrency are bounded. Execution is offline and process-group cancellation-safe. The health check verifies Paddle/PaddleNLP imports and CPU device selection only; it does not load the selected model or claim model readiness. No GPU, other OS/architecture, training, model conversion, arbitrary Paddle graph, package installation or model acquisition is claimed. Model architecture/output compatibility and embedding quality require a real local model smoke. Official API references: https://paddlenlp.readthedocs.io/en/stable/_modules/paddlenlp/transformers/auto/modeling.html and https://paddlenlp.readthedocs.io/en/stable/source/paddlenlp.transformers.auto.tokenizer.html.

# Native Inference Engine Contract

## Phase boundary — Adapter Implementation vs Runtime Acquisition (ADR-123, 2026-11-27)

**Active phase: Phase I — Adapter Implementation.** Phase I owns the shared inference contract and source-specific drivers. It must not download, extract, install, update or provision Runtime executables, packages, environments or dependencies, and must not activate or roll back Runtime state.

**Deferred phase: Phase II — Runtime Acquisition & Installation.** Phase II owns official-source candidate resolution, explicit consent, provenance/artifact verification, dependency closure, managed installation, Registry publication, activation, rollback and recovery. Existing acquisition/provisioning code is preserved for Phase II and must not be invoked by Phase-I adapter registration or dispatch.

Adapter implementation, installability, installation, activation, runtime health, model readiness and verified generation are independent states. The 30-entry catalog and Desktop UI/cards remain unchanged. See [ADR-123](../architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md).

## Current Phase-I source status (2026-11-27)

The main-branch registry contains 30 identities: 28 source-specific drivers and two fail-closed declarations. BentoML and Ray now expose only fixed MYAGENT-owned local TorchScript embeddings paths on `linux/x86_64/generic/cpu`. Both accept the `pytorch` format and the `embeddings` task only, using an app-managed Python environment and a local approved TorchScript directory containing `model.pt`, `config.json` and `tokenizer.json`. Both rely on the upstream trusted-artifact gate for model provenance; TorchScript is executable content and must not be supplied unless approved.

BentoML creates a fixed service module in a private temporary directory and serves it only on `127.0.0.1`; it does not import user-provided Services or load BentoML model references. Ray starts a new single-node local cluster bound to loopback, caps the object store at 100 MiB and CPU resources at one, and creates only the fixed MYAGENT-owned Actor with retries disabled; it does not attach to remote clusters or accept user Worker/Actor code. Both expose a task-specific `embed_text()` method; generic `generate()` fails closed. Runtime health checks establish dependency/entrypoint availability, not model readiness.

SpeechBrain and ESPnet remain deferred because their upstream model-loading contracts rely on HyperPyYAML/configuration-driven dynamic imports or model-class construction. Deferred entries expose no supported formats/tasks/host targets and fail resolution with `ADAPTER_NOT_IMPLEMENTED`. Focused local unit/registry tests, Ruff, compileall, root diff-check, real Linux model-backed smoke and API/Desktop task dispatch for BentoML/Ray are pending.


## PaddlePaddle image-classification driver contract (2026-11-27; local validation pending)

`paddlepaddle` is implemented only for `paddle` + `image_classification` on `linux/x86_64/generic/cpu`. It accepts an existing app-managed Python venv with Paddle Inference, NumPy and Pillow, and a local combined model directory containing `inference.pdmodel`, `inference.pdiparams` and `myagent-paddle-inference.json`. The manifest is a strict application contract: input/output tensor names, fixed NCHW image dimensions, three-channel mean/std, pixel scale, RGB/BGR order, output activation (`probabilities` or `logits`) and optional class labels. The driver uses `paddle.inference.Config`, `create_predictor`, named input/output handles and CPU math threads; it does not enable GPU. It decodes one bounded image, resizes and normalizes it according to the manifest, and returns finite top-k scores. Model traversal, symlinks, model bytes/files, manifest, image bytes/pixel count, output, deadline and concurrency are bounded; subprocess execution is offline and cancellation-safe. Generic text generation, object detection, training, dynamic-graph loading, GPU and non-Linux/non-x86_64 targets are not supported. Health checks prove imports only, not model readiness. Real model/preprocessing compatibility and classification smoke remain pending. Official API references: https://paddle-inference.readthedocs.io/en/master/api_reference/python_api_doc/Config/ModelConfig.html and https://paddle-inference-docs.readthedocs.io/en/master/quick_start/python_demo.html.

---

## DeepSpeed driver contract (2026-11-27; local validation pending)

`deepspeed` is implemented only for `safetensors` + `text_generation` on `linux/x86_64/generic/cuda`. It requires an app-managed Python venv and local Transformers-compatible `config.json`, `tokenizer.json` and Safetensors weights. Only GPT-2, GPT-Neo and GPT-J causal-LM architecture identifiers are admitted, matching the documented DeepSpeed kernel-injection support used by this driver. The fixed child-process entrypoint loads with `local_files_only=True`, `trust_remote_code=False` and `use_safetensors=True`, then invokes `deepspeed.init_inference()` with `tensor_parallel.tp_size=1` and kernel injection enabled. Execution is serialized, bounded and cancellation-aware. The health probe requires DeepSpeed, Transformers, PyTorch and an available CUDA device but does not load a model or claim model readiness. No training, multi-GPU launch, CPU/macOS/Windows/ARM target, package installation or model acquisition is included. Focused local validation and real CUDA model smoke remain pending.

## ONNX Runtime BERT-style embeddings driver contract (2026-11-27; local validation pending)

`onnxruntime` is implemented only for `onnx` + `embeddings` / `feature_extraction` on `linux/x86_64/generic/cpu`. The adapter requires an app-managed Python venv containing ONNX Runtime, NumPy and Hugging Face Tokenizers, plus root-level `model.onnx`, `tokenizer.json` and `config.json`; the managed dispatch may pass either the model directory or its selected root-level `model.onnx` artifact. The graph must expose rank-2 int64 `input_ids` and `attention_mask` inputs, optionally `token_type_ids`, and a rank-3 float hidden-state output. The adapter uses the explicit CPUExecutionProvider and attention-mask mean pooling. It consumes the managed route's bounded `threads` and `context_size`, validates `max_tokens`, and rejects nonzero GPU layers. It runs offline, bounds prompt/token/model/output/deadline resources, serializes requests and terminates its owned process group on timeout/cancellation.

No arbitrary ONNX graph, text generation, vision/audio task, GPU, Windows/macOS target, model conversion or provisioning is claimed. Graph compatibility and embedding-quality smoke remain model-specific acceptance gates. The upstream API uses `InferenceSession` and explicit execution providers; see https://onnxruntime.ai/docs/api/python/api_summary and https://huggingface.co/docs/tokenizers/main/api/encoding.

## ONNX Runtime GenAI driver contract (2026-11-27)

`onnxruntime-genai` is implemented only for `onnx-genai` + `text_generation` on `darwin/arm64/macos-arm64/cpu`. The adapter requires an app-managed Python venv and a local model directory with `genai_config.json`, `model.onnx` and `tokenizer.json`. It invokes the upstream Python API in an isolated child process, uses an offline environment, limits prompt/model traversal/output/options/deadline, and owns process-group cleanup on timeout or cancellation. It returns generated tokens only (excluding the prompt).

The declared format is deliberately `onnx-genai`, not generic `onnx`. No generic ONNX graph execution, vision/audio task, Windows/Linux host, CUDA/DirectML/Metal backend, package acquisition or model download is enabled. The upstream Python API is preview; source compatibility and real model-backed smoke remain validation gates.

## Registry adapter admission validation (2026-11-27)
## ONNX Runtime GenAI model artifact preflight hardening (2026-11-27)

The `onnxruntime-genai` adapter accepts the required `genai_config.json`, `model.onnx` and `tokenizer.json` only when they are regular files at the root of the selected model directory. Nested files with matching names do not satisfy the contract. The configuration and tokenizer JSON documents must each parse to an object, with read limits of 4 MiB and 64 MiB respectively. Symlinks remain rejected and the existing model file-count and aggregate-size bounds remain in force. This is a local preflight contract only; it does not establish model integrity, provenance, installability or successful model loading.


`ManagedRuntimeInferenceAdapterRegistry.register()` rejects malformed implementation metadata before registration:

- `execution_ready` must be exactly `bool`; truthy integers and other substitutes are invalid.
- Runtime capabilities, supported formats/tasks and catalog-declared formats/tasks must be tuples of unique normalized identifiers.
- Deferred declarations require a stable lowercase snake-case `deferred_reason` and cannot expose supported formats, supported tasks or host targets.
- Implemented adapters cannot simultaneously carry a deferred reason.

This admission contract is a structural consistency check, not an installation, activation, health or model-readiness assertion. Deferred adapters continue to fail closed with `ADAPTER_NOT_IMPLEMENTED`.

## Whisper model acquisition selector — 2026-11-26

The read-only Hugging Face model detail contract exposes `package_type=whisper_cpp` only for `ggerganov/whisper.cpp` with pinned `automatic_speech_recognition` metadata. The `whisper_cpp_files` collection contains only root-level `ggml-*.bin` artifacts and carries upstream size plus available SHA-256/Git SHA-1. Desktop presents an explicit single-file choice; the existing package-task API re-reviews the selected file against the same immutable revision and the downloader independently enforces the official repository, one-file limit and ASR metadata.

The package completion marker and authenticated Whisper inventory remain the only admission path to ASR. Generic model inventory, model readiness, Runtime installation and activation are not implied by catalog visibility or successful download.


## 2026-11-26 — Batch 2 whisper.cpp ASR API and Desktop integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The source-specific whisper.cpp adapter implements bounded CLI transcription for the pinned upstream and declares only macOS 15+ arm64 CPU. The Backend now exposes an authenticated ASR-specific model inventory and multipart transcription route. The route accepts only completed digest-verified managed Whisper model packages, validates bounded WAV/MP3/FLAC/OGG input, rechecks the model SHA-256, and dispatches through the exact active whisper.cpp Runtime and execution lease with bounded request-level resource serialization.

Desktop NativeInferenceService exposes the managed model inventory and multipart transcription methods. NativeInferenceScreen now provides model selection, local audio-file selection, exact active-Runtime gating, transcription dispatch and transcript/error rendering. It reuses the existing UMRP Runtime activation path and does not introduce a parallel installer or model store. The later 2026-11-26 Whisper catalog acquisition handoff supersedes this earlier limitation with explicit verified GGML artifact selection and managed download; its local validation remains pending.

`execution_ready=True` indicates that the source-specific ASR adapter is connected to its authenticated dispatch path; it does not mean the Runtime is installed, active, healthy, or model-ready. The only declared host target remains macOS 15+ arm64 CPU. Windows and accelerator targets are not claimed.

Developer-local validation for the latest Backend API/driver changes and this Desktop integration, plus a real installed-runtime/model-backed transcription smoke, remain pending. See `docs/history/VALIDATION_LOG.md`.

Official CLI reference: https://github.com/ggml-org/whisper.cpp/blob/master/examples/cli/README.md. Pinned source/host baseline: `desktop/macos/InferenceEngines/build-lock.json`.


---

## 2026-11-26 — Batch 1 shared adapter lifecycle contract (SOURCE COMMITTED; FOCUSED MACOS VALIDATION PASS)

The existing `ManagedRuntimeInferenceAdapterRegistry` now exposes a shared runtime health/readiness contract and stable resolution failure categories without changing the existing `supports()`, `generate()` or `resolve()` call signatures.

- `RuntimeInferenceHealth` reports whether the trusted runtime probe is healthy and runtime-ready. Registry health checks are adapter-owned, bounded, and fail closed when no health probe exists.
- `RuntimeInferenceReadiness` keeps runtime readiness separate from model-specific readiness. A healthy runtime reports `model_ready=null` and `MODEL_READINESS_REQUIRES_MODEL_PROBE` until a model-specific probe has actually run; it is never promoted to model-ready by registration or executable presence alone.
- `RuntimeInferenceFailureCode` provides stable categories for missing/non-executable adapters, unsupported formats/tasks/host targets, unavailable runtime/model, resource exhaustion, deadline, cancellation, execution/response failures and health-probe failures. `resolve_with_reason()` and `resolve_for_host_with_reason()` preserve exact fail-closed reasons while legacy resolution methods retain their return behavior.
- `run_with_deadline()` enforces a 1–1800 second request deadline. Cancellation is not rewritten as timeout or swallowed; it propagates to the adapter so owned work can clean up.
- Generic managed inference accepts `timeout_seconds` from 1–1800 seconds (default 600); managed Ollama accepts 1–600 seconds (default 600), matching its inference client limit. Expiry returns HTTP 504 with `DEADLINE_EXCEEDED`. Existing request-ID cancellation continues through the canonical local inference cancellation manager.
- llama.cpp uses a bounded fixed-argument `--version` health probe and reaps the probe process on timeout/cancellation. Ollama probes only its already-owned loopback service and does not start a process as a side effect of health inspection.

This is a runtime-level health/readiness contract, not model-specific readiness or new host compatibility. Deferred declarations without health probes report health unknown and remain non-executable. Existing llama.cpp generation and the legacy registry resolution contract are preserved.

Developer-local macOS source-level validation passed against source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b`: 129 focused unittest tests, targeted Ruff, compileall and root `git diff --check`. Real installed-runtime smoke, model-specific readiness and Windows execution remain separate gates; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Batch 2 first target: managed native Ollama driver (SOURCE COMMITTED; FOCUSED MACOS SOURCE VALIDATION PASS; OPERATIONAL SMOKE PENDING)

The existing managed adapter registry now composes a source-specific `ollama` driver alongside `llama.cpp-cli`. The driver starts only the exact executable returned by the trusted active Runtime controller using fixed argv (`ollama serve`), a filtered environment, a dynamically selected loopback port and a bounded `/api/version` readiness probe. It owns the process group through Backend shutdown, bounds concurrent generation to two requests, and uses the existing local request cancellation path.

The new authenticated `POST /api/v1/native-inference/ollama/generate-managed` route requires the exact active Runtime ID `ollama`, an execution lease and an exact host-target match. The release composition selects its primary Runtime before startup with trusted `MYAGENT_PRIMARY_RUNTIME_ID=ollama`; the default remains `llama.cpp-cli`. Model identity is an Ollama model tag, not a filesystem path. The driver checks the local `/api/tags` inventory before generation, rejects cloud tags, and never invokes model pull. Only text generation is supported in this slice; vision and embeddings remain deferred.

Host gates follow official upstream documentation: macOS 14+ arm64 (CPU or Metal) and x86_64 (CPU), plus Windows 10 22H2+ x86_64 (CPU). Metal is declared only for macOS arm64; CUDA, Vulkan and other GPU backends are not declared. Official references: https://github.com/ollama/ollama/blob/main/docs/macos.mdx and https://github.com/ollama/ollama/blob/main/docs/windows.mdx.

Runtime acquisition, model download, installation, activation/recovery provisioning and real inference smoke remain separate gates. This source batch does not download or install any executable, package, model or dependency. Developer-local macOS source-level validation passed: the Ollama-specific suite recorded 156 tests PASS, and the Batch 1 regression suite re-exercised the Ollama adapter/API within 129 tests PASS. Real installed-runtime smoke and Windows execution remain pending.

---

## Clarification — declared metadata versus implemented support (2026-11-26)

For the 9 remaining deferred project declarations, the catalog format/task values are exposed only as declared_formats and declared_tasks for traceability. supported_formats and supported_tasks remain empty, supports() returns false, and resolve() cannot select these adapters. This prevents project identity or catalog metadata from being presented as implemented inference capability. A future concrete adapter must independently define and test its supported format/task matrix.

---

## 2026-11-26 — Bundled project adapter declaration state (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The app composition registers all 30 catalog identities: sixteen source-specific inference drivers (llama.cpp-cli, Ollama, whisper.cpp, faster-whisper, MLX-LM, OpenVINO, ONNX Runtime, ONNX Runtime GenAI, Piper, MLC-LLM, Transformers, vLLM, SGLang, TensorRT-LLM, DeepSpeed and ExecuTorch), plus 14 fail-closed declarations. Each deferred declaration carries a stable runtime ID, official upstream repository and catalog format/task metadata for traceability only.

A project declaration is not an executable driver. Its descriptor reports adapter_state=deferred, deferred_reason=source_specific_inference_driver_not_implemented and compatibility execution_state=adapter_not_implemented. resolve() excludes it from generation; direct generate() fails closed with ADAPTER_NOT_IMPLEMENTED. These states describe adapter implementation only and do not imply Runtime installation. Empty format/task lists remain unsupported; no host target is guessed.

This separates catalog-listed, adapter-declared, driver-implemented, host-compatible, installable, installed, active, health-verified, generation-verified and ready. Five drivers are source-implemented; the 25 deferred declarations do not yet satisfy native execution acceptance. Local validation for the latest adapter-state change is pending.

---

## 2026-11-26 — Batch 1 implementation slice: exact host-target resolution (DEVELOPER LOCAL VALIDATION PASS — macOS)

Added `RuntimeInferenceHostTarget` with exact `(os_name, architecture, abi, backend)` identity. Trusted adapter registration validates optional target declarations and rejects malformed/duplicate target tuples. Adapter descriptors expose only explicitly declared target tuples. `ManagedRuntimeInferenceAdapterRegistry.resolve_for_host()` now requires an exact model format, task and host tuple; missing target declarations or any mismatch return no adapter. The existing `resolve()` contract is unchanged for backward compatibility.

The current llama.cpp adapter does not yet declare a verified ABI/backend target matrix. Therefore this foundation does not claim that llama.cpp, or any other adapter, has gained new Windows/macOS support. Runtime-specific target declarations and the health/execution lifecycle extensions remain subsequent Batch 1 work.

Developer-provided macOS evidence against main HEAD `0b2fba0029d6740e90ecb94fac80696aa58199b1`: 10 focused unittest tests passed; targeted Ruff reported `All checks passed!`; targeted compileall completed without diagnostics; root `git diff --check` completed without diagnostics. This validates only the host-target registry slice, not Windows support or the remaining health/readiness/execution lifecycle contract.

---
## 2026-11-26 — Native adapter contract for the 30 bundled projects (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

The 30-entry Desktop asset is an upstream project identity catalog. It is not a runtime registry and does not establish installability, compatibility, execution support or readiness. At present, only `llama.cpp-cli` is registered as a managed inference adapter.

The accepted architecture is defined in ADR-121: `docs/architecture/ADR-121-native-inference-adapter-architecture.md`. The user-selected target is Windows + macOS with native local execution. Platform support is evaluated independently for each runtime, architecture, ABI and backend; a runtime that cannot prove support on a host must remain unavailable on that host.

### Adapter identity and capability contract

Each app-owned adapter must expose a stable runtime identity and explicit upstream project mapping, supported host targets, accepted model formats, inference tasks, version/dependency requirements, execution mode, health/readiness evidence, bounded execution and cancellation. The app-owned registry is `ManagedRuntimeInferenceAdapterRegistry`; no parallel registry is permitted. Catalog data cannot register an adapter or provide executable paths, commands, environment variables or process arguments.

Native execution is either a trusted in-process integration or a MYAGENT-managed local process with fixed adapter-owned argument construction. Arbitrary shell commands, remote providers and arbitrary HTTP endpoints are not native adapters. All process execution must use argument arrays without a shell, bounded output, explicit timeouts, cancellation and process cleanup.

### Lifecycle and state separation

The following states remain independent: catalog-listed, adapter-registered, host-compatible, installable, installed, active, health-verified, generation-verified and ready. A state may be reported only from its own evidence. The existing managed Runtime lifecycle remains mandatory, supporting both the signed Manifest v2 path where configured and ADR-120's exact official-upstream candidate path. Preserve source/release/asset identity, publisher-declared versus locally computed digest provenance, dependency closure, explicit consent, installation, Registry publication, activation, rollback and readiness. Never fabricate a signature or signed manifest digest.

Only inference tasks actually implemented by an adapter may be advertised. Training-only tasks in the upstream catalog do not constitute inference support. Framework, workflow, serving and distributed-compute projects need a concrete local inference execution contract before registration.

### Platform and validation requirements

Windows and macOS are independent targets. Do not infer platform support from repository presence, language/runtime availability or another platform's test. Each adapter requires host-specific compatibility tests and at least one real local smoke test per claimed target; local validation is performed by the developer, not inferred from GitHub Actions. Until those tests are supplied, status remains implementation/validation pending.

### Current implementation baseline

- Catalog entries: 30.
- Registered managed inference adapter identities: 1 (`llama.cpp-cli`).
- Additional registered adapters: 0.
- Real Windows/macOS validation for additional adapters: none recorded.

**Status:** Contract accepted for implementation planning; no new runtime support is claimed by this document.

---
## 2026-10-26 — CPU identity reporting (VALIDATION PENDING)

The status API may report `platform.processor()` as the CPU model/identifier when the host runtime supplies a non-empty string. This is descriptive metadata only and does not prove instruction-set extensions or GPU backend availability. Missing values must remain unknown, not inferred. Local validation is pending.

---

## 2026-10-26 — Application integration compatibility gates (VALIDATION PENDING)

The v2 catalog's compatible list is restricted to packages that match the exact host target, have no unprobed required capabilities, pass dependency-closure RAM/storage/size preflight, have complete required review metadata, use an entrypoint kind supported by the current inference integration, and have a registered runtime adapter. Packages failing any gate are placed in `rejected_candidates` with stable reason codes. This prevents a host-compatible but unusable engine (for example, an engine without a MYAGENT adapter) from being presented as a compatible install choice. Local validation remains pending.

---

## 2026-10-26 — Unavailable trusted catalog UX (VALIDATION PENDING)

When the release-owned runtime catalog configuration is absent/invalid, or signed-manifest trust/replay validation fails, the Desktop screen must explain that candidate compatibility cannot be established and must not show source links as installable candidates. No candidate may be inferred from a source repository URL. Local validation is pending.

---

## 2026-10-26 — Explicit CPU/GPU capability proof (VALIDATION PENDING)

A Runtime Manifest v2 package whose `required_capabilities` contains any capability not present in the host's verified capability set is excluded with `required_capability_unverified`. At this stage the host profile proves the CPU target dimensions and may report an OS-reported accelerator identity, but it does not probe CPU instruction-set extensions or prove Metal/CUDA/Vulkan availability. Therefore an accelerator label alone never qualifies a GPU package as compatible. Add a capability only when a bounded platform probe and regression tests establish it. Local validation is pending.

---

## 2026-10-26 — Host-aware runtime catalog compatibility (VALIDATION PENDING)

For schema-v2 signed manifests, the catalog response separates `candidates` from `rejected_candidates`. A package is excluded from the compatible list when the measured target cannot be determined, OS/CPU architecture/backend/ABI differs, or the dependency closure fails declared RAM/storage or development transfer-size preflight. Rejected entries expose stable `reason_codes` and, for resource failures, required and available RAM/disk values. The Desktop client validates and renders these reasons.

The host profile reports CPU architecture and any accelerator identity/memory that the OS profiler explicitly reports. Accelerator labels do not independently enable a GPU backend; a package requiring an unverified backend is rejected rather than guessed compatible. Schema-v1 manifests can report target mismatches but do not carry the v2 resource contract, so they cannot provide RAM/storage-based rejection details.

This remains a trusted-manifest review surface, not a production release. The bundled acquisition configuration is empty and fail-closed. Local Backend/Flutter validation is pending; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Official runtime source discovery catalog (VALIDATION PENDING)

The Native Inference screen now lists four official project sources for discovery: llama.cpp (primary GGUF runtime candidate), ONNX Runtime (ONNX candidate), MLC LLM (compiled LLM deployment candidate), and whisper.cpp (separate speech-to-text capability). These are source references only, not approved runtime packages or proof of compatibility. The existing signed runtime-manifest, platform/ABI compatibility, licensing, provenance, explicit-consent and release-validation gates remain mandatory. No downloads, trust roots, runtime adapters, or installation permissions were added by this UI catalog. Local Flutter validation is pending.

---

## 2026-10-23 — Read-only Native Inference status API (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added `GET /api/v1/native-inference/status`, wired through the typed runtime-registry dependency. It reports runtime resolution and basic host RAM/OS facts; it explicitly reports generation and runtime acquisition as disabled. Missing registry configuration fails closed. Added API tests for the unavailable-runtime and missing-registry cases. Local execution is required; no inference endpoint, model loading, generation, download or installation was enabled by this slice. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — FastAPI runtime-registry composition (LOCAL VALIDATION PENDING)

The FastAPI entrypoint now constructs the registry through `agent.inference.runtime_bootstrap.build_runtime_registry()` and stores it as `app.state.native_runtime_registry`. Supported configuration inputs are `MYAGENT_LLAMA_CPP_EXECUTABLE` (explicit executable) and `MYAGENT_MANAGED_RUNTIME_ROOT` (managed install root containing `active-runtime.txt`). Empty values are ignored. Startup performs local path resolution only and must not download or install a runtime. The registry is not yet consumed by a Native Inference API/service or Provider Router; focused bootstrap tests are authored but not locally validated. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Managed runtime registry validation (USER-REPORTED PASS)

The developer reports passing the focused 18-test and broader 68-test runtime/inference commands; exact commands are in `docs/history/VALIDATION_LOG.md`. The active-pointer resolver has focused test coverage in that reported run. The FastAPI entrypoint currently does not compose a Native Inference service or configure `RuntimeRegistry`, so this remains a tested resolution primitive, not startup integration. No automatic manifest fetch or runtime download is enabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Managed runtime activation pointer integration (SOURCE IMPLEMENTED; VALIDATION PENDING)

The backend `RuntimeRegistry` can now optionally resolve the updater-managed active runtime via `active-runtime.txt` under an explicitly configured absolute install root. It rejects symlink pointers, malformed/oversized pointer content, absolute paths, traversal components, resolved executables outside the managed root, and non-executable files. A valid explicitly configured executable retains precedence. This is a registry integration primitive only: the application does not yet configure the managed root, and startup manifest checks, real download wiring, consent UI, runtime health-check command, and Desktop/Provider integration remain unimplemented. No local tests were run for this change; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Independent model-source acquisition boundary (VALIDATION PENDING)

The separate lifecycle contract is now recorded in `docs/protocols/MODEL_SOURCE_LIFECYCLES.md`. Hugging Face direct GGUF artifacts use the MYAGENT-managed model root; Ollama model pulls are delegated to an already-running loopback Ollama daemon and remain in Ollama-managed storage; llama.cpp runtime packages remain on the independent signed runtime-acquisition path. A new explicit-consent Ollama pull API and focused tests have been added but not locally executed. Desktop integration, real Ollama acquisition and E2E remain open. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

# Native Inference Engine Contract

**Status (updated 2026-11-11):** FOUNDATION + llama.cpp CLI adapter implemented. Developer-reported model-backed smoke acceptance now exists on one macOS Apple M4 Debug app bundle: bundled runtime verification, standalone Dolphin GGUF generation, direct Backend GGUF API generation (HTTP 200), and post-generation readiness flags all passed. This does not establish automated-suite health for the current source, complete Desktop UI E2E, Release distribution signing/notarization, Windows, all-engine packaging, other model families, or the full acquisition/cancellation/resource lifecycle. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.  
**Scope:** Native local model inference for Windows and macOS, integrated with the existing MyAgent Backend / Agent Core / Provider Router.

## 1. Purpose

Define a native, in-process inference capability that can run supported local models without requiring an Ollama server, while prioritizing larger models under constrained system memory. This contract adds a provider/runtime capability; it does not replace the canonical Agent Core, task lifecycle, ActionProtocol, ActionValidator, ActionExecutor, or Workspace mutation boundaries.

## 2. Normative architecture

1. The existing Flutter Desktop presentation and FastAPI Backend remain the application entry points.
2. The Native Inference Engine is a backend service integrated through the existing provider routing and lifecycle boundaries; it must not create a parallel agent executor or mutate Workspace.
3. The engine is split into explicit contracts:
   - **ModelCatalog:** discover and track model artifacts and metadata.
   - **ModelInspector:** inspect format, architecture, tokenizer/context metadata, quantization and compatibility without loading the model.
   - **SystemProfile / ResourceProfiler:** report OS, architecture, RAM, available storage, accelerator and available device memory where supported.
   - **ResourcePlanner:** produce a resource estimate and explicit execution plan before activation.
   - **RuntimeRegistry / RuntimeAdapter:** resolve a supported model format to a compatible runtime implementation.
   - **InferenceEngine:** load, generate, cancel and unload through a typed lifecycle.
   - **MemoryManager:** apply bounded context/KV-cache, batching, CPU/GPU offload and quantization options supported by the selected runtime.
   - **InferenceTelemetry:** record bounded, privacy-conscious lifecycle, latency, throughput and memory metrics.
4. Runtime adapters isolate format/runtime-specific behavior. The proposed incremental targets are GGUF via llama.cpp first, then Safetensors through a compatible runtime, and ONNX through ONNX Runtime. Format support is explicit and versioned; arbitrary files are not assumed runnable.
5. Platform capabilities must be resolved independently: Windows CPU and supported GPU backends; macOS Apple Silicon/Metal and macOS Intel/CPU. Unsupported accelerator combinations must degrade explicitly or fail with a useful reason.
6. Resource planning must reserve headroom for the OS and application, estimate model weights plus runtime/context/KV-cache overhead, and refuse activation when no supported plan fits. Estimates are advisory and must be distinguished from measured usage.
7. Model download, inspection, activation, generation, cancellation and deactivation are separate lifecycle operations. Cancellation and unload must release runtime-owned resources as far as the selected runtime permits.
8. Runtime dependencies are explicit, pinned/compatible and subject to packaging, licensing, platform and security review. No silent installation of unapproved dependencies.
9. Existing WebView behavior and its bridge are out of scope and must remain unchanged in this workstream.

## 3. Interface boundary (conceptual)

The implementation should expose typed equivalents of:

- `inspect_model(path) -> ModelInspection`
- `profile_system() -> SystemProfile`
- `estimate_resources(model, profile) -> ResourceEstimate`
- `resolve_runtime(model, platform) -> RuntimeResolution`
- `activate(model, execution_plan) -> RuntimeActivationResult`
- `generate(request) -> AsyncIterator[GenerationEvent]`
- `cancel(request_id)`
- `deactivate(model_id)`

These names are contract-level examples, not a claim that the interfaces already exist in source. Public API schemas must be reconciled with existing API conventions before implementation.

## 4. Safety and integration invariants

- Model output is untrusted provider content and never grants execution authority.
- Providers do not directly write Workspace or execute tools; all mutations remain behind the existing ActionProtocol → ActionValidator → ActionExecutor path.
- One logical request has one correlation identity and a deterministic terminal outcome; duplicate completion or stale events must be rejected.
- Cancellation, timeout, failure and deactivation are explicit states, not inferred from transport completion alone.
- Model files and metadata are treated as untrusted input. Inspection must be bounded; paths must be contained to approved model locations; runtime loading must not execute model-provided scripts.
- Secrets do not belong in model metadata or ordinary configuration.
- Telemetry must not log prompts, generated content, credentials or raw model paths by default.

## 5. Acceptance criteria

1. A supported GGUF model runs natively in-process without an Ollama server on at least one supported Windows and one supported macOS configuration.
2. Unsupported format/platform/runtime combinations fail before activation with a stable, actionable reason.
3. Resource estimates and selected execution plans are observable and include relevant RAM/device-memory/context assumptions.
4. Insufficient-memory activation is rejected safely; the application remains responsive.
5. Cancellation and deactivation are tested for lifecycle correctness and resource release.
6. Tests cover adapter contracts, resource planning, model inspection failures, lifecycle races, request correlation and platform capability resolution.
7. Benchmarks record load time, time-to-first-token, tokens/second, peak RAM and device/unified memory, plus stability for representative model sizes and quantizations.
8. Windows and macOS validation evidence is recorded locally in the validation log. CI alone is not acceptance evidence.
9. Architecture documentation and the phase status are updated only after actual validation; the existing Phase 25.7 and Manual Product Acceptance Gate statuses are not changed by this proposal.

## 6. Delivery sequence

1. Repository audit and API/packaging/platform capability review.
2. Contract and ADR review; define typed domain models and error taxonomy.
3. System profile, model inspection and runtime resolution without loading.
4. GGUF/llama.cpp adapter and vertical-slice lifecycle.
5. Resource planning, cancellation/unload and telemetry.
6. Add Safetensors and ONNX adapters only after compatibility, licensing, packaging and tests are demonstrated.
7. Cross-platform benchmarks, documentation and acceptance review.

## 7. Required validation evidence

Record exact commands, platform/runtime versions, model metadata (without secrets), test outcomes, benchmark method/results, failures and remaining limitations in `docs/history/VALIDATION_LOG.md`. Do not mark the contract accepted based on diagrams, source edits, mocked tests alone or unexecuted commands.


## 8. Native Inference Foundation batch — 2026-10-23

Implemented source modules under `backend/agent/inference/`:

- `models.py`: immutable typed contracts for model inspection, system profile, advisory resource estimate and runtime resolution.
- `inspector.py`: approved-root containment, symlink rejection, regular-file checks, size bound, and bounded four-byte GGUF header recognition. It does not deserialize metadata or load a runtime.
- `planner.py`: deterministic advisory RAM estimate with configurable runtime overhead, context reserve and system headroom.
- `runtime.py`: fail-closed capability resolver. No runtime adapter is registered; recognized GGUF is explicitly reported as `RUNTIME_NOT_INSTALLED`.
- `tests/test_native_inference_foundation.py`: focused tests for GGUF recognition, path containment, symlink rejection, resource headroom, unsupported formats and invalid profiles.

This batch deliberately does not download models, activate them, generate tokens, inspect tokenizer/architecture metadata, probe live system resources, or add runtime dependencies. Those remain subsequent bounded work. Source and tests are not considered validated until local test execution is recorded.


## 8.1 System profiling and inspection safety follow-up (source implementation; validation pending)

`SystemProfiler` now probes physical RAM using Windows `GlobalMemoryStatusEx` or POSIX `sysconf` counters. Optional free storage is measured only when a caller supplies a storage path. Accelerator and device-memory fields remain unknown (`None`) rather than inferred. `ModelInspector` requires pre-existing approved directories and does not create them. GGUF detection remains limited to the magic header; metadata parsing, runtime adapters and activation are not implemented. The accompanying tests are source-only until run locally.


## 9. llama.cpp CLI adapter — source implementation, validation pending

`LlamaCppCliAdapter` is a bounded subprocess adapter for an explicitly configured absolute path to a runnable `llama-cli` executable. It re-runs approved-root inspection, bounded metadata parsing and advisory RAM planning before each generation. It refuses a plan that does not fit the reported available RAM, uses an argument list with `shell=False`, applies a generation timeout, caps captured stdout/stderr and terminates the child promptly when the capture limit is exceeded (rather than waiting for the generation timeout), permits cancellation by terminating the child process, and relies on process exit to release model resources. The adapter is synchronous and must be called from a worker thread when used by async application code.

The `RuntimeRegistry` only reports that the CLI executable is configured and executable; this is not proof of binary version compatibility, successful model loading, or hardware acceleration. No dependency is installed automatically and no API/UI/provider-router integration is added in this batch.

Local validation required from `backend/`:

```bash
python -m unittest tests.test_llama_cpp_adapter tests.test_gguf_planning_pipeline tests.test_gguf_metadata_parser tests.test_native_inference_foundation
```

A fake executable test is contract-level evidence only once run locally; real GGUF compatibility and generation still require a separate macOS/Windows smoke test.

## 10. Runtime package manifest — first implementation slice

The backend now defines `PlatformTarget`, `PlatformCapabilityDetector`,
`RuntimePackage`, and `RuntimePackageManifest` in
`backend/agent/inference/runtime_packages.py`. OS/CPU normalization alone never enables an accelerator: Metal requires the explicit macOS platform probe; CUDA is selected only for Linux x86_64 when `SystemProfiler` obtains NVIDIA device name, total VRAM and driver version from a root-owned `nvidia-smi` resolved from fixed system paths, with a two-second timeout and sanitized environment. Missing, malformed or untrusted probe results remain CPU/unknown and cannot admit a CUDA Runtime.
Manifest parsing rejects unsupported schema versions, unsupported targets, non-HTTPS
URLs, hosts outside an explicit allowlist, URL credentials, non-standard ports,
malformed SHA-256 digests, package sizes outside a configured bound, and ambiguous
runtime/version selections.

**Security boundary:** SHA-256 checks detect artifact corruption but do not prove
publisher authenticity. A remote manifest must be verified against a trusted
signature/public key before its package metadata is trusted. This slice intentionally
does not fetch, install, replace, or activate any executable. Startup update checks,
user-consent UX, signature verification, staging, rollback, and runtime activation
remain not implemented. Do not connect this manifest parser directly to an installer
until the signature-verification policy and key-rotation process are defined.

Focused tests were added in `backend/tests/test_runtime_packages.py`; execution is
pending in the developer's local environment.



## 6. Trusted Runtime Manifest Contract (design baseline; not implemented)

This section defines the trust boundary for future runtime package installation. It does not authorize downloading, installing, replacing, or activating a runtime. Until an implementation passes local security tests, the existing package manifest is metadata only.

### 6.1 Signed bytes and envelope

- The manifest payload is a UTF-8 JSON document. Its signature is detached: the signature envelope is a separate object/file and is not embedded in the bytes being signed.
- The signer signs the **exact payload byte sequence** as distributed. Verifiers must not parse and re-serialize JSON before signature verification. Any byte-level edit invalidates the signature. UTF-8 BOM is forbidden; malformed UTF-8 is rejected.
- The signed payload must contain at minimum: `schema_version`, `manifest_sequence` (positive monotonically increasing integer), `issued_at`, `expires_at`, and `packages`. Timestamps use UTC RFC 3339. Duplicate JSON object keys, non-finite numbers, invalid types, and unsupported schema versions are rejected before policy evaluation.
- The detached envelope contains a fixed algorithm identifier, a key identifier, and a base64url-encoded signature. The first supported algorithm is **Ed25519**; algorithm negotiation or fallback is forbidden. Unknown algorithms fail closed.
- Signature verification must use a maintained, vetted cryptographic library. Python's standard library alone does not provide Ed25519 verification; implementation must add and pin an approved dependency only after dependency/licensing review. Do not implement cryptographic primitives locally.

### 6.2 Trust roots and key rotation

- Public keys are application trust roots shipped through a reviewed release, not fetched from the same endpoint as the manifest. A key identifier is only a lookup label and does not itself establish trust.
- A key is trusted only when its public-key bytes and identifier match the local trust store. Unknown, revoked, malformed, or incorrectly sized keys fail closed.
- Rotation requires a release-trusted trust-store update. An optional transition may be cross-signed by an already trusted key, but it must be constrained to a specific new key ID, algorithm, validity window, and purpose; it cannot authorize arbitrary keys or algorithms. Trust-store changes and revocations require an auditable application update. No remote manifest may silently replace its own trust root.
- Key revocation must be represented by a newer trusted application trust store. If the trust state cannot be established, remote update installation is disabled while an already installed runtime remains usable.

### 6.3 Freshness, replay, and downgrade protection

- The verifier checks schema support, `issued_at`, `expires_at`, and that the current trusted clock falls within the validity window. Invalid ordering or expired/future-out-of-policy payloads are rejected.
- The client persists the highest accepted `manifest_sequence` per trust domain. A lower sequence is rejected; an equal sequence is accepted only when its exact payload digest equals the previously accepted digest. A changed payload with the same sequence is rejected.
- Runtime version comparison must use an explicitly defined version scheme and must not rely on lexical string ordering. Downgrade requires a separate explicit, auditable recovery policy; it is not inferred from a manifest.
- If the local anti-replay state is missing, corrupt, or cannot be safely persisted, installation/update fails closed. A valid signature does not override freshness or rollback policy.

### 6.4 Package and transport policy

- Only after signature and freshness verification may package fields be trusted for selection. Existing platform allowlists, exact OS/architecture matching, size bounds, SHA-256 checks, and ambiguous-selection rejection remain mandatory.
- HTTPS host allowlisting is necessary but not sufficient. The downloader must validate every redirect target before following it, disallow credentials and unexpected ports, enforce connect/read/overall deadlines and byte limits, and stream into a newly created staging file. Redirects to untrusted hosts fail closed.
- The downloaded artifact's byte count and SHA-256 must match the signed package entry before extraction. SHA-256 alone is an integrity check, not publisher authentication.
- Archive extraction must reject absolute paths, traversal components, links that escape the staging root, duplicate/conflicting paths, special files, and expansion beyond configured file-count/size limits. Extract only into a fresh private staging directory.
- Installation writes a versioned directory beside, not over, the active runtime. Activation is a separate operation after validation and explicit user approval. Keep the previous known-good version until the new version has passed its health check; failed staging/activation must leave the active pointer unchanged or restore it safely.
- Offline operation uses the last known-good installed runtime. Network or update-check failure must not prevent that runtime from being selected. Declining an update must not trigger a later silent installation.

## 6.6 Host-detected runtime acquisition and startup update lifecycle (architecture accepted; implementation pending)

The runtime lifecycle follows ADR-058. The general application installer ships the bootstrap logic, capability detection, trust policy and consent flow, but does not need to bundle the host-specific inference runtime. The runtime is acquired after installation only when host detection and the signed manifest identify an exact compatible package and the user explicitly approves it.

1. **Install application bootstrap:** install the desktop app and the components needed to detect capabilities, validate trusted metadata, present consent and manage acquisition. These components must run without a target-specific inference runtime. Do not bundle a presumed-universal llama.cpp executable in the general installer.
2. **Detect capabilities:** after application startup, detect OS, CPU architecture and supported accelerator/runtime backends. Do not infer accelerator compatibility from OS/architecture alone.
3. **Check for updates:** perform a bounded startup check using the signed manifest loader, with explicit connect/read/overall timeouts. Network errors, missing manifest, invalid signature, expiry, replay state failure or unsupported target must leave the current known-good runtime available and must not trigger a download.
4. **Propose:** select exactly one compatible candidate for the detected target and compare versions using a documented version scheme, never lexical string ordering. Show current/candidate versions, target, download size and relevant release information before asking for consent.
5. **Consent:** the user must explicitly approve that exact runtime candidate before download or installation. Decline/defer leaves the active runtime unchanged. Approval is invalidated if candidate identity, version, target, size or digest changes.
6. **Download and stage:** only after approval, download from allowlisted HTTPS origins with redirect validation, deadlines and byte bounds. Verify exact size and SHA-256 against the trusted manifest, then safely extract into a fresh private versioned staging directory.
7. **Health-check and activate:** verify the candidate executable and perform a bounded runtime health check before switching the active pointer. Keep the prior known-good version available.
8. **Rollback:** on staging, health-check or activation failure, preserve/restore the prior active runtime and record a stable failure reason. Do not retry by silently downloading or activating a different candidate.
9. **Subsequent launches:** reuse the active known-good runtime and check for updates according to startup policy. Update-service failure must not block offline inference when the local runtime is usable.

Platform-specific artifacts are fetched only after capability detection, only after the signed manifest selects an exact OS/architecture/backend/ABI-compatible package, and only after the user approves it. First-time acquisition and later updates use the same consent-gated secure installation lifecycle. Hardware-specific selection is not permission to bypass consent.

**Current implementation boundary:** manifest signature verification, release-controlled trust roots, durable anti-replay state and trusted package-metadata loading exist in source. Baseline bundling/packaging verification, startup orchestration, network fetch, download, safe extraction, consent UI, health check, activation and rollback are not implemented or accepted. Do not enable automatic download/install until the complete lifecycle is locally tested. This section defines target behavior, not delivered functionality.

### 6.5 Required verification outcomes

The verifier returns a typed accept/reject result with a stable reason code and no side effects. Invalid signature, unknown/revoked key, malformed envelope, unsupported schema/algorithm, replay/downgrade, expiry, or trust-store failure rejects the remote manifest. The verifier itself never downloads a package, extracts an archive, mutates the active runtime, or asks for user consent; those belong to separately tested services.

Required tests include valid signature; tampered payload; unknown/revoked key; malformed signature encoding; unsupported algorithm/schema; duplicate JSON keys; expiry/future issue time; replay and same-sequence payload substitution; corrupt anti-replay state; key rotation/revocation; redirect escape; byte/time limits; archive traversal/link attacks; interrupted download; staging/activation failure; rollback; offline startup; and user-declined update.

**Implementation status (2026-10-23):** a side-effect-free Ed25519 signature verifier is implemented in source at `backend/agent/inference/runtime_manifest_signatures.py`. It verifies exact payload bytes, a caller-supplied release-controlled key map, strict detached-envelope encoding, schema version 1, duplicate-key rejection, bounded payload size, UTC validity windows, and caller-supplied anti-replay state. The verifier returns a recursively immutable parsed manifest plus payload digest/sequence and performs no network or filesystem operations. `cryptography` is pinned in backend requirements. Local tests have not been run in this session. There is still no release trust store/key rotation service, durable anti-replay state manager, integration with `RuntimePackageManifest`, downloader, extractor, installer, updater, consent UI, activation, or rollback manager. This implementation does not enable runtime download or installation.


## 10. Release trust store and durable replay state — source implementation (validation pending)

`backend/agent/inference/runtime_manifest_trust.py` now provides:

- `RuntimeManifestTrustStore.from_mapping(...)`: strict schema validation for release-shipped trust roots, raw Ed25519 public-key decoding, duplicate-ID rejection, and revoked-key exclusion. Trust roots must be updated through a reviewed application release; manifest endpoints cannot rotate keys.
- `DurableManifestReplayStore`: explicit initialization only, trust-domain binding, strict corruption/schema checks, symlink rejection, and an atomic same-directory replacement checkpoint with file synchronization.
- `verify_and_record(...)`: loads the existing checkpoint, invokes the side-effect-free signature verifier, and only persists a strictly newer sequence after successful verification. Equal-sequence identical payloads are idempotent; downgrade and same-sequence substitution are rejected by the verifier.

The replay checkpoint must live under an application-private directory whose parent already exists. The trust store binds the verifier to a named trust domain, and the replay coordinator rejects a verifier whose trust domain differs from the checkpoint. The application must use one replay coordinator instance per process; multiple processes writing the same checkpoint are not supported. Missing or corrupt state is not automatically recreated. The current implementation does not provide OS keychain integration, cross-process locking, trust-store file discovery, package selection integration, network operations, download, extraction, installation, consent, activation, or rollback. Local execution of `tests.test_runtime_manifest_trust` remains required before this batch is accepted. Runtime downloads/installations remain disabled.



## 11. Trusted runtime package manifest loader — source implementation (validation pending)

`backend/agent/inference/runtime_manifest_loader.py` now provides `TrustedRuntimePackageManifestLoader`. It binds the release-controlled `RuntimeManifestTrustStore`, `DurableManifestReplayStore`, and existing `RuntimePackageManifest` parser into one call:

1. Load the explicit durable checkpoint and verify exact signed payload bytes, Ed25519 envelope, validity window and replay/downgrade policy.
2. Validate the signed package list with existing platform, HTTPS-host, port, credential, SHA-256, package-size and duplicate-target checks.
3. Only after package metadata passes validation, verify again under the replay coordinator lock and durably record the accepted sequence/digest.
4. Return a frozen result containing the verified manifest evidence and validated package metadata.

The loader does not fetch a manifest or download, extract, install, activate or roll back a runtime. The replay store remains single-coordinator-per-process; multi-process writers are unsupported. Focused loader tests are authored but local execution is pending. Do not enable runtime installation from this loader until the local suite, transport/archive safeguards, explicit user consent, staging, activation and rollback are separately implemented and validated.


### 9.1 Bounded subprocess output capture hardening

### 9.2 Opt-in real-runtime smoke test (source added; local execution pending)

`backend/tests/test_llama_cpp_adapter.py::test_real_runtime_smoke` now supports a real local `llama.cpp` CLI and GGUF file without downloading or installing either. It is skipped unless all four explicit environment variables are set:

- `MYAGENT_LLAMA_CPP_EXECUTABLE`: absolute path to an already installed, executable `llama-cli`.
- `MYAGENT_GGUF_MODEL`: absolute path to an existing local GGUF model; its parent directory is the only approved model root for this test.
- `MYAGENT_SYSTEM_TOTAL_RAM_BYTES`: developer-supplied total RAM in bytes.
- `MYAGENT_SYSTEM_AVAILABLE_RAM_BYTES`: developer-supplied currently available RAM in bytes.

The test makes one bounded generation request (16 tokens, 180-second timeout) and requires non-empty output. The resource profile values must reflect the current machine; the planner's estimate is advisory, not a guarantee of runtime fit. Do not use a model that the machine cannot safely load. No runtime/package download, install, activation, or rollback occurs.

Example invocation from `backend/` (replace paths and RAM values with verified local values):

```bash
export MYAGENT_LLAMA_CPP_EXECUTABLE="/absolute/path/to/llama-cli"
export MYAGENT_GGUF_MODEL="/absolute/path/to/model.gguf"
export MYAGENT_SYSTEM_TOTAL_RAM_BYTES="<verified-total-bytes>"
export MYAGENT_SYSTEM_AVAILABLE_RAM_BYTES="<verified-available-bytes>"
python -m unittest tests.test_llama_cpp_adapter.LlamaCppAdapterTests.test_real_runtime_smoke
```

The test has been authored but has not been run in this change. Its presence is not real-runtime evidence; Native Inference remains unaccepted until the developer supplies a local PASS with the actual runtime/model configuration.
 (source implementation; validation pending)

- Standard output and standard error are drained concurrently from pipes so neither pipe can block the child while the other is being read.
- Each stream retains at most `MAX_CAPTURE_BYTES + 1` bytes; the extra byte is sufficient to detect overflow. Remaining bytes are drained and discarded rather than written to unbounded temporary files.
- An overflow fails the generation with a stable error. Prompt, no-shell execution, timeout, cancellation, and nonzero-exit handling remain explicit.
- Timeout configuration must be a finite positive number; booleans, non-numeric values, NaN, infinity and non-positive values are rejected.
- Regression tests cover output overflow and timeout configuration. These source changes are **not accepted until the developer runs the focused suite locally**. This does not establish real-model compatibility or lifecycle integration.


## 12. Exact runtime target matching — implementation in progress

Runtime package targets now carry explicit `backend` and `abi` fields. Existing schema-v1 manifest entries that omit these fields are interpreted as `backend=cpu` and `abi=generic` for compatibility. Selection requires an exact match across runtime ID, OS, CPU architecture, backend and ABI; no accelerator fallback or ABI inference is permitted.

The target model recognizes `cpu`, `metal`, `cuda` and `vulkan` identifiers, but accepting an identifier is not evidence that the host supports that backend or that a published package exists. The detector defaults to CPU/generic and does not probe hardware. Metal is rejected for Windows targets and CUDA is rejected for macOS targets. Backend availability probing, a reviewed ABI vocabulary per runtime, and integration with the runtime acquisition coordinator remain unimplemented.

Validation status: pending. Do not mark this contract or Phase 25.7 accepted until regression tests, manifest-loader compatibility tests and local validation evidence are recorded.


## 11. Host OS/CPU target detection — implementation slice

`PlatformCapabilityDetector.detect_host()` reads the current Python host's OS and CPU architecture and normalizes them through the existing target allowlist. It defaults to `cpu`/`generic`; OS/CPU identity alone is not evidence of Metal, CUDA, Vulkan, or a specific runtime ABI. Unsupported host OS/architecture values fail closed. This helper does not probe accelerator availability and does not enable manifest fetch or runtime acquisition. Focused tests are authored; execution remains pending.


## 12. Consent-gated runtime staging — source implemented, validation pending

`backend/agent/inference/runtime_update.py` adds an explicit coordinator primitive. It accepts only a `TrustedRuntimePackageManifest` object, selects one exact OS/architecture/backend/ABI candidate, asks consent before invoking the injected downloader, enforces the signed-manifest package size and SHA-256, rejects ZIP traversal/symlinks/encrypted entries and bounded-entry/expanded-size violations, stages privately, checks the declared executable through an injected health check, then atomically updates a small active-version pointer. Prior version directories are retained rather than deleted. It does not fetch manifests, infer accelerator support, run automatically at startup, or provide a product UI.

`backend/tests/test_runtime_update.py` adds lifecycle-focused tests for consent decline, digest mismatch, health-check failure, activation, path traversal, and missing executable. **These tests have not been run in the local developer environment.** This primitive is not yet wired into `RuntimeRegistry`, app startup, dependency updates, platform capability probes, a real downloader, or Desktop consent UI. A rollback command/UI, signed production trust-root provisioning, artifact provenance, and OS-specific packaging remain outstanding. Phase 25.7 stays OPEN / NOT ACCEPTED.


### Runtime updater filesystem-boundary review (2026-10-24; validation pending)

A focused security review found two path-redirection risks in the staging/reuse path. The updater now rejects a symlinked `.staging` directory, verifies its resolved location remains inside the managed install root, and rejects a symlink or non-directory at an existing version path. Regression tests were added for both cases. These changes are not yet locally validated. The updater still relies on an injected downloader and health-check callback and is not production-wired; redirect enforcement, transport deadlines/streaming bounds, production trust-root provisioning, explicit product consent UI, and end-to-end rollback validation remain acceptance blockers. Runtime acquisition and generation remain disabled; Phase 25.7 stays OPEN / NOT ACCEPTED.


### Bounded runtime download transport (2026-10-24; validation pending)

An explicit `RuntimePackageDownloader` primitive now rejects non-HTTPS URLs and redirects, forwards a finite timeout, checks `Content-Length` when supplied, and bounds the response to the exact declared package size. Tests cover truncated/oversized payloads, transport redirect/error cases, and limit mismatches. This component is not yet connected to the consent-gated updater; no network acquisition is enabled automatically. Local tests are pending. Production release trust-root provisioning, artifact provenance, Desktop consent integration, and end-to-end install/rollback evidence remain acceptance blockers.


## 2026-10-23 — Focused llama.cpp / GGUF regression evidence (USER-REPORTED PASS; ONE SKIP)

The developer reports the following local command from backend/ completed with 29 tests in 2.006s — OK (skipped=1):

```bash
python -m unittest \
  tests.test_llama_cpp_adapter \
  tests.test_gguf_planning_pipeline \
  tests.test_gguf_metadata_parser \
  tests.test_native_inference_foundation
```

This is user-reported evidence, not an assistant-run test. The provided output does not identify the skipped test or its reason. Treat this as focused unit-test evidence only; it does not establish real GGUF generation, hardware acceleration, runtime acquisition/activation/rollback, or Desktop/Provider integration. Next validation: inspect the skip reason and run the opt-in real-runtime smoke test only when a local executable and approved model are explicitly configured. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## whisper.cpp managed ASR route — 2026-11-26

The source-specific whisper.cpp adapter is reachable only through authenticated POST /api/v1/native-inference/whisper/transcribe-managed. The route resolves the exact active managed Runtime through RuntimeActivationController, requires runtime ID whisper.cpp, resolves the adapter against the active record's exact (OS, architecture, ABI, backend) tuple, and holds the Runtime execution lease for the full transcription. Activation/rollback therefore cannot replace the executable while the request is executing.

Whisper models use the existing Hugging Face model-package downloader and managed model root. The dedicated whisper_cpp package type is restricted to the exact source repository ggerganov/whisper.cpp, a pinned 40-hex revision, one root-level ggml-*.bin artifact and source metadata pipeline tag automatic_speech_recognition. The downloader verifies the reviewed source digest and size before publishing the completion marker. The read-only Whisper inventory exposes only completed downloaded_and_digest_verified packages. Before each dispatch, Backend streams SHA-256 over the selected model and compares it with the completion manifest; the client supplies only the opaque model ID, never a path.

Audio is multipart-uploaded and copied to an app-owned temporary directory. Only WAV, MP3, FLAC and OGG are accepted; the staged audio limit is 100 MiB. Language is auto or a 2/3-letter code, threads are 1–16 and the deadline is 1–1800 seconds. The route removes temporary audio on success, failure or cancellation. Adapter cancellation terminates and reaps its owned process group. ASR output is text plus bounded segments; this route does not create conversation actions, modify Workspace, or send audio to a Provider.

The only declared target remains macOS 15+ arm64 CPU, based on the checked-in source build lock. Windows, Metal/CoreML acceleration, and other targets are not claimed. Source implementation is committed; developer-local tests and real model-backed transcription smoke remain pending.

The adapter enforces a single in-flight transcription per registered instance; waiting requests are cancellation-safe and do not spawn a second model process.

## Task-specific video adapter contract — Diffusers CogVideoX

The shared registry continues to identify and resolve the source-specific driver, but video generation is not dispatched through the text `generate(prompt)` contract. The Diffusers driver exposes `generate_video(executable, model_path, prompt, options, timeout_seconds)` and returns a validated `video/mp4` byte payload plus bounded media metadata. Its compatibility `generate(...)` entrypoint fails closed with `TASK_UNSUPPORTED`; callers must use the task-specific method.

The initial implementation is limited to local CogVideoX text-to-video on Linux x86_64 CUDA. Model path, executable, generation bounds and timeout are validated; loading is offline and restricted to the fixed CogVideoX pipeline. The adapter does not create a Chat asset. A separate video asset lifecycle and authenticated API integration must enforce ownership, persistence, byte quotas, cleanup and explicit save semantics before Chat can expose the output as a durable asset.
