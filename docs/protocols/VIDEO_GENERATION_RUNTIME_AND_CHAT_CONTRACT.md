## 2026-12-10 — VG-02.8 requested video output format (FOCUSED BACKEND VALIDATION PASS; DESKTOP/RELEASE GATES OPEN)

The versioned generation request now carries output_container and output_codec. Defaults: MP4/H.264. Supported pairs: MP4/H.264 8-bit (libx264, limited-range yuv420p), MP4/H.265 Main10 10-bit (libx265, yuv420p10le, hvc1), and AVI/MJPEG 8-bit (mjpeg, yuvj420p). Invalid container/codec pairs return VIDEO_OUTPUT_FORMAT_CODEC_MISMATCH.

The Chat preflight panel offers Container and Codec dropdowns. Selecting AVI forces MJPEG and disables the Codec control; switching back to MP4 resets the codec to H.264. The same values are sent through NativeInferenceService. The common Backend transcoder runs after the adapter completes and before ChatVideoAssetManager.create_transient. H.264 conversion normalizes the input color range to limited-range TV and explicitly selects yuv420p so full-range MJPEG sources cannot leak yuvj420p into the MP4 output. Conversion progress is exposed as output_transcoding. A failed conversion never creates a Chat asset. The API capabilities response also publishes the supported container/codec pairs. Diagnostics retain the adapter-native source inspection separately from the final converted output inspection. Cancellation kills/reaps the conversion process group; the private temporary directory is cleaned after process exit.

The Desktop asset byte reader accepts both MP4 and AVI signatures, and the generated-video card saves/opens using the asset metadata extension. Focused Backend tests and real managed FFmpeg encoder smoke passed on developer-reported tested HEAD 0259b2332; targeted Ruff, compileall and repository diff-check also completed cleanly. Flutter analyzer/widget tests, packaged-app verification and release/legal review remain pending. FFmpeg upstream binary provenance and license/source obligations are a separate release gate.

---

## 2026-12-10 — VG-02.7 request-owned live generation progress (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Wan adapter drains stdout/stderr with bounded capture while parsing only explicit CLI denoising-step counters. It reports monotonic progress events to a request-scoped Backend record; no elapsed-time or frame-count percentage is fabricated. The authenticated progress endpoint requires the exact request ID and conversation ID, returns only bounded stage/status/percentage fields, and retains a bounded in-memory record with a six-hour expiry. Progress advances from queued (0%) through observed denoising steps (5–90%), output inspection (95%), asset registration (98%) and completed (100%). The denoising percentage is derived from the CLI's reported step/total pair; the remaining lifecycle values are phase markers, not measured per-stage timings. If the managed CLI emits no parseable step lines, the display remains at the last confirmed phase rather than inventing progress.

Desktop polls the request-owned endpoint without overlapping requests and renders the existing Chat dot-matrix animation with a dedicated Video palette. The palette smoothly transitions every three seconds through teal, indigo, amber and magenta; image-generation colors and behavior remain unchanged. The progress percentage is shown in the same pill location as image generation. Local Backend/Flutter tests, Ruff, compileall, analyzer and macOS visual QA remain pending; no validation PASS is claimed.

---

## 2026-12-10 — VG-02.D multi-format output inspection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend now has a common format dispatcher for AVI/MJPEG and MP4/ISO-BMFF. The Wan AVI adapter uses the dispatcher while preserving full bounded JPEG-frame decoding. The Diffusers/CogVideoX adapter now parses MP4 container/sample timing metadata and validates the actual output dimensions, frame count and FPS against the request instead of echoing request metadata. MP4 pixel/frame decode is explicitly unavailable because no approved video decoder is bundled; no luma, RGB or visual-quality result is fabricated. The transient asset manager accepts only explicit AVI/MP4 media types and signatures while preserving ownership/quota/TTL controls. The API inspection schema supports nullable decode/pixel fields. Contract: `docs/protocols/VIDEO_OUTPUT_INSPECTION_CONTRACT.md`; roadmap: `docs/roadmap/VG-02D_MULTI_FORMAT_OUTPUT_INSPECTION.md`. Developer-local Ruff, focused unittests, compileall and root diff-check are pending. WebM, fragmented MP4, MOV-only brands, audio inspection and real MP4 frame decoding remain unsupported.

---

## 2026-12-10 — VG-02.6 frame inspection and generation diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The stable-diffusion.cpp AVI output path now performs bounded frame-level inspection before registering a Chat asset. The inspector requires one video stream on stream index 0, MJPEG/JPEG format metadata, consistent main/stream/bitmap dimensions and frame counts, a zero stream start, a positive rational frame timebase, and a decodable JPEG payload for every frame. Each frame payload is capped at 16 MiB and decoded one at a time on a worker thread; cancellation reaps that worker before the request workspace is released. The current inspector contract is MJPEG/JPEG; upstream CLI documentation describes AVI output as MJPG by default, and the exact managed build must be confirmed during acceptance. `avih`/stream timing and the number of decoded frame chunks must agree with the effective request.

Frame timestamps are derived from the AVI stream's rational `dwScale/dwRate` timebase. They are not independent per-frame presentation timestamps. The inspector reports decoded-frame count, timestamp start/end/interval, average luma and variance, per-channel RGB means and variances, blank-frame count, and near-uniform ratio. Gray/near-uniform output is a diagnostic warning only; it does not fail a generation or replace human review of temporal coherence and prompt adherence.

The generation response and request-owned transient asset metadata now include a typed diagnostics object: effective numeric/profile settings without prompt text, planned CPU backend, explicit unverified actual-backend and actual-device status, total CLI elapsed time, measured output-inspection elapsed time, output inspection, fallback reason and post-processing state. Neither actual backend nor actual device selection is claimed as verified. Per-stage timings and peak process memory are explicitly null with unavailable status because the current single-process serial CLI does not expose trustworthy values. No zero or estimated values are substituted. Raw CLI stdout/stderr content is not logged; only bounded diagnostic categories and aggregate output signals are logged.

The transient asset manager validates that diagnostics are JSON-safe and bounded to 32 KiB. The diagnostics schema is additive to the existing typed generation response and does not change process topology, model routing, workspace authority or accelerator eligibility. Benchmark protocol: `docs/video-generation/VG-02.6_OUTPUT_QUALITY_AND_BENCHMARK.md`.

Source/test validation, real Wan model-backed output review and M-series benchmarks remain pending. No runtime, visual-quality or hardware PASS is claimed.

---

## 2026-12-09 — VG-02.5 resource-monitor completion race

The scheduler's active-operation race is fail-safe: when an operation and either in-flight resource monitor are both observed complete in the same asyncio.wait(FIRST_COMPLETED) result, completed monitor tasks are awaited before an operation result is returned. A memory/thermal admission error therefore takes precedence over a near-simultaneous successful process result. A monitor that exits normally is treated as an unexpected lifecycle failure. Monitor tasks are always cancelled and reaped with the operation task in the common cleanup path.

Regression: test_monitor_pressure_wins_when_operation_finishes_in_same_turn. Local Ruff, scheduler unittest, compileall and root diff-check are pending on the committed revision. This changes only scheduler race handling; execution remains a single-process serial CLI.

---

## 2026-12-09 — VG-02.5 cancellation cleanup regression

