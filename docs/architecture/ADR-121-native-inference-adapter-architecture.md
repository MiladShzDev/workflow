## Current phase boundary clarification — ADR-123 (2026-11-27)

ADR-123 separates inference-driver implementation (Phase I) from Runtime acquisition and installation (Phase II). The current main-branch registry has sixteen source-specific drivers (llama.cpp-cli, Ollama, whisper.cpp, faster-whisper, MLX-LM, OpenVINO, ONNX Runtime, ONNX Runtime GenAI, Piper, MLC-LLM, Transformers, vLLM, SGLang, TensorRT-LLM, DeepSpeed and ExecuTorch) and 14 fail-closed declarations. Deferred descriptors now use adapter_state=deferred, deferred_reason=source_specific_inference_driver_not_implemented, compatibility execution_state=adapter_not_implemented and failure ADAPTER_NOT_IMPLEMENTED. No installation status is encoded by adapter state. Existing acquisition code is Phase II and must not be invoked by Phase-I adapter registration or dispatch. The 30-entry Desktop catalog/UI remains unchanged.

See [ADR-123](ADR-123-runtime-adapter-provisioning-phase-boundary.md) and [the Native Inference Engine Contract](../protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md).

---

## 2026-11-26 — Batch 2 whisper.cpp ASR source driver (SOURCE COMMITTED; VALIDATION PENDING)

A source-specific whisper.cpp adapter now implements a bounded CLI-backed ASR method and is composed in the existing registry. It does not reuse the text-generation `generate()` contract for audio. Until the dedicated authenticated ASR dispatch path and model/audio ownership are integrated, the adapter remains non-executable in Registry resolution (`execution_ready=False`). The currently pinned build-lock evidence supports only macOS 15+ arm64 CPU; no additional host or accelerator target is inferred. This preserves the accepted single-registry and fail-closed architecture.

---

## 2026-11-26 — Batch 1 lifecycle contract implementation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The accepted adapter contract is now extended in the existing registry with `RuntimeInferenceHealth`, `RuntimeInferenceReadiness`, stable failure categories and exact resolution-reason methods. Health checks are bounded and adapter-owned. Runtime readiness is not model readiness: model readiness remains unknown until a model-specific probe supplies evidence. The shared deadline wrapper bounds generic managed inference and managed Ollama inference; cancellation propagates unchanged to adapter cleanup. llama.cpp and Ollama implement runtime-level health probes. Existing `resolve()`, `supports()`, `generate()`, llama.cpp generation behavior and managed execution leases remain backward-compatible.

No parallel registry, generic subprocess driver, new Runtime identity, new platform claim, installer, or model capability is introduced. Local validation is pending.

---

## 2026-11-26 — Batch 2 first target: managed native Ollama driver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing managed adapter registry now composes a source-specific `ollama` driver alongside `llama.cpp-cli`. The driver starts only the exact executable returned by the trusted active Runtime controller using fixed argv (`ollama serve`), a filtered environment, a dynamically selected loopback port and a bounded `/api/version` readiness probe. It owns the process group through Backend shutdown, bounds concurrent generation to two requests, and uses the existing local request cancellation path.

The new authenticated `POST /api/v1/native-inference/ollama/generate-managed` route requires the exact active Runtime ID `ollama`, an execution lease and an exact host-target match. The release composition selects its primary Runtime before startup with trusted `MYAGENT_PRIMARY_RUNTIME_ID=ollama`; the default remains `llama.cpp-cli`. Model identity is an Ollama model tag, not a filesystem path. The driver checks the local `/api/tags` inventory before generation, rejects cloud tags, and never invokes model pull. Only text generation is supported in this slice; vision and embeddings remain deferred.

Host gates follow official upstream documentation: macOS 14+ arm64 (CPU/Metal) or x86_64 (CPU), and Windows 10 22H2+ x86_64 (CPU). Metal is declared only for macOS arm64; CUDA, Vulkan and other GPU backends are not declared. Official references: https://github.com/ollama/ollama/blob/main/docs/macos.mdx and https://github.com/ollama/ollama/blob/main/docs/windows.mdx.

Runtime acquisition, model download, installation, activation/recovery provisioning and real inference smoke remain separate gates. This source batch does not download or install any executable, package, model or dependency. Developer-local tests, Ruff, compileall and diff-check are pending; no PASS is inferred from source commits.

