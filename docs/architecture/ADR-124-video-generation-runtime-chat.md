## 2026-12-10 — VG-02.8 managed multi-format video output (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Chat video request now carries an explicit output container/codec contract. Default is MP4/H.264 8-bit; MP4 supports H.264 or H.265 Main10 10-bit; AVI supports MJPEG 8-bit only. The inline Flutter preflight panel enforces this pairing and locks AVI to MJPEG. Backend converts adapter-native output through a shared managed FFmpeg boundary before asset registration, verifies the actual container/timing/codec/pixel format, and rejects conversion failures without registering an asset. Desktop asset retrieval and Save/Open now accept the actual MP4 or AVI extension.

The managed runtime is pinned to imageio-ffmpeg 0.8.1 / FFmpeg 9.0 for macOS arm64, verifies the executable SHA-256 and version, ignores system PATH and environment overrides, and is collected into the PyInstaller Backend bundle. Conversion uses argument-vector process launch (no shell), a 300-second timeout, scheduler-derived thread budget, bounded output capture, process-group cancellation/reaping, private temporary storage and a 256 MiB output ceiling. H.265 is accepted only when libx265 is present and the final stream reports Main 10 / yuv420p10le.

Supply-chain/release gate: the package wheel has PyPI publishing provenance, but the pinned macOS arm64 executable's upstream source entry has no upstream checksum/signature published. The executable digest is pinned and checked at runtime, but this does not independently establish the upstream publisher's identity. The FFmpeg build's exact GPL/LGPL configuration and corresponding source offer also require review before distributing the bundled binary. Do not treat this batch as release/legal acceptance.

Local Backend tests, Flutter tests/analyzer, macOS arm64 real-encoder smoke tests and packaged-app verification remain pending. See ADR-124, the video output contracts, docs/history/VALIDATION_LOG.md and the VG-02.D roadmap amendment.

---

## 2026-12-09 — VG-02.5 cancellation contract regression

A focused POSIX adapter regression now exercises cancellation during active CLI execution and verifies process exit plus request-scoped temporary-directory cleanup. The implementation remains a single process group per generation. This adds evidence for the existing lifecycle decision without introducing per-stage processes or changing cancellation semantics. Local validation is pending.

## 2026-12-09 — VG-02.5 execution-topology disclosure

**Decision:** The video capability API MUST report the actual execution boundary separately from the per-stage placement plan. The currently admitted stable-diffusion.cpp route is `single_process_serial_cli`; independent stage processes and durable stage-artifact handoff are disabled. Cancellation is scoped to the generation process group.

**Rationale:** `--backend` and `--params-backend` select modules within one CLI invocation. They do not create process boundaries, independently schedulable stages, or inter-stage artifact contracts. Reporting the topology as typed capability data prevents clients and future schedulers from interpreting module placement as stage orchestration.

**Consequences:** Any future independent-stage implementation must first introduce a source-supported stage invocation contract, validated artifact identity/format/ownership, bounded handoff storage, per-stage process lifecycle and cancellation semantics, and resource admission across stage boundaries. Until then, concurrency remains one generation process and the current CPU-only adapter remains authoritative.

**Status:** API disclosure and regression coverage committed; developer-local validation pending. No independent stage execution is implemented or claimed.

---

## 2026-12-09 — VG-02.5 adapter-side CPU-only enforcement (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The stable-diffusion.cpp video adapter now independently rejects non-CPU stage assignments. A caller-supplied plan cannot authorize Metal or ANE merely by constructing a `VideoStagePlan`; the active managed executable is CPU-only. A future accelerator path must pass explicit trusted Runtime/build/model qualification into the adapter before this allowlist changes. Focused regressions cover both model parameter residency and denoising placement. Local Ruff, unittest, compileall and diff-check are pending.

---

## 2026-12-09 — VG-02.5 scheduler-integrated stage planning and CPU module dispatch