The adapter test suite now includes a POSIX cancellation regression: cancel an active generation, then assert the CLI process has exited and its request-scoped temporary directory has been removed. This validates the existing process-group cancellation/temporary-workspace ownership contract; it does not change runtime behavior. Local Ruff, focused unittest, compileall and diff-check remain pending.

## 2026-12-09 — VG-02.5 explicit execution-topology capability contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`GET /api/v1/video-generation/capabilities` now publishes a typed `execution_topology` object. The current admitted driver is explicitly `single_process_serial_cli`; `independent_stage_processes_enabled` and `durable_stage_artifact_handoff_enabled` are false, and cancellation scope is the generation process group. This makes the distinction between per-module CLI placement and independently scheduled stage processes machine-readable. It does not add process isolation, stage artifact persistence, concurrency, or accelerator execution. Focused API regression coverage asserts the exact contract; developer-local Ruff, focused API tests, compileall and root diff-check are pending.

---

## 2026-12-09 — VG-02.5 adapter-side backend qualification boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The stable-diffusion.cpp adapter independently enforces the active Runtime's CPU-only qualification. It rejects caller-supplied Metal or ANE stage plans with `TASK_UNSUPPORTED` before launching the CLI, including accelerator assignments for model parameter residency. The scheduler's current CPU-only capability snapshot remains the primary planner input; adapter-side enforcement is a second fail-closed boundary and prevents direct or future alternate callers from bypassing Runtime qualification. Enabling Metal later requires trusted Runtime/build/model qualification to be supplied to the adapter, not merely a planner enum or device listing.

Regression coverage exercises Metal and ANE plans at both the model-load and denoising stages. Local Ruff, focused adapter unittests, compileall and repository diff-check are pending.

---

## 2026-12-09 — VG-02.5 immutable stage-plan value contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

VideoStagePlan now validates its own boundary invariants when constructed: stage/backend identity must be typed, memory estimates and CPU thread counts must be non-negative strict integers, reason codes must be bounded and canonical, unavailable stages cannot claim CPU threads, CPU stages require at least one thread, and accelerator stages cannot claim CPU threads. This protects the scheduler-to-adapter handoff even if a plan is constructed outside the canonical planner. It does not introduce independent stage processes or qualify Metal/ANE.

Focused planner regressions cover invalid CPU/accelerator/unavailable thread combinations, malformed identity/memory/reason values, and valid unavailable/accelerator plan values. Developer-local Ruff, focused unittests, compileall and root diff-check have not yet been run for this source update.

---

## 2026-12-09 — VG-02.5 scheduler-integrated stage planning (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The generation scheduler now accepts the canonical stage requirements for the current Wan route. It creates the plan only after acquiring the single execution slot and taking a second fresh host-memory sample immediately before planning. The resulting immutable stage plan is passed to the adapter operation; an invalid or incomplete plan fails closed before process launch.

Current stage mapping:
- `model_load`: CPU parameter residency for `diffusion`, `te` and `vae` through `--params-backend`.
- `text_encoding`: stable-diffusion.cpp `te` module.
- `latent_initialization` and `denoising`: `diffusion` module; the adapter rejects conflicting backend assignments for these stages.
- `frame_decode`: `vae` module.
- `video_encoding`: host-side CPU stage; it is not assigned to a stable-diffusion.cpp module.
- `upscale`: omitted because the current generation profile/API rejects requests that require unsupported resize/upscale post-processing.

The current registered Runtime qualifies CPU only. The adapter emits explicit module assignments via `--backend diffusion=cpu,te=cpu,vae=cpu` and explicit parameter residency via `--params-backend diffusion=cpu,te=cpu,vae=cpu`. The install/startup probe requires both flags on the exact managed CLI. The explicit parameter assignment disables CLI auto-fit, so `--auto-fit` is intentionally omitted.

Per-stage working-set estimates are not yet calibrated. A missing estimate can select CPU; the scheduler no longer enforces a host-memory reserve (planner reserve is 0) and monitors thermal state only. An accelerator requires an explicit qualified capability and a non-null stage working-set estimate; unknown or unqualified Metal/ANE never becomes eligible. This is module-level placement within one monolithic CLI process, not independently schedulable stage processes.

Metal remains unqualified and disabled; ANE remains unimplemented. Local Ruff, focused unittests, compileall and diff-check are pending.

---

## 2026-12-09 — VG-02.5 resource-aware scheduling contract (PARTIAL SOURCE IMPLEMENTATION; LOCAL VALIDATION PENDING; PLACEMENT OPEN)

POST /api/v1/video-generation/generate accepts an optional strict resource_profile value: balanced (default), performance, or quiet. The capability response publishes the effective policy bounds. The selected profile is retained in the typed effective generation profile and request-owned video asset metadata.

A single VideoGenerationScheduler instance is owned by FastAPI application state. It admits one active generation, bounds queued requests, rejects duplicate request IDs while queued or active, enforces a profile-specific queue wait, and checks thermal state after acquiring the execution slot. **No RAM limit is enforced** (removed 2026-12-10): generation is never refused or cancelled for low physical memory, and unavailable or invalid memory telemetry does not block it. Queue-full and queue-timeout conditions return 429; duplicate active/queued requests return 409; resource/thermal admission failures return 503.

| Profile | Max waiters | Queue wait | Generation deadline | Process priority |
|---|---:|---:|---:|---|
| Balanced | 2 | 60 s | 4 h | normal |
| Performance | 1 | 30 s | 6 h | normal |
| Quiet | 1 | 90 s | 3 h | low (nice -n 10) |

The currently admitted stable-diffusion.cpp adapter is CPU-only and serializes its own process. All profiles therefore retain a maximum concurrency of one; Performance does not enable GPU/Metal, increase process priority or promise faster inference. Quiet lowers the child CLI process priority to reduce CPU scheduling contention. These are admission and scheduling policies; they impose no RAM requirement and give no model-specific RAM-fit guarantee, so a model that exceeds physical memory may be terminated by the operating system.

On macOS, thermal pressure is considered constrained only when the fixed /usr/bin/pmset -g therm probe explicitly reports a CPU or scheduler limit below 100. A constrained signal is rechecked after three seconds; a sustained signal defers the new request. Missing, unsupported or malformed thermal telemetry is unknown, not normal, and is logged without fabricating a safe thermal state. No API is claimed to directly control fans, clocks or thermal state.

Request cancellation and client disconnect cancel and await the scheduler-owned operation. The adapter terminates its owned process group, drains child output and exits its temporary-directory scope before releasing the slot. The queue is in-process only and is not durable across Backend restarts.

During an active CLI run, the scheduler monitors thermal state only; there is no in-flight memory monitor and the former `inflight_memory_*`, `minimum_free_bytes` and `reserve_ratio` capability fields were removed.

**CPU thread budget:** the scheduler reads physical cores through the bounded fixed macOS `sysctl -n hw.physicalcpu` probe and passes `max(1, physical_cores - reserved_cores)` to the managed CLI as `--threads N`. `MYAGENT_VIDEO_RESERVED_CPU_CORES` configures the reserve (default `1`, integer range `0..64`); changing it requires a Backend restart. If topology telemetry is unavailable or malformed, the generation is limited to one thread. This is a soft inference-thread limit, not CPU affinity, pinning or a hard guarantee that reserved cores remain idle. The bounded Runtime `--help` probe now requires `--threads` before activation.