---

## Clarification — catalog metadata remains non-authoritative (2026-11-26)

The 25 deferred registry entries retain the catalog's current format/task values only as declared metadata. They do not expose these values as supported formats/tasks, supports() returns false, and generation resolution excludes them. This preserves the ADR boundary: only a concrete, trusted driver implementation with its own tests may assert model/task support or host compatibility.

---

## Implementation refinement — declaration is not execution readiness (2026-11-26)

The registry registers all 30 catalog identities without treating registration as proof of executable support. Five have source-specific execution drivers (llama.cpp-cli, Ollama, whisper.cpp, MLX-LM and OpenVINO); the remaining 25 projects are represented by app-owned fail-closed declarations.

The remaining 25 declarations are marked adapter_not_implemented, are excluded by executable resolve(), declare no host target matrix, and fail closed with ADAPTER_NOT_IMPLEMENTED if generate() is called. Empty catalog format/task lists are not guessed or filled. The Desktop catalog maps each project to its corresponding runtime ID. Installation is governed separately by Phase II under ADR-123.

This refinement does not claim that all 30 native drivers have been completed. Concrete driver implementations, host-target evidence, health/readiness, timeout/cancellation/cleanup, and per-platform local smoke tests remain mandatory. No runtime files are downloaded or installed by adapter registration.

---

# ADR-121 — Native adapter architecture for the 30 bundled inference projects

**Date:** 2026-11-26  
**Status:** ACCEPTED ARCHITECTURE; REGISTRY SLICE DEVELOPER-LOCAL VALIDATION PASS (macOS); OLLAMA DRIVER SOURCE-COMMITTED; BATCH 2 LOCAL VALIDATION PENDING  
**Scope:** Local AI Setup → System & Inference Engines → Bundled inference engines

## Context

The Desktop catalog contains 30 curated upstream project identities. The catalog is a discovery/presentation inventory, not evidence that 30 native runtimes are installed, compatible, executable, or ready. Its current exact managed-runtime mapping contains only `llama.cpp-cli` for llama.cpp. Ollama, whisper.cpp, MLX-LM and OpenVINO have source-specific native drivers in addition to llama.cpp-cli; the remaining 25 non-llama.cpp records are deferred declarations.

The 30 records are heterogeneous: standalone runtimes, in-process libraries, model execution frameworks, speech pipelines, diffusion workflows, and serving/distributed systems. Some catalog tasks also describe training, which is not an inference capability. A single generic subprocess wrapper or one shared adapter that trusts catalog metadata would create false support claims and unsafe command execution.

The requested product target is Windows and macOS, with native local execution. This does not imply that every upstream project supports both operating systems, CPU architectures, accelerators, or all catalog tasks.

## Decision

1. **Keep the 30-entry Desktop catalog as project identity only.** A catalog record never registers executable code, an adapter, an install source, a model format, a supported task, or a platform capability by itself.
2. **Use one trusted app-owned adapter identity per executable runtime identity.** An adapter may share an internal driver implementation with another adapter only when the upstream execution contract, artifact format, lifecycle, and security properties are demonstrably equivalent. Each public runtime identity remains explicit and independently testable.
3. **Native execution means local execution owned by MYAGENT.** Supported modes are an app-managed native process with a fixed, validated executable/argument contract, or a trusted in-process library integration. Remote providers and arbitrary user-configured HTTP endpoints are out of scope. A locally managed serving process may be considered only when MYAGENT owns its complete process lifecycle and it is not silently treated as a remote provider.
4. **Never use catalog-supplied commands or arbitrary shell strings.** Executable identity, fixed argument construction, environment allowlist, working directory, model-path access, resource limits, cancellation and process-tree cleanup belong to trusted adapter code. Use argument arrays and no shell. Do not execute model metadata or provider output.
5. **Treat Windows and macOS as independent target profiles.** Each adapter declares exact supported OS, architecture, ABI, accelerator/backend and minimum runtime requirements. A project may support Windows only, macOS only, both, or neither for a specific host profile. Unsupported combinations fail closed with stable reason codes; no cross-platform support is inferred from the catalog.
6. **Separate framework, task and model-format capabilities.** Register only inference tasks actually implemented by the adapter. Training-only catalog tasks are not exposed through the inference API. A project that is primarily a toolkit, workflow engine, distributed scheduler or server must provide a concrete local inference execution contract before it can be registered as an inference adapter.
7. **Preserve the existing managed Runtime lifecycle and both approved provenance paths.** Continue to support the signed Manifest v2 path where configured and the exact official-upstream candidate path accepted by ADR-120. Preserve source/release/asset identity, digest provenance (publisher-declared versus locally computed), dependency closure, explicit consent, install, Registry publication, activation, rollback and readiness. Never fabricate a signed manifest for an upstream artifact. Adapter availability is not installability; installation is not activation; activation is not successful generation.
8. **Extend the existing application-owned `ManagedRuntimeInferenceAdapterRegistry`; do not create a parallel registry.** The current `supports/generate` protocol is the compatibility baseline, but it must be evolved through a versioned contract to include deterministic inspection/resolution, host compatibility, health/readiness, bounded execution, cancellation and structured errors. Preserve existing llama.cpp behavior and compatibility.
9. **Keep capability reporting evidence-based.** A runtime is reported as supported only when its adapter is registered and its exact host/model/task requirements are satisfied. Installed/active/ready/generation-verified are separate states and require their existing evidence gates.