**Decision:** The Backend scheduler MUST create the typed stage plan only after queue admission and a second fresh host-memory sample immediately before planning, then pass that plan to the exact adapter invocation. The current admitted CPU Runtime maps text encoding to `te`, latent initialization and denoising to `diffusion`, frame decode to `vae`, model parameter residency to `--params-backend`, and host video encoding to CPU. The fixed adapter emits explicit `--backend diffusion=cpu,te=cpu,vae=cpu` and `--params-backend diffusion=cpu,te=cpu,vae=cpu` assignments. The bounded install/startup CLI probe requires both options on the exact managed executable.

**Safety and qualification:** Stage requirements without calibrated working-set estimates may select CPU only under the scheduler's host-memory reserve and in-flight memory/thermal guards. An accelerator requires an explicitly qualified runtime capability and a non-null stage working-set estimate. Metal remains unqualified; ANE remains unimplemented. Device enumeration is diagnostic only. `--params-backend` disables auto-fit in the pinned CLI, so the adapter does not pass `--auto-fit`.

**Adapter enforcement:** The adapter independently rejects every non-CPU stage assignment with `TASK_UNSUPPORTED`; it does not treat a caller-provided `VideoStagePlan` as proof of Runtime qualification. This second boundary is required because the currently managed executable is registered CPU-only. A future Metal route must add trusted Runtime/build/model qualification to the adapter invocation before the allowlist can change. Regression coverage exercises Metal and ANE attempts in both parameter-residency and execution stages.

**Execution boundary:** The mapping is per-module placement within one serial stable-diffusion.cpp CLI process. It does not imply independent stage scheduling, parallel stages, or an active Metal/ANE route. Upscale remains unsupported. Local Ruff, focused Backend tests, compileall and diff-check are pending.

Pinned CLI reference: https://github.com/leejet/stable-diffusion.cpp/blob/master-1202-825c96f/docs/guides/backend.md

---

## 2026-12-09 — VG-02.5 configurable CPU thread budget

**Decision:** The scheduler reads the physical CPU-core count from the fixed macOS `sysctl -n hw.physicalcpu` probe and computes the stable-diffusion.cpp soft thread limit as `max(1, physical_cores - reserved_cores)`. `MYAGENT_VIDEO_RESERVED_CPU_CORES` configures the number of cores to leave outside the inference thread budget (default `1`, accepted range `0..64`); restart the Backend after changing it. The exact managed CLI must advertise `--threads` in its bounded `--help` probe before installation/startup reconciliation can activate it. The adapter passes the resolved value as `--threads N`.

**Safety semantics:** This is a soft inference-thread budget, not CPU affinity, core pinning or a guarantee that the operating system will leave those cores idle. The configured reserve is clamped so at least one inference thread remains. If physical-core telemetry is missing or malformed, the adapter is invoked with one thread rather than guessing host topology. The API capability response publishes the configured reserve and calculation policy.

**Placement boundary:** The typed stage planner is connected to the scheduler and adapter. The exact managed CLI's `--backend` and `--params-backend` options are required by the bounded install/startup probe; the current CPU Runtime receives explicit `te`, `diffusion` and `vae` CPU assignments. This is module-level placement within one process, not independent stage execution. A Metal-enabled trusted Runtime and measured per-stage working-set estimates remain unqualified; no GPU/Metal route is enabled.

**Status:** Source and regression coverage committed on main; developer-local validation pending.

---

## 2026-12-09 — VG-02.5 resource-aware scheduling and thermal deferral

**Decision:** Video generation admission is owned by one Backend-process **VideoGenerationScheduler**, stored on FastAPI application state and reused by every request. It permits one active stable-diffusion.cpp generation, bounds the waiting queue, rejects duplicate active/queued request IDs, rechecks available physical memory immediately before launch, and applies a profile-specific deadline and process priority. It does not create a second Runtime, worker pool, execution authority or GPU route.