**Known placement limits:** the exact managed CLI's `--backend` and `--params-backend` options are now required by the bounded install/startup probe and used for explicit CPU module assignment (`te`, `diffusion`, `vae`). This is module-level placement inside one monolithic process, not independently scheduled stages. No GPU/Metal assignment is enabled; independent stage execution, a trusted Metal Runtime and measured accelerator working sets remain open. ANE remains fail-closed under VG-02.4. The memory monitor remains host-wide available-RAM protection, not per-process RSS accounting or a guarantee against sudden memory exhaustion.

**Status:** CPU thread-budget source and regression tests are committed on main; developer-local Ruff, focused Backend unittests, compileall and diff-check for this source slice remain pending. Flutter formatting/tests/analyzer, independent stage scheduling, accelerator placement qualification, real model inference and macOS resource/thermal benchmarks remain separate acceptance gates.

---

## 2026-12-09 — VG-02.4 Apple Silicon compute-backend qualification boundary (SOURCE SLICE IMPLEMENTED; LOCAL VALIDATION PENDING; METAL/ANE ACTIVATION BLOCKED)

The typed `GET /api/v1/video-generation/capabilities` response now separates the macOS host's Metal support probe from the registered video Runtime target and its executable route. The current managed stable-diffusion.cpp Runtime remains `darwin/arm64/cpu/macos-arm64`; therefore the API reports a CPU-only Runtime when active, keeps Metal route enablement and qualification false, and returns a stable reason code. Unknown or negative host Metal evidence never enables Metal. A host capability result alone cannot change a Registry target or activate a different Runtime.

The same response explicitly reports the video ANE route as not implemented. The current Wan path consumes GGUF through stable-diffusion.cpp and has no admitted Core ML video adapter or exact converted model artifact. The separate ADR-137 Core ML workstream is a text-generation feasibility track and does not qualify video generation or ANE use. No ANE route is enabled.

A future Metal route requires a separately reviewed Apple Silicon Metal-enabled Runtime package (including immutable source/build identity, complete dependency and artifact provenance, signed release admission, exact target registration, bounded device/backend probe, and a real Wan model-backed Metal generation smoke). A future ANE route requires a model-specific, provenance-bound Core ML conversion/runtime adapter, exact model/operator/tokenizer compatibility as applicable, and target-host inference evidence that demonstrates ANE execution; `MLComputeUnits.all` or host silicon identity alone is not proof of ANE placement. The capability response uses `METAL_HOST_UNSUPPORTED` for an explicit negative host probe, `METAL_HOST_SUPPORT_UNKNOWN` for missing/indeterminate host evidence, `RUNTIME_NOT_BUILT_WITH_METAL` when the CPU Runtime is active despite a positive host probe, and `COREML_VIDEO_ADAPTER_NOT_IMPLEMENTED` for the current ANE boundary.

This partial source slice deliberately does not promote the current CPU package, rebuild or install an unreviewed binary, infer accelerator use from `--list-devices`, or add CPU/GPU/ANE fallback. Focused local validation is pending. Metal/ANE activation remains blocked, and full VG-02 E2E and real model/device qualification remain deferred until all VG-02 work packages are implemented.

---

## 2026-12-08 — Wan 2.2 T2V Chat dispatch and transient AVI asset (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The current source implements POST /api/v1/video-generation/generate and request-owned GET /api/v1/video-generation/assets/{asset_id}. The generation contract accepts an exact enabled Provider/model plus bounded prompt and generation options; Backend resolves only the managed stable-diffusion.cpp macOS arm64 CPU Runtime, the managed local Wan GGUF, and discovered VAE/UMT5 artifacts. No shell command, arbitrary executable path, remote inference endpoint or cloud fallback is accepted.

Successful output is validated as AVI by the adapter and transient asset manager. Desktop exposes the exact enabled local Video Provider through Chat → Add Model → Video generation, separate from ordinary Text/Vision Provider assignments. The user explicitly selects the ready model; the selected model appears in the Chat model-chip rail and routes prompt submission to the typed video-generation request. There is no dedicated Video toggle or video-model dropdown in the Composer. The selected video model is conversation-scoped and mutually exclusive with the selected image-generation model. The transcript-bound result card provides Save/Open through the default OS player.

Not yet implemented: image-to-video input, inline playback, durable video-library persistence, a dedicated progress/cancel endpoint and real model-backed acceptance. The API requires the compatible Runtime to be activated. Local validation is pending; see the Validation Log.

---

## 2026-12-08 — Wan 2.2 TI2V dependency source correction

The published `off-grid-ai/Wan2.2-TI2V-5B-GGUF` repository contains `wan2.2_vae.safetensors` at the repository root. Dependency planning must resolve this VAE from the exact downloaded model revision and validate its Hub-published size and SHA-256. The UMT5 encoder remains sourced from `off-grid-ai/Video-Companions-GGUF` at its own immutable Hub revision. The prior Comfy-Org split-files VAE path is not the source for this model. The generic component-plan fallback uses the same canonical generator-repository artifact. Local regression validation is pending; see the Validation Log.

---

## Downloaded-model dependency resolution diagnostics (2026-12-08)

Dependency planning preserves a bounded detail.reason_code when resolution fails. Fixed reasons distinguish Hub metadata/manifest HTTP status, timeout, network, invalid JSON, missing files, and missing publisher digests. Upstream response bodies, credential-bearing URLs, filesystem paths, and arbitrary exception messages are never returned to Desktop. Invalid local repository/revision identity is a 422 validation error; upstream resolution failures remain 502. A successfully resolved empty dependency set returns status=none, not an error.

Architecture-rule component metadata uses the same pinned Hub metadata and digest parser as manifest dependencies, avoiding two independent implementations of Hugging Face metadata interpretation.

MODEL_DEPENDENCY_RESOLUTION_FAILED remains the stable top-level error code; reason_code is diagnostic only and does not authorize downloads. The plan is still re-resolved by Backend when consent is submitted. Unclassified implementation failures use unexpected_resolution_error and log only the exception type.

## Downloaded-model dependency contract (2026-12-08)

The Backend exposes `GET /api/v1/video-generation/dependencies/plan` with an exact Hugging Face `repo_id`, 40-character model `revision`, and optional inspected architecture. Resolution checks `myagent_dependencies.json` or `.myagent-dependencies.json` at that exact model revision, then curated repository rules, then conservative architecture rules. The manifest schema is version 1 and contains a `dependencies` array; each entry contains `repo_id`, `path`, and optional `role`. The Backend independently resolves the referenced repository's immutable Hub revision, file size, and SHA-256.

The plan returns only missing artifacts and aggregate missing byte size. `POST /dependencies/download` requires explicit consent and re-resolves the plan server-side; Desktop-supplied file paths, hashes, or sizes are never trusted. `GET /dependencies/downloads` reports task progress and `DELETE /dependencies/downloads/{task_id}` cancels a task. Files are stored under the managed `video-components` directory using the existing SHA-256-verifying downloader. Downloaded-model cards show Dependency Size and Get Dependencies only when verified missing dependencies exist.

# Video Generation Runtime and Chat Contract

## 2026-12-08 — Discovery download includes model companions (SOURCE + BACKEND TESTS; DESKTOP VALIDATION PENDING)

Diffusion GGUF packages previously contained only `.gguf` files. They now include VAE/encoder Safetensors shipped in the same repository, and Discovery offers the missing Wan 2.2 TI2V files from `off-grid-ai/Video-Companions-GGUF` after the model download. Completed model packages are searched for components.