## Required adapter contract

Each adapter must declare:

- stable `runtime_id` and upstream project identity;
- supported OS, architecture, ABI, execution mode and verified backend requirements;
- accepted model formats, model architectures where known, and inference tasks;
- executable/library identity and supported version range;
- dependency and resource requirements;
- bounded inspect/resolve, health-check, execute and cancel behavior;
- stable error/reason codes and observability fields;
- security policy for model paths, temporary files, environment and process lifecycle.

Generation must be bounded by request deadline, prompt/input/output limits, concurrency limits and resource policy. Cancellation must terminate owned work and release resources. No adapter may mutate Workspace; inference output returns through the existing Provider/Agent boundary.

## Delivery sequence

- **Batch 1 — Contract and registry foundation:** formalize the adapter descriptor and lifecycle contract, host target model, stable failure taxonomy and registry composition while retaining the existing llama.cpp adapter.
- **Batch 2 — First approved source-specific targets:** implement Ollama, whisper.cpp, OpenVINO and MLX-LM using the existing Official Runtime Adapter Roadmap; each retains its distinct distribution, host and inference-task constraints.
- **Batch 3 — Speech and media runtimes:** add ASR/TTS/image/video adapters with task-specific input/output contracts and bounded media handling.
- **Batch 4 — Accelerator-specific runtimes:** add Metal, CUDA, TensorRT and other backends only where host probes and official distributions prove support. Unsupported hosts remain unavailable.
- **Batch 5 — Frameworks and local serving projects:** admit Transformers, PyTorch, TensorFlow, Triton, BentoML, Ray and similar projects only where a concrete local inference path (not training/distributed orchestration alone) is implemented and supported on the target OS.
- **Batch 6 — Desktop integration and acceptance:** show truthful adapter/install/active/ready states, connect selection to the existing model compatibility and consent flows, and run developer-local validation on Windows and macOS.

Every batch is bounded, reviewed and validated locally by the developer before acceptance. No source-level or catalog-only evidence is represented as a successful real inference run.

## Consequences

The requested total is 30 catalog entries, not a promise of 30 universally supported Windows/macOS executables. The implementation must provide explicit adapter coverage or a precise unsupported status for every catalog entry and host profile. A card cannot become Installed, selectable or Ready solely because its upstream repository exists.

Batch 1 is in progress: exact host-target typing, trusted registration validation, descriptor exposure and fail-closed host resolution are source-committed and developer-locally validated on macOS (10 focused tests, Ruff, compileall and root diff-check PASS on main HEAD 0b2fba0029d6740e90ecb94fac80696aa58199b1). This does not establish Windows validation or additional runtime support. Health/readiness and execution-lifecycle contract work remains open. Native inference remains fail-closed until each real adapter has local validation evidence.

## References

- `desktop/assets/inference_engines/runtime_engine_catalog.json`
- `backend/agent/inference/runtime_inference_adapters.py`
- `backend/agent/inference/runtime.py`
- `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`
- `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`