**Profiles:**
- Balanced reserves at least 2 GiB and 25% of total RAM, allows at most two waiters, uses a 60-second queue wait and a four-hour generation deadline.
- Performance reserves at least 1 GiB and 10% of total RAM, allows one waiter, uses a 30-second queue wait and a six-hour deadline. It does not raise OS process priority or enable GPU acceleration.
- Quiet reserves at least 3 GiB and 40% of total RAM, allows one waiter, uses a 90-second queue wait and a three-hour deadline; the fixed local CLI is launched through /usr/bin/nice -n 10 to lower its scheduling priority.

**Thermal policy:** On macOS, pmset -g therm is read with a fixed executable, bounded timeout/output and strict parsing. Only explicit CPU/Scheduler limits below 100 count as constrained. A constrained result is sampled again after three seconds; a second constrained result defers the new request. Unsupported, missing or malformed telemetry remains unknown and is never represented as normal. No direct thermal control is claimed.

**Rationale:** The admitted stable-diffusion.cpp video path is CPU-only and the adapter already serializes its process. Increasing parallelism would oversubscribe memory and conflict with that execution boundary. Bounded queueing, per-request admission and a lower-priority Quiet process preserve responsiveness without claiming independent stage scheduling or accelerator selection.

**Consequences:** Memory thresholds are conservative host-headroom heuristics, not proof that a particular model fits. Unknown thermal telemetry does not establish thermal safety. The scheduler cannot reserve a configurable number of CPU cores or monitor memory continuously during a running CLI process; those remain open qualification work. Cancellation propagates to the owned adapter operation, which terminates its process group and cleans its temporary directory.

**Status:** Partial source implementation committed on main; developer-local Backend/Flutter validation and real M-series resource/thermal benchmarks are pending. Configurable CPU-core reservation is implemented in source; independent stage scheduling and GPU/Metal placement remain open.

---

# ADR-124 — Model-Agnostic Video Generation Runtime and Chat Integration

## 2026-12-09 — VG-02.4 Metal and Apple Neural Engine video execution qualification

**Decision:** A positive macOS Metal hardware probe is not sufficient to activate a Metal video route. Runtime target, build configuration, trusted package provenance, adapter support and model-backed execution must all independently match. The currently managed stable-diffusion.cpp release remains `darwin/arm64/cpu/macos-arm64`; no Metal route is activated by VG-02.4.

**Rationale:** Upstream stable-diffusion.cpp declares `SD_METAL` OFF by default and requires an explicit Metal build option. The current managed release was admitted as CPU and MYAGENT has no trusted Metal-specific package/build identity or real Wan Metal generation evidence. A CLI device listing is diagnostic only; it is not proof of selected backend or successful model execution.

**ANE boundary:** The Wan video path uses GGUF with stable-diffusion.cpp and has no Core ML video adapter or approved converted artifact. ADR-137/LGCF-ANE-T1 is a separate text-generation feasibility track, currently blocked; it must not be interpreted as a video/ANE implementation. A future ANE route requires a model-specific Core ML conversion and adapter, exact artifact provenance, supported graph/operator coverage, and target-host evidence of actual ANE execution. Requesting all Core ML compute units or detecting Apple Silicon does not prove ANE placement.

**Consequences:** Capability APIs expose host Metal support, Runtime target/state, Metal eligibility and ANE implementation state separately. CPU remains the only currently admitted video route. Metal/ANE remain fail-closed; no implicit fallback or target mutation is permitted.

**Status:** Accepted qualification boundary; accelerator activation remains blocked pending the evidence above.

---


## 2026-12-07 — stable-diffusion.cpp managed macOS release installation — ADR-124 implementation amendment

Decision: Admit a narrow native release-installation strategy for stable-diffusion.cpp without claiming a video inference adapter. The existing official GitHub release acquirer and Runtime consent/operation/registry lifecycle are reused; no parallel installer or trust root is introduced. Only the exact macOS arm64 release ZIP matching the source-specific asset pattern is eligible. Upstream macOS CI builds universal arm64/x86_64 binaries without the stable-diffusion.cpp -DSD_METAL=ON option. GGML may still compile its generic Metal backend by default on Apple; because actual Metal execution has not been smoke-tested, the managed Runtime uses a conservative CPU target. Secure extraction requires a unique arm64 Mach-O sd-cli; successful publication is inactive.