## 2026-12-08 — In-app video component download (SOURCE + BACKEND TESTS; DESKTOP VALIDATION PENDING)

The Desktop reviews and, after explicit consent, downloads the VAE and umt5-xxl Q4_K_M encoder from two fixed Hugging Face paths through the existing digest-verified downloader. The commit and publisher SHA-256 are resolved from repository metadata at request time. Users no longer copy component files manually.

## 2026-12-08 — Video Provider registration (SOURCE + BACKEND TESTS; DESKTOP VALIDATION PENDING)

`/api/v1/video-generation/providers` registers a downloaded Wan 2.2 TI2V GGUF when the stable-diffusion.cpp engine is installed and the VAE and umt5-xxl files are present in `<model root>/video-components/`. Component discovery is by filename only and is not digest or model-level verification. Registration does not execute the model; generation, video assets and Chat delivery remain open.

## 2026-12-08 — stable-diffusion.cpp Wan 2.2 TI2V driver (SOURCE + FAKE-CLI TESTS; NOT REGISTERED)

`StableDiffusionCppVideoAdapter` adds a fixed-argument text-to-video driver with separate diffusion GGUF, VAE and umt5-xxl text encoder files and AVI output. It is not registered or reachable from any API. No real `sd-cli` or model run has been performed. Model component acquisition, activation/readiness, Provider selection, video asset storage and Chat delivery remain open.

## 2026-12-07 — stable-diffusion.cpp managed macOS release installation (INSTALLATION IMPLEMENTED; INFERENCE ADAPTER NOT IMPLEMENTED)

The stable-diffusion.cpp Runtime card now supports a source-specific official GitHub Release installation on macOS arm64 CPU. The package installer requires a validated sd-cli arm64 executable and registers an inactive Runtime. The upstream prebuilt macOS package omits the stable-diffusion.cpp SD_METAL option, although GGML may include its generic Metal backend by default on Apple. Metal execution remains unverified, so the Runtime is conservatively registered with a CPU target. This closes only the engine-package acquisition/installation slice. The stable-diffusion.cpp inference adapter, typed video-generation request/response, exact model-component readiness, activation/health and end-to-end video Chat delivery remain unimplemented and fail closed. Model weights and required Wan components remain separate model artifacts; engine installation does not download them.

**Batch:** VG-01 — Model-Agnostic Video Generation Runtime and Chat Integration  
**Status:** CONTRACT REGISTERED — Backend + Desktop package-target source validation passed; Diffusers macOS root dependency candidates audited; transitive lock, signed release admission, actual installation and video execution remain open  
**Architecture decision:** ADR-124  
**Normative dependencies:** ADR-123, Native Inference Engine Contract, Runtime Package Installation Contract, Runtime Install Consent API Contract, Runtime Activation/Rollback Contract, Chat Model Selection Contract, Chat Asset Management Contract

## 1. Purpose and scope

This contract defines a local, model-agnostic video-generation capability spanning bundled Runtime discovery, managed Runtime acquisition/installation, model artifact completeness, source-specific inference, typed Backend dispatch, ordinary Chat model selection, and video asset delivery.

The contract is not specific to Wan 2.2. Wan 2.2 is one candidate model family among all models whose verified metadata and artifact package satisfy the supported execution contract.

Initial Runtime audit candidates:
- Diffusers
- ComfyUI
- stable-diffusion.cpp

This list defines investigation scope only. It does not assert that every candidate is installable, executable, or supported on macOS. Further engines may be added only through the same evidence-based admission process.

Out of scope: video understanding, hosted/cloud generation, arbitrary third-party endpoints, training, arbitrary user-supplied ComfyUI workflows/custom nodes, model conversion/export unless a separately approved model-package contract is added, and automatic model/runtime fallback.

## 2. Canonical capability and execution model

### 2.1 Capability modes

The canonical user-facing capability is Video Generation. The exact executable mode is model-specific and must be represented separately:

| Mode | Canonical operation | Required input |
|---|---|---|
| Text-to-Video | text_to_video | Prompt and bounded generation options |
| Image-to-Video | image_to_video | Prompt/options and one request-bound image asset |
| Video-to-Video | video_to_video | Prompt/options and one request-bound video asset |

A model may implement one or more modes. Declaring video_generation at catalog level does not imply all three modes. Mode aliases may be normalized only through a documented deterministic mapping; unknown modes fail closed.

### 2.2 Compatibility key

Runtime resolution must consider the complete tuple:

- Exact model identity, repository/source and immutable revision
- Canonical model architecture/pipeline family
- Exact requested operation mode
- Model artifact format and complete component manifest
- Source-specific Runtime adapter and its supported formats/tasks
- Exact host target: OS, architecture, ABI, accelerator/backend and required driver/runtime constraints
- Installed Runtime version/fingerprint and activation/readiness evidence

Missing, ambiguous, stale or contradictory fields produce a non-executable result with a stable reason. Display labels, model names, file extensions, arbitrary metadata claims and catalog task declarations are not sufficient evidence.

### 2.3 Typed adapter contract

Video inference is not dispatched through the generic text generate(prompt) interface. Each source-specific adapter must expose a typed video operation equivalent to:

- generate_video(executable, model_package, request, timeout_seconds)
- A validated response containing media_type=video/mp4 (or another explicitly supported container), bounded bytes/stream metadata, duration/frame metadata where known, and exact model/runtime identity.

The request must carry structured mode, prompt, explicit input asset references, and validated generation parameters. It must not accept arbitrary executable paths, shell fragments, workflow source, Python code, remote model IDs or unbounded options.

Adapter registration declares only source-verified task/mode, format and host support. Generic generate() must fail closed for video-only adapters. Health, Runtime readiness, model readiness and successful generation are separate states.

## 3. Runtime catalog and managed installation

1. Add or refine catalog entries for the initial candidate engines without changing the meaning of existing engine IDs or the 31-entry catalog identity contract unless a separately reviewed catalog migration is required.
2. Runtime source metadata is descriptive only. It cannot supply executable paths, commands, environment variables, package URLs or trusted install instructions.
3. For each engine/host target, perform an installability audit before enabling Install: official upstream source, release/package channel, exact supported OS/architecture/backend, package format, dependency closure, Python ABI where applicable, licenses, publisher-provided integrity evidence, resource bounds and upgrade/removal strategy.
4. Reuse the existing server-owned review, exact candidate identity, explicit one-time user consent, revalidation, durable operation/progress/cancellation, staging, verified acquisition, source-specific installer, atomic Registry publication and recovery mechanisms.
5. Do not create a parallel Runtime installer, registry, trust root, active pointer, consent store or download task system.
6. Install-time activation is source-specific and permitted only when the installer owns a reviewed health/capability probe and atomic Registry transition. The stable-diffusion.cpp macOS release path performs a bounded shell-free CLI health/Wan-option probe and atomically publishes the exact release as Active. Other Runtime strategies remain inactive until their own probe/activation contract is implemented; no generic active flag is inferred from installation.
7. Missing production trust/replay inputs or an unsupported host must fail closed. This batch must not weaken signed Manifest verification, Direct Upstream provenance semantics, digest claims, consent binding or replay protection.
8. Runtime package acquisition must not implicitly download model weights. Runtime and model package inventories remain separate.

### 3.1 Initial engine-specific admission

