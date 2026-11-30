# ADR-124 — Model-Agnostic Video Generation Runtime and Chat Integration

**Date:** 2026-11-29  
**Status:** ACCEPTED — partial implementation; Diffusers release admission and end-to-end video Chat remain open  
**Scope:** Local video-generation engines, model/runtime compatibility, managed Runtime provisioning, and ordinary Chat delivery  
**Governing boundaries:** ADR-121, ADR-123, the Runtime installation/consent contracts, and the Chat Model Selection Contract

## Context

MYAGENT already has a canonical bundled inference-engine catalog and a shared managed Runtime adapter/registry lifecycle. The catalog declares video-related projects, but catalog metadata is not proof of a source-specific video adapter, host compatibility, installability, activation, model readiness or Chat dispatch.

Current source evidence includes:
- Diffusers has a narrow CogVideoX text-to-video adapter for a pre-provisioned Linux x86_64 CUDA environment. It returns validated MP4 bytes but does not create a durable Chat video asset.
- ComfyUI has a restricted core-node text-to-image adapter; that adapter is not a video adapter.
- stable-diffusion.cpp is declared for GGUF + video_generation, but managed installation and an accepted video execution adapter are not established.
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


## VG-01 implementation decision — Diffusers signed Python package (2026-11-29)

**Decision:** The initial managed Diffusers Runtime package must be admitted through the existing signed Runtime Manifest v2 CPython wheelhouse contract. The app must not resolve or install Diffusers/PyTorch online through an unrestricted pip invocation or create a parallel consent/installer/Registry path.

**Managed installation targets:** retain `linux/x86_64/cuda/generic` and add `darwin/arm64/metal/macos-arm64` for signed CPython wheelhouse review and offline installation. The macOS target is Apple Silicon only and is selected only after the existing positive Metal probe; Intel macOS and macOS CPU fallback are not admitted by this Diffusers package rule. A signed macOS wheelhouse must independently prove exact OS/Python wheel compatibility and its complete dependency closure. The existing CogVideoX T2V inference adapter remains Linux x86_64 CUDA only; admitting the macOS package target does not enable MPS video execution, activation or readiness.

CUDA remains selected only from the SystemProfiler's bounded fixed-path root-owned NVIDIA driver probe, including device name, total VRAM and driver version; OS/architecture or an unverified GPU name is insufficient.

**Provisioning flow:** A release owner freezes the exact Diffusers, PyTorch CUDA, Transformers, Accelerate and pipeline dependency closure into one immutable archive. The manifest-draft tool derives each wheel's canonical project/version, filename, target-compatible wheel tags, byte size and SHA-256 from the archive. Candidate review and installation recheck the wheel tags against the actual host. The release owner reviews source revision, provenance, license/SBOM and signed health/capability probes, measures the installed-size ceiling, then signs the manifest using the existing release signing process. Desktop reviews exactly one host-compatible signed candidate; explicit one-time consent starts the existing managed install operation. The installer creates a private CPython venv, installs only the signed wheels offline, checks dependency closure and publishes an inactive Runtime record. Activation remains a separate operation.

**Resource policy:** Signed Python environments are bounded to 128 wheels, 2 GiB per wheel, 6 GiB aggregate wheelhouse and 8 GiB installed size, within the existing 8 GiB artifact and 16 GiB expanded-install limits. These are ceilings, not evidence that a particular release fits. Direct Upstream OpenVINO/MLX-LM acquisition keeps its separate 1 GiB wheelhouse policy.

**Consequences:** Diffusers is not installable merely because the engine card exists or upstream PyPI metadata is available. The exact signed package, trusted manifest endpoint, replay state, provenance, probes and dependency/license audit must exist. The current source tree has the review and manifest-drafting path, but no admitted Diffusers release artifact. The managed installer may review/install only the Linux CUDA and Apple Silicon Metal targets above when their exact signed wheelhouses are admitted. Video execution remains Linux x86_64 CUDA only until a separate MPS adapter/host audit proves otherwise.


## 2026-11-30 — Diffusers macOS CPython 3.14 root dependency audit addendum

For the proposed `darwin/arm64/metal/macos-arm64` package-install target, the official-release candidate roots are `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1`, `accelerate==1.16.0`, and conditional `torchvision==0.29.2`. The latter remains conditional on the exact CogVideoX pipeline import/runtime requirements. This is a candidate baseline, not a locked dependency closure.

The release audit must resolve every active dependency for standard CPython 3.14 on macOS arm64, reject sdists, inspect native dylib closure, produce a complete license inventory/SBOM, measure wheelhouse and installed size, and test the exact CogVideoX pipeline on MPS before any MPS adapter change. PyTorch 2.15 requires macOS 15+ for MPS. PyPI currently reports no provenance for the selected torch, torchvision and accelerate release files; that absence must be recorded and reviewed rather than replaced by a digest-only trust claim. See `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`.

No signed release, trust configuration, replay checkpoint, actual offline install or macOS inference is admitted by this addendum. The existing production fail-closed boundary and Linux/CUDA-only CogVideoX adapter remain unchanged.