Consequences: Runtime installation is now available through the engine card when a matching official release exists. The direct-release trust level remains upstream release metadata only, with publisher digest verification conditional on upstream supplying it. No model weights are installed, and no video task is made executable. The adapter, activation/readiness and video Chat gates remain open. Local Backend/Flutter tests and target-host install smoke are pending.

**Date:** 2026-11-29  
**Status:** ACCEPTED — partial implementation; Diffusers release admission and end-to-end video Chat remain open  
**Scope:** Local video-generation engines, model/runtime compatibility, managed Runtime provisioning, and ordinary Chat delivery  
**Governing boundaries:** ADR-121, ADR-123, the Runtime installation/consent contracts, and the Chat Model Selection Contract

## Context

MYAGENT already has a canonical bundled inference-engine catalog and a shared managed Runtime adapter/registry lifecycle. The catalog declares video-related projects, but catalog metadata is not proof of a source-specific video adapter, host compatibility, installability, activation, model readiness or Chat dispatch.

Current source evidence includes:
- Diffusers has a narrow CogVideoX text-to-video adapter for a pre-provisioned Linux x86_64 CUDA environment. It returns validated MP4 bytes but does not create a durable Chat video asset.
- ComfyUI has a restricted core-node text-to-image adapter; that adapter is not a video adapter.
- stable-diffusion.cpp is declared for GGUF + video_generation. A managed official-release installer now supports a conservative macOS arm64 CPU target; generic GGML Metal may be present but actual Metal execution, an accepted video adapter, model readiness and activation are not established.
- The Chat specialty taxonomy already includes Video Generation as a planned specialty, but Chat Model Selection keeps it unavailable until a complete typed dispatch path exists.
- The existing Chat Asset Manager contract is image-only. It cannot be treated as a video persistence contract.

## Decision

1. **Video generation is model-agnostic.** MYAGENT must support eligible video models across model families; no code path, UI flow, registry identity or acceptance criterion may be Wan 2.2-only.
2. **Model, task, Runtime and host compatibility are independently resolved.** The resolver must use canonical model identity/revision, architecture, exact model task/mode, artifact format/component manifest, source-specific adapter capability and exact host target. It must not infer compatibility from a display name, filename, extension or catalog declaration.
3. **The existing managed Runtime architecture is authoritative.** Reuse ManagedRuntimeInferenceAdapterRegistry, the existing Runtime consent/review and installation operation lifecycle, ManagedRuntimeRegistry, activation controller and rollback/recovery contracts. Do not introduce a parallel installer, Runtime registry, active pointer, trust root or consent mechanism.
4. **Phase boundaries remain binding.** Adapter implementation and provisioning remain separate as required by ADR-123. Provisioning must not be called from adapter registration/dispatch. Installation publishes an inactive Runtime; activation/readiness remain separate lifecycle gates.
5. **Every execution path is source-specific and typed.** Video generation must use a task-specific method/request/response (for example generate_video) rather than overloading generic text generate(prompt). Unsupported mode, architecture, format, host or adapter must fail closed with a stable reason.
6. **The initial Runtime candidates are Diffusers, ComfyUI and stable-diffusion.cpp.** This is an audit scope, not a declaration that all three are installable or support the same models/platforms. The installability audit must establish official source, package/dependency closure, provenance, exact host matrix and supported execution modes before an installer or capability is enabled. Additional engines can be admitted through the same contract when evidence supports them.
7. **Model artifacts are distinct from Runtime packages.** A model package may contain required encoders, VAEs, text encoders, transformer components, tokenizers, configuration and weights. The model inventory must bind the exact revision and complete required component set; partial packages cannot be marked ready. Runtime installation must not silently download or substitute model weights.
8. **Chat capability is gated by end-to-end evidence.** The Video Generation specialty may show a model as executable only when the exact model revision, active/healthy Runtime, model readiness and matching Chat dispatch path are all verified. The user explicitly selects the exact model; no implicit fallback, model substitution, fan-out or remote execution is permitted.
9. **Video assets require a video-specific lifecycle.** Do not widen the image-only ChatAssetManager by assuming image semantics apply to video. Define bounded transient input/output, request/conversation ownership, media validation, quota, explicit save, integrity, cleanup, authenticated retrieval and Desktop playback for video.
10. **Local-first and fail-closed behavior is mandatory.** Generation must execute locally through the selected compatible Runtime. No arbitrary external endpoint, cloud fallback, arbitrary ComfyUI workflow/custom-node execution, arbitrary shell command, remote model code or hidden network fetch is allowed in inference. Any acquisition network access is limited to the reviewed official candidate/artifact process.
11. **Platform support is evidence-based.** macOS Apple Silicon is the first developer validation target, but no engine is presumed to support macOS/Metal. The audit must report supported/unsupported host tuples independently for each engine and model. Linux CUDA support in an existing adapter must not be presented as macOS support.