| Runtime | Current repository evidence | Required work before video admission |
|---|---|---|
| Diffusers | Narrow CogVideoX T2V adapter exists for pre-provisioned Linux x86_64 CUDA; no Chat video asset persistence | Audit managed dependency installation and host targets; extend the adapter only for verified model pipelines/modes; retain offline/local loading |
| ComfyUI | Restricted core-node T2I adapter exists; no video adapter | Audit safe Core-only installation and dependency closure; define fixed MYAGENT-owned video workflows/adapters; reject arbitrary workflows/custom nodes |
| stable-diffusion.cpp | Catalog declaration maps GGUF + video_generation; managed official-release installation is available for macOS arm64 CPU; no video adapter | Implement and validate a fixed-argument model-specific driver, exact model-component readiness and activation only where upstream support is verified |

No row may be marked supported until source, host, adapter, provisioning and local validation evidence exist. If a candidate cannot meet the target host/security contract, report it as unsupported rather than silently substituting another Runtime.

### 3.2.2 Diffusers Apple Silicon package-install target (source + focused local validation pass)

The managed Diffusers wheelhouse candidate gate accepts `darwin/arm64/metal/macos-arm64` in addition to the existing `linux/x86_64/cuda/generic` target. The macOS tuple is limited to Apple Silicon with a positive Metal capability probe. The candidate must still carry exactly one managed CPython environment package, the exact host Python implementation/minor, a complete signed dependency closure, complete review metadata and signed probe policies; every wheel filename/tag is checked against the actual host's supported wheel tags. Intel macOS, macOS CPU/generic and Windows targets remain rejected for Diffusers.

Developer-local validation on macOS 27.2.1 / arm64 / CPython 3.14.6 passed 70 focused Backend unittests, targeted Ruff and targeted compileall; repository-root `git diff --check` was also reported clean. This change enables only signed package review and offline installation eligibility through the existing Manifest v2 consent/installer/Registry path. It does not change the Diffusers video adapter's Linux/CUDA execution tuple or enable MPS inference. A complete immutable macOS wheelhouse, provenance, license/SBOM, signed probes and trust/replay configuration remain required before a production candidate can be admitted.

### 3.2 Hardware-family-agnostic Runtime installation
### 3.2.1 Initial host-target foundation (2026-11-29)

The existing `PlatformTarget`/`PlatformCapabilityDetector` contract is now explicitly documented and regression-covered as an OS/CPU/backend/ABI family identity, not a device-model identity. Apple Silicon M1/M2/M3/M4 profiles with the same positively probed Metal capability resolve to the same `darwin/arm64/metal/macos-arm64` target and therefore select the same target-matched package. Intel macOS remains a distinct `darwin/x86_64/cpu/generic` target in this baseline test.

The Diffusers package path reuses the signed Manifest v2 CPython wheelhouse installer and existing consent/Registry lifecycle for Linux x86_64 CUDA and now admits the Apple Silicon `darwin/arm64/metal/macos-arm64` target for signed package review/offline installation. This is a package-install target only: the CogVideoX adapter remains Linux/CUDA-only, and no MPS video execution is implied. A macOS candidate still requires a complete signed wheelhouse whose every wheel matches the actual CPython minor and macOS host tags. This target-admission source change is awaiting developer-local validation; it does not admit an actual release artifact.


Runtime installation is defined per engine and supported host compatibility tuple, never per developer device model. An installer must not encode assumptions such as “M4 only” or select artifacts solely because they match the machine used during development.

- Maintain an explicit compatibility matrix for each engine release and dependency closure. Relevant dimensions include OS family/version, CPU architecture, Python/runtime ABI where applicable, accelerator/backend and required system libraries/drivers.
- At install/review time, discover the host and resolve the exact compatible engine build plus its complete pinned dependency closure. For example, a macOS Diffusers installation must cover each Mac generation/architecture for which the selected PyTorch, Diffusers and model-pipeline dependencies are actually supported; Apple Silicon generations (M1/M2/M3/M4 and later) are not separate hard-coded installers when they share a compatible package target.
- Intel macOS, Apple Silicon, CPU, Metal/MPS, CUDA and other backends are admitted independently. Do not infer support for one from support for another, and do not claim every Mac is supported when upstream dependencies have dropped a host/OS/Python combination.
- A newly released hardware generation should be handled by the same generic discovery/resolution/installer path when it matches an admitted compatibility rule. If upstream changes require a new dependency build or target rule, update the catalog/matrix rather than adding a device-specific code path.
- Hardware discovery is advisory input to compatibility resolution only. It does not authorize package provenance, bypass exact candidate review, user consent, artifact verification, or the existing managed installation/activation lifecycle.
- Missing, ambiguous or unsupported compatibility evidence fails closed with a stable reason; never silently substitute an incompatible build or backend.

The compatibility matrix is versioned against the exact engine and dependency versions. “Hardware-agnostic” means no single-device hard-coding, not unlimited or unverified hardware support.

### 3.3 ComfyUI immutable source baseline and macOS admission status (2026-11-29)