13. **Runtime installation is hardware-family-agnostic, not developer-device-specific.** An engine integration and its installer must not be hard-coded to the developer's current machine or a single device generation (for example, one Mac model or M4). Each engine must define a reusable, evidence-based compatibility and installation strategy for every upstream-supported host family/tuple. At installation time, the resolver selects the compatible engine build and dependency closure from the detected OS version, CPU architecture, supported accelerator/backend and ABI/runtime constraints. For macOS this means supporting all Mac generations and architectures that the exact upstream engine/dependency versions support (for example, supported Apple Silicon generations such as M1/M2/M3/M4, and Intel Macs only where upstream dependencies still support them); it does not mean claiming universal compatibility. A new hardware generation should work through compatibility rules/catalog updates where upstream compatibility permits, not through a device-specific installer rewrite. Unsupported or unverified tuples fail closed with an explicit reason. Hardware detection is an input to compatibility selection, never a trust or installation authorization signal.

12. **Validation and acceptance are local.** Developer-local Backend/Flutter tests and the required host/model smoke checks are the acceptance evidence. GitHub Actions is informational only. Unrun tests and unavailable host/model smoke checks remain explicitly pending.

## Consequences

- Runtime installers are reusable across every host tuple admitted by exact engine/dependency compatibility evidence; no installer may assume the developer's current Mac generation. Support remains bounded by upstream compatibility and the admitted package/dependency closure.

- The three initial engine candidates may progress at different rates and may be unsupported on the developer's host.
- The first implementation may deliver only a subset of video modes for an exact model/Runtime pair. Unsupported modes remain unavailable.
- Runtime package installation, model package acquisition, activation, model readiness, inference and Chat asset persistence remain separate observable states.
- Chat video generation cannot be enabled merely because a model is listed or a Runtime is installed.
- The batch is complete only after the applicable runtime, model, Chat and local validation gates in docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md pass.

## Related contracts

- docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md
- docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md
- docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md
- docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md
- docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md
- docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md
- docs/backend/CHAT_ASSET_MANAGEMENT_CONTRACT.md
- docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md


## VG-01 implementation decision — Diffusers official Python package acquisition (2026-11-30)

**Decision:** Diffusers package installation uses the existing Runtime consent, durable install-operation and managed Registry lifecycle. It supports two source strategies without creating a parallel installer: signed Runtime Manifest v2 for release-owned artifacts, and a narrowly scoped Direct Upstream PyPI path for Apple Silicon macOS. The direct path is explicitly lower assurance than a signed release and must never claim publisher authentication.

**Managed installation targets:** Direct PyPI acquisition is restricted to `darwin/arm64/metal/macos-arm64`, macOS 15+, positive Metal detection and CPython 3.11–3.14. The pinned root packages are `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1`, and `accelerate==1.16.0`; the resolver obtains the complete active dependency closure from official PyPI metadata and accepts compatible binary wheels only. Linux x86_64/CUDA remains on the signed Manifest v2 path. Intel macOS and macOS CPU fallback are not admitted by the direct PyPI path.

**Provisioning flow:** Desktop first requests a metadata-only candidate review. The user explicitly selects Install; Backend re-resolves the exact PyPI release set, binds the one-time approval to the candidate fingerprint and installed-version baseline, then downloads the exact wheels from `files.pythonhosted.org`. Every wheel's size and SHA-256 are checked against PyPI release metadata. The private wheelhouse is installed offline into a new CPython venv with `--no-index --no-deps --only-binary=:all:`; `pip check`, exact distribution versions, Diffusers/CogVideoX imports and MPS availability are verified before atomic publication. Download progress and cancellation flow through the existing install operation. The Registry record is inactive; activation remains a separate action.

**Trust semantics:** PyPI metadata digests establish byte consistency with the metadata fetched from PyPI, not publisher identity. The direct candidate and Registry record must retain `publisher_identity_verified=false` and `signed_candidate_bound=false`. No synthetic Manifest v2 sequence, signature or archive digest may be created. Torch's missing PyPI provenance remains an explicit limitation. A signed Manifest v2 release remains the higher-assurance path where release-owned signing and trust configuration are available.

**Resource policy:** The direct PyPI wheelhouse is bounded to 128 wheels, 256 MiB per wheel and 1 GiB aggregate. Signed Python environments retain the 2 GiB per-wheel, 6 GiB aggregate and 8 GiB installed-size ceilings. These are limits, not evidence that a release fits. The direct path is restricted to the existing macOS CPython target; it does not bypass the signed Linux/CUDA release path.

**Consequences:** Installing the Diffusers engine on macOS does not install model weights, activate the Runtime, establish adapter readiness or enable CogVideoX video inference. The existing CogVideoX adapter remains Linux x86_64/CUDA only until a separate MPS adapter and end-to-end model execution are proven.

## 2026-11-30 — Diffusers macOS CPython 3.14 root dependency audit addendum

For the proposed `darwin/arm64/metal/macos-arm64` package-install target, the official-release candidate roots are `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1`, `accelerate==1.16.0`, and conditional `torchvision==0.29.2`. The latter remains conditional on the exact CogVideoX pipeline import/runtime requirements. This is a candidate baseline, not a locked dependency closure.

The release audit must resolve every active dependency for standard CPython 3.14 on macOS arm64, reject sdists, inspect native dylib closure, produce a complete license inventory/SBOM, measure wheelhouse and installed size, and test the exact CogVideoX pipeline on MPS before any MPS adapter change. PyTorch 2.15 requires macOS 15+ for MPS. PyPI currently reports no provenance for the selected torch, torchvision and accelerate release files; that absence must be recorded and reviewed rather than replaced by a digest-only trust claim. See `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`.

No signed release, trust configuration, replay checkpoint, actual offline install or macOS inference is admitted by this addendum. The existing production fail-closed boundary and Linux/CUDA-only CogVideoX adapter remain unchanged.

## 2026-12-07 amendment — Direct PyPI Diffusers installs execute in the local Backend

**Decision:** The primary macOS Direct Upstream PyPI Diffusers installation path executes environment creation, wheel installation and import/readiness checks directly from the already-running local Backend using its sys.executable. It MUST NOT require the signed XPC Worker, OfflineRuntimeClient relay, App Group staging, Worker sandbox inheritance, or the Worker network-client entitlement probe. The separate offline-bundle import path remains a distinct source strategy and is not changed by this amendment.

**Context:** Repeated live installs reached the XPC Worker but failed before a usable Runtime was published. The project already contains a managed Direct PyPI wheelhouse installer that creates a CPython venv from the local Backend interpreter, validates every acquired wheel against the reviewed PyPI size/SHA-256 inventory, runs pip check and the Diffusers/PyTorch/MPS smoke checks, then publishes through the existing managed staging, atomic rename and Registry transaction.

**Rationale:** Direct local execution removes a redundant native process boundary from a package workflow that is already initiated and supervised by the trusted local Backend. It also makes failures observable through the Backend's existing bounded process runner. The user explicitly accepted that this Direct PyPI route no longer receives the XPC Worker sandbox and network-denial guarantees.