The first ComfyUI candidate source baseline is the immutable upstream release tag `v0.46.4`, commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`. This is a source-selection decision only; it does not admit an installable or executable MYAGENT Runtime.

- Release metadata declares Python `>=3.10`. Its requirements file pins the frontend package, workflow templates, embedded docs, `comfy-aimdo==0.6.0` and `comfy-kitchen==0.2.41`, but leaves the torch/torchvision and numerous other runtime dependencies unpinned. Optional packages are explicitly separated as non-essential.
- ComfyUI's Apple Silicon installation guide names M1/M2/M3/M4 and instructs users to install the latest PyTorch nightly. Its README describes Python 3.13 as very well supported and Python 3.14 as working with possible custom-node dependency issues. These upstream statements are not a MYAGENT compatibility guarantee.
- Apple's PyTorch/MPS guidance lists Apple Silicon, macOS 14.0+ and Python 3.10+ for the current stable PyTorch documentation. The exact PyTorch wheel set still must be frozen against ComfyUI's Apple Silicon guidance; a moving nightly alias is not an acceptable signed dependency pin.
- The published `comfy-aimdo==0.6.0` and `comfy-kitchen==0.2.41` wheel inventories contain universal Python wheels and Windows/Linux native wheels, but no macOS arm64 native wheel. A reduced/fallback path may exist, but MPS/core-node operation without those native extensions has not been proven.
- ComfyUI source is GPL-3.0. The full Runtime package requires a separate license/SBOM review for every transitive dependency. PyPI SHA-256 values and per-project attestations are recorded as package-level evidence only; they do not authenticate the complete source-plus-wheelhouse Runtime archive.
- No complete macOS arm64/CPython 3.14 dependency closure, exact PyTorch build, wheel count/size, installed-size measurement, native dylib closure or full license inventory is accepted yet. The signed Python-environment limits are 128 wheels, 2 GiB per wheel, 6 GiB aggregate wheelhouse and 8 GiB installed environment. The exact package must also remain within the 8 GiB artifact and 16 GiB expanded-install ceilings.

**Admission policy:** retain `darwin/arm64/metal/macos-arm64` as an experiment target only. Keep the current MYAGENT ComfyUI adapter's declared execution tuple unchanged (Linux x86_64 CUDA, safetensors, T2I). Do not enable macOS Install, MPS execution or video tasks from upstream documentation alone. The next step is to freeze and verify the exact dependency artifacts and then run an isolated CPython/MPS/core-node smoke without modifying the developer's active project `.venv`.

The source/package audit favors a MYAGENT-built source-plus-wheelhouse artifact admitted through the existing signed Manifest v2 review, consent, verification and inactive Registry lifecycle. There is no ComfyUI-specific Direct Upstream installer today. Do not introduce a parallel installer, trust root, consent flow or model-weight download path. Release-owned trust/replay inputs remain mandatory.

Official references:
- [ComfyUI v0.46.4 release](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.46.4)
- [Immutable source commit](https://github.com/Comfy-Org/ComfyUI/commit/4fcb66254e833ef1f22a81f8bcdd033b57579618)
- [Pinned requirements](https://github.com/Comfy-Org/ComfyUI/blob/v0.46.4/requirements.txt)
- [Pinned project metadata](https://github.com/Comfy-Org/ComfyUI/blob/v0.46.4/pyproject.toml)
- [ComfyUI Apple Silicon installation guidance](https://github.com/Comfy-Org/ComfyUI/blob/v0.46.4/docs/installation.md)
- [Apple PyTorch/MPS requirements](https://developer.apple.com/metal/pytorch/)
- [PyTorch macOS installation](https://pytorch.org/get-started/locally/)
- [comfy-aimdo 0.6.0 artifacts and provenance](https://pypi.org/project/comfy-aimdo/0.6.0/)
- [comfy-kitchen 0.2.41 artifacts](https://pypi.org/project/comfy-kitchen/0.2.41/)

This source audit closes only ComfyUI's immutable source-selection subtask. It does not close VG-01.1 or establish dependency completeness, installability, activation, readiness, video generation or Chat delivery.

## 4. Model artifact package contract

Model artifacts are not Runtime packages. The model inventory/download lifecycle must support a versioned, exact-revision component manifest. Depending on the model, required components may include transformer/denoiser weights, text encoders, tokenizer/configuration, VAE, image encoder, motion modules, scheduler/configuration and other documented sidecars.

Requirements:
- Resolve and pin the exact upstream repository and immutable revision before acquisition.
- Review the exact artifact set and total size before download; do not infer a complete package from one selected weight file.
- Validate every required file against publisher-provided digest/signature evidence when available; record the provenance distinction between publisher-authenticated digest and locally computed integrity digest.
- Reject path traversal, symlinks/hardlinks/special files where not explicitly and safely supported, duplicate paths, malformed manifests and resource-limit violations.
- Publish complete packages atomically; partial downloads never enter the runnable inventory.
- Bind the package fingerprint to model identity, revision, component manifest and exact file digests.
- Do not auto-pair sidecars across revisions or substitute a similarly named component.
- Model readiness requires the source-specific adapter's model-level validation; installed Runtime health alone is insufficient.

## 5. Backend video generation API and lifecycle

The Backend owns typed request validation, exact model/runtime resolution, request lifecycle, execution lease, cancellation, deadlines, output validation and asset ownership. Desktop must not invoke engine processes directly.

Required API behavior (exact route names are implementation details to be fixed during API design):
- Authenticated local-only inventory for downloaded video-capable model packages and their verified modes/readiness.
- Typed generation request for one exact selected model/revision and one supported mode.
- Input references use request/conversation-bound opaque asset IDs, never arbitrary local paths.
- A request snapshots exact model, package fingerprint, Runtime ID/version/fingerprint, host target and mode before dispatch.
- Reject stale or mismatched inventory, unsupported modes, inactive/unhealthy Runtime, incomplete model package, incompatible inputs and resource-limit violations.
- Use the existing canonical request ID, execution lease, bounded concurrency, deadline and cancellation lifecycle. Cancellation must stop/reap owned work and release temporary resources.
- Return bounded progress/stage events and safe stable error codes. Never expose private paths, raw subprocess output, tokens, environment secrets or arbitrary upstream response bodies.
- Validate generated container signature, size and declared media metadata before making the output available to Chat.
- No cloud fallback, implicit Runtime switch, model substitution or duplicate execution.

## 6. Video asset lifecycle

The current ChatAssetManager is image-only. Implement a video-specific contract/manager or a deliberately generalized asset abstraction with explicit regression protection for the existing image contract; do not silently reinterpret image limits or image decoding rules as video rules.

Required behavior:
- Opaque asset IDs; exact request_id and conversation_id ownership; no raw filesystem paths in API responses.
- Separate transient user input video/image and generated output purposes.
- Allowlisted containers/codecs and bounded streaming validation; reject malformed signatures, unsupported codecs, excessive duration/resolution/frame rate/encoded bytes and decompression/resource bombs.
- Explicit per-asset and aggregate transient/saved quotas, TTL, concurrent decode/encode limits and process-shutdown cleanup. Numeric limits must be justified and tested before implementation.
- Generated outputs remain transient until an explicit authenticated Desktop save action. User inputs cannot be saved as generated outputs through this route.
- Private app-state storage, restrictive permissions, digest manifest, atomic publication, integrity verification, explicit deletion and crash recovery.
- Source lineage for image/video-to-video operations; source and output ownership must remain bound to the same request/conversation.
- Authenticated no-store content retrieval and safe Desktop preview/playback. No automatic cloud sync or transcript embedding of raw media bytes.

## 7. Desktop and Chat model selection

- Add Video Generation to the existing Add Model specialty picker; preserve the existing independent Text and Vision Provider assignments and Image Generation model selection.
- Populate the video specialty only from the authenticated downloaded-model inventory with exact model ID, repository, revision, supported modes, package completeness, Runtime compatibility and readiness state.
- User explicitly selects one exact model for the active conversation. Do not auto-select the first model or persist global Provider changes as a side effect.
- Keep selected video model state isolated per conversation and snapshot it for each in-flight request.
- Enable Composer controls only for verified supported modes and matching input assets. Unsupported modes remain disabled with a precise explanation.
- T2V requires a prompt; I2V requires a compatible image asset; V2V requires a compatible video asset. Never infer the mode from an attachment alone when it would change request intent.
- Show bounded progress, cancellation, safe errors and retry guidance. Retry must be a new explicit request and must not duplicate an already-running generation.
- Display generated video in the ordinary Chat transcript using the video asset API; explicit Save/Download and Delete actions follow the asset lifecycle.
- The UI must not label a model executable until the exact end-to-end Chat dispatch path is available and verified.

## 8. Security, privacy and reliability

- Local-only execution and loopback/API authentication remain mandatory.
- Runtime acquisition is the only path allowed to contact reviewed official upstream sources; inference is offline and local.
- No arbitrary shell, arbitrary Python, arbitrary workflow JSON, arbitrary custom nodes, remote code loading or untrusted dynamic imports.
- All subprocesses use fixed adapter-owned argument arrays, shell disabled, filtered environment, bounded stdout/stderr, deadlines and owned process-group cleanup.
- Validate all paths beneath app-managed roots and reject traversal/symlink escape.
- Enforce resource limits before allocation where possible; serialize memory-heavy model loads and cap concurrent generation.
- Handle timeout, user cancellation, app shutdown, backend restart, disk-full, corrupted package, failed publication and interrupted cleanup deterministically.
- Logs and user-facing errors contain stable safe reason codes, not secrets, absolute paths, prompts or raw untrusted process output beyond the project's existing privacy policy.

## 9. Task breakdown and exit criteria

Task ownership and sequence are tracked in docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md. The major gates are: repository baseline; official installability/host audit; source-specific adapter contracts; managed Runtime provisioning; exact model component acquisition; model/runtime resolver and readiness; typed Backend generation/cancellation; video asset lifecycle; Desktop Add Model/Composer/transcript integration; local regression and operational acceptance.

Batch acceptance requires all applicable gates to pass on the developer's macOS environment for every claimed macOS target. Linux CUDA-only support may be accepted as a separately labelled target but cannot satisfy macOS acceptance.

## 10. Local validation ownership and evidence

The maintainer implements, reviews and corrects all project code and documentation directly on main. The developer executes local commands on the target macOS system and returns the unedited command output, tested HEAD SHA, OS/hardware/accelerator details and any runtime/model smoke evidence. The maintainer then diagnoses and corrects source on main and issues exact rerun commands.

Required validation categories:
- Backend focused unittest/pytest suites for catalog, resolver, candidate review, installer, registry, activation, adapter, typed API, cancellation and video assets.
- Targeted Ruff and Python compileall.
- Desktop dart format, focused Flutter service/widget tests and scoped flutter analyze.
- Repository-root git diff --check.
- Runtime acquisition/install/activation/readiness smoke on the declared host target.
- Real model-backed T2V and I2V smoke for each model/mode actually claimed; V2V only when supported.
- Chat preview/playback, explicit save/reload/delete, cancellation and network-disabled inference checks.

No command is recorded as PASS until its actual local output is supplied. GitHub Actions is informational and is not acceptance evidence.

## 11. Non-goals and compatibility

- No Wan 2.2-only architecture or hard-coded Wan 2.2 execution path.
- No claim that every model supports every video mode.
- No changes to Computer Use, Workspace, ActionProtocol or Provider execution boundaries.
- No replacement of the existing Runtime registry/installer/consent/activation systems.
- No silent changes to existing LLM, image-generation, audio or vision behavior.
- No enabling of the Chat Video Generation specialty before complete end-to-end evidence.




## Diffusers initial managed package boundary

The managed Diffusers package-review targets are `linux/x86_64/cuda/generic` and Apple Silicon `darwin/arm64/metal/macos-arm64`. Linux CUDA is selected only when the bounded fixed-path, root-owned `nvidia-smi` probe reports a valid NVIDIA device name, total VRAM and driver version; OS/architecture or a GPU name alone never enables CUDA. The macOS target is selected only after positive Metal capability detection and is not a CPU fallback. Intel macOS, macOS CPU/generic and Windows remain unsupported by this Diffusers package rule. Desktop uses the reported `runtime_target` to gate standalone Install review. Backend marks a candidate installable only when the exact signed Manifest v2 root package contains a CPython wheelhouse, matches the current interpreter implementation/minor and host wheel tags, and includes release-owned health/capability probes and complete provenance. The review remains bound to the Diffusers runtime ID and one-time explicit approval.

Each target release artifact must contain its complete pinned wheel closure, including its compatible PyTorch build and all pipeline dependencies. `prepare_runtime_manifest_v2.py` records actual wheel identities, tags, sizes and SHA-256 values from the archive; it does not resolve or download dependencies. The existing installer creates the venv in private staging and installs only the signed wheels offline. The resulting Registry record remains inactive until the separate activation flow succeeds.

Signed Python wheelhouse limits are 2 GiB per wheel, 6 GiB aggregate and 8 GiB installed size. These are upper bounds, not proof that a chosen release fits. Exact target-specific dependency pins, wheel inventory, complete license/SBOM, signed manifest and trust/replay configuration have not yet been admitted. macOS package-install eligibility does not imply MPS inference: the current CogVideoX adapter remains Linux x86_64 CUDA-only.


## 3.2.3 Diffusers macOS arm64 / CPython 3.14 dependency audit (2026-11-30)

The current root candidate baseline is `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1`, `accelerate==1.16.0`, with `torchvision==0.29.2` conditional on the selected CogVideoX import/runtime path. This is not a complete lock. No transitive versions may be admitted until active PEP 508 requirements and markers are resolved for standard CPython 3.14 / macOS arm64 and the complete wheel set is validated. The dedicated audit records per-release wheel/provenance findings and required gates in `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`.

PyTorch 2.15 requires macOS 15+ for MPS. Its CPython 3.14 arm64 wheel exists but PyPI reports no provenance. TorchVision 0.29.2 publishes a universal macOS arm64 wheel and is ABI-compatible with torch 2.15; its metadata excludes Python 3.14.1, while the reported host is 3.14.6. PyPI reports no provenance for TorchVision 0.29.2 and Accelerate 1.16.0. Diffusers 0.43.0 and Transformers 5.24.1 report PyPI provenance. These facts are release-review inputs, not publisher authentication or runtime acceptance.

The package scope is CogVideoX T2V only; model weights remain separate. Training, CUDA/ROCm/XPU, audio and quantization extras are excluded absent a demonstrated requirement. `torchaudio`, `torchcodec` and `torchvision` must not be added gratuitously. Video export dependencies and all tokenizer/Hub/native dependencies must be established from the exact import graph and locked metadata.

No wheelhouse archive, complete transitive lock, SBOM, offline install, signed manifest, trust/replay configuration or MPS video adapter has been delivered. The CogVideoX adapter host matrix remains Linux x86_64 CUDA only; macOS MPS execution is not enabled.



## VG-02.2 — Versioned generation profile schema v1 (2026-12-09; source implemented)

The current Chat request carries an exact profile version and the following fields: resolution preset, aspect ratio, duration frame count, FPS, detail preset, CFG scale, seed and optional negative prompt. The effective profile reports requested dimensions, aligned native dimensions, final dimensions when produced natively, pipeline type, post-processing capability, frame count and computed duration. The effective profile is persisted in request/conversation-owned transient video asset metadata.

Resolution presets use the nominal shorter edge with one of 16:9, 9:16, 1:1, 4:3 or 3:2. Native dimensions are selected from 32-pixel multiples inside the 256–1280 bounds by minimizing a deterministic weighted aspect-ratio/target-size error. The native short edge must remain within 10% of the requested preset; otherwise the profile is marked as requiring an unavailable upscale. Actual native aspect ratio may differ slightly and is included in profile metadata. The exact native dimensions and reduced native aspect ratio—not the preset label—are the actual generated output and are returned in metadata; Desktop previews both before confirmation, including the actual ratio after alignment. Native bounds are 256–1280 per dimension, multiples of 32.

The current native-only capability matrix is resolved per preset and aspect ratio through GET /api/v1/video-generation/capabilities. Desktop requests this matrix before opening the preflight dialog, uses the Backend response to enable/disable choices, and shows the effective aligned native dimensions. The response reports the conservative registered CPU target; actual device selection, Metal and ANE remain unqualified. The preflight UI disables 144p because exact 144p requires an unimplemented downscale, and disables any aspect/preset combination exceeding native bounds. 2K/4K require an unimplemented upscaler. No resize/upscale is inferred from a preset label. The API reports the registered CPU target and explicitly marks actual device selection, Metal and ANE as unqualified. Unsupported profile requests fail with a stable 422 response; no cloud fallback occurs.

Duration is canonicalized as an integer frame count on the wire. The profile duration is computed as frame_count / fps; valid FPS is 1–24, valid frames are 5–121, and Wan requires (frame_count - 1) % 4 == 0. The backend rejects invalid counts without snapping/rounding. The stable-diffusion.cpp adapter now parses the generated AVI RIFF structure, requires one consistent video stream, matches `avih`/`strh` frame counts and dimensions, counts `00db`/`00dc` frame chunks in `movi`, and verifies the stream rate against the main-header frame interval. Returned duration is derived from `dwLength * dwScale / dwRate`, not copied from request options. The transient asset manager independently enforces `duration == frame_count / fps` and requires the persisted profile's native dimensions, FPS, frame count and duration to match the stored asset metadata. This is container-header/frame-chunk validation; it does not decode frames or prove visual content/per-frame timestamp quality, and the exact managed CLI output still requires developer-local runtime inspection. Detail levels map to 12/20/30 steps (Draft/Standard/High), while CFG is 1–10, seed is 0–2^31−1 and negative prompt is at most 1000 characters. A detail preset does not guarantee perceptual quality.

The profile is currently wired to the Wan 2.2 TI2V stable-diffusion.cpp adapter and AVI asset path. It does not qualify accelerator selection, post-processing, real inference quality or durable asset storage. Local validation is pending.

## VG-02.3 — Typed Backend request/response and capability contract (2026-12-09; SOURCE IMPLEMENTED, LOCAL VALIDATION PENDING)

The generation endpoint now applies strict typed bounds at the Pydantic boundary before profile resolution: profile version and integer controls reject booleans/floats; duration frames are bounded to 5–121, FPS to 1–24, CFG to finite 1.0–10.0, seed to 0–2^31−1, prompt/request/model identifiers have explicit length limits, and negative prompt is limited to 1000 characters. The profile resolver remains authoritative for enumerated presets, exact Wan frame-count congruence, and native Runtime resolution support. Unknown fields remain forbidden.

GET /capabilities and POST /generate now declare typed response models. The capability matrix retains explicit per-preset/aspect native-only support and post-processing availability; its compute-backend object distinguishes the supported registered target from whether that Runtime is currently active. Runtime activity is read from the managed Registry and distinguishes active, inactive and unavailable states; actual device selection remains unverified, and Metal/ANE remain unqualified. Generation responses type the effective profile and request-owned AVI asset metadata, including actual dimensions, timing, digest, ownership IDs and profile snapshot.

Request cancellation now cancels and awaits the owned generation task before returning, consuming a concurrent task failure so it cannot become an orphaned background exception. This does not claim that the underlying CLI cancellation has passed a real-runtime test.

The schema keeps the existing v1 defaults for clients that omit optional profile controls. Unsupported model families, inactive/incompatible Runtime, unavailable post-processing and invalid profile combinations continue to fail closed; there is no cloud fallback. Focused API regression tests cover numeric/type boundaries, v1 defaults, capability runtime state and cancellation-task cleanup.

Local Backend unittest, Ruff, compileall and repository-root diff-check are pending. This source slice is not an end-to-end or VG-02 acceptance result.

---


## VG-02.5 stage resource planning contract (source foundation; not live stage dispatch)

The Backend now has a pure typed planning layer for per-stage CPU, Metal and ANE decisions. Each stage declares an ordered backend preference list, estimated working memory and CPU thread demand. Planning requires explicit backend qualification and checks estimated working memory against available host RAM after reserve and the backend-specific memory budget when supplied. Unknown/unqualified devices are not considered usable; CPU fallback is selected only when CPU is explicitly declared for that stage.

The planner is now integrated with scheduler admission and the adapter's module-level `--backend`/`--params-backend` assignments. The Wan adapter remains one CPU-only monolithic process; the plan does not create independent stage processes. CPU stages without measured working sets rely on the scheduler's host-memory reserve/monitor. A non-CPU route still requires measured per-stage working sets and exact Runtime/model qualification. ANE remains unimplemented for video.

### VG-02.5 stage-plan validation update — 2026-12-09 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The typed stage planner rejects empty plans, duplicate stages and stage sequences that do not follow the canonical pipeline order. Optional stages can be omitted. Invalid resource-snapshot types fail with `TypeError` before resource fields are accessed. This validates canonical plan structure used by the scheduler-to-adapter handoff. The current adapter performs module-level CPU placement in one process; it does not create independently schedulable stages or qualify Metal/ANE execution.

### VG-02.5 active-generation thermal monitoring — 2026-12-09 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

During generation, a separate thermal monitor samples the fixed macOS thermal probe every 3 seconds by default. Two consecutive explicit `constrained` readings cancel the request with `VIDEO_THERMAL_PRESSURE`; cancellation is propagated to the adapter's existing child-process cleanup path. `normal` resets the streak. Unknown, malformed or unavailable samples reset the streak and do not independently cancel. The capability response publishes `inflight_thermal_recheck_interval_seconds` and `inflight_thermal_pressure_samples`. This is a cancellation/defer policy, not direct control of clocks, fans or temperature.


## 2026-12-13 — ADR-144 ComfyUI T2V Provider/API/Chat source increment

The Backend now has a ComfyUI-specific Provider registration branch and /generate/comfyui route, still using the existing VideoGenerationExecutionRegistry. The route consumes a canonical managed-inventory projection and a trusted application-owned request factory; it never accepts raw workflow JSON, paths, package identities or Runtime identities from the caller. Readiness requires exact model/Runtime fingerprints and a typed preflight. Desktop Chat can present that preflight and dispatch the current text_to_video mode, echoing the fingerprints for Backend revalidation.

This closes only the API/Chat source wiring slice. The registration callback and readiness callback are release-owned opt-in inputs. Production Runtime registration, real workflow templates, node-package closure, process bootstrap and model-backed inference remain open. Local Backend/Dart tests and static checks are pending.


## 2026-12-13 — Explicit Desktop ComfyUI Provider registration

Desktop Provider management now distinguishes managed Safetensors video candidates from the existing GGUF/Wan path. A pinned Hugging Face model revision plus declared video task and architecture is offered as a ComfyUI Driver candidate; the user explicitly registers it through the ComfyUI Provider API. The model path is not sent by Desktop. The Backend reprojects the canonical managed inventory and requires its release-owned request/readiness resolvers before registration. No automatic registration occurs merely because a model was downloaded.

## 2026-12-14 — ComfyUI native workflow transcript publication (SOURCE COMMITTED; VALIDATION PENDING)

The user-owned ComfyUI Desktop path now publishes successful output references into the exact active Chat conversation using the existing transcript append endpoint. The execution Request ID is also the transcript append idempotency key. Only opaque asset markers are persisted; media bytes remain in request/conversation-owned transient Chat asset stores. Desktop refreshes the matching active transcript after the append succeeds. Publication failure is separately visible and retryable without repeating generation. Multiple video output references in one assistant turn are supported by the Desktop timeline. This source increment does not change model-family selection, Runtime readiness, or claim model-backed inference qualification. Local Flutter validation is pending.

Implementation follow-up commits: `1dcda16f908bd52bf0859487ad0fd6e30462cc83`, `4e634f19b9207c9f181909b0211bc6eef9dca34c`, `0f5f2afb40f49a9432302613ae7852859236ab42`, `9c3905dece8743ae5d66f9701bc8e9780c58dc90`, and `c71effc88240116c7b428aee8c362f89dc104070`. Local Flutter validation remains pending.