**Consequences:** Backend downloads the exact approved wheels from official PyPI, verifies their bytes, and invokes pip locally against the verified wheelhouse. pip install remains --no-index --no-deps --only-binary=:all: because the complete dependency closure is resolved and downloaded beforehand; this is dependency determinism, not a Worker network restriction. Runtime publication remains inactive until the separate activation flow. PyPI metadata hashes still do not authenticate publishers. Process timeouts, cancellation, private staging, path/link validation, exact package-version checks, pip check, import/MPS smoke, atomic publication and Registry consistency remain enforced. The Direct PyPI path is no longer claimed to have XPC sandbox/network isolation.

**Status:** Source and regression changes committed. Developer-local Backend pytest/Ruff/compileall and Flutter format/test/analyze validation are pending; a live macOS Diffusers installation has not yet been rerun. No install success is claimed.


## 2026-12-09 — VG-02.5 typed per-stage resource planning foundation

**Source change:** Added `backend/agent/inference/video_resource_planner.py` with typed pipeline stages, CPU/Metal/ANE capability records, RAM/thread snapshots and deterministic stage planning. A backend is selectable only when its capability is explicitly qualified and its estimated working set fits both host headroom and any reported backend memory budget. Unknown capability and missing qualification fail closed; CPU is not silently added to a stage's declared backend preferences.

**Boundary:** This is the planner contract and pure decision layer, not stage execution. The current stable-diffusion.cpp Wan adapter remains a monolithic CPU-targeted process and does not expose independently schedulable model stages. Metal and ANE are not enabled. Adapter stage instrumentation, measured per-stage working-set estimates, trusted Runtime qualification and actual execution dispatch remain required before this planner can be wired to live inference.

**Tests added:** `backend/tests/test_video_resource_planner.py` covers unqualified accelerator fallback, qualified Metal selection only when memory fits, memory-pressure blocking, unknown ANE state and duplicate capability rejection.

**Status:** Source committed; developer-local Ruff/unittest/compileall/diff-check pending. No accelerator execution or VG-02.5 acceptance is claimed.

## 2026-12-09 — VG-02.5 in-flight thermal policy

**Decision:** Keep the existing pre-launch thermal admission check and add a concurrent monitor during the active CLI generation. Two consecutive explicit CPU/Scheduler-constrained readings (default 3-second interval, threshold 2) cancel the request using the scheduler's normal cancellation path. A normal sample resets the streak; unknown, malformed or unavailable telemetry resets it and cannot independently cancel or be reported as thermally safe.

**Rationale:** Sustained thermal constraints may emerge after a long CPU-bound generation starts. Cancellation preserves the single-process resource boundary and delegates termination/reaping/temp-directory cleanup to the already-owned adapter task. The monitor does not claim direct thermal control.

**Status:** Source and focused regression tests committed on main; local validation pending.

 
## 2026-12-10 — VG-02.A Model-Agnostic Execution Contract amendment

**Decision:** Define a shared typed Backend execution boundary for video-generation drivers. Trusted application composition explicitly registers drivers; requests bind exact model identity/revision/architecture/task/format/fingerprint, Runtime ID and host target; results must preserve exact model/Runtime provenance. Dispatch is one-shot, bounded by a request deadline, cancellation-aware and has no implicit retry or fallback.

**Rationale:** The parent ADR already requires model-agnostic video generation and independent model/task/Runtime/host resolution. The existing Wan 2.2/stable-diffusion.cpp path and Diffusers/CogVideoX adapter remain engine-specific. A neutral contract makes the future adapter migration explicit without falsely promoting currently unqualified models or hosts.

**Consequences:** The contract is additive and not yet wired into the production Chat API. Existing Runtime installation/activation/readiness, model-component readiness, resource admission, asset inspection/storage and Chat selection gates remain unchanged. No new model family, Runtime, accelerator or remote execution route is enabled.

**Status:** Contract source committed; focused local validation and production adapter migration pending. See docs/protocols/VIDEO_GENERATION_EXECUTION_CONTRACT.md.
