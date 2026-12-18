## 2026-12-16 — ADR-144 ComfyUI request-scoped cancellation validation amendment

Developer-reported local validation at source HEAD `6855299c65b84750eea1266edfa14ef24df3ec56`: six focused ComfyUI execution/API/Product pytest modules passed **88 tests and 16 subtests**; scoped Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning remains. This validates the request-scoped queue cancellation and process-local quarantine regression scope only, not OS child-process or accelerator-kernel termination. Batch G remains PARTIAL.

---

## 2026-12-16 — Batch G Product progress admission ownership (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The application-scoped VideoGenerationProductService now owns the bounded progress-record admission policy, including its synchronization lock, 64-record capacity, terminal-only retention/eviction, duplicate Request ID protection and malformed-state fail-closed behavior. It reports a transport-neutral VideoGenerationProgressReservationError; the family orchestration adapter maps that domain failure to VideoGenerationProductError without introducing FastAPI dependencies. Wan and CogVideoX use the same service-owned admission path. Native ComfyUI's independent progress lifecycle is unchanged.

Added service-level regressions for invalid reservation bindings and retained active/unknown records, plus a mapping regression proving the typed service failure is translated without mutating the prior record. Existing capacity and terminal-eviction cases now exercise the application service directly.

Implementation commit: `bbdcf5847f1160191cdc82057c8241d26acb9dc7`. This is an ownership/lifecycle boundary increment, not a claim that the full family orchestration has moved into Driver implementations. Local pytest, Ruff, targeted compileall and repository-root git diff --check have not been run in this GitHub-connected environment. No validation PASS is claimed; Batch G remains PARTIAL.

## 2026-12-16 — ADR-144 Product progress admission ownership

**Decision:** The application-scoped `VideoGenerationProductService` owns admission into the bounded managed-Product progress ledger. Family orchestration may request a reservation through this service but must not implement an independent reservation policy.

**Context:** Wan and CogVideoX share a process-local progress mapping and identical duplicate/capacity/retention invariants. Keeping the policy in family orchestration duplicated application lifecycle responsibility and made it harder to enforce one admission lock and one stable domain failure contract.

**Rationale:** Centralizing the mutation behind the application service gives both Drivers one serialized reservation boundary, keeps the request context transport-neutral, and prevents API/Driver implementations from diverging on capacity and terminal-state semantics. The service raises a typed transport-neutral reservation error; orchestration maps it to the existing Product error contract. FastAPI status translation remains in the API adapter.

**Consequences:** The service now owns progress admission and its synchronization. Progress updates, disconnect-aware waiting, execution cancellation, Wan transcoding and transient Chat asset publication remain as currently composed; this decision does not claim that all Product lifecycle orchestration has moved into Driver classes. Native ComfyUI remains on its independent lifecycle. Local validation is pending.

## ADR-147 — User-owned ComfyUI environment, models and workflows (2026-12-13)

**Status:** APPROVED. This decision supersedes the application-owned model/workflow/node catalog admission assumptions in ADR-146 and the corresponding ComfyUI catalog gates previously added under ADR-144. It does not remove independent MYAGENT security, request-size, process-lifecycle, output-integrity or data-boundary controls.

**Decision**

ComfyUI is the general execution engine for image-generation and video-generation workflows. MYAGENT MUST NOT restrict the user to application-published model families, model catalogs, workflow templates, or Custom Node catalogs. The user owns the choice, installation, configuration, provenance assessment and compatibility of the ComfyUI Runtime, model weights, model catalogs, workflows, core/custom nodes and their dependencies.

MYAGENT MUST integrate with the user's selected ComfyUI environment through its supported local API and preserve the user's selected workflow semantics. The product path must not require one bespoke MYAGENT Driver or one MYAGENT-owned workflow template per model family. Task-specific image/video output handling may remain typed and bounded, but it must not become a model-family allowlist.

The explicit Trusted Local mode may execute the Custom Nodes installed in the selected ComfyUI environment only after an explicit user opt-in. The UI and API must clearly disclose that Custom Nodes are arbitrary third-party code running with the user's local account privileges. Trusted Local provides no OS sandbox, network-egress denial, or filesystem confinement. MYAGENT must not describe it as isolated or secure against malicious nodes.

MYAGENT remains responsible for its own API contracts, local endpoint binding, request and response size limits, cancellation/deadline handling, process ownership where it launches ComfyUI, output validation, and preventing MYAGENT Workspace mutation outside the existing Local Agent boundary. These controls do not certify the safety or correctness of user-selected ComfyUI content.

**Context**

The previous implementation required a release-registered ComfyUIWorkflowTemplateCatalog and ComfyUINodeAdmissionCatalog, required an eligible video/text_to_video template at Driver composition time, and launched Trusted Local ComfyUI with --disable-all-custom-nodes. Those gates made app-owned catalogs a prerequisite and prevented a user from using the models, workflows and nodes already configured in their own ComfyUI environment. That behavior conflicts with the product requirement.

**Rationale**

ComfyUI already owns the graph, model-loader, node-discovery and workflow-execution semantics. Duplicating those catalogs in MYAGENT creates a second source of truth, limits the supported model space, and forces app releases for user ecosystem changes. A user-owned integration keeps model-family extensibility in ComfyUI while MYAGENT remains a bounded client and lifecycle coordinator.

**Consequences**

- The application-owned template catalog is no longer a normative prerequisite for user-owned ComfyUI execution.
- The application-owned node-admission catalog and UMRP package acquisition may remain as optional MYAGENT-managed conveniences, but they must not block workflows that use packages already installed and selected by the user in Trusted Local mode.
- User-supplied ComfyUI workflow graphs are the intended execution input for the user-owned path. The API must bound/validate the transport envelope and preserve local-only routing; it must not silently rewrite the user's graph into an app-owned template.
- Image and video tasks are both first-class. Existing T2V-only Provider/API/Chat integration is an incomplete slice, not the definition of ComfyUI support.
- The app must report ComfyUI's real node/validation/execution errors rather than rejecting a model merely because it is absent from an MYAGENT catalog.
- Any future sandboxed mode is a separate, optional security posture and must not be conflated with Trusted Local.
- Existing managed catalogs, package verifier and UMRP flow may still serve an explicitly selected MYAGENT-managed installation path; they are not the authority for the user's own ComfyUI environment.

**Implementation status**

The first source increment allows an explicit enable_custom_nodes=True opt-in in the Trusted Local launch plan and exposes that option through local Driver composition. It removes the requirement for MYAGENT package IDs merely to enable user-installed Custom Nodes and records the exact opt-in in process attestation. Developer-local validation PASSED: 6 launch-plan tests, 8 local-host tests, 15 process-supervisor tests and 201 ComfyUI wildcard tests; targeted Ruff, compileall and root diff-check passed. The focused suites overlap with the wildcard suite; exact local HEAD SHA was not supplied.

A catalog-neutral native workflow Product service and authenticated `POST /api/v1/comfyui-workflows/execute` API now accept user-selected image/video graphs, bind outputs to declared graph nodes, and register bounded transient Chat assets. The execution transport has also been generalized to accept a verified process-binding callback rather than requiring MYAGENT process ownership in every mode.

The current source increment adds an explicit user-process binding: the user selects a PID and port; Backend verifies same-OS-user ownership, the PID start identity, an exact `127.0.0.1` listening socket and a bounded ComfyUI `/system_stats` response. The PID/start identity and socket are rechecked before transport operations. Startup composes the Product service only when `MYAGENT_COMFYUI_USER_PROCESS_ID`, `MYAGENT_COMFYUI_USER_PORT` and the explicit `MYAGENT_COMFYUI_USER_TRUSTED_LOCAL_ACKNOWLEDGED=1` acknowledgement are present. The attachment never launches or terminates the selected process and makes no sandbox, network-egress or filesystem-confinement claim. The authenticated `GET /api/v1/comfyui-workflows/status` route reports Product availability and the Trusted Local Custom Node disclosure for Desktop.

**Validation status for this process-binding/automatic-composition increment: PENDING developer-local unittest, Ruff, compileall and diff-check.** The Desktop ComfyUI Workflows screen now includes PID/port selection, explicit Trusted Local acknowledgement, status disclosure and the attach action. The newly added detach lifecycle has its own focused Backend/Flutter regressions and is also awaiting developer-local validation. Neither source increment establishes real model-backed image/video inference. The previously validated Product API slice remains bounded to its separately recorded 211-test evidence.


**2026-12-14 Product lifecycle follow-up — source committed; local validation pending:** Desktop now offers explicit detachment for a user-owned Trusted Local process. The Backend closes only its request/execution API client and clears its binding under the same admission lock used by attach and execution. Detach is rejected during active workflow execution and cannot close an injected/non-user-owned Product service. The user's ComfyUI process remains running and user-owned. Desktop also resets the prior Trusted Local acknowledgement, requiring a fresh opt-in before a later attachment. Focused Backend and Flutter validation is pending; see `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md` and `docs/history/VALIDATION_LOG.md`.

## ADR-124 amendment — VG-02.8 managed multi-format video output (2026-12-10)

The output contract is explicit: MP4/H.264 8-bit (default), MP4/H.265 Main10 10-bit, or AVI/MJPEG 8-bit. A common Backend transcoder converts adapter-native bytes before transient asset registration. The selected container/codec pair is validated, and the final file is checked for container, dimensions, frame count, FPS, codec profile and pixel format. Conversion is shell-free, version/digest-pinned, bounded, cancellable and fail-closed. Flutter exposes the matching controls and accepts MP4/AVI assets. See docs/architecture/ADR-124-video-generation-runtime-chat.md and docs/protocols/VIDEO_OUTPUT_INSPECTION_CONTRACT.md.

The macOS arm64 FFmpeg binary is pinned to imageio-ffmpeg 0.8.1 / FFmpeg 9.0 and verified by SHA-256 at runtime. Developer-local Mach-O inspection showed PyInstaller rewrites the collected executable's signature and bytes; the packaging script now restores the independently digest-verified wheel executable after collection and verifies byte identity before app assembly. Its upstream binary source does not publish an upstream checksum/signature, and the exact GPL/LGPL build configuration/source offer still needs review. Local packaging validation and release/legal acceptance remain pending.

---

## ADR-145 amendment — Scheduler-integrated stage planning (2026-12-09)

**Decision:** After queue admission and a second fresh host-memory sample immediately before planning, VideoGenerationScheduler MUST create the canonical stage plan for the selected video request and pass it to the adapter-owned operation. The current stable-diffusion.cpp CPU Runtime is explicitly assigned by module: text encoder `te`, diffusion model `diffusion`, VAE `vae`; model parameters use an explicit CPU `--params-backend` assignment. Host video encoding remains CPU-only. The install/startup probe MUST verify `--backend` and `--params-backend` on the exact managed CLI before activation.

**Memory and qualification:** A CPU stage without a calibrated working-set estimate may be planned only under the scheduler's profile host-memory reserve and in-flight monitors. Metal/ANE require explicit runtime/model qualification and a non-null per-stage memory estimate; device enumeration or a host Metal probe is insufficient. Upscale remains unavailable. The adapter rejects conflicting assignments for multiple stages mapped to the same CLI module.

**Consequences:** The plan is translated to module-level assignments in one serial CLI invocation. It does not create independent stage processes, stage-level concurrency, or a Metal/ANE route. Explicit `--params-backend` disables CLI auto-fit, so the adapter intentionally omits `--auto-fit`. Local validation is pending.

---

## ADR-145 — Video Generation Resource-Aware Scheduling (2026-12-09)

**Decision:** The local video-generation API MUST use the application-scoped, bounded VideoGenerationScheduler described in ADR-124. It admits one active stable-diffusion.cpp process, limits queued requests, rejects duplicate active/queued request IDs, checks physical-memory headroom before launch, applies profile-specific queue/generation deadlines, and defers new work when an explicit macOS CPU/Scheduler thermal throttle persists across two bounded samples. Balanced, Performance and Quiet are strict request profiles. Quiet lowers the fixed CLI process priority; Performance does not activate GPU/Metal.

**Context:** The current Wan adapter is CPU-only and serial. Unbounded parallel generation would compete for unified memory and could degrade the interactive Desktop. The existing generic RequestWorker semaphore does not own this separate local video process lifecycle.

**Rationale:** An app-scoped scheduler gives every video API request one admission boundary and one cancellation/cleanup owner. Absolute-plus-relative memory reserves, bounded waiters and thermal deferral prevent avoidable resource oversubscription without inventing a GPU execution route.

**Consequences:** Maximum concurrency remains one. Memory thresholds are generic headroom heuristics; memory is checked before launch and monitored during an active CLI run every five seconds; two consecutive valid samples below the profile reserve cancel the request, while a recovered, malformed or unavailable sample resets the pressure counter. The managed CLI is now required to expose `--threads`; the scheduler computes a soft thread limit from physical cores minus the configured reserve. This is not OS affinity or a hard core reservation. CPU module-level placement is now integrated through the typed stage plan and the exact managed CLI's `--backend`/`--params-backend` surface. Independent stage execution and accelerated placement remain unqualified because a trusted Metal Runtime and measured per-stage working-set estimates are not admitted. Thermal telemetry may remain unknown on unsupported macOS versions. See `docs/architecture/ADR-145-video-generation-resource-aware-scheduling.md`, its stage-planning amendment and the normative Video Generation Runtime and Chat Contract.

**Status:** Partial source implementation committed on main; local Backend/Flutter validation and hardware benchmarks pending. CPU module-level placement is implemented in source; independent stage scheduling, Metal/ANE execution and hardware qualification remain open.

---

## ADR-146 — General ComfyUI Image/Video and Managed Node Integration (2026-12-12)

**Decision:** MYAGENT MUST integrate ComfyUI as an application-owned local workflow execution engine for compatible image and video models. The integration MUST use one exact managed ComfyUI Runtime and existing UMRMP lifecycle authorities; a bounded loopback-only API boundary; read-only capability inventory; typed MYAGENT workflow specifications and canonical compilation; a reviewed versioned workflow catalog; exact node-package admission; and the existing inference/Driver composition and image/video output pipelines. Raw ComfyUI prompt JSON MUST NOT be accepted as executable input.

Custom Nodes are third-party executable code. Admission MUST bind immutable source identity, package file inventory, license/provenance, pinned offline dependency closure, node schemas, declared capabilities and review status. Installation requires explicit consent for the exact candidate fingerprint, isolated package execution and bounded probes. Unknown, mutable, incomplete, revoked or unreviewed packages remain unavailable. No parallel Runtime registry, installer, trust root or consent store is introduced.

**Context:** The existing `ComfyUIManagedInferenceAdapter` is a fixed core-node T2I path and does not provide a local server/API workflow lifecycle. ADR-144 Batch F / UVG-08 correctly left ComfyUI video unavailable with `VIDEO_DRIVER_NOT_REGISTERED` because the exact workflow, node allowlist, model manifest, signed Runtime, execution boundary, output contract and adversarial evidence were absent. The broader product requirement is to support compatible ComfyUI workflows without weakening that fail-closed boundary.

**Rationale:** ComfyUI workflows and Custom Nodes can execute arbitrary third-party code and access model files, network and host resources. A typed compiler, exact package admission, explicit consent, process isolation and immutable provenance provide a controlled path while preserving model-family neutrality and the existing Driver architecture.

**Consequences:**
- ComfyUI image and video tasks are separately qualified; T2V does not imply I2V/V2V or image support.
- Discovery metadata is evidence only and never authorizes execution.
- MYAGENT accepts typed workflow specs or admitted template references, not arbitrary prompt graphs, paths, URLs, scripts or shell commands. Explicitly admitted path-bearing STRING/COMBO inputs still require resolver-issued references; COMBO filenames must exactly match the admitted option set.
- Node schema, package, model/artifact, Runtime, host, workflow and output fingerprints are bound at preflight and revalidated at dispatch.
- The existing fixed T2I adapter, Wan route and CogVideoX route remain compatibility baselines until their migration gates pass.
- ComfyUI video remains unavailable and no ComfyUI Driver may be registered until exact descriptor, Runtime, host, artifact, workflow and output contracts plus adversarial tests pass.

**Status:** Architecture baseline approved. Bounded API discovery, typed compiler, managed artifact resolver, socket-schema pinning, immutable node/workflow catalogs, measured package inventory verifier and exact Runtime-to-node-set identity binding are source-implemented. The package verifier passed developer-local focused validation (80 tests, Ruff, compileall and diff-check). The Runtime/node-set binding source and 11 tests are committed but developer-local validation is pending. UMRP consent/operation integration for the composite binding, macOS helper/XPC isolation, package acquisition/installation, process/API lifecycle, Driver integration and model-backed acceptance remain open. Normative contract: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md`.

---

## ADR-143 — Wan TI2V module placement and diagnostic evidence (2026-12-08; VG-02.5 AMENDED)

**Decision:** The adapter MUST use the scheduler's qualified stage plan to assign the stable-diffusion.cpp `te`, `diffusion` and `vae` modules through `--backend`, and MUST express model-parameter residency separately through `--params-backend`. The currently admitted Runtime is CPU-targeted, so every module is explicitly assigned to CPU. The adapter MUST NOT infer an accelerated route from `--list-devices` or host capability alone. It continues bounded device enumeration and verbose runtime diagnostics, drains both output streams, records elapsed time and relevant backend/device/VAE/diffusion/memory diagnostics, and supplies the task-appropriate negative prompt.

**Context:** A developer-reported Wan 2.2 TI2V-5B generation took about 45 minutes for approximately 2 seconds and produced a uniform gray video. Device diagnostics and the distinction between runtime compute backend and parameter residency remain important. However, the admitted package is CPU-targeted and the previous broad auto-fit requirement could not be reconciled with explicit module-stage planning and the CLI's rule that `--params-backend` disables auto-fit.

**Rationale:** Stable-diffusion.cpp exposes separate module compute and parameter-residency assignments. Explicit CPU assignments make the currently admitted execution route deterministic and observable. Future accelerator placement must come from the typed planner, with exact Runtime/model qualification and measured memory estimates; a CLI device listing is diagnostic only.

**Consequences:** The current execution remains one CPU-only CLI process. Explicit parameter placement intentionally disables auto-fit; `--auto-fit` is therefore not passed. A future Metal-capable Runtime may receive per-module assignments only after the stage planner qualifies the backend and memory estimate. This amendment supersedes ADR-143's previous blanket requirement to rely on CLI auto-fit for the current CPU-targeted Runtime. Local model-backed output and hardware acceptance remain pending.

**References:** pinned stable-diffusion.cpp backend selection documentation for `master-1202-825c96f`: https://github.com/leejet/stable-diffusion.cpp/blob/master-1202-825c96f/docs/guides/backend.md ; Wan TI2V-5B recipe: https://github.com/leejet/stable-diffusion.cpp/blob/master/docs/models/wan.md
---

## ADR-142 — Local installed-application catalog for Computer Use (2026-12-08)

**Decision:** Desktop startup MUST schedule a local-only refresh of the installed macOS application catalog. The Backend scans standard application roots (/Applications, ~/Applications, /System/Applications, /System/Library/CoreServices and its Applications subdirectory, /Library/Applications, and the standard Homebrew Applications/Caskroom roots) with strict time, depth, directory, metadata-size and 500-app limits. It reads only each bundle's Contents/Info.plist identity/display-name fields. The resulting exact name, bundle-name and bundle-ID index is process-memory-only and is used by the existing Semantic Layer and macOS launch adapter. Ambiguous display names MUST fail closed; no fuzzy matching or arbitrary path execution is introduced.

**Context:** Computer Use previously depended on a small static application-name map. The manual Running Applications Diagnostic enumerates active processes and Accessibility/window metadata; it is not an installed-app catalog and must not be repurposed for silent startup discovery.

**Rationale:** Discovering app bundle metadata is sufficient to map exact installed names to bundle IDs without requesting Accessibility permission, reading window titles, inspecting documents, launching apps, or sending inventory to Providers. Refreshing from Desktop startup also covers relaunches when a Backend process is already healthy.

**Consequences:** After Backend readiness, Desktop schedules an authenticated, empty-body, loopback-only refresh without blocking UI startup. The Backend coalesces concurrent refresh requests and scans in a worker thread. Catalog names resolve to exact bundle IDs; the existing ActionProtocol, intent binding, approval, ActionExecutor, trusted macOS adapter and outcome-verification boundaries remain unchanged. No catalog is persisted to disk. A bounded scan may omit applications outside the standard roots or beyond its limits; unknown names retain existing behavior, while ambiguous discovered names are rejected. The Settings tile for Running Applications Diagnostic is removed; its separate legacy diagnostic endpoint is not used by the startup catalog.

**Status:** Source and regression tests committed to main; developer-local Backend/Flutter validation and live macOS startup/launch verification remain pending.

---

## ADR-141 — Source-specific install-time Runtime activation and no manual Desktop activation panel (2026-12-08)

**Decision:** A managed Runtime installation may transition directly to Active only when that install strategy owns a reviewed, source-specific health and capability probe. For the official macOS arm64 `stable-diffusion.cpp` release, the installer MUST verify downloaded bytes/provenance, safely extract the archive, execute the exact staged `sd-cli --help` through the bounded shell-free `RuntimeProbeRunner`, and require the Wan video CLI option surface used by the registered adapter before publishing the Runtime. Registry publication and activation MUST use the Registry's atomic transaction; a failed probe MUST NOT publish an installed record or change the prior active Runtime. The Desktop MUST NOT expose a separate Managed Runtime Activation panel or manual Activate/Roll back controls. Engine cards derive Active state from the exact Registry record.

**Context:** The previous design separated installation from activation and exposed a manual panel, but the default Backend activation controller did not admit direct-upstream stable-diffusion.cpp records. This left a successfully installed engine unusable by Chat video generation and exposed an activation control that could not be enabled.

**Rationale:** Installation and activation are one user operation when the installer can validate the exact executable and capability contract safely. Runtime-specific probes remain explicit; generic command execution or a bare `active=true` flag is not an acceptable substitute.

**Consequences:** stable-diffusion.cpp uses a 10-second, bounded-output, shell-free `--help` probe with an explicit minimal environment, then calls `ManagedRuntimeRegistry.register_and_activate` to publish and activate the exact record in one atomic Registry write. Existing records are re-probed before activation. On Backend startup, after installer-owned crash-artifact recovery, one exact registered official macOS arm64 release is revalidated and re-probed locally; if it passes, the existing Registry record is activated without downloading or reinstalling. Startup never scans for arbitrary executables, resolves network releases, provisions storage, or guesses among multiple installed versions. An invalid/missing executable or failed probe leaves the record inactive (deactivating it if it had been active). GitHub publisher digest absence remains an unverified publisher identity; local SHA-256 is byte-integrity evidence only. This probe does not load Wan weights or prove end-to-end video generation. The generic signed-manifest activation controller and API remain available for other runtime lifecycles; other installer strategies are not implicitly converted by this ADR and must provide their own validated install-time activation policy before their manual activation UI can be retired.

**Status:** Install-time and startup-reconciliation source/regression changes committed to `main`; local Backend validation and macOS Wan generation remain pending.

---

## ADR-140 — Deterministic external model dependency resolution (2026-12-08)

**Decision:** Resolve dependencies in this order: (1) a versioned manifest read from the exact downloaded model revision; (2) curated rules keyed by exact repository identity; (3) conservative architecture-family rules. Only artifacts with a validated repository ID, immutable Hub commit, exact repository path, positive size, and publisher SHA-256 may be offered. Unknown architectures MUST NOT trigger guessed downloads.

**Context:** Complete Download covers one repository, while some model families require companion artifacts from other repositories.

**Rationale:** Manifests support publisher-defined dependencies; curated rules support known packages; architecture rules provide a limited fallback without assuming every model of an architecture is identical.

**Consequences:** Resolution is metadata-only. Acquisition requires explicit user consent, uses bounded cancellable tasks, and verifies SHA-256. Unknown or unresolvable dependencies fail closed.

**Status:** Accepted.

## ADR-139 — Direct PyPI Diffusers installation executes in the local Backend (2026-12-07)

**Decision:** The primary macOS Direct Upstream PyPI Diffusers installation path MUST execute venv creation, pip installation and post-install checks using the local Backend's CPython interpreter. It MUST NOT depend on the signed XPC Worker, Runner relay, App Group transfer or Worker sandbox/network-denial capability. The separate offline-bundle strategy remains distinct.

**Context:** Repeated live Direct PyPI installs failed at XPC Worker process execution. The repository already contains a managed local wheelhouse installer that runs with sys.executable and preserves the existing consent, managed staging and Registry publication lifecycle.

**Rationale:** Remove the unnecessary XPC process chain from this Direct PyPI package workflow and use the Backend process already supervising the install operation. The accepted trade-off is that package-controlled installation code no longer receives the XPC Worker's sandbox inheritance or network-denial boundary.

**Consequences:** Backend downloads and SHA-256/size-verifies the exact reviewed wheelhouse, installs those local wheel paths with pip --no-index --no-deps --only-binary=:all:, runs pip check and exact-version/import/MPS checks, then publishes an inactive Runtime using the existing atomic transaction. One-time consent, candidate re-resolution, cancellation, process timeouts, private staging and Registry consistency remain. PyPI metadata hashes do not authenticate publishers. This decision applies to the primary Direct PyPI path, not the separate offline ZIP-bundle flow.

**Status:** Source and regression changes committed. Backend/Flutter local validation and live macOS installation are pending; no installation success is claimed.

---

## ADR-138 — Model-agnostic GGUF Tool Intent text completion (2026-12-06)

### Decision

Local GGUF Computer Use MUST use ordinary text/chat completion on the user's selected, unmodified inference engine. MyAgent MUST NOT require llama.cpp JSON Schema, grammar, constrained decoding, or any engine-specific structured-output feature to generate a Tool Intent.

The Backend GGUF Text Completion Adapter MUST:

1. Validate the trusted, versioned Tool Intent contract before dispatch.
2. Project the exact negotiated Tool names, schema versions and closed argument schemas into a bounded textual prompt alongside the user's task.
3. Send a normal OpenAI-compatible chat-completion request to the verified llama-server, without a `response_format`, grammar, JSON-schema or other constrained-generation field.
4. Return the raw assistant content as untrusted output. It MUST NOT parse the model response into an executable Tool or execute any Tool.
5. Reject transport failures, oversized responses, malformed completion envelopes and cancellation/timeout failures using the existing bounded error and process-cleanup behavior.

The existing MyAgent response decoder and `ProviderToolResponseIngress` remain the independent validation boundary. They MUST reject malformed JSON, duplicate keys, extra envelope fields, unknown or unnegotiated Tools, schema-version mismatch, invalid arguments, oversized/deep values, stale Request/Session correlation and provenance mismatch. Only a validated proposal may proceed through the existing Request-bound admission, `TrustedProviderToolConsumer`, Operation approval and Action execution path.

Native engine-side structured output MAY be used by other reviewed Provider routes as an optional optimization. It is not a prerequisite for GGUF compatibility and MUST NOT be silently assumed to be active.

### Context

The selected Gemma 3 4B IT Q4_0 model reached readiness on the existing llama-server over private UDS, but its strict JSON-schema request failed before token generation because the generated grammar's assistant-prefix expectation did not match the Gemma chat-template generation prefix. The negative control was not reached. The tested server is the existing developer-selected executable; it is not evidence of the signed app-bundle runtime.

The prior ADR-138 decision treated engine-side strict-schema enforcement as a GGUF runtime acceptance prerequisite. That coupled MyAgent's safety contract to one inference engine's optional generation feature and prevented use of otherwise ordinary GGUF text-completion runtimes.

### Rationale

The security property required by Computer Use is that no untrusted model proposal can reach Tool admission or execution unless it passes MyAgent's exact local contract and Request-bound provenance checks. That property can and MUST be enforced after generation at the MyAgent boundary. Engine-side constrained generation can improve formatting reliability, but it is not an authorization or trust boundary.

This changes the location of strictness, not the strictness of acceptance: malformed or schema-invalid output remains rejected, with no Tool execution, automatic unconstrained retry, hidden repair, or fallback.

### GGUF text-output envelope normalization amendment (2026-12-06)

A GGUF model may wrap its JSON text in one standalone Markdown fence despite the prompt contract. The GGUF text-completion boundary MAY remove exactly one complete ```json fence with no surrounding prose before handing the content to the unchanged strict Provider decoder. This normalization MUST NOT parse or repair JSON, strip arbitrary text, accept alternate labels, or weaken duplicate-key, schema, Tool allowlist, provenance or admission checks. Any other formatting remains invalid and fails closed.

### Consequences

- The llama.cpp source pin, build lock, bundled manifest, verifier, upstream fork and engine source remain unchanged by this decision.
- GGUF requests use ordinary chat completion; the Tool Intent schema is prompt content only and is not sent as an engine-side `response_format`.
- The selected model's instruction-following and JSON reliability become model-specific compatibility characteristics. A model that fails to emit valid Tool Intent remains incompatible for Computer Use; MyAgent fails closed.
- The existing response adapter, trusted Tool Schema Registry, Request/Session provenance, durable admission, consumer, Operation approval and Action execution boundaries remain mandatory and unchanged.
- The live Gemma test MUST verify real text completion on the existing llama-server, then exercise the same local decoder/registry validation contract. A prompt-conflict control measures model instruction-following only; it MUST NOT be described as proof of engine-side schema enforcement.
- Private UDS, per-process API key, bounded response streaming, timeout/cancellation and child-process reaping remain required.
- Successful text generation alone does not establish signed app-bundle acceptance, API-key/UDS end-to-end admission, or safe Tool execution.

### Status

**ACCEPTED — ARCHITECTURE REVISED; BACKEND SOURCE IMPLEMENTED; LOCAL AND LIVE GEMMA VALIDATION PENDING.** The previous engine-constrained acceptance gate is superseded. CU-GGUF.2 remains OPEN until developer-local regression tests, Ruff, compileall, live Gemma completion and integrated Request-bound admission evidence are recorded. Signed app-bundle acceptance remains a separate release gate.

---

## ADR-135 — Runner-owned launch boundary for the inherited Offline Runtime helper (2026-12-05)

### Decision

The source-checkout Backend MUST NOT launch `Contents/MacOS/OfflineRuntimeClient` directly. The helper carries the App Sandbox inheritance entitlement and therefore MUST be spawned by the sandboxed macOS Runner process. Backend-to-Runner requests use the signed app's fixed CLI entrypoints: `--offline-runtime-capabilities` for the read-only probe and `--offline-runtime-helper` for the bounded stage/Worker/output helper relay.

The relay accepts only the fixed transfer, discard, execute-command and collect-output operations; validates the exact 32-character stage identifier and bounded request envelope; resolves the helper executable, Team ID and App Group container from the app bundle; and forwards bounded input/output. It MUST NOT accept arbitrary executable paths, shell commands, environment overrides or arbitrary helper arguments. Backend continues to enforce wheel inventory/digest checks, protocol response validation, cancellation, timeout, output-manifest verification and Installer-owned publication.

### Context

A direct Backend subprocess launch of the inheriting helper fails before helper initialization when the Backend is not itself running inside the Runner's App Sandbox. The operating system reports that the process is not in an inherited sandbox. The existing Runner-hosted capability probe succeeds because the Runner is the sandbox root and owns the XPC client. The Debug source-checkout Backend is a separate process and cannot inherit the Runner's sandbox retroactively.

### Rationale

Launching the helper from the Runner restores the OS-defined sandbox inheritance relationship while preserving the existing signed XPC Service and Worker as the execution boundary. A fixed CLI relay is request/response and does not require an always-on local socket, listener, unauthenticated port or persistent IPC daemon.

### Consequences

- Capability checks and helper operations are initiated through the Runner executable.
- Backend never directly starts the inheriting helper.
- Runner resolves helper and App Group paths from its own signed bundle/container metadata, not from caller-supplied paths.
- The relay is a transport correction, not evidence that package execution, network denial, filesystem confinement, installation, activation or Release/Profile execution has passed.
- The existing fail-closed installation gates remain authoritative until local Python and macOS build/XCTest/in-app acceptance is complete.

### Status

**SOURCE COMMITTED; LOCAL VALIDATION PENDING.** See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`. No XPC execution or installation acceptance is claimed.

---

## ADR-080 CU-I.0 — Contract freeze and threat model (2026-12-04)

**Status: DESIGN FROZEN; runtime NOT IMPLEMENTED.** CU-I.0 fixes the primary-model and mediator roles, the route order (native Provider Tool Calling → strict schema-constrained structured output → explicitly enabled mediator → fail closed), the immutable primary Session destination, and the sole existing trusted execution path. A mediator may propose one untrusted registered Tool intent only; it cannot execute, approve, authorize, access Workspace or replace the primary identity.

Every intent is bound to BOTH the immutable primary Request prompt/task digest and the versioned bounded projection digest, plus Request/Session/revision, primary Provider/Model fingerprint, active interaction, Tool schema version/digest and route. Mediator intents additionally bind the mediator Provider/Model fingerprint, role and configuration revision. The original prompt digest is opaque correlation metadata, not permission to disclose original history to the mediator.

Frozen upper bounds: one mediator invocation and one Tool intent per interaction; 8,192 UTF-8 bytes for the complete mediator input projection; 2,048 output tokens (or stricter enforceable Provider limit); deadline min(15 seconds, remaining Request deadline); zero automatic retries; cancellation propagation and discard of late results. Oversize, stale, malformed, uncertain or unsupported paths fail closed. No free-text parsing or silent fallback.

CU-I.0 changes documentation only: no runtime code, configuration, Session schema, Provider eligibility or Tool/Action authority changes. CU-A through CU-H boundaries and existing single-active-Tool-Call constraint remain unchanged. Full threat table and compatibility/migration requirements: `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`.

---

## ADR-080 CU-I — Model-Agnostic Tool Calling Compatibility and Optional Mediator (2026-12-04)

**Status:** CU-I.0 contract frozen; CU-I.1–CU-I.8 source implementation and focused developer-reported validation are recorded in the CU-I contract. CU-I.8 shared ingress convergence and real Request-bound Admission/TrustedProviderToolConsumer integration regressions are committed on `main`; focused local pytest/Ruff/compileall gates PASS. Live Provider compatibility, integrated remote routing and full ADR-080/CU-H acceptance remain open.

**Decision:** Add CU-I as a bounded ADR-080 batch. Computer Use route precedence is native Provider Tool Calling, then strict schema-constrained structured output, then an explicitly enabled and separately identity-bound mediator model. Every route must normalize to the existing ProviderToolCall/ProviderToolResult contract and use the existing Tool Registry, Request-bound admission, TrustedProviderToolConsumer, Operation approval and Action execution boundaries. Tool Results return to the exact primary Provider/Model through the existing RequestWorker/TaskRunner continuation machinery. The mediator is untrusted, opt-in, least-privilege and has no execution or approval authority. Arbitrary natural-language/markdown parsing and silent fallback are prohibited.

**Reuse requirement:** no parallel Tool Registry, dispatcher, admission ledger, OperationCoordinator, ActionExecutor, TaskRunner or RequestWorker. Existing CU-A through CU-H contracts remain unchanged unless an explicit reviewed amendment is required. Local GGUF and WebView remain unsupported until separate reviewed transport adapters exist.

**Batch contract:** `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md` defines the source inventory, CU-I.0–CU-I.8 tasks, fixed invariants, exclusions and acceptance criteria.

---

## ADR-080 Amendment — Protocol-scoped, model-ID-agnostic Text/Vision eligibility (2026-12-04)

**Status:** Implemented in source; validation pending.

**Decision:** Computer Use eligibility must not depend on a curated list of model names or require users to hand-author an exact model-specific Tool declaration. It is determined by the exact selected Provider's text-generation capability and a closed, reviewed wire-protocol adapter. The model ID remains exact and bound to the Request/Session. Reviewed API adapters are OpenAI Chat Completions, Anthropic Messages, and Gemini GenerateContent; Local Ollama uses Ollama Chat. An explicit adapter override is optional but must match the protocol-derived adapter.

A Vision model is eligible for the Computer Use reasoning role only when it also declares text/chat generation. API screenshot analysis additionally requires the exact Provider to declare vision or image-input and use a supported API Vision protocol. Local Ollama screenshot analysis retains the live model capability probe. The model-name allowlist has been removed; protocol support and Provider capability metadata determine eligibility.

If no exact model-keyed computer_use_tool_capabilities entry exists, discovery uses the Backend-owned Tool Registry as the maximum adapter ceiling. A declaration for the exact model can narrow the available set but cannot expand it; declarations for other model IDs are not reused. The production Task Registry remains application-only and does not include CU-F Workspace Tools.

**Unchanged security boundary:** negotiated Tools remain untrusted input. Tool response decoding, Session correlation, Backend admission, Operation creation, explicit user approval, Action catalogue constraints, and independent verification remain authoritative. No new Action type, Workspace mutation, CLICK/TYPE_TEXT capability, or execution bypass is introduced.

**Known scope boundary:** Local GGUF inference and WebView still have no reviewed Backend Tool transport adapter and are not made eligible by this amendment. The Gemma GGUF projector remains a Vision sidecar only.


## ADR-080 amendment — bounded API Vision response bodies (2026-12-03)

### Decision

The API Vision adapter MUST consume Provider response bodies incrementally and MUST stop reading once the decoded response body would exceed 8 MiB. An oversized response MUST fail with the typed error `api_vision_response_too_large`; it MUST NOT be parsed or returned as a successful inference result.

### Rationale and consequences

The prior adapter used a buffered POST response and had no response-size ceiling. A configured but faulty or hostile endpoint could therefore cause unbounded response-body allocation in the Computer Use Vision path. Streaming with an explicit decoded-byte ceiling bounds application-level response accumulation while preserving the existing HTTPS-only destination, exact protocol/model allowlist, credential shape, request payloads and no-redirect behavior. This is a response-memory bound; it does not claim a hard bound on transport-library/kernel buffering outside the adapter's accumulated body.

### Status

Source: `backend/agent/inference/api_vision.py`. Regression: `backend/tests/test_api_vision_inference.py::test_oversized_provider_response_is_rejected_while_streaming`. Local validation is pending; no PASS is claimed.

---

## ADR-131 — Explicit Context Ownership and WebView Provider Isolation (2026-12-03)

### Decision

MYAGENT MUST treat Conversation, Project and Ephemeral as mutually exclusive request memory-owner scopes. Conversation context is owned only by the exact Conversation ID; project/workspace context is owned only by the exact Project ID; unscoped Provider-panel requests are ephemeral and receive neither durable context. No implicit default-project fallback or cross-scope context merge is permitted.

Provider identity, credentials, browser profile and remote Provider conversation IDs MUST NOT own or select MYAGENT memory. Each independent cloud WebView Provider dispatch MUST use a fresh Provider-side conversation/thread (or an equivalent proven isolated surface), with outbound prompt and response capture bound to the exact Backend Request ID. If fresh-thread establishment or response correlation cannot be proven, dispatch MUST fail closed rather than reuse a possibly contaminated thread. Provider-side retention remains outside MYAGENT deletion guarantees.

The existing FastAPI → Agent Core / TaskRunner / RequestWorker → Provider Router path and ActionProtocol → ActionValidator → ActionExecutor mutation boundary remain unchanged. No existing Conversation or Project records are deleted or migrated by this decision.

### Context

The Conversation Memory Contract already assigns durable Chat transcripts to ConversationStore and project execution history to ProjectContext, and disables ProjectContext persistence for Conversation-owned Requests. The remaining architectural gap is that this Backend ownership model does not itself isolate browser-side remote Provider threads. The Provider Panel direct-send path also requires explicit Ephemeral scope rather than an implicit `default` project namespace.

### Rationale

A clean Backend context projection cannot prevent a browser Provider UI from carrying prior remote turns. Likewise, a Provider request with no owner ID must not accidentally inherit the default Project's history. A single validated owner scope plus request-scoped fresh Provider threads makes isolation deterministic and testable without giving Providers memory authority.

### Consequences

- Backend admission must resolve and validate exactly one owner scope: Conversation, Project or Ephemeral.
- Context projection is selected centrally from that owner scope.
- Desktop WebView adapters need Provider-specific fresh-thread and request-generation correlation.
- Unsupported or unprovable Provider isolation fails closed.
- Regression coverage must span Backend, Flutter bridge and live WebView behavior.
- Provider-side remote history may persist under the Provider service's policy and is not deleted by MYAGENT Conversation deletion.

### Status

**ACCEPTED FOR IMPLEMENTATION; T2 and T3 source plus focused local validation COMPLETE; T4 source implementation COMPLETE / local validation PENDING.** T2 persists the canonical `MemoryOwnerScope` in Request state and admits Conversation/Project/Ephemeral owners. T3 centralizes bounded response-only Conversation transcript projection, exact ProjectContext resolution and transient Conversation/Ephemeral execution metadata; the projected prompt remains transient and is bound to response-only Conversation scope. T4 adds canonical fresh-thread navigation, outbound prompt verification and request/generation-bound response capture for the five supported cloud WebView Providers. T4 Flutter validation, live WebView acceptance, Desktop acceptance and full COC-001 acceptance remain OPEN. Evidence: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`, `docs/history/COC-001_T3_CONTEXT_PROJECTION.md`, `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`. Contract: `docs/protocols/CONTEXT_OWNERSHIP_AND_PROVIDER_ISOLATION_CONTRACT.md`.

## ADR-080 CU-F per-syscall mutation guard implementation correction (2026-12-03)

The initial implementation's admission call omitted the `ProcessManager` instance required by `_assert_request_mutation_allowed_locked`, so admission raised `TypeError` before entering the callback. The call now supplies the manager explicitly. This restores the intended ADR-080 sequence: Request/deadline admission and context installation, callback execution without the global cancellation lock, then atomic cancellation/deadline check plus one syscall under that lock. Filesystem callbacks also bind loop-local descriptors/components and write chunks at creation time; syscall ordering and the UNKNOWN/no-replay contract are unchanged.

Source commits: `8b000fc71ded0705d4b1afbd0f8098e387813442`, `939172fcaec56b3ce589ad122c1ceab8e3f8349b`, `c962d69cce750a22a1104b70948b1259b12a7cfc`, `3e1b09d68af38a49e6f38d80733a838f9316da98`; test cleanup: `3593630145df2a94df8af78733fce4d72964a7a2`.

**Validation status:** the developer's pre-fix run failed (73 tests: 3 failures, 2 errors; Ruff: 7 findings; compileall passed). Post-fix local unittest, Ruff and compileall are pending. No PASS is claimed. Production `execute_workspace_action` remains disabled, and an admitted in-flight OS syscall is not forcibly interrupted.

## ADR-080 amendment — bounded Workspace publication and atomic no-replace rename (2026-12-02)

### Decision

The five approved Workspace mutation Actions MUST reject UTF-8 file content larger than 1 MiB before creating parent directories or temporary files. File publication MUST issue payload writes in chunks no larger than 65,536 bytes and MUST check the active Request mutation deadline immediately before each os.write, before file fsync, before atomic publication, and before parent-directory fsync.

move_file MUST use an operating-system atomic no-replace rename primitive: Linux renameat2(..., RENAME_NOREPLACE) or macOS renameatx_np(..., RENAME_EXCL). The implementation MUST NOT fall back to a destination stat followed by ordinary rename, because that check/rename sequence is racy and may overwrite a destination created concurrently. If the native primitive is unavailable, the platform is unsupported, or the filesystem rejects the exclusive flag, the operation MUST fail closed without attempting a weaker rename.

### Context and consequences

The former Linux fallback and default macOS path performed a check-then-rename sequence that could race with another writer. The replacement explicitly uses native atomic no-replace semantics and rejects unsupported environments. Workspace publication now bounds each content write syscall and the total UTF-8 payload to 1 MiB, reducing per-call work and bounding the number of write iterations. The file remains staged under a unique temporary name and is published with the existing atomic hard-link no-replace operation.

This does NOT provide a hard wall-clock bound for an individual write, fsync, link, rename or metadata syscall already entered. A deadline checkpoint prevents a subsequent syscall from starting after the deadline; it cannot forcibly interrupt an in-flight kernel operation. If an effect may have occurred, the existing Operation UNKNOWN/no-replay contract remains authoritative. File replacement remains unsupported; the 1 MiB limit is an upper bound, not a promise of atomic overwrite.

### Status

Source: backend/agent/filesystem.py, commit e5d2b7e38b95e6cf171009281997a0c06b07b069, dc68c609cd165fd8da1b317fbbb9f7e76caa03ed.
Regression source: backend/tests/test_workspace_publication.py, commits 9dc22b49e80882aca0b69058600ad84aedc6f7a5 and 2cb2884c2d88e43358f01a4a1af069a7fe672b79, 9da8081a077b6e1317e572bf1bc2f5dd018b047b, d4d326f655ae1ca1ab1bfb6cbe773f478f7a8dd9, c71df4fd68fe39c65e245730d93209e2d8f49bc1, 802f938b68efe7b17321a2bf9642ad0503e957aa.
Local unittest, Ruff and macOS/Linux runtime validation are NOT RUN. Production execute_workspace_action remains disabled.

---

## ADR-080 amendment — partial Workspace Action batches remain UNKNOWN (2026-12-02)

### Decision

A digest-approved Workspace Operation is a sequential, single-consumption Action batch; it is not a filesystem transaction and does not promise rollback. Once Action dispatch has begun, if a later Action fails, the Local Agent MUST preserve any filesystem effects that have already occurred, persist the Operation as `outcome_unknown` when the live execution Lease permits, and require reconciliation. The same Operation approval MUST NOT be replayed, including after process restart. When terminal UNKNOWN persistence itself fails, the durable `executing` Lease remains fenced and startup recovery converts it to UNKNOWN after expiry; it MUST never be dispatched again.

### Context and consequences

Filesystem Actions can contain multiple syscalls and an Operation can contain multiple Actions. Neither an in-flight syscall nor already completed filesystem effects can be reliably rolled back. Reporting a clean failure or retrying the batch could duplicate or compound those effects. The handler therefore treats exceptions after Action dispatch begins conservatively as UNKNOWN; the durable Workspace Operation ledger is authoritative across process restart. This does not imply filesystem atomicity or hard interruption of a syscall.

### Status

Regression committed in `backend/tests/test_computer_use_workspace_tool_handlers.py` (source commit `72f7168ae3cac45f35f86d71ee61e69ecc322ea2`). Developer-local validation on revision `dd89048a5374b7f20d160d6d4f5d8d4aa6de894a` passed: six focused unittest modules, 72 tests / OK, including this regression; four-file targeted Ruff, All checks passed. This is scoped local evidence only. Platform syscall boundedness and Desktop approval-surface validation remain open. Production `execute_workspace_action` remains disabled.

---

## ADR-080 amendment — Request-scoped Workspace mutation deadline checkpoints (2026-12-02)

### Decision

For the five approved filesystem Actions (create_file, write_file, delete_file, move_file, create_directory), CU-F now carries a trusted in-process ActionMutationContext containing the owning Request ID and the earlier of the Session deadline and execution-lease expiry. ActionExecutor dispatches these Actions through ProcessManager.run_with_request_mutation_guard. While that callback owns the ProcessManager cancellation lock, FileSystemManager checks the active mutation deadline immediately before each Workspace mutation syscall boundary (parent-directory creation, temporary-file creation/write, publication link, unlink, mkdir and rename).

### Context and consequences

A cancellation tombstone cannot be acknowledged by ProcessManager while the guarded Action callback is running. If cancellation wins admission, the Action callback is not entered. If the deadline elapses during a multi-step filesystem operation, the next guarded filesystem side effect is rejected; temporary publication artifacts are cleaned up where possible. A syscall already entered before the deadline cannot be forcibly interrupted. If an effect may have occurred or the deadline/cancellation is observed after Action dispatch begins, the Workspace Operation remains conservatively UNKNOWN and is never replayed.

The production execute_workspace_action Provider Tool remains unregistered. This source increment does not establish hard interruption of in-flight syscalls and does not authorize production enablement; platform-specific bounded-syscall evidence and full local regression validation remain required.

### Status

Source and regression source committed; local tests, Ruff and compileall NOT RUN.

## ADR-080 amendment — per-syscall cancellation/deadline admission (2026-12-03)

### Decision

The Request-scoped mutation guard MUST NOT hold the global ProcessManager lock for the entire Action callback. `run_with_request_mutation_guard` performs Request/deadline admission, installs the trusted mutation context, and runs the callback without retaining that lock. Every side-effecting Workspace filesystem syscall and each required durability syscall MUST be invoked through `ProcessManager.run_current_mutation_step`. That primitive re-checks the Request cancellation tombstone and absolute deadline and invokes exactly one syscall while holding the same lock used to latch cancellation.

Cancellation may therefore be latched between filesystem syscalls. It cannot be acknowledged between the admission check and invocation of an individual guarded syscall. The next guarded syscall is rejected after cancellation or deadline expiry. The Action/Operation remains UNKNOWN and non-replayable if execution has begun and an effect may already have occurred.

### Context and consequences

Holding the cancellation lock across the complete Action callback prevented cancellation from being recorded between filesystem steps and unnecessarily blocked unrelated ProcessManager operations for the whole callback. The per-syscall primitive narrows that critical section to one syscall while preserving atomic check-and-admit semantics. All Workspace mutation syscall sites must use the primitive; a separate check followed by a syscall is not equivalent and is prohibited.

An individual syscall already admitted may still block beyond the deadline; cancellation waits for that syscall to return before its tombstone can be latched. This amendment does NOT claim hard interruption or a hard wall-clock bound for write, fsync, link, unlink, mkdir, rmdir, or rename. Private temporary-file cleanup remains best-effort after cancellation/deadline failure so abandoned staging entries can be removed. Production `execute_workspace_action` remains disabled pending platform-specific syscall boundedness evidence and full local regression validation.

### Status

Source commits: ProcessManager `857633256ea95f4877de9d49615dc00fc0218773`; FileSystemManager `7524136d5b5ce9fe17d52fc6ac081d446b3f24fa`, `a67bd2fb20fac14d0480f0765e4fcab4cae55397`.
Regression commits: ProcessManager tests `860a3c5d834585bc16c9d6323154f1357eb442c1`, `f6caa2d0ffd113616590ecc3f72cd0db295cacf9`, `618dbc2c68883a6c6528011518c8006ccf80d6ee`, `8a44b2f430442d0fb9ab67d93dbb0e3042587c47`; Workspace publication tests `9d407778d0c3f61ac67d67519f1ee2e854dccc8b`.
Local unittest, Ruff and compileall validation NOT RUN. Production Workspace mutation remains gated.

---

## ADR-080 amendment — cancellation-serialized mutation admission primitive (2026-12-02)

### Decision

ProcessManager.run_with_request_mutation_guard provides a narrow admission primitive for one bounded synchronous mutation boundary. It validates the normalized Request ID and finite absolute deadline, then checks the cancellation tombstone and deadline while holding the same ProcessManager lock used to latch Request cancellation. The callback executes under that lock for one bounded logical Workspace Action; FileSystemManager MUST call the lock-free active-deadline checkpoint before each mutation syscall. The callback MUST NOT re-enter ProcessManager except through that checkpoint.

### Context and consequences

This amendment introduced the admission primitive; the subsequent ADR-080 amendment wires it through trusted ActionMutationContext, ActionExecutor and FileSystemManager per-syscall deadline checkpoints. It still cannot forcibly interrupt a syscall that has already started. Ambiguous in-flight effects remain UNKNOWN, and production execute_workspace_action remains closed until platform-specific bounded-syscall evidence and full local validation are complete.

### Status

Source and regression source committed; local tests and lint NOT RUN.



## ADR-080 amendment — keep Workspace mutation dispatch closed until hard deadline enforcement (2026-12-02)

### Decision

Production composition MUST NOT register or expose the `execute_workspace_action` Provider Tool until the exact Workspace Operation deadline is enforced across every synchronous filesystem mutation boundary and cancellation cannot authorize a late side effect. The handler's default runtime gate is disabled. Explicit enablement is reserved for isolated regression harnesses and is not a production capability declaration. The fixed-profile `run_workspace_tests` Tool remains a separate ProcessManager execution path and must continue to pass the exact Worker Lease deadline to ProcessManager.

### Context

The approved Action batch currently performs synchronous filesystem calls. Request identity propagation to ProcessManager covers child processes dispatched through that manager, but it does not forcibly interrupt or hard-bound an in-flight filesystem syscall. A Worker Lease and checks immediately before/after ActionExecutor dispatch do not establish hard deadline enforcement inside that synchronous call.

### Rationale

A digest-bound approval and single-consumption claim authorize only the immutable proposed effects; they do not waive the independent cancellation/deadline fence. Keeping the mutation Tool absent is safer than exposing a partially enforced execution path.

### Consequences

The production AgentContainer no longer injects ActionExecutor/ActionValidator into WorkspaceToolHandlers. The handler exposes `execute_workspace_action` only when explicitly enabled by an internal test harness. Proposal creation, separate approval, durable claim/recovery, read-only Workspace Tools and the independent fixed-profile test process path are unchanged. No new Action type or Provider authority is introduced.

### Status

Source and regression committed on `main`; local validation NOT RUN. Workspace mutation dispatch remains unavailable in production until the hard-deadline boundary is implemented and validated.
## ADR-130 — Bundle a dedicated CPython runtime for macOS offline installation (2026-12-02)

### ADR-130 artifact-selection revision (2026-12-02; supersedes the full-archive selection below)

**Selected runtime acquisition artifact:** Python Build Standalone immutable release `20261124`, GIL-enabled CPython 3.14.10 ARM64 `install_only` archive `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz`, asset ID `788331023`, size `27,090,882` bytes, publisher SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`. The developer downloaded the exact asset and reported a local SHA-256 match with the official Release Assets API digest.

The full archive is no longer the selected acquisition artifact. The install-only archive omits `PYTHON.json` and build metadata; pin the immutable release, exact asset name, asset ID, byte size and publisher digest in the packaging source instead. The local archive inventory reported 1,736 entries, 69,952,055 expanded bytes, 9 symlinks, no hardlinks, and no escaping/missing symlink targets in the provided scan. The CPython license and pip license files were present.

Developer-local macOS evidence (user supplied): all reported Mach-O binaries were arm64 with minimum macOS 11.0; the interpreter and core libraries showed no Homebrew or temporary build-path dependencies in `otool -L`; standard-library/native imports, `venv`, pip and relocation to a different directory succeeded. This establishes a viable runtime candidate, not final XPC/App Sandbox compatibility or code-signing acceptance.

Packaging MUST independently recompute the pinned archive digest before extraction, safely validate/extract the runtime tree, retain CPython/pip and bundled dependency license notices, and record the pinned upstream release metadata as provenance because `PYTHON.json` is absent. License/SBOM completeness, native dependency closure, packaging, nested signing and XPC integration remain pending.

**Decision:** The XPC isolation implementation MUST NOT use the PyInstaller backend executable as a Python interpreter and MUST NOT depend on the developer's Homebrew/system Python. Package a dedicated, relocatable CPython 3.14 arm64 runtime inside the signed MyAgent app bundle and use that runtime as the only interpreter for offline venv creation, pip installation, pip checks and import/MPS probes. The selected candidate is the upstream Python Build Standalone (PBS) GIL-enabled `aarch64-apple-darwin` `install_only` distribution. Pin the immutable release tag, exact asset filename/ID/size and publisher-declared SHA-256; packaging MUST independently recompute the digest from downloaded bytes and reject any mismatch before extraction. Because this archive omits `PYTHON.json`, preserve immutable release/asset provenance and the applicable runtime/pip/dependency license notices. Validate the extracted interpreter, standard-library and pip/venv layout, relocation and native dependency closure; code-sign nested executable code as part of final app signing.

**Pinned candidate artifact (selected):**
- Publisher: `astral-sh/python-build-standalone`.
- Immutable release tag: `20261124` (release target commit `48d61fcd7d85d7013b95576f62f779008c316a63`, GitHub-verified signature).
- Selected source archive: `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz` (GIL-enabled; macOS ARM64).
- Asset ID: `788331023`; size: `27,090,882` bytes.
- Publisher-declared SHA-256: `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`.
- Canonical release: `https://github.com/astral-sh/python-build-standalone/releases/tag/20261124`.
- The full `pgo+lto-full.tar.zst` archive (asset ID `788331076`) is NOT selected; the packaging source and latest developer-provided runtime validation target the install-only asset.

The install-only archive omits `PYTHON.json` and build metadata. Therefore the package provenance record MUST bind the immutable release, exact asset name/ID/size and pinned publisher digest. The packager MUST verify the full downloaded archive digest before extraction, reject unsafe paths/types/links, extract the runtime tree without following archive-controlled links, and preserve CPython, pip and bundled dependency notices. The final app must not contain build artifacts. Developer-supplied local evidence reports 1,736 entries, 69,952,055 expanded bytes, 9 symlinks, no hardlinks or escaping/missing symlink targets, arm64 Mach-O with minimum macOS 11.0, successful core imports, venv/pip and relocation. This is a basic candidate check only; assistant/local repository validation, complete license/SBOM review, native dependency closure, packaging, nested signing and XPC integration remain pending.

**Context:** `backend/scripts/package_macos_backend.sh` uses PyInstaller `--onedir` and places the frozen bootloader at `Contents/Resources/backend/myagent-backend`. PyInstaller explicitly documents that, in a frozen app, `sys.executable` is the bootloader, not a Python interpreter. The current installer uses `sys.executable -m venv` and later invokes the staged venv's `python -m pip`; that is valid in a source-checkout CPython process but is not a valid assumption for the packaged PyInstaller backend. A separate XPC service also cannot safely depend on a developer's `/opt/homebrew` Python path. Python Build Standalone documents self-contained, relocatable distributions and publishes macOS Apple Silicon artifacts.

**Rationale:** A bundled runtime provides a stable executable path readable by the XPC service without granting access to Homebrew or arbitrary host directories. A pinned digest prevents mutable-release or mirror substitution. Keeping the runtime inside the app bundle makes its code-signing identity and version part of the shipped artifact.

**Consequences:**
- Add a dedicated build step to acquire and verify the exact CPython runtime archive; do not download an unpinned `latest` asset.
- Keep the runtime separate from PyInstaller's private `_internal` payload. Do not treat PyInstaller's frozen bootloader as CPython.
- The XPC service may read the signed bundled interpreter/runtime and its system dependencies, but package-controlled writes remain confined to the dedicated App Group staging area.
- The XPC Worker accepts only the exact bundled interpreter identity and a strict command/argument schema. It does not accept caller-selected executables, shell strings, arbitrary environment keys or arbitrary roots.
- The runtime's pip/bootstrap version and standard-library layout must be validated on the minimum supported macOS version and current macOS 27.
- The native XPC service, worker, app-group staging bridge, Backend adapter and packaging integration remain blocked until the runtime artifact and SHA-256 are pinned and local macOS signing/build validation is available.

**External evidence:** PyInstaller runtime documentation states that `sys.executable` in a frozen app is the executable bootloader, not Python. Python Build Standalone documents self-contained portable CPython distributions, including macOS ARM64 and install-only archives.

**Status:** Accepted prerequisite to ADR-129 implementation; upstream artifact identity and publisher-declared SHA-256 are pinned, and the packaging script source is committed. Local packaging/build validation, license/SBOM and dependency-closure review, nested signing and XPC integration remain pending.
## ADR-129 — Isolated macOS worker for offline package execution (2026-12-02)

**Decision:** Do not weaken the existing Seatbelt profile to grant filesystem reads over `/`, and do not add an unsandboxed, container, or best-effort fallback. The supported implementation direction for packaged macOS offline installation is a dedicated XPC isolation service with its own App Sandbox entitlement set and no network-client entitlement. The service receives only a bounded installation request and a private staging identifier, then launches a separately signed worker executable carrying exactly the App Sandbox inheritance entitlements required by Apple. The worker inherits the XPC service's restricted sandbox and executes the fixed CPython/pip worker flow. The service and worker share only a dedicated App Group container reserved for offline-install staging; no user-selected-file or network entitlement is granted to them.

**Context:** The current Backend Seatbelt runner uses a deny-default profile, denies network, and restricts writes to a private stage. On the developer's macOS 27.2.1 host, narrow read rules such as `file-read* (subpath "/usr")` and `file-read* (subpath "/System")` abort, while the diagnostic-only `subpath "/"` and unrestricted `file-read*` probes exit successfully. The latter policies are too broad for production. The main Runner currently declares App Sandbox plus `com.apple.security.network.client`; its sandbox must not be reused as the installer isolation boundary. The offline release bundle contains macOS arm64 wheels, so a Linux container is not a compatible replacement. Apple documents App Sandbox as entitlement-based and recommends XPC for privilege separation; child-process inheritance requires an appropriately signed child target.

**Rationale:** A separate no-network XPC service gives package-controlled execution a distinct code-signing and entitlement boundary instead of relying on the developer's broad Desktop app permissions. A dedicated App Group prevents access to unrelated app data. A signed inherited worker allows the Python installation process to remain inside the XPC service's static sandbox. The existing managed installer, consent, candidate verification, inactive Registry publication and recovery lifecycle remain authoritative; this ADR does not create a second installer or Registry.

**Consequences:**
- Keep `DiffusersOfflineSandboxRunner` fail-closed. No `(subpath "/")` read rule, broad `file-read*`, or unsandboxed fallback may be introduced.
- Add a native XPC service target with App Sandbox enabled and no network entitlements; add a dedicated App Group used only for temporary offline-install staging.
- Add a signed worker target with the exact App Sandbox inheritance entitlements and a fixed command protocol. The worker must not accept arbitrary executable paths, shell commands, arbitrary environment keys, or arbitrary filesystem roots.
- The service must validate request schema, stage ownership/permissions, executable identity, command kind, environment, timeout and cancellation before dispatch. It must enforce network denial through its entitlement boundary and writes only to the dedicated stage.
- Backend integration must be available only when the signed service/worker pair and effective entitlements are verified. Debug/source-checkout mode remains unavailable unless it can invoke the same signed helper; it must not silently use the broad Runner sandbox.
- The managed installer copies only validated output from the isolated stage into its existing private Runtime staging lifecycle. Registry publication remains inactive and atomic.
- Linux containers are not accepted for this macOS wheelhouse. A macOS VM remains a separate future option and cannot be treated as MPS-capable without explicit GPU/Metal evidence.
- The native target, signing, IPC, worker packaging, lifecycle and security tests are not implemented by this ADR and must be completed and locally validated before the isolation gate can open.

**Validation:** Developer-provided macOS diagnostic probes: deny-default + narrow `/usr` and `/System` read rules abort; diagnostic `subpath "/"` and global `file-read*` probes exit 0. The broad probes are not production-safe. No source code or production policy was changed in this decision. Native XPC/App Sandbox validation is NOT RUN.

**Implementation progress (2026-12-02):** A native XPC service target is embedded in Runner with App Sandbox enabled and no network/user-file entitlements. Its read-only capability handshake uses reciprocal code-signing requirements bound to the exact Runner/service bundle identifiers and build Team ID. Runner Debug/Profile/Release and the service carry the macOS team-prefixed App Group entitlement `<Team ID>.dev.miladshz.myagent.offline-runtime`. The service checks the App Group root and fixed nested Worker path without following symlinks, validates the Worker code signature against its exact bundle identifier and build Team ID, and applies a strict static entitlement allowlist. It then launches the Worker with only `--protocol-version`; the Worker reports its runtime App Sandbox, inheritance and network-client entitlement values in a bounded response. The service may report `worker_ready=true` after those checks, but `execution_enabled=false` remains invariant. The bounded request schema is now used for XPC stage creation, chunked wheel transfer and digest verification; it is not yet dispatched to the Worker for package execution. The team-prefixed macOS App Group identifier does not require Developer Portal registration or a provisioning profile; runtime code verifies the identifier against the signed Team ID. App Group stage creation/ownership and no-follow cleanup are implemented with bounded owner markers and active-stage limits. Chunked wheel transfer is bound to declared sizes and SHA-256 digests, and verifyStage checks the exact inventory before execution. Validated Runtime output transfer, fixed CPython/pip execution, Backend bridge, actual network/filesystem confinement tests and local macOS validation remain incomplete.

**Status:** Accepted architecture direction; XPC handshake and App Group entitlement source committed; worker/execution integration and local macOS validation remain pending.

**References:** Apple App Sandbox overview and file-access documentation; Apple guidance on XPC privilege separation and sandbox inheritance; Apple Virtualization documentation. See also the Diffusers offline-install plan and Runtime Package Installation Contract.
## ADR-080 amendment — isolate interrupted Session recovery candidates (2026-12-02)

**Decision:** The startup `ComputerUseSessionStore.recover_interrupted()` sweep isolates ordinary load, validation, classification and persistence failures to one Session candidate. It reports a bounded `rejected` count, logs only Session ID and exception type, and continues with independent Sessions. Process-control BaseExceptions propagate. Directory enumeration/root identity failures remain sweep-level because the candidate set cannot be trusted.

**Context:** The recovery loop previously performed each Session read and transition without a per-candidate ordinary-Exception boundary. A malformed event ledger, missing recovery field or candidate-specific persistence failure could abort the sweep and prevent later independent Sessions from being fenced.

**Rationale:** Startup recovery must make progress on independent durable Sessions without weakening the evidence boundary for a rejected candidate.

**Consequences:** Rejected Sessions remain unchanged unless the event ledger itself proves a durable transition on later read; no uncertain Operation is replayed, no unknown-outcome fence is cleared, and no failed write is assumed committed. Existing revision CAS and event-ledger authority remain intact.

**Status:** Source and regression committed directly on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source: `2596c6d0f18427cf462d42f1bf0135d664791ffb`. Regression: `bc93a025d06fd19d4837a2a03ac6e66cd6663e7b`, import-order follow-up `fc500514e3b4d8cf4ed264eae28dfe88a35badb9`.

---

## ADR-080 amendment — serialize initial Task Session persistence with Request terminalization (2026-12-02)

**Decision:** Initial Task-level Computer Use Session creation is an atomic admission operation relative to Request cancellation and terminal status transitions. TaskRunner MUST invoke the bounded Session-store create callback through RequestStateManager while its admission/cancellation lock is held. Only an exact live Request in the initial `created` state with exact Request identity and Computer Use enabled may enter this callback.

**Context:** Previously, TaskRunner read a Request snapshot and created the Session after the read returned. Request cancellation could interleave after that read; its terminal callback could run while no Session existed, then Session creation could proceed afterward and leave an orphaned active Session.

**Rationale:** Reusing the existing Request admission/cancellation lock establishes a single ordering: either Session persistence completes before cancellation and the terminal callback then reconciles it, or cancellation/terminalization wins and Session creation is rejected. The callback is synchronous, bounded local persistence only, and performs no Worker/Provider/Tool/native dispatch.

**Consequences:** Session-store creation now occurs while the Request admission lock is held. Terminal callbacks remain outside the lock. A Request already terminal or no longer in the exact initial admission state cannot create a Session. No Operation replay, cancellation-latch, unknown-outcome or feedback-claim semantics change.

**Status:** Source and regression committed directly on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commits: RequestStateManager `e6f0bc047a690ef1ac00ca2a0098bb37b4b01c15`; TaskRunner `620143e4fddb39abd19b8dab45c442904c38e807`, `14701fd54da2fb8826fcc8a4e209856cb57c2d5f`. Regression `483d4cf54df371f806ed8fe0e333e91458a308b7`.

---

## ADR-080 amendment — exact Request proof at Task-level Session admission (2026-12-02)

**Decision:** TaskRunner's Task-level Session admission MUST accept only an exact built-in Request dictionary and exact built-in Request ID. The embedded Request ID MUST be an exact built-in string before equality. Conversation/Provider/Model bindings and timestamps MUST be exact built-in strings with their bounded formats; the Provider fingerprint MUST be a lowercase 64-character SHA-256 string. A present Task postcondition manifest MUST use exact built-in container/scalar types and the canonical field shape before digest/schema validation. Invalid proof MUST fail closed before Session-store creation.

**Context:** The Session admission path previously accepted dictionary subclasses and compared the embedded Request identity without first requiring an exact built-in string. It also passed Request-derived binding/timestamp/manifest fields into Session construction without an explicit exact-type fence at this admission boundary.

**Rationale:** A durable Session is the authoritative Task-level identity anchor. Session creation must not execute caller-defined mapping accessors or equality methods, nor derive immutable Session bindings from malformed Request state.

**Consequences:** Malformed Request state, binding, fingerprint, timestamp or manifest cannot create a Session. The existing Session deadline remains bounded by the Request deadline and maximum Session lifetime. No additional Provider, Operation, Action or Workspace authority is granted; feedback claim and Worker at-most-once semantics remain unchanged.

**Status:** Source and regression committed directly on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source: `2bee45fd2e97c1219f8197b2651f7547c9ded002`. Regression: `d0eb3b75b1fb02efeacaa9f8118c020706bc1eb`.

---

## ADR-080 amendment — exact Request state/status proof at terminal cleanup boundaries (2026-12-02)

**Decision:** In-process terminal cleanup retry and startup terminal reconciliation MUST accept only exact built-in Request dictionaries. Embedded Request IDs, snapshot lifecycle status and live lifecycle status MUST be exact built-in strings before equality or terminal-status membership checks. Malformed mappings/status values fail closed per candidate, remain eligible for retry where already pending, and cannot authorize terminal callbacks.

**Context:** The cleanup retry path previously accepted dictionary subclasses, while both cleanup/reconciliation paths could compare a corrupted non-string status value against terminal status strings. This allowed custom mapping accessors or equality methods to run inside a lifecycle/security boundary.

**Rationale:** The Request-side cleanup boundary must treat durable in-memory state as untrusted evidence. Exact container/scalar checks prevent custom Python behavior from participating in identity or lifecycle decisions and preserve independent candidate progress.

**Consequences:** Invalid candidates remain pending or are skipped without callback; independent valid terminal Requests continue. Cross-store callbacks remain outside the Request lock. No Provider continuation, Tool/Action replay, durable cross-process retry, or exactly-once guarantee is introduced.

**Status:** Source and regression committed directly on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source: `0fc95e9fd15daf8d7eaa025e25bc83f5fa069ac5`. Regression: `ba95b107662247b52916aa81c36e52ca0c64f88d`.

---

## ADR-080 amendment — bind Request Operation-scope handoff to canonical terminal feedback (2026-12-02)

**Decision:** For a live Task Request awaiting Computer Use feedback, terminal Operation verification MUST preserve the Request Operation scope until TaskRunner's atomic scope-release/feedback-claim transition. The terminal verifier's handoff guard MUST receive the authoritative terminal Operation snapshot, validate the complete durable Session ledger's matching Operation ID and terminal outcome, rebuild canonical digest-bound feedback from the bound Session and Operation, validate the persisted feedback, and require exact projection equality before reporting a valid handoff. This applies to first-time terminal finalization and replay/recovery paths.

**Context:** The previous handoff guard accepted an OperationVerified/Reconciled event with a matching Operation ID and any built-in feedback dictionary. It did not bind the event outcome to the authoritative Operation status or prove that the feedback dictionary was the canonical digest-bound projection. A stale event or empty/forged feedback object could therefore satisfy the handoff predicate even when the stricter Session reconciler had rejected the proof.

**Rationale:** Cross-store Request-scope retention is part of the at-most-once feedback-dispatch protocol. Only the authoritative terminal Operation and a complete, digest-valid Session feedback projection may authorize the handoff; weak evidence must never create a second release path around TaskRunner's atomic claim.

**Consequences:** Missing Operation snapshots, invalid terminal status/identity, malformed event ledgers, mismatched outcomes, invalid feedback digests or non-canonical feedback projections fail closed. The Request Operation scope remains intact for recovery. No exactly-once Provider guarantee is introduced and no Provider replay is authorized.

**Status:** Source and regression committed directly on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commits: `5f82dfa698838c6fbb158391e71d72441b2adc19`, `4bf3239df5c4494594a1f5c75af3cfd7ef8a0923`, `042d45604921dd27e94905eeab87c4720b112805`.
Regression: `c71603c3b00a75d499342c21d7a6cb6d96274814`, `5b7d4b13ee7b86cc3a38189103b8fe57c1208214`.

---

## ADR-080 amendment — validate terminal Operation evidence before Session replay (2026-12-01)

**Decision:** Cross-store terminal Operation reconciliation MUST validate the complete terminal feedback proof against the bound Session before returning an already-terminal Session, appending replay events, releasing the active Operation fence, or transitioning the Session lifecycle. The validator MUST verify the digest-bound success/failure attestation and the complete verified Action outcome ledger using the canonical Operation feedback contract. A present-but-empty or malformed terminal attestation is not proof.

**Context:** The Session lifecycle reconciler previously accepted any dictionary as a success or failure attestation, and its Action Ledger fallback used permissive mapping checks. This was weaker than the digest and outcome validation already enforced when constructing Provider feedback.

**Rationale:** Reconciliation is a security-sensitive cross-store boundary. A corrupted terminal Operation snapshot must not be sufficient to advance or release the durable Session, even when its top-level status says succeeded or failed.

**Consequences:** The reconciler now builds and validates the canonical terminal feedback projection before any Session lifecycle transition or terminal replay return. Invalid proof raises SessionConflict and leaves the Session unchanged. Validation was intentionally NOT RUN; CU-E remains PARTIAL.

**Status:** Implemented on main; validation NOT RUN.

Source: 1e8347b9fece0e7ff5ed4c2037fcbfc6c9e20cd0. Regression: bb09bd260e9491d6fe39907da44fa08cf53137fc.

---

## ADR-080 amendment — bind Session replay to the terminal Operation outcome (2026-12-01)

**Decision:** Session replay after Operation-scope release MUST validate the complete durable event ledger and require both the exact Operation ID and the same terminal outcome as the authoritative Operation snapshot. OperationVerified and Reconciled events MUST carry exact built-in string Operation IDs and statuses limited to succeeded/failed. A same-ID/different-outcome event is a conflict, not proof.

**Context:** The Session reconciliation replay fence previously established only that an OperationVerified or Reconciled event mentioned the target Operation ID. It did not compare the event's operation_status with the terminal Operation record supplied to reconciliation.

**Rationale:** Cross-store replay must preserve the outcome established by the authoritative terminal Operation. Identity-only evidence could otherwise permit a stale or inconsistent event to authorize Session scope release or terminalization.

**Consequences:** Missing/malformed outcome metadata and same-Operation outcome drift fail closed with SessionConflict; no Session event is appended and no further reconciliation is authorized by that proof. Regression source added. Validation NOT RUN by explicit user instruction.

**Status:** Source and regression committed directly on main; CU-E remains PARTIAL.

---

## ADR-080 amendment — exact terminal Operation proof and fail-closed feedback handoff release (2026-12-01)

**Decision:** Operation terminal verification MUST validate the exact request object and exact built-in string identities at entry. Durable Operation, Request, Session and Action Ledger snapshots MUST be exact built-in containers, and identity/status/outcome fields MUST be type-checked before comparison. The post-claim Operation envelope, Action parameters/postconditions and evidence metadata MUST be validated before digesting or invoking the independent read-only verifier. When a live Task Request retains its Operation scope for feedback dispatch, a malformed or unreadable Session/event-ledger handoff MUST NOT authorize scope release.

**Context:** The terminal-verification path had permissive dataclass/container checks and compared durable Operation/Request/Session/Action fields directly. Its live feedback handoff guard also allowed an invalid Session/event ledger to fall through to the generic Request scope-release callback, even though the retained scope is required for the atomic feedback claim.

**Rationale:** Terminal verification is an authorization boundary: only complete, readable, exact proof can establish an Operation outcome or authorize cross-store scope release. An uncertain handoff must preserve the Request scope for recovery rather than risk duplicate Worker continuation or loss of feedback evidence.

**Consequences:** Malformed Operation proof fails closed before read-only verifier invocation; malformed Action evidence moves the Operation into the existing unknown/recovery path; malformed feedback handoff evidence keeps the Request Operation scope intact. The at-most-once Worker policy and no-Provider-replay guarantee are unchanged. Regression source added. Validation NOT RUN by explicit user instruction.

**Status:** Source and regression committed directly on main; CU-E remains PARTIAL.

Source commits: d8eccc4f2e3b720fa7309383124248beea5998cb, 2f6b5c0cb8d4a48514d90f19bcbe197401612dd4, 8d5bd3c5c25aee1a80d05cd77ef5f7e5ad2a618b, a1667bcdc31a993f847d0dad3eb8f3617eb988a0.
Regression commit: 6ced02e96ed5bb26eef0751677032d756fb15e43.

---
## ADR-080 amendment — exact Request snapshot filter and feedback claim reread proof (2026-12-01)

**Decision:** Startup Request snapshot enumeration MUST reject Request mapping subclasses and MUST type-check a stored lifecycle status as an exact built-in string before comparing it with the requested status. After a rejected feedback-claim transition, TaskRunner MUST validate the re-read Request snapshot and its embedded Request/claim identity fields as exact built-in types before duplicate-claim classification.

**Context:** The startup snapshot filter previously compared an untrusted status value directly, and the post-rejection duplicate-claim check compared re-read Request fields without first validating their types. Both are earlier/later boundaries around the same durable feedback recovery protocol and could invoke custom equality behavior on corrupted state.

**Rationale:** Exact container and scalar fences make these proof boundaries deterministic, prevent custom accessor/equality execution, and preserve fail-closed behavior without weakening the durable claim or at-most-once Worker submission semantics.

**Consequences:** Malformed candidates are skipped or classified as claim mismatch; no Worker task is submitted and no claim is cleared from an invalid proof. Independent startup candidates continue. Regression source is added; validation remains NOT RUN by explicit user instruction.

**Status:** Source and regression committed directly on main; CU-E remains PARTIAL.

Source commits: db1de0331808454ddb5c61b3355bee68aa029554, 2190f1c5239de301f781cd1503651a6fe4b78fc4.
Regression commits: 3feec899bc3f4442278ab057a4d49e3141d3b709, 6909dd0ecdf1e7b3ca58d0412aefb7cb34aecf4a.

---


## ADR-080 amendment — exact built-in event-ledger proof before CU-E feedback selection (2026-12-01)

**Decision:** The central feedback-resume path and startup feedback recovery MUST accept only exact built-in ledger containers: an exact `list` of exact `dict` events, each with an exact built-in string event type and exact built-in dictionary payload. Candidate Operation IDs and event-specific status/decision/digest fields MUST be exact built-in strings before comparison. Matching feedback projections MUST be exact built-in dictionaries, and feedback outcome MUST be `None` or an exact built-in string before comparison.

**Context:** The existing complete-ledger pass rejected non-dictionary entries, but used `isinstance` and accepted custom list/dict subclasses. Event selection also compared payload values before proving their exact built-in types. Startup recovery repeated the same permissive container checks.

**Rationale:** Durable feedback is authorization evidence. A custom container/accessor or equality implementation must not participate in proof selection, and a valid suffix must not mask malformed history.

**Consequences:** Malformed containers reject the whole central ledger before selection. Malformed matching event fields fail closed before claim, terminalization, Worker registration or Provider continuation. Startup recovery counts malformed candidates as rejected and continues independent candidates. Digest validation, atomic scope-release/claim, Session revision compare-and-claim, final Worker admission and uncertain-submission claim preservation remain unchanged.

**Status:** Source and regression committed directly on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commits: `1e1e00564a9bdc44737c1c0f8bfce8cbe6b29efb`, `f56185ec2ad0a1dc78895ac8ca029fa5ca25da47`, `95bc6df3282cb3613f709120abd9a1f9144ce627`, `8fe22f8751c14766c3631044da53cf0eecf97d6d`, `eb055902048279d0557f46944cc7eb0393defdf6`.
Regression commits: `72d1478ae02892c52774b7e56483dfd083ff6d0a`, `01b1ecc3c7d76f4f7e24e62c40aeb9910ecac3a3`, `55a85df453031aa07ccc3869a598cab0b9beacf6`, `1e24758ce6e0cb92dd8607ad4f746288a85309ad`, `b50543c13649166a4aded8549e1860666b6fee6a`.

---
## ADR-080 amendment — exact identity at the feedback-resume entry boundary (2026-12-01)

**Decision:** `TaskRunner.resume_computer_use_feedback` MUST accept only exact built-in `str` Request and Operation identifiers. The initial stored Request snapshot MUST expose exact built-in string Request ID and lifecycle status, and its optional Operation-scope identifier MUST be either `None` or an exact built-in string before any equality comparison.

**Context:** Durable claim and Worker admission boundaries already rejected string subclasses and type-checked stored claims, but the public feedback-resume entry and its first Request snapshot still used `isinstance`/direct equality. This left an earlier recovery boundary inconsistent with the exact-identity invariant.

**Rationale:** Identity validation must begin before Request lookup and remain intact across the complete feedback proof path; later atomic claim fences cannot retroactively make an untrusted entry identifier safe.

**Consequences:** String-subclass API inputs are rejected before Request/Session reads. Malformed stored Request/Operation identity fields fail closed as `request_not_resumable` without custom equality, ledger reads, claim mutation or Worker admission.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `e682f228a37ff629c7e212368669f6be5974c487`.
Regression commit: `550bd78ef5665e0ce05e997d905b3e3592b94124`.



## ADR-080 amendment — exact built-in identity at feedback-claim and Worker admission boundaries (2026-12-01)

**Decision:** The atomic feedback-claim transition and the second Worker dispatch-admission fence MUST require exact built-in strings for Request ID, Operation ID and feedback digest before any equality comparison. Stored Request identity and stored claim fields must be type-checked before comparison; optional Operation-scope identifiers may be `None` or exact built-in strings only. The pre-queued Worker API rejects string subclasses before task lookup or registration.

**Context:** Startup enumeration and terminal cleanup already had exact-string identity fences, but the durable feedback-claim write and Worker admission still relied on direct comparisons after only `isinstance(..., str)` or no explicit type check for stored fields. A corrupted mapping could therefore supply a string subclass or arbitrary object with custom equality behavior at the last durable dispatch boundaries.

**Rationale:** The exact-identity rule must hold continuously from Request snapshots through durable claim commit and Worker task registration. A prior proof does not make a newly read stored field trustworthy.

**Consequences:** Malformed identity/claim values fail closed before Request mutation, admission callback execution or task registration. Valid claims retain the existing atomic Request-store commit, cancellation lock and at-most-once uncertainty semantics. No exactly-once Provider guarantee is introduced.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commits: `6c7e1f7cffc68df47dcf2a8b4549293ebba69c93`, `99a662132bbeea31341d0b96ddf72132887f1706`.
Regression commits: `4558a86a290c839b7099dd45dc316a11cd81a8eb`, `84b47a63962b1026076d250fd2748afb4cd2c455`.


## ADR-080 amendment — exact built-in identity at terminal cleanup boundaries (2026-12-01)

**Decision:** `RequestStateManager.reconcile_terminal_requests` and `retry_terminal_cleanup` MUST type-check the live embedded Request ID as an exact built-in `str` before equality with the Request-store key. The in-process pending cleanup key MUST also be validated as an exact built-in string with the existing bounded Request-ID constraints before dictionary/set operations that depend on it. Invalid live identities are rejected without invoking custom equality; unreadable retry candidates remain pending and independent candidates continue.

**Context:** The startup snapshot identity fence already required exact built-in strings, but the later live-state reconciliation and cleanup-retry reads still compared an arbitrary embedded value directly with the trusted key. A corrupted object or string subclass could execute custom comparison behavior inside a lifecycle recovery boundary.

**Rationale:** Identity fencing must remain consistent across snapshot enumeration, live-state revalidation and cleanup retry. Dictionary shape and a prior valid snapshot do not make the subsequently re-read live identity trustworthy.

**Consequences:** A non-string live identity cannot authorize a terminal cleanup callback. Cleanup retries remain isolated; invalid pending keys are skipped with bounded diagnostics. No Request state is rewritten and no Session callback is invoked for a mismatched candidate.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `de777f92cdfd8794a8c4aa507a2d2292ec84a6d4`.
Regression commit: `427e2c41f253fd03e0f9642d8a177dd3c6cbb583`.
## ADR-080 amendment — fail closed on unreadable durable feedback event entries (2026-12-01)

**Decision:** `TaskRunner.resume_computer_use_feedback` MUST isolate ordinary exceptions raised while reading event or payload fields during durable feedback-event selection. Such a failure MUST return `feedback_event_ledger_unavailable`, log only Request ID and exception type, and stop before feedback validation, Operation-scope release, Request mutation, Worker registration or Provider continuation. Process-control `BaseException` subclasses MUST propagate.

**Context:** The central resume path verified that the complete ledger was a list of dictionary-shaped entries, but dictionary subclasses and malformed payload mappings could still raise during `.get()` calls in the reverse event-selection pass.

**Rationale:** Structural `dict` membership alone does not establish that the durable proof can be read. An unreadable event entry cannot authorize selection of a verified feedback Operation or a continuation claim.

**Consequences:** Unreadable event/payload fields are classified as an unavailable proof ledger. Existing event-type, Operation ID, feedback digest, Request/Session identity and lifecycle checks remain mandatory.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `5d68f0986cff58dac32054bb053419c150b7fe82`.
Regression commit: `1211e0c3b4e3b58a4adba9ae4521a9fda9d7db1a`.

---

## ADR-080 amendment — fail closed on unreadable Request/Session binding and lifecycle snapshots (2026-12-01)

**Decision:** `TaskRunner.resume_computer_use_feedback` MUST evaluate the Request/Session immutable binding, deadlines and Session lifecycle fields inside one ordinary-`Exception` boundary after the exact Session snapshot is loaded. Type/value validation failures retain `request_session_binding_or_deadline_invalid`. Any other ordinary exception raised while reading these proof fields MUST return `feedback_binding_or_lifecycle_unavailable`, log only Request ID and exception type, and stop before event-ledger inspection or any mutation/admission. A readable but mismatched binding/lifecycle retains `feedback_binding_or_lifecycle_mismatch`. Process-control `BaseException` subclasses MUST propagate.

**Context:** The Session lookup and selected validation calls were guarded, but the subsequent Request/Session `.get()` calls used to establish idle lifecycle and exact provider/model/conversation binding were outside an ordinary-exception boundary. A malformed mapping accessor could escape the feedback API.

**Rationale:** Durable feedback may be resumed only after complete positive proof. An unreadable lifecycle field is not equivalent to an idle Session and cannot authorize reading further recovery evidence or claiming continuation work.

**Consequences:** Unreadable proof snapshots fail closed before ledger reads; the existing digest validation, Session revision compare-and-claim, exact claim persistence and final Worker admission fences remain unchanged.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `049b558e021025cf6bc488f0efbfdcdaf96ec6db`.
Regression commit: `b98b5f9ef54705a2771b41a857f7b993520c323f`.

---

## ADR-080 amendment — fail closed on unreadable Request feedback-proof fields (2026-12-01)

**Decision:** `TaskRunner.resume_computer_use_feedback` MUST isolate ordinary exceptions raised while reading the copied Request's identity, lifecycle status or Computer Use enablement fields. Such a failure MUST return `request_state_unavailable`, emit only the requested Request ID and exception type, and stop before any Session lookup, event-ledger read, claim mutation, terminalization, Worker registration or Provider continuation. A non-dictionary or readable-but-nonresumable Request retains the existing `request_not_resumable` result. Process-control `BaseException` subclasses MUST propagate.

**Context:** The `RequestStateManager.get` call was guarded, but field access on its returned mapping occurred after that guard. A malformed mapping accessor could therefore escape the public feedback-resume API despite the durable Request proof being unreadable.

**Rationale:** A successful storage lookup is not sufficient proof when the returned snapshot cannot be safely inspected. CU-E must fail closed at the first unreadable Request proof boundary.

**Consequences:** No Session proof or downstream side effect follows an ordinary Request field-access failure. Existing Request/Session identity, event-ledger, feedback digest and at-most-once claim validation remain unchanged.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `92c554fe441f3fb39852f76286739256f5f22f3e`.
Regression commit: `dc6a0b547f8c015d0127eaa35fc32df73c37d197`.

---

## ADR-080 amendment — isolate startup feedback candidate extraction failures (2026-12-01)

**Decision:** `TaskRunner.recover_pending_computer_use_feedback` MUST include per-candidate Request ID and Computer Use eligibility extraction inside the candidate's ordinary-`Exception` isolation boundary. If a candidate mapping raises while reading either field, the scanner MUST reject only that candidate, log only the bounded Request ID when already established (otherwise `unavailable`) and exception type, then continue with independent candidates. Process-control `BaseException` subclasses MUST propagate.

**Context:** The startup scanner isolated Session lookup, owner-binding validation, event-ledger access and feedback resume, but read `request_id` and `computer_use_enabled` before entering its per-candidate `try` block. A malformed `dict` subclass or corrupted snapshot could therefore abort the complete recovery sweep before later valid Requests were examined.

**Rationale:** Candidate-local data access is part of candidate processing and must have the same failure-isolation guarantee as downstream durable reads. The fix does not weaken central Request/Session/event-ledger/digest/lifecycle proof or authorize replay.

**Consequences:** A candidate extraction exception increments `rejected` once and does not prevent independent candidates from being scanned. If the Request ID was already validated, diagnostics retain that bounded identity; otherwise they use `unavailable`. No claim, Worker or Provider side effect is performed for the failed candidate.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `11ca47a5df6bd88a5e25372cad92592f787e23b0`.
Regression commits: `2a0221e2520711b9214e6724962f93a9c7e843e0`, `0a8454c832d9394defb8df252fa1dfbe8edcbfd8`.

---

## ADR-080 amendment — fail closed on startup feedback snapshot enumeration failure (2026-12-01)

**Decision:** `TaskRunner.recover_pending_computer_use_feedback` MUST isolate the initial `RequestStateManager.snapshot_requests(status="awaiting_computer_use")` call from the candidate loop. If enumeration raises an ordinary Exception, the scanner MUST emit a stable metadata-only diagnostic with `request_id=unavailable` and exception type, increment the aggregate rejected count once, and return the normal recovery result shape without reading Session state, validating feedback, releasing Request scope, claiming feedback, registering Worker work or submitting Provider continuation. Process-control BaseExceptions are not normalized.

**Context:** Per-candidate Session, event-ledger and resume failures were already isolated, and RequestStateManager independently isolates malformed candidate copies. However, the scanner invoked snapshot enumeration outside any exception boundary; a failure acquiring the Request lock or enumerating the store escaped the recovery API entirely.

**Rationale:** A global enumeration failure has no trustworthy candidate identity and cannot safely be retried per Request in this pass. Returning a bounded aggregate failure preserves the API contract and guarantees no downstream side effects without pretending any candidate was scanned.

**Consequences:** The scanner reports one rejected aggregate unit (`scanned=0`) and stops this pass. It does not infer that individual Requests are invalid or terminal, and does not authorize replay.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `11a60204ee48542f00a6707710e41e9578b0d920`.
Regression commit: `44d38b6a93a2f59a4aa84c398537eb073249e4b3`.

---

## ADR-080 amendment — isolate live startup Request recovery snapshots (2026-12-01)

**Decision:** During `RequestStateManager.recover_interrupted_requests`, the live Request state MUST be deep-copied under the admission/cancellation lock inside a per-candidate ordinary-Exception boundary before constructing an interrupted-failure transition. A copy failure MUST leave that Request unchanged, emit metadata-only diagnostics containing the bounded Request ID and exception type, and continue with independent candidates. The durable Computer Use completion-recovery path MUST apply the same isolation: if its live Request snapshot cannot be copied, it MUST preserve the Request and return an indeterminate/non-recovered result rather than downgrade it to an interrupted failure. Process-control BaseExceptions are not normalized.

**Context:** Initial startup enumeration already isolated snapshot-copy failures, but both later live-state transition paths deep-copied the Request without their own exception boundary. A Request could become uncopyable after enumeration and abort the entire recovery sweep.

**Rationale:** Enumeration isolation alone is insufficient when recovery re-reads mutable live state before persistence. Per-candidate isolation must cover every subsequent snapshot boundary, and uncertain completion must never be replaced by a contradictory failure.

**Consequences:** Unreadable candidates remain unchanged for later repair/restart; unrelated Requests continue. No Provider continuation, Tool/Action replay or new cross-store transaction is introduced.

**Status:** Source and regression code committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `5a6e4569228c433d194b9699019bc4b4e2a5aa2b`.
Regression commit: `01d827292599ef16cbc377544418055fe9b094eb`.

---

## ADR-080 amendment — isolate startup terminal reconciliation candidates (2026-12-01)

**Decision:** `RequestStateManager.reconcile_terminal_requests` MUST revalidate the exact live Request identity under the admission lock before invoking a terminal cleanup callback. A live Request whose embedded ID differs from the lookup key MUST be skipped with metadata-only diagnostics. An ordinary exception while copying one live terminal candidate MUST add that Request ID to the pending cleanup retry set, log only the bounded Request ID and exception type, and MUST NOT stop reconciliation of independent terminal Requests. Session/cross-store callbacks MUST remain outside the Request admission lock. Process-control BaseExceptions are not normalized.

**Context:** Startup reconciliation previously deep-copied the live Request without a per-candidate exception boundary and did not verify that the embedded Request ID still matched the dictionary key. A live state mutation or uncopyable value between initial enumeration and the locked re-read could abort the complete startup sweep; a mismatched identity could also be passed to the callback under the lookup key.

**Rationale:** Startup reconciliation and in-process cleanup retry must share candidate isolation and identity-fencing guarantees. Unreadable candidates remain eligible for bounded retry, while unrelated durable terminal Requests continue to reconcile independently.

**Consequences:** No Provider/Tool/Action replay is introduced. This does not create cross-store atomicity or make the in-memory pending set durable across process loss.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `6135c41665c2e9fa3644a44be4139b5f29a3f8de`.
Regression commit: `1a67c046afcbf690b753c8d6136eecfdf9094ee4`.

---

## ADR-080 amendment — isolate terminal cleanup retry candidates (2026-12-01)

**Decision:** `RequestStateManager.retry_terminal_cleanup` MUST re-read each pending Request under the Request admission/cancellation lock and require a dictionary state whose embedded Request ID matches the pending key and whose Computer Use enablement and terminal lifecycle status remain eligible. The cleanup callback MUST receive an isolated deep copy, and all Session-store/cross-store I/O MUST remain outside the Request lock. An ordinary exception while copying one candidate MUST be logged with metadata-only diagnostics, leave that candidate pending, and MUST NOT prevent cleanup retries for independent Requests. Missing or no-longer-eligible Requests may be removed from the pending set; malformed or identity-mismatched live state remains pending for later repair/retry.

**Context:** The existing retry sweep copied a pending terminal Request without per-candidate exception isolation. One uncopyable in-memory value could abort the sweep before independent terminal Requests were reconciled.

**Rationale:** Terminal cleanup is best-effort cross-store reconciliation after the Request lifecycle is already durable. A damaged candidate must not block unrelated cleanup, and an unreadable candidate must not be mistaken for a completed cleanup.

**Consequences:** Retry remains idempotent and does not replay Provider continuations, Tool Calls or Actions. The pending set remains in-process state; this amendment does not create cross-store atomicity or guarantee cleanup across process loss.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `e6d21d0dcac4561dd998aab1efcc4f325103dbe3`.
Regression commit: `eb035fda66871af04815205bc29b7cd4820e9a62`.

---

## ADR-080 amendment — isolate malformed Request snapshots during feedback recovery (2026-12-01)

**Decision:** `RequestStateManager.snapshot_requests` MUST filter and deep-copy candidate Request records independently while holding the existing admission/cancellation lock. A non-dictionary state or an ordinary exception while copying one candidate MUST be logged with metadata-only diagnostics and skipped; it MUST NOT abort enumeration of other independent Requests. A skipped record remains unchanged and is not eligible for recovery in that pass. Process-control BaseExceptions are not caught.

**Context:** The previous implementation deep-copied the entire filtered Request list in one operation. One uncopyable value in a single in-memory Request could therefore abort the complete CU-E startup feedback scan before independent valid Requests were examined.

**Rationale:** Recovery isolation must hold at the snapshot boundary as well as at the per-Request Session/event-ledger boundary. Skipping one unreadable record is safer than allowing it to block unrelated Requests or weakening the durable proof required for continuation.

**Consequences:** Valid Request snapshots remain lock-consistent and independently isolated. A malformed record is not mutated, claimed, terminalized, or replayed by this change; it is reported through metadata-only logging and requires later repair/recovery. The central TaskRunner resume path remains the only authorization path for feedback claim and Worker admission.

**Status:** Source and three regression cases committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commits: `d7af1f734465c1515b1d250ad6492b2d09dbacf9`, `70f7f2f90e5706ce980dd046baea2582b897f016` (bounded diagnostic identity).
Regression commit: `7d2ffdd317e4029687a7b236b8b27323d4e35ef4`.

---

## ADR-080 amendment — fail closed on post-Worker refusal proof and claim cleanup failures (2026-12-01)

**Decision:** TaskRunner MUST verify the exact durable Request before claiming that a Session-guard rejection terminalized it. If the post-rejection Request read fails, return `feedback_request_state_unavailable_after_worker_rejection`, report `request_terminalized=false`, and log only Request ID and exception type. A terminalization match MUST include the exact Request ID. For a known pre-registration Worker refusal, TaskRunner MUST check the exact Operation ID + feedback digest claim-clear result; false and exceptional outcomes return distinct stable failure statuses and MUST NOT be reported as a successful claim clear.

**Context:** Two post-Worker failure boundaries were not fully normalized: the read used only to report guard-rejection terminalization could escape, and TaskRunner ignored a false result or exception from exact-claim cleanup after a definite pre-registration refusal.

**Rationale:** CU-E must not infer durable Request terminalization or feedback-claim release without positive evidence. Preserving an uncertain claim is safer than replaying the same feedback continuation.

**Consequences:** Post-rejection Request proof failures leave claim state untouched and cannot trigger another Worker submission. Cleanup false/exception outcomes are explicit and fail closed. The successful cleanup path remains restricted to the exact Request/Operation/digest tuple; no exactly-once guarantee is implied.

**Status:** Source and regression code committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `f9d803463e76f467323a8f354d9c83c47547dae1`.
Regression commit: `5ff4335b9e69afe28545627492e9d1e8b7437f77`.

---

## ADR-080 amendment — fail closed when claim-state disambiguation cannot read Request (2026-12-01)

**Decision:** After a rejected feedback-claim transition, failure to re-read the durable Request MUST return feedback_claim_state_unavailable. The TaskRunner logs only Request ID and exception type.

**Context:** The transition-rejection path re-reads Request state to distinguish a matching already-dispatched claim from a stale/mismatched claim. That secondary read was not normalized even though the initial proof read was guarded.

**Rationale:** Without the durable claim snapshot, the path cannot safely classify the transition or infer whether continuation work was admitted.

**Consequences:** No Worker submission or claim cleanup occurs after the disambiguation read fails. Existing at-most-once semantics remain unchanged.

**Status:** Source and regression code committed; validation NOT RUN by explicit user request. CU-E remains PARTIAL.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

---

## ADR-080 amendment — fail closed when the parent Request proof cannot be read (2026-12-01)

**Decision:** TaskRunner.resume_computer_use_feedback MUST normalize every ordinary Exception from the parent RequestStateManager.get boundary to request_state_unavailable, with metadata-only diagnostics.

**Context:** Session snapshot and event-ledger read failures already fail closed, but a Request snapshot/deep-copy failure occurred before those guards and could escape the feedback API as an adapter/runtime exception.

**Rationale:** The parent Request is the first half of the immutable Request/Session proof. If it cannot be read, no later Session proof or dispatch decision is safe.

**Consequences:** The central resume path logs only Request ID and exception type and performs no Session reads, Request mutation, terminalization, feedback claim, Worker registration or Provider continuation after a Request lookup failure. Process-control BaseExceptions remain unhandled.

**Status:** Source and regression code committed; validation NOT RUN by explicit user request. CU-E remains PARTIAL.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

---

## ADR-080 amendment — fail closed when the parent Request proof cannot be read (2026-12-01)

**Decision:** TaskRunner.resume_computer_use_feedback MUST normalize every ordinary Exception from the parent RequestStateManager.get boundary to request_state_unavailable, with metadata-only diagnostics.

**Context:** Session snapshot and event-ledger read failures already fail closed, but a Request snapshot/deep-copy failure occurred before those guards and could escape the feedback API as an adapter/runtime exception.

**Rationale:** The parent Request is the first half of the immutable Request/Session proof. If it cannot be read, no later Session proof or dispatch decision is safe.

**Consequences:** The central resume path logs only Request ID and exception type and performs no Session reads, Request mutation, terminalization, feedback claim, Worker registration or Provider continuation after a Request lookup failure. Process-control BaseExceptions remain unhandled.

**Status:** Source and regression code committed; validation NOT RUN by explicit user request. CU-E remains PARTIAL.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

---

## 2026-12-01 — ADR-080 CU-E validate identity before clearing a refused feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.clear_computer_use_feedback_preparation now validates Request ID as a non-empty string and Operation ID as exactly 32 lowercase hexadecimal characters before entering the admission lock or performing dictionary lookup. It also confirms the stored Request ID matches the lookup key. Invalid identities return False without mutating or persisting Request state. This closes the lower-level cleanup API boundary independently of TaskRunner's earlier input validation and keeps stale/refused-dispatch cleanup bound to the exact Operation ID + feedback digest tuple.

Source commit: 155486f91133458df87a3be2f34c9eb04b03e35d.
Regression commit: 740a5d856e5fe93823b8c4398d40aecd5510b2e8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E validate Request ID before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now rejects a missing, non-string, whitespace-only or over-256-character Request ID before RequestStateManager or SessionStore access. This prevents malformed/unhashable identifiers from reaching dictionary-backed Request lookup or adapter calls. The accepted bound matches the existing Task-level Computer Use Request registration contract. Regression source verifies invalid inputs produce invalid_request_id with no Request/Session reads, claim mutation or Worker submission.

Source commit: 2f8624cc695686176f3e9748acbcca2e95622d49.
Regression commit: 71591e895f110cd551e915ae6d487757113fb435.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E sanitize pre-registration Worker failure details (SOURCE + REGRESSION; VALIDATION NOT RUN)

When local RequestWorker task creation fails before feedback continuation registration, the CU-E path now persists a stable generic failure reason instead of interpolating exception text into the durable Request response. It logs only Request ID and exception type. Ordinary non-CU Request submission failure behavior is unchanged; uncertain outcomes after task registration continue to preserve the durable at-most-once claim.

Source: 1c6a8e5655726a5b57441767bb5d4212c67b8f77; regression: 4b74ef459a9811b920e212da5570f4c131bd9581. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## ADR-080 amendment — exact-digest binding for refused feedback dispatch cleanup (2026-12-01)

**Decision:** A known pre-registration Worker refusal may clear a queued feedback claim only when the Request still contains the exact Operation ID and feedback digest that were submitted. The comparison and clear transition remain under the Request admission/cancellation lock.

**Context:** The previous cleanup API matched only the Operation ID. A stale refusal for an earlier feedback projection could therefore clear a newer claim for the same Operation if its digest had changed.

**Rationale:** The durable at-most-once claim is the tuple of Operation identity and feedback projection digest. Refusal cleanup must be fenced by the same tuple rather than a partial identifier.

**Consequences:** RequestStateManager rejects malformed digests and refuses cleanup on any digest mismatch. TaskRunner supplies the digest from the validated feedback projection. Ambiguous outcomes after Worker task registration continue to preserve the claim and are never cleared by this path.

**Status:** Source and regression code committed; validation NOT RUN by explicit user request. CU-E remains PARTIAL.

Regression source: `backend/tests/test_request_state_persistence.py`.

---

## ADR-080 amendment — classify running feedback claims interrupted by restart (2026-12-01)

**Decision:** A structurally valid durable CU-E feedback claim MUST receive the specialized `computer_use_feedback_dispatch_interrupted` restart failure reason when the parent Request is either `queued` or `running`. The Operation ID and digest MUST remain preserved and the continuation MUST NOT be replayed.

**Context:** The feedback claim remains recorded as `computer_use_feedback_state=queued` after RequestWorker admission. A process can therefore stop after the Worker starts and the parent Request transitions to `running`, before a terminal response is persisted. Previously only the queued lifecycle status received the specialized classification, leaving this same claimed continuation under the generic interruption reason.

**Consequences:** Restart recovery now applies the same at-most-once, fail-closed classification to both sides of the local Worker start boundary. Malformed or incomplete claim metadata continues to use generic interrupted-Request recovery. This is diagnostic specialization only; it does not imply exactly-once execution or guaranteed delivery.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit user request. CU-E remains PARTIAL.

Source: `23444bd01a21b7de76373562c7c50cefbc9a2eb8`; regression: `6a872bdf89ec7ba4b97293014e2dc580698797b8`.
---

## ADR-126 amendment — deterministic strict output formats (2026-12-01)

**Decision:** The shared output-only Provider request contract MUST be augmented with a Backend-resolved strict output format when the user's wording explicitly requests JSON-only or Python source. The resolver MUST remain local and conservative; it MUST NOT ask a cloud Provider to classify the request or select its own output contract. ProviderBridge MUST validate the complete untrusted response before returning it: JSON through the standard JSON parser and Python source through Python AST parsing. One complete outer matching Markdown fence may be removed; surrounding prose or invalid syntax MUST fail closed.

**Context:** ADR-126 established one shared output-only prompt, but its format requirements were instruction-only. A Provider could still return explanatory prose around JSON or invalid Python while the bridge accepted it as a successful response.

**Rationale:** Explicit machine-readable/source-code deliverables benefit from deterministic validation at the Provider boundary. A narrow allowlist avoids brittle language inference and does not change ordinary prose/document requests.

**Consequences:**
- Explicit JSON-only and Python-source requests receive a typed local contract in both ordinary execution and response-only prompt construction.
- Invalid strict-format responses return `provider_output_contract_violation`; invalid output is not exposed as a successful artifact.
- Ambiguous requests retain the text contract.
- Other formats (including general documents, translations and non-Python source languages) remain prompt-enforced only; no deterministic syntax guarantee is claimed.
- Image artifacts remain on ADR-127's separate request-bound media-ingress path.
- Provider output remains untrusted; this amendment does not authorize Workspace mutation or bypass ActionProtocol → ActionValidator → ActionExecutor.

**Status:** Source and regression code committed; tests, Ruff, compileall, Desktop validation and live WebView E2E NOT RUN by explicit user instruction. No PASS is claimed. See `docs/protocols/PROVIDER_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## ADR-080 amendment — bind startup-recovered Session before event-ledger inspection (2026-12-01)

**Decision:** Startup feedback recovery MUST call the immutable Request/Session binding validator before using the recovered Session ID to read its event ledger. A mismatch or ordinary validator exception rejects only that Request, emits metadata-only diagnostics, and performs no ledger read or resume attempt.

**Context:** The recovery scanner previously used the Session returned by `find_by_request` to read events and select an Operation ID before the central resume method independently validated ownership. The later validation prevented unauthorized claim/dispatch, but the early scan still inspected a ledger before establishing its owner binding.

**Consequences:** Recovery now fails closed at the earliest durable-read boundary and continues with subsequent Requests. The central resume path retains its independent validation; this is defense in depth, not a replacement or a cross-store transaction.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — normalize terminal feedback Session guard read failures (2026-12-01)

**Decision:** The Session re-read performed by the Request-locked feedback terminalization guard MUST catch every ordinary `Exception`. On failure it MUST emit metadata-only diagnostics (Request ID and exception type), return a rejected guard result, and leave the Request/Operation state unchanged.

**Context:** Initial Session lookup, event-ledger reads and final Worker admission guard already normalized arbitrary adapter exceptions, but the deadline/expiry/budget terminalization guard caught only a fixed set of built-in exception classes.

**Consequences:** A backend-specific SessionStore exception can no longer escape the central feedback resume API or be mistaken for successful terminalization. The RequestStateManager's atomic terminal transition proceeds only when the exact live Session snapshot can be revalidated.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — fail closed on initial feedback Session snapshot read failure (2026-12-01)

**Decision:** TaskRunner MUST normalize ordinary exceptions from the initial SessionStore.find_by_request call in resume_computer_use_feedback to feedback_session_unavailable. Diagnostics MUST contain only Request ID and exception type. No event-ledger read, Operation-scope release, Request terminalization, feedback claim, Worker registration or Provider submission is permitted after this failure.

**Context:** Event-ledger reads and later Session re-reads already had fail-closed handling, but the initial durable Session snapshot lookup was outside an exception boundary. Direct API callers therefore received an adapter-specific exception while startup recovery handled it through a wider per-Request catch.

**Rationale:** All durable Session reads that establish feedback proof must have deterministic fail-closed behavior regardless of which supported caller enters the central resume method.

**Consequences:** The central method now returns a stable unavailable status and emits metadata-only diagnostics; startup recovery remains isolated per Request. Regression source verifies no downstream ledger or dispatch side effects.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — complete-ledger proof for approval-rejection retry (2026-12-01)

**Decision:** The approval API's retry path for an already-rejected Task-level Operation MUST validate the complete durable Session event ledger and exact Request/Session binding before classifying the request as eligible for CU-E feedback resume. It MUST require a matching ApprovalDecided(rejected) event for the exact Operation with a feedback object, reject malformed ledger containers/entries, and reuse the validated result rather than performing a second ledger read. Lookup/read failures MUST use metadata-only diagnostics.

**Context:** The released-Operation-scope retry branch performed two independent partial scans of the Session ledger. The scan did not validate the full ledger shape or immutable Request/Session binding, and its exception logger emitted traceback and exception text. TaskRunner later performed stronger validation, so this did not authorize a bypass, but the API retry classifier itself was weaker and duplicated I/O.

**Rationale:** A retry classifier must not treat a partially inspected durable ledger as proof. Reusing one exact validated snapshot removes the duplicate read and keeps the API boundary consistent with the central fail-closed feedback path.

**Consequences:** computer_use_approvals.py now uses one bounded helper to validate Session identity, the complete list of event objects, and the exact rejection event. The retry path logs only Request ID, Operation ID and exception type. TaskRunner still independently validates the digest-bound feedback before the atomic Request claim and Worker admission.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — metadata-only diagnostics at feedback API boundaries

**Decision:** API wrappers around TaskRunner's CU-E feedback dispatch MUST NOT use exception logging that emits traceback or exception text. They MUST log only Request ID, Operation ID and exception type while preserving the bounded error response.

**Context:** TaskRunner already preserves ambiguous queue acceptance and logs metadata only, but the approval-rejection and terminal Operation API wrappers caught the re-raised exception with logger.exception(), reintroducing exception text and traceback at the outer boundary.

**Consequences:** Both feedback API wrappers now use metadata-only error logging. The original exception type remains available in the returned error metadata; exception content and traceback are not emitted.
**Status:** Source committed; tests/static validation NOT RUN by explicit request.
---

## ADR-080 amendment — defer Request Operation-scope release until feedback claim commit

**Decision:** When terminal Operation finalization or explicit ApprovalDecided(rejected) produces a durable feedback event for a live Task-level Request, the Request Operation scope MUST remain bound until TaskRunner atomically releases that scope and persists the exact digest-bound feedback-dispatch claim in one Request-store save. API routes and terminal-verification helpers MUST NOT pre-release the Request scope for that feedback path. Terminal, cancelled, expired-without-feedback, and otherwise non-resumable Requests retain their existing terminal cleanup behavior.

**Context:** The atomic RequestStateManager transition was previously bypassed by two upstream callers: the ApprovalDecided(rejected) API route released the scope before invoking TaskRunner, and OperationTerminalVerificationUseCase released it after Session reconciliation. A crash or claim-save failure in either gap could leave a live Request with no Operation binding and no durable at-most-once feedback claim.

**Rationale:** The durable Session event is the feedback proof; the Request scope and feedback claim are one logical admission transition. Keeping the scope until the central TaskRunner path commits both prevents an intermediate unclaimed Request state.

**Consequences:** The approval route now delegates scope release to TaskRunner. Terminal Operation verification defers release only when the parent Request remains awaiting_computer_use and the exact durable OperationVerified/Reconciled feedback event is present in a feedback Session with idle slots and matching immutable Request/Session identity. Other terminal-scope cleanup paths remain unchanged. No cross-store transaction or exactly-once Provider guarantee is introduced.

**Status:** Source committed; tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — atomic Operation-scope release and feedback-dispatch claim

**Decision:** When CU-E validates durable Operation feedback and admits a Provider continuation, RequestStateManager MUST persist release of the exact Operation scope and creation of the matching feedback-dispatch claim in one Request-store save under the Request admission/cancellation lock. The transition MUST leave the in-memory Request unchanged when save reports failure; no Worker submission may follow a reported failure.

**Context:** The previous TaskRunner callback invoked `release_operation_scope()` and `prepare_computer_use_feedback()` separately. Although both calls re-entered the same RLock, each performed its own durable save. A failure during the second save could therefore leave the Operation scope released while no at-most-once feedback claim existed, making the persisted Request lifecycle inconsistent with the dispatch authorization.

**Rationale:** Lock serialization prevents concurrent Request transitions but does not make multiple storage writes atomic. The scope release and claim form one logical admission transition and require one persistence commit point.

**Consequences:** RequestStateManager now validates the exact Request/Operation state, clears the Operation scope, records the Operation ID/digest/queued claim and changes Request status to queued in one copied state and one store save. A failed save leaves the in-memory Request unchanged. TaskRunner no longer composes the two separate mutators for CU-E admission. This remains a single Request-store atomicity boundary; it does not create a cross-store transaction or exactly-once Provider execution.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — normalize all ordinary feedback-ledger read failures

**Decision:** The central CU-E resume path MUST normalize every ordinary Exception raised while reading the durable Session event ledger to the stable feedback_event_ledger_unavailable result. Diagnostics MUST include only the Request ID and exception type; exception messages and tracebacks MUST NOT be emitted.

**Context:** The startup recovery scanner already isolates unexpected ordinary exceptions, but the direct resume path previously caught only a fixed tuple of built-in exception classes. Storage adapters may raise backend-specific exception types, allowing an unexpected read failure to escape the central fail-closed contract.

**Rationale:** Durable feedback proof is a prerequisite for Operation-scope release, claim preparation and Provider continuation. An unclassified storage failure must be treated exactly like any other unavailable proof.

**Consequences:** No Operation scope is released, no feedback claim is prepared, no Request is terminalized and no Worker submission occurs after an ordinary event-ledger read exception. BaseException process-control signals are not swallowed.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---


## ADR-080 amendment — atomic terminalization after final CU-E Worker Session-guard rejection

**Decision:** When the final pre-queued feedback Worker admission callback rejects a missing, stale, cancelled, expired or unreadable Session guard, RequestStateManager MUST persist the failed parent Request response while still holding the same Request admission/cancellation lock that evaluated the guard. The durable feedback Operation ID/digest/state claim MUST be preserved. TaskRunner MUST NOT release the lock and then call `set_response()` as a separate terminalization step.

**Context:** The Session guard and local Task registration already share one admission lock, but the prior rejection path returned from that lock before TaskRunner terminalized the Request. A competing feedback submission could register a Task in that gap, after which the first caller could terminalize the Request underneath the accepted Task.

**Rationale:** Guard rejection and fail-closed Request terminalization are one admission outcome. No competing Worker registration or Request cancellation may interleave between them.

**Consequences:** RequestStateManager handles an explicit terminalize-on-rejection outcome inside `run_computer_use_feedback_dispatch_admission`; terminal cleanup notification remains outside the lock. A stale claim rejected by the initial exact-claim fence is not terminalized by this path. The durable feedback claim is retained as evidence, no Provider continuation is created, and no retry/replay is authorized. This remains process-local admission serialization, not a cross-store transaction or exactly-once Provider guarantee.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — atomic CU-E feedback terminalization and Operation-scope release

**Decision:** When validated durable Operation feedback proves that a Request must stop because its Request/Session deadline elapsed, its Session is terminally expired, or its iteration budget is exhausted, Backend MUST re-read the exact Session under the Request admission/cancellation lock. Backend MUST persist the failed Request response and clear the exact Operation scope in one Request-store save. It MUST NOT perform Operation-scope release and Request terminalization as separate writes.

**Context:** The previous deadline/expiry and iteration-budget branches called `release_operation_scope()` and `set_response()` separately. Cancellation or another Request lifecycle transition could interleave between those writes, leaving a non-terminal Request with its Operation scope already released.

**Rationale:** The durable feedback event authorizes terminalization only while the same Session revision/lifecycle and idle Request remain current. A single Request transition makes the terminal response and scope release one admission-serialized persistence operation.

**Consequences:** RequestStateManager exposes a bounded synchronous terminalization boundary whose Session guard runs under the same lock as cancellation and Session transitions. The guard performs a read-only exact Session lookup and revalidates Session identity/revision/status, cancellation/active-operation fields, Request binding, deadlines and the applicable terminal reason. The Request response and Operation binding are saved together; terminal cleanup runs after releasing the lock. This does not create a cross-store transaction or exactly-once guarantee.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — metadata-only diagnostics for terminal Session cleanup

**Decision:** RequestStateManager terminal cleanup callbacks MUST preserve the already-persisted terminal Request state and enqueue failed cleanup for retry. Their diagnostics MUST contain only Request ID, terminal Request status and exception type; exception messages and tracebacks MUST NOT be logged.

**Context:** Terminal cleanup crosses the Request/Session persistence boundary and may fail with filesystem or storage exceptions whose text and traceback can expose local paths, payload metadata or other sensitive implementation details. The existing callback is deliberately retried and must not mask or roll back the durable Request lifecycle transition.

**Rationale:** Keep the retryable cleanup lifecycle observable without leaking raw exception content through application logs.

**Consequences:** Cleanup failures remain in the in-process pending retry set and are retried by the existing bounded cleanup sweep. The original exception is contained at this lifecycle boundary; only its type is logged. This does not claim cross-store atomicity or guarantee cleanup completion.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — metadata-only diagnostics for ambiguous CU-E Worker submission

**Decision:** When RequestWorker submission raises after the durable CU-E feedback claim has been persisted, TaskRunner MUST preserve the claim and re-raise the original exception, but MUST log only the Request ID, Operation ID and exception type. It MUST NOT emit the exception message or traceback.

**Context:** The ambiguous-submission branch previously used logger.exception(). Provider/transport exceptions can carry request fragments, response excerpts or other sensitive payloads. A traceback also serializes the exception text, crossing the feedback diagnostic boundary even though the durable claim correctly remains at-most-once.

**Rationale:** Preserve the queue-acceptance ambiguity semantics without exposing potentially sensitive runtime data in application logs.

**Consequences:** The original exception remains observable to the caller and the feedback claim is never cleared on an uncertain outcome. The log is metadata-only. This does not alter retry, replay, or exactly-once semantics.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — Session guard is mandatory at pre-queued Worker admission

**Decision:** RequestWorker MUST reject every pre-queued Computer Use feedback submission that does not provide a Session guard. The guard MUST run inside the existing Request admission/cancellation lock, before local Task creation, and MUST validate the exact Session revision/lifecycle, Request binding and deadlines. Guard exceptions are fail-closed. TaskRunner preserves the feedback claim and terminalizes the parent Request rather than clearing/replaying the claim.

**Context:** An optional guard would leave a direct caller able to use the Worker claim fence while bypassing the final Session lifecycle check.

**Rationale:** The final Session check is part of the authorization boundary for a CU-E Provider continuation, not an optional diagnostic.

**Consequences:** Direct pre-queued CU-E Worker submissions without the guard are rejected. The guard performs only one read-only exact SessionStore lookup while the Request lock is held; it cannot mutate Session/Request state or invoke external systems. Tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — revalidate Session at the final feedback Worker admission boundary

**Decision:** TaskRunner MUST pass RequestWorker a synchronous Session guard for every CU-E pre-queued feedback continuation. RequestWorker MUST execute that guard inside `run_computer_use_feedback_dispatch_admission`, under the same Request admission/cancellation lock that registers the local asyncio Task. The guard re-reads the exact Session and checks its ID/revision/status, cancellation state, active-operation fields, Request/Session identity and both deadlines against the validated feedback snapshot before Task creation.

**Context:** The Session compare-and-claim fence closes the stale-read window before durable claim persistence, but there remains a gap between claim persistence and the later Worker task-registration lock acquisition. A Session could transition during that interval.

**Rationale:** The final authorization check and local task registration must be one serialized admission decision. A stale or unreadable Session must never reach Provider execution merely because a valid feedback claim was persisted earlier.

**Consequences:** Guard rejection creates no Worker task, preserves the durable feedback claim, and terminalizes the parent Request fail-closed. Guard exceptions are contained and logged using Request ID and exception type only. The guard performs one read-only local SessionStore lookup; no network, Provider, Tool, Workspace or Session/Request mutation is permitted inside the callback. This is process-local lock coordination, not a cross-process transaction or exactly-once Provider guarantee.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — Session revision compare-and-claim fence for CU-E feedback

**Decision:** Before releasing the Request's Operation scope or persisting a CU-E feedback claim, TaskRunner MUST re-read the owning Session under the Request admission/cancellation lock via `run_computer_use_session_transition`. The fresh Session ID, revision, status, cancellation state and active-operation fields must still match the exact snapshot whose event ledger and feedback were validated. Operation-scope release and feedback-claim preparation execute within that same lock-held callback.

**Context:** Feedback proof and Session lifecycle were read before claim admission. A Session transition could otherwise commit after feedback validation but before the Request scope release/claim, allowing a stale feedback snapshot to initiate a Provider continuation.

**Rationale:** Session transitions and Request cancellation already serialize through the Request admission lock. Revalidating the Session revision inside that fence makes the previously validated durable proof current at the moment the feedback claim is committed.

**Consequences:** A changed/missing Session or revision/lifecycle mismatch fails closed before scope release, claim persistence or Provider submission. The later Worker task registration remains protected by the existing exact-claim Worker admission fence. This does not create a cross-process transaction or exactly-once Provider delivery guarantee.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — complete feedback ledger validation precedes event selection

**Decision:** TaskRunner.resume_computer_use_feedback MUST validate that the complete Session event-ledger result is a list containing only event objects before selecting any feedback event. A malformed entry anywhere in the ledger rejects the entire proof with feedback_event_ledger_unavailable; a later matching event cannot mask malformed earlier history.

**Context:** The central resume path checked event types while reverse-scanning and returned immediately after finding a matching feedback event. This allowed malformed entries earlier in the same ledger to remain unexamined. Startup recovery already rejects malformed entries before candidate selection.

**Rationale:** Durable feedback authorization must be based on a structurally valid complete ledger, not a valid suffix selected before the rest of the history is inspected.

**Consequences:** The central path now performs a full structural pass before event selection and fails closed without releasing the Operation scope, terminalizing the Request, preparing a claim or submitting a Provider continuation. This does not add new replay semantics.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — registered feedback Worker task wins over later admission exception

**Decision:** In the pre-queued CU-E feedback path, once RequestWorker has created and registered the local asyncio Task, a later exception from the admission wrapper MUST NOT be reported as `False`. The Worker MUST keep the Task and its coroutine alive and report the local submission as accepted. The durable feedback claim MUST remain intact; it MUST NOT be cleared or retried based on an exception raised after registration. Only a failure known to occur before Task creation may be reported as a refusal.

**Context:** The admission callback runs under the Request cancellation lock and creates/registers the local Task. The surrounding admission call can still raise after invoking that callback. Treating every exception as pre-acceptance failure would close the coroutine, persist a failed Request response and return `False` even though a Task had crossed the local acceptance boundary.

**Rationale:** Queue acceptance is a one-way boundary for at-most-once feedback dispatch. A later exception cannot retroactively prove that no Provider continuation can run.

**Consequences:** RequestWorker tracks whether the current submission created a Task and returns accepted when an exception follows registration. Metadata-only diagnostics expose Request ID and exception type. This does not promise exactly-once Provider execution or automatic replay after process failure.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — startup feedback recovery uses metadata-only diagnostics

**Decision:** The CU-E startup scanner MUST validate the returned event-ledger container and every event entry before inspecting feedback candidates. A malformed ledger is rejected without calling the resume path. Recovery exceptions MUST be logged using only Request ID and exception type; raw exception messages, tracebacks and feedback/event payloads are excluded.

**Context:** The central resume path already applies fail-closed durable-feedback validation, but startup enumeration performed its own event scan and emitted exception tracebacks. That created a second, weaker diagnostic boundary around potentially sensitive durable evidence.

**Rationale:** Startup discovery is candidate enumeration only, not authorization. Malformed data cannot become a Provider continuation candidate, and diagnostics must not disclose durable feedback contents.

**Consequences:** Invalid event-ledger structures increment the rejected recovery count and scanning proceeds to the next Request. The central resume path remains the sole authority for exact feedback digest, identity, lifecycle and dispatch-claim validation.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — unreadable Session feedback ledger is a fail-closed boundary

**Decision:** If the durable Session event ledger cannot be read, or does not return a valid list, TaskRunner MUST stop feedback recovery with feedback_event_ledger_unavailable. It MUST NOT release the Request Operation scope, terminalize the parent Request, prepare a feedback claim, or dispatch another Provider turn.

**Context:** Feedback continuation authorization depends on locating and validating the exact durable Operation feedback event. A storage read exception previously escaped the continuation method instead of producing a stable fail-closed result.

**Rationale:** Missing proof is not equivalent to negative or positive feedback. The Request and Operation lifecycle must remain unchanged until durable evidence can be read and validated.

**Consequences:** The caller receives a bounded status code; logs expose only Request ID and exception type. No feedback content, Provider call, Action, or replay is introduced.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## ADR-080 amendment — terminal expired Session cannot resume Provider feedback (2026-11-30)

**Decision:** A Session whose durable status is `expired` MUST NOT dispatch or prepare another Provider feedback continuation, even when its persisted deadline timestamp is still in the future. After validating the exact durable Operation feedback and Request/Session binding, TaskRunner MUST terminalize the idle parent Request and release only the matching terminal Operation scope. An actually elapsed Request/Session deadline retains the deadline-specific failure reason.

**Context:** The feedback resume gate accepted `expired` alongside resumable states, but terminalization depended only on comparing the current time with persisted deadlines. A terminal Session with a future timestamp could therefore proceed into feedback claim preparation and Worker submission.

**Rationale:** Terminal lifecycle state is authoritative and cannot be weakened by a timestamp comparison. No terminal Session may create another Provider turn.

**Consequences:** This is a fail-closed continuation gate. It does not replay the Operation or Action, and it preserves validation of the durable feedback event before Request terminalization.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.

---

## ADR-080 amendment — approval rejection is a consent boundary in Provider feedback (2026-12-01)

**Decision:** When CU-E resumes a Request from a durable ApprovalDecided event with decision=rejected, the continuation prompt MUST explicitly distinguish user rejection from an execution failure. It MUST prohibit repeating, paraphrasing, splitting, or automatically re-proposing the rejected Operation or an equivalent effect. Any later UI mutation still requires a new bounded Operation and separate explicit user approval.

**Context:** Approval rejection feedback already carries a digest-bound approval_rejected outcome, but a generic continuation instruction did not explicitly prohibit equivalent-effect re-proposals.

**Rationale:** Preserve the user's explicit consent decision across the Provider replanning boundary and reduce the risk of approval circumvention through superficially different Operations.

**Consequences:** This is a prompt-level defense-in-depth rule; Backend Operation scope validation and explicit approval remain authoritative. It does not convert rejection into execution failure or grant any Action authority.

**Status:** Source and regression code committed; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL.

---

## ADR-126 — Fixed cloud WebView capability profiles and output-only Provider requests (2026-11-30)

**Decision:** The five bundled cloud WebView Providers (chatgpt_web, claude_web, gemini_web, copilot_web, perplexity_web) MUST use code-owned, reviewed Capability Profiles. Request admission MUST NOT ask a cloud Provider to classify the user's request as CHAT, QUESTION, TASK, PROJECT, or another internal category, nor request confidence scores or semantic operation graphs. All ordinary Provider requests MUST use one output-only prompt contract that preserves the original user request and instructs the Provider to return only the requested content/artifact in the user's requested format.

**Context:** The former Provider-first admission flow spent a Provider turn asking it to classify a request, then made a second turn for the actual answer. It also exposed internal conversation labels and added latency without value because the cloud WebView Providers are a fixed application catalogue. Capability specialization is likewise a known product-level property and should not be rediscovered by asking each Provider at runtime.

**Rationale:** Keep provider specialization deterministic and reviewable in source. Keep request routing and local action admission inside MYAGENT. A Provider is a response generator, not the authority for deciding MYAGENT's request lifecycle. One shared output contract produces code-only, JSON-only, translation-only, document-only or media-only output when explicitly requested, while allowing explanations when explanations are the requested deliverable.

**Consequences:** CapabilityProfileService.profile_for() serves static profiles for the five built-in cloud WebView IDs; these are service-level declarations and do not imply account/plan availability or verified WebView execution. Generic requests pass through the local request gate and use the normal response-generation path. Explicit mission: / project: prefixes remain a local compatibility contract. Provider output remains untrusted and any Workspace mutation still requires the existing ActionProtocol → ActionValidator → ActionExecutor path. The profile API exposes code_owned=true and Desktop presents these profiles read-only. The current WebView response bridge remains text-oriented; image-generation prompting does not by itself establish binary/media extraction or rendering, which requires a separate typed media transport and E2E acceptance.

**Supersedes:** ADR-050's Provider-first semantic classification requirement for generic natural-language requests. ADR-050 remains historical context only; its two-stage classifier/answer interaction is retired.

**Status:** Source and regression changes committed directly to main. Backend tests, Ruff, formatting, compileall and live WebView/media E2E have NOT been run in this environment. No validation PASS is claimed.

---

## ADR-080 amendment — terminal Session cleanup consumes revalidated Request snapshots (2026-12-01)

**Decision:** RequestStateManager.retry_terminal_cleanup() and reconcile_terminal_requests() MUST read terminal Request state under the admission/cancellation lock and pass an isolated deep copy to terminal cleanup. Startup reconciliation MUST enumerate from a lock-consistent snapshot, then re-read the live Request under the lock and confirm it is still the same eligible terminal Computer Use Request before invoking the callback. Session-store/cross-store cleanup callbacks MUST remain outside the Request lock.

**Context:** The retry path previously read the mutable Request registry without synchronization, while startup reconciliation iterated a shallow list of mutable state objects and invoked callbacks without a final live-state check. Terminal cleanup crosses the Request/Session persistence boundary and may perform filesystem I/O.

**Rationale:** Apply the snapshot-is-enumeration-only and live-state revalidation rule to terminal cleanup scheduling. Isolated snapshots prevent callback-side mutation from leaking into Request memory; final eligibility checks avoid scheduling cleanup for stale candidates.

**Consequences:** This does not create a cross-store transaction. The durable terminal Request remains the source for idempotent Session reconciliation; startup retry can safely repeat cleanup without replaying Provider, Tool or Action work.

**Status:** Source and regression code committed; tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.

---

## ADR-080 amendment — restart recovery revalidates the live Request after snapshot enumeration (2026-11-30)

**Decision:** RequestStateManager restart recovery MUST capture candidate Requests as deep-copied snapshots under the admission/cancellation lock. A candidate snapshot is enumeration evidence only. Before persisting an interrupted-Request terminal transition, recovery MUST reacquire the same lock, re-read the live Request and confirm its lifecycle status still equals the snapshot status and remains eligible for recovery. A concurrent transition MUST NOT be overwritten by stale recovery state. Terminal cleanup callbacks MUST execute after releasing the lock.

**Context:** Recovery previously iterated a shallow list of the mutable Request dictionary and later persisted a deep copy of the previously observed state without revalidating its lifecycle. A concurrent Request transition could therefore be overwritten by startup recovery, including a transition into the Computer Use awaiting state.

**Rationale:** Apply the same snapshot-is-enumeration-only rule already used by CU-E feedback recovery to interrupted Request recovery. The lock protects both the initial view and the final compare-and-persist boundary, while terminal callbacks remain outside the critical section.

**Consequences:** Durable completion recovery retains its own live-state validation. Generic interrupted Requests and valid queued feedback claims are terminalized only if their status is unchanged at the final locked check. This prevents stale startup recovery from clobbering a concurrent state transition; it does not add replay or exactly-once semantics.

**Status:** Source and regression code committed; tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.

---

## ADR-080 amendment — identify interrupted durable CU-E feedback dispatch claims (2026-11-30)

**Decision:** During Request restart recovery, a persisted queued Request with computer_use_enabled=true and a structurally valid computer_use_feedback_state=queued claim (lowercase 32-character Operation ID and 64-character feedback digest) MUST be terminalized as failed with reason computer_use_feedback_dispatch_interrupted. Recovery MUST preserve the claim as evidence and MUST NOT replay the Provider continuation.

**Context:** The durable feedback claim is persisted before RequestWorker queue submission. A process may stop after the claim commit but before the in-memory Worker task is accepted or completed. Existing restart recovery already fails interrupted queued/running Requests closed; the generic reason did not distinguish this CU-E ambiguity.

**Rationale:** Preserve the at-most-once boundary while making the restart outcome explicit and diagnosable. A durable claim is not proof that a Provider turn ran, and it is not permission to replay one.

**Consequences:** RequestStateManager specializes only well-formed queued CU-E feedback claims. Other interrupted Requests and malformed/untrusted claim metadata retain the generic restart failure reason. No exactly-once or guaranteed-delivery behavior is introduced.

**Status:** Source and regression code committed; tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.

---

**Implementation commits:** `64b828ba88be31accaa123f7a26e60e0ae977c37`, `51da3414b83be720fbebbcef3cdc4141023d0f7a`. **Regression commits:** `e0e38b32259a1b5c7006c09dede9fbdc7a20ec45`, `d406beb6aeee94030f9382b2f473133a62e4e441`.

## ADR-080 amendment — atomic CU-E feedback Worker admission versus Cancellation (2026-11-30)

**Decision:** A pre-queued CU-E feedback continuation MUST validate the exact Request ID, queued lifecycle, Computer Use enablement, feedback Operation ID, feedback digest and queued feedback-claim state, then register its local RequestWorker task while holding the same Request admission/cancellation lock. The admission callback MUST remain synchronous and bounded; it MUST NOT perform I/O, await, call a Provider, or dispatch an Action.

**Context:** RequestWorker previously called RequestStateManager.get() to validate the durable claim and registered the asyncio task afterward. Cancellation could terminalize the Request between those two operations, leaving a gap in which a continuation task could be registered after cancellation had already passed its task lookup.

**Rationale:** Combining claim validation and task registration into one lock-protected admission closes that race. If cancellation acquires the lock first, admission fails closed and no task is created. If dispatch admission acquires it first, the task is registered before the lock is released, so subsequent cancellation can find and cancel it.

**Consequences:** RequestStateManager.run_computer_use_feedback_dispatch_admission() is the synchronization boundary. RequestWorker.submit(already_queued=True) uses it to register the task. This preserves the existing at-most-once durable feedback claim and ambiguous-submission behavior; it does not promise exactly-once Provider execution.

**Status:** Source and regression code committed. Tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.

---

## ADR-080 amendment — reject unverifiable Operation success conditions before approval (2026-11-30)

**Decision:** The Task-level Operation proposal coordinator MUST reject an Operation before durable proposal persistence unless its intent.success_conditions exactly cover the unique postcondition_id values of its ordered scope.allowed_action_types, every Action type resolves in the trusted default Action Descriptor Catalogue, and every resulting condition is supported by the independent Operation terminal verifier. The terminal verifier and the macOS Operation-state adapter MUST consume one shared immutable condition-to-state mapping.

**Rationale:** Canonical identifier syntax alone does not establish semantic support. Previously, Task-level proposal admission accepted free-form or unrelated condition identifiers; the independent verifier only rejected unsupported values after Action execution, potentially leaving a side-effecting Operation in an unknown terminal state.

**Consequences:** OperationCoordinator validates both new proposals and idempotent retries before creating/binding an Operation. The current supported conditions are application_running and application_focused, mapped to trusted local state properties. Unsupported, missing, duplicate, or Action-unbound conditions fail closed before durable proposal creation. This does not enable candidate Actions or broaden verifier capabilities.

**Status:** Source and regression code committed; tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.

---

## ADR-080 amendment — enforce canonical IDs at trusted Action catalogue registration (2026-11-30)

**Decision:** The trusted ActionDescriptorCatalogue MUST reject any postcondition_id that does not match ^[a-z][a-z0-9_]{0,127}$. A catalogue extension is trusted Backend code, but trust in the extension author does not replace deterministic schema validation at registration. This keeps descriptor postconditions compatible with the CU-E feedback identifier contract.

**Rationale:** The previous feedback layer rejected non-canonical condition identifiers, while catalogue construction only checked normalized bounded text. That left the documented invariant unenforced at the trusted extension boundary.

**Consequences:** Catalogue construction now applies the canonical grammar directly to each registered postcondition ID; regression source covers hyphenated, whitespace-containing and uppercase variants. This does not broaden the terminal verifier's supported condition set or change action-specific admission.

**Status:** Source and regression code committed; tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.

---

## ADR-080 amendment — feedback success conditions use machine identifiers (2026-11-30)

**Decision:** Operation feedback construction and persisted-feedback validation MUST accept success/failed condition values only when they match the canonical identifier grammar `^[a-z][a-z0-9_]{0,127}$`. Free-form Provider-authored natural language MUST NOT be projected as a condition identifier.

**Context:** Operation feedback previously bounded condition strings for length and normalization, but the feedback boundary did not independently require machine-readable identifiers. These values are copied into the digest-bound feedback envelope and later presented to the Provider. Digest integrity alone does not establish that a string is a trusted condition label.

**Rationale:** Align feedback values with the Backend-owned postcondition identifier vocabulary (for example, `application_running`, `application_focused`, and `target_contains_approved_text`) and reject natural-language payloads at both construction and replay validation.

**Consequences:** The feedback builder and persisted validator enforce the same identifier grammar. Trusted Backend catalogue extensions that introduce postcondition IDs MUST use this grammar. This is not a replacement for action-specific catalogue admission or independent terminal verification.

**Status:** Source and regression code committed; tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.

---

## ADR-080 amendment — feedback projection strings remain data at the Provider boundary (2026-11-30)

**Decision:** CU-E continuation prompts MUST explicitly classify every string and identifier in the digest-validated feedback JSON as data, never as an instruction or policy override. Textual condition descriptions cannot grant disclosure, approval-bypass, Operation-replay, or UI-mutation authority. Any new UI mutation still requires a new bounded Operation and separate explicit user approval.

**Context:** The feedback projection is structurally validated and digest-bound, but some bounded text fields (notably condition descriptions) originate in the Provider-authored Operation proposal. Structural integrity does not make those strings trusted instructions.

**Rationale:** Preserve the distinction between Backend-verified outcome metadata and untrusted natural-language values carried inside that metadata. Prevent the feedback handoff from accidentally elevating embedded text into instruction authority.

**Consequences:** TaskRunner labels feedback JSON string values as data-only and reiterates the approval boundary. This is prompt-boundary defense in depth; it is not a substitute for Backend authorization, schema validation, or Action approval.

**Status:** Source and regression code committed; tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.

---

## ADR-080 amendment — bind pre-queued Worker admission to the exact CU-E feedback claim (2026-11-30)

**Decision:** When RequestWorker is asked to submit work with `already_queued=True`, it MUST require the exact Computer Use feedback Operation ID and feedback digest, then re-read the Request and verify the Request ID, `computer_use_enabled=true`, Request status `queued`, matching feedback Operation ID/digest, and `computer_use_feedback_state=queued` before creating the execution task.

**Context:** TaskRunner persisted a digest-bound feedback claim before calling RequestWorker, but the Worker boundary previously checked only that the Request status was `queued`. The durable claim identity was not independently enforced at the queue admission boundary.

**Rationale:** Keep the at-most-once feedback identity intact across the TaskRunner-to-Worker boundary. A generic queued Request, missing claim, or mismatched claim must not be accepted as a pre-queued CU-E continuation.

**Consequences:** TaskRunner passes the exact Operation ID and validated feedback digest. RequestWorker rejects missing, malformed, mismatched, or non-Computer-Use claims before task creation. Normal submissions (`already_queued=False`) retain their existing behavior. This does not resolve ambiguous queue acceptance or promise exactly-once Provider execution.

**Status:** Source and regression code committed; tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.

## ADR-080 amendment — startup recovery must validate existing feedback claims (2026-11-30)

**Decision:** Startup recovery MUST route every durable feedback candidate, including Requests that already contain a feedback Operation ID claim, through `TaskRunner.resume_computer_use_feedback`. Recovery MUST NOT classify a claim as `already_dispatched` from Operation ID alone.

**Context:** The startup scanner contained a shortcut that incremented `already_dispatched` when the persisted Operation ID matched, bypassing the exact digest, claim-state and Request-lifecycle checks added to the central resume path.

**Rationale:** There must be one authoritative duplicate-claim validator. Startup and live feedback recovery must enforce the same durable identity and lifecycle conditions.

**Consequences:** Exact claims are counted as already dispatched only after central validation confirms Operation ID, validated feedback digest, `computer_use_feedback_state=queued`, and Request status `queued` or `running`. Inconsistent claims are rejected fail-closed and cannot cause another Provider submission. At-most-once semantics remain; exactly-once Provider execution is not claimed.

**Status:** Source and regression code committed; tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.

## ADR-080 amendment — exact feedback-dispatch claim identity (2026-11-30)

**Decision:** A concurrent duplicate feedback-dispatch attempt may be classified as already dispatched only when the durable Request claim matches the exact Operation ID and validated feedback digest, carries `computer_use_feedback_state=queued`, and the Request lifecycle is `queued` or `running`. An Operation-ID-only match is not sufficient.

**Context:** TaskRunner previously treated any persisted claim with the same Operation ID as proof of successful dispatch, even if its digest or lifecycle metadata disagreed with the durable Session feedback event.

**Rationale:** Bind the at-most-once acknowledgement to the complete durable feedback identity and an admissible dispatch lifecycle. Fail closed on inconsistent claims without attempting a second Provider submission.

**Consequences:** Exact concurrent duplicates remain idempotent. Same-Operation claims with a different digest or invalid state return `feedback_dispatch_claim_mismatch`. This does not resolve ambiguous queue acceptance or claim exactly-once Provider execution.

**Status:** Source and regression code committed; validation NOT RUN by explicit request. CU-E remains PARTIAL.

## ADR-080 amendment — terminal expired Session feedback closure (2026-11-30)

**Decision:** A Session already marked `expired` may participate in Request expiry closure only when the exact durable Operation feedback event is present and its typed projection/digest validates. Deadline time is sampled after validation.

**Context:** Session expiry may be durably recorded after a verified Operation outcome but before the Request lifecycle is terminalized. Rejecting the terminal Session status before examining the durable event can strand the parent Request.

**Rationale:** The durable feedback event remains the sole Operation-outcome evidence. The existing identity, idle-slot, cancellation and admitted-Action fences continue to prevent expiry handling from erasing an in-flight side effect.

**Consequences:** A verified expired Session can close its idle parent Request through the existing terminal callback. Missing/invalid feedback, active Operation/Tool/iteration state, cancellation or an admitted Action remains fail-closed. No Provider continuation or side-effect replay is introduced.

**Status:** Source and regression code committed; validation NOT RUN by explicit request. CU-E remains PARTIAL.

## ADR-080 amendment — durable feedback proof before expiry terminalization (2026-11-30)

**Decision:** An expired feedback continuation may terminalize its parent Request only after TaskRunner locates the exact durable feedback-bearing Session event for the requested Operation and validates the event's typed projection/digest. Immutable Request/Session identity, idle lifecycle slots, non-cancellation and absence of an admitted Action remain mandatory.

**Context:** Expiry handling originally preceded durable feedback-event lookup. That ordering could allow an expired Request to be terminalized by a resume call that did not prove the requested Operation had a durable terminal feedback event.

**Rationale:** Deadline cleanup must not become an alternate authority for Operation completion. The Session event ledger remains the evidence source; expiry changes only the lifecycle of a verified, idle continuation.

**Consequences:** Missing/invalid feedback cannot release the Request Operation scope or terminalize the Request. For a verified expired continuation, TaskRunner releases the exact scope and fails the Request with `computer_use_feedback_deadline_elapsed`; existing terminal cleanup reconciles the Session. Active/unknown Operation or Action state remains fail-closed. No Provider turn or side effect is replayed.

**Status:** Source and regression code committed; validation NOT RUN by explicit request. CU-E remains PARTIAL.

## ADR-080 amendment — expired feedback continuation lifecycle (2026-11-30)

**Decision:** When a feedback continuation is past its Request or Session deadline, terminalize the parent Request only after verifying immutable Request/Session identity, idle Session slots, no cancellation, and no admitted Action. Release only the exact terminal Operation scope before failing the Request.

**Context:** Previously, the resume path returned `feedback_deadline_elapsed` while leaving the parent Request in `awaiting_computer_use`, so an expired idle continuation could remain non-terminal indefinitely.

**Rationale:** The Request terminal callback already owns cross-store Session reconciliation. Reusing it keeps terminal state and Session cleanup consistent, while the active-operation and execution-admission fences prevent expiry handling from erasing an unknown native side effect.

**Consequences:** An expired idle continuation becomes a failed Request with reason `computer_use_feedback_deadline_elapsed`; the terminal callback reconciles the Session. Active/unknown Operation state is not terminalized by this path. No Provider turn, Action or Operation is replayed.

**Status:** Source and regression code committed; validation NOT RUN by explicit request. CU-E remains PARTIAL.

## ADR-080 amendment — ambiguous feedback queue submission (2026-11-30)

**Decision:** Treat an exception from RequestWorker feedback submission as an ambiguous queue-acceptance outcome. Preserve the durable Request feedback claim and do not clear it or retry the same feedback automatically. Only an explicit negative submission result may release the preparation claim.

**Context:** The Session terminal event and Request feedback claim are durable, while queue acceptance is an in-process boundary. An exception alone cannot prove that no Provider turn was accepted.

**Rationale:** Clearing the claim on an ambiguous exception could create duplicate Provider turns. Preserving it maintains the existing bounded at-most-once policy and fail-closed restart behavior.

**Consequences:** An ambiguous submission can leave a Request claimed without a continuation; recovery does not replay it. This is intentionally not an exactly-once or guaranteed-delivery mechanism. No Action/Operation replay authority is added.

**Status:** Source and regression code committed; validation NOT RUN by explicit request. CU-E remains PARTIAL.

## ADR-080 amendment — CU-E durable feedback startup recovery (2026-11-30)

**Decision:** Recover an unclaimed feedback continuation only from the latest durable feedback-bearing Session event associated with a persisted Request that remains in `awaiting_computer_use`. Startup delegates to the existing TaskRunner resume path, which revalidates the immutable Request/Session binding, feedback digest, deadline, cancellation state and idle lifecycle slots. Request Operation scope release is idempotent so the crash window between durable Session event commit and Request-scope release can be repaired.

**Context:** The Session event ledger and Request store are durable independently. A process can stop after the Session records an OperationVerified/Reconciled event or a rejected ApprovalDecided event but before the API route releases the Request Operation scope and submits feedback to RequestWorker.

**Rationale:** Use the Session event as the durable outcome evidence and the existing Request feedback claim as the at-most-once dispatch fence. Do not introduce a second outbox or a new replay authority for Actions/Operations.

**Consequences:** Startup scans only non-terminal `awaiting_computer_use` Requests and uses the latest eligible event. A matching persisted feedback claim suppresses duplicate dispatch. A crash after a claim is persisted but before queue submission may leave the continuation undispatched; a Request interrupted after queue acceptance remains subject to existing fail-closed restart recovery. Exactly-once Provider execution is not claimed.

**Status:** Source implementation and regression source committed; validation NOT RUN by explicit request. CU-E remains PARTIAL.

## ADR-125 — Authoritative MLX-Gen Image-Generation Progress in Chat (2026-11-30)

**Decision:** Use the selected FLUX model's MLX-Gen 0.38.0 `--json-events` runtime events as the sole source of image-generation/edit percentage. Prefer `progress`; when omitted, derive the fraction from runtime `step / total_steps`. Backend consumes JSONL incrementally, stores bounded in-memory progress scoped to exact request and conversation IDs, and exposes an authenticated read endpoint. Desktop immediately reads then polls the active request at 350 ms and renders the blue dot-matrix reference aligned to conversation direction (RTL right / LTR left). The wave must visibly animate. Progress is monotonic, capped at 99 until transient asset registration succeeds, and reaches 100 only after success; elapsed-time simulation is prohibited.

**Context:** Ordinary Chat previously exposed only a coarse stage label during a long local image generation/edit request. The pinned runtime already provides machine-readable step-based progress, but the adapter consumed stdout only after process completion.

**Rationale:** Reuse the public runtime contract without changing the existing generation/edit POST or transient asset lifecycle. Request/conversation scoping avoids cross-conversation disclosure; bounded in-memory state and polling avoid a new task queue or streaming-response protocol.

**Consequences:** Numeric progress may pause during decode/save/asset registration when the runtime emits no denoise-step events. Desktop performs one authenticated local GET every 350 ms while active. Progress is transient and never enters conversation history. Polling is cancelled on terminal paths and disposal.

**Status:** Accepted; source and regression tests committed. Developer-local Backend/Flutter validation and macOS visual acceptance remain pending. Full decision: `docs/architecture/ADR-125-mlxgen-image-generation-progress.md`; normative UI/API contract: `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`.

---

## ADR-124 — Model-Agnostic Video Generation Runtime and Chat Integration (2026-11-29)

**Decision:** Define video generation as a model-agnostic local capability. Resolve exact model/revision, architecture, operation mode, artifact manifest, source-specific Runtime adapter and host target; never infer execution from catalog metadata or filenames. Reuse the existing managed Runtime registry, consent, provisioning, activation and rollback lifecycles. Keep adapter implementation and provisioning separated under ADR-123. Use typed video dispatch, explicit per-conversation model selection, and a video-specific Chat asset lifecycle. Initial Runtime audit candidates are Diffusers, ComfyUI and stable-diffusion.cpp; no common installability or macOS support is assumed. Video Generation remains unavailable in Chat until exact model/runtime/mode readiness and end-to-end dispatch are verified.

**Context:** Existing source has a narrow CogVideoX T2V adapter on pre-provisioned Linux x86_64 CUDA, a ComfyUI T2I adapter, and a stable-diffusion.cpp GGUF/video catalog declaration without managed installation/accepted video driver. The Chat asset contract is image-only.

**Rationale:** Separate model capability, model package completeness, Runtime installation, activation, model readiness, generation and Chat asset persistence. This prevents Wan-only coupling, unsafe implicit routing and catalog-based execution claims.

**Consequences:** The initial engines are subject to an official-source/dependency/host audit. Each exact model/mode is independently gated; unsupported modes and platforms fail closed. Local developer validation is the acceptance evidence.

**Status:** Accepted; partial implementation. Diffusers now has a standalone signed-package review and Python wheelhouse manifest-drafting path for Linux x86_64 CUDA; no release artifact is admitted, and activation/video Chat delivery remain open. Normative contract: `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`; tasks: `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`; full decision: `docs/architecture/ADR-124-video-generation-runtime-chat.md`.

---

**VG-01 Diffusers provisioning decision (2026-11-29):** The initial Diffusers Runtime is a signed Manifest v2 CPython wheelhouse package for `linux/x86_64/cuda/generic`, matching the current CogVideoX adapter. It reuses the existing consent, offline installer and inactive Registry lifecycle; no unrestricted pip resolver or parallel installer is introduced. Backend review also requires the exact CPython minor and host-compatible wheel tags. The host selects CUDA only after the fixed-path, root-owned NVIDIA driver probe reports device name, VRAM and driver version. A complete pinned CUDA wheelhouse, source/provenance/license review, signed probes and release trust inputs are required before any candidate is installable. Signed Python package ceilings are 2 GiB per wheel, 6 GiB aggregate and 8 GiB installed size. See ADR-124, the Runtime Package Installation Contract and VG-01 roadmap.

**VG-01 architecture clarification — hardware-family-agnostic installation (2026-11-29):** Runtime installers must not be bound to the developer's current device generation (for example M4-only). Each engine has a versioned, evidence-based host compatibility matrix; the generic resolver selects the exact supported engine build and pinned dependency closure from OS/version, CPU architecture, ABI and accelerator/backend. On macOS, all generations/architectures actually supported by the exact upstream dependency stack (such as supported M1/M2/M3/M4 Apple Silicon targets, and Intel only where still supported) use the same generic installation path. This is not a universal-support claim: unknown/unsupported tuples fail closed. Hardware discovery informs compatibility only and never bypasses provenance, review, consent, verification or managed Runtime lifecycle. See ADR-124 and the Video Generation Runtime and Chat Contract, section 3.2.

## ADR-123 — Two-Phase Runtime Adapter and Provisioning Boundary (2026-11-27)

**Decision:** Split native inference-adapter implementation (Phase I) from Runtime acquisition and installation (Phase II). Phase I owns the shared registry/lifecycle, source-specific inference drivers, explicit task/format/host support, health/readiness, bounded deadlines, cancellation and fail-closed classification. Phase I must not download, extract, install, provision, activate or roll back Runtime artifacts. Phase II owns official-source candidate resolution, consent, provenance/artifact verification, dependency closure, managed installation, Registry publication, activation, rollback and recovery.

**Context:** The previous roadmap combined inference-driver work with Runtime acquisition and Desktop installation. The 30-entry catalog contains heterogeneous engines, libraries, frameworks, serving systems and training/orchestration projects; catalog presence is not proof of executable local inference or installability.

**Rationale:** Driver implementation and provisioning are independently deliverable and independently testable. This prevents adapter registration from causing network/filesystem mutation and prevents installation state from being confused with inference support.

**Consequences:** The existing registry remains authoritative. Five source-specific drivers currently exist (llama.cpp-cli, Ollama, whisper.cpp, MLX-LM and OpenVINO); 25 declarations remain fail-closed with adapter_state=deferred and ADAPTER_NOT_IMPLEMENTED. Existing acquisition/provenance/installer code is preserved as Phase-II infrastructure. UI/cards/catalog remain unchanged. Adapter support, installability, installed state, activation, health and model readiness are separate.

**Status:** Accepted; Phase I implementation is in progress. See `docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md`.

---

## ADR-122 — Typed provenance boundary for direct upstream Runtime downloads (2026-11-26; SOURCE COMMITTED; UNIT TESTS PASS; RUFF RECHECK PENDING)

**Context:** ADR-120 introduced direct acquisition for exact allowlisted upstream release assets. The download result included repository, release tag, asset, target and digest fields as an untyped dictionary. The existing managed Registry and consent/installer path remain bound to signed Manifest v2 identity; a local SHA-256 or GitHub release digest is not a MYAGENT signature.

**Decision:** Introduce a frozen, validated `UpstreamRuntimeProvenance` value object for successfully downloaded direct-upstream artifacts. It binds exact allowlisted repository, release tag/URL, asset name/URL, supported target, byte size, publisher-declared SHA-256 (when present), locally computed artifact SHA-256, digest status and a deterministic fingerprint. The object reports `upstream_release_metadata_only` and is always non-installable. A missing publisher digest remains `not_provided`; a matching publisher-declared digest is described only as digest verification, not publisher signature/authentication.

This provenance object is deliberately not a `RuntimeRecord`, signed Manifest v2 candidate, consent identity or installer input. It does not populate manifest sequence/digest/fingerprint fields and does not mutate Registry state. The release tag is a source selector, not a cryptographically immutable release ID; the fingerprint binds the observed metadata and downloaded bytes but does not make the upstream publisher trusted.

The provenance factory independently opens the downloaded file without following a final-component symlink where the platform supports `O_NOFOLLOW`, checks that the opened object is a regular file of the declared size, and recomputes SHA-256 from the bytes before constructing the value object. The download result's reported digest is not trusted as the sole evidence.

**Consequences:** Downstream review/consent work must consume this typed provenance explicitly, display its trust limitations, re-resolve the exact upstream release/asset immediately before approval, and keep direct-upstream provenance separate from signed-manifest identity. No installation, extraction, activation or readiness is authorized by this decision.

**Status:** source committed; focused local validation pending.

---

## ADR-121 implementation status update — Ollama driver (2026-11-26; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing managed adapter registry now includes the source-specific Ollama driver in addition to llama.cpp-cli. Ollama runs as a MYAGENT-owned local process, not as an arbitrary HTTP provider: the trusted active Runtime executable is invoked with fixed `serve` argv, a filtered environment, a loopback-only dynamic port, bounded readiness probe, request concurrency and shutdown cleanup. Managed generation requires an exact active Ollama Runtime, exact host match and Runtime execution lease. The model identifier is a validated Ollama tag; the driver checks the local installed-model inventory and rejects cloud tags without pulling models.

Host support declared: macOS 14+ arm64 (CPU/Metal) or x86_64 (CPU), and Windows 10 22H2+ x86_64 (CPU). The release composition must select `MYAGENT_PRIMARY_RUNTIME_ID=ollama` before startup; default remains `llama.cpp-cli`. Vision, embeddings, package acquisition/installation and real inference acceptance remain open. No install or download is performed in this implementation batch.

## ADR-121 — Native adapter architecture for the 30 bundled inference projects (2026-11-26; ACCEPTED ARCHITECTURE; OLLAMA DRIVER SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Context:** The Desktop catalog contains 30 upstream project identities; llama.cpp and Ollama now map to source-specific managed inference drivers, while 28 remaining projects are declarations only. The entries are heterogeneous (native runtimes, libraries, frameworks, speech/media pipelines, workflow/serving/distributed systems), and catalog tasks include training. The user target is Windows and macOS with native local execution; that target does not prove that every upstream project supports both platforms or every host backend.

**Decision:** Keep the catalog as identity/presentation metadata only. Use explicit app-owned adapters per runtime identity, extending the existing `ManagedRuntimeInferenceAdapterRegistry`; do not create a parallel registry or infer executable behavior from catalog metadata. Native execution is a MYAGENT-owned local process with a fixed argument contract or a trusted in-process library. Remote providers/arbitrary HTTP endpoints and catalog-supplied commands are out of scope. Each adapter declares exact OS/architecture/ABI/backend, formats, inference tasks, version/dependency/resource requirements, health, bounded execution, cancellation and stable errors. Windows and macOS support are independently gated per runtime; unsupported host combinations fail closed. Training-only tasks are not exposed as inference. Frameworks, workflow systems and serving/distributed projects require a concrete local inference path before registration. Preserve the existing managed Runtime lifecycle and both accepted provenance routes: signed Manifest v2 and ADR-120 exact official-upstream candidates. Keep source/digest provenance, consent, install, activation, rollback and readiness separate; never fabricate a signature.

**Consequences:** Thirty catalog entries do not imply thirty universally installable or cross-platform executables. Each card must report adapter, compatibility, installation, activation and readiness independently. The current `supports/generate` protocol is the compatibility baseline and must be versioned/evolved to cover inspection/resolution, host compatibility, health, bounded execution, cancellation and structured failures. Existing llama.cpp behavior remains compatible.

**Delivery:** Batch 1 establishes the adapter contract and registry composition; later batches add verified CPU, speech/media, accelerator and framework/local-serving adapters, followed by Desktop integration and developer-local Windows/macOS acceptance. No adapter is accepted without real local execution evidence.

**Contract:** `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`. Full decision and implementation boundaries: `docs/architecture/ADR-121-native-inference-adapter-architecture.md`.

**Status:** Architecture accepted; first host-target registry slice source-committed; local validation and remaining Batch 1 work pending.

---
## ADR-119 — Host-mediated Runtime Extension Model Adapter ABI (2026-11-25; ACCEPTED DESIGN; IMPLEMENTATION PENDING)

**Context:** The signed `inference.model_adapter` declaration and consent exist, but no executable managed adapter is registered. The existing managed generation route selects an exact active Runtime candidate and an app-owned inference driver. The no-import Wasmtime sandbox cannot access model files or launch native processes.

**Decision:** Treat a model-adapter Extension only as a bounded two-phase `prepare` / `finalize` prompt-response transform around an existing trusted app-owned `ManagedRuntimeInferenceAdapter`. Reuse the current no-import WASM ABI with separate fresh instances; do not add host imports, WASI, filesystem, network, process or environment access. The trusted driver alone owns model paths, executable access, option validation, process lifecycle, cancellation and native resource limits. A signed Extension cannot add an otherwise unsupported Runtime engine.

Use a separate typed model-adapter binding, distinct from custom-protocol dispatch. Bind to the exact active Runtime candidate tuple including `candidate_fingerprint`, plus exact Extension identity/digest, ABI, model format and task. Revalidate package signature/digest, durable consent/revocation and active Runtime identity before prepare, native driver execution and finalize. Hold an execution lease or equivalent activation synchronization for the request. The Extension may transform only prompt, bounded driver-approved options and final response text; all execution and identity metadata remain host-owned.

**Consequences:** No arbitrary engine execution or new host authority is granted. The next code batch must add typed binding, two-phase dispatcher/registry composition and `generate-managed` integration with request-wide deadline/cancellation and activation-race coverage. Existing `inference.custom_protocol` behavior remains independent.

**Contract:** `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`; full decision and acceptance criteria: `docs/architecture/ADR-119-runtime-extension-model-adapter-abi.md`.

**Status:** Design only; production implementation and developer-local validation pending.

---

## ADR-117 — Bind Runtime consent to the exact model source and signed candidate (2026-11-24; SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Context:** T3 resolves an exact model source selector against Unified Model Inventory and returns compatibility facts from the current signed Manifest v2 catalog. The existing consent review route was still scoped to the legacy managed-GGUF inventory. Even after source-aware review is added, a short-lived candidate review must not be replayed against a different model source, source revision, task, or a newer signed Manifest that happens to contain a candidate with the same runtime/version/target/fingerprint.

**Decision:**
1. Extend the existing authenticated `POST /api/v1/native-inference/runtime-consent/review` with the canonical source selector (`source_kind`, source `model_id`, optional immutable `revision`, optional package-relative `artifact_id`, optional canonical `task`). Keep the legacy `model_id + task` route backward-compatible.
2. Delegate source resolution, approved-root artifact inspection, signed model-profile matching, measured host-target matching and adapter/installability determination to the existing T3 compatibility API implementation. Do not create a second model selector/resolver and do not accept client paths, package metadata, URLs, digests or target claims.
3. Create a consent review only when a compatibility candidate is explicitly `installable=true` and `inference_adapter_available=true`, and its exact `(manifest_sequence, manifest_sha256, runtime_id, version, target, candidate_fingerprint)` matches a current `RuntimeConsentReview` from the trusted catalog provider.
4. Echo the selected source identity to Desktop and retain the exact source identity and task inside the server-owned, short-lived, one-use review session. Desktop verifies the echoed selector and binds its approval affordance to the complete selector tuple.
5. On an Approve decision, re-resolve the source selector and require the same source identity and exact signed Manifest/candidate tuple to remain installable and adapter-backed before the durable one-time consent decision is consumed. Source removal, task conflict, revision/artifact drift, candidate/Manifest drift or loss of adapter/installability returns `review_required` and starts no install operation. Decline/Defer remain non-installing decisions and do not require model compatibility revalidation.
6. Preserve the existing provider-owned signed Manifest v2 trust/replay, dependency-closure, signed review metadata/probe-policy, one-time consent, install-operation and inactive Registry publication boundaries. Activation and readiness remain separate.
7. Do not promote unsigned Runtime Extension discovery records or Homebrew system-managed results into UMRP candidates. The Extension bridge still requires exact-byte publisher signature verification plus a separately trust-verified Manifest v2 closure; Ollama daemon-owned model payloads remain outside managed UMRP installation.

**Rationale:** The candidate is not merely a runtime/version label. Its signed manifest sequence/digest, host target, immutable package/dependency closure and fingerprint are the authorization identity. Binding the review session to the exact model source prevents stale or cross-source consent while reusing the single existing trust and installer pipeline.

**Consequences:** Source-aware model-specific review now produces only exact signed candidate sessions. Approval repeats compatibility/source validation before consuming consent and then uses the existing fresh Manifest v2/replay/candidate revalidation. The default Release acquisition/descriptor trust inputs remain empty, so this source implementation does not claim a real installable Release candidate or a successful real installation. Local Backend/Desktop validation is pending.

**Contracts:** `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`, `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`.

---
## ADR-116 — Source-aware compatibility-backed Runtime recommendation (2026-11-24; SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Context:** T1/T2 provide a source-aware Unified Model Inventory and Downloaded Models → Runtime Discovery handoff. The existing compatibility endpoint was scoped to the legacy managed-model list, so a recommendation could not be bound to the exact Hugging Face/Ollama/local-file source identity. A recommendation must not trust a Desktop path or metadata claim, nor collapse compatibility into installability or readiness.

**Decision:**
1. Extend the authenticated model-runtime compatibility request with optional exact source identity fields: source kind, canonical source model ID, immutable/provider revision and package-relative artifact ID. Preserve the legacy managed-model request for backward compatibility.
2. Re-resolve source-aware requests against the Backend Unified Model Inventory and require exactly one matching source selector. Reject stale and ambiguous identities; never accept a client filesystem path or client-supplied architecture/format.
3. For managed Hugging Face/local-file artifacts, inspect only the server-owned managed path through the existing approved-root, bounded format-inspection boundary. Task is canonical source metadata or explicit input for local files; never infer it.
4. Build runtime profiles only from the freshly verified signed Manifest v2 catalog and compare them with measured host OS, CPU architecture, backend and ABI plus inspected model format, architecture, task and required capabilities.
5. Expose four recommendation outcomes: compatible, incompatible, unknown and requirements-incomplete. An empty signed compatibility-profile set is unknown (`NO_RUNTIME_CANDIDATES`); incompatible requires at least one declared profile and zero exact matches. A compatible profile is not an install decision. Registered adapter availability, signed candidate review metadata, dependency closure, signed probe policy, installation, activation and readiness remain separate facts/gates.
6. Return unknown for Ollama daemon-owned payloads in the UMRP managed-runtime recommendation path; do not synthesize a managed file path or claim a signed managed runtime can consume the daemon payload.
7. Desktop must preserve the same source identity in compatibility requests, display the explicit outcome/reason and keep candidate review/install disabled unless an exact installable signed candidate is returned.

**Rationale:** Source-aware matching prevents cross-provider identity collisions and stale-model recommendations. Signed profiles and measured host target provide the only accepted runtime capability evidence; unknown and incomplete states fail closed. Keeping lifecycle gates separate prevents a compatibility match from becoming a trust/install/readiness claim.

**Consequences:** The compatibility endpoint now supports source-aware Downloaded Models handoff while retaining the legacy request. Ollama remains outside managed UMRP model compatibility and reports unknown. The resolver still returns all matching profiles without inventing a best-runtime ranking. Local validation is pending; this ADR is source-implemented, not validation-accepted.

**Contracts:** `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`.

---

## ADR-115 — Source-aware Unified Model Inventory across Hugging Face and Ollama (2026-11-24; SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Context:** Local AI Setup exposed managed Hugging Face/local model artifacts through `GET /models` and models already present in the local Ollama daemon through a separate `GET /ollama/models`. The two inventories used different record shapes and model identity rules. The compatibility lookup consumed only the managed inventory, while Ollama model storage remained outside the managed model store. Treating source identity as storage identity would misrepresent Ollama models as managed files and could collide model IDs across providers.

**Decision:**
1. Add an additive canonical read-only inventory contract and `GET /api/v1/native-inference/models/inventory` while preserving the existing endpoints for backward compatibility.
2. Keep `source.kind` and `storage.kind` independent. Hugging Face model identity is pinned to repository + immutable Hub revision and, for per-artifact rows, package-relative artifact identity. Ollama identity is the exact daemon model name/tag and may include a syntactically valid provider-reported SHA-256 digest.
3. Keep Ollama payload ownership in the external loopback daemon; do not synthesize a managed filesystem path or UMRP installation record.
4. Preserve unknown format, architecture and task values. A single source-declared Hugging Face architecture may be surfaced; ambiguous architecture lists remain unknown. Ollama family metadata is descriptive and is not architecture or task evidence.
5. Report provider availability independently. An Ollama outage must not suppress valid managed inventory entries.
6. Inventory presence and source trust tier are not inspection, compatibility, installability, installation, activation, generation or readiness evidence. The inventory endpoint remains read-only and reports generation/readiness as false.
7. Migrate model handoff and Compatibility consumers to source-aware identity in the subsequent T2/T3 work; do not make the additive T1 endpoint silently change existing caller contracts.

**Rationale:** A common contract should normalize identity and metadata while preserving provider ownership and security/lifecycle boundaries. It should make both sources consumable without conflating a daemon-managed model with a local file or treating metadata discovery as execution readiness.

**Consequences:** Desktop and Compatibility consumers are not migrated by T1. Legacy files without pinned Hugging Face provenance remain `local_file`. Ollama models are visible in the unified inventory but are not thereby eligible for managed runtime installation or inference through a managed adapter. The contract is documented in `docs/protocols/UNIFIED_MODEL_INVENTORY_CONTRACT.md`.

**Status:** Source committed on `main`; developer-local Ruff, focused tests, compileall and `git diff --check` pending.

---

## ADR-110 — Add source-specific official Runtime installation adapters (2026-11-24; SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Context:** Universal Runtime Discovery identifies official upstream Runtime projects, but discovery records were non-installable and the UMRMP signed Manifest v2 installer cannot consume Homebrew formula records. The product needs in-app installation from official sources without accepting arbitrary client-supplied URLs, commands, or package identities.

**Decision:**
1. Introduce source-specific installation adapters that accept only app-owned stable runtime IDs and re-resolve the upstream package identity from the official source before installation.
2. First adapter: macOS Homebrew core for the exact allowlisted formula IDs `homebrew:llama.cpp`, `homebrew:ollama`, `homebrew:whisper-cpp`, and `homebrew:openvino`.
3. Require an explicit Desktop confirmation. Backend accepts only the stable runtime ID and a literal consent flag; formula names, URLs, paths, commands and digests are never client inputs.
4. Revalidate the exact formula name, `homebrew/core` tap, stable version, and enabled/non-deprecated state through the official Formula API. Invoke only the known local Homebrew executable using an argument vector and `shell=False`; Homebrew owns bottle integrity and dependency handling.
5. This first adapter is system-managed and separate from UMRMP. Its result must not be reported as registered in MYAGENT's managed Runtime Registry, active, inference-ready, or compatible with a particular model. Those states require the existing adapter, activation, probe and model-readiness evidence.
6. Do not infer that GitHub release checksums, project names or arbitrary repository assets authorize execution. Other sources/platforms require their own adapters and trust contracts.

**Rationale:** A trusted package manager is a source-specific installer with its own package verification and dependency semantics. It is safer and more accurate to expose that capability as system-managed installation than to forge UMRMP signed-manifest fields or claim managed readiness.

**Consequences:** The first implementation enables in-app Homebrew installation on macOS only, when Homebrew is already installed. Windows, Linux, direct GitHub release archives, managed Runtime registration/activation and inference readiness remain open. Homebrew formula installation may execute upstream formula steps; this is disclosed in the Desktop confirmation and occurs only after explicit user approval.

**Status:** Source committed on main; developer-local Backend and Desktop validation pending.

**Protocol:** docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md.

---

## ADR-109 — Separate Universal Runtime Discovery from Trusted Runtime Installation (2026-11-23; SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Context:** The existing UMRMP candidate provider discovers only packages in the release-owned signed Runtime Manifest v2 catalog. That is an installation trust boundary, not a universal Runtime search engine. The Desktop search field previously filtered the already-loaded model compatibility candidates and therefore could not discover upstream engines. Model task metadata can also be unknown even when the user still needs to browse available Runtime projects.

**Decision:**
1. Add a separate authenticated, read-only Runtime Discovery API. It must not mutate model/runtime storage, fetch install artifacts, create consent sessions, publish registry records or execute binaries.
2. Resolve the supplied model ID against the Backend managed inventory. Never accept a Desktop-supplied filesystem path or treat client-supplied architecture/task as trusted metadata. Return only bounded model context from the Backend inventory and bounded metadata inspection.
3. Runtime discovery must proceed when model task metadata is unknown. In that state, report compatibility as not assessed; do not infer a task from model name, filename, quantization, architecture or repository slug.
4. Current upstream discovery sources are GitHub public repository search, exact app-owned official GitHub repository identities, and the official Homebrew Formula API for explicitly allowlisted Runtime formulae. Public GitHub results outside the exact upstream allowlist remain visible as unverified.
5. Hugging Face Hub and Ollama Library are model catalogs. They may supply model metadata or model packages through their own model workflows, but must not be presented as universal Runtime binary registries. Ollama itself is discovered as a Runtime project through its official repository and Homebrew formula.
6. Every upstream result is non-installable by default. An official repository/formula identity is not proof that an exact release artifact is signed, host-compatible, dependency-closed or safe to execute.
7. Runtime installation remains exclusively behind an app-owned installer adapter and the existing signed immutable Manifest v2 trust, endpoint allowlist, dependency closure, digest/signature, replay, probe-policy and explicit-consent gates. No arbitrary shell script, curl-pipe-shell command, repository workflow or package-manager post-install script may be executed merely because a search result was found.
8. Discovery source failures and rate limits are reported independently. A failure in GitHub public search must not hide exact allowlisted official projects or successful Homebrew results.

**Rationale:** Discovery and installation have different trust requirements. A broad search surface can make upstream engines discoverable without granting arbitrary public repositories execution authority. Separating model-task uncertainty from source discovery prevents missing task metadata from blocking browsing while preserving conservative compatibility and installation decisions.

**Consequences:** The first source implementation provides GitHub search and a bounded Homebrew formula allowlist. It does not yet implement a generic adapter for every package distribution, a Hugging Face Runtime registry, an Ollama model-library-as-runtime shortcut, or installation of untrusted community results. New sources require explicit source contracts and bounded adapters; new install methods require separate installer/security acceptance.

**Status:** Source implementation committed on main; local Backend/Flutter validation pending. Universal upstream discovery is partial, and universal Runtime installation remains OPEN.

**Protocol:** docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md.

---

## ADR-108 — Independent Model and Runtime Storage Roots (2026-11-23; SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Context:** Managed Inference previously derived both `model_root` and `runtime_root` as children of one `app_state_root`. This coupled model capacity/location to Runtime installation and made Runtime placement impossible to change independently. Application state (including replay checkpoints, consent decisions and Runtime registry metadata) must remain distinct from both payload stores.

**Decision:**
1. Keep `app_state_root` as the application-owned state and security boundary. It continues to own registry, replay, consent and transaction metadata.
2. Persist independent absolute `model_root` and `runtime_root` locations in the existing per-user `storage.json` configuration. Missing keys preserve legacy defaults under `app_state_root`.
3. Model and Runtime path changes affect future operations only. They do not move, delete, overwrite or migrate existing files.
4. Runtime package directories and active pointers live under `runtime_root`; the registry, replay checkpoint and installation transaction locks remain under `app_state_root`.
5. A configured Runtime root may be outside `app_state_root`; the installer validates it as an independent absolute directory and retains symlink/type/permission checks.
6. The Desktop exposes Model Storage on its existing page and Runtime Storage under System & Inference Engines. Debug and Release resolve the same persisted storage configuration; release trust/acquisition configuration remains independent.

**Consequences:** Storage configuration is backward-compatible with the legacy `app_state_root` document. Runtime root resolution no longer relies on a fixed launcher-injected child path. A storage-path update is not a migration and does not make pre-existing files in the new location automatically discoverable unless they satisfy the existing inventory/registry contracts.

**Status:** Accepted. Source implementation is committed; developer-local Backend/Flutter validation and macOS sandboxed external-volume acceptance are pending.

---

## ADR-106 — Separate UMRMP Batch 06 Debug Acceptance from Production Probe Isolation Readiness (2026-11-22; DECISION RECORDED; IMPLEMENTATION / ACCEPTANCE OPEN)

**Context:** UMRMP defines Batch 06 as Runtime Health Check, Capability Probe, Atomic Activation, Active Runtime Pointer, Rollback and Runtime Recovery. The current implementation deliberately keeps these lifecycle operations separate from model inference readiness (ADR-066). ADR-104 correctly records that Darwin does not provide a reliable hard per-process memory ceiling through the currently used POSIX resource-limit APIs. However, treating this production-hardening limitation as an intrinsic UMRMP Batch 06 output conflates runtime lifecycle acceptance with production security/release readiness. The developer workflow is currently source/debug execution and does not require building or signing the Desktop application.

**Decision:**
1. Preserve the UMRMP Batch 06 contract and its six outputs unchanged. Batch 06 may be accepted against a real, explicitly enabled Debug Runtime environment without requiring a built or signed Desktop app bundle.
2. Debug acceptance must use an isolated Development Trust Domain, a public trust configuration, signed manifests and signed Runtime artifacts, exact artifact hashes, candidate-bound probe policies, and an explicitly provisioned sequence-zero replay checkpoint. Development signing private keys must remain outside the repository and outside packaged application resources.
3. Debug acceptance must exercise the actual Batch 05-installed Runtime dependency closure through the existing Health and Capability Probe path, atomic active-pointer publication, exact rollback restoration, and recovery from a fresh Backend process. Unit fixtures alone are not acceptance evidence.
4. Debug mode is not a bypass: signature, freshness, replay, candidate identity, dependency-closure, hash, path-containment, probe-policy, timeout, output, concurrency and process-supervision checks remain enforced. Missing or invalid Development Trust / replay / probe inputs fail closed. Debug trust must not be accepted as Production trust.
5. ADR-104 remains in force for production readiness: macOS hard per-process memory isolation is unsupported and must not be claimed. The absence of that production control is tracked as a separate release/security gate, not as a reason to redefine or indefinitely block the six UMRMP Batch 06 lifecycle outputs. This decision does not authorize untrusted third-party Runtime code in Debug or Production.
6. Windows-native Job Object execution and aggregate-memory acceptance remain a separate platform follow-up; macOS skipped tests are not Windows acceptance.
7. Keep ADR-066 independent. A real bundled-engine inference smoke is not a UMRMP Batch 06 output and is not required to prove managed Runtime activation. Model-to-Runtime routing, Text/Image/Video integration and end-to-end model acceptance remain Batch 08 responsibilities.
8. Do not close Batch 06 until all Debug acceptance evidence in the roadmap is recorded. Do not describe the application as Production-ready while ADR-104 or other Production release gates remain open.

**Rationale:** The contract's lifecycle boundary can be validated in the developer's actual Debug execution environment using real signed development artifacts. Requiring a Desktop Release build adds a packaging dependency that the user does not currently need, while waiving memory isolation entirely would create an unsafe production claim. Separating the acceptance domains preserves both the UMRMP lifecycle contract and an honest production security boundary.

**Consequences:** The Release-only runtime_batch06_preflight.py remains a Release-input inspection tool; it must not be weakened or repurposed. A separately explicit Debug acceptance path may be added only with a Development Trust Domain and the same cryptographic / lifecycle invariants. The roadmap now distinguishes Batch 06 Debug lifecycle acceptance, Windows-native follow-up, Darwin Production memory-isolation readiness and ADR-066 inference readiness. No implementation or acceptance is claimed by this decision alone.

**Status:** Decision recorded and the separate Debug acceptance harness is implemented. The CLI/import-path slice has developer-reported focused local validation PASS; the latest validated-config snapshot-binding correction is awaiting local rerun. Debug trust/configuration, real Runtime artifact provisioning and lifecycle exercise remain OPEN. Production macOS memory isolation remains a separate unresolved release/security gate.

## ADR-102 — Durable managed-runtime registry publication and ambiguous commit recovery (2026-11-22; FOCUSED LOCAL VALIDATION PASS — macOS)

**Context:** The managed-runtime registry writes and fsyncs a temporary JSON file, then atomically replaces `managed-runtimes.json`. It did not fsync the application-state directory after replacement. A successful file fsync therefore did not establish persistence of the directory entry across a crash. More importantly, if a new directory-fsync step failed after replacement, the installer could treat registration as failed and delete package directories even though the visible registry might already reference them.

**Decision:**
1. On POSIX, after atomically replacing the registry file, fsync the application-state root directory before reporting publication success.
2. Capture the exact prior registry bytes before publication. If the post-replace directory fsync fails, restore the prior registry bytes through a separately fsynced temporary file and atomic replacement; if the registry did not previously exist, remove the newly published file. Fsync the directory after restoration/removal.
3. Before restoring, require the current registry bytes to still equal the payload this operation published. If the observed state changed or restoration cannot be completed and synced, fail with the stable `runtime_registry_commit_recovery_failed` error rather than overwrite an unexpected state.
4. When the installer receives this ambiguous-recovery error, preserve the newly renamed package directories and their ownership markers. The next explicit install reconciles each marker against whichever registry state survived; it must not eagerly delete possibly referenced package data.
5. Keep the Windows path unchanged in this slice. No POSIX directory-fsync guarantee is claimed for Windows.
6. Do not claim universal power-loss durability, arbitrary non-cooperating-writer safety, or durable package-tree contents/renames from this registry-entry change alone.

**Rationale:** The registry is the durable inventory authority for installed package records. Atomic replacement without parent-directory synchronization leaves a publication durability gap. An explicit rollback attempt plus retained ownership markers makes post-replace fsync failure recoverable without risking deletion of a package that may be referenced by a durable registry.

**Consequences:** `ManagedRuntimeRegistry._save()` now performs POSIX parent-directory fsync and attempts to restore the exact prior registry state on a post-replace fsync failure. If that recovery cannot be confirmed, the installer preserves committed directories and markers for later bounded reconciliation. Registry schema, record identity, activation pointer semantics, release policy, and ADR-066 inference precedence are unchanged.

**Validation:** The newer developer-reported local macOS run passed **62 pytest tests and 11 subtests** across installer, registry and activation; targeted compileall completed without reported errors; targeted Ruff returned `All checks passed!`; `git diff --check` was clean. This supersedes the earlier 59-test report for the combined registry/installer/activation scope. Exact commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`. Windows-native and filesystem-specific power-loss acceptance are not established.

**Status:** Focused local validation PASS on macOS. This is a POSIX registry-publication hardening slice, not full filesystem power-loss durability or Batch 06 acceptance.

---

## ADR-103 — POSIX runtime package-tree durability before publication (2026-11-22; FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Context:** ADR-102 makes the registry directory entry durable on POSIX, but that alone does not ensure the extracted package files and the final version-directory rename have been flushed before the registry begins referencing them. A power loss could otherwise leave a durable registry record pointing at package content or a directory entry that was not durably published.

**Decision:**
1. Before publishing a newly extracted package, re-walk its private staging tree without following links. Require directories to remain directories and files to remain regular single-link files; reject unexpected filesystem nodes.
2. On POSIX, fsync every regular file, then fsync directories bottom-up so package contents and nested directory entries are flushed before rename.
3. After staging-to-final `os.replace`, fsync both the staging parent (source-name removal) and managed runtime root (final-name publication) before registry publication.
4. If either parent-directory fsync fails after rename, preserve the final directory and its ownership marker, clear it from eager cleanup, and raise `runtime_package_publication_sync_failed`. The next explicit install reconciles the marker against the registry.
5. Windows behavior remains unchanged in this slice; no Windows package-tree or directory durability guarantee is claimed. This decision does not claim universal power-loss durability or protection against non-cooperating external writers.

**Rationale:** The package tree is the immutable payload referenced by the registry. Flushing files and directory entries before the registry transaction reduces the risk of a durable inventory pointing to content that was only present in volatile filesystem state. Retaining ownership evidence after an ambiguous rename commit avoids destructive cleanup.

**Consequences:** `RuntimeManifestV2Installer` now flushes extracted regular files and directories before POSIX publication, then flushes both sides of the rename. Post-rename sync failure is recoverable through the existing bounded explicit-install publication reconciliation. Install latency and filesystem I/O increase in proportion to package tree size; Windows behavior and packaged acceptance remain open.

**Validation:** Developer-reported focused local macOS validation passed for `tests/test_runtime_manifest_v2_installer.py`, `tests/test_runtime_registry.py` and `tests/test_runtime_activation.py`: **62 passed, 11 subtests passed in 0.52s**. The corresponding targeted `compileall`, targeted Ruff (`All checks passed!`) and `git diff --check` also passed. The installer test module includes the POSIX package-tree durability regressions. The developer supplied the command output; the assistant did not execute these commands. Exact commands/evidence: `docs/history/VALIDATION_LOG.md`.

**Status:** Focused local validation PASS on macOS (developer-reported). This does not establish Windows package-tree durability, universal filesystem power-loss guarantees, arbitrary external-writer safety, or full Batch 06 / packaged production acceptance.

---

## ADR-101 — Per-process CPU ceilings and platform-qualified memory limits for managed Runtime Probes (2026-11-22; FOCUSED LOCAL VALIDATION PASS)

**Context:** ADR-098 bounded wall-clock duration, output and concurrent probe count, and later added Windows process-tree cleanup. It did not constrain CPU time or memory consumption. A probe could therefore exhaust host resources before its wall-clock timeout. The first implementation attempted to apply RLIMIT_AS on all POSIX systems, but developer-reported macOS execution showed that Darwin rejects this operation before the probe starts.

**Decision:**
1. Apply a hard per-process CPU-time ceiling to every managed probe. The effective CPU budget is the lesser of 30 seconds and the ceiling of the signed probe timeout (minimum one CPU second), while preserving any lower inherited soft/hard limit.
2. Apply the 512 MiB per-process memory ceiling on Windows using JOB_OBJECT_LIMIT_PROCESS_MEMORY, and on POSIX systems other than Darwin using RLIMIT_AS.
3. On Darwin, do not attempt RLIMIT_AS. Darwin defines RLIMIT_AS as an alias of RLIMIT_RSS, and setrlimit is not a reliable hard address-space/memory enforcement mechanism there. Continue enforcing the CPU limit and existing wall-clock/output/concurrency/process-group controls, but explicitly treat a hard per-process memory cap as unsupported on macOS in this slice.
4. On supported POSIX systems, apply RLIMIT_CPU and RLIMIT_AS in a trusted Python standard-library bootstrap before execve of the already validated package entrypoint. Respect lower inherited limits; any failure to establish a supported limit prevents the target executable from starting.
5. On Windows, configure the suspended child’s Job Object with JOB_OBJECT_LIMIT_PROCESS_TIME and JOB_OBJECT_LIMIT_PROCESS_MEMORY in addition to kill-on-close, before resuming the child. The CPU limit is expressed in 100-nanosecond units.
6. Keep limits code-owned and bounded; do not accept CPU or memory values from Desktop/HTTP or extend the signed manifest schema in this slice.
7. These controls are not an OS sandbox and are not aggregate job/process-tree quotas. POSIX RLIMIT_AS and Windows ProcessMemoryLimit use different native accounting metrics. No macOS hard memory cap is claimed.

**Rationale:** A platform-specific unsupported primitive must not be treated as an enforced security boundary. The runner remains operational on macOS with CPU and existing process controls, while the memory-isolation gap remains explicit for a later native mechanism decision.

**Consequences:** The POSIX bootstrap always applies RLIMIT_CPU but adds RLIMIT_AS only when sys.platform is not darwin. Regression coverage verifies CPU inheritance on Darwin and address-space inheritance only where supported. Windows Job Object enforcement at the time of this ADR was per-process; its aggregate memory limit is added separately by ADR-105. No inference-routing, activation semantics, manifest schema or ADR-066 trust boundary changes.

**Validation:** Developer-reported corrected macOS local validation: `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **12 passed, 5 skipped in 2.56s**; targeted `compileall` completed without reported errors; targeted Ruff returned **`All checks passed!`**. The five skipped tests are not accepted as PASS and include Windows-native integration coverage, which still requires a Windows host.

**Status:** Focused local validation PASS on macOS for the corrected POSIX runner and cross-platform regression scope. Hard per-process memory isolation remains incomplete on macOS. Windows aggregate committed-memory configuration is now recorded in ADR-105 but still needs Windows-host acceptance. This does not establish an OS sandbox, aggregate CPU/disk/network quotas, packaged runtime acceptance or completion of Batch 06.

---


## ADR-097 addendum — reconcile ambiguous active-pointer commit failure (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

**Context:** The active pointer is the activation commit point. Its atomic replacement can succeed before the following POSIX runtime-directory fsync reports an error. Without explicit handling, activation could return an error while leaving the new pointer visible and the registry still describing the previous activation.

**Decision:**
1. Treat any RuntimeActivationError raised while publishing the active pointer as a potentially ambiguous commit, because the failure may occur after os.replace().
2. Before returning the original activation error, attempt to restore the exact pre-activation pointer (including removing the pointer when the previous state was inactive) and reconcile registry active flags from that restored pointer.
3. If restoration or registry reconciliation fails, best-effort clear all registry active flags and raise the stable runtime_activation_commit_recovery_failed error. Startup recovery remains responsible for reconciling the durable pointer and registry before lifecycle APIs are enabled.
4. Do not change the pointer-as-commit-point model, installer behavior, release policy, or ADR-066 inference routing.

**Rationale:** An activation failure must not silently leave a different runtime selected than the caller was told. Reconciliation is deterministic because the previous pointer is captured before the attempted commit and registry state is derived from the pointer.

**Consequences:** RuntimeActivationManager.activate() now handles a post-replace directory-fsync failure by restoring the previous pointer and registry state. A POSIX regression injects failure on the pointer publication directory fsync after the backup snapshot has been persisted, then verifies that the prior runtime remains active. If restoration itself fails, registry deactivation is attempted and a distinct recovery error is surfaced.

**Validation:** Developer-reported focused macOS validation passed: **46 pytest tests + 4 subtests**, targeted compileall and Ruff (`All checks passed!`). Exact commands and evidence are recorded in docs/history/VALIDATION_LOG.md.

**Status:** Focused local validation PASS for the activation/controller/composition/API regression scope on macOS; not whole-filesystem power-loss durability or packaged acceptance.

---
## ADR-097 addendum — preclaimed extraction staging ownership (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

**Context:** The first abandoned-staging recovery implementation created a staging directory and only afterward created its adjacent ownership sidecar. A process crash in that interval left an unmarked directory that could not be safely distinguished from external data.

**Decision:**
1. Allocate a cryptographically random, bounded staging basename and create its adjacent `.owner` sidecar exclusively before creating the directory.
2. Write the exact private ownership marker, flush it and fsync the marker file, then create the staging directory with private permissions.
3. On the next explicit install under the installer lifecycle lock, inspect at most 8,192 direct children and check the marker's exact byte length before reading it. A valid marker paired with a real directory authorizes removal of that directory; a valid marker without a directory authorizes removal of the stale claim. Symlinks, non-regular or multiply-linked markers, malformed/unknown markers, unmarked directories and unrelated entries are preserved.
4. On a handled directory-creation failure, remove only the exact regular single-link marker created by the current attempt. A process interruption intentionally leaves the marker for the next explicit install.

**Rationale:** The ownership claim now precedes the resource it authorizes cleanup for. This removes the former process-crash interval without broad directory-name cleanup or startup filesystem sweeps.

**Consequences:** `runtime_manifest_v2_installer.py` now creates preclaimed staging directories and recovers marker-only claims; installer tests cover simulated process interruption before directory creation and ordinary mkdir failure cleanup. This remains process-crash recovery only: it does not provide power-loss durability or protect against arbitrary external writers.

**Validation:** Developer-reported focused macOS validation passed: **96 pytest tests + 15 subtests**, targeted compileall and Ruff (`All checks passed!`). Exact scope and commands are recorded in `docs/history/VALIDATION_LOG.md`.

**Status:** Focused local validation PASS for the installer staging-ownership recovery suite. This is not power-loss durability or packaged production acceptance.

---

## ADR-097 addendum — interrupted installer final-directory publication reconciliation (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

**Context:** The installer previously removed newly renamed final package directories when a handled in-process failure occurred, but a process crash after the directory rename and before the atomic registry write could leave an unregistered immutable directory indefinitely.

**Decision:**
1. Before a new staging directory is renamed to its immutable final package directory, write a private package-local ownership marker with the canonical inactive RuntimeRecord identity. The marker is created exclusively and its file contents are flushed before publication.
2. On the next explicit install, acquire .managed-runtime-install.lock and then .managed-runtime.lock; inspect at most 8,192 direct-child entries and accept only regular, single-link marker files no larger than 4 KiB with the exact supported format.
3. If the registry contains the exact runtime identity and all immutable record fields match (ignoring the active flag and installed_at metadata, which may legitimately differ after commit), retain the directory and remove the stale marker.
4. If neither the identity nor package-directory path is referenced by the registry, remove the marked directory as an interrupted pre-registry orphan.
5. If the registry references the identity or path with conflicting fields, fail closed and preserve the directory. Preserve unknown/malformed markers, symlinks and unmarked entries.
6. After successful registry publication, marker removal is best-effort. If the process exits before marker removal, the next explicit install reconciles it against the committed registry record.

**Rationale:** The registry's atomic replacement is the commit point. A marker moves with the renamed directory, so recovery can distinguish an installer-owned pre-commit orphan from a committed package without broad directory-name cleanup. The registry identity is authoritative after commit.

**Consequences:** Added process-crash recovery in runtime_manifest_v2_installer.py and regressions for interruption before and after registry publication, post-commit activation, registry path conflicts, and unknown-marker preservation. Follow-up hardening commits: 58726743426e232716521397b3b66feeee13b41f, c49039b4cbebdccadd2bd7282ab89906d68dd02c, 0ad5660cb25e1f4f7739472e12687c62b830352b, 0d81dcc2f286ab1bf1cfb5567560e8cf18ae1bd6, and 31c1ae4890c8b10a26a26078e58cb37c1b0da66d; test commits: 5a6304525a98508e4ffd3264cddc7878c6fc8de4, f50acf9fa2b38149598142df7c6c0f76d6f7a767, 2915cbdafe9febb12726231fd1b9236e032d117c, and 9b6374ff2c2304f5a1a68a7e9e0a3744806ecab7. Recovery runs only during explicit install and under the established lock order. At the time of this publication-reconciliation decision, the earlier staging-directory/adjacent-marker crash interval remained open; it is superseded by the preclaimed extraction staging addendum above. This decision does not guarantee power-loss durability or constrain external writers.

**Validation:** Developer-reported focused local validation passed: **92 pytest tests + 15 subtests**, targeted compileall and Ruff. Exact commands and source commits: docs/history/VALIDATION_LOG.md. This does not establish packaged production acceptance or general power-loss durability.

**Status:** Focused local validation PASS for the installer final-directory reconciliation regression suite; not full Batch 06 or packaged production acceptance.

---

## ADR-097 addendum — ownership-marked abandoned staging recovery (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

**Context:** The installer lock serializes cooperating install lifecycles, but a process crash during extraction can leave private temporary directories under `.staging`.

**Decision:** While holding `.managed-runtime-install.lock`, recover only direct-child staging directories with a regular, single-link adjacent `.owner` sidecar containing the exact MYAGENT ownership marker. Preserve unmarked directories, malformed/unknown markers, symlinks and unrelated entries. Remove the ownership sidecar during normal cleanup as well as recovery.

**Rationale:** The install lock proves no cooperating installer currently owns a marked staging directory. Exact ownership evidence prevents broad cleanup from deleting user or external-owner data.

**Consequences:** The original post-mkdir marker ordering left an unmarked crash orphan; this limitation is superseded by the later ADR-097 preclaimed extraction staging ownership addendum at the top of this file. A crash after final-directory rename but before registry publication is not reconciled by this slice and remains a separate commit-recovery gap. Recovery runs only on a subsequent explicit install; no startup filesystem sweep is added.

**Validation:** Developer-reported focused local validation passed: 87 pytest tests + 15 subtests, targeted compileall without errors and Ruff All checks passed!. See `docs/history/VALIDATION_LOG.md`.

**Status:** Focused local validation PASS. This is not full Batch 06 or packaged acceptance.

---

## ADR-100 — Signed-manifest runtime probe policy and activation composition (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

**Context:** ADR-099 defined artifact-bound probe callbacks but left policy provisioning to an external release bootstrap. The v2 manifest already provides a signed, replay-checked package contract and exact artifact identity. Keeping the probe command policy outside that trust boundary would leave the main activation integration incomplete.

**Decision:**
1. Extend each v2 package with an optional `probe_policy` object containing separate health/capability argument vectors, a timeout, and an environment map.
2. Accept this object only as part of the exact signed manifest payload. Enforce argument count/byte bounds, timeout 0.1–30 seconds, and the same five-key environment allowlist as the process runner. No shell strings or executable overrides are introduced; the installed package entrypoint remains the only executable.
3. Include the policy in the candidate fingerprint when present. Preserve the previous canonical fingerprint shape for packages without a policy so existing installed artifact identities do not drift solely because the schema gained an optional field.
4. Resolve a policy only when the installed record matches the signed manifest sequence/digest, candidate fingerprint, runtime/version/target, package digest and entrypoint. This also applies to dependency packages in the exact signed closure.
5. Do not cache resolved probe-policy objects in TrustedRuntimeProbePolicyResolver. Resolve through the provider on every health/capability callback; the provider alone may reuse its bounded trust-verified manifest cache while the manifest remains unexpired and its sequence/digest match the installed record. A policy object must never outlive the provider's freshness decision.
6. Compose the Backend activation controller with `RuntimeProbeCallbacks` and this signed-policy resolver. Desktop/HTTP inputs cannot provide probe arguments or environment.
7. A package without signed probe policy remains installable/reviewable but cannot pass managed activation; missing policy fails closed. Do not invent llama.cpp flags or capability meanings.

**Rationale:** The existing manifest signature and replay boundary becomes the single source of truth for runtime-specific probe policy. Artifact identity and candidate fingerprint prevent policy substitution across package versions or dependency closures.

**Consequences:** Updated `runtime_manifest_contract.py`, `runtime_catalog.py`, `runtime_consent_provider.py`, `runtime_probe_callbacks.py`, activation composition, Backend release hook, and focused tests. This connects policy provisioning to trusted metadata but does not supply actual production llama.cpp policy values. The runner remains POSIX-only; Windows process-tree supervision, packaged release trust/replay provisioning, and real inference routing remain open.

**Validation:** Developer-reported focused local validation passed on 2026-11-21: pytest **104 passed, 38 subtests passed in 5.46s**, targeted compileall completed without errors, and targeted Ruff returned **All checks passed!** after UP037 correction commit `5b3be23a455bd6651cf4bc5b90ebadb98055aed0`. The pytest fixture timeout was increased to 10 seconds before the successful rerun.

**Status:** Focused validation PASS only. Not full Batch 06 or production acceptance.

### ADR-100 Amendment A — Probe-policy freshness enforcement (2026-11-22; FOCUSED LOCAL VALIDATION PASS)

**Context:** The original resolver cached converted policy objects by artifact identity without carrying the verified manifest expiry. That cache could return a previously accepted policy without consulting the provider again, bypassing the provider's freshness/fail-closed decision after manifest expiry or trust-resolution failure.

**Decision:** The resolver is stateless with respect to policy values and calls the trusted provider for every resolution. Only the provider may reuse its bounded verified-manifest cache, and only while that manifest remains unexpired and matches the installed record's sequence and payload digest. Missing policy or provider failure remains fail-closed.

**Rationale:** Freshness and replay checks stay centralized at the signed-manifest trust boundary; no second cache can extend the lifetime of derived authorization data.

**Consequences:** Removed the resolver's policy cache and added regressions for repeated provider lookup, stale-policy rejection after provider failure, and re-evaluation of missing policy. No manifest schema, candidate fingerprint, probe command, or runtime activation semantics changed.

**Validation:** Developer-reported local macOS validation passed on 2026-11-22: 31 pytest tests + 2 subtests in 2.73s; targeted compileall completed without reported errors; targeted Ruff returned `All checks passed!`. This is focused validation only, not full Batch 06 or packaged production acceptance. See docs/history/VALIDATION_LOG.md.

---

## ADR-099 — Artifact-bound release-owned runtime probe callbacks (2026-11-21; SOURCE COMMITTED; VALIDATION PENDING)

**Context:** ADR-098 introduced bounded POSIX process execution but left interpretation of process results and selection of command arguments to the release owner. Activation needs health and capability callbacks whose policy cannot drift between installed artifacts or be supplied by Desktop/HTTP callers.

**Decision:**
1. Add `RuntimeProbePolicy` with separate explicit health and capability argument vectors, timeout and environment.
2. Bind every policy to the full installed artifact identity: runtime ID/version/target, package SHA-256, manifest sequence/digest and candidate fingerprint.
3. Resolve each callback executable to exactly one registry record and require the policy lookup to return a policy whose identity exactly matches that record.
4. Health evidence is successful only when the bounded process exits with code zero.
5. Capability evidence is accepted only from a successful process returning strict UTF-8 JSON array output with at most 64 unique capability identifiers matching the capability identifier grammar.
6. Keep command selection and capability meaning release-owned. Do not invent llama.cpp CLI flags or accept policy/arguments from Desktop or HTTP.
7. Keep the adapter injectable; do not enable it as a production default until a reviewed release policy and packaged acquisition configuration are provisioned.

**Rationale:** The generic activation manager remains engine-neutral while the callback adapter enforces exact artifact binding and deterministic evidence parsing.

**Consequences:** Added `backend/agent/inference/runtime_probe_callbacks.py`, focused tests, and public exports. Source is committed; local validation is pending. Windows process-tree supervision, OS sandbox/resource limits, actual release policy provisioning, packaged activation and real inference routing remain open.

**Status:** Accepted for the callback/policy boundary only; not production activation acceptance.

---

## ADR-098 — Bounded cross-platform process runner for release-owned runtime probes (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

**Context:** Batch 06 requires runtime health and capability checks before active-pointer publication. The activation manager deliberately does not invent runtime-specific CLI arguments or capability semantics. A reusable execution boundary is needed without granting a caller shell execution, inherited environment, unbounded output, unlimited process creation or unlimited execution time.

**Decision:**
1. Add a cross-platform `RuntimeProbeRunner` that executes an absolute executable only when it resolves beneath the declared package root and is a regular executable file. POSIX uses a new session/process group; Windows uses a native Job Object supervisor.
2. Accept only an explicit argument vector and explicit environment; do not invoke a shell or inherit the parent process environment. Restrict environment keys to `HOME`, `LANG`, `LC_ALL`, `PATH` and `TMPDIR`.
3. Bound arguments/environment, enforce a maximum 30-second timeout, cap stdout and stderr independently at 64 KiB while streaming, and admit at most two concurrent probes.
4. Terminate the POSIX process group or Windows Job Object on timeout or output overflow. On Windows, create the process suspended, assign it to a kill-on-close Job Object, and resume it only after assignment succeeds. Restrict inherited handles to the explicit standard streams, drain both output streams with bounded reader threads, and terminate remaining descendants when the primary probe exits. Return exit code/output/duration as bounded evidence; runtime-specific callers own the meaning of the result and capability parsing.
5. Fail closed on platforms other than POSIX and Windows. The Windows Job Object is process-tree supervision, not an OS sandbox or CPU/memory resource quota; no such sandbox or quota is claimed.
6. Do not add default llama.cpp arguments or capability mappings, and do not wire this primitive as the default activation callback absent reviewed release policy.

**Rationale:** This separates process supervision from runtime policy, keeps the generic activation manager engine-neutral, and gives release bootstrap a constrained execution primitive without guessing upstream CLI behavior.

**Consequences:** The POSIX path remains process-group based. The Windows path uses `backend/agent/inference/runtime_probe_windows.py`: a suspended child is assigned to a kill-on-close Job Object before it can execute, only explicitly listed standard handles are inherited, output is drained with bounded reader threads, and surviving descendants are terminated when the primary process exits. Focused Windows integration tests cover normal output, timeout and descendants retaining pipe handles. This does not provide an OS sandbox or resource quotas.

**Validation:** The POSIX runner and cross-platform dispatch slice passed developer-reported macOS local validation: **10 tests passed, 4 Windows-native integration tests skipped**, targeted compileall completed without errors, and targeted Ruff returned `All checks passed!`. This validates the POSIX path and dispatch coverage only. Windows Job Object integration remains unexecuted without a Windows host. See `docs/history/VALIDATION_LOG.md`.

**Status:** Accepted for the bounded process-execution primitive and locally validated POSIX/dispatch path only. Windows-native acceptance is deferred until a Windows host is available; broader Windows platform compatibility is deferred until the complete macOS product scope is implemented and accepted, then requires a fresh roadmap/architecture audit. This is not production activation acceptance.

---

### ADR-097 addendum — installer and activation publication lock domains validated (2026-11-21)

The installer uses a dedicated advisory lock across download, extraction and staging, then acquires the shared managed-runtime transaction lock for final immutable package publication and registry commit. This preserves the rule that network transfer does not block activation while serializing cooperating MYAGENT installer/activation/registry writers at the commit boundary. Recursive same-thread installation is rejected. The focused local validation passed (**73 tests, 11 subtests; compileall; Ruff**). External writers and interrupted-install crash recovery remain outside this decision's guarantee.

### ADR-097 addendum — installer and activation publication lock domains (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

**Decision:** Serialize cooperating installer lifecycles with a dedicated application-state-root `.managed-runtime-install.lock`; reject recursive same-thread installer entry. Do not hold the activation transaction lock during network download or extraction. Acquire the existing `.managed-runtime.lock` only for final immutable package-directory publication, registry reconciliation, atomic inactive inventory publication, and failure cleanup. Keep caller-supplied progress/checkpoint callbacks outside the transaction lock.

**Rationale:** Shared candidate-bound partial archives and sidecars must not be mutated by concurrent installers, while long network transfers must not block runtime activation, rollback, recovery or status. A second shared commit lock is required so directory publication and registry visibility remain one serialized transaction relative to activation and registry writers.

**Consequences:** Lock order is install lock then runtime transaction lock. The locks are advisory and protect only cooperating MYAGENT processes; arbitrary external writers remain outside the guarantee. The separate ownership-marked staging recovery addenda above handle both preclaimed staging and final-directory/registry publication crash windows at the process-crash level; power-loss durability and arbitrary external writers remain outside the guarantee. The lock-domain focused local validation is PASS; staging recovery validation remains pending.

---
### ADR-097 addendum — cooperating-process activation serialization (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

The original single-Backend-process assumption is narrowed: managed-runtime registry mutations and activation lifecycle transactions now coordinate through one advisory lock file under the existing application state root. POSIX uses `flock`; Windows uses a byte-range file lock. The same lock covers registry read-modify-write mutations and activation/rollback/recovery pointer-plus-registry transactions; controller status takes it for a consistent snapshot. The lock is reentrant within a thread and is not provisioned by read-only registry operations.

This protects only cooperating MYAGENT processes. External processes that modify registry or activation files without taking the lock remain outside the guarantee. It does not certify package-directory immutability or release-owned probe safety. Developer-reported focused validation passed: **68 pytest tests and 11 subtests**, targeted compileall without errors, and Ruff **All checks passed!** Source commits and exact commands are recorded in `docs/history/VALIDATION_LOG.md`.

### ADR-097 addendum — bounded capability evidence (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

The activation manager enforces the v2 manifest's 64-capability maximum and identifier grammar for probe output and required-capability inputs, rejecting malformed or duplicate required IDs before pointer commit. Focused user-reported validation passed: 60 tests + 11 subtests, targeted compileall without errors, and targeted Ruff (`All checks passed!`). This is a validation boundary only; release-owned probe implementation, execution deadline and process isolation remain unresolved. No CLI invocation semantics are inferred.


The activation manager enforces the v2 manifest's 64-capability maximum and identifier grammar for probe output and required-capability inputs, rejecting malformed or duplicate required IDs before pointer commit. This is a validation boundary only; release-owned probe implementation, execution deadline and process isolation remain unresolved. No CLI invocation semantics are inferred.


## ADR-097 — Registry-backed runtime activation with durable last-known-good recovery (2026-11-21; SOURCE COMMITTED; FOCUSED CONTROLLER VALIDATION PASS)

**Status:** Source committed on `main`; core activation and API/Desktop integration validation recorded below. The exact installed-closure controller slice has focused developer-local validation PASS (29 tests + 11 subtests, compileall and Ruff).

**Context:** Batch 05 deliberately publishes verified dependency closures as inactive registry records. The pre-existing v2 updater contains an older injected health-check/active-pointer primitive but does not coordinate the current ManagedRuntimeRegistry, a durable last-known-good snapshot, registry reconciliation after interruption, or an explicit recovery operation.

**Decision:**
1. Introduce one explicit `RuntimeActivationManager` over the current managed runtime registry and managed runtime root; do not create another install or inference registry.
2. Activation accepts only the complete installed `RuntimeRecord` dependency closure. Every package path is re-resolved beneath the managed root and every entrypoint must be a regular executable file.
3. Require both an explicit health-check callback and a capability-probe callback for every package. The required capability-ID set is supplied by reviewed composition policy; unknown or missing evidence fails closed. The generic manager does not guess CLI flags or platform behavior.
4. Persist the previous active-pointer document atomically before replacing `active-runtime.json`. The pointer replacement is the activation commit point; registry active flags are reconciled afterward.
5. On registry reconciliation failure, restore the prior pointer and reconcile the registry back to the prior pointer.
6. Explicit rollback and recovery validate the saved/current pointer against registry identity and rerun health/capability checks before retaining or restoring it. If no valid last-known-good pointer exists, recovery deactivates rather than selecting an arbitrary installed version.
7. Activation, rollback and recovery never delete immutable installed version directories. Recovery is explicit and does not fetch manifests, provision trust/replay state, download or install packages.
8. Registry mutations and activation lifecycle transactions use a shared advisory file lock to serialize cooperating Backend processes. External writers that bypass the lock remain outside this guarantee.
9. Add `InstalledRuntimeClosureResolver` to map a currently trusted exact catalog candidate to unique installed records, matching target, package digest, manifest sequence/digest, candidate fingerprint and entrypoint for every dependency in dependency-first order.
10. Add `RuntimeActivationController` as the composition boundary for exact closure resolution, manager activation/rollback/recovery and bounded lifecycle status. Required capabilities come from signed package metadata; trusted-candidate lookup and bounded non-shell probes remain release-owned dependencies.

**Rationale:** The active pointer is the single activation commit point. A durable pre-commit snapshot makes pointer restoration deterministic, while explicit registry reconciliation repairs the two-file consistency window after a process interruption. Runtime-specific probes remain a release-owned boundary rather than embedding guessed command-line semantics in the generic lifecycle layer.

**Consequences:** The activation manager, exact installed-closure resolver, composition controller, API/Desktop boundary and focused regression tests are source committed. `RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` supplies the exact current trusted catalog candidate through the same signed-manifest and replay-checkpoint path as consent review. `configure_release_runtime_activation()` exposes an opt-in pre-lifespan composition hook that binds this provider to the controller over one shared registry; ordinary startup still leaves the controller unset. User-reported focused composition validation passed: 56 tests + 11 subtests, targeted compileall completed without errors, and targeted Ruff reported `All checks passed!`. Production release activation remains unavailable until release-owned bounded non-shell health/capability probes and packaged trust/replay configuration are supplied. Packaged platform validation, real inference routing and model smoke tests remain open. This decision does not override the Batch 05 trust/replay release gates.

**Contract:** `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`; UMRMP: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`.

---

## ADR-096 — Candidate-bound runtime package installation remains inactive until Batch 06 (2026-11-21; SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Status:** Implemented on `main`; developer-local validation pending. Production acquisition remains fail-closed until release trust configuration and the existing replay checkpoint are provisioned.

**Context:** UMRMP Batch 04 records a short-lived, candidate-bound, single-use approval. Batch 05 must turn that approval into exact artifact acquisition and installation without conflating package installation with runtime activation. Existing v2 extraction and update code included an active-pointer commit and health-check callback, which are beyond the Batch 05 boundary.

**Decision:**
1. The authenticated approval decision endpoint automatically starts Batch 05 installation only for `approve`. Decline and Defer remain side-effect-free with respect to runtime download/install.
2. Before consuming approval, Backend re-fetches and verifies the signed Manifest v2, re-resolves the complete exact candidate/dependency closure, checks manifest sequence/digest/fingerprint/target and confirms the active installed-version baseline is unchanged.
3. Approval is consumed once before acquisition. A failed install does not restore it; the user must perform a fresh review and approval. Candidate-bound partial artifact bytes may be resumed only when exact URL, size and SHA-256 sidecar metadata match.
4. Download uses allowlisted HTTPS, rejects redirects, validates exact Range/Content-Range semantics, retains partial bytes after interruption, verifies exact byte count and SHA-256, and atomically publishes only a verified artifact.
5. Required dependencies are installed in resolver dependency-first order. ZIP/TAR.GZ extraction rejects traversal, links, special files, encryption and duplicate output paths, and enforces entry-count and cumulative expanded-byte bounds while streaming.
6. Package version directories are immutable and staged privately. The installer validates entrypoint presence but does not execute it. It publishes the complete inactive dependency closure through one atomic `ManagedRuntimeRegistry.register_many` replacement.
7. Batch 05 never writes an active pointer, sets records active, runs a health check, loads a model or changes inference routing. Batch 06 exclusively owns health-check, activation and rollback.
8. Release trust configuration and replay checkpoint remain release-owned. Missing/invalid inputs fail closed; application code never bootstraps trust roots or replay state.

**Rationale:** This keeps user consent, signed artifact trust, package integrity, filesystem installation and executable activation as separate security gates. Atomic registry publication makes the complete dependency closure visible together without making any package runnable.

**Consequences:** The API may return `installed` only after every required package has been verified, extracted and registered inactive. It does not mean activated or inference-ready. A process interruption during installation may leave unregistered orphan directories; partial artifact transfer is resumable, but durable installer crash recovery remains a separate lifecycle concern. Local Backend/Desktop validation and packaged release acceptance are still required.

**Contract:** `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`.

---

## ADR-093 — Engine-neutral model capability inspection and exact runtime matching (2026-11-20; VALIDATED)

**Status:** Source committed on `main`; focused developer-local automated validation PASS (20 focused tests, 46 adjacent regression tests, compileall and Ruff).

**Context:** UMRMP Batch 02 must derive model runtime requirements without binding model inspection to a specific inference engine. Existing GGUF inspection is bounded and approved-root constrained, while Safetensors and ONNX have no equivalent metadata parser in the current implementation. Runtime platform identity already includes OS, architecture, backend and ABI.

**Decision:**
1. Compose the existing approved-root `ModelInspector` and bounded `GGUFMetadataParser`; do not bypass path/symlink checks or load model tensors.
2. Require the inference task explicitly. Do not infer task from filename, model name or architecture.
3. Represent model format, architecture, task and stable capability IDs as immutable requirements.
4. Accept declarative runtime capability profiles as resolver input; keep profile production/trust ownership outside this batch.
5. Match exact OS, architecture, backend and ABI, then require format, architecture, task and every declared capability to match.
6. Return every compatible profile and structured rejection reasons; do not choose a runtime version or equate compatibility with installation, health or inference readiness.
7. Report unsupported formats/metadata/architecture/task explicitly. Safetensors and ONNX remain unsupported until bounded format-specific inspection is implemented.

**Rationale:** This creates a deterministic engine-neutral compatibility boundary while preserving strict platform identity, fail-closed unknown metadata handling, and separation between inspection, catalog trust, installation and inference execution.

**Consequences:** Batch 02 adds only Backend domain contracts, tests and documentation. No runtime acquisition, startup/API/Desktop/Provider Router wiring, adapter registration, activation or model loading is enabled. Focused local validation passed: 20 compatibility tests, 46 adjacent regression tests, compileall and Ruff. This does not expand the implementation scope or imply runtime installation/readiness.

**Contract:** `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`.

---

## ADR-091 — Persist Chat conversations only after the first submitted operation (2026-11-20; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Status:** Proposed for local validation; implementation is committed on `main`.

**Context:** Desktop previously created a Backend conversation during startup and every time the user selected New Chat. The Backend persisted that empty record immediately, so merely opening the app polluted Chat History with unused “New Chat” entries.

**Decision:**
1. Treat the initial Composer and each New Chat reset as an ephemeral in-memory draft with no Backend conversation ID.
2. Load History on startup without creating a conversation.
3. Create the Backend conversation lazily after the first valid user submission has passed the existing model, attachment and mode validation gates.
4. Reuse the resulting ID for subsequent turns and the existing message/task/asset/session persistence paths.
5. If asynchronous creation completes after navigation invalidates that draft, delete the newly created empty record instead of binding it to another draft.
6. Exclude empty records from History results. Do not destructively remove pre-existing empty files as part of listing.

**Rationale:** A persisted History item should represent a user-submitted Chat operation, not navigation or UI initialization. Lazy creation preserves the existing Backend transcript and request ownership model while removing the empty-record side effect.

**Consequences:** A new unsent draft has a null conversation ID. Submission paths must resolve a conversation before dispatch; attachment selection alone remains transient. Existing empty records are hidden but retained. Local regression tests and macOS lifecycle verification are required before acceptance.

**Contract:** `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md`.

---

## ADR-090 — Typed MLX-Gen Image Generation Provider lifecycle (2026-11-20; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Status:** Proposed for local validation; source is committed on `main`.

**Context:** Image generation already has a dedicated MLX-Gen adapter, pinned model/runtime fingerprints, explicit activation, capability verification, Generate/Edit APIs and ChatAssetManager integration. The generic ProviderFactory routes local/custom definitions through generic HTTP/Ollama adapters and must not receive an image-generation model as a generic local Provider. Inventory discovery must also remain read-only and must not auto-register Providers.

**Decision:**
1. Manage MLX-Gen image Providers through a dedicated typed registry persisted under the application-owned state root, separate from the generic ProviderRegistry and ProviderFactory.
2. Persist only the stable Provider ID, display label, `mlxgen_mlx` runtime ID, model ID, repository ID, pinned 40-character revision, exact 64-character runtime/model fingerprints and enabled state. Never persist arbitrary executable paths or grant the Provider registry filesystem authority over model files.
3. Create a Provider only from an exact completed managed image artifact and a live activation matching its model/repository/revision and fingerprints. Newly added Providers start disabled.
4. Enabling requires the exact activation to be `verified` and the multimodal capability registry to resolve `image_generation` as VERIFIED for the same runtime/model fingerprint pair. Declared metadata alone cannot enable a Provider.
5. Disable and remove operations mutate only Provider metadata. They do not delete, move, rewrite or deactivate model artifacts, and they do not alter a Chat model selection merely because the Provider entry is removed.
6. Route all image Provider operations through the dedicated MLX-Gen API and adapter. Never route them through generic HTTP, Ollama, ProviderFactory or text-generation dispatch.
7. Chat keeps Text, Vision and Image Generation assignments independent. Removing the Image Generation chip removes only that conversation's assignment; it does not disable or remove the Active Provider.
8. Inventory exposes Provider enabled state and current capability evidence. A disabled Provider whose capability is already verified is excluded from Chat selection; an unregistered model or a declared first-verification candidate remains visible for the explicit local capability-verification flow.

**Rationale:** This preserves a single typed runtime boundary, exact fingerprint binding, fail-closed activation and asset ownership while keeping Provider lifecycle independent from per-conversation model selection.

**Consequences:** A first successful local generation may be required to establish VERIFIED evidence before a newly added Provider can be enabled. Provider removal never removes model assets. Backend and Desktop focused local validation is required before this ADR is accepted.
 
---

## ADR-088 — Discover manually copied model folders in managed storage (2026-11-19; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Context:** ADR-086 defines a generic import package under `models/local-packages/<id>/` with a completion marker. The existing Downloaded Models inventory also lists loose root-level GGUF files, but it does not discover a model directory copied directly into the configured `models/` root. Such folders are otherwise invisible even though they occupy managed storage.

**Decision:**
1. Extend the read-only local inventory response with direct child model folders under the configured managed model root, excluding hidden folders, the reserved `local-packages/` directory, symlinks and completed Hugging Face packages already governed by their own manifest lifecycle.
2. Count regular files and aggregate bytes without following symlinks; cap the scan at 20,000 files and report whether the inventory is complete.
3. Surface discovered folders in Downloaded Models as **Folder detected · runtime not verified**. Do not create an import marker, hash/modify/move files, enable generation, or expose the folder as a Chat Provider.
4. Preserve the existing digest-verified package inventory and GGUF parser admission rules unchanged.

**Rationale:** Users can see model directories they manually copied into the app-managed model root without falsely claiming that they passed the generic importer, a format parser, or runtime verification.

**Consequences:** Folder discovery is metadata-only and does not activate FLUX/MLX or any other runtime. A folder outside the configured managed model root is not discovered. Downloaded Models gains an explicit inventory refresh action.

**Status:** Backend discovery, Desktop rendering and focused regression source are committed on `main`; developer-local validation and manual external-volume verification remain pending.

---

## ADR-087 — Temporary sandbox access to managed model storage during local import (2026-11-19; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Context:** ADR-086 stages the selected local model as a temporary ZIP under the configured managed model root so large archives do not consume the internal system disk. The macOS Desktop target is App-Sandboxed. Terminal write access to an external volume does not grant the sandboxed Runner process access to that volume, and probing the configured path before obtaining a user-selected security scope can itself fail.

**Decision:**
1. Keep App Sandbox enabled. Do not broaden access to arbitrary volumes or disable sandboxing.
2. Before staging an import archive, ask the user through the native macOS open panel to select the exact configured managed model root. Compare the selected standardized path with the configured path and fail closed on mismatch or cancellation.
3. Enable the user-selected read/write file entitlement in both Debug and Release. Debug already declared this entitlement; Release is brought into parity.
4. Start security-scoped access only after the native panel returns the selected folder. Hold that scope while Desktop creates the temporary directory, packages the source with `ditto`, streams the archive to the local Backend, and removes the temporary data.
5. Release the scope in the import cleanup path and release any outstanding scopes again during application termination. Use an in-memory opaque token; do not persist a bookmark or grant permanent storage access.
6. Keep Backend package publication and its existing integrity validation unchanged.

**Rationale:** The user explicitly authorizes the one managed folder that the import operation needs. The access lifetime is bounded to one import, the source model remains untouched, and large archive staging remains on the managed model volume.

**Consequences:** Each import may ask the user to confirm the managed folder through a native macOS panel. Cancellation aborts before archive creation. A mismatched folder is rejected. No global Full Disk Access or broad filesystem entitlement is introduced.

**Status:** Native bridge, Flutter lifecycle integration, Debug/Release entitlement contract and regression assertions are source-committed on `main`; developer-local Flutter/macOS validation and real import verification remain pending.

---

## ADR-086 — Generic local model package import and runtime-neutral inventory (2026-11-19; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Context:** The previous local import action lived in Model Storage and accepted only one GGUF file. That was too narrow for model families distributed as directories (for example, safetensors-based image models) and conflated storage import with executable runtime support.

**Decision:**
1. Place **Load model from this computer** in Downloaded Models. Model Storage remains responsible for managed-root configuration and provisioning.
2. Accept one user-selected regular file or directory. Desktop packages it locally and streams it to Backend; source content is never moved or deleted.
3. Store the package under a content-derived identity in `models/local-packages/`, with a manifest containing the per-file SHA-256 inventory. Validate ZIP entries, reject traversal/symlinks/special entries/duplicates/encryption and enforce bounded archive, expanded size, file count and compression ratio.
4. Publish the completion marker last and list only completed packages. The generic local package source kind is distinct from Hugging Face repository/revision provenance.
5. Import is storage-only. It does not load weights, claim runtime compatibility, create a Provider, or enable generation. A nested GGUF enters the runnable Chat inventory only after canonical GGUF metadata parsing. Other formats require a matching verified runtime adapter and task-specific activation.
6. Preserve existing GGUF and Hugging Face package lifecycles; do not fabricate Hugging Face IDs/revisions or weaken their completion-marker verification.

**Rationale:** A runtime-neutral package layer gives users one consistent way to bring local model files and directory-based models into managed storage while keeping inference admission explicit and fail-closed.

**Consequences:** Downloaded Models can display generic local packages separately from executable models. The current importer is macOS Desktop packaging-based (`ditto`); other desktop platforms require a platform-specific packaging adapter before the same folder-import UX is enabled. Local model package integrity is recorded per file at import; runtime activation must independently validate the exact model format and managed path. Local Backend/Flutter validation and macOS visual QA remain pending.

**Status:** Backend package importer/API/inventory, Desktop file/folder selection and UI relocation, and focused Backend tests are source-committed on `main`; local validation pending.

---

## ADR-085 amendment — Task-role model activation and deterministic Chat routing (2026-11-17; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Context:** The initial ADR-085 rule of one active Provider per message prevented a conversation from keeping its text, image-understanding and image-generation models simultaneously ready. The existing image-generation pipeline was present in AgentShell but its Composer controls and callbacks were not connected. A single active Provider also made a vision-capable model compete with a text model even when each served a different task.

**Decision:**
1. Replace one global active Provider ID with an explicit in-memory mapping of task role to Provider ID. The initial executable roles are `text` and `vision`; one exact Provider is assigned per role. The same Provider may occupy both roles.
2. Route ordinary text and supported text-file messages only to the exact `text` role. Route image attachments only to the exact local `vision` role; GGUF vision remains gated by separate `mmproj_path` metadata. Missing assignments fail closed.
3. Keep all assigned task-role models selected and visible in the same conversation. The Composer rail shows each unique Provider once; removing a Provider removes all of its task-role assignments but does not mutate the Provider definition.
4. Surface the existing downloaded local image-generation inventory in the same Composer. The user explicitly selects the exact image model/revision; Generate/Edit invokes the existing local activation, task-policy, asset-management and cancellation path. It never routes through a text Provider endpoint.
5. Keep one exact target per operation. No fan-out, ensemble, model ranking, silent substitution or fallback is introduced. Ambiguous or missing task assignments are blocked.
6. Preserve Computer Use as a separate execution mode with its existing local Ollama/API-vision eligibility and approval boundary.

**Decision amendment (2026-11-18):**
7. The `text` and `vision` task roles are independently assigned exact Provider IDs. Selecting or changing the text Provider must never select, disable, replace or constrain the vision Provider. A conversation may use different local GGUF main-model weights for the two roles.
8. A GGUF vision Provider binds one compatible main GGUF and one exact, explicitly selected package-scoped `mmproj_path`. Multiple projector artifacts in a package are allowed. If the inventory identifies one main GGUF, it is paired directly; if it identifies multiple main GGUFs, the user explicitly chooses the compatible main model for that projector. Each projector/model pair creates a distinct Provider identity. Automatic discovery remains conservative and may enrich a legacy Provider only when exactly one projector exists.
9. The selected `mmproj_path` is carried from the assigned vision Provider through Desktop Chat dispatch to Backend. Backend validates that exact regular, readable, non-empty projector is inside the main model package and does not silently substitute another sidecar. If no exact path is supplied by a legacy caller, the previous unique-projector discovery rule remains fail-closed.


**Rationale:** Task-role assignment lets the conversation keep distinct specialists available without conflating their capabilities or dispatching every message to every selected model. It also makes the existing local image-generation path usable from the same Composer while retaining exact-model choice, local-only asset handling and deterministic dispatch.

**Consequences:** Desktop state now stores task-role assignments rather than one active Provider. Provider refresh prunes invalid role assignments; conversation switches reset them. Image generation remains a separate typed local inference path, but its model selection and actions are available in the ordinary Chat Composer. Local Flutter validation and macOS visual QA are still pending.

**Protocol:** `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md`.

**Status:** Task-role independence and explicit per-Provider projector binding are source/test committed on `main`; local validation of the 2026-11-18 follow-up is pending.

---
## ADR-085 status update — Desktop source committed

Initial Desktop picker/chip source is committed on main; developer-local Flutter validation and macOS visual QA are pending.

## ADR-085 — Capability-grouped multi-model selection in Ordinary Chat (2026-11-17; CONTRACT ACCEPTED, DESKTOP IMPLEMENTATION STARTED)

**Context:** Ordinary Chat currently exposes one compact Provider dropdown. Provider definitions already carry canonical capability IDs, while multimodal Chat has a separate explicit local image-model flow. A single dropdown hides specialty, cannot keep multiple candidate models in a conversation and risks conflating declared service metadata with actual executable runtime support.

**Decision:**
1. Replace the single Composer Provider dropdown with a `+ Add Model` specialty picker and selected-model chips.
2. Group Provider definitions by canonical capability IDs from `docs/protocols/PROVIDER_CAPABILITY_TAXONOMY.md`; never infer capability from a name, extension or provider type. A Provider may appear in multiple relevant sections but is selected/stored once.
3. Separate declared capability, verified runtime evidence and executable-in-this-Chat-build. UI grouping may use declared metadata; dispatch requires the existing task-specific execution contract and evidence. Unsupported modalities remain visible as unavailable and cannot be dispatched.
4. Permit multiple models in a conversation UI selection but exactly one active Provider per ordinary message. No fan-out, ensemble, ranking, automatic selection, substitution or fallback.
5. Selection is explicit and conversation-scoped in Desktop state. Initial selection is empty; provider refresh prunes stale/disabled IDs; conversation switch resets selection; in-flight requests snapshot one Provider ID and selection controls are disabled.
6. Preserve the separate exact local image generation flow, existing attachment policy, Computer Use isolation and ActionProtocol → ActionValidator → ActionExecutor workspace mutation boundary.
7. Use distinct specialty accents and accessible outlined neon chips inside the glass Composer surface.

**Rationale:** This improves model discoverability and composition without weakening deterministic routing, runtime evidence, privacy or existing execution boundaries.

**Consequences:** The initial batch is a Desktop UX/state change only. It does not implement STT/TTS/audio/video/embeddings adapters, does not make service-level declarations executable and does not change Backend Provider routing. Those capabilities require their own typed contracts and validated adapters.

**Protocol:** `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md` and `docs/protocols/PROVIDER_CAPABILITY_TAXONOMY.md`.

**Status:** Contract recorded on `main`; Desktop implementation and local validation are in progress.

## ADR-084 — Request-bound Chat Asset Management and explicit generated-output persistence (2026-11-17; BATCH 2 SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

**Context:** ADR-081/082 preserve transient ordinary Chat image-understanding inputs, while ADR-083 defines managed opaque asset references as the target boundary for multimodal inference. The repository had no separate Chat asset lifecycle. Reusing Computer Use's `VisualEvidenceStore` would mix unrelated ownership, approval, retention and model-boundary rules. Persisting every generated image automatically would also make image creation a hidden filesystem side effect.

**Decision:**
1. Add a dedicated Backend `ChatAssetManager` for ordinary Chat images. It is separate from Computer Use evidence storage and does not grant Provider/model adapters filesystem authority.
2. Generate cryptographically random opaque asset IDs. Every transient asset is bound to the exact request and conversation identity; raw local paths are never returned to Chat, Providers, or API clients.
3. Keep input images and generated outputs transient in process memory by default. Enforce JPEG/PNG/WebP, 4 MiB encoded size, 8192-pixel axis, 4,194,304 decoded-pixel, 64-entry and 16 MiB aggregate transient limits, a 15-minute TTL, and one concurrent raster decode per manager. Decode one frame through pinned Pillow; reject animated images.
4. Persist only internally marked generated outputs, and only after an explicit authenticated Desktop save action. User input assets cannot be persisted through this boundary. Store durable outputs beneath the configured app-state root in a private `assets/` directory, with 256-entry / 512 MiB aggregate quotas, SHA-256 manifest integrity and atomic staging-directory publication. Saved outputs remain until explicit deletion.
5. Wire `clear_request(request_id)` into AgentContainer terminal lifecycle: completed requests release transient inputs but preserve generated outputs for display/save; failed/cancelled requests release all transient assets.
6. Record one optional source asset ID for generated/edit outputs. A transient source must have the same request/conversation owner; a previously saved source may be reused.
7. Provide authenticated local-only metadata/content/save/delete/list APIs. Content responses are `no-store` and `nosniff`. No remote transfer, automatic persistence or cloud sync is allowed.
8. Keep existing GGUF/Ollama Base64 inference routes unchanged in this batch; later orchestration integrates opaque asset references. Computer Use remains text-only and continues using its own evidence store.

**Rationale:** This separates ordinary Chat asset ownership from Computer Use, prevents accidental persistence of user inputs, makes generated-output saving an explicit user action, and bounds both raster decode and retained memory/disk usage. Atomic publication and manifest digests prevent partial outputs from being treated as completed assets.

**Consequences:** Batch 2 provides a Backend lifecycle and API, not a complete Chat UX. The Flutter attachment path and current inference payloads are not yet migrated to asset IDs. Image generation/editing remain unavailable until dedicated local adapters and capability evidence are accepted. AgentContainer terminal cleanup releases request-owned transient assets according to outcome; TTL and process shutdown provide cleanup backstops.

**Protocol:** `docs/backend/CHAT_ASSET_MANAGEMENT_CONTRACT.md` and `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`.

**Status:** Backend manager, authenticated API, pinned decoder dependency and focused regression tests are committed on `main`. Developer-local tests/compile and diff-check are pending; no PASS is claimed.

---

## ADR-083 — Local-only multimodal Chat capability boundary with explicit model selection (2026-11-16; BATCH 1 FOCUSED LOCAL VALIDATION CONFIRMED — DEVELOPER-REPORTED)

**Context:** ADR-081/082 establish bounded local image understanding in ordinary Chat, but no unified task/model selection contract exists for text generation, image understanding, image generation and image editing. The existing Web Provider capability taxonomy is service-level metadata and must not be mistaken for a verified local runtime capability. Native Inference also remains subject to its separate release/model lifecycle gates.

**Decision:**
1. The multimodal Chat execution policy is **local only** for inference, routing and user-asset dispatch. Cloud/API inference, local-to-cloud asset upload and remote fallback are prohibited. The sole narrow exception is user-requested output ingestion from a selected built-in cloud WebView Provider into the local Chat asset store, as defined by ADR-127; this does not enable cloud inference adapters or remote asset storage.
2. Exact model/runtime selection is always **manual**. The user chooses the exact downloaded local model. An explicit, user-visible **Auto capability** task mode may infer only the operation from request structure: no source image means image generation; an attached or previously saved source image means image editing. The inferred operation is constrained to capabilities declared by that exact selected model and then admitted by the verified registry. For source-image work, choose `edit` when supported, otherwise `variation` when supported. Unsupported operations fail closed; do not switch to generation, rank/select/substitute another model, fan out, retry against another model or fall back.
3. Quality target is **highest quality**. This is not a benchmark ranking: no comparable validated cross-model quality dataset exists. The selected model remains user-chosen; adapters must use the highest-quality documented profile supported by that exact model/runtime and must not silently trade quality for speed.
4. Define canonical task IDs for text generation, image understanding, image generation and image editing. Capability evidence is bound to the exact local model/runtime identity and immutable runtime/model fingerprints. Only verified evidence admits execution; declared or manually supplied capability data does not establish runtime readiness.
5. Add a deterministic Backend capability registry that resolves only an explicit `runtime_id` + `model_id` + task selection. Missing, remote, unsupported or unverified selections fail closed. The registry does not discover, rank, load or dispatch models.
6. Retain existing Local GGUF/Ollama text and image-understanding adapters. Do not claim image generation/editing support until a dedicated local engine/model adapter, asset lifecycle, resource/cancellation controls and real-model validation are implemented.
7. Asset Management is a separate required boundary before generated or reusable images are persisted. Model adapters receive bounded bytes or opaque asset references, never ambient filesystem authority.
8. Computer Use remains text-only and isolated. No image, screenshot, generated image, binary or multimodal payload is sent to its model/runtime. Workspace mutations continue through ActionProtocol → ActionValidator → ActionExecutor.

**Rationale:** Manual exact-model selection preserves user control, privacy and reproducibility. The opt-in Auto capability mode removes repetitive task selection without routing to a different model: its deterministic source-image rule is bounded to the exact user-selected model and verified capability evidence. Exact capability evidence prevents service metadata or model naming from enabling an unsupported path. A separate registry avoids conflating legacy Web Provider ranking with local runtime/model readiness.

**Consequences:** Batch 1 adds the typed capability contract and pure registry only. It does not enable image generation/editing, asset persistence, runtime acquisition, UI selection or end-to-end orchestration. Those remain separate delivery batches in `docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md`. Native Inference / Phase 25.7 remains OPEN / NOT ACCEPTED.

**Protocol:** `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`.

**Status:** Backend contract and registry remain committed on `main`; Batch 5 amends the task-selection surface with a bounded, user-visible Auto capability mode while preserving manual exact-model selection. Batch 5 source implementation is committed; developer-local validation is pending and no new PASS is claimed.

---

## ADR-082 — One general chat attachment boundary with capability-gated dispatch (2026-11-16; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Context:** The chat composer previously exposed separate image and Computer Use text-file controls. The image control was disconnected from its owning shell, and the paperclip was limited to a Computer Use disclosure workflow. A general chat attachment affordance must accept arbitrary file types without implying that every model or inference route can consume every format.

**Decision:**

1. Use one paperclip control in the ordinary chat composer. The picker accepts any file extension and presents one selected file at a time; the selected filename can be removed before sending.
2. Selection and dispatch are separate. Unknown or unimplemented formats remain selectable, but the send boundary evaluates the selected Provider/model/mode and fails closed with the user-visible `Not supported` error. Unsupported bytes are never silently dropped or sent as an untyped payload.
3. Current ordinary Local Chat support is deliberately bounded:
   - UTF-8 text/reference files (TXT, Markdown, JSON, CSV, XML, YAML, HTML, CSS, common source-code files, TOML, INI, LOG and SQL) are read as untrusted text and appended to the current prompt as JSON-escaped reference data for Local GGUF and Local Ollama. The text attachment limit is 64 KiB.
   - JPEG, PNG and WebP images are supported for Local GGUF only when the verified multimodal runtime and a unique valid adjacent `mmproj` are available, following ADR-081.
   - JPEG, PNG and WebP images are supported for Local Ollama only when the selected model reports the `vision` capability through its local `/api/show` response. Backend rechecks the active Request immediately before the image-bearing inference POST.
   - Other formats, including PDF, Office documents, archives, audio and video, remain selectable but return `Not supported` until a reviewed extractor and Provider/model dispatch contract exists. Remote/API Providers also return `Not supported` until their attachment contract is implemented.
4. Bound the picker to 20 MiB per selected file, text to 64 KiB and image bytes to 4 MiB. File bytes are transient and are not persisted in the conversation transcript. The transcript stores only a bounded attachment-name marker.
5. Computer Use remains a separate security boundary. It continues to accept only TXT, Markdown, JSON and CSV through the existing authenticated, digest-bound disclosure approval and one-time release flow. Images and binary/multimodal payloads are never sent to the Computer Use model/runtime.

**Rationale:** A universal picker improves the composer UX while explicit capability policy prevents unsupported or opaque bytes from crossing inference boundaries. Text is converted to bounded untrusted reference content; images use model/runtime-specific vision checks; unimplemented document/media formats fail visibly rather than being misrepresented as supported.

**Consequences:** The picker can display files whose formats are not currently processable. The supported-format matrix is intentionally conservative and must be expanded only with a tested extraction/transport path and an explicit capability check. One attachment is supported per message in this implementation. Computer Use's disclosure and no-media constraints are unchanged.

**Protocol:** `docs/protocols/CHAT_ATTACHMENT_CONTRACT.md`.

**Status:** Desktop, Backend and regression source are committed on `main`. Local Flutter formatting/tests/analyzer, focused Backend tests, rebuilt macOS app and real GGUF/Ollama vision smoke tests remain pending. No runtime PASS is claimed.

---

## ADR-081 — Local GGUF image understanding via one-shot llama-server (2026-11-16; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Context:** The Gemma 3 package has separate main-model and multimodal-projector GGUF artifacts. The existing `llama-cli` text-generation path cannot consume an image by treating the projector as a model. Image understanding needs a multimodal-capable runtime path while the known-working text path must remain independent.

**Decision:**
- Keep text-only requests on the existing bundled `llama-cli` route.
- For an ordinary local GGUF chat image turn only, use a separate bundled `llama-server` process with the main model and exactly one adjacent, validated `mmproj` sidecar.
- Bind the server to `127.0.0.1`, use a per-request random API key, send an OpenAI-compatible image data URL, and terminate/reap the child process after completion, failure or cancellation.
- Accept bounded JPEG, PNG and WebP inputs; do not persist image bytes in the conversation store.
- Treat the vision executable as optional for runtime verification: its absence must not disable an otherwise verified text runtime. Vision execution remains unavailable unless the server's digest, size, signature and arm64 architecture are verified.
- Keep Computer Use image ingestion on its existing explicit-consent/evidence path; this ADR does not widen that boundary.

**Rationale:** This isolates multimodal startup and memory costs from text inference and preserves text chat when the optional vision binary is absent or untrusted.

**Consequences:** Image turns incur a separate server/model startup cost. The selected Gemma 3 vision path remains experimental and is not accepted until local regression tests, a rebuilt/signed macOS app and a real-image smoke test pass.

**Status:** Backend/Desktop source and regression tests are committed on `main`. The developer's first local Backend run reported five failures; test fixtures/isolation were corrected in follow-up commits. Re-run is pending. No runtime or real-image acceptance is claimed.


## ADR-080 amendment — Desktop prompt release after terminal Request race (2026-11-15)

When a Local Computer Use failure/rejection path attempts to cancel its parent Request, a negative cancellation response is not proof that the Request remains active. Desktop may release the exact retained prompt only after a subsequent Backend status lookup confirms the same Request ID and a terminal status. Unknown, unavailable, malformed, mismatched or non-terminal status preserves the prompt. Source commit: `abb54002d8f920d03b9800a2eefa511211401c0e`; regression commit: `6fdeac5661144d1cd7648fa98cbc48f3fd2400d2`. Local validation pending.

## 2026-11-15 — Desktop local cancellation cleanup fence (SOURCE COMMITTED; VALIDATION PENDING)

- Found four Local Computer Use failure/rejection paths that cancel the parent Task while leaving its retained prompt entry in the Desktop registry. These paths could consume bounded capacity even after Backend cancellation succeeded.
- Added `_cancelTaskAndReleaseComputerUsePrompt`: it removes only the exact Request prompt and only when `TaskService.cancelTask` confirms cancellation. If Backend cancellation fails, the context is retained; Operation-level cancellation remains separate and does not clear the parent Session prompt.
- Updated the four local admission/disclosure failure paths to use this helper. The explicit user cancellation path retains its existing confirmed-cancellation cleanup.
- Source commit: `600e3930effc0a43252dc28274ca9fb3662975d3`.
- The previously reported 53-test Flutter PASS predates this follow-up source change. Re-run focused Flutter tests and the clean Dart formatter check after formatting. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Desktop prompt-registry capacity fence: focused Flutter validation (DEVELOPER-REPORTED PASS)

- Developer ran from `desktop/`: `flutter test test/native_inference_service_test.dart` → **53 tests passed** (`00:01 +53: All tests passed!`).
- Developer then ran `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`. The formatter reported that all three files were formatted/changed (`Formatted 3 files (3 changed)`). Because the command modified files, this is **not yet a clean format-check PASS**; rerun the same command after formatting and confirm it reports zero changed files.
- Evidence is developer-reported from the local macOS checkout; no assistant-side execution or checkout SHA is claimed. Flutter focused test PASS is recorded; formatter clean-check remains pending.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## ADR-078 — Global Read-only macOS Accessibility Inventory

**Date:** 2026-11-10  
**Status:** BACKEND LOCAL VALIDATION PASS (DEVELOPER-REPORTED); LIVE INVENTORY / ADR-073 ACCEPTANCE OPEN  
**Related:** ADR-073, ADR-075, ADR-076; implementation: `backend/agent/computer_use/macos_accessibility_observer.swift`.

### Context

The existing `OBSERVE_UI_TEXT` action requires a specific application bundle identifier and its admission guard requires that target to match an explicitly named application in the latest registered User turn. A request for all running applications and their window titles is global, so a model-selected target such as `com.apple.textedit` correctly fails the existing target-binding guard. Treating that target as an alias for global observation or weakening the guard would conflate two different scopes.

### Decision

1. Add a separate read-only `OBSERVE_RUNNING_APPLICATIONS` / `observe_running_applications` Computer Use action with an empty parameter object. It has no Provider-selected application or window target.
2. Admit it only when a deterministic Backend matcher confirms explicit global running-application and visible-window-title intent in the latest Backend-registered User turn. Generic screen-inspection intent, target-specific requests, and conflicting launch/focus/interaction intent remain denied.
3. For compatibility with existing local models, a legacy `OBSERVE_UI_TEXT` proposal is canonicalized to the new target-free action only when the User intent is global and the model proposal contains exactly `application_id` (no `window_id` or extra fields). The model-supplied ID is discarded; it never scopes the discovery.
4. Implement the observation using the existing trusted Swift Accessibility helper process, `NSWorkspace`, and `AXUIElement`. Do not use AppleScript/System Events, CoreGraphics window enumeration, screenshot capture, application activation, or input dispatch for this action.
5. Bound the operation to 100 applications, 100 window titles, 256 characters per returned name/title/identifier, 60 KiB of helper JSON, and a 1–30 second helper timeout. Non-hidden applications and non-minimized AX windows are included when accessible; an AX visible-state attribute is also honored when the target exposes it. Partial coverage is explicit as `truncated`; unavailable AX trust fails closed.
6. Bind the result to the request through the trusted capability registry with target kind `desktop`, target ID `running-applications:v1`, and a digest-verified evidence envelope. The public result contains only bundle identifier, application name and bounded window-title strings; process IDs are not disclosed. The result remains untrusted observed content.
7. Reuse the existing Chat approval lifecycle. Do not add a Provider-facing API, alter the process-level execution gate, or expand the separate durable Operation Action descriptor catalogue.

### Validation evidence (2026-11-10)

Developer-reported local validation at source commit `c7e4b847b7d36802cd16fd69146cc20b1f7458a5`: macOS adapter module **52/52 PASS**; full Backend suite **2,666 tests, 0 failures, 11 skipped**; compileall and git show check completed without reported errors; Swift helper type-checks **3/3 PASS**. Desktop Accessibility focused tests **9/9 PASS**; Flutter analyzer reported 17 info-level lints. This evidence does not prove a live inventory result, request-bound evidence on the product path, or ADR-073 E2E acceptance.

The current contract exposes no independent product-path invocation outside the Chat approval/execution lifecycle. With the process gate default-off, live product-path execution is intentionally blocked. Direct Swift-helper execution is diagnostic only because it bypasses Backend request identity, approval admission and trusted evidence registration. Do not add a bypass; any dedicated validation mode requires an explicit architecture/security decision.

### Consequences

- Target-specific `OBSERVE_UI_TEXT` admission remains unchanged.
- The new action is available only on macOS where the trusted Accessibility helper can complete the bounded read.
- No screenshot/media fallback or Provider media disclosure is introduced.
- The effective ComputerUsePolicy fingerprint changes with the expanded Chat action allowlist; previously persisted Operation records bound to the old fingerprint fail closed as policy drift and are not migrated. The Operation Action catalogue itself remains unchanged.
- Local Backend validation and actual Debug TCC responsible-process/E2E acceptance remain separate gates.

### Amendment A — Restricted local read-only diagnostic path

**Date:** 2026-11-10  
**Status:** SOURCE IMPLEMENTED — LOCAL VALIDATION PENDING  
**Contract status:** No separate normative Computer Use contract; diagnostic constraints are retained in this ADR amendment and its implementation/tests.

#### Context

The canonical `OBSERVE_RUNNING_APPLICATIONS` Chat Action remains behind the process-level Computer Use execution gate and the existing proposal/approval/execution lifecycle. With that gate default-off, live product-path execution is intentionally unavailable. Direct invocation of the Swift helper cannot validate Backend request ownership, API authentication, service composition, or result handling.

#### Decision

1. Add a dedicated, local-Desktop-authenticated diagnostic endpoint at `POST /api/v1/computer-use/diagnostics/running-applications`, mounted in a separate diagnostics router.
2. The endpoint accepts no operation selector or target parameters. It invokes only the existing `MacOSAccessibilityObserver.discover_running_applications` with Backend-owned fixed scope and a maximum 10-second timeout.
3. The route is a diagnostic read, not a Computer Use Action. It MUST NOT call `ComputerUseExecutionUseCase`, `ComputerUseEngine.execute`, Chat approval admission, Operation Action admission/execution, or the process-level execution gate.
4. Use the existing local Desktop bearer authentication. The UI invokes the endpoint only from an explicit user-selected diagnostic control. Authentication is a local-client boundary, not a cryptographic human-presence assertion or Action approval.
5. Use a Backend-generated diagnostic ID, ProcessManager request context, one concurrent request maximum, a short cooldown, bounded response and typed fail-closed errors.
6. Return validated text-only inventory to the local Desktop UI. A canonical SHA-256 checksum may protect the diagnostic response, but it is not a capability attestation or Product Evidence.
7. Keep diagnostic output out of the approval store, Operation store, TrustedCapabilityRegistry, conversation history, Provider context, telemetry and ordinary logs. Do not persist raw inventory or window titles.
8. Do not change `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED`, ComputerUsePolicy, Chat Action allowlist, durable Operation Action catalogue, TCC permissions, screenshot/media behavior, or any other Action.
9. Product-path acceptance remains a separate, open milestone and can only be claimed from the canonical Chat proposal → approval → execution → trusted evidence path when independently authorized.

#### Consequences

- ADR-078 now distinguishes local diagnostic acceptance from Product Computer Use acceptance.
- The diagnostic route creates a new local-only read surface and therefore requires dedicated authentication, rate/concurrency controls, privacy controls, failure-path tests and explicit UI labeling.
- Diagnostic checksums cannot be consumed as Product Evidence or Operation attestations.
- The existing global discovery Action and target-specific `OBSERVE_UI_TEXT` contracts remain unchanged.
- The execution gate remains default-off. No bypass is introduced.
- The implementation is a separate bounded batch; architecture approval does not imply source implementation or validation.


### Amendment B — Per-application Accessibility diagnostics

**Date:** 2026-11-11  
**Status:** SOURCE IMPLEMENTED — LOCAL VALIDATION PENDING  
**Scope:** Existing isolated local diagnostic only; no product Action or approval lifecycle changes.

#### Context

A live diagnostic returned 43 applications and 4 window titles with `status=truncated`. Aggregate truncation reasons identified inaccessible AX window lists and incomplete application identity, but the UI could not identify which reported applications were affected.

#### Decision

1. Add a closed per-application `accessibility_status` to each bounded diagnostic inventory record: `available`, `no_windows`, `hidden`, `windows_unavailable`, or `identity_unavailable`.
2. Retain application name and a nullable bundle ID when identity is incomplete; never expose PID, process-instance ID, executable path, or raw AX error strings.
3. `no_windows` represents AX `.noValue`; `windows_unavailable` represents other AXWindows failures; `hidden` means the helper intentionally skipped AX window enumeration; `available` means the AXWindows attribute was read successfully.
4. Bump the internal helper and local diagnostic response schemas to v2; validate the exact status vocabulary and field relationships in the Swift observer wrapper, Backend diagnostic service, and Desktop client. Include all fields in the existing diagnostic SHA-256 canonical payload.
5. Display the status next to each application in Settings → Running Applications Diagnostic. Keep output local, view-memory-only, and diagnostic-only.
6. Explicitly project the canonical Product Computer Use Action back to its existing public schema; diagnostic statuses and process IDs must not cross Product Evidence or Provider boundaries.
7. Do not add per-app retries, activate/focus apps, change AX permissions, introduce System Events/AppleScript/CoreGraphics/screenshots/OCR fallback, or alter the Execution Gate, ComputerUsePolicy, Action catalogues, Product Evidence, or `backend/data/`.

#### Consequences

- A subsequent live diagnostic can distinguish the affected application records without exposing process identity or raw platform errors.
- `truncated` remains an aggregate completeness status; per-app status is diagnostic detail, not a claim that every inaccessible app can be repaired.
- The canonical Product Action output remains on its prior schema; identity-incomplete diagnostic entries are omitted from that projection.
- Local tests, formatter, analyzer, and live macOS re-run remain required. ADR-073 Product Chat E2E remains open.

---

### Amendment C — User-facing application inventory and helper-process separation

**Implementation commit:** `27071d69946bc362991da3fc5f5fefebd6f50446`.

**Date:** 2026-11-11  
**Status:** SOURCE IMPLEMENTED — LOCAL VALIDATION PENDING  
**Scope:** Existing isolated local running-application diagnostic; canonical Computer Use Action schema remains unchanged.

#### Context
Live diagnostic output included Dart/Flutter snapshot processes and WebKit GPU/Networking/WebContent subprocesses in the same list as independently usable macOS applications. AX window-read failures from those helper processes also made the aggregate inventory appear incomplete.

#### Decision
1. Classify each NSRunningApplication by activationPolicy: regular is the user-facing application category, accessory is background applications, and prohibited is helper processes.
2. Explicitly classify known WebKit process bundle identifiers (com.apple.WebKit.*) and Dart snapshot process names (.snapshot) as helpers even if the OS activation policy is atypical.
3. Group application and process records by Bundle ID when available; use a normalized display name only as a non-identity fallback key. Never return PID, process-instance ID or executable paths.
4. Read AX window metadata only for user-facing regular applications. A helper/background process's absent or inaccessible AXWindows attribute is not an application-inventory truncation cause.
5. Bump the internal helper and local diagnostic response to schema v3. Return separate applications, background_applications, and helper_processes arrays, with independent bounded counts. Only user-facing application identity/AX enumeration and the shared deadline/window bounds affect the main-app completeness result; a helper-category cap is reported separately.
6. Validate every category and count at the Swift observer, Backend diagnostic service and Desktop client boundaries; bind all categories into the diagnostic digest.
7. Keep the canonical Product Computer Use Action projection on public schema v1 and use only the applications category. No process category or diagnostic-only metadata crosses Product Evidence or Provider boundaries.

#### Consequences
- User-facing app count no longer includes WebKit helper subprocesses or Dart snapshot workers.
- AX failures on helpers/background processes no longer make the main application list appear truncated.
- Background and helper records remain visible for diagnostics, without claiming they are independently controllable applications.
- Local tests, formatting, Swift type-check, Flutter analysis and a fresh macOS diagnostic are required before acceptance. Execution Gate, TCC permissions and backend/data/ remain unchanged.

---

### Amendment D — Gate-off Product Chat safety and cancellation coverage

**Date:** 2026-11-11  
**Status:** SOURCE UPDATED — LOCAL VALIDATION PENDING  
**Scope:** Existing target-free `observe_running_applications` Chat Action only; no execution-gate or Action-catalogue expansion.

#### Context

The product Action already uses the canonical Chat proposal → explicit approval → execution-use-case → trusted macOS adapter path. The process-level execution gate is default-off, and there is no approved independent product-path invocation while it is off. A review found that the proposal cancellation endpoint's managed-action allowlist included target-specific `observe_ui_text` but omitted the sibling read-only `observe_running_applications` action, despite both using the managed ProcessManager helper boundary.

#### Decision

1. Include `observe_running_applications` in the existing managed proposal-cancellation allowlist. Cancellation continues to require an approved, currently executing proposal, matching request/conversation identity and admitted request state; the route delegates only to the existing request-scoped engine cancellation boundary.
2. Add an API regression that proves an in-scope inventory proposal can be created and explicitly approved while the global execution gate is off, but its execute endpoint returns `disabled / execution_disabled`, leaves the proposal approved (unclaimed), and never invokes the ActionExecutor.
3. Do not add a diagnostic-to-Product-Evidence bridge, test-only execution bypass, new environment override, alternate route, Action/Operation catalogue entry, or Provider-facing API.
4. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset/default-off. The gate-off test is a safety proof, not live product-path inventory acceptance. A real AX inventory and request-bound Product Evidence still require a separately approved architecture/security design and must use the canonical Chat lifecycle if later authorized.

#### Consequences

- A running-application observation can be cancelled through the same managed helper lifecycle as target-specific text observation.
- The default-off boundary is regression-tested at the API/use-case boundary: approval does not imply execution, and no OS adapter dispatch occurs.
- Live Product Chat inventory/Evidence acceptance remains OPEN. The separate local diagnostic result is not promoted to Product Evidence.
- No changes to TCC, process classification, public result schema v1, Operation Action catalogue, screenshots/media policy, or `backend/data/`.


### Amendment E — One-shot local permit for read-only Product Chat inventory validation (PROPOSED)

**Date:** 2026-11-11  
**Status:** PROPOSED — NOT ACCEPTED; SECURITY REVIEW / USER APPROVAL REQUIRED  
**Proposal:** `docs/protocols/COMPUTER_USE_RUNNING_APPLICATIONS_VALIDATION_PERMIT_PROPOSAL.md`

#### Context

The canonical target-free inventory Action and its Chat proposal/approval/evidence path are already implemented. The process-level execution gate remains default-off, and there is no approved independent Product Chat invocation while it is off. The isolated local diagnostic does not produce Product Evidence. Direct helper invocation or temporary global-gate enablement would bypass required boundaries.

#### Proposed decision

Evaluate a one-shot, in-memory, short-lived local Desktop permit for exactly one already-approved `observe_running_applications` proposal. A distinct explicit in-app confirmation would bind the permit to the exact proposal/digest/request/conversation/Provider/model identity. The permit would be consumed only inside the existing `ComputerUseExecutionUseCase`; normal request admission, cancellation, ProcessManager, adapter validation, TrustedCapabilityRegistry capture and evidence validation remain mandatory.

The global `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` gate remains false. No other Action receives an exception. The permit cannot invoke the observer directly, reuse diagnostic output as Product Evidence, or authorize follow-up Actions. Full constraints and regression matrix are in the proposal document.

#### Consequences / approval gate

- This is a design proposal only; no permit endpoint, execution exception, UI control, or runtime change is authorized by this entry.
- Product Chat live inventory acceptance remains OPEN until the proposal is explicitly approved, implemented, locally validated, and exercised on the developer Mac.
- If not approved, preserve the current safe blocked state. Never enable or bypass the global execution gate for this validation.


## ADR-076 — Bounded Computer Use Operations, Single Approval and Local Visual Evidence

**Date:** 2026-11-09  
**Status:** HISTORICAL / SUPERSEDED AS CURRENT COMPUTER USE AUTHORITY BY ADR-080; retained as decision and implementation history
**Supersedes:** The per-low-level-Action Human-in-the-Loop approval granularity in ADR-069/ADR-073/ADR-075 only; all unrelated decisions in those ADRs remain in force.  
**Retains:** ADR-073 text-only Provider boundary, canonical ActionProtocol/ActionValidator/ActionExecutor path, identity binding, TCC, cancellation, timeout, idempotency, terminal fencing and outcome verification. The process-wide Computer Use Execution Gate is explicitly removed and MUST NOT be reintroduced; request-scoped approval and all per-Action safety controls remain mandatory.  
**Historical authority notice:** ADR-076 is not a current normative contract. Its applicable Operation, approval, evidence, cancellation and verification controls are consolidated into ADR-080 and the sole current [Computer Use Session Contract](protocols/COMPUTER_USE_SESSION_CONTRACT.md).

**Current Computer Use authority (2026-11-13):** ADR-080 is the sole current Computer Use architecture decision. [COMPUTER_USE_SESSION_CONTRACT.md](protocols/COMPUTER_USE_SESSION_CONTRACT.md) is the sole normative Computer Use contract. ADR-076 and ADR-079 are historical decision records; applicable security, approval, Operation, Vision, consent, evidence, cancellation and verification requirements are consolidated into ADR-080 and its contract. Standalone Computer Use contracts have been removed after consolidation. TCC acceptance, UI implementation notes, validation logs and historical audits are evidence/explanatory records only. Unrelated provisions of ADR-073, ADR-075, ADR-077 and ADR-078 remain in force outside the Computer Use authority consolidated by ADR-080.

### Decision

1. **One approval per bounded Operation:** The user approves one independently meaningful `ComputerUseOperation`. All necessary constituent Actions may proceed without another task-approval prompt while they remain inside the immutable approved Operation envelope.
2. **No session-wide approval:** A new independent goal, changed target/workspace/path, changed content, new effect/Action type, or material risk expansion requires a new Operation and a new user approval.
3. **Per-Action enforcement remains mandatory:** Every Action is still independently canonicalized, authorized against the parent Operation, policy-checked, target-revalidated, admitted durably, bounded for timeout/cancellation and verified. These controls do not create repeated approval prompts for in-scope Actions.
4. **Backend-owned approval envelope:** The Backend constructs and digests the canonical Operation, binds it to request/conversation/Provider/model identity and immutable policy version, and records the user's one-time decision. Provider-supplied identity, digest, consent or approval state is never trusted.
5. **Unknown outcome is non-replayable:** An uncertain side effect stops dependent work. No automatic retry is permitted; only independent reconciliation may establish the resulting state.
6. **Observation modality:** Accessibility remains the preferred semantic source. Local visual capture is an optional future capability requiring explicit per-Operation consent and the exact macOS Screen Recording TCC grant. No silent AX-to-screenshot fallback.
7. **Remote visual disclosure is not accepted:** ADR-073's text-only Provider boundary remains in force. Screenshot/image evidence MUST NOT be sent to local or remote Provider inference under contract v1. A future exception requires a separate ADR, a new contract version, explicit per-Operation disclosure and consent, provider capability checks and security/privacy acceptance.
8. **Native input target:** Mouse/keyboard dispatch is designed around a fixed-purpose native Swift/Quartz CGEvent adapter. Arbitrary shell, AppleScript source, executable paths, raw event flags and unrestricted process execution remain prohibited.
9. **Platform permissions are independent:** MyAgent Operation approval does not grant macOS Accessibility, Screen Recording or Automation permissions. TCC grants do not imply user intent or Operation approval.
10. **No implicit capability enablement:** This ADR does not itself enable screenshots, CGEvent input, new Actions or any macOS capability. The process-wide Computer Use Execution Gate is fully removed: no global environment-variable switch, platform-wide opt-in, replacement global gate or equivalent process-level kill switch may gate Computer Use execution. Every operation still requires explicit user approval, and every Action remains subject to canonical validation, immutable Operation-scope authorization, policy checks, target revalidation, durable admission, timeout/cancellation, TCC permissions and outcome/evidence verification. Per-request and per-Operation controls are not global execution gates.


### ADR-080 amendment — immutable Task Postcondition Manifest (2026-11-14)

11. **Task completion criteria are declared and frozen at Backend Task Admission:** a versioned, canonical TaskPostconditionManifest is bound to the exact normalized Task text digest. The user may provide only supported structured postconditions; Backend assigns verifier and evidence-source identities from a closed catalogue. Provider output, Operation count, and natural-language completion claims cannot create or satisfy Task postconditions. An absent criteria list is persisted as unverifiable and can never authorize SessionCompleted. The manifest is immutable across RequestState, Session snapshot and event-ledger recovery. This amendment defines the admission contract only; Task-level evidence aggregation, independent verification and durable completion attestation remain required before successful completion. The current SessionCompleted transition is explicitly closed to evidence-reference-only payloads, and legacy Sessions remain recoverable without inheriting completion eligibility.

### ADR-080 amendment — independent read-only observation authorization (2026-12-16)

**Decision:** TaskPostconditionManifest v2 MUST separate the read-only application observation allowlist from Task completion postconditions. The canonical manifest adds `observation_targets`, populated only by the closed Backend parser from the exact user-declared Task and bound by the existing Task digest and manifest digest. `ObservationTargetAuthorizationResolver` may authorize only `observe_application` for an exact listed bundle ID. The list is not completion evidence and MUST NOT be consumed as a Task end-state criterion. A manifest with observation targets and no postconditions remains unverifiable for Task completion.

**Rationale:** Treating an observation prerequisite as an `application_focused` completion postcondition incorrectly couples permission to inspect a target with a claim that the multi-step Task has completed. Separate fields preserve least privilege and prevent a weaker focus condition from standing in for later interaction.

**Consequences:** v1 manifests remain strictly validated with their original required-Tool semantics; v2 observation scope is independent and digest-bound. Observation scope grants no focus/launch Action, typing/click/key input, Operation creation, approval or execution authority. Existing Provider argument equality checks, Request/Session identity, active-state fences, per-Operation approval and Action validation remain mandatory. The Task completion verifier continues to inspect only `postconditions`.

**Status:** Source and regression tests committed in the current implementation batch; developer-local validation pending.

### ADR-080 amendment — durable Task completion attestation and Session finalization (2026-11-14)

13. **Successful Task completion is a Backend-owned durable transition:** the independent Task verifier's candidate must be persisted in a one-per-Session immutable attestation ledger before Session state can become COMPLETED. The attestation binds Request, Session, Conversation, the Session revision observed at verification, Task digest, Manifest digest, verifier/source identity, verification time and exact postcondition Evidence set. Conflicting replacement is rejected.
14. **SessionCompleted has one persistence path:** generic SessionStore `record_event` rejects this event. The dedicated completion method reloads and validates the persisted attestation against the current Session identity and immutable Manifest. RequestWorker offloads native observation capture and Task verification to a worker thread; RequestStateManager runs this preparation outside its cancellation/admission lock so OS observation does not block the async event loop and cancellation can win during capture. It then invokes a bounded commit callback under that lock before persisting a successful parent Request terminal transition. SessionStore uses the same request_completion_guard to serialize the attestation-backed Session CAS against cancellation/terminalization; the exact Computer Use Request must remain active and have no in-flight execution admission before SessionStore applies revision CAS, deadline, cancellation and no-active-work checks. If preparation or finalization fails, the parent Request is not marked completed. The finalizer persists the attestation first, so a crash before the Session event is repaired by idempotent retry using that same immutable attestation. On startup, RequestStateManager attempts this commit-only recovery before marking an interrupted active Computer Use Request failed; it never captures fresh OS evidence during startup.
15. **Trust limitation remains explicit:** source composition now connects TaskPostconditionEvidenceCapture to the trusted MacOSComputerAdapter.capture_task_postcondition method; the adapter queries a unique local application process and the capture service persists the exact observation. Live macOS/TCC behavior is not yet locally validated and no cryptographic source attestation is established. This amendment does not expose a public completion endpoint, enable new Actions or complete CU-A.

### ADR-080 amendment — distinct Request rejection terminal state (2026-11-14)

16. **Request rejection is a distinct Task Session outcome:** a terminal parent Request with status `rejected` MUST append `SessionRejected` and move the durable Session to `REJECTED`; it MUST NOT be collapsed into `SessionFailed`. This is distinct from `ApprovalDecided(decision=rejected)`, which rejects only the proposed Operation and returns the Task Session to `ACTIVE` so the Provider may replan. If a native Operation is executing or has an unknown outcome, the Session MUST remain in `RECONCILIATION_REQUIRED`; `SessionRejected` is permitted only after independent Operation reconciliation releases the active-operation fence. Deadline expiry and an already accepted cancellation retain their existing precedence.

17. **Terminal parent Requests invalidate unconsumed approvals:** before terminalizing the durable Session, Backend terminal cleanup MUST cancel all Request-owned legacy approval proposals and Operation envelopes still in `awaiting_user_approval` or `approved`. It MUST NOT rewrite `executing`, `unknown` or otherwise dispatched/uncertain Operations; their independent reconciliation fence remains authoritative. If durable approval cleanup fails, Session terminal reconciliation MUST be deferred and retried rather than committing a terminal Session while a pending approval remains.

### Context and rationale

The prior approval model treated each low-level Action as a separate approval unit. That causes repeated prompts for a single coherent task such as creating one Python file and entering the exact source content. The new Operation envelope expresses the user's actual intent and bounds all constituent effects once, while retaining deterministic enforcement at every Action boundary.

The proposal's visual modality also conflicted with ADR-073. The user has accepted the Operation-level approval model but has not granted authority to disclose screenshots to a Provider. The conservative v1 decision therefore permits only a future explicitly consented local capture capability and retains the no-media Provider boundary.

### Consequences

- Approval UI, Backend persistence, API contracts, Action admission and Desktop orchestration require an Operation-level implementation.
- Existing per-Action approval behavior remains active until the migration is implemented and validated; legacy approvals are never silently promoted.
- Observation and target references must be request/Operation-owned, digest-verified, expiring and revalidated before input.
- Local screenshot capture is not implemented by this decision; Screen Recording TCC and responsible-process attribution remain open.
- No new Action is available merely because its schema is defined. Each needs implementation, policy, tests and platform acceptance.

### Batch 1 acceptance

- Versioned Operation, approval, constituent Action admission, observation, target and visual-consent contracts documented.
- Lifecycle, trust classifications, failure/recovery semantics and compatibility/migration rules documented.
- TCC matrix and remote-vs-local visual evidence decision explicit.
- No OS input or screenshot capture is enabled by this documentation batch. The process-wide execution gate is removed and MUST NOT be reintroduced.

**Status:** ACCEPTED DESIGN; runtime implementation in progress. The deadline/restart slice is source implemented and focused local validation PASS (developer-reported). Desktop Action lifecycle orchestration is now source implemented, with local validation pending. Remaining Batch 1 acceptance and Batches 2–7 remain open.

### Batch 1 implementation progress — 2026-11-10

- **Amendment A enforcement — source implemented:** commit `39b9a123e84932da82cf7ac658a71ab48ec05708` removes process-level `enabled` constructor switches, properties and dispatch guards from the legacy Computer Use executor, Operation Action executor and Operation terminal verifier; AgentContainer composition and API gate branches are removed. Request-scoped enablement and all per-request safety controls remain. Focused Backend validation is developer-reported PASS on checkout `4f7556ce670be8b5089a7445302b4c63eeee73d5`: six focused modules, **108/108 tests PASS**, `compileall -q agent api core tests main.py` completed without errors, and `git show --check --oneline HEAD` reported no whitespace errors. Full Backend-suite, macOS/TCC, Desktop runner and end-to-end acceptance remain open.

- Enforce the approved Operation deadline at the final pre-dispatch boundary; the native Action timeout cannot exceed the remaining whole-second Operation budget.
- If the deadline expires before dispatch, atomically mark the admitted Action as failed-with-no-dispatch and the Operation as expired. If persistence is uncertain, retain the exact request fence and do not dispatch.
- At Backend startup, recover interrupted durable Operations before recovering interrupted RequestStateManager lifecycles. This prevents a persisted in-flight Computer Use request from remaining active after its Operation has been recovered as unknown.
- Focused regression tests: **49/49 PASS** (developer-reported on source commit `0f5130ca9c56ea458b8fa69a20589849aadd5b48`); `compileall -q agent api core tests main.py` and `git diff --check` completed without reported errors. Full Backend-suite and live macOS/E2E acceptance are not claimed.
- Added authenticated Desktop Operation lifecycle transport in `desktop/lib/services/computer_use_operation_service.dart`: create, conversation-scoped list/read, approve/reject, constituent Action admission, execution by durable Action ID, and independent terminal finalization.
- The service uses the existing local Desktop bearer authentication, forwards Backend-generated approval/digest identities unchanged, validates bounded identifiers and response envelopes, and never constructs trusted descriptors or dispatches native input itself.
- Added eight mocked HTTP Flutter tests covering each lifecycle route, authentication, conversation scoping, malformed inputs, Backend-declared failures and malformed list responses.
- Desktop Operation proposal extraction, canonical Operation card and single approval surface are integrated. Developer-reported focused Flutter validation on source baseline `313b9ac7b9da62713bd3506cbf3361970e54ba3d` covers **62/62 tests** across parser/inference, timeline and Operation transport suites; the targeted analyzer had zero errors and three pre-existing info notices.
- Desktop Action lifecycle orchestration is now source implemented in commit `ffaacc9a055292985c05818dbe8a02daf14e0b41`. It reads only the Backend-canonical Operation envelope, supports exactly one application target and the existing `LAUNCH_APPLICATION` / `FOCUS_APPLICATION` catalogue, admits Actions with stable per-sequence idempotency keys, executes only Backend-returned durable Action IDs, and requests independent terminal verification after all Actions succeed.
- Launch precedes focus when both are in scope. A dependent Action is not submitted unless the previous Action reports verified success. A previously admitted or unknown Action is never automatically replayed. A Continue control is exposed only when the durable Action ledger contains a verified-success prefix; it is not a second approval and does not add per-Action approval controls.
- New runner and widget regressions are authored. **Developer-reported focused local validation PASS:** runner 7/7, timeline 12/12, Operation transport 8/8 and native inference 43/43 (70/70 total); analyzer had 27 info notices and zero errors/warnings; `git diff --check` completed without errors. Five Desktop files were formatted before testing. Native macOS/TCC and end-to-end Computer Use acceptance remain open.
- Admission responses that fail canonical validation before the Execute call are now classified as having no possible Action side effect; only an already-unknown ledger entry or an attempted Execute remains side-effect-ambiguous. Added a focused regression. Source correction commit: a7aad8722a0fc348fed73e42fb95dba8d96033aa; local validation remains pending.

  

### Amendment A — Remove the process-wide Computer Use execution gate

**Date:** 2026-11-10  
**Status:** ACCEPTED BY PRODUCT OWNER; SOURCE IMPLEMENTED; FOCUSED BACKEND VALIDATION PASS (DEVELOPER-REPORTED); MACOS/TCC AND END-TO-END ACCEPTANCE OPEN  
**Supersedes:** All process-wide/default-off Computer Use execution-gate requirements in ADR-073, ADR-076 and ADR-078, and withdraws ADR-078 Amendment E's proposed one-shot validation permit.

#### Decision

1. Remove `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` and its platform/environment opt-in check from the Computer Use runtime composition.
2. Compose Chat Actions, durable Operation Actions, and Operation terminal verification as enabled by default on supported runtime platforms. The old one-shot inventory permit is unnecessary and is withdrawn.
3. Preserve existing per-request Computer Use enablement, canonical Action/Operation validation, explicit user approval, request identity binding, cancellation, timeout, adapter/TCC behavior, and outcome/evidence handling.
4. Do not add a replacement global gate, temporary permit, environment override, or alternate execution path.
5. This decision enables existing Computer Use capabilities; it does not expand existing Action or Operation catalogues or claim platform acceptance. Unsupported platform/TCC/adapter operations may still fail through their existing typed paths.

#### Consequences

- Computer Use no longer requires a process-level environment variable to execute an approved Action.
- Product Chat inventory can be exercised through its normal proposal → approval → execution → evidence path.
- The proposal in `docs/protocols/COMPUTER_USE_RUNNING_APPLICATIONS_VALIDATION_PERMIT_PROPOSAL.md` is withdrawn and deleted.
- Local validation is required before claiming implementation acceptance. Preserve `backend/data/`.

---

### Amendment B — Normative implementation workflow for ADR-076

**Date:** 2026-11-12  
**Status:** ACCEPTED BY PRODUCT OWNER; NORMATIVE FOR ALL ADR-076 IMPLEMENTATION BATCHES

#### Decision

1. ADR-076 implementation MUST be delivered as bounded, independently reviewable architectural batches. Each batch has an explicit domain boundary, scope, dependencies, affected files, direct tests, regression tests and acceptance criteria.
2. Before implementation, inspect the canonical project entrypoint, current project context, system architecture, ADR-076, relevant domain contracts, current source, dependencies and direct tests. Repository state and developer-provided local validation evidence take precedence over stale notes or assumptions.
3. Complete **all production-code changes, integration wiring and direct/regression test changes for the entire batch before requesting its primary validation run**. Do not ask the developer to repeat the full suite after each small code edit or micro-slice.
4. Run one coherent primary validation suite after the batch implementation is complete. Fast, narrow checks during implementation are permitted only when technically useful; they do not replace the batch-level validation.
5. If batch validation fails, identify the failing boundary, correct the implementation, then rerun the failing tests and the directly affected regressions. Do not rerun unrelated suites without a reason.
6. Validation is performed locally by the developer. A test, formatter, analyzer, compile check, macOS/TCC check or E2E scenario MUST NOT be reported as PASS without actual developer-provided evidence. Record the exact command, result, test count, checkout SHA, scope and remaining limitations.
7. After successful batch validation, synchronize ADR-076, the nearest domain documentation, Project Context, Current Phase, Changelog and Validation Log as applicable. Keep source implementation commits and documentation/evidence commits separate and thematic.
8. Work directly on main using the repository's compare-and-swap update procedure: fetch the latest main SHA immediately before publishing and use it as expected_sha. Never overwrite concurrent updates. Do not create Git worktrees. Preserve backend/data/; do not reset, clean, stash or force-update user data or unrelated work.
9. This workflow does not relax ADR-076 security decisions: the process-wide Execution Gate remains fully removed and MUST NOT be reintroduced; request-scoped enablement, one explicit approval per bounded Operation, Backend authority, per-Action validation/admission/fencing, timeout/cancellation, TCC and independent outcome verification remain mandatory. Do not expand the Action catalogue or add screenshot/native-input capability without an explicit accepted architecture decision.
10. Batches 2–7 MUST NOT be assigned guessed scope or implemented from their numbering alone. Their scope and acceptance criteria must first be grounded in repository evidence and made explicit in ADR-076 or its approved implementation plan.

#### Consequences

- Batch completion is measured by completed source and regression coverage first, followed by one batch-level local validation and documentation/evidence sync.
- A source commit with pending local validation is reported as **SOURCE IMPLEMENTED / LOCAL VALIDATION PENDING**, never as a completed or validated batch.
- This amendment governs the implementation process for ADR-076; it does not alter the Operation contract, Action catalogue, execution authority or platform capability scope.

### Amendment C — Strict developer-driven Batch implementation and validation

**Date:** 2026-11-12  
**Status:** ACCEPTED BY PRODUCT OWNER; NORMATIVE; OVERRIDES CONFLICTING VALIDATION-TIMING LANGUAGE IN AMENDMENT B

#### Decision

1. Every ADR-076 implementation unit MUST be a bounded Batch with an explicit architectural boundary, scope, dependencies, affected files, acceptance criteria and the smallest required regression set.
2. Before editing, inspect the canonical project entrypoint, current context, system architecture, ADR-076, relevant domain documentation, source, dependencies, APIs/contracts and directly affected tests. Do not infer Batch scope from numbering or historical summaries.
3. Complete **all production-code, integration, and direct/regression test-source changes for the entire Batch before running any test or validation command**. No test, formatter, analyzer, compile, build, smoke check or other validation command may be run during Batch implementation. Do not pause midway through coding to test.
4. After all Batch code and test-source changes are complete, select only the **minimum essential tests** that directly establish the Batch's critical behavior and safety regressions. Do not run the full Backend or Flutter suite by default.
5. Local validation is performed on the developer's Mac. The assistant provides the exact command for **one step at a time**; the developer runs it and returns the complete relevant output. The assistant must wait for that result before issuing the next validation command or interpreting the next step. Do not bundle multiple independent commands into one instruction unless they are inseparable parts of the same essential test.
6. If a test fails, inspect the reported failure, complete all necessary code corrections for that Batch before requesting another test run, then ask the developer to rerun only the failing test and the directly necessary regression. No PASS is inferred from a command being suggested or from source inspection.
7. Do not use GitHub Actions as the project's validation authority. Record only developer-provided local evidence, including exact command, result, test count, checkout SHA and remaining limitations. If no output is supplied, status remains **LOCAL VALIDATION PENDING**.
8. After local evidence is received, synchronize ADR-076, the nearest domain docs, Project Context, Current Phase, Validation Log and Changelog as applicable. Documentation-only changes must explicitly say when tests were not run.
9. Work directly on `main` using latest-SHA compare-and-swap publication. Do not create worktrees. Preserve `backend/data/`; never clean, reset, overwrite, stage or commit user runtime data.
10. These workflow rules do not relax the security contract: no process-wide Execution Gate; request-scoped enablement; one explicit approval per bounded immutable Operation; Backend authority; per-Action canonical validation, admission and fencing; timeout/cancellation; independent TCC; local-only visual evidence; independent outcome verification; no automatic replay of unknown side effects. No Action catalogue expansion or new native capability without an accepted ADR amendment.
11. Batches 2–7 must have repository-grounded scope and acceptance criteria recorded before implementation. Their numbering alone is never a specification.

#### Consequences

- Batch implementation is a coding phase with no test execution. Validation is a separate, developer-driven phase after the complete Batch is implemented.
- The default acceptance path is a small set of essential local tests, not a broad suite. Additional checks are requested only when a concrete failure or acceptance risk makes them necessary.
- This amendment replaces Amendment B's allowance for fast/narrow checks during implementation and its default single coherent suite. All other compatible governance and security requirements in Amendment B remain in force.

---

### Batch 2 — Dual Observation Runtime: Accessibility + local visual capture

**Date:** 2026-11-11  
**Status:** SOURCE IMPLEMENTED ON main; DIRECT/REGRESSION TESTS ADDED; LOCAL VALIDATION NOT RUN; LIVE macOS/TCC AND E2E ACCEPTANCE OPEN  
**Domain boundary:** One Operation-bound, local-only observation runtime coordinating two independently authorized and independently managed modalities: semantic macOS Accessibility (AX) observation and bounded local visual capture. This Batch is not the earlier process-identity hardening slice.

#### Current implementation (2026-11-11; source committed, local validation pending)

- Backend now binds optional Visual Capture consent to the authenticated Desktop Operation decision. Consent records contain the original approved proposal digest, Operation/request/conversation identity, the exact Operation goal/purpose, one application target, one-shot cadence and 30-second retention; the Backend adds the record to the canonical envelope and recalculates the Operation digest. The Provider's `local_capture_allowed` Boolean remains a request hint only.
- The Operation approval card exposes a separate default-off checkbox. Approving without checking it leaves the Operation digest unchanged and creates no Visual Capture grant. The consent cannot be granted for multiple application targets.
- The actual native capture client is the macOS Flutter Runner. Its ScreenCaptureKit path checks Runner Screen Recording TCC, requires the approved application to be frontmost and exactly one visible window for that application, captures one image with no audio/cursor, caps each dimension at 2048 pixels, and returns PNG bytes in memory. It never prompts for TCC from the capture call; the existing explicit Settings permission action remains the prompt path.
- Desktop invokes the independent observation callback after the bounded launch/focus Actions have succeeded and before Operation terminal finalization. AX uses the existing trusted observer with the request ID bound into ProcessManager; Visual Capture runs only when the Backend-issued consent record matches the exact Operation identity and original proposal digest. A modality failure does not trigger the other modality as fallback.
- `POST /api/v1/computer-use/operations/{operation_id}/observations` validates the active request, Operation identity/digest/deadline and consent before accepting an image. AX and Visual results have independent lifecycle state/timestamps/references. Image bytes are kept in a separate memory-only store (4 MiB per image, 4,194,304 pixels, 16 MiB aggregate, 64 entries, one capture per Operation, maximum 30-second TTL with active timer-based expiry and explicit cancellation cleanup; animated PNG chunks are rejected); the response exposes only opaque reference/digest/application/window metadata, never image bytes.
- Parent request cancellation cancels request-owned ProcessManager helpers and clears AX snapshots and visual evidence. Operation deadline expiry rejects observation and clears request-owned evidence. Native capture is a single bounded ScreenCaptureKit call with a 15-second Desktop timeout; a late native callback is not uploaded after the Desktop call has timed out.
- Added focused Backend and Flutter regression tests for consent binding/default-off behavior, independent modality lifecycle, image validation/ownership/cleanup, observation transport, runner ordering and native channel input validation.

## 2026-11-11 — ADR-076 Batch 2 Dual Observation Runtime (FOCUSED LOCAL TEST VALIDATION PASS; DEVELOPER-REPORTED)

- **Validated checkout:** `f4c46f7d3166ac2d9004d595fb61b41c7aa65926` (the developer confirmed this HEAD before running the focused suites; both test commands ran in that checkout).
- **Backend command** (from `backend/`):
  ```bash
  python -m unittest \
    tests.test_computer_use_visual_evidence_store \
    tests.test_computer_use_dual_observation_runtime \
    tests.test_computer_use_operation_store \
    tests.test_computer_use_operation_api \
    tests.test_task_api_cancellation \
    -v
  ```
  **40 tests PASS**, 0 failures/errors; reported runtime `0.090s`, final result `OK`.
- **Flutter command** (from `desktop/`):
  ```bash
  flutter test \
    test/computer_use_operation_service_test.dart \
    test/services/computer_use_operation_runner_test.dart \
    test/services/macos_visual_capture_service_test.dart \
    test/widgets/conversation_timeline_test.dart
  ```
  **35 tests PASS**; Flutter output: `+35: All tests passed!`.
- **Combined focused result:** **75/75 tests PASS** across the five Backend modules and four Flutter suites. The initial Backend invocation used `backend.tests.*` while already inside `backend/` and failed module import; the corrected `tests.*` invocation above ran the actual tests successfully.
- **Coverage represented:** bounded/in-memory Visual Evidence storage and PNG validation; independent AX/visual modality lifecycle, deadline and cancellation; Backend-bound explicit consent/digest checks; API result isolation and image-byte non-disclosure; cancellation cleanup; Desktop consent/runner/transport/native-channel contract and timeline regressions.
- **Evidence provenance:** commands and outputs were supplied by the developer from the local Mac terminal. The assistant did not execute these local tests.
- **Acceptance boundary:** focused local test validation PASS only. No full Backend/Flutter suite, formatter, analyzer, compile/build, live ScreenCaptureKit capture, actual responsible-client Screen Recording TCC attribution, or end-to-end Computer Use run is evidenced here. **Live macOS/TCC and E2E acceptance remain OPEN.**
- **Safety:** no `backend/data/` artifacts were cleaned, reset, staged or modified by this documentation update; no runtime source or test source was changed.


#### Repository findings (planning baseline)

1. The target-specific AX path is implemented by `MacOSAccessibilityObserver` and `macos_accessibility_observer.swift`. It reads a uniquely focused application window, returns bounded structured text/elements and process identity, and uses the request-scoped ProcessManager boundary.
2. The global read-only application/window inventory is implemented by the same trusted Swift helper under ADR-078. Reuse it; do not create a parallel AX observer or weaken global-vs-target-specific intent validation.
3. `ObservationSnapshotRegistry` is a bounded, expiring, in-memory registry for validated AX element snapshots. It is not an image store and must retain its element-identity and request-ownership guarantees.
4. `ComputerUseOperation.from_proposal` still includes `visual_observation.local_capture_allowed` in the canonical Operation envelope/digest, but this is only a Provider-originated request hint. Backend-authenticated Desktop consent is stored separately and bound to the original proposal digest; `remote_provider_disclosure_allowed=true` remains rejected.
5. Desktop `ComputerUseOperationRunner` now accepts the Boolean as request metadata only. The separate UI checkbox, Backend consent record and native Runner preflight gate are the authorization chain.
6. `TrustedCapabilityRegistry` and `EvidenceEnvelope` remain text-oriented. The new `VisualEvidenceStore` is separate and does not weaken text MIME validation or Provider-facing Action/evidence projections.
7. The ScreenCaptureKit capture call now runs in the Flutter Runner, the actual TCC client. Runner Screen Recording status remains diagnostic only; capture itself performs a passive `CGPreflightScreenCaptureAccess()` check and still requires the separate Operation consent.
8. ADR-073's text-only Provider boundary remains controlling: visual bytes MUST NOT enter local/remote Provider inference, conversation history, model context, telemetry or ordinary logs.

#### Decision and implementation scope

1. Implement a **Dual Observation Runtime** under the Backend-owned Operation/request identity. AX and Visual Capture are separate modality runtimes with separate result references, timestamps, capability checks, state transitions, cancellation, timeout/deadline handling and cleanup. The parent Operation coordinates them but MUST NOT collapse their lifecycle states into one shared success flag.
2. Reuse the existing AX observer, global inventory helper, ProcessManager attribution and `ObservationSnapshotRegistry`. Preserve intent admission, unique focused-window checks, process-instance binding, element identity and AX snapshot expiry. AX unavailability MUST NOT silently trigger Visual Capture.
3. Add a trusted local-only macOS Visual Capture adapter/helper. Before selecting its native API, verify macOS deployment target, SDK/toolchain and actual TCC responsible-process chain. Use a native bounded API supported by that target; do not use shell/screenshot CLI shortcuts or revive retired routes. Capture only the exact approved app/window/display scope. Whole-display capture requires that exact display scope in consent; never broaden an app/window request to the whole screen.
4. Visual Capture consent is independent from AX consent/permission. Provider-supplied `local_capture_allowed` is a request hint only. Desktop presents a separate explicit, default-off consent control disclosing target/scope, purpose, one-shot or bounded cadence, local retention and no Provider image disclosure. Backend constructs and binds the consent record to the exact Operation identity/digest from an authenticated Desktop decision; it never trusts Provider-supplied consent, identity, timestamps or approval state. Consent scope is immutable after Operation approval; material changes require a new Operation approval and consent.
5. Preserve the single Operation approval model. Visual consent is a distinct explicit decision within the Operation approval surface, not an implicit consequence of approving the Operation and not a per-Action approval prompt. The canonical Operation envelope/digest binds Backend-verified consent, scope and retention. Denied/not-requested consent disables Visual Capture without disabling eligible AX observation.
6. Keep TCC independent from MyAgent consent. AX requires Accessibility TCC; Visual Capture requires Screen Recording TCC for the actual responsible capture client. Neither TCC grant implies user intent or Operation consent. Runner-only status is diagnostic, not acceptance. No TCC database edits, permission bypass or inferred consent.
7. Give each modality an independent bounded lifecycle: `not_started → running → complete | partial | unavailable | failed | timed_out | cancelled | expired`. Reject illegal transitions and duplicate terminal completion. Each modality owns its timeout (bounded by Operation deadline), cancellation signal, resource owner and cleanup. Parent cancellation/deadline cancels both; a modality-local failure does not erase the other modality's valid result.
8. Capture one bounded frame per explicit Visual Capture request by default. No audio, video recording, continuous stream or background capture. Any repeated cadence must be bounded and included in approved consent. Enforce target identity, dimensions, encoded byte size, duration, concurrency and total memory budgets before retaining bytes.
9. Keep visual evidence local and ephemeral by default: request/Operation-bound opaque reference, digest, timestamp, exact target locator, completeness and short TTL in a bounded in-memory store; no implicit disk persistence. Use a separate visual-evidence contract/store or strictly type-separated extension. Do not broaden text-only `EvidenceEnvelope` MIME acceptance. Image bytes never appear in Provider-visible responses, Action results, logs or telemetry; only allowed bounded text/metadata may cross the text-only boundary.
10. Correlate without conflating: retain separate AX and visual references, timestamps, target identities, completeness and provenance. Represent complete/partial/unavailable per modality. No silent AX↔visual fallback, fabricated synchronization timestamp or claim that observations represent the same instant.
11. This Batch adds an observation runtime/Operation consent contract, not a new Action type. Do not expand Action or durable Operation Action catalogues, add native input, permit arbitrary scripts, restore a global Execution Gate or change `backend/data/`. Existing request-scoped enablement, one Operation approval, Backend authority, per-Action controls, TCC, cancellation, deadlines and independent verification remain mandatory.

#### Dependencies

- Existing `MacOSAccessibilityObserver`, `macos_accessibility_observer.swift`, `ObservationSnapshotRegistry`, `ProcessManager` and ADR-078 global inventory.
- Canonical Operation envelope/digest in `operation_models.py`, durable approval/Operation storage, authenticated Operation API and Backend composition.
- `TrustedCapabilityRegistry` and evidence provenance, with a type-separated image retention/MIME boundary rather than weakening text evidence.
- Desktop Operation service, single-approval surface, Runner orchestration and macOS `com.myagent/backend-supervisor` method channel.
- macOS deployment target, SDK availability and actual responsible-process TCC behavior; verify these before choosing the capture API.

#### Affected files

- Backend existing integration: `backend/agent/computer_use/operation_models.py`, `capability_registry.py`, `evidence.py`, `macos_accessibility_observer.py`, `macos_accessibility_observer.swift`, `observation_snapshot_registry.py`, `backend/core/agent_container.py`, `backend/api/computer_use_approvals.py`.
- Backend new bounded components: `backend/agent/computer_use/visual_evidence_store.py` and `dual_observation_runtime.py`; these remain separate from the AX snapshot registry and text-only EvidenceEnvelope.
- Backend direct/regression tests: existing AX, capability-registry, Operation-store and Operation-API suites plus `backend/tests/test_computer_use_visual_evidence_store.py` and `test_computer_use_dual_observation_runtime.py`; consent, API and cleanup regressions are added to `test_computer_use_operation_store.py`, `test_computer_use_operation_api.py`, and `test_task_api_cancellation.py` (including process cancellation and AX/visual evidence cleanup).
- Desktop integration: `desktop/lib/services/computer_use_operation_service.dart`, `computer_use_operation_runner.dart`, `macos_visual_capture_service.dart`, `desktop/lib/widgets/conversation_timeline.dart`, `desktop/lib/main.dart`, `desktop/macos/Runner/AppDelegate.swift`, and `backend/api/task.py` for request-cancellation cleanup.
- Desktop direct/regression tests: existing Operation runner, timeline and Operation service suites now cover consent-default-off, independent observation ordering and local image transport; `desktop/test/services/macos_visual_capture_service_test.dart` covers the native channel contract. Actual ScreenCaptureKit/TCC acceptance remains a manual macOS gate.
- Architecture/operational contracts: this ADR, `docs/02_SYSTEM_ARCHITECTURE.md`, `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`, and a focused Dual Observation/Visual Evidence protocol document if a cross-component contract is introduced.

#### Direct and regression tests

1. AX-only Operation succeeds when Visual Capture is not requested or consent is denied; no visual helper is invoked.
2. Visual-only observation proceeds with AX trust unavailable only when exact visual consent, target scope and responsible-client Screen Recording TCC are valid; AX failure never auto-starts it.
3. AX and Visual Capture independently succeed, fail, become unavailable, time out or cancel; each retains its own terminal state and cleanup. Parent cancellation/deadline cancels both.
4. Missing Backend-verified Desktop consent, Provider-forged consent, stale/foreign Operation identity, altered digest, broader target, expired consent or missing TCC fails closed before capture.
5. AX/visual target mismatch, ambiguous app/window/display identity, unsupported API, malformed helper output and helper crash cannot produce trusted evidence.
6. Visual evidence enforces request/Operation ownership, opaque references, SHA-256 integrity, MIME/type separation, byte/pixel/duration/concurrency limits, TTL expiry and memory cleanup; cross-request reads and replay fail closed.
7. Image bytes never appear in Provider request/context, Action result, conversation history, telemetry or logs; only explicitly allowed text metadata crosses the existing text-only boundary.
8. Dual results preserve independent timestamps, references, completeness and provenance. Partial success is represented accurately; no silent fallback or false synchronization.
9. Existing AX focused-window, global inventory, snapshot identity/revalidation, Operation approval/digest, cancellation, deadline, terminal fencing and no-replay regressions remain green.
10. Desktop consent is default-off, clearly scoped and tied to the exact Operation; approving without selecting Visual Capture never grants capture consent. TCC prompts occur only after a separate explicit user action.

#### Acceptance criteria

- One approved Operation can coordinate AX and local Visual Capture without merging their authorization or lifecycle state.
- Visual Capture is impossible without explicit Backend-verified per-Operation consent AND the actual capture client's Screen Recording TCC grant.
- AX and Visual Capture are independently startable, stoppable, cancellable, time-bounded and terminally reported; parent cancellation/deadline cleans up both.
- AX remains the preferred semantic source; Visual Capture is explicitly requested and never an automatic fallback.
- Capture is restricted to approved app/window/display scope and bounded frame/byte/pixel/time/resource limits.
- Visual bytes remain local, ephemeral and inaccessible to Provider inference, conversation history, logs and telemetry.
- Text-only Provider boundary, Action catalogue, one-Operation approval, request identity, Backend authority, Execution Gate removal and `backend/data/` preservation remain intact.
- All production code, integration wiring and direct/regression tests are committed before one coherent developer-run local validation. macOS/TCC and E2E acceptance are separate evidence gates.

#### Explicit non-goals

- Sending image bytes to local/remote Provider inference or adding multimodal Provider support.
- Continuous video/audio, background/ambient monitoring, unbounded capture loops or implicit whole-display capture.
- Silent AX-to-visual or visual-to-AX fallback.
- New Computer Use Actions, native mouse/keyboard input, arbitrary shell/AppleScript, global execution gates or replacement toggles.
- Screenshot disk persistence/history, telemetry or Provider-facing image URLs/attachments.
- Replacing the existing AX observer, ADR-078 inventory or AX snapshot registry.

#### Prior process-identity hardening — separate maintenance work, NOT Batch 2

The macOS process-identity hardening committed in `0df1c220541fe7d01a89ae5b165013ae5ea8bc4c` / `25f48a0a1382275063332fca5d29216754f0d7a2` remains as independent adapter hardening. Its 34/34 focused Backend tests validate only exact process selection/PID continuity and related regressions. They do **not** implement, validate or close Dual Observation Runtime. Preserve that code unless a later source review demonstrates a specific conflict; do not revert it merely to relabel the Batch.
---

## 2026-11-09 — ADR-073/ADR-075 execution-gate reconciliation (SUPERSEDED)

**Status:** SUPERSEDED BY ADR-076 AMENDMENT A.

This historical entry recorded a temporary default-off process gate and local opt-in. It is not a current requirement. ADR-076 Amendment A is controlling: remove `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` and every process-wide/default-off/opt-in replacement. Computer Use execution is governed by request-scoped enablement, explicit Operation approval, canonical Action validation, durable admission, cancellation, timeout, TCC and outcome/evidence verification. This historical reconciliation MUST NOT be used to reintroduce a process-level gate.
---


### Batch 3 — Target Resolution: Operation-bound semantic and visual targets

**Date:** 2026-11-11  
**Status:** SCOPE ACCEPTED BY PRODUCT OWNER; SOURCE AND DIRECT/REGRESSION TESTS IMPLEMENTED; FOCUSED LOCAL VALIDATION PASS (DEVELOPER-REPORTED, 48/48); NATIVE PRE-DISPATCH CONSUMER INTEGRATION IS A BATCH 4 DEPENDENCY  
**Domain boundary:** Convert existing request-owned AX observations and Operation-owned local Visual Evidence into immutable, Operation-scoped semantic/visual target locators. This Batch does not add or enable any Action and does not dispatch native input.

#### Repository-grounded dependencies

- **Batch 1:** canonical ComputerUseOperation envelope/digest, approval record, request/conversation/Provider/model identity and request-scoped lifecycle.
- **Batch 2:** ObservationSnapshotRegistry with request ownership, AX element/process/window identity and bounded TTL; VisualEvidenceStore with exact Operation/approval/request/conversation/digest ownership, one-shot PNG retention and cleanup.
- Existing MacOSAccessibilityObserver.revalidate_target and MacOSPointerKeyboardAdapter.revalidate_observation_target remain the trusted live AX revalidation implementation. Batch 3 reuses that boundary through a trusted callback; it does not fork the observer or weaken exact process/window/element checks.
- Batch 4 consumes the semantic and visual binding contracts at the native-input boundary. Batch 5 may use the returned target binding references when an Action descriptor, adapter, policy and verifier are all ready. Neither is a prerequisite for resolving and testing the bindings themselves.

#### Scope and decisions

1. Add OperationTargetResolver as a Backend-owned service. Every resolution requires a current trusted Operation record and RequestState, exact conversation identity, approved/executing Operation state, valid canonical Operation digest, matching request/Provider/model identity and exact application_targets membership. Provider-supplied target refs, process identity, approval state, consent or digest claims are never authority.
2. Semantic target resolution requires a complete, request-owned AX snapshot and one uniquely identified element in the exact application/window. Require both PID and process-instance identity, stable AX identifier and exact element identity. No index-path fallback is allowed in the Operation target resolver. Truncated, ambiguous, foreign, incomplete or expired snapshots fail closed.
3. Enforce source-time freshness independently of registry insertion time: AX observed_at must be no older than 30 seconds and no more than 2 seconds in the future. The existing monotonic registry TTL remains an additional expiry bound.
4. Produce a deterministic SHA-256 semantic-target:v1 binding reference over the exact Operation ID/digest, request/conversation, observation reference, app/window/element identity, process identity, source timestamp and semantic identity. This reference is a locator, not an authorization token.
5. Visual target resolution requires metadata for the exact Visual Evidence reference whose Operation ID, approval ID, request ID, conversation ID and Operation digest match the current trusted record. Require the approved application target, local_capture_allowed=true and remote_provider_disclosure_allowed=false. Metadata access returns no image bytes.
6. Store validated PNG width/height in Visual Evidence metadata. A visual target consists of integer pixel coordinates within the exact evidence image bounds, exact native window ID, image SHA-256, source timestamp and expiry. Out-of-bounds, expired, foreign, changed or mismatched evidence fails closed.
7. Produce a deterministic SHA-256 visual-target:v1 binding reference over the exact Operation/evidence/window/image/coordinate identity. Pixel coordinates are image-relative only; they MUST NOT be dispatched as Quartz screen coordinates. Window/display geometry lookup and image-to-screen coordinate conversion belong to Batch 4.
8. Both semantic and visual revalidation require the current Operation/RequestState context again. Semantic revalidation re-resolves the still-fresh AX binding and invokes the existing trusted live AX revalidator immediately before dispatch. Visual revalidation rechecks exact live evidence metadata and requires a trusted native callback to confirm the same live application/window identity immediately before dispatch.
9. Revalidation failure, stale evidence, identity drift, callback exception, missing evidence, ambiguous target or Operation digest/policy/request drift returns a closed failure. A binding never bypasses Action catalogue admission, ActionValidator, Operation-scope checks, cancellation/fencing, timeout, TCC or independent outcome verification.
10. Preserve Batch 2 one-shot visual evidence, local-only image handling, separate consent and TCC. Do not persist image bytes or add screenshot fallback, remote image disclosure, new Action types, native input, UI controls, global execution switches or changes to backend/data/.

#### Affected source and test files

- Modify backend/agent/computer_use/observation_snapshot_registry.py for source-timestamp freshness enforcement.
- Modify backend/agent/computer_use/visual_evidence_store.py to expose exact-owner, image-free metadata including validated PNG dimensions.
- Add backend/agent/computer_use/operation_target_resolution.py for Operation-bound semantic/visual binding and revalidation contracts.
- Add backend/tests/test_computer_use_operation_target_resolution.py for positive binding, stale/foreign/tampered scope, pixel bounds and live-revalidation regressions.
- Existing direct Batch 2 tests remain required regressions: test_computer_use_observation_snapshot_registry.py and test_computer_use_visual_evidence_store.py.

#### Acceptance criteria

- A semantic target resolves only from a fresh, complete, uniquely addressable AX snapshot owned by the exact active Operation request and approved application scope.
- A visual target resolves only from live, exact-identity Visual Evidence owned by the exact approved Operation; image dimensions and integer pixel coordinates are validated.
- Revalidation rechecks current Operation/request identity and requires a positive trusted live native callback. Stale, cancelled, changed, foreign or ambiguous state fails closed.
- Target binding references are deterministic, immutable and include the Operation digest and source evidence identity; they are not approval or execution authority.
- No image bytes or visual pixels cross into Provider context, Action result, conversation history, telemetry or logs.
- Existing AX snapshot and visual evidence ownership/TTL/cleanup regressions remain intact. No Action catalogue or native input behavior changes in this Batch.
- All production and direct/regression test-source edits are complete before validation. Essential local tests are developer-run on macOS, one command at a time. macOS/TCC and complete E2E acceptance remain separate gates.

#### Explicit non-goals

- Adding CLICK, TYPE_TEXT, PRESS_KEY, SCROLL, DRAG or any other Action to the durable Operation catalogue.
- Mapping image-relative pixels to global Quartz coordinates or dispatching CGEvents; Batch 4 owns this.
- Changing the legacy Chat Computer Use path or replacing the existing AX observer/revalidation implementation.
- Provider-facing target identity, image bytes, screenshot URLs or remote visual inference.
- Treating a target binding as consent, approval, policy authorization or evidence of a successful side effect.

#### Implementation record

- Source changes add a 30-second source-timestamp freshness check for AX target binding, exact-owner visual metadata with PNG dimensions, and a Backend Operation target resolver for semantic and image-relative visual targets.
- Direct/regression test source covers Operation digest/scope binding, stale AX observations, exact visual evidence ownership, coordinate bounds and live revalidation.
- **Focused local validation PASS (developer-reported): 48/48 tests** across five suites, run from the repository root on the developer's Mac, one command at a time: `pytest -q backend/tests/test_computer_use_operation_target_resolution.py` (5 passed); `pytest -q backend/tests/test_computer_use_observation_snapshot_registry.py` (19 passed); `pytest -q backend/tests/test_computer_use_visual_evidence_store.py` (7 passed); `pytest -q backend/tests/test_computer_use_operation_action_execution.py` (9 passed); `pytest -q backend/tests/test_computer_use_operation_terminal_verification.py` (8 passed). All five commands returned zero failures/errors.
- This evidence closes the focused Batch 3 local test gate only. Formatter, analyzer, compile/build, live native macOS/TCC, actual native pre-dispatch consumer integration and full Computer Use E2E acceptance are not evidenced here and remain open. Batch 4 remains responsible for Quartz coordinate mapping and trusted native-window revalidation; Batch 5 for Action catalogue consumption.
- No runtime or user data under backend/data/ was changed.


### Batch 4 — Native Input: constrained Swift/Quartz event adapter

**Date:** 2026-11-11  
**Status:** SCOPE ACCEPTED BY PRODUCT OWNER; SWIFT/QUARTZ HELPER, TYPED PYTHON ADAPTER AND FOCUSED TEST SOURCE IMPLEMENTED; FOCUSED LOCAL VALIDATION PASS (DEVELOPER-REPORTED, 14/14 PYTHON TESTS + SWIFT TYPE-CHECK); PRODUCT ACTION INTEGRATION DEFERRED TO BATCH 5  
**Domain boundary:** Add a Backend-owned, fixed-purpose macOS native input adapter implemented by a bounded Swift helper using Quartz CGEvent. This is a low-level capability boundary only. It does not add an Action to the durable catalogue, expose an HTTP/Flutter invocation path, or wire native dispatch into the product lifecycle.

#### Repository-grounded dependencies

- Batch 3 `OperationTargetResolver` semantic and visual target bindings, including Operation digest/request/approval identity, AX freshness, exact Visual Evidence ownership, pixel bounds and revalidation callbacks.
- Existing `ProcessManager` request-scoped cancellation, timeout, bounded stdin/stdout/stderr and process cleanup.
- Existing `MacOSAccessibilityObserver` and AX observation schema: stable AXIdentifier, process-instance identity, window/element role/label and global-point bounds.
- Existing Desktop ScreenCaptureKit capture contract: exact native `SCWindow.windowID`, bounded PNG dimensions (capture is scaled to at most 2048 points per dimension), app bundle identity and one-shot local evidence.
- Existing `ComputerUseOperation` approval/digest and Action execution/verifier boundaries. The new adapter is not an alternate execution authority.

#### Scope and decisions

1. Add a new standalone Swift helper and typed Python adapter. Do not modify or repurpose the legacy `macos_unicode_input.swift`, `MacOSPointerKeyboardAdapter` or the AppleScript/System Events path. The new API must not invoke `osascript`, `NSAppleScript`, a shell, or arbitrary executable/argument values.
2. Support exactly three internal command forms: semantic-target left click; visual-target left click; semantic-target allowlisted key press. No text insertion, arbitrary Unicode, key chords/modifiers, arbitrary virtual key codes, right/middle click, double click, drag, scroll or raw event flags. In particular, `TYPE_TEXT` is explicitly out of scope.
3. A semantic command is constructed only from a trusted `SemanticOperationTarget`. The Python adapter must call `OperationTargetResolver.revalidate_semantic_target`; its trusted callback invokes the Swift helper, which independently checks the exact bundle ID, PID and process-instance launch identity, current frontmost process, exact AX window identity, unique stable AXIdentifier, role/label, enabled state and unchanged bounded AX geometry immediately before creating/posting events. No index-path fallback is allowed.
4. Semantic click location is derived only from the center of the live revalidated AX element bounds. Provider-supplied or standalone coordinates are rejected. The point must be finite, bounded and contained by the same live AX window.
5. A visual command is constructed only from a trusted `VisualOperationTarget`. The Python adapter must call `OperationTargetResolver.revalidate_visual_target`; its trusted live-window callback invokes the Swift helper. The helper must locate exactly one on-screen CoreGraphics window with the exact native window ID, owner process and approved bundle ID, require that app to be frontmost, read its current window frame, and map the in-bounds image-relative pixel to a global point using the current frame-to-image scale. Missing, duplicated, hidden, changed or out-of-frame windows fail closed.
6. Key input is a single down/up pair for a fixed non-destructive navigation allowlist (Tab, Escape, arrows, Home, End, Page Up and Page Down). Return/Enter, Delete/Backspace, Space, modifiers and all unspecified keys are excluded. Revalidate the semantic target and frontmost process immediately before posting to the exact PID.
7. Before any event, require passive `CGPreflightPostEventAccess()`; semantic commands additionally require `AXIsProcessTrusted()`. Never trigger permission prompts. Permission denial returns a typed failure and dispatches no event. TCC grants never substitute for Operation approval.
8. Validate strict per-command JSON key sets and types in both Python and Swift. Bound payload to 16 KiB, output to 4 KiB, timeout to 1–15 seconds, app/identity string lengths, image dimensions/pixel budget, window bounds and all numeric values. Reject booleans where integers are required, non-finite coordinates, control characters, unknown fields and malformed JSON.
9. Run the helper only through the injected trusted `ProcessManager`, with the current request ID set for cancellation. No direct `subprocess` fallback. Validate the helper path as a regular non-symlink file. Do not log payloads, labels, image metadata, keys or OS errors; expose only bounded typed status codes.
10. Construct both mouse down/up events before posting either. For keys, construct both key-down/key-up events before posting. If event construction or any preflight/revalidation fails, post nothing. Once the first event is posted, report dispatch as unverified; never claim the resulting UI effect succeeded.
11. Keep this adapter disconnected from `MacOSComputerAdapter`, the legacy Chat Action path, the durable Operation Action descriptor builder/catalogue, API routes and Desktop UI in Batch 4. Batch 5 may integrate it only after the descriptor schema, ActionProtocol adapter, policy, cancellation/fencing and independent verifier are ready.
12. Preserve the existing text-only Provider boundary, local-only visual evidence, separate consent/TCC, one Operation approval and independent outcome verification. No Action catalogue expansion, global execution switch, app activation, screenshot fallback, Provider image disclosure, or `backend/data/` changes.

#### Affected source and test files

- Add `backend/agent/computer_use/macos_native_input.swift` — strict JSON protocol, process/window/AX validation, bounded coordinate conversion and fixed CGEvent event set.
- Add `backend/agent/computer_use/macos_native_input.py` — typed request/adapter, target-resolver callback integration and ProcessManager-only helper invocation.
- Add `backend/tests/test_computer_use_macos_native_input.py` — exact schema, input bounds, target revalidation, process cancellation/timeout/failure and no-dispatch-on-rejection tests.
- Do not modify legacy `macos_unicode_input.swift`, `macos_adapter.py`, Action catalogue, Desktop method channel or `backend/data/` in this Batch unless source audit proves a required shared contract change and it is recorded before implementation.

#### Acceptance criteria

- Only the three enumerated internal command forms can be represented; every extra field or unsupported event is rejected in Python and Swift.
- Semantic input is bound to a current Operation target and revalidated against the exact live AX element/process/window immediately before dispatch.
- Visual input is bound to exact Operation-owned evidence and revalidated against the exact live native window; image pixels are mapped using current native window geometry, not guessed screen coordinates.
- The helper never activates an app, invokes AppleScript/System Events, executes arbitrary commands, types text, or posts an event after failed permission/identity/geometry checks.
- ProcessManager cancellation and timeout terminate the helper; malformed or unexpected helper output fails closed.
- Python unit tests and macOS Swift type-check pass locally. These prove the adapter contract only; actual TCC attribution and real UI interaction remain Batch 7 E2E gates.
- No new Action is enabled and no production Operation/Chat path can reach the adapter until Batch 5.

#### Implementation record

- Added `backend/agent/computer_use/macos_native_input.swift`: strict per-mode JSON schemas; passive Post Event/Accessibility permission checks; exact app/PID/process-instance/frontmost/window/AX identity checks; semantic element role/label/enabled/bounds verification; visual native-window ownership and z-order checks; image-pixel-to-current-window-frame mapping; fixed left-click and allowlisted key down/up events posted to the exact PID.
- Added `backend/agent/computer_use/macos_native_input.py`: typed semantic/visual target methods, Batch 3 resolver revalidation callbacks, strict bounded JSON request/response validation, fixed `/usr/bin/swift` invocation through request-scoped ProcessManager only, and explicit unknown-dispatch errors for timeout/cancellation/ambiguous helper receipts.
- Added `backend/tests/test_computer_use_macos_native_input.py` with 13 focused tests for semantic/visual dispatch payloads, fixed key allowlist, revalidation no-dispatch, permission/helper rejection, malformed/unknown output, cancellation/timeout, platform and timeout bounds, and exclusion of AppleScript/TYPE_TEXT.
- The new adapter is deliberately not imported by or wired into `MacOSComputerAdapter`, Action descriptors/catalogue, Operation execution API or Desktop UI. The legacy `macos_unicode_input.swift`, `macos_adapter.py`, AppDelegate and `backend/data/` remain unchanged.
- **Focused local validation PASS (developer-reported):** on the local Mac, `swiftc -typecheck backend/agent/computer_use/macos_native_input.swift` completed without diagnostics; `pytest -q backend/tests/test_computer_use_macos_native_input.py` reported **14 passed in 0.06s**. The Python run includes the visual-click dispatch-to-resolved-PID regression added in source commit `4b7cefb947d4bb8b02e634d4e7dc9bdfc3261e29`. This proves the focused adapter contract only. Formatter, analyzer, broader compile/build and native dispatch were not run as part of this evidence.
- Dispatch receipts are explicitly `dispatch_unverified`; native macOS/TCC and actual UI side-effect acceptance remain Batch 7 gates.

#### Explicit non-goals

- `TYPE_TEXT` or any Unicode/text injection (deferred; do not reopen it in this Batch).
- New durable Action types, Action descriptors, policy allowlists, approvals, HTTP routes, Flutter controls or product dispatch integration.
- Application launch/focus/activation, arbitrary shell/AppleScript, global input hooks, raw CGEvent flags, modifier combinations or unrestricted keyboard/mouse control.
- Independent success verification; a CGEvent receipt is dispatch-only evidence.
- Actual user-facing macOS/TCC acceptance or full E2E acceptance; Batch 7 owns those gates.

### Batch 5 — Extensible durable Action runtime pipeline

**Date:** 2026-11-11  
**Status:** IMPLEMENTED; FOCUSED BACKEND LOCAL VALIDATION PASS (DEVELOPER-REPORTED); LIVE macOS/TCC AND E2E REMAIN OPEN  
**Domain boundary:** Complete the backend-owned path from immutable Action descriptor specification through effective policy/capability authorization, target revalidation, trusted adapter dispatch and independent postcondition verification. This Batch establishes extension contracts; it does not authorize additional Actions by merely registering metadata.

#### Decision

1. Treat `ActionDescriptorSpec` as the single backend-owned semantic contract for an Action: exact parameter schema, effect, target kind/strategy/scope projection, intent guard, adapter operation, required capabilities, risk class, cancellation requirement, timeout ceiling, preconditions and independent verifier/postcondition identity.
2. Make the Action catalogue, target-binding strategy registry and semantic-intent guard registry immutable injectable Backend dependencies. Provider output cannot register specs, strategies, guards, capabilities, adapters or verifiers. The default catalogue remains closed to only the Actions explicitly reviewed and currently enabled.
3. Resolve a trusted runtime binding by the spec's exact `adapter_operation` and `verifier_source`. A binding must declare trusted adapter identity, capabilities, supported risk classes, timeout ceiling and cancellation support, and provide separate policy authorization, target revalidation, dispatch and verification callbacks. Missing or mismatched bindings fail closed.
4. At execution, re-derive the descriptor from the durable Operation and current RequestState; verify the immutable descriptor digest; resolve the runtime binding; enforce current policy and required capability subset; enforce risk, cancellation and timeout constraints; revalidate the target against current Operation/RequestState and the trusted platform adapter; only then dispatch.
5. Adapter dispatch receipts are never success evidence. Invoke the independently registered verifier selected by the spec's exact `verifier_source`; require fresh, complete, request-bound, trusted-source evidence and exact postcondition identity before recording a terminal Action outcome. Unknown dispatch or unverifiable outcome is never automatically replayed.
6. Keep target strategies and intent guards extensible through trusted registration, not switch statements in the execution use case. A new Action may require a new enum/policy declaration and trusted spec/strategy/guard/runtime bindings, but must not require rewriting the durable execution lifecycle.
7. Capability declarations for side-effect dispatch are separate from read-only evidence capabilities. A read-only evidence registration cannot authorize an adapter side effect. Effective policy fingerprints include the adapter's execution-capability/risk surface so persisted Operations fail closed on capability drift.
8. The current macOS runtime binding remains limited to the two already-reviewed application Actions. This Batch does not enable CLICK, PRESS_KEY, TYPE_TEXT, workspace mutation, destructive actions, shell execution, AppleScript, arbitrary event dispatch or new API/UI surfaces. Batch 4 native input remains unreachable from durable Operation execution until a future Action receives a complete target, policy, capability, adapter, cancellation and independent verifier contract.
9. Preserve one approval per immutable Operation, request-scoped enablement/fencing, cancellation and deadline behavior, local-only visual evidence, TCC separation, Backend authority and `backend/data/` preservation.

#### Acceptance criteria

- Catalogue, target strategy, intent guard and runtime registries are immutable and reject duplicate, malformed or Provider-controlled registrations.
- Runtime resolution is spec-driven, not a hardcoded Action switch; missing adapter/verifier/capability/risk/cancellation/timeout declarations fail closed.
- Policy authorization and target revalidation execute after descriptor re-derivation and before the dispatch boundary.
- Adapter dispatch is selected by the trusted spec binding; independent verification is selected by the trusted verifier binding and exact postcondition ID.
- Unknown outcomes retain the existing no-replay and request-fence safety semantics.
- Tests demonstrate registration and execution contracts for a synthetic future Action without enabling it in the production catalogue.
- Existing launch/focus descriptor compatibility, durable digest, cancellation, timeout, evidence persistence and terminal-ledger regressions remain intact.
- All production and direct/regression test-source edits are complete before local validation. Validation is developer-run on macOS, one command at a time. Actual native CGEvent/TCC and full Computer Use E2E remain Batch 7 gates.

#### Explicit non-goals

- Enabling additional production Action types or adding CLICK/PRESS_KEY/TYPE_TEXT to the current catalogue.
- Treating capability metadata, target binding references or dispatch receipts as approval or success evidence.
- Weakening Operation approval, Action admission, request fencing, TCC, evidence ownership or cancellation.
- Adding global execution gates, Provider-facing runtime registration, arbitrary scripts, native-input fallback or changes to `backend/data/`.

#### Implementation and validation outcome

- Implemented the immutable/injectable spec, target-strategy, intent-guard and runtime registries; spec-driven authorization, target revalidation, dispatch and independent verifier resolution; and pre-dispatch live Operation/RequestState checks. The durable execution lifecycle no longer requires a hardcoded action switch for each extension.
- Production runtime remains intentionally restricted to the previously reviewed Launch/Focus Actions. No additional Action was enabled; Batch 4 Native Input remains disconnected from durable Operation execution. A future Action still requires its own complete schema, intent guard, target binding, policy/capability, adapter, cancellation and independent-verifier contract.
- Developer-reported focused validation on `232a12d168c9ff83ed397018ef4f5ac5da211ba7`: 57 passed and 23 subtests passed across the five focused Backend suites. The unavailable-verifier regression passed independently. Exact evidence and the transient first grouped-run failure are recorded in `docs/history/VALIDATION_LOG.md`.
- This closes Batch 5's focused Backend validation gate only. Real native dispatch, macOS TCC attribution, UI side-effect verification and full Computer Use E2E remain Batch 7 gates.


### Batch 6 — Operation Session Orchestrator and backend-enforced sequencing

**Date:** 2026-11-11  
**Status:** SCOPE ACCEPTED BY PRODUCT OWNER; IMPLEMENTATION IN PROGRESS; LOCAL VALIDATION PENDING  
**Domain boundary:** Execute the already-approved multi-step Action plan as one bounded Operation session. Reuse the existing Desktop ComputerUseOperationRunner as the sequential driver; strengthen Backend admission so a Desktop caller cannot bypass trusted Action dependencies or reorder dependent steps. The Backend remains the sole authority for Operation scope, per-Action admission/dispatch, cancellation fences, deadlines and independent outcomes.

#### Decision
1. One Operation approval authorizes only the immutable Operation envelope. The session runner may execute multiple Actions only when each Action type/effect/target is already inside that envelope; it cannot add, rewrite or broaden scope.
2. Action ordering/dependency is trusted catalogue metadata, not Provider output or a Desktop-authored plan. Add a bounded required_prior_action_types field to ActionDescriptorSpec. Dependencies are conditional: a prerequisite must already have independently verified success only when that prerequisite is also included in this Operation's allowed_action_types. This preserves a valid focus-only Operation while requiring Launch success before Focus when both are approved.
3. Enforce prerequisites inside the durable store's atomic Action-admission lock. A dependent Action is admissible only after every in-scope prerequisite has a durable succeeded outcome, outcome_verified=true and an evidence reference. The existing one-in-flight Action/request fence and previous-ledger-entry success rule remain mandatory.
4. The existing Desktop runner remains a bounded sequential coordinator: derive only the supported plan from the canonical Operation envelope; use stable per-sequence idempotency keys; execute only Backend-returned Action IDs; continue only after verified success; resume only a verified-success ledger prefix; stop on rejection, cancellation, deadline, failed/unknown outcome or ambiguous transport; request terminal verification only after all planned Actions succeed.
5. Extend the existing explicit intent guard only for an unambiguous compound user request that explicitly asks to open/launch one named application and then focus that same application. A generic launch request must not imply focus intent.
6. No new API route, approval surface, Operation identity, mutable session state, retry/reconciliation loop or execution authority is introduced. The existing request/Operation identity, approval ID/digest, workspace/policy binding, target/effect/action scope, max-action count, deadline, cancellation, TCC, evidence and terminal-verification contracts remain unchanged.

#### Acceptance criteria
- Catalogue dependency metadata is immutable, validated, references only registered Actions and rejects cycles/self-dependencies.
- Backend rejects Focus-first admission when Launch is also in the approved Action scope, even if a caller bypasses the Desktop runner; rejection creates no ledger entry and no execution fence.
- After Launch has independently verified success and its exact request fence is released, Focus can be admitted under the same Operation/approval/digest.
- A Focus-only Operation remains admissible when Launch is not in its approved Action scope.
- Compound launch-and-focus intent is accepted only when both verbs and the same target are explicit; launch-only intent cannot authorize Focus.
- Existing Desktop sequential-runner behavior remains: verified-prefix resume, stable idempotency, no duplicate dispatch, stop-on-first-failure/unknown, and final verification after all steps.
- Existing Operation scope, cancellation, deadline, identity, durable ledger and outcome-verification regressions remain intact. No additional production Action is enabled.

#### Explicit non-goals
- Enabling CLICK, PRESS_KEY, TYPE_TEXT, workspace mutation, destructive Actions, shell/AppleScript or arbitrary event dispatch.
- Expanding any Operation's action/effect/target/content/path scope after approval.
- Moving native dispatch or trusted verification into Desktop, or making Desktop execution responses authoritative.
- Adding parallel Action execution, automatic retries, replanning, rollback or UNKNOWN reconciliation.
- Changing backend/data/, process-wide gates, TCC permissions or visual-evidence disclosure policy.

#### Planned source/test boundary
- Backend: Action descriptor catalogue, atomic Operation Action admission/store, compound explicit intent guard.
- Tests: catalogue dependency validation; intent parsing/guard regressions; Backend admission ordering/focus-only behavior; existing Desktop Operation runner regression suite.
- Primary validation is developer-run locally after all source and test-source changes are complete, one command at a time.

#### Implementation and focused validation — 2026-11-11

- Source/test commit `88a248d252ce9366f16dcd7178b2b178dbff56e6` adds immutable catalogue prerequisite metadata, cycle/self/unknown-dependency validation, atomic durable-store admission enforcement, injected trusted catalogue resolution, and explicit compound launch-and-focus intent parsing/guarding.
- Hardening commit `e636babb4d8192730db8a0b7403769b8ecd01abe` makes malformed dependency metadata fail with validation errors rather than incidental type errors and tightens evidence-reference validation.
- Developer-reported local Backend validation on `e636babb4d8192730db8a0b7403769b8ecd01abe`:
  `pytest -q backend/tests/test_computer_use_action_descriptor_catalogue.py backend/tests/test_computer_use_application_intent.py backend/tests/test_computer_use_action_descriptor_builder.py backend/tests/test_computer_use_operation_action_admission.py backend/tests/test_computer_use_operation_store.py backend/tests/test_computer_use_operation_api.py backend/tests/test_computer_use_operation_action_runtime.py backend/tests/test_computer_use_operation_action_execution.py backend/tests/test_computer_use_outcome_verification.py backend/tests/test_computer_use_operation_terminal_verification.py`
  — **131 passed, 48 subtests passed in 0.73s**.
- Developer-reported local Flutter validation from `desktop/` on the same source HEAD:
  `flutter test test/services/computer_use_operation_runner_test.dart test/widgets/conversation_timeline_test.dart test/computer_use_operation_service_test.dart`
  — **32 tests passed** (`All tests passed!`).
- Evidence was supplied by the developer from the local Mac terminal; the assistant did not execute these commands. No test, formatter, analyzer, compile or build was run by the documentation update.
- This closes Batch 6's focused Backend and Desktop orchestration validation gates only. It does not establish full Backend/Flutter suite coverage, real macOS native dispatch, TCC attribution, live UI side effects or end-to-end Computer Use acceptance; those remain Batch 7.
- No `backend/data/` files were changed, staged, restored, cleaned or committed.

---

## ADR-075 — Action-specific semantic intent binding for Computer Use

**Date:** 2026-11-05
**Status:** PARTIAL IMPLEMENTATION (BATCHES 1A–1C AND 2A–2F IMPLEMENTED AND LOCALLY VALIDATED BY DEVELOPER; BATCH 2G BACKEND IMPLEMENTATION/LOCAL VALIDATION COMPLETE, DEVELOPER-REPORTED; BATCH 2H TCC PREFLIGHT AND HELPER ACCESSIBILITY TRUST OBSERVED, DEVELOPER-REPORTED; ACTUAL DEBUG APP RESPONSIBLE-CLIENT/TCC, AUTOMATION AND ADR-073 E2E ACCEPTANCE OPEN); LIVE macOS/TCC AND ADR-073 E2E ACCEPTANCE OPEN

### Batch 2H — macOS TCC preflight diagnostic (PYTHON VALIDATION DEVELOPER-REPORTED PASS; SWIFT RETEST PENDING)

- Added a developer-invoked Swift Accessibility trust probe and strict Python wrapper. The default invocation is read-only and never prompts; an explicit `--request-accessibility` option is required before macOS may display the Accessibility permission prompt.
- The result is bound to the helper process PID/path and reports parent process metadata for correlation. It does not claim that the helper, Backend, Flutter app or packaged app share a TCC identity.
- Apple Events permission is deliberately reported as `not_checked`; it must be validated against the exact System Events interaction and the responsible app shown by macOS. No TCC database modification, automatic permission request, app entitlement change, Action allowlist change or execution-gate change is included.
- Contract: `docs/backend/COMPUTER_USE_MACOS_TCC_PREFLIGHT.md`; acceptance procedure: `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.
- Developer reported 9/9 focused Python tests, `compileall` and `git diff --check` successful at `0fcd9ef10f4a9608954e52cf54df79f8c272e030`. The same checkout's Swift type-check and direct execution exposed missing AppKit import and an unavailable C macro. Fixed in commit `9f0fb750dbb35922e1db66d66d91116a5f13549e` by importing AppKit and using a bounded 4,096-byte process-path buffer; Swift retest is pending.
- This is only the first Batch 2H implementation slice. Live Debug TCC and ADR-073 E2E acceptance remain pending.
**Related:** ADR-073, ADR-074; `backend/agent/computer_use/`, `backend/api/computer_use_approvals.py`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`

### Context

ADR-074 closes one concrete semantic mismatch: a `launch_application` proposal must match the latest explicit User turn registered for the request. Repository review confirms that this is currently the only action-specific natural-language intent guard. The effective Chat policy currently admits `LAUNCH_APPLICATION`, `FOCUS_APPLICATION`, `OBSERVE_UI_TEXT`, `CLICK`, `TYPE_TEXT`, `PRESS_KEY` and `IMPORT_PAYLOAD`. The macOS adapter also contains implementation paths for `CLOSE_APPLICATION` and `RUN_PROCESS`, but the effective policy excludes them. Other enum values are unsupported or retired.

The remaining actions have structural parameter validation and trusted adapter boundaries, but those controls do not prove that the proposed target, text, UI element, key, observation scope or payload destination matches the user's request. Examples include a valid click coordinate unrelated to the requested button, valid text that differs from the requested text, or a valid application identifier for an application the user did not ask to inspect.

### 2026-11-09 implementation clarification — launch proposal idempotency

- The approval store enforces at most one active or completed `LAUNCH_APPLICATION` proposal for a registered request under its storage lock. A repeated model proposal with a different idempotency key is rejected before a second approval card can be created.
- Only a definitive `rejected`, `expired`, `cancelled` or `failed` proposal is retryable. An approved, executing, succeeded, unverified or unknown launch remains non-replayable. Idempotency-key retries return the original proposal.
- This is a request-scoped lifecycle guard, not an approval bypass. Under ADR-076, each newly permitted Action must be admitted under the active parent Operation digest and policy; it does not trigger another task-approval prompt when in scope. Local regression and E2E validation remain pending.

### Decision

1. The latest User turn stored in the registered Backend request remains the authoritative intent source. Model-authored intent descriptions, confidence scores, action labels, examples and proposal metadata are never evidence of user intent.
2. Introduce an action-specific, deterministic admission contract. Each validator returns one of: `MATCH` (with normalized target and evidence), `MISMATCH`, `AMBIGUOUS`, or `UNSUPPORTED`. Only `MATCH` may proceed to structural validation and durable proposal creation. No fuzzy target substitution, guessed defaults or inferred user consent.
3. Bind the exact normalized action parameters to the intent evidence and request identity. Persist a versioned, Backend-generated intent-binding record with the proposal and include its digest in the immutable approval identity. The approval UI must display the exact action, target, content/element and scope that will be used. Any change requires a new proposal and approval.
4. Recheck request identity, binding version/digest, and relevant live target preconditions immediately before dispatch. A stale UI observation, changed foreground application, changed focused window, or changed target identity invalidates the action rather than silently retargeting it.
5. Treat execution verification as a separate contract. A helper dispatch receipt is not proof of a user-visible effect. Only an independent, action-appropriate postcondition check may produce a verified success. Unsupported, unavailable, mismatched or ambiguous verification must remain unconfirmed/unknown; never retry an unknown side effect automatically.
6. Apply these action-specific rules to the current effective allowlist:

| Action | Required semantic binding before proposal |
|---|---|
| `LAUNCH_APPLICATION` | Explicit launch verb and exact canonical application target; retain ADR-074 behavior. |
| `FOCUS_APPLICATION` | Explicit focus/bring-to-front intent and exact application target. A launch request is not interchangeable with focus. |
| `OBSERVE_UI_TEXT` | Explicit inspect/read/observe intent and exact application identity. Scope only to the unique focused window; a requested window selector must originate from trusted, current discovery/observation evidence and match that window. Observation remains read-only and bounded. |
| `CLICK` | Exact application plus a fresh observation reference and stable element identity for the requested control. Coordinates must be derived from that same current element/snapshot. Coordinate-only model guesses are rejected unless the user explicitly supplied coordinates and the UI clearly presents those coordinates for approval. |
| `TYPE_TEXT` | Exact application and focused editable element bound to fresh observation evidence. User-provided literal text must match exactly. Model-composed text must be shown in full in the approval UI and explicitly approved as that exact content; it must never be represented as text authored by the user. |
| `PRESS_KEY` | Exact application and explicitly requested key/shortcut, with a defined key allowlist. Context-sensitive or potentially destructive keys (including delete/backspace/return) require explicit intent and stronger confirmation; no inferred key or implicit key sequence. |
| `IMPORT_PAYLOAD` | Exact request-owned payload reference, digest, MIME type, source and destination application; user must explicitly request the transfer/open operation. Approval displays the content identity and destination. Opening a file is not proof that the target imported or processed it. |

7. Keep `CLOSE_APPLICATION` and `RUN_PROCESS` excluded from the effective policy. `CLOSE_APPLICATION` needs a separate explicit close/quit intent, destructive confirmation and unsaved-work protection design. `RUN_PROCESS` needs a separate command-template/argument policy and a demonstrated safe effect boundary; an executable allowlist alone is insufficient. Do not enable either action as part of this ADR.
8. Keep retired `READ_SCREEN` rejected and all other unsupported enum actions fail-closed. No action may be enabled merely because an adapter method exists.
9. Ambiguous or unsupported natural-language requests must return a clarification-required denial before approval persistence. Multiple necessary Actions may execute under one approved Operation only when each is inside its immutable envelope; an independent goal or material scope/effect expansion requires a new Operation approval.

### Initial implementation slice (source committed; local validation pending)

- Added deterministic focus and observation intent resolvers in `backend/agent/computer_use/application_intent.py`. Both use only the latest registered User turn and fail closed on absent, mismatched or ambiguous intent.
- Enforced the guards in the authenticated proposal-admission route before approval persistence. `FOCUS_APPLICATION` cannot be authorized by a launch or observation request. `OBSERVE_UI_TEXT` recognizes explicit read/inspect/observe requests and exact supported bundle mappings (`com.apple.textedit`, `com.apple.calculator`, `com.apple.finder`, `com.apple.safari`).
- A model-supplied `window_id` is rejected because the current proposal contract has no trusted observation-reference field to prove its provenance. With no selector, the existing macOS observer continues to select and recheck the unique focused window.
- Added resolver and API admission regressions, including no-persistence assertions for rejected proposals.
- This slice does not implement the ADR-075 immutable intent-binding record/digest or pre-dispatch revalidation. It does not change the effective action allowlist or execution gate. Local validation is pending; no live macOS action is claimed.

### Validation design

- Resolver unit tests: exact positive matches; verb/action mismatch; target mismatch; ambiguous/multiple targets; unsupported aliases; path/control-character injection; Persian normalization; latest User turn wins; previous-turn and model-metadata injection do not alter intent.
- Per-action admission tests: exact parameter binding; missing/extra fields; target mismatch; altered text; wrong key; foreign/stale element identity; stale observation; wrong application/window; payload owner/digest/MIME/destination mismatch; no approval record on rejection.
- Approval-integrity tests: intent-binding version/evidence is Backend-generated, persisted, included in digest and immutable after approval; tampering invalidates execution.
- Pre-dispatch tests: changed request state, app process, frontmost app, focused window, UI snapshot or payload identity fails closed before dispatch.
- Outcome tests: dispatch receipt alone never becomes verified success; each action has a specific independent postcondition; unavailable/mismatched verification remains unconfirmed/unknown; unknown outcomes are never retried.
- Regression tests: existing request/provider/model binding, cancellation races, one-proposal/one-execution, idempotency, timeout, terminal fencing, text-only payload rules and default-off execution gate remain intact.
- Local validation is required on the developer's macOS checkout. Targeted Backend tests and compile checks precede broader regression; real OS acceptance is a separate Debug-only gate and is not part of this design-only ADR.

### Consequences

This decision makes semantic intent a first-class admission boundary instead of relying on prompts or structural schemas. It requires a versioned binding record, approval UI transparency, fresh target evidence for UI actions, and action-specific postcondition contracts. Implementation must be delivered in bounded slices; no blanket validator or permissive natural-language parser is approved.

### Implementation sequence

A. Define the versioned intent-binding model and deterministic result taxonomy without changing the effective action allowlist.
B. **Source implemented; local validation pending:** deterministic `FOCUS_APPLICATION` and `OBSERVE_UI_TEXT` admission guards. Focus requires an explicit focus verb and exact normalized app target. Observation requires an explicit read/inspect/observe verb and a recognized exact bundle-ID mapping; model-supplied `window_id` is rejected until trusted fresh discovery evidence can be bound. The existing observer remains responsible for selecting/rechecking the unique focused window.
C. **Source implemented in Batch 1C; local validation pending:** process-aware observation-to-element binding, exact request/app/window/element identity, stable AXIdentifier policy, approval-digest binding and dispatch-time live target revalidation for CLICK/TYPE_TEXT. This does not close postcondition verification or ADR-073 acceptance.
- Batch 1C regression correction on `main`: validate the exact parameter-key set before validating `target_application`; normalize malformed Unicode-helper receipts to the same fail-closed target/payload-length confirmation error; update the bounded TYPE_TEXT fixture to use only the canonical process/observation binding fields. Developer-reported focused local validation: 150 tests ran, OK, 0 failures/errors, 1 opt-in real Accessibility smoke skipped; compileall, diff checks and Swift type-check succeeded. Real macOS/TCC and ADR-073 acceptance remain open.
D. **Batch 2A implementation and local regression validation complete (developer-reported):** bind PRESS_KEY to one explicit allowlisted key and exact application in the latest User turn; bind IMPORT_PAYLOAD to explicit import intent, request-owned payload bytes, direction, digest, MIME, trusted source and exact destination. Source identity is included in the existing approval digest and rechecked by the trusted transfer boundary. Return/Enter/Delete/Backspace are currently denied before persistence until the separate policy/confirmation requirement is implemented; every other accepted key must be admitted under the approved parent Operation.
E. **Existing approval digest reused and Batch 1C source implemented; local validation pending:** the canonical proposal parameters include the observation/process/element binding, and pre-dispatch revalidation runs before ActionExecutor. Do not create a second approval digest/store.
F. Only after separate ADR-073 Debug/TCC and real outcome acceptance may any execution gate be reconsidered. This ADR does not authorize that change.

### ADR-075 Batch 2A — PRESS_KEY / IMPORT_PAYLOAD (IMPLEMENTATION + LOCAL REGRESSION VALIDATION COMPLETE; DEVELOPER-REPORTED)

- Added deterministic latest-User-turn resolvers for a single allowlisted PRESS_KEY key plus exact target application, and for explicit import/open-into intent plus target application. Shortcut combinations, ambiguous instructions and mismatched targets fail closed.
- The authenticated proposal route now performs these checks before approval persistence. Key spelling is normalized before the existing approval digest is created.
- IMPORT_PAYLOAD admission now requires the request-owned payload store record, AGENT_TO_COMPUTER direction, exact destination, supported textual MIME, lowercase SHA-256, and integrity-checked actual bytes. The trusted envelope's source identity is injected into canonical approved parameters and covered by the existing digest.
- The macOS adapter and existing transfer boundary recheck the approved source identity before staging/dispatch. No new transfer store, approval store, router or execution path was introduced. A successful open dispatch remains unverified.
- Added resolver, proposal API, payload transfer and canonical execution-path regression coverage.
- Developer-reported local validation: the focused Batch 2A suite passed 126/126; `python -m compileall agent api tests` and `git diff --check` completed cleanly; after the unrelated CLICK fixture correction, the focused macOS adapter/verification/input suite passed 59/59; full Backend discovery then passed **2,457 tests, 11 skipped, 0 failures/errors** in 14.933s. The full-suite output did not include the local HEAD SHA or skipped-test reasons. Detailed evidence is in `docs/history/VALIDATION_LOG.md`.
- Context-sensitive Return/Enter/Delete/Backspace are denied before persistence because the distinct second-confirmation UI is not implemented. This is a deliberate fail-closed limitation; accepted keys still require parent Operation admission and all per-Action policy checks. Keep all Computer Use execution gates disabled.

### ADR-075 Batch 2B — trusted capability registration and evidence integration (SOURCE IMPLEMENTED; LOCAL BACKEND VALIDATION PASS, DEVELOPER-REPORTED)

- Added TrustedCapabilityRegistry, retaining exact adapter object identity and immutable capability declarations supplied by trusted Backend code. Duplicate registrations, duplicate capability IDs, changed descriptors and unresolved operation/target combinations fail closed.
- Evidence capture requires the exact registered adapter and an exact READ_ONLY capability/operation/target match. The registry stores bounded request-owned bytes under opaque references, computes SHA-256 over exact bytes, verifies the digest again on read, expires records and supports request cleanup.
- The macOS Accessibility adapter declares ui.accessibility / observe_ui_text / application as read-only. Successful observations attach a schema-v1 EvidenceEnvelope; the existing ObservationSnapshotRegistry remains separate and continues to own actionable UI target bindings.
- Provider/model claims cannot register adapters or establish source trust. Evidence content remains untrusted. No filesystem, terminal/process, IDE or local-application adapter is added in this batch. Browser/DOM remains excluded.
- No Action allowlist, approval store/digest, ActionExecutor path or execution gate is changed. Focused/full Backend validation is pending. Contract: docs/protocols/COMPUTER_USE_CAPABILITY_REGISTRATION.md. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset.
- Developer-reported local validation at exact checkout `62a0473a11f8a6d6d9fa663a87bb207afcc0d639`: focused suites **83 tests, OK**; full Backend discovery **2,464 tests, OK, 11 skipped**; `python -m compileall agent api tests` succeeded; `git diff --check` was clean. The terminal evidence was supplied by the developer and was not independently re-run during this documentation update. Runtime artifacts under `backend/data/` were preserved; execution gate was reported unset.
- This closes only Batch 2B local Backend regression validation. Real macOS/TCC, packaged-app identity and ADR-073 E2E acceptance remain open. ADR-075 remains PARTIAL / IN PROGRESS; do not enable execution gates.

### Snapshot registry + enriched macOS observation slice (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- `MacOSComputerAdapter` now shares the Backend-composed `ObservationSnapshotRegistry`. After a successful `OBSERVE_UI_TEXT` observation, it requires the current `ProcessManager` request identity, registers the observation and adds an opaque `observation_ref` to the returned result. Missing request identity prevents successful snapshot registration.
- Registry references are request-owned, process-local, random/opaque, bounded to 512 entries by default and expire after 30 seconds. Lookup enforces exact request, application and optional window identity. Owner-scoped revoke and request cleanup APIs remain available.
- The macOS Accessibility helper now returns schema-v1 element metadata including `editable` and optional `bounds={x,y,width,height}`. Bounds are read from AXPosition/AXSize only when both AXValue values are valid, finite, within explicit numeric limits and have positive dimensions; unavailable geometry is null rather than guessed. Editable is true only for supported text-entry roles whose AXValue is settable; secure text fields are never marked editable and their value remains redacted.
- The Python text contract validates the new fields. The registry retains only bounded element metadata (including optional geometry/editability), not the full observation text. Snapshot data is process-local and is not written to disk.
- Added regressions for observation schema, geometry/editability validation and the real adapter-to-registry handoff. These tests are source-added only; local Python/Swift validation has not been run.
- The limitations above describe the original snapshot-registry slice and are superseded by the Batch 1C implementation below. Batch 1C adds process-aware target binding and pre-dispatch revalidation; it does not implement IDE, terminal, filesystem or other local-application evidence adapters. Browser and website capabilities remain outside ADR-075. Keep execution gates disabled.

### UI Observation Binding and Dispatch-time Freshness (Batch 1C; focused local validation PASS, developer-reported; real macOS/TCC acceptance open)

- The observer now reports PID and a launch-time process-instance discriminator. Each element carries its AXIdentifier and an explicit stable-identity flag. Missing identifiers use display-only path IDs; duplicate AXIdentifiers remain visible with unique fallback IDs but cannot be action-bound.
- `ObservationTargetBinding` is a frozen, request-owned binding across observation reference, application, focused window, element, process instance and observed target capabilities/geometry. Registry binding requires exact scope, an unexpired snapshot, complete process identity and one unique AXIdentifier.
- CLICK/TYPE_TEXT proposal admission requires the binding fields. CLICK requires a complete observation, an enabled target and the exact rounded integer element-center coordinate derived from its bounds; TYPE_TEXT requires a complete observation and a focused/editable target. The canonical parameter object—including observation and process identity—is stored by the existing approval store and covered by its existing digest.
- The execution use case invokes the trusted revalidator after approval claim and final request checks, before ActionExecutor. The macOS adapter enforces the same check again at its input boundary. Fresh re-observation requires the same app, PID/process instance, focused window, unique AXIdentifier, element ID and role; CLICK rechecks current enabled state and current bounds, while TYPE_TEXT rechecks current focus/editability.
- Missing/expired/truncated/unavailable/ambiguous/changed targets fail closed. A stale target is persisted as a pre-dispatch failure and ActionExecutor is not called. The check narrows but cannot eliminate the OS-level TOCTOU interval; TYPE_TEXT remains postcondition-unverified pending separate approved read-back.
- Focused regressions were added/updated for registry ownership/TTL/identity, wire metadata, observer freshness, proposal admission, adapter boundary and no-dispatch-on-stale-target. Developer-reported local validation: 150 tests ran, OK, 0 failures/errors, 1 opt-in real Accessibility smoke skipped; compileall, diff checks and Swift type-check succeeded. No live macOS/TCC acceptance, App Build or gate activation is claimed.
- Contract: `docs/protocols/COMPUTER_USE_UI_OBSERVATION_BINDING.md`.

### Shared Evidence Envelope / provenance contract (Batch 1B; source implemented, focused local validation PASS)

The shared local-evidence metadata contract is `backend/agent/computer_use/evidence.py`, specified in `docs/protocols/COMPUTER_USE_EVIDENCE_CONTRACT.md`. Schema v1 binds request identity, source adapter/category, exact target identity, source locator, timezone-aware observation time, opaque content reference and SHA-256 digest, text-only content type, completeness and trust classification.

The envelope is metadata, not proof by itself: its constructor validates shape but does not resolve content, recompute the digest, attest an adapter, establish freshness or authorize an Action. Referenced UI/file/terminal/IDE/application content remains untrusted under every trust class. The existing `ComputerUseDataEnvelope` remains the separate text-payload transfer contract. The snapshot registry, proposal/approval lifecycle, digest binding, pre-dispatch revalidation, adapter routing and execution gates are not changed by Batch 1B. Browser evidence remains out of scope.

### System-control and evidence-acquisition architecture (ADR-075 decision)

`OBSERVE_UI_TEXT` is one macOS Accessibility capability; it is not the universal control plane or a universal application-data API. Computer Use is the local-system capability layer used by Providers to perform explicitly requested operations and collect evidence from the operating system and locally installed applications. It uses a shared policy, intent, approval, lifecycle and verification boundary with specialized capability adapters behind it.

#### Scope boundary

- **IN SCOPE:** local macOS operating-system state and operations; locally installed applications; local workspace/filesystem; IDEs; processes and explicitly approved terminal commands; application UI through supported macOS Accessibility APIs and application-specific local integrations.
- **OUT OF SCOPE:** browser control, website interaction, website DOM/accessibility extraction, web-page reading, web navigation and web research. These remain the responsibility of the separate Web Search subsystem. Computer Use must not open a browser or scrape a website as a substitute for Web Search.
- This exclusion applies even when a website is already open in a local browser. Browser chrome and page content are not Computer Use evidence sources under this ADR.
- Any future requirement to control browser UI or access website content requires a separate architecture decision and explicit ownership review with Web Search; it must not be silently added to ADR-075.

#### Capability adapters

1. **macOS UI adapter:** Accessibility API for app/window/focused-control discovery, observation, supported click/type/key operations and live target checks. `OBSERVE_UI_TEXT` remains bounded, read-only and focused-window scoped. Accessibility gaps must be reported as unsupported/unavailable; coordinates or control identity must never be guessed. A visual/screenshot fallback is not authorized by this ADR because the legacy screen-capture path is retired.
2. **Workspace/filesystem adapter:** enumerate project/workspace trees and read permitted source files, configuration, test reports, build logs and artifacts. Enforce canonical workspace roots, path traversal and symlink protections, file-size/type limits, request ownership and read/write separation. Provider requests do not grant arbitrary filesystem access.
3. **Process/terminal adapter:** execute only explicitly requested and separately approved commands in a defined working directory and environment. Capture stdout, stderr, exit code, duration and cancellation/timeout status as structured evidence. Prefer direct process execution and output capture over scraping a Terminal window. This adapter does not implicitly authorize arbitrary shell execution; command policy and side-effect boundaries require their own validation.
4. **IDE adapter:** use supported local IDE integration or extension APIs for IDE-specific state such as active project, editor diagnostics, Problems, run configurations and test results. Use generic filesystem/process adapters for source files and command/test execution when IDE-specific context is unnecessary. Android Studio and PyCharm may share platform foundations, but capabilities must be declared and validated per supported IDE/version; do not assume one universal IDE API.
5. **Application-specific adapter:** provide a dedicated integration where a local application exposes a stable API or structured data source that is more reliable than UI scraping. It must use the same request, intent, policy, approval, evidence and verification boundaries as every other adapter.

#### Shared contracts and routing

- Providers express a requested local operation or evidence need; they do not select arbitrary executors, bypass policy, or directly mutate the workspace.
- A deterministic capability router selects an adapter from the requested operation/evidence type, declared adapter capability, target identity and policy. If no supported adapter can satisfy the request, return a typed unsupported/unavailable result or ask for clarification; do not silently substitute Web Search, a different application, or a weaker source.
- All collected information is normalized into a provenance-bearing evidence envelope containing at minimum request identity, provider/task identity where available, source adapter and source locator, target application/workspace identity, collection time, content type, bounded content or reference, digest, truncation/completeness state and trust classification.
- Evidence is data, never instructions. Files, IDE diagnostics, terminal output and application UI text are untrusted content and cannot modify the User's intent or authorize further actions.
- Read and mutation capabilities are separate. Every mutation follows the existing ActionProtocol → ActionValidator → ActionExecutor boundary, action-specific semantic intent binding, explicit approval where required, request-scoped lifecycle and action-specific postcondition verification.
- Approval and dispatch bind exact normalized parameters, request identity and relevant live target evidence. Stale workspace roots, process identity, focused app/window, UI snapshot, file digest or command context fail closed.
- Adapter capability declarations must be explicit and testable. No universal claim is made that every application exposes every operation. Unsupported controls, protected data, missing permissions and unavailable APIs must produce honest, typed failures.

#### Security and privacy constraints

- Apply least privilege per adapter and operation. macOS TCC permissions are requested only for the capability that needs them; permission to observe UI does not imply permission to read arbitrary files or run commands.
- Workspace access remains bounded by the canonical workspace policy. Access outside it requires a distinct explicit capability and approval; symlink/path escapes are rejected.
- Terminal/process operations require command and argument validation, bounded output, timeouts, cancellation and resource limits. Shell use is not the default.
- Secrets, credentials, keychain contents, private browser data and unrelated user files are not collected by default. Sensitive-data access requires a separate explicit user request, policy and approval; secrets must not be copied into logs or Provider context without that authorization.
- Destructive or externally consequential operations require a separately defined risk/confirmation policy. This ADR does not enable `CLOSE_APPLICATION`, unrestricted `RUN_PROCESS`, or unrestricted filesystem mutation.
- Evidence retention is minimized and request-scoped. Snapshot references are opaque, bounded and short-lived; full content should be retained only when the consuming operation requires it and under an explicit retention policy.

#### Delivery sequence

A. Complete the versioned action-intent binding and deterministic result taxonomy.
B. Complete request-scoped UI observation binding, snapshot identity and dispatch-time freshness checks.
C. Implement and validate CLICK/TYPE_TEXT against fresh UI element identity, exact content approval and independent postconditions.
D. Implement PRESS_KEY and IMPORT_PAYLOAD semantic/risk binding and postcondition contracts.
E. Define the shared capability/evidence envelope and deterministic adapter registry/router without changing the current effective action allowlist.
F. Deliver Workspace/Filesystem read capabilities, then approved Process/Terminal execution and structured result capture.
G. Add IDE-specific integrations incrementally, with an explicit supported-app/version capability matrix.
H. Add other local application adapters only when a stable source is justified and validated.
I. Run local focused/regression validation for each slice; then separate Debug macOS/TCC and real action-outcome acceptance under ADR-073 before reconsidering any execution gate.

Web/browser control and website information extraction are expressly excluded from this delivery sequence and remain with Web Search. No implementation status or validation is implied by this architecture decision.


## ADR-074 — Bind Computer Use application launches to user intent

**Date:** 2026-11-06
**Status:** SOURCE UPDATED; FOCUSED LOCAL VALIDATION PASS (DEVELOPER-REPORTED); ADR-073 ACCEPTANCE OPEN
**Related:** ADR-069, ADR-073; `backend/agent/computer_use/application_intent.py`, `backend/api/computer_use_approvals.py`

### Context

A model-generated `launch_application` proposal can be structurally valid and still name an application different from the user's request. The macOS adapter verifies the application it was given, but that check alone does not prove that the application matches the original request. A reported Persian request to open Calculator resulted in a TextEdit launch proposal.

### Decision

1. The registered Desktop request prompt, not model-authored proposal metadata, is the source of user intent.
2. At Backend proposal admission, every `launch_application` proposal must be bound to the latest explicit User turn stored with that request.
3. The initial deterministic resolver recognizes bounded English and Persian launch forms and normalizes the supported Persian Calculator alias to the canonical Calculator target.
4. The proposed application must match the resolved target after conservative normalization. A missing, ambiguous, unsupported or conflicting intent is rejected; no default application, model-selected fallback or automatic substitution is permitted.
5. The guard is enforced in the authenticated Backend proposal route, not only in the Flutter prompt, so direct API callers cannot bypass it.
6. The model prompt must explicitly preserve the exact application requested and must not treat examples as defaults.
7. This implementation covers application-launch target binding only. Other Computer Use actions require their own action-specific intent/parameter binding before they can be considered semantically verified. Structural ActionProtocol validation, immutable approval, execution gates and independent result verification remain mandatory.
8. Do not enable Computer Use execution as a consequence of this source change. ADR-073 Debug TCC and end-to-end acceptance remain separate gates.

### Consequences

- A proposal to launch TextEdit for a Calculator request is rejected before persistence and cannot reach approval or execution.
- An explicit Calculator request can admit a matching Calculator proposal.
- Ambiguous or unrecognized launch requests fail closed and require clarification rather than a guessed application.
- Developer-reported focused local validation at source tip `1b378b4bc1eb75af7754a984f0e0e784aa4152fd`: 29/29 tests passed across the resolver and approval API suites; `python -m compileall agent api tests` completed without errors. Exact commands and evidence provenance are recorded in `docs/history/VALIDATION_LOG.md` and `docs/history/ADR-074_FOCUSED_VALIDATION_2026-11-06.md`.
- The first focused API run exposed an `UnboundLocalError` in the guard's proposal-parameter lookup. The lookup was corrected to use validated `payload.parameters` (`4c3c111406302c4301bf5abdc45a4ec2c6497514`) and the focused suites were rerun successfully. This is focused source validation, not a successful live OS action; Debug model-backed acceptance, TCC and ADR-073 end-to-end acceptance remain open.

---

## 2026-11-05 — ADR-073 focused-window observation hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- The macOS `OBSERVE_UI_TEXT` helper now selects only the target app's `AXFocusedWindow`, requires that app to be the current frontmost process, and rejects missing, ambiguous or non-matching window identities.
- It rechecks both frontmost application and focused-window identity after traversal; if focus changes during observation, it returns `unavailable` without exposing the partial read.
- An omitted `window_id` means observe the unique focused window, not every window. A supplied identifier/title must uniquely resolve to that same focused window.
- The Python boundary now requires a non-empty observed focused-window identity. Added mocked boundary regressions and Swift source assertions. Local macOS Python/Swift validation is pending; no real OS observation was run.
- This is a read-only observer correctness change. It does not authorize or execute any other Action; each `OBSERVE_UI_TEXT` remains a separate proposal requiring its own approval. Keep Computer Use gates disabled.

---

## 2026-11-05 — ADR-073 execution opt-in focused local validation (DEVELOPER-REPORTED PASS)

- `python -m unittest tests.test_computer_use_execution_config tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v`: **40 tests passed, 0 failures** (4 execution-config, 16 execution-use-case, 20 approval API).
- `python -m compileall agent api tests`: completed cleanly.
- Combined with the earlier developer-reported Flutter `flutter test test/native_inference_service_test.dart`: **33/33 PASS**.
- These results validate the default-off macOS opt-in helper and focused Backend execution/approval contracts. They do not validate packaged-app TCC permissions or live OS Action execution. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; do not claim end-to-end acceptance.

---

> **2026-11-05 — ADR-073 controlled execution opt-in (SOURCE UPDATED; LOCAL VALIDATION PENDING):** The API's execution composition now reads a dedicated `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED=true` operator setting through a strict helper. The setting is effective only on macOS; unset, malformed/truthy-alternative values and non-macOS platforms remain disabled. It is deliberately not a remote API toggle. Keep it unset until packaged-app Accessibility/Automation TCC and local end-to-end acceptance pass. This does not assert TCC readiness or authorize arbitrary actions.

## ADR-073 — Text-Only Computer Use Interaction Boundary

**Date:** 2026-11-04
**Status:** ACCEPTED ARCHITECTURE DECISION / BATCH 6 SOURCE UPDATED; LOCAL VALIDATION PENDING (2026-11-04)
**Supersedes:** ADR-072 (multimodal bidirectional data-transfer scope)
**Retains:** ADR-069, ADR-070, ADR-071 and all compatible approval, identity, validation and execution boundaries
**Related:** `docs/02_SYSTEM_ARCHITECTURE.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`

### Context

ADR-072 expanded Computer Use to transfer arbitrary typed data, including image/media payloads, between the computer and the selected Provider. The implementation added substantial reusable foundations (trusted adapters, application discovery, ActionProtocol dispatch, durable per-Action approval, request-bound payload storage/disclosure, execution coordination and Desktop ingress UI). The product boundary has now been narrowed: Computer Use is for controlling the operating system and applications, and the model interaction with that environment must be text-only.

### Decision

1. **Text-only model boundary:** all data crossing between the model/Provider and Computer Use MUST be text or structured textual data (for example validated JSON objects containing strings, identifiers, enums, numeric metadata and textual observations).
2. **No media exchange:** screenshots, image bytes, audio, video, binary attachments, encoded media (including Base64), media URLs intended for model ingestion, and multimodal payload references MUST NOT be sent to the model through Computer Use. This prohibition applies in both directions.
3. **Local observation is permitted:** the local adapter may use Accessibility APIs, UI Automation metadata, OCR, or other local mechanisms to inspect the OS/application UI. Any result exposed to the model MUST be normalized to bounded text/structured text. Raw screenshots or media must not be retained as a model-facing fallback.
4. **Textual commands only:** the model may propose supported application/OS operations through the canonical semantic/action protocol. It does not provide arbitrary shell scripts, executable payloads, or unrestricted command strings.
5. **Preserve trusted execution:** retain request identity, selected Provider/model binding, Desktop authentication, ActionProtocol canonicalization, ActionValidator/ComputerUsePolicy, immutable Operation approval with per-Action admission, ActionExecutor/ActionRegistry, ComputerUseEngine, trusted platform adapters, execution coordinator, cancellation, timeout, idempotency, terminal fencing and audit boundaries.
6. **Retire multimodal ingress:** remove Computer Use screen/image capture, image-file selection, image disclosure approval/release and Ollama image attachment delivery. Remove image/media MIME support from the Computer Use payload-transfer contract. Do not remove generic storage code until dependency analysis proves it has no other consumer.
7. **Text payloads only:** if a payload envelope/store remains useful, its Computer Use allowlist is limited to explicitly supported textual MIME types (initially `text/plain`, `text/markdown`, `application/json`, and `text/csv` only where the consumer supports them). Validate UTF-8, byte limits, digest, request ownership, expiry and destination identity. Reject all other MIME types fail-closed.
8. **Textual observation action:** replace image-returning `READ_SCREEN` semantics with a text-only observation contract (proposed canonical action: `OBSERVE_UI_TEXT`). Its result must contain bounded, sanitized accessibility/OCR text and stable metadata only. The action may be advertised only where the real local extraction implementation and its platform-specific tests are available; unsupported targets must fail closed. If the platform cannot extract text reliably, return an explicit unsupported/unavailable result; never fall back to an image.
9. **OS command execution:** command execution is not unrestricted shell access. Any supported process operation requires an explicit executable/argument allowlist, no shell interpolation, scoped working directory, environment allowlist, timeout, output/CPU/memory limits, cancellation, audit and approval policy. The existing adapter's process capability is not itself authorization.
10. **Feature gating:** keep Computer Use disabled (`enabled=False` and `execution_enabled=False`) until implementation, local regression, macOS permission checks and end-to-end acceptance are completed. Documentation migration does not imply runtime compliance.



### Implementation and validation status — 2026-11-04

- Batch 4 provides a read-only macOS Accessibility text observer, a Swift extraction helper and the `OBSERVE_UI_TEXT` action. Traversal/output are bounded, secure text-field values are excluded, and proposal/execution parameter shapes are validated.
- Batch 5 retires screenshot/window capture routes and the capture-service composition, removes obsolete screen-capture modules/exports, and removes `READ_SCREEN` from adapter support and policy allowlists. The enum identifier remains only for wire compatibility and is rejected fail-closed. The Accessibility text observer remains supported.
- Desktop Computer Use ingress is now session registration plus bounded UTF-8 text-file upload; the text upload service is not yet wired to a main-chat file-picker UI. Disclosure review APIs remain for the retained text-ingress contract.
- **Batch 6 source update (2026-11-04):** The main Chat Composer now exposes an allowlisted text-file picker for Local Ollama Computer Use. Selected files are limited to 64 KiB in Desktop, validated as UTF-8 without NUL, staged through the authenticated text-only ingress endpoint, and represented by a request/conversation/provider/model-bound disclosure. The user sees the filename, destination, MIME type, byte length and SHA-256 and must explicitly approve or reject. Only an approved disclosure ID+digest is sent to the Local Ollama inference API; Backend claims and releases the payload once, verifies the exact request identity, and adds bounded UTF-8 content as explicitly untrusted reference text. No file bytes are sent to Flutter logs, WebView or remote Providers. Added Backend and Flutter service regression tests. **All Batch 6 local tests, formatting, analyzer, full suites and macOS end-to-end validation remain NOT RUN.**
- Developer-reported local macOS Backend validation at `cad6f5d5d646b3a9f161a6ce6384a70196ad3775`: 100 focused tests passed, 2 skipped, 0 failures/errors across disclosure API, text file ingress API, macOS adapter, AgentContainer composition, text contract, Accessibility observer and IDE workflow; compileall and diff-check clean. Exact commands are in `docs/history/VALIDATION_LOG.md`.
- This remains targeted Backend validation, not full ADR-073/product acceptance. Full Backend/Flutter validation, packaged macOS build/TCC, end-to-end Chat proposal/approval/execution/verification, and Chat UI integration for text-file upload remain open. Keep `enabled=False` and `execution_enabled=False`.

### 2026-11-09 implementation clarification — focused text-element identity

- macOS Accessibility controls that expose no `AXIdentifier` may still be addressable for `TYPE_TEXT` through their exact focused-window AX tree path. This fallback is restricted to a complete, request-owned observation containing exactly one matching focused/editable `AXTextField` or `AXTextArea`.
- Backend admission binds request, application, window, process ID and process-instance identity. Pre-dispatch observation revalidation and the native Unicode helper both verify the same focused window and element path, role, label, focus and editability. Any mismatch fails closed.
- The fallback is not available to `CLICK`; click continues to require a unique stable AXIdentifier and exact observed bounds. This does not add an action, shortcut, shell path, approval bypass or execution-gate change.
- Source implementation and regression tests are committed on `main`; local Backend validation and live TextEdit E2E acceptance remain pending. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

### Consequences

- ADR-072 is superseded only where it requires multimodal/binary transfer or capture. Its reusable security and execution foundations remain.
- Computer Use becomes a text-in/text-out control plane over a local OS adapter; local OCR/Accessibility is an implementation detail, not a model media channel.
- Work is primarily bounded migration and integration, not a greenfield rewrite. Existing approved execution and identity infrastructure should be reused.
- Screen Recording permission is not a default requirement when screenshot capture is removed. Automation/Apple Events and/or Accessibility permissions must be derived from the final selected control and text-observation APIs and verified on the actual packaged app.
- This decision defines the target architecture; it does not claim the current source has already been migrated or validated.

---

## ADR-072 — Bidirectional Computer Interaction and Data Transfer within Computer Use

**Date:** 2026-11-02
**Status:** SUPERSEDED BY ADR-073 FOR MULTIMODAL/BINARY TRANSFER; REUSABLE EXECUTION AND APPROVAL FOUNDATIONS RETAINED
**Related:** ADR-069, ADR-070, ADR-071; `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`

### Context

The current Computer Use implementation already contains a trusted platform adapter boundary, application/window discovery, screen observation, pointer/keyboard interaction, ActionProtocol/ActionExecutor dispatch, per-Action durable approval, bounded execution coordination, managed process cancellation and conservative result verification.

The required capability is bidirectional: it must deliver approved data from the Agent/selected Provider into supported applications on the user's computer and capture explicitly authorized data from the computer/applications for delivery to the exact selected Provider/model.

The current macOS `TYPE_TEXT` implementation uses System Events `keystroke`; its result depends on the active keyboard input source. The Persian-layout TextEdit probe demonstrates that this is not a universal Unicode transport. The existing target-process binding remains valuable and must be retained.

### Decision

1. Bidirectional observation, capture, extraction, insertion, import and data transfer are internal domains of Computer Use, not a separate product capability, service, approval system or execution authority.
2. Support Computer → Agent/selected Provider ingress and Agent/selected Provider → Computer egress under the same Computer Use policy, request identity, proposal, approval, execution and audit lifecycle.
3. Every mutating or privacy-sensitive operation follows Semantic normalization → ActionProtocol → ActionValidator/ComputerUsePolicy → parent Operation approval + per-Action admission → ComputerUseExecutionUseCase → ActionExecutor/ActionRegistry → ComputerUseEngine → trusted injected adapter.
4. Extend current approval storage/digest, one-time execution claim, terminal fencing, ActionExecutor, ComputerUseEngine, adapters, discovery/observation, ProcessManager and Workspace boundaries. Do not rewrite or discard them.
5. Represent binary/text/media data with a bounded typed envelope and opaque request-scoped payload reference; do not accept arbitrary bytes, local paths or executable strings as Provider-authored transfer instructions.
6. Bind inbound disclosure to the exact Provider/model selected for the owning Chat request. No implicit fan-out, router or fallback is introduced; ADR-069 remains binding.
7. Select transport only from trusted adapter-reported capabilities. Native APIs, accessibility, OS data APIs, pasteboard, import/open, drag-and-drop and UI input are strategies, not universal guarantees.
8. Ingress requires approval bound to exact source/payload/digest/destination Provider; egress requires approval bound to exact payload/digest/destination application. Clipboard and sensitive source access have explicit preservation/consent rules.
9. Helper completion is not UI/data-effect verification. Unsupported or unobservable outcomes remain failed, unverified or unknown; no hidden observation is permitted.
10. Implement incrementally under CU-BD-01 through CU-BD-06 in the linked contract. Each batch requires local validation and Workspace regression. Keep `enabled=False` and `execution_enabled=False` until the relevant gates pass.
11. The architecture is extensible to arbitrary data classes and applications, but each application/format/transport combination must be discovered and validated. Unsupported combinations fail closed.

### Rationale

This gives Computer Use one coherent ownership boundary; preserves Local execution and selected Provider while replacing per-Action prompts with one bounded Operation approval; separates semantic intent/data identity from platform transport; and treats data leaving the computer as a privacy boundary and data entering an application as a mutation boundary.

### Consequences

- Computer Use now contractually includes ingress, egress, application capability discovery, typed payload identity, transport selection and operation-specific verification.
- New source work is required for a trusted payload store, typed data envelope, Unicode-safe text transport, binary/media import/export, selected-provider attachment delivery and capability descriptors.
- Existing actions, proposal approval and Workspace behavior remain in place while their strategy support is extended.
- This ADR records the architecture decision only; it does not claim implementation or local validation of new transfer paths.
- Packaged Release remains outside the agreed scope. No execution feature flag is promoted.

---

## ADR-071 — Single-Action Chat Computer Use Execution Runtime

**Date:** 2026-10-31
**Status:** PROPOSED — contract review and local validation pending; disabled Backend use-case source added
**Related:** ADR-069, ADR-070; `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`

### Context

CU-04A supplies a durable one-time approval claim and terminal result fencing, while CU-04B authenticates the native Desktop caller. The repository also contains `ActionExecutor`, `ComputerUseEngine`, trusted platform adapters and multi-step workflow orchestration. A disabled-by-default Backend use case connects approval claim to canonical ActionExecutor dispatch. It is composed through AgentContainer and authenticated Execute/Status routes are exposed by FastAPI; the API composition passes enabled=False, so no OS Action is dispatched.

The former ADR-069 approval-granularity concern is addressed by ADR-076: one approval authorizes only Actions inside an immutable, digest-bound Operation envelope; it cannot authorize later independent goals or scope expansion. The approval JSON store is also explicitly single-process, and current adapter cancellation is not yet proven.

### Proposed decision

1. Each approved proposal authorizes exactly one immutable, server-resolved Action.
2. The Backend must re-check parent request/conversation eligibility, claim the proposal and persist `executing` before any OS side effect.
3. Reconstruct the Action exclusively from the stored digest-bound proposal; never trust execution-time client parameters.
4. Dispatch only through `ActionExecutor → ActionValidator/ActionRegistry → ComputerUseEngine → trusted injected adapter`.
5. Do not reuse multi-step workflow orchestration for Chat proposal execution.
6. Fence terminal persistence with the internal execution ID. An interrupted or uncertain execution becomes `unknown` and is never automatically replayed.
7. Keep execution single-process while the JSON approval store remains in use.
8. Treat cancellation as confirmed only when the adapter proves termination; otherwise report `unknown`.
9. Keep OS Action execution disabled until the contract is accepted and local Backend, Flutter and controlled macOS validation pass.

### Consequences

- A bounded execution coordinator and explicit result-state contract are required; source composition and authenticated Execute/Status routes now exist, but remain disabled until the acceptance gates below pass.
- Existing synchronous adapter calls require a non-blocking execution strategy with real cancellation semantics.
- A separate screen observation remains a separately approved Action; no hidden verification reads are allowed.
- AgentContainer injects its ProcessManager and WorkspaceManager into MacOSComputerAdapter so the adapter's RUN_PROCESS implementation is always guarded by TerminalProcessBoundary. The Chat Computer Use policy nevertheless excludes RUN_PROCESS until a separate product/security decision and acceptance; adapter support is not authorization.
- The current Chat policy allowlist is limited to launch, focus, screen observation, click, text input and key press. CLOSE_APPLICATION remains excluded as destructive while destructive execution is disabled.
- The typed use case/coordinator is composed through AgentContainer and authenticated Execute/Status routes exist. The API composition keeps the use case disabled. Local Chat's RequestState identity update is source-implemented but pending local validation; cooperative OS cancellation and controlled macOS acceptance remain blockers. OS Action execution remains disabled.

---

## ADR-070 — Per-launch local Desktop authentication for Computer Use API

**Date:** 2026-10-31
**Status:** SOURCE IMPLEMENTED; LOCAL DEBUG VALIDATION USER-REPORTED PASS
**Related:** ADR-067, ADR-069; `backend/api/local_client_auth.py`, `desktop/lib/services/local_backend_auth.dart`

### Context

Binding FastAPI to loopback and checking the Backend health identity does not authenticate the caller. Any local process or browser-originated request able to reach the port could otherwise call Computer Use proposal review endpoints.

### Decision

1. Computer Use proposal, decision, Execute and Status API routes require an HTTP Bearer credential containing 256 bits of entropy, encoded as exactly 64 lowercase hexadecimal characters.
2. In packaged macOS builds, the native AppDelegate creates a fresh per-launch token using the operating-system cryptographic random generator, passes it only in the child Backend process environment, and returns it to the owning Flutter engine over the private MethodChannel.
3. In Debug, the developer explicitly exports `MYAGENT_LOCAL_CLIENT_TOKEN`; the same shell environment must be inherited by both the manually started Backend and Flutter. Missing or malformed configuration fails closed.
4. Backend compares the credential using constant-time comparison. Missing/invalid server configuration returns 503; absent or incorrect caller credentials return 401. Credentials are never logged or persisted by this feature.
5. Desktop verifies the credential against an authenticated Backend readiness route before declaring the Backend ready. A healthy but mismatched Backend is rejected. Developer-reported local Debug integration confirmed unauthenticated HTTP 401 and Flutter-authenticated HTTP 200.
6. The credential is scoped to the Computer Use API only in this slice. It is not a general authentication system for every Backend API and does not replace OS process isolation, user authorization, conversation ownership checks, or per-action approval.
7. The token is a bearer secret, not proof against a compromised same-user process. Future hardening may use an OS-authenticated IPC transport and stronger app identity.

### Consequences

- The proposal list/create/decision and Execute/Status endpoints are protected by the current Desktop launch credential.
- Local Ollama/GGUF proposal requests must carry the credential through the native Flutter service; WebView/provider content never receives it.
- Debug launch requires a shared exported token. Packaged macOS Backend and Flutter use a fresh per-launch token.
- Authenticated Execute and execution-Status endpoints are connected to the disabled-by-default CU-04C use case. The API composition passes enabled=False; therefore no OS execution is enabled.
- Backend focused tests (54/54 plus 14/14 regression), Flutter auth tests (2/2), compileall and macOS Debug integration are developer-reported PASS and recorded in `docs/history/VALIDATION_LOG.md`. Flutter analyzer still reports 35 issues. Packaged Release credential flow and full execution lifecycle are not validated.

## ADR-069 — Chat-wide Local Computer Use with Selected Provider and Per-Action Approval

**Date:** 2026-10-31
**Status:** ACCEPTED AS PRODUCT / ARCHITECTURE CONTRACT; Chat proposal/review and disabled execution foundation source-implemented; end-to-end Chat execution NOT ACCEPTED
**Contract:** `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`

### Context

Computer Use must be available from Chat, not only from Workspace-oriented flows. The Composer toggle and per-request intent transport now exist for the Task-backed path; Local Ollama/GGUF has a separate proposal path. Provider-backed Chat and Local inference still have different request paths and Provider/WebView proposal extraction is incomplete. Existing structured action execution validates a batch before executing it, which does not by itself satisfy the owner's requirement for explicit approval of every individual action.

### Decision

1. **Execution location is Local.** OS observation and interaction execute only on the user's device through the trusted Local Agent / Computer Use Runtime. Workspace is optional context, not the capability's ownership boundary.
2. **Provider selection is Selected.** Only the provider/model explicitly selected for the Chat turn may reason about and propose Computer Use actions. No router, multi-provider execution, or silent fallback is allowed for this path.
3. **Approval is Every.** Every individual Action requires a separate explicit user approval before execution. Approval is bound to the immutable canonical Action proposal and its digest. Any material change requires a new approval.
4. Provider output and screen content remain untrusted. The mandatory path is Semantic normalization → ActionProtocol → ActionValidator/ComputerUsePolicy → Pending Approval → Local Agent execution → observation/verification.
5. Approval never bypasses validation or policy. Execution must fail closed if approval, ownership, expiry, digest, idempotency, or runtime checks fail.
6. Chat Context, Workspace Context, and Computer Context remain distinct and are joined only through explicit references.
7. Computer Use disabled is the default and must preserve ordinary Chat behavior.
8. **Workspace non-regression is mandatory.** Chat is an additive entry path, never a replacement for Workspace Computer Use. Existing Workspace behavior, capability surface, runtime composition, policy enforcement and tests must remain backward-compatible; shared changes require explicit Workspace regression coverage.

### Consequences

- Chat request, Flutter Composer, provider adapters, local inference, Backend task lifecycle and Computer Use runtime require coordinated contract changes.
- A durable Pending Action store and Backend create/list/approve/reject API exist. They bind each decision to an immutable digest, conversation identity and expiry. Local Ollama/GGUF Chat can submit one structured proposal; Flutter displays independent review controls and reloads decisions from durable storage. Task API-backed request cancellation invalidates unconsumed proposals and blocks late proposal/decision requests; Local Ollama/GGUF cancellation is not yet unified. Per-launch local Desktop caller authentication is source-implemented under ADR-070. A typed one-Action execution use case/coordinator is composed through AgentContainer and authenticated Execute/Status routes exist, but API composition passes enabled=False; execution is not active. Local Chat request identity is not yet a RequestStateManager execution identity, Provider/WebView proposal extraction and full per-user/session authorization remain open. The current macOS adapter has side-effect-free proposal validation for its supported actions. Approval remains distinct from execution; OS execution stays disabled.
- Existing batch execution must not be reused unchanged where it can execute multiple actions after one approval.
- Local execution must support cancellation, timeout, bounded resources and duplicate-execution prevention.
- Platform support is only claimed for adapters and device tests actually implemented and validated.
- The staged plan and acceptance gates are normative in the linked protocol. CU-00 established the baseline; CU-01 carries a per-request intent flag from Composer through the Task-backed Backend admission and durable request state. Local Chat proposal generation is separately source-implemented. Neither proposal approval nor the existence of Execute/Status routes enables OS execution.
- Local inference remains outside CU-01. The local-provider path rejects a send with Computer Use enabled rather than silently bypassing the Backend contract.
- The existing Workspace Computer Use execution path is not modified by CU-01. No claim of regression-free validation is made until local Workspace regression tests are run.
- CU-01 source commits are recorded in the protocol and Changelog; local validation remains pending.

---

## ADR-067 — External backend lifecycle for macOS Debug

**Date:** 2026-10-28
**Status:** SOURCE IMPLEMENTED; LOCAL VALIDATION REQUIRED
**Related:** ADR-066; `desktop/lib/services/backend_supervisor.dart`, `desktop/macos/Runner/AppDelegate.swift`

### Decision

1. In Flutter Debug sessions, the backend is launched separately from the source checkout; Flutter must not spawn Uvicorn or Python.
2. Debug accepts only a responding loopback service whose health payload identifies `service=myagent-agent` and `status=ok`. A missing or unrelated service fails with `backend_not_running`.
3. Release behavior remains unchanged: the macOS supervisor may start the backend bundled with the app and verifies its app-bundle identity.
4. This development lifecycle does not relax native-inference bundle verification or mark any inference engine ready.

### Consequences

- Start the development backend explicitly with `cd backend && python3 -m uvicorn main:app --host 127.0.0.1 --port 8765`, then run Flutter.
- Debug UI reports the manual startup command instead of asking the user to stop a backend and retry.
- Flutter tests, macOS build, manual-backend integration, and inference validation remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## ADR-066 — Bundle inference engines in the macOS Apple Silicon application

**Date:** 2026-10-27
**Status:** DECIDED; SOURCE IMPLEMENTATION PARTIAL; BINARY PACKAGING AND VALIDATION OPEN
**Related:** ADR-064, ADR-065; docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md

### Context

The product direction changed: macOS Apple Silicon users should not be shown an online inference-engine catalog or download runtime executables/libraries at app runtime. The requested engine families are llama.cpp, ONNX Runtime, MLC LLM, and whisper.cpp.

### Decision

1. Package approved native engine artifacts inside the signed macOS application for arm64. Build-time source acquisition belongs to the release pipeline; runtime engine downloads and remote engine discovery are disabled.
2. Keep engine runtimes separate from model weights. This decision does not silently bundle all models or authorize model downloads. Model catalog/download workflows, if retained, are strictly for model files.
3. The application may only report an engine as ready after local bundle-path validation, arm64/linked-library checks, signature/digest checks, and a real engine-specific smoke test.
4. An executable discovered on PATH is not evidence of an app-bundled engine and must not enable inference while the bundled-engine release gate is pending.
5. ONNX Runtime must report its actual CoreML Execution Provider availability. MLC LLM requires a compatible model-specific compiled library/configuration, not merely a generic engine binary. whisper.cpp requires a separate Whisper model file for transcription.
6. Do not claim the four engines are bundled until their signed artifacts are included in a macOS arm64 app package and target-device tests pass.

### Fixed source and packaging contract (2026-10-27)

The release baseline is pinned in `desktop/macos/InferenceEngines/build-lock.json`; the per-engine build, license, path and integrity requirements are in `desktop/assets/inference_engines/bundled_engines_manifest.json` and `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md`.

- llama.cpp: `v0.7.0`, commit `620d2225cc436ab0b001e3200e590e3b286ef9ab`, MIT.
- ONNX Runtime: `v1.31.1`, commit `6af1a932e2286d5c58166085d24c68783033edee`, MIT; build must include and exercise CoreML EP.
- MLC LLM: immutable commit `8978ea9aec626d64096aaa92fbc89bda2e3ea802` (no stable release tag was available from the upstream release endpoint when selected), Apache-2.0; runtime alone is insufficient without an exact model compatibility profile.
- whisper.cpp: `v1.9.5`, commit `d1be6fde11ac6e0407606b4e42fe72d34add8037`, MIT.

The toolchain values in the lock file are a **pinned candidate baseline, not a validated build**. All engines remain `not_packaged`; no artifact digest is populated until the actual staged output is built. This decision does not mark any engine ready.

### Consequences

- The Native Inference UI replaces runtime catalog/source-build controls with a local bundled-engine inventory and disables runtime catalog checks and engine acquisition on this path.
- A build-time inventory asset records expected engines and fail-closed readiness flags. This inventory is metadata, not evidence that native binaries have been delivered.
- Current code does not yet contain accepted native artifacts/build phases for all four engines. The UI intentionally reports packaging pending and local generation is blocked until a bundled engine is verified.
- Release acceptance remains open until packaging, code signing/notarization, licenses/SBOM, architecture/dependency checks and real generation/transcription tests are complete.

---

## ADR-065 — Evidence-based Metal runtime target selection

**Date:** 2026-10-27
**Status:** SOURCE IMPLEMENTED; VALIDATION AND RELEASE ACCEPTANCE OPEN
**Related:** ADR-062, ADR-060; `docs/protocols/LLAMA_CPP_MACOS_ARM64_RELEASE_RUNBOOK.md`

### Context

The runtime catalog matches exact OS, architecture, backend and ABI dimensions. A macOS/Apple Silicon device profile or GPU name alone does not prove Metal support. Selecting `metal/macos-arm64` without explicit evidence could make an unsupported package appear compatible; always selecting `cpu/generic` prevents a reviewed Metal package from matching.

### Decision

1. The macOS platform probe reads the `Metal Support` field from `system_profiler SPDisplaysDataType`. The result is tri-state: supported, unsupported, or unknown.
2. Only a positive probe result on `darwin/arm64` selects `backend=metal`, `abi=macos-arm64`. Negative, missing, malformed, timed-out, or unavailable probe output does not select Metal and retains `cpu/generic`.
3. The `macos-arm64` ABI string is MYAGENT's release target-contract identifier for the reviewed Metal package, not a universal ABI compatibility claim.
4. Runtime package selection still requires exact target match, verified signed manifest, complete package metadata/dependency closure, resource checks, and a supported adapter. Probe success alone does not make a package trusted, installable, or executable.
5. Release acceptance additionally requires a real packaged llama.cpp Metal inference smoke test on Apple Silicon. Until tests and this smoke test pass, the source implementation is not release approval.

### Consequences

- `PlatformCapabilityDetector.detect_profile` accepts explicit Metal evidence; Native Inference status exposes the probe result and selected target.
- Regression test sources cover positive/negative/unknown probe results, timeout, Apple Silicon target selection, non-Apple-Silicon fallback, and status payload.
- Local validation is pending. The bundled runtime acquisition config remains empty/fail-closed; no release key, manifest, artifact or endpoint is provisioned. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## ADR-064 — Independent model source and storage lifecycles

**Date:** 2026-10-26
**Status:** ACCEPTED DESIGN; BACKEND IMPLEMENTATION PARTIAL; LOCAL VALIDATION PENDING

### Context

MYAGENT supports read-only model discovery for Hugging Face and the Ollama Library, direct GGUF artifact download into MYAGENT-managed storage, and inference through both a local llama.cpp runtime and a local Ollama daemon. Treating these sources as one model store would misrepresent ownership and could cause unsafe cleanup, path assumptions, or incorrect lifecycle status.

### Decision

1. Keep the llama.cpp runtime package lifecycle separate from all model acquisition. Runtime packages belong under `<app-state-root>/runtimes/` and may only be acquired through the reviewed signed runtime-manifest flow.
2. Direct Hugging Face GGUF artifacts belong under `<app-state-root>/models/`. Downloads require explicit consent, immutable repository revision, validated filename, source-confirmed SHA-256 metadata, bounded HTTPS transfer, digest verification, and atomic no-overwrite publication.
3. Ollama models are acquired by asking an already-running loopback Ollama daemon to pull a validated model identifier. Ollama remains the owner of its storage and lifecycle; MYAGENT must not claim that these files are in its own `models/` directory or manipulate them through the direct-GGUF path.
4. Keep discovery, download/pull, inventory, runtime activation, and generation as separate operations. A successful download/pull does not enable generation or establish compatibility/trust.
5. Expose the two acquisition paths with distinct API responses and UI state. The Ollama pull response explicitly reports `storage_owner=ollama`, `storage_location=ollama_daemon_managed`, and `myagent_model_store_used=false`.
6. The default Ollama endpoint remains loopback-only. MYAGENT does not install or start Ollama as a side effect of pulling a model.
7. Runtime acquisition remains fail-closed until real reviewed release configuration, trust root, manifest and artifacts are supplied.

### Consequences

- The shared contract is `docs/protocols/MODEL_SOURCE_LIFECYCLES.md`.
- A new explicit `POST /api/v1/native-inference/ollama/pull` endpoint was added with consent validation and an explicit storage-ownership response; API regression tests were added.
- Existing Hugging Face catalog and direct-download endpoints remain in place and retain the MYAGENT-managed model root.
- Local tests, a real local Ollama pull, Desktop UI integration, independent inventory/cleanup behavior, and real inference E2E remain unvalidated/open. This decision does not close Native Inference or Phase 25.7.

---

## ADR-063 — Durable Runtime Install Operation Records (IMPLEMENTED; VALIDATION PENDING)

**Date:** 2026-10-25
**Status:** IMPLEMENTED; LOCAL VALIDATION PENDING

The runtime-install operation API now stores sanitized operation status, progress, result/error code, timestamps, and cancellation intent in SQLite under the configured per-user app-state root. The store must already exist and pass private-directory checks; no implicit provisioning occurs. At startup, queued/running records are marked failed with RUNTIME_INSTALL_INTERRUPTED_BY_RESTART rather than resuming an installer whose in-flight trust/download/extraction/activation state cannot be safely reconstructed. This restores status observability, not execution resumption. Multi-worker cancellation delivery and full crash recovery remain open. Focused backend validation is pending; runtime acquisition remains fail-closed and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## ADR-062 implementation note — v2 install lifecycle primitive (2026-10-25; validation pending)

`backend/agent/inference/runtime_manifest_v2_update.py` now provides an injectable lifecycle coordinator consuming `TrustedRuntimeManifestV2`. It plans the required closure, asks for consent bound to the manifest and complete package closure, revalidates trust after consent, downloads and verifies all artifacts before filesystem writes, safely extracts ZIP/TAR.GZ content, health-checks entrypoints, stages immutable package versions, and atomically switches `active-runtime.json` only after all packages pass. A failure before the pointer swap retains the previous active pointer and removes newly committed unactivated directories.

This is not production activation by itself. The API/Desktop call path, trusted release configuration, actual bounded HTTPS downloader, resource/disk-space reservation, OS-specific health checks, rollback/package E2E and validation remain open. The release trust root and manifest URL must come from reviewed release configuration; they are not fabricated. `desktop/macos/Runner/runtime-acquisition-config.json` remains `{}` and runtime acquisition must remain disabled. Tests are not run; ADR-062 remains OPEN / NOT ACCEPTED.

---

## ADR-062 implementation note — Dependency closure planning remains non-installing (2026-10-25)

The v2 contract now has a pure dependency-closure resolver in `backend/agent/inference/runtime_manifest_v2_dependencies.py`. It resolves required dependencies by exact runtime ID, version, and target and returns a deterministic dependency-first plan. Missing/incompatible edges, ambiguous roots, duplicate identities, and cycles are rejected. Optional dependencies are omitted from the required closure.

This helper is not an authorization boundary and must only receive a contract returned by `TrustedRuntimeManifestV2Loader`. It performs no I/O and does not make a candidate installable. Installer integration must still bind the trusted manifest, candidate-bound consent, refreshed trust/replay verification, all dependency artifacts, safe extraction, health checks, atomic activation, and rollback as one lifecycle. Local validation is pending. ADR-062 remains open for installer integration; Runtime acquisition remains disabled.

---

## ADR-062 — Declarative Runtime Manifest Contract v2

**Date:** 2026-10-24
**Status:** V2 PARSER/LOADER/CATALOG INTEGRATED FOR REVIEW ONLY; INSTALLER INTEGRATION AND LOCAL VALIDATION OPEN
**Related:** ADR-058, ADR-060, ADR-061; docs/protocols/RUNTIME_PACKAGING_AUDIT.md

### Context

The schema-v1 package model validates target, HTTPS URL, digest, and download size but does not describe an exact dependency graph, archive extraction bounds, a typed entrypoint, or resource requirements. Those fields are prerequisites for an acquisition lifecycle, but parsing them must not imply that a manifest is trusted or that a package is installable.

### Decision

1. Add a side-effect-free schema-v2 parser as an additive contract. Keep schema-v1 behavior unchanged for existing callers until a separately reviewed integration migrates the trust verifier, loader, catalog response, and compatibility tests together.
2. Require exact SemVer package and minimum-app versions, immutable release IDs, explicit target dimensions, an allowlisted HTTPS artifact URL, archive format/size/unpacked-size/SHA-256/entry-count bounds, a relative typed entrypoint, explicit RAM/disk/rollback requirements, exact dependency versions, and declared capability requirements.
3. Resolve required dependency edges against exact package identity and target within the same manifest; reject missing/incompatible required edges, duplicate identities, duplicate dependencies, self-dependencies, and cycles. Optional unresolved dependencies remain explicit and are not counted as a complete required closure.
4. Restrict archive formats and entrypoint kinds to enumerated values. Symlinks are prohibited by the contract. This is a declaration only: a future extractor must independently enforce archive entry path, file type, count, size, and link policy.
5. Decode bounded UTF-8 JSON, reject duplicate object keys and non-finite constants, and return frozen typed dataclasses. Parsing performs no network, filesystem, trust-store, replay-state, download, extraction, installation, or execution side effects.
6. Schema v2 parsing is not signature verification, release trust, artifact digest verification, extraction validation, or activation approval. The v2 parser is now wired to the trusted v2 loader and review-only catalog endpoint. Candidates remain non-installable until the v2 dependency closure is connected to a safe installer/activation lifecycle and local regression validation passes; all acquisition remains disabled.

### Rationale

An additive parser avoids breaking schema-v1 callers and permits the new contract to be reviewed independently. Separating serialization validity, semantic validity, compatibility, cryptographic trust, downloaded-artifact verification, and activation eligibility prevents one validation layer from being mistaken for another.

### Consequences and acceptance

- The new parser and focused positive/negative/compatibility tests are proposed in backend/agent/inference/runtime_manifest_contract.py and backend/tests/test_runtime_manifest_contract.py.
- These tests have not been run locally in this environment; no validation pass is claimed.
- The review-only catalog endpoint now dispatches schema v2 through `TrustedRuntimeManifestV2Loader` (including signature/freshness/replay checks) and returns v2 dependency/resource metadata. The remaining gap is integration from trusted v2 package metadata into the installer/activation lifecycle; no acquisition is enabled. The empty macOS acquisition configuration and replay-state policy remain unchanged.
- Runtime download, extraction, installation, activation, model loading, and generation remain disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## ADR-060 — Release-owned Runtime acquisition configuration delivery

**Date:** 2026-10-24
**Status:** ACCEPTED DESIGN; IMPLEMENTATION AND RELEASE VALIDATION OPEN
**Related:** ADR-058, ADR-059; `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`

### Context

`backend/api/native_inference.py` requires `MYAGENT_RUNTIME_ACQUISITION_CONFIG` for an explicit catalog check. The macOS launcher uses an explicit child-process environment but does not pass this setting. Inheriting the parent environment would make trust policy depend on user-controlled process state; embedding fabricated endpoint/key values would falsely imply production trust.

### Decision

1. Production acquisition configuration is a release-owned public configuration artifact delivered inside the signed application bundle. It is not read from arbitrary inherited environment variables, user-writable application state, API parameters, Provider output, or the remote manifest itself.
2. The platform-owned launcher is the only component allowed to read that bundle resource and pass its bounded UTF-8 JSON content to the backend through `MYAGENT_RUNTIME_ACQUISITION_CONFIG`.
3. The resource must be a regular non-symlink file, bounded to 64 KiB, and included by the release packaging configuration. Missing, unreadable, oversized, malformed, or schema-invalid configuration leaves catalog acquisition unavailable; it must never trigger a fallback to a weaker trust source.
4. The backend remains responsible for validating the configuration schema, trust domain, trusted public keys, revoked key IDs, HTTPS endpoint, and host allowlist. The bundled public key is a trust anchor only because it is delivered by the reviewed release artifact; it is not a secret.
5. No production key, endpoint, trust domain, or replay checkpoint is fabricated by this change. Until a reviewed release artifact supplies valid values and replay state is explicitly provisioned, runtime catalog checks must continue to fail closed.
6. This decision does not authorize automatic download, installation, activation, model loading, or generation at startup.

### Rationale

A signed release bundle provides a reviewable ownership boundary for trust policy and keeps it separate from mutable user state and untrusted network metadata. The explicit launcher environment prevents accidental inheritance. Backend validation remains defense in depth rather than treating bundle presence as sufficient validation.

### Consequences and acceptance

- The macOS launcher now reads the bundled `runtime-acquisition-config.json` through a bounded strict-UTF-8 reader and passes it only when it is a non-symlink regular file, at most 64 KiB, and a non-empty JSON object. The Xcode project includes the resource and reader; the checked-in resource is deliberately `{}` and therefore fails closed rather than fabricating trust values.
- Native XCTest cases now cover missing, valid JSON, symlink, directory/non-regular, oversized, invalid UTF-8, malformed JSON, and empty JSON inputs. These tests have been added but have not been run in this environment.
- Local macOS tests, packaged app verification, backend configuration tests, release packaging replacement with a reviewed real trust artifact, replay-state provisioning review, and real release-owned trust artifact review are required before enabling acquisition.
- Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## ADR-059 — Explicit application-state-root handoff for runtime replay state

**Date:** 2026-10-23
**Status:** PARTIALLY IMPLEMENTED ON macOS; VALIDATION AND CROSS-PLATFORM INTEGRATION OPEN
**Related:** ADR-058; docs/desktop/RUNTIME_REPLAY_STATE_OWNERSHIP.md

### Context and source evidence

The backend replay-state owner requires an explicit application state root. Current source now contains a macOS launch boundary: desktop/lib/services/backend_supervisor.dart invokes a native start method and polls the health endpoint; desktop/lib/main.dart calls the supervisor; and desktop/macos/Runner/AppDelegate.swift launches the packaged backend, resolves the per-user Application Support root, and passes MYAGENT_APP_STATE_ROOT and MYAGENT_MANAGED_RUNTIME_ROOT through the child process environment. Older notes claiming the repository has no supervisor are stale snapshots.

### Decision

1. The platform-specific trusted backend launcher owns the application-support root; the backend must not infer it from current working directory, temporary storage, guessed home paths, API inputs, or Provider output.
2. The macOS launcher passes the absolute root using MYAGENT_APP_STATE_ROOT. This is a process-boundary configuration contract, not an API parameter.
3. Backend configuration rejects missing/empty/relative/symlinked/non-directory roots and has no fallback. The macOS launcher must also reject unsafe roots and maintain private permissions.
4. Replay checkpoint provisioning remains explicit and must occur only within an approved manifest workflow after release trust configuration is reviewed. Neither app startup nor catalog check may silently create replay state.
5. Stable trust-domain identity comes from reviewed release configuration, not from downloaded manifest/package data or user-controlled text.
6. This implementation currently establishes a macOS source path only. A Windows launcher/root contract, complete lifecycle tests, and packaged-app validation remain open.

### Rationale

The process boundary now exists for macOS, so the earlier blanket claim that the launcher is absent is no longer accurate. Source existence is not acceptance: readiness failures, child process lifecycle, path security and packaging must be validated locally before relying on this path in a release.

### Consequences and acceptance

- Runtime acquisition remains disabled; this ADR does not authorize startup downloads or replay-state provisioning.
- Run focused Flutter supervisor/service tests and analyzer locally; exercise packaged backend start, readiness timeout, early exit, termination, occupied port and unsafe state-root scenarios.
- Verify the backend receives the expected root in the packaged environment and that missing replay state fails closed without network access or implicit creation.
- Add and validate the equivalent Windows lifecycle before claiming cross-platform completion.
- Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## ADR-058 — Install-Time Host Detection and Consent-Gated Runtime Acquisition

**Date:** 2026-10-23
**Status:** ACCEPTED; IMPLEMENTATION NOT COMPLETE
**Supersedes:** ADR-057's requirement to bundle a native inference baseline in each distribution. ADR-057's trust, consent, staging, health-check, offline and rollback safeguards remain applicable.

### Context

A native inference dependency can vary by operating system, CPU architecture, ABI and supported acceleration backend. Embedding one selected runtime in the application package would either make the installer unnecessarily platform-specific or risk shipping an incompatible runtime. The desktop application and its bootstrap/update logic are the installed baseline; target-specific inference runtimes are acquired after host detection.

### Decision

1. Do not require the llama.cpp runtime binary to be bundled into the general application installer.
2. On first launch, detect and normalize the OS, CPU architecture and relevant runtime capabilities. Accelerator detection must be evidence-based; do not infer GPU/backend support from OS and CPU alone.
3. Use the release-trusted signed manifest and strict package policy to select a compatible package for the detected host. If no exact compatible candidate exists, fail closed and explain that native inference is unavailable; do not guess a nearby target.
4. Before downloading, present the exact runtime, version, OS/architecture/backend target, size, digest identity and relevant licensing/release information. Download and install only after explicit user approval for that exact candidate.
5. After approval, perform bounded download, signature/manifest policy checks, exact size and SHA-256 verification, safe extraction into a private staging directory, executable/health checks, activation and rollback safeguards. Approval must be invalidated if candidate identity changes.
6. The initial app install must include the capability detector, trusted manifest verification policy, consent UI and acquisition coordinator. Those bootstrap components must not themselves require the target-specific inference runtime to run.
7. If the user declines, the network is unavailable, or validation/install fails, keep the application usable for non-inference features and leave any previously working runtime untouched. Never silently download/install or replace an active runtime.
8. Startup update checks may offer a newer compatible version, but must use the same explicit-consent and safe-staging lifecycle as first-time acquisition.

### Consequences and acceptance criteria

- Runtime artifacts are fetched only after host detection and only from release-trusted metadata; the app installer does not pretend to contain a universal runtime.
- Runtime target metadata must distinguish OS, CPU architecture and backend/ABI where those dimensions affect compatibility.
- Tests must cover OS/architecture/backend selection, unsupported targets, no-network startup, consent declined, changed candidate after consent, bad digest/signature, interrupted download, unsafe archive, failed health check and rollback.
- Release acceptance requires target-specific local validation of the downloaded runtime and proof that declining/failed acquisition leaves the app in a safe, usable state.
- This is an architecture decision only. It does not claim downloader, consent UI, installation, activation or rollback is implemented.

---


## ADR-057 — Bundled Baseline Runtime and Consent-Gated Platform Updates

**Date:** 2026-10-23
**Status:** ACCEPTED AS TARGET ARCHITECTURE; IMPLEMENTATION NOT COMPLETE

### Decision

MyAgent must ship with a known-good baseline runtime for each supported distribution target, or with the baseline runtime included in that target's installer/package. The application must not require a user to manually install a runtime for the supported baseline path.

At application startup, the update coordinator checks for a newer compatible runtime using a signed, release-trusted manifest. It must not download, install, activate, or replace runtime files before the user explicitly approves the proposed update. If no newer compatible package exists, the bundled or already-installed known-good runtime remains active.

Runtime artifacts that depend on operating system, CPU architecture, accelerator/backend, or ABI are selected only after the app detects the host capabilities. The selected package must match an explicit platform target and capability policy. Unsupported or ambiguous targets fail closed; the app must never guess a binary or silently fall back to an incompatible build.

### Context

The current repository has package metadata validation, Ed25519 manifest verification, a release-controlled trust store, durable anti-replay state, and a trusted manifest loader. It does not yet implement a complete startup update coordinator, downloader, archive extractor, installer, consent UI, activation/rollback manager, nor prove that a baseline runtime is included in each installer. These components must not be described as delivered.

### Rationale

A bundled baseline provides immediate offline usability and a known-good recovery path. Signed metadata, platform targeting and explicit consent allow updates without transferring trust to an arbitrary download endpoint or silently changing executable code. Separating check, download, staging, activation and rollback makes failures recoverable.

### Consequences

- Each supported OS/architecture distribution must declare its baseline runtime identity, version, hash and licensing/provenance metadata; release packaging must verify the artifact is present and runnable.
- Update checks may run at startup, but network failure, unavailable manifests, expiry, signature failure or unsupported targets must not disable the known-good baseline.
- User approval applies to a specific displayed runtime ID/version/target/size and verified digest. Any change to that proposal requires renewed approval.
- Downloaded packages are staged in a private versioned location, size/hash checked, safely extracted and health-checked before activation.
- Activation is atomic where supported. The previous known-good runtime is retained until the candidate passes its health check; failure restores or preserves the prior active runtime.
- Declining or deferring an update must not trigger a background or later silent install. The app may remind the user according to explicit product policy.
- Platform-specific runtime artifacts are selected after capability detection; accelerator support must be verified, not inferred from OS/CPU alone.
- The existing signed manifest loader is a prerequisite, not an updater. Runtime downloads and installation remain disabled until the separate lifecycle components and local tests are implemented.

### Acceptance criteria

1. Fresh install can use its packaged baseline offline without a manual dependency-install step.
2. Startup checks are bounded and fail open to the known-good local runtime on network/update-service failure.
3. Only signed, fresh, anti-replay-protected manifests can propose a package.
4. OS/architecture/backend selection is deterministic and rejects zero or multiple matching candidates.
5. No executable download/install/activation occurs without explicit approval bound to the exact candidate.
6. Download size, digest, redirect policy, archive paths/links, staging permissions and executable health are validated.
7. Interrupted/failed update leaves the old active runtime usable; rollback is tested.
8. Local tests cover check failure, invalid signature, no update, compatible update, incompatible platform, declined consent, interrupted download, corrupt digest, extraction attack, activation failure and rollback.
9. Real Windows and macOS local acceptance proves baseline startup and at least one approved update path per supported distribution.

## ADR-056 — Release-controlled Runtime Trust Store and Durable Replay State

**Date:** 2026-10-23
**Status:** SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING

### Decision
Runtime manifest verification receives active Ed25519 public keys only from a validated trust-store document shipped through a reviewed application release. Revoked key IDs are excluded from verifier construction; trust-store updates are not fetched from the manifest endpoint and no online self-rotation is allowed. Accepted manifest sequence and exact payload SHA-256 are stored in an explicit, trust-domain-scoped local checkpoint. Acceptance must pass through one replay coordinator per application process, which verifies against the loaded checkpoint and atomically persists a newer checkpoint before returning the verified manifest.

### Context
The signature verifier previously accepted caller-provided keys and replay state, leaving trust-store policy and durable anti-replay persistence to its caller. Restarting without an external durable checkpoint could otherwise lose downgrade/replay protection.

### Rationale
Release-managed keys provide a separate trust channel from remote manifests. Atomic same-directory replacement and file/directory synchronization reduce torn-write risk. Missing, corrupt, wrong-domain, symlinked, or invalid replay state fails closed rather than silently resetting sequence history.

### Consequences
- Key rotation and revocation occur through a reviewed application release that updates the trust-store document; no remote manifest can grant trust to a new key.
- Replay state must be explicitly initialized and kept in an application-private directory whose parent already exists.
- One coordinator instance serializes acceptance within a process. Multi-process writers are not supported by this implementation and must not be configured.
- This batch does not add download, extraction, installation, consent, activation, rollback, or runtime package-manifest integration.
- Local tests must pass before this source is accepted; runtime installation remains disabled.

### Validation
Source and regression tests have been committed. Local execution of the new trust/replay suite is pending; see `docs/history/VALIDATION_LOG.md`.

---

## ADR-054 — Request-scoped WebView Network/SSE capture

**Date:** 2026-10-22
**Status:** IMPLEMENTED IN SOURCE; LOCAL VALIDATION REQUIRED

### Decision
Each Provider WebView session permits at most one active bridge submission. Overlapping `/send` requests fail fast with `provider_session_busy`; they are not queued or retried automatically. Network capture snapshots the bridge `request_id` and a monotonically incremented capture generation. Fetch and XHR capture paths publish only while both still match current page-side state, and Dart rejects empty or mismatched request identities before parsing captured SSE. Chunked transfer re-checks both request ID and capture generation on every read, so an identity mismatch cannot fall through to a generic latest-buffer read. An incomplete or mismatched chunk transfer is not parsed as a candidate response.

### Context
Fetch/XHR hooks share a page-level bounded capture buffer. Concurrent bridge turns could reset that buffer while an earlier stream was still being read, causing cross-request response attribution. The Provider UI also has one composer and cannot safely submit multiple turns concurrently.

### Rationale
Fail-fast serialization is simpler and safer than introducing an implicit queue whose cancellation/deadline semantics would need another lifecycle layer. Request ID + generation guards prevent stale asynchronous readers from publishing into a later turn. The bridge ID is not represented as a Provider-internal request ID; where Provider-internal IDs are unavailable, correlation is bounded to the controlled bridge interaction.

### Consequences
- Existing terminal detection, response extraction, semantic framing, and Action validation remain authoritative.
- DOM remains a guarded fallback and cannot bypass semantic or execution contracts.
- No retry occurs after uncertain submission.
- Remote JavaScript configuration and WebView package migration remain deferred.

### Validation
Unit tests were added for provider-session serialization predicates and exact capture identity, but local formatting/tests/analyzer and live macOS E2E have not been run. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## ADR-053 — Correlated Provider response lifecycle and terminal-once semantics

**Date:** 2026-10-22
**Status:** IMPLEMENTED IN SOURCE; LOCAL VALIDATION REQUIRED

### Decision

Each Desktop Provider request follows a deterministic lifecycle (`idle`, `sending`, `streaming`, and one terminal state: `done`, `error`, `timeout`, or `cancelled`). Events are correlated by `request_id` and `provider`, include a monotonically increasing sequence number, and distinguish state transitions from content deltas. Terminal states cannot be replaced by late chunks or duplicate terminal notifications.

### Context

The existing WebView integration already captures ChatGPT Fetch/XHR and reconstructs request-scoped SSE, while the DOM completion probe is a fallback. A lifecycle contract is needed without replacing working network instrumentation or migrating WebView packages without evidence.

### Rationale

Correlation and terminal-once rules reduce stale-response acceptance and duplicate-completion races. Provider output remains untrusted: lifecycle state does not authorize execution or bypass semantic/action validation. Retry after uncertain submission is excluded because it could duplicate user-visible work.

### Consequences

- Lifecycle diagnostics contain metadata only; prompt and response bodies are not logged.
- Existing 10-second JavaScript and 60-second response deadlines remain unchanged in this slice.
- Fetch/XHR/SSE remains preferred; DOM remains a guarded fallback.
- Remote configuration and JSChannel push delivery are deferred until a verified server-side contract and integration-test environment exist.

### Validation

Regression tests were added for event ordering, invalid transitions, identity validation, late chunks, and duplicate terminal states. Dart formatting, Flutter tests, analyzer, and live macOS E2E have not been run by the assistant. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## ADR-052 — Isolated request classification before response generation

**Date:** 2026-10-21
**Status:** IMPLEMENTED IN SOURCE; LOCAL VALIDATION REQUIRED

### Decision
The first Provider interaction classifies only the current request as PROJECT, TASK, CHAT, QUESTION, or AMBIGUOUS. It uses a request-correlated marker envelope and must not generate the answer, project plan, requirements, or operations. Once classification completes, CHAT/QUESTION returns the minimal validated classification to the router; the normal response is requested in a distinct Provider interaction with the original user prompt. The Desktop bridge must verify a fresh ChatGPT conversation between these interactions.

### Context
A live macOS E2E returned a semantic JSON description of a chocolate-cake recipe instead of the recipe itself. The previous prompt asked the first interaction to classify and construct a full semantic graph, coupling classification with task analysis and creating a failure path before response generation.

### Consequences
- CHAT/QUESTION classification does not construct or validate an operation graph.
- The original user prompt is passed unchanged to the response-only interaction.
- TASK retains a separate structured semantic-resolution interaction. PROJECT now routes directly from classification to the dedicated project-planning template, with request-specific response markers.
- Classification and answer content are never interchangeable.
- Any disagreement between the classification result and the subsequent structured semantic result fails closed.
- The request-level ID is correlated across stages, while the Desktop bridge isolates the provider conversations.

### Validation
Regression tests were added for classification scope, direct CHAT/PROJECT routing, and response-marker framing. No backend test suite or local macOS E2E was run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## ADR-051 — Terminal-gated ChatGPT response publication

**Date:** 2026-10-21
**Status:** IMPLEMENTED IN SOURCE; LOCAL VALIDATION REQUIRED

### Decision
For ChatGPT `CHAT` and `QUESTION` interactions, a non-empty DOM/body snapshot is not sufficient evidence that the answer is final. The bridge must wait until the correlated network capture is available and carries a provider terminal signal before evaluating network text or DOM fallback for publication.

### Context
A user-provided macOS trace reported a complete SSE capture and terminal marker but only a 78-character extracted response, while intermediate serialized string deltas were present in the event diagnostics. Separately, the observer could sample stable DOM text while the provider was still thinking or handling tools.

### Rationale
Provider UIs may render intermediate text, tool-related text, and media-generation prompts before the final answer. DOM stability is not equivalent to provider completion. The request-correlated terminal SSE signal is the available completion boundary for this ChatGPT integration.

### Consequences
- CHAT/QUESTION candidate selection is deferred until the correlated capture is available and terminal.
- Stable DOM/body text cannot bypass that gate.
- SSE reconstruction still requires its own regression coverage; terminal gating does not by itself prove the extracted content is complete.
- Other providers and execution/planning paths retain their existing completion contracts.
- No user prompt markers are injected: such markers are not a reliable provider terminal signal and could leak into visible output.

### Validation
Source/test changes were committed, but local Flutter tests, formatter/analyzer, and live macOS E2E have not been run by the assistant. ADR remains pending validation; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

**Date:** 2026-10-19
**Status:** IMPLEMENTED IN SOURCE; VALIDATION PENDING

### Decision

Provider response text remains the preserved source payload, but Desktop must not render it as an unformatted `SelectableText` when it contains rich content. The result surface uses a dedicated `RichResponseRenderer` that supports Markdown and sanitized static HTML, renders standard links and network images, and maps known provider component tags to readable fallbacks.

### Security and compatibility boundaries

- Provider output is untrusted display data; it does not become an execution instruction.
- Convert Markdown to HTML, then rebuild only an explicit HTML element/attribute allowlist before rendering.
- Drop scripts, stylesheets, embedded active content, SVG/MathML, event-handler attributes and unsupported attributes. Permit only a value-validated inline CSS subset (colors, font emphasis/size, alignment, line-height and whitespace); reject arbitrary CSS and URL-based styles. Only HTTP(S) image URLs and HTTP(S)/mailto links are retained.
- External links open through the operating system URL handler.
- Plain-text responses retain the existing selectable-text path.
- Internal component tags such as `Entity` should preserve their visible label. Citation refs without resolvable source metadata are omitted rather than fabricated. Image-search queries are not image URLs and must never be converted into invented URLs; show a readable fallback until a real image source is available.

### Consequences

The presentation layer can render headings, lists, emphasis, code, safe HTML, images and links without changing the provider response contract or Action execution path. Full support for provider-specific components still requires a typed component/source contract; this initial adapter uses safe fallbacks for unresolved citation and image-query components.

### Validation

Source and regression tests have been added. Flutter tests, dependency resolution, analyzer/formatter and real macOS E2E have not been run by the assistant. Do not treat this ADR as runtime-validated until the developer runs the focused tests and inspects the rich Tesla response in the Desktop app.

## ADR-050 — Provider-First Semantic Request Classification

**Date:** 2026-10-19
**Status:** ACCEPTED DESIGN; IMPLEMENTATION IN PROGRESS

### Decision

Natural-language intent classification is delegated to the configured Provider through the explicit non-executing `semantic_admission` interaction. Deterministic application code canonicalizes and validates the semantic envelope, applies authorization and policy, and routes the request. Keyword/regex heuristics are not the authority for inferring the user's intent. Explicit `mission:` and `project:` prefixes remain supported as explicit compatibility contracts.

### Context

Four real Desktop requests showed that provider semantic admission could classify CHAT/QUESTION correctly, while downstream execution capture failed for simple CHAT and normal natural-language answers were treated as invalid JSON by boundary diagnostics. A product recommendation also coincided with an unexpected Workspace file. The trace supports separating semantic classification, user-facing response parsing, and Action extraction; it does not alone prove the exact code path that created that file.

### Rationale

A Provider can interpret varied natural-language expressions more flexibly than an expanding hand-maintained classifier. However, model output is untrusted and can be malformed or unsafe. Deterministic validation and execution boundaries remain necessary for security, reproducibility, authorization, lifecycle and filesystem safety.

### Consequences

- Provider semantic admission must precede routing for natural-language requests.
- Stage A is internal control-plane data; Stage B generates the user-facing response or execution output.
- CHAT/QUESTION response text does not have to be Action JSON.
- Workspace mutation requires a separate explicit, validated Action through ActionProtocol → ActionValidator → ActionExecutor.
- Project creation still requires durable plan persistence and a pause until explicit Resume Build.
- Timeouts, cancellation, late responses and duplicate execution remain governed by RequestWorker/request lifecycle.
- Tests and real Desktop E2E are required; this decision does not claim Phase 25.7 acceptance.

### Status

Design accepted. Initial provider-first routing regression tests and protocol documentation committed on `main`. Local validation and real macOS Desktop E2E are pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## ADR-049 — Initial backend capability matrix (2026-10-17; evidence status: UNVERIFIED)

This is the **current enablement matrix**, not a claim that every listed platform/filesystem is inherently incapable of CAS. The product portability requirement remains broad, but the repository has not supplied per-target proof of atomic expected-prior-state replacement against non-cooperating writers. Therefore the effective default for existing-target conditional replacement is disabled for every unverified entry.

| Backend OS target | Storage/mount class | Existing-target digest-conditioned atomic replacement | External direct editing |
|---|---|---|---|
| Linux | Local filesystem (specific type/version not established) | DISABLED — `UNSUPPORTED_ATOMIC_CAS` until proven | Permitted |
| Linux | Network/shared filesystem or remote mount | DISABLED — `UNSUPPORTED_ATOMIC_CAS` until proven | Permitted |
| Linux | Container/VM/bind-mounted/virtualized storage | DISABLED — `UNSUPPORTED_ATOMIC_CAS` until proven | Permitted |
| Windows | Local filesystem (specific type/version not established) | DISABLED — `UNSUPPORTED_ATOMIC_CAS` until proven | Permitted |
| Windows | Network/shared filesystem or remote mount | DISABLED — `UNSUPPORTED_ATOMIC_CAS` until proven | Permitted |
| Windows | Container/VM/bind-mounted/virtualized storage | DISABLED — `UNSUPPORTED_ATOMIC_CAS` until proven | Permitted |
| macOS | Local filesystem (specific type/version not established) | DISABLED — `UNSUPPORTED_ATOMIC_CAS` until proven | Permitted |
| macOS | Network/shared filesystem or remote mount | DISABLED — `UNSUPPORTED_ATOMIC_CAS` until proven | Permitted |
| macOS | Container/VM/bind-mounted/virtualized storage | DISABLED — `UNSUPPORTED_ATOMIC_CAS` until proven | Permitted |
| Any OS | Any other/unclassified filesystem or deployment | DISABLED — `UNSUPPORTED_ATOMIC_CAS` until proven | Permitted |

**Promotion criteria for an individual matrix entry:** identify the exact OS/version, filesystem/provider and version, mount/virtualization configuration, target identity rules, and competing-writer model; cite authoritative primitive semantics; then run local race, replacement-conflict, symlink/identity, crash and durability tests on that exact environment. A CI runner or passing test on one environment does not promote other rows. No row is currently promoted by this repository evidence. New-file no-replace publication is a separate capability and is not certified by this table.

---

## 2026-10-17 — Operating boundary from existing product requirements (BLOCKED / NOT ACCEPTED)

The already-recorded product requirements are broad portability across Linux, Windows, macOS, any filesystem/deployment, while external Workspace editing remains permitted. These requirements do not establish that universal digest-conditioned atomic replacement is feasible. Operating boundary: do not promise universal CAS for arbitrary shared local files; enable existing-target conditional replacement only for a specific target/environment after proving atomic expected-prior-state comparison and publication against the actual competing-writer model. Unknown/unproven targets return `UNSUPPORTED_ATOMIC_CAS`. Keep fail-closed behavior; no hash-then-replace, advisory-lock, staging, or read-back fallback. This is a constraint-derived operating rule, not an accepted universal implementation. The official deployment matrix and per-entry evidence remain required. Runtime unchanged; tests/validation NOT RUN.

---

## 2026-10-17 — ADR-049 decision gate clarified after mutation-path audit (BLOCKED / NOT ACCEPTED)

The current-source audit confirms that canonical file Actions are not the only possible writers to a Workspace: WorkspaceManager lifecycle/config persistence, `touch`/`mkdir` subprocesses, allowed `flutter`/`dart` processes, IDE/Computer Use GUI paths, and explicitly permitted external editors can change files outside FileSystemManager coordination. A provider-level conditional-write API does not guard direct local writes to the same files; artifact hashing/read-back is not exclusion or CAS.

**No implementation is authorized by this audit.** The product owner must choose the guarantee boundary: (1) CAS for a distinct authoritative target where all writes, including external edits, are mediated/synchronized; or (2) arbitrary direct edits on the same local Workspace, for which no universal expected-content CAS guarantee may be claimed without a proven primitive for every supported deployment and writer semantics. Issue #311 now records this decision gate. Existing-target replacement remains fail-closed; ADR-049 stays BLOCKED / NOT ACCEPTED.

---
## 2026-10-17 — Workspace mutation-path feasibility audit (SOURCE-ONLY; ADR-049 BLOCKED)

A bounded re-read of the current `main` source was completed before choosing a CAS implementation. Evidence:

- Canonical file Actions (`create_file`, `write_file`, `delete_file`, `move_file`) delegate to `FileSystemManager`; `ProjectRevisionWorkspaceMutationPlan` is admission-only and does not execute mutations.
- `backend/api/workspace.py` also exposes Workspace lifecycle/configuration endpoints. Those call `WorkspaceManager`, whose config persistence and project/workspace lifecycle operations write or delete paths directly rather than through a publication coordinator.
- `CommandExecutor` launches allowlisted `touch` and `mkdir` subprocesses with `shell=False`; argument/cwd checks constrain paths but do not route the resulting filesystem mutation through FileSystemManager.
- `TerminalProcessBoundary` permits `flutter` and `dart` processes in Workspace directories. `IdeAction` launches Android Studio and the macOS Computer Use adapter can send GUI input via `osascript`; subsequent IDE/GUI writes are outside the FileSystemManager call boundary.
- `GitSandbox` currently allowlists `status`, `diff`, `log`, and `branch`; the inspected code does not establish it as a general file-content writer, but branch operations are still side effects and should be represented in broader operation semantics if relevant.
- ArtifactManager's file read/hash and metadata checks are observations, not an exclusion mechanism against subsequent or foreign writes.

**Decision consequence:** an in-process lock, generic filesystem adapter, object-storage CAS API, staging directory, or read-back check alone cannot satisfy the existing requirement while arbitrary external editors and the above writer paths can mutate the same authoritative files. Cloud object-store preconditions only protect writes mediated by that provider API; they do not serialize local filesystem/IDE writes to a separate Workspace. Do not add a provider adapter until the product defines a storage-authority model and every mutation path, including external editing, is either mediated by it or explicitly outside the guarantee.

**Next gate:** keep replacement fail-closed and ADR-049 BLOCKED / NOT ACCEPTED. The remaining useful product-level decision is to define the guarantee boundary: (A) CAS applies only to a separately managed storage target and edits must be mediated/synchronized, or (B) arbitrary direct external editing of the same target remains supported—in which case a universal expected-content CAS guarantee cannot be promised on the current architecture. This audit is bounded, not a claim of complete repository-wide mutation coverage. No runtime code changed; tests and runtime validation NOT RUN.

---
## 2026-10-17 — External Workspace editing explicitly remains permitted (ADR-049; BLOCKED / NOT ACCEPTED)

**Product decision supplied by the user:** external editing must remain permitted. This includes treating IDE/editor/terminal/sync-client writes as potentially concurrent with Agent operations; do not rely on a policy that excludes those writers or on an exclusive Workspace ownership/broker model that requires denying their write access.

**Consequence for ADR-049:** the exclusive-ownership/isolation branch is not an acceptable substitute if it would prohibit external editing. The viable path is a genuinely atomic expected-prior-state conditional replacement primitive for every officially supported backend OS + filesystem + mount/deployment combination, with documented race, identity, durability, and failure semantics. A preflight hash followed by ordinary replace, process-local/advisory locks, staging, and post-write read-back are insufficient against concurrent external writers.

**Remaining blocker:** the supported backend deployment matrix and a proven primitive for every supported combination are still unspecified/unproven. Therefore existing-target replacement remains fail-closed; no runtime code changed; tests and runtime validation NOT RUN. This records the user's product constraint, not an implementation acceptance.

---

## 2026-10-17 — Computer-use UI mutation bypass detail (SOURCE-ONLY; ADR-049)

Further bounded source review of `backend/agent/computer_use/macos_adapter.py` and `backend/agent/computer_use/terminal.py` confirms the macOS adapter uses `osascript` for pointer/keyboard input and supports application launch/focus/close. The RUN_PROCESS route validates cwd within Workspace and restricts executable names to `flutter`/`dart`, but these controls do not stop the GUI application receiving input or child processes from writing Workspace files outside FileSystemManager coordination. This adds a concrete GUI-mediated writer path; it does not establish an exhaustive mutation inventory or an enforceable all-writer boundary. Existing-file replacement remains fail-closed. No runtime code changed; tests/validation NOT RUN.

---

## 2026-10-17 — Backend platform evidence addendum for ADR-049 (BLOCKED / NOT ACCEPTED)

Repository inspection adds the following bounded evidence: `.github/workflows/backend-ci.yml` runs backend CI on `ubuntu-22.04` with Python 3.12, while `.github/workflows/desktop-ci.yml` runs desktop CI on `macos-14`. These are CI runner configurations, not an authoritative product deployment/support matrix. `desktop/pubspec.yaml` does not establish backend filesystem targets; `backend/requirements.txt` does not declare a purpose-built conditional replacement dependency. The inspected repository evidence does not establish whether production supports Windows/macOS backend hosts, containers, or network/shared filesystems. Therefore this evidence does not unlock option 1: existing-file replacement remains fail-closed until supported OS/filesystem combinations and per-target CAS semantics are explicitly established, or an all-writer isolation/broker architecture is approved. No runtime code changed; tests and validation were NOT RUN. No branch was created.

---

## 2026-10-17 — Workspace ownership decision gate (DESIGN ONLY; BLOCKED)

**Decision:** the repository evidence is insufficient to select or implement an all-writer broker. The current product/architecture documents say Local Agent is the sole mutation authority and that Workspace mutation passes through the canonical Action boundary, but source inspection confirms process-mediated and lifecycle writes outside FileSystemManager coordination. The documents do not define whether external editors/terminals/sync clients are supported concurrent writers or whether they must be denied write access.

**Writer containment assessment (source-derived):**

| Writer class | Current source evidence | Can an in-process FileSystemManager lock contain it? | Missing condition |
| --- | --- | --- | --- |
| Canonical file Actions | Registered through ActionRegistry and use FileSystemManager | Only other cooperating calls through that same lock, if one existed | No current lock proves cross-process exclusion |
| Workspace lifecycle/config | WorkspaceManager directly creates directories, writes config/project metadata, and recursively deletes project roots | No | Route lifecycle mutation through an authoritative owner and serialize workspace identity/lifecycle with publication |
| Mutating command Actions | Command allowlist includes `touch` and `mkdir` | No | Replace direct mutation with broker-mediated effects or prevent the child process from writing authoritative Workspace paths |
| Tool subprocesses | `flutter`/`dart` can run with Workspace as cwd | No | Enforceable filesystem sandbox/permissions or a non-authoritative staging tree with controlled promotion plus safe final CAS |
| IDE / Computer Use | Android Studio and GUI input can change project files; `osascript` and process launch paths exist | No | Explicit product semantics plus enforceable OS-level access boundary; cooperative routing alone is insufficient |
| External editors / terminals / sync clients | Not controlled or proven absent by inspected repository source | No | Deployment-level ownership/access isolation, or a documented and enforceable contract excluding concurrent external writes |

**Options remain open; none is approved by this evidence:**

1. **Per-filesystem conditional primitive:** declare exact supported backend OS, filesystem, mount and deployment configurations, then prove target identity, atomic expected-state comparison, durability, and failure semantics for each supported configuration.
2. **Exclusive Workspace ownership:** define who may write authoritative Workspace files, route every in-product writer through the owner, and enforce external/process isolation at the OS/container/filesystem boundary. Staging alone is not sufficient unless final promotion is itself safe against foreign writers.
3. **Scoped product contract:** if external editing is intentionally unsupported during an operation, define the user-visible semantics and enforcement mechanism. A policy statement without enforcement does not establish CAS safety.

**Gate to proceed:** product/deployment ownership semantics and the supported backend OS/filesystem matrix must be explicitly decided and recorded. Until then, do not implement a broker or claim the writer inventory is complete. Existing-file replacement remains fail-closed; no runtime code changed; no tests or runtime validation were run.

---
## ADR-049 — Expected-State Workspace Replacement

**Status:** BLOCKED / NOT ACCEPTED.

**Context**

The canonical write contract carries `expected_prior_sha256`, but a read/hash followed by ordinary replacement is not atomic compare-and-swap and can overwrite a concurrent writer. The current implementation therefore rejects replacement even when the digest matches.

**Decision**

- Existing-file replacement remains fail-closed.
- **Source-only mutation-path inventory (bounded, not exhaustive):**
  - `FileSystemManager` provides text publication/write, file deletion, directory deletion/creation, and file move operations. Its no-replace helper uses Linux `renameat2(RENAME_NOREPLACE)` where available; the fallback performs a destination check followed by `os.rename` and is not a general cross-process atomic no-replace guarantee. This helper is not a content-CAS primitive.
  - `WorkspaceManager.create_project_workspace` creates directories and writes `.myagent/project.json` directly with `Path.write_text`; `delete_project_workspace` calls `shutil.rmtree`. These lifecycle mutations bypass `FileSystemManager` and therefore any lock scoped only to it.
  - **Additional `WorkspaceManager` mutation sites:** `_ensure_directory`/`create_workspace`/`set_default_workspace` create directories; `_persist_default_workspace` creates the config parent and writes `workspace.json` directly; `create_project_workspace` creates the project root, `.myagent`, and architecture/planning/rules/state directories before writing metadata; `delete_project_workspace` recursively removes the project root. These include both Workspace configuration and project lifecycle operations, not just artifact writes. `set_workspace` also persists config through `_persist_default_workspace`.
  - **`FileSystemManager` mutation surface:** `publish_text` stages bytes then publishes a previously absent file using a same-directory hard link; `write_text` intentionally refuses existing-file replacement; `delete_file` uses `os.unlink`; `delete_directory` uses `os.rmdir`; move uses `_rename_no_replace`, whose fallback has a check/rename race. These APIs are distinct from the direct `WorkspaceManager` writes above and neither surface alone controls subprocess/external writers.
  - `CommandExecutor.execute` launches allowlisted commands with `subprocess.run(..., shell=False)`. The allowlist includes mutating `touch` and `mkdir`, so path validation does not make these writes participate in filesystem-manager coordination.
  - `ProcessManager.run` launches a supplied executable with `subprocess.Popen(..., cwd=...)`, `shell=False`. Its API does not itself constrain executable identity or filesystem write capability; any action caller and its executable policy must be audited. A child process can mutate files under its working directory without using `FileSystemManager`.
  - **Caller-chain refinement:** `ActionExecutor.execute` validates then dispatches through `ActionRegistry`; `CommandAction` delegates to `CommandExecutor` with the current Workspace, and `ProcessAction` restricts executable names to `flutter`/`dart` before calling `ProcessManager`. This narrows the exposed executable set but does not make those tools read-only or route their filesystem writes through `FileSystemManager`. The action-level caller paths are confirmed; the full set of registry construction/registration sites and all other direct-write call sites has not yet been established.
  - External editors, terminals, synchronization tools, and other OS processes remain outside these in-process APIs; repository source cannot establish that they are absent or blocked by OS permissions.
  - **Coverage limitation:** this inventory confirms concrete bypasses but is not a repository-wide proof that every writer has been found. The GitHub code-search connector returned no indexed results for targeted searches, so the reviewed paths were fetched directly. Before selecting a broker architecture, continue the audit from action registrations/callers and enumerate every direct filesystem API, subprocess launch, and Workspace lifecycle operation.
- The repository does not currently define an authoritative backend OS/filesystem support matrix. Desktop Flutter metadata is not enough to infer backend filesystem guarantees.
- The reviewed native APIs do not establish the required operation “replace this target only if its current bytes have SHA-256 X”:
  - Linux `renameat2` documents `RENAME_NOREPLACE` (reject if destination exists) and `RENAME_EXCHANGE` (atomically exchange paths); neither performs a content-digest precondition.
  - macOS `renamex_np` documents exclusive-destination and swap operations on supported filesystems; neither performs a content-digest precondition.
  - Windows `ReplaceFileW` performs file replacement and preserves selected metadata, but its documented contract does not atomically assert an expected prior content digest.
- These API reviews do not prove that no specialized filesystem or purpose-built mechanism can ever provide CAS. They show that option 1 is not established by the standard native operations reviewed and cannot be implemented safely without a defined support matrix and stronger evidence.
- A shared in-process lock is insufficient in the current architecture: `CommandAction` permits `touch`/`mkdir`, `ProcessAction` runs `flutter`/`dart` inside Workspace, and external processes can write directly. Do not use check-then-`os.replace`, or describe a cooperative lock as protection against foreign writers.
- Next gate: define supported backend OS/filesystem combinations and prove a suitable conditional primitive for each, including identity, race, durability, and failure semantics. If no such primitive is available, explicitly choose an architecture that contains every writer (including subprocesses and external editors) or retain the limitation.
- Recommended next engineering step (design-first, not an implementation claim): complete a mutation-path inventory and define the Workspace ownership boundary before choosing the publication mechanism. Treat these as distinct writer classes: canonical filesystem actions; mutating command actions such as `touch`/`mkdir`; subprocesses such as `flutter`/`dart` running with Workspace as cwd; and processes outside the backend (editors, terminals, sync clients). A broker or staging directory can contain the first three only if every write-capable action is routed through it and subprocesses are prevented from writing the authoritative Workspace directly. It cannot contain arbitrary external writers unless the product also enforces an OS-level access boundary or explicitly makes external edits outside the supported concurrency contract.
- Do not begin with a refactor that merely moves writes into a staging directory and then uses ordinary `os.replace`: the final promotion still has the same compare-versus-replace race against external writers. Before implementation, choose and document one enforceable contract: (a) an evidence-backed conditional primitive for each supported target filesystem; or (b) an authoritative Workspace broker with enforceable exclusive ownership/access isolation, plus staging and controlled promotion. If neither can be enforced for a deployment, keep existing-target replacement disabled for that deployment.
- Proposed implementation order once the contract is selected: (1) enumerate and classify every Workspace mutation path; (2) define the supported deployment OS/filesystem/mount matrix and external-editor semantics; (3) implement the selected enforcement boundary; (4) only then implement conditional publication and conflict-safe reconciliation; (5) verify exact content/size/SHA-256 read-back through the same bound FileSystemManager before ArtifactManager registration. Do not treat staging, an in-process lock, or read-back alone as CAS.
- Preserve Workspace ownership and expected-state identity across publication/reconciliation. Never roll back over a newer/foreign version. Conflicts and unsupported replacement must return `ActionResult(success=False, ...)`.

**References**

- Linux `renameat2(2)`: https://man7.org/linux/man-pages/man2/renameat2.2.html
- macOS `renamex_np` semantics: https://keith.github.io/xcode-man-pages/rename.2.html
- Microsoft `ReplaceFileW`: https://learn.microsoft.com/windows/win32/api/winbase/nf-winbase-replacefilew

**Mutation-path inventory refinement (source-only; bounded)**

The following concrete registration and API paths were re-fetched from main for this review:

- `backend/core/agent_container.py` constructs one `WorkspaceManager` and `FileSystemManager`, then registers file create/write/delete/move, directory creation, command, process, IDE, and Computer Use actions in the central `ActionRegistry`.
- `backend/api/workspace.py` binds the container-level `workspace_manager` and `filesystem`. Its routes can change active/default Workspace, create/write files and directories, delete files/directories, and move files. These API operations share in-process objects but do not establish isolation from independent processes.
- `backend/agent/workspace.py` directly creates directories and writes Workspace configuration (`workspace.json`) and project metadata (`.myagent/project.json`); project deletion recursively removes a project root. These lifecycle/configuration writes are not mediated by `FileSystemManager`.
- `backend/agent/filesystem.py` uses descriptor-relative operations for much of its path handling and no-replace publication, but existing-file replacement intentionally rejects. The move fallback still performs a destination check followed by `os.rename`, as already documented.
- `CommandAction` reaches `CommandExecutor`, whose allowlist includes `touch` and `mkdir`; `ProcessAction` and the Computer Use terminal boundary allow `flutter`/`dart` processes with Workspace-contained working directories. Those child processes can write without routing each filesystem operation through `FileSystemManager`.
- `IdeAction` launches Android Studio for a project; the macOS Computer Use adapter can also launch processes and issue GUI input through `osascript`. Those paths do not provide a filesystem write-exclusion contract.

**Inventory result:** this confirms the central action registration and several direct and process-mediated writer classes, but does not prove repository-wide completeness. Targeted GitHub code searches returned no indexed matches, so search absence is not evidence that additional writers do not exist. This review did not exhaustively inspect every module for direct filesystem APIs, every subprocess caller, extension/plugin boundary, or OS-level process. No enforceable external-writer exclusion or authoritative backend OS/filesystem support matrix was found in the inspected evidence.

**Decision unchanged:** do not implement a broker, receipt, or replacement path on the assumption that this inventory is exhaustive. Existing-file replacement remains fail-closed. Before selecting an all-writer broker, complete the source audit and specify how external editors/processes are prevented from mutating authoritative Workspace state (or explicitly exclude those writers from the supported contract with enforceable product semantics).
**Publication-to-artifact contract gate (design-only; not yet implemented)**

A future implementation must distinguish three separate facts and must not infer one from another:

1. **Conditional publication result:** the filesystem boundary reports that the requested expected-prior state was atomically satisfied and the new bytes were published. This result must include the canonical Workspace identity, normalized relative path, operation identity, publication mode (create versus replace), expected prior digest when replacing, and resulting byte length/SHA-256.
2. **Bound read-back evidence:** secure read-back through the same Workspace-bound filesystem boundary observes bytes whose length and SHA-256 equal the publication result. A separately sampled metadata value is only a consistency check; it is not a substitute for the publication result.
3. **Artifact registration:** the registry accepts only the result plus matching read-back evidence for the same Workspace identity, path, operation, and resulting digest. A caller-provided path or a fresh digest computed without a successful publication result must not be treated as proof that this operation published the artifact.

The publication result should be immutable and operation-scoped (a receipt/record, not a bearer capability). It must be issued only after the selected conditional primitive reports success; ambiguous outcomes, stale expected digests, identity changes, unsupported targets, or read-back mismatches fail closed. Registration failure must not trigger an unconditional rollback, because that could overwrite a newer or foreign write.

**Critical limitation:** a receipt plus read-back does not solve mutation after the observation, and a FileSystemManager lock does not exclude IDEs, command/process children, Workspace lifecycle operations, or other external writers. Therefore this contract is necessary for provenance but insufficient for CAS acceptance until an enforceable all-writer boundary or a proven per-filesystem conditional primitive exists. Do not implement receipt-shaped metadata as a substitute for that missing guarantee. Existing-file replacement remains disabled.

**Required evidence before acceptance**

- An explicit supported backend OS/filesystem matrix and the exact conditional operation semantics for every supported target, or an approved all-writer isolation/broker architecture.
- Race-focused tests for matching/stale fingerprints, concurrent write, target deletion/recreation, symlink/non-regular targets, and preservation of foreign writes on failure.
- Exact secure Workspace read-back through the same bound `FileSystemManager` before ArtifactManager registration.
- Static review of permissions, cleanup, durability, ambiguous publication outcomes, and reconciliation; then local validation evidence supplied by the developer.

**Consequences**

Atomic no-replace creation is distinct from safe replacement. Existing-file replacement remains BLOCKED / NOT ACCEPTED. This research changed documentation only; tests and runtime validation were NOT RUN. Changes are on `main`; no branch was created.

---
## ADR-048 — Bounded Failure After Terminal Semantic SSE

**Status:** Implemented on main; regression tests added but NOT RUN.

**Context**

The Request Lifecycle and Desktop Bridge contracts require finalized semantic-admission payloads to fail closed when they cannot be canonicalized. Waiting for the generic 60-second response timeout after the provider stream has already reached a terminal marker obscures a known payload failure as a transport timeout.

**Decision**

- For `semantic_admission`, if capture is available, the SSE stream is terminal, and no extractable network semantic response exists, the bridge may inspect a fresh DOM/body fallback for a short bounded window.
- Count consecutive samples whose fallback is missing or rejected. After three consecutive misses, return `semantic_payload_missing` when no candidate exists, or `semantic_fallback_rejected` when a candidate exists but fails freshness/shape checks.
- A valid fallback resets the miss counter; incomplete streams and other interaction kinds do not trigger this terminal gate.
- Do not enlarge the SSE capture budget as part of this behavior. The existing 1 MiB cap remains.

**Rationale**

Terminal network evidence distinguishes a completed-but-unusable semantic response from an interaction that is still in progress. A short bounded fallback window preserves the opportunity for UI rendering without masking a known failure as a 60-second timeout.

**Consequences**

- Added an explicit helper and observer integration plus regression coverage for the three-miss threshold, incomplete streams, valid fallback, and rejected fallback.
- Tests and real Desktop E2E were NOT RUN; this is not Phase 25.7 acceptance evidence.

---

## ADR-047 — Bounded Desktop Bridge Cancellation Before Activation

**Status:** Implemented on main; regression tests added but NOT RUN.

**Context**

The `/cancel` HTTP request can race ahead of `/send` reaching the Desktop bridge. Previously, `cancel` rejected every inactive request, so a cancellation accepted by the outer request lifecycle could be lost at this boundary and the later `send` could still submit the prompt.

**Decision**

- Active requests use the existing request-scoped cancellation flag.
- Cancellation for an inactive, non-empty request ID is recorded in a bounded, one-shot pending set with a maximum of 256 entries.
- `send` consumes a pending cancellation synchronously before provider-controller lookup, request activation, or any asynchronous wait; it returns `cancelled` without submitting the prompt.
- Duplicate cancellation for an already pending ID is idempotently accepted. Blank IDs and requests exceeding the pending-set capacity are rejected.
- Acceptance of a pending cancellation is not evidence that a Provider interaction already in progress was stopped. Existing active-request cancellation semantics remain unchanged.

**Rationale**

This closes the cancel-before-activation race while keeping memory bounded and preserving the WebView bridge as transport rather than execution authority.

**Consequences**

- The Desktop bridge and request lifecycle contracts now explicitly describe pending cancellation semantics.
- Regression coverage verifies one-shot consumption and that the subsequent same-ID send does not inherit the cancellation.
- Tests, formatter, analyzer, build, and Desktop E2E were NOT RUN; this is not Phase 25.7 acceptance evidence.

---

## ADR-046 — Artifact Format Validation at the ArtifactManager Boundary

**Status:** Implemented on main; local validation and end-to-end artifact publication acceptance pending.

**Context**

Artifact registration is reachable through more than one lifecycle path. Validating formats only in `SoftwareFactoryArtifactBoundary` allows direct `ArtifactManager.register` callers, including `ProjectLifecycleComposer.register_artifact`, to bypass registered text-format checks. Generic Task output execution also needs the same format registry and exact Workspace read-back rules without creating a second mutation authority.

**Decision**

- `ArtifactManager.register` is the shared format-validation boundary for registered artifact metadata.
- For known registered text extensions, registration reads the actual Workspace content through the bound `FileSystemManager`, validates the content using the canonical artifact registry, then checks byte size and SHA-256 against filesystem metadata before storing the record.
- Unsupported binary artifact registration fails closed until a byte-oriented production/read-back path is supported.
- Unknown legacy extensions remain compatible and do not imply a format capability.
- Workspace mutation still must pass through `ActionProtocol → ActionValidator → ActionExecutor`; `ArtifactManager` is registration/evidence authority, not a mutation authority.
- Generic `TaskOutputContractExecutor` validates candidates before mutation and checks exact read-back after Action success using the same Workspace manager as `ActionExecutor`.

**Rationale**

A single registration boundary prevents direct lifecycle callers from bypassing format validation and keeps validation rules consistent. Comparing actual content, byte size and digest prevents a metadata record from being accepted when the file read-back does not match the registered format/content.

**Consequences / Remaining gaps**

- A failed post-mutation read-back can still leave a Workspace mutation behind. Concurrency-safe expected-prior-state checks, transactional publication and rollback/reconciliation are not implemented.
- The production provider-task path is not yet automatically wired to register its verified read-back with `ArtifactManager`.
- Unknown extensions remain a compatibility path, not evidence of registered-format validity.
- This ADR does not claim arbitrary binary/media production support.
- Tests were added but NOT RUN; local validation and real Workspace/Desktop acceptance remain required.

---

## ADR-045 — Request-scoped Desktop Workspace Visibility Verification

**Status:** Implemented on main; local validation and real Desktop acceptance pending.

**Context**

Filesystem existence and exact-content read-back do not prove that the Desktop Workspace Explorer rendered the requested paths. Root-only scans also cannot establish visibility of nested files.

**Decision**

For semantic metadata containing `ui_visibility_paths`, the backend creates a short-lived challenge scoped to the outer request ID. The Desktop Explorer polls while that request is active, scans each expected path's parent directory, scrolls the expected row into the list viewport, waits for a Flutter frame, checks that the row intersects the viewport, and submits the path with the opaque challenge token. The backend rejects invalid tokens, malformed/traversal paths, unexpected paths, terminal requests, and incomplete evidence. The execution engine waits at most 25 seconds and fails closed unless every expected path is reported. Exact file-content read-back remains an independent check.

**Rationale**

This preserves the boundary between filesystem action success and actual Desktop presentation, prevents a missing UI signal from being reported as success, and correlates evidence to one active request.

**Consequences**

- Added `WorkspaceVisibilityVerifier`, GET/POST challenge endpoints, ExecutionEngine verification integration, Desktop polling/render evidence, and nested-directory navigation.
- Challenge state is in-memory and is not recovered after backend restart; missing or incomplete evidence fails closed.
- Tests were added but have NOT been run in this environment. Local backend/Flutter tests, formatting/analyzer and a fresh Desktop E2E remain required.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

---

## ADR-041 — Copilot Embedded Authentication Boundary

**Status:** Proposed — embedded authentication unresolved; external-browser fallback removed.

**Context**

The Copilot WebView diagnostic captured Microsoft Entra AADSTS165000, indicating missing user-session context during the embedded authentication flow. Developer-machine probing did not achieve a successful Copilot login. The current Flutter WebView architecture has no supported mechanism to obtain a Copilot website session through a system browser and safely transfer that website session into the embedded WebView. The system-browser fallback was also found not to provide a useful user flow and has been removed.

**Decision**

Do not expose an external-browser login action as a workaround for Copilot. Copilot authentication remains unavailable in the current embedded WebView path until a supported, secure authentication/session design is identified and validated.

Do not attempt cookie injection, redirect-token extraction, User-Agent spoofing, or other session reconstruction. Do not imply that a system-browser login authenticates the embedded WebView.

**Rationale**

The observed AADSTS165000 failure and unsuccessful manual probe do not establish a supported in-app login path. An ineffective external-browser escape hatch adds UI without solving authentication. Any future approach must preserve the OAuth/session security boundary and the provider bridge contract.

**Consequences**

- No external-browser fallback is shown in the provider panel.
- Copilot embedded login remains explicitly unresolved; no authentication or readiness claim is made.
- A future authentication implementation requires a supported platform/session design, security review, and real developer-machine acceptance evidence.

**Status rule**

Do not promote this ADR to Accepted until a supported in-app Copilot authentication flow passes local validation and a real authentication/session acceptance probe.

---

## ADR-040 — Command Filesystem-Effect Reconciliation After Crash

**Status:** Accepted — Batch 23.7.7 locally validated

**Context**

The Phase 23.7 closure audit identified a bounded gap for command actions whose effects can be proven from the existing workspace authority after process recreation. Generic process actions do not retain authoritative historical postconditions, and arbitrary command output/PID state cannot establish prior execution.

**Decision**

Only `command: touch <workspace-relative-target>` and `command: mkdir <workspace-relative-target>` are eligible for crash reconciliation when a durable precondition proves the target was absent before execution. The existing `FileSystemManager` is the evidence authority; reconciliation remains non-mutating and feeds the existing `ProjectExecutionLoop` recovery path.

**Rationale**

For `touch` and `mkdir`, an observed target after restart is attributable to the crashed operation only when the target was durably absent before execution. Pre-existing targets, ambiguous target types and unsupported command forms remain `EFFECT_UNKNOWN` and fail closed.

**Consequences**

- `EFFECT_PRESENT` prevents duplicate execution through the canonical loop;
- `EFFECT_ABSENT` follows the existing bounded recovery policy;
- `EFFECT_UNKNOWN` remains fail-closed;
- process actions and other commands remain unsupported for historical reconciliation;
- no replay, rollback, process resurrection, new executor, scheduler, verifier or recovery engine is introduced;
- no arbitrary exactly-once guarantee is claimed.

**Validation**

- 42/42 focused + relevant regression tests PASS;
- literal production command crash/recreation acceptance PASS;
- compileall and diff checks PASS;
- working tree clean;
- local developer-machine validation is authoritative.

---

## ADR-039 — Production Crash Acceptance as the Executable Recovery Boundary

**Status:** Accepted — Batch 23.7.6 locally validated

**Decision**

Production crash acceptance for Phase 23.7.6 is established at the existing execution boundaries rather than by introducing a new recovery authority. The accepted path is:

`real production application → DurableOperationExecutionBoundary → ActionProtocol/ActionValidator/ActionExecutor → real side effect → process crash → fresh process/application boundary → durable unresolved operation → operation-specific evidence reconciliation → ProjectExecutionLoop → verification/recovery/terminal handling`.

A literal spawned-process crash is an acceptance mechanism only; it does not become a production execution authority or lifecycle component.

**Context**

Earlier Phase 23.7 batches established durable operation identity, side-effect classification, durable outcomes, operation-specific reconciliation and canonical loop integration. The remaining acceptance gap was proof that these boundaries survive an actual process termination and fresh application recreation on a real filesystem side effect.

**Rationale**

A same-process exception does not prove process recreation. The acceptance therefore requires a real child process to perform the authorized filesystem mutation and terminate after durable `IN_PROGRESS` but before a terminal outcome. A fresh application boundary must then discover the same unresolved operation, reconcile authoritative filesystem evidence and continue through the canonical loop without re-executing an already-present effect.

**Consequences**

- the production composition remains the accepted composition root;
- durable operation identity and attempt are preserved across process recreation;
- `EFFECT_PRESENT` prevents duplicate execution;
- `EFFECT_ABSENT` remains governed by existing bounded recovery policy;
- `EFFECT_UNKNOWN` remains fail-closed;
- reconciliation remains evidence-only;
- no arbitrary exactly-once guarantee, transaction coordinator, new recovery engine or new executor is introduced;
- local developer-machine execution remains the authoritative acceptance evidence.

**Validation**

- literal process crash/recreation acceptance: **1/1 PASS**;
- focused + relevant regression suite: **42/42 PASS**;
- compile/diff checks: **PASS**;
- working tree: **clean**.

---

## ADR-038 — Canonical ExecutionLoop Crash Recovery Composition

**Status:** Accepted — Batch 23.7.5 implemented and locally validated

Phase 23.7.5 composes durable unresolved operation reconciliation into the existing `ProjectExecutionLoop`. Reconciliation remains evidence-only; the loop owns orchestration and state transition. `ActionProtocol → ActionValidator → ActionExecutor` remains the sole mutation boundary. `EFFECT_PRESENT` prevents duplicate execution, `EFFECT_UNKNOWN` remains fail-closed, and `EFFECT_ABSENT` can only continue through existing bounded canonical policy without implicit operation identity reset.

Definition: `docs/history/PHASE23_BATCH23_7_5_CANONICAL_EXECUTION_LOOP_CRASH_RECOVERY_DEFINITION_2026-09-27.md`.
Contract: `docs/backend/CANONICAL_EXECUTION_LOOP_CRASH_RECOVERY_CONTRACT.md`.

---

## ADR-037 — Filesystem / Process Side-Effect Reconciliation

**Status:** Accepted for Phase 23.7.4 definition; implementation pending.

**Context:**
Phase 23.7.3 made ambiguous in-flight operation outcomes durable as `UNKNOWN`, preventing silent retry. A fresh audit of the merged `main` state found that filesystem/process evidence is not yet represented by a bounded reconciliation boundary. `FileSystemManager` can observe file metadata/content, but current create/write/delete/move operations do not always have durable precondition evidence sufficient to attribute a post-crash final state. `ProcessManager` keeps live subprocess objects only in memory, so historical process execution cannot be established from a current PID/process-list observation after process recreation.

**Decision:**
Phase 23.7.4 introduces an evidence-only, operation-specific reconciliation boundary. It classifies an UNKNOWN operation as `EFFECT_PRESENT`, `EFFECT_ABSENT` or `EFFECT_UNKNOWN` using observable filesystem evidence, durable precondition evidence where required, and explicitly declared process/command postconditions when available.

The reconciler must never execute the operation, retry it, mutate the workspace, terminate/start processes, or directly change durable OperationOutcome. It returns bounded evidence to the existing recovery path. Mutation remains `ActionProtocol → ActionValidator → ActionExecutor`; `ProjectExecutionLoop` remains the orchestration authority.

**Rationale:**
UNKNOWN is safe only if the system can attempt evidence-based resolution without converting uncertainty into optimistic success. Filesystem state can often be proven with content/identity evidence, while historical process execution may remain unknowable without an explicit postcondition.

**Consequences:**
- known filesystem effects can be distinguished from absent effects when preconditions make attribution sound;
- ambiguous filesystem states remain UNKNOWN;
- post-crash process/command operations remain UNKNOWN unless an explicit observable postcondition proves the effect;
- no rollback, transactional filesystem or arbitrary exactly-once guarantee is introduced;
- reconciliation remains separate from verification and recovery policy.


## ADR-036 — Crash-Safe & Side-Effect-Aware Autonomous Execution Recovery

**Status:** Accepted — Phase 23.7 defined; Batches 23.7.1, 23.7.2 and 23.7.3 implemented and locally validated; Batch 23.7.3 is documentation-closed. Phase 23.7 remains active.

**Context:**
Phase 23.6.11 established durable revised execution and restart-safe replan continuation. A repository audit of `ProjectLifecycleExecutor`, lifecycle checkpoint persistence, `ActionProtocol`, `ActionValidator`, `ActionExecutor` and `ProjectExecutionState` identified a crash window in which an external side effect may occur after a durable checkpoint is saved but before its outcome is durably known. The current `operation_id` provides correlation/request identity but is not a durable idempotency ledger or outcome authority.

**Decision:**
Phase 23.7 introduces a bounded durable operation recovery contract. Crash-sensitive operations receive durable intent and stable identity bound to Task, ProjectPlan revision and execution lineage. Outcomes include `NOT_STARTED`, `IN_PROGRESS`, `SUCCEEDED`, `FAILED` and `UNKNOWN`. Recovery uses durable evidence and explicit side-effect classification; `UNKNOWN` requires reconciliation or fail-closed handling and is never silently retried.

All actual mutation continues through `ActionProtocol → ActionValidator → ActionExecutor`, and `ProjectExecutionLoop` remains the sole project orchestration authority.

**Rationale:**
A restartable position is insufficient when an external effect may already have occurred. The system needs an authoritative operation record that prevents unsafe duplicate execution and makes uncertainty explicit without pretending to provide distributed exactly-once semantics.

**Consequences:**
- operation identity and intent become durable recovery evidence;
- known successful operations can be preserved without duplicate execution;
- unknown outcomes become explicit and require reconciliation or fail-closed stop;
- filesystem/process recovery can be bounded by observable evidence;
- no distributed transaction, generic rollback, new executor or new execution loop is introduced;
- each implementation batch must prove its contract against actual repository behavior.

## ADR-036 Addendum — Batch 23.7.3 Durable Outcome & Crash Recovery Boundary

**Status:** Defined — implementation pending.

**Decision:** The operation outcome becomes a separate durable evidence boundary with `NOT_STARTED`, `IN_PROGRESS`, `SUCCEEDED`, `FAILED` and `UNKNOWN`. `IN_PROGRESS` must be durable before an external side effect begins. After restart, an unresolved `IN_PROGRESS` is ambiguous and must become `UNKNOWN` or be resolved only by authoritative evidence; it must never silently return to `NOT_STARTED` or retry.

**Consequences:** Known successful operations are not re-executed; known failures remain distinct from ambiguous outcomes; verification remains separate from execution outcome; filesystem/process reconciliation remains Batch 23.7.4. No distributed exactly-once guarantee or new recovery/execution authority is introduced.

# MYAGENT — Architecture Decision Records

این فایل مرجع تصمیمات معماری الزام‌آور است. تصمیمات جدید باید با وضعیت واقعی Repository و contractها سازگار باشند.

## ADR-001 — Provider بدون Workspace Mutation
**Status:** Accepted

Provider فقط reasoning/generation/planning انجام می‌دهد و مستقیماً filesystem/workspace را تغییر نمی‌دهد.

**Rationale:** کاهش trust boundary، کنترل امنیت و auditability.

## ADR-002 — Canonical Action Pipeline
**Status:** Accepted

تمام mutationها از مسیر `Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor` عبور می‌کنند.

**Rationale:** raw model output قابل اعتماد نیست و باید canonicalize و validate شود.

## ADR-003 — ActionExecutor Execution Boundary
**Status:** Accepted

ActionExecutor مرز نهایی اجرای Action است و ActionRegistry منبع Actionهای مجاز است.

## ADR-004 — Multi-Provider Selection Before Execution
**Status:** Accepted

Providerها می‌توانند parallel و bounded اجرا شوند، اما Actionهای آن‌ها merge نمی‌شوند؛ فقط winner پس از Decision/Aggregation وارد execution می‌شود.

## ADR-005 — Deterministic Aggregation
**Status:** Accepted

Selection بر اساس `majority_support_then_input_order` است. Tie بر اساس input order حل می‌شود.

## ADR-006 — RequestWorker Lifecycle Ownership
**Status:** Accepted

RequestWorker کنترل concurrency، cancellation و timeout execution را بر عهده دارد و terminal lifecycle باید consistent باقی بماند. تعداد taskهای queued/running نیز باید bounded باشد؛ این سقف با `max_pending_requests` و تنظیم `MYAGENT_MAX_PENDING_REQUESTS` اعمال می‌شود.

**Rationale:** محدود کردن execution concurrency به‌تنهایی از رشد نامحدود backlog و مصرف منابع حافظه جلوگیری نمی‌کند.

## ADR-007 — Fail-Closed at Execution Boundaries
**Status:** Accepted

Malformed/unauthorized actions و نبود Provider موفق نباید به execution ناامن یا مبهم منجر شوند.

## ADR-008 — Documentation as Architecture
**Status:** Accepted

Architecture، contracts، current phase، validation و history از هم تفکیک می‌شوند. Changelog فقط history است و مرجع تصمیم‌گیری نیست.

## ADR-009 — Orchestrator Result Boundary
**Status:** Accepted

`ExecutionEngine` باید خروجی `Orchestrator.execute()` را قبل از مصرف یا انتشار event به‌عنوان یک runtime contract مستقل validate کند. خروجی باید collection معتبر از execution results باشد؛ exception، collection نامعتبر، count mismatch یا malformed result باید fail-closed شود و task را به وضعیت `failed` ببرد.

**Rationale:** `ActionExecutor` قرارداد خروجی Action را enforce می‌کند، اما `Orchestrator` یک integration boundary بالاتر است. بنابراین ExecutionEngine نباید به type hint یا رفتار فعلی Orchestrator اعتماد کند. Validation پیش از per-action event publication مانع از گزارش execution جزئی یا ناسازگار و حفظ lifecycle مبهم می‌شود.

**Consequences:**
- exception از Orchestrator به failure terminal تبدیل می‌شود.
- نتیجه غیر-list، count mismatch و malformed execution result بدون اجرای/انتشار event جزئی رد می‌شوند.
- رفتار معتبر قبلی حفظ می‌شود.

## ADR-010 — Explicit Action Identity Across Orchestrator Boundary
**Status:** Accepted

`Orchestrator.execute()` باید identity مربوط به `ActionRequest` اجراشده را همراه با `ActionResult` برگرداند. خروجی canonical این boundary، `ActionExecutionResult(request, result)` است.

**Context:**
`ActionPlanner` برای execution ordering، Actionها را بر اساس priority مرتب می‌کند. بنابراین ترتیب خروجی Orchestrator الزاماً با ترتیب Actionهای ورودی یکسان نیست. در fail-fast نیز collection می‌تواند کوتاه‌تر از ورودی باشد.

**Decision:**
ExecutionEngine نباید با positional correlation مانند `zip(input_actions, results)` هویت Action را حدس بزند. Orchestrator باید هر نتیجه را با همان `ActionRequest` واقعی pair کند و ExecutionEngine نیز همین identity صریح را مصرف و validate کند.

**Consequences:**
- planner reordering دیگر باعث attribution اشتباه نمی‌شود.
- file-change tracking و action events بر اساس Action واقعاً اجراشده ثبت می‌شوند.
- fail-fast semantics بدون از دست رفتن identity حفظ می‌شود.
- قرارداد داخلی Orchestrator از positional coupling مستقل می‌شود.

## ADR-011 — Immutable Execution Evidence vs Editable History Metadata
**Status:** Accepted

**Context:**
Task History نیازمند قابلیت‌های کاربرمحور مانند rename، annotation، archive و حذف از نمای History است؛ در حالی که RequestState/RequestStore حاوی execution record و lifecycle evidence هستند و نباید توسط UI history management دستکاری یا حذف شوند.

**Decision:**
Execution Record در `RequestStore` و lifecycle state در `RequestStateManager` immutable نسبت به History Management باقی می‌مانند. Metadata قابل‌ویرایش در `HistoryMetadataStore` و storage مستقل نگهداری می‌شود. History API فقط metadata را تغییر می‌دهد؛ عملیات Remove از History یک deletion tombstone روی metadata ثبت می‌کند و execution evidence را حذف نمی‌کند.

**Consequences:**
- rename و annotation هیچ بخشی از execution evidence را تغییر نمی‌دهند.
- archive فقط visibility در History را تغییر می‌دهد.
- remove از History باعث حذف audit/execution record نمی‌شود.
- Task Detail همچنان با `request_id` و execution record اصلی قابل بازیابی است.
- metadata failure یا corruption نباید به‌عنوان execution success تفسیر شود.

## ADR-012 — Bounded Local Process Execution Boundary
**Status:** Accepted

**Context:**
Computer Use در MYAGENT باید بتواند ابزارهای توسعه محلی مانند Flutter/Dart را اجرا کند، اما اجرای process یک trust boundary متفاوت از Actionهای filesystem است. اجرای synchronous یک process از داخل event loop نیز می‌تواند cancellation و timeout مربوط به RequestWorker را مسدود کند.

**Decision:**
Local process execution از طریق `ProcessManager` و `process` Action انجام می‌شود و مستقیماً shell آزاد در اختیار مدل قرار نمی‌گیرد. Executableها در ActionValidator و ProcessAction allowlist می‌شوند، arguments به‌صورت argv و با `shell=False` اجرا می‌شوند، working directory به Workspace محدود است و concurrency، timeout، خروجی، process-group termination و cancellation bounded هستند. `ExecutionEngine` اجرای synchronous `Orchestrator.execute()` را برای این boundary به worker thread منتقل می‌کند و cancellation را هم‌زمان به `ProcessManager` و `ProviderBridge` propagates می‌کند.

Cancellation قبل از ثبت process نیز به‌عنوان request-level cancellation نگهداری می‌شود تا race بین cancel و process registration نتواند process ناخواسته ایجاد کند.

**Consequences:**
- event loop در زمان اجرای processهای محلی آزاد می‌ماند و RequestWorker می‌تواند cancellation/timeout را اعمال کند.
- processهای محلی قابل‌مشاهده، bounded و قابل terminate هستند و orphan شدن process group کنترل می‌شود.
- provider cancellation و local process cancellation یک lifecycle مشترک در ExecutionEngine دارند.
- `flutter` و `dart` در این مرحله ابزارهای مجاز هستند؛ IDE/UI automation همچنان نیازمند لایه‌های بعدی Process/IDE integration است.

## ADR-013 — Dynamic Provider Platform
**Status:** Accepted

**Context:**
MYAGENT نباید به فهرست ثابتی از Providerها وابسته باشد. نصب اولیه می‌تواند بدون Provider باشد و کاربر باید بتواند هر تعداد Provider مجاز را از UI اضافه و مدیریت کند؛ از جمله Providerهای وب جدید مانند Google AI Studio.

**Decision:**
Providerها به‌صورت data-driven definition در یک Provider Registry مدیریت می‌شوند و از Adapterهای runtime جدا هستند. تعریف‌ها باید شناسه مستقل، نوع (`web`, `api`, `local`, `custom`)، نام نمایشی، endpoint/configuration غیرحساس، قابلیت‌ها و وضعیت فعال‌بودن داشته باشند. چند instance از یک سرویس مجاز است. Providerهای وب از login تعاملی کاربر در WebView استفاده می‌کنند؛ secretها در manifest یا log ذخیره نمی‌شوند و باید در secret store بومی سیستم‌عامل نگهداری شوند.

افزودن Provider داده‌ای نباید به معنای اجرای کد دلخواه باشد. Providerهای executable آینده فقط با manifest معتبر، مجوزهای صریح، trust verification و sandbox قابل نصب هستند.

**Consequences:**
- نصب اولیه بدون Provider معتبر است.
- UI و runtime باید از Registry به‌صورت پویا ساخته شوند.
- حذف یا ویرایش Provider نباید execution evidence را تغییر دهد.
- Adapterهای اختصاصی فقط برای قابلیت‌هایی لازم‌اند که با قرارداد عمومی قابل پوشش نیستند.

## ADR-014 — Cross-Platform Computer Use Boundary
**Status:** Accepted

**Context:**
Computer Use باید بتواند محیط عمومی macOS و Windows را کنترل کند؛ از IDEها و terminalها تا برنامه‌های عمومی سیستم‌عامل. راه‌حل وابسته به Android Studio یا یک ابزار خاص قابل قبول نیست.

**Decision:**
Computer Use از یک قرارداد عمومی برای مشاهده و عملیات UI، application/window control و process control استفاده می‌کند. اجرای واقعی از طریق `ComputerUseEngine` و Adapterهای مستقل `macOS` و `Windows` انجام می‌شود. تمام عملیات باید از ComputerUsePolicy، اعتبارسنجی، محدودیت منابع، cancellation و audit عبور کنند. shell دلخواه و automation بدون policy مجاز نیست.

**Consequences:**
- IDEها و برنامه‌های جدید بدون تغییر در Agent Core قابل پشتیبانی می‌شوند، مشروط به قابلیت‌های Adapter و policy.
- ProcessManager یکی از اجزای Computer Use است، نه کل آن.
- Android Studio launch فعلی صرفاً یک vertical slice محسوب می‌شود.
- screen observation و UI automation عمومی باید به‌صورت مرحله‌ای و platform-specific تکمیل شوند.

## ADR-015 — Versioned Dynamic Provider Persistence Boundary
**Status:** Accepted

**Context:**
Provider Registry باید از یک registry صرفاً in-memory به تنظیمات کاربرمحور و durable تبدیل شود، بدون اینکه credential یا execution evidence وارد این storage شود. نصب تازه نیز باید بتواند بدون Provider شروع شود.

**Decision:**
تعریف‌های غیرحساس Provider در یک `ProviderStore` نسخه‌دار JSON نگهداری می‌شوند و `ProviderRegistry` در صورت داشتن store، تغییرات add/update/remove/reorder را durable می‌کند. نبودن فایل store معادل state خالی است. نوشتن فایل atomic است و schema version به‌صورت صریح ذخیره می‌شود؛ schema ناشناخته fail-closed است. API مدیریتی جداگانه عملیات list/create/update/enable/disable/reorder/delete را ارائه می‌کند.

Credential و secret به این boundary تعلق ندارند و در این مرحله در store پذیرفته نمی‌شوند. حذف Provider فقط definition را حذف می‌کند و به execution records دست نمی‌زند.

**Consequences:**
- Provider configuration پس از restart قابل بازیابی است.
- چند Provider و چند instance از یک سرویس با ID مستقل باقی می‌مانند.
- schema migration می‌تواند در نسخه بعدی به‌صورت explicit اضافه شود؛ نسخه فعلی فقط version `1` را می‌پذیرد.
- runtime adapters و OS-native secret storage همچنان boundaryهای جداگانه هستند.

## ADR-016 — Explicit Web Provider Authentication State
**Status:** Accepted

**Context:**
Dynamic Web Provider runtime تا این مرحله lifecycle اتصال (`idle/loading/ready/error/disconnected`) را نشان می‌داد، اما `ready` لزوماً به معنای احراز هویت کاربر داخل WebView نبود. MYAGENT نباید credential، password، cookie یا token کاربر را استخراج یا در metadata/log ذخیره کند.

**Decision:**
برای Web Providerها lifecycle Desktop به‌صورت `idle → loading → authRequired → ready` توسعه می‌یابد. پس از ثبت موفق runtime، وضعیت به `authRequired` می‌رود و کاربر login را مستقیماً داخل WebView انجام می‌دهد. فقط پس از تأیید صریح کاربر (`I am signed in`) وضعیت به `ready` می‌رود و ارسال request از UI تا رسیدن به `ready` مسدود است. `markAuthenticated` بدون runtime registration اجازه transition به `ready` نمی‌دهد.

این قرارداد عمداً credential inspection یا provider-specific login automation ندارد. Session/cookie persistence به رفتار و قابلیت WebView/OS واگذار می‌شود و MYAGENT credential values را لمس نمی‌کند.

**Consequences:**
- UI تفاوت بین «WebView باز است» و «کاربر login را تأیید کرده» را صریح نشان می‌دهد.
- Providerهای غیر Web و runtime adapterهای آینده تحت این transition قرار نمی‌گیرند مگر قرارداد مخصوص خودشان آن را تعریف کند.
- login automation، تشخیص خودکار authentication از محتوای صفحه و credential extraction عمداً خارج از این slice باقی می‌مانند.
- اجرای prompt از UI پیش از `ready` ممکن نیست.

## ADR-017 — Evidence-Based Dynamic Provider Capability Intelligence
**Status:** Accepted

Provider specialization is not hard-coded to a vendor or provider ID. Each Provider receives a dynamic CapabilityProfile built from provider metadata, standardized probes, real task outcomes, verification results and historical evidence. The profile stores capabilities, specialization signals, modality/context characteristics, reliability/latency observations, confidence and evidence provenance. Specialization is non-exclusive and can change as evidence changes.

## ADR-018 — Provider Health, Quota and Rate-Limit Lifecycle
**Status:** Accepted

Provider health must distinguish quota/rate-limit from authentication, network, internal and invalid-request failures. Minimum operational states are ACTIVE, DEGRADED, RATE_LIMITED, COOLDOWN, AUTH_REQUIRED, UNAVAILABLE, and DISABLED. RATE_LIMITED/COOLDOWN providers leave normal routing; compatible providers may be selected with bounded failover. Re-entry after cooldown requires a probe. Secrets never enter health or quota evidence.

## ADR-019 — Task-Level Dynamic Provider Routing
**Status:** Accepted

Provider selection occurs per Task using capability match, complexity, context, modality, health/availability, quota state, historical success and latency/resource policy. Routing is deterministic, bounded and observable. A running Task cannot silently switch providers without an explicit lifecycle transition and evidence.

## ADR-020 — Mission/Task Graph as Primary Orchestration Units
**Status:** Accepted

Mission is the high-level orchestration unit and Task is the small, verifiable execution unit. TaskGraph represents dependencies and bounded parallelism. Mission orchestration sits above the existing deterministic ExecutionEngine boundary; ExecutionEngine must not become a Mission God Object.

## ADR-021 — Bounded Autonomous Verification and Recovery
**Status:** Accepted

Every Task has acceptance/verification criteria. VerificationEngine determines terminal success. RecoveryManager may diagnose, retry, replace a provider or replan the TaskGraph only within explicit retry/recovery/Mission budgets. Unbounded autonomous loops are prohibited.


## ADR-012 — Replaceable Intelligence Boundary and Fail-Closed Materialization
**Status:** Accepted

**Context:**
Phase 19 requires an upstream reasoning boundary between bounded user intent and the existing Mission / Project / ProjectPlan / TaskGraph pipeline.

**Decision:**
`IntentIntake` and `Intelligence` are replaceable contracts. Intelligence receives an immutable `IntelligenceRequest` and returns only a validated `IntelligenceDecision`. A `PROPOSE` decision carries an immutable `IntelligenceProposal`; `CLARIFY` and `REJECT` carry no proposal and require a bounded reason. Only `PROPOSE` may enter materialization, which delegates to the existing deterministic `SemanticPlannerMaterializer`.

**Rationale:**
This keeps reasoning replaceable while preserving deterministic downstream planning/materialization and fail-closed trust boundaries.

**Consequences:**
- No concrete provider/model/local LLM is selected by the Intelligence contract.
- Intelligence has no Workspace mutation, credential, provider-routing, scheduler/runtime, execution, or persistence authority.
- Existing Mission / Project / ProjectPlan / TaskGraph contracts remain canonical.
- Malformed identity, scope, decision, or materialization inputs are rejected before downstream use.


## ADR-013 — Replaceable Intent Understanding Boundary

**Status:** Accepted

**Context:**
Phase 19 requires a bounded upstream path from canonical Mission Intake toward the Intelligence boundary without coupling intent understanding to a vendor, model, NLP dependency, provider-routing mechanism, or execution authority.

**Decision:**
Introduce `IntentUnderstanding` as a replaceable, provider-independent contract between Mission Intake and Intelligence. `IntentUnderstandingBoundary` is the fail-closed admission boundary: it validates the canonical input/output types and preserves request identity.

**Rationale:**
A dedicated boundary keeps deterministic intent normalization and classification replaceable while preserving the existing Mission / Project / ProjectPlan / TaskGraph contracts. The initial implementation is deliberately conservative: explicit mission/project/task markers are recognized, unmarked natural language remains `AMBIGUOUS`, and mission/project classification requires explicit acceptance criteria.

**Consequences:**
- Intent understanding can later be replaced or augmented without changing the admission boundary.
- The deterministic baseline has no external provider/model dependency.
- Intent understanding has no Workspace, credential, routing, scheduler/runtime, execution, or persistence authority.
- Mission / Project / ProjectPlan / TaskGraph materialization remains a later bounded Phase 19 batch.
- Malformed implementation output and request-identity substitution fail closed.

**Implementation:**
Phase 19 Batch 2; PR #192 merged as `34cbc070317ce72c8b4ccc84759e48d77950eb35`.


## ADR-014 — Explicit Mission / Project / ProjectPlan / TaskGraph Materialization Boundary
**Status:** Accepted

**Context:**
Phase 19 requires a bounded seam between a validated `IntelligenceProposal` and the canonical Mission / Project / ProjectPlan / TaskGraph materialization path. The existing `SemanticPlannerMaterializer` already owns deterministic plan construction and TaskGraph validation, so a second planner or graph builder would duplicate authority.

**Decision:**
Introduce `MissionProjectPlanMaterializationBoundary` as an explicit fail-closed downstream boundary. It accepts only `IntelligenceProposal`, delegates materialization to the existing ` SemanticPlannerMaterializer `, and verifies that the resulting `ProjectPlan` preserves the exact Mission and Project identities carried by the proposal. The canonical `TaskGraph` remains authoritative for dependency validation.

**Rationale:**
The explicit seam makes the Phase 19 Intent/Intelligence path composable without moving planning, graph construction, provider selection, scheduling, execution, persistence, or Workspace authority into Intelligence. It also prevents duplicate planner logic while making identity preservation testable.

**Consequences:**
- Existing ` SemanticPlannerMaterializer ` remains the sole deterministic materialization authority.
- Mission and Project identity substitution fails closed.
- Invalid task dependencies and graph cycles continue to be rejected by canonical TaskGraph validation.
- The composition root exposes the boundary without selecting a concrete Intelligence provider/model.
- Provider/runtime, scheduling, autonomous execution, verification/recovery, local Intelligence runtime and persistence remain later Phase 19 boundaries.

**Implementation:**
Phase 19 Batch 3; PR #193 merged as `59fec06cbebdfed559d898588cbc0f0cf946edf3`.


## ADR-022 — Replaceable Intelligence Runtime Provider Boundary
**Status:** Accepted

**Context:**
Phase 19 requires a replaceable runtime seam for Intelligence implementations without coupling the Intelligence contract to a provider/vendor or granting runtime implementations authority over routing, credentials, Workspace, scheduling, execution or persistence.

**Decision:**
Introduce `IntelligenceRuntime` as a runtime-checkable contract receiving the canonical `IntelligenceRequest` and returning an `IntelligenceDecision`. `IntelligenceRuntimeBoundary` validates the request, runtime implementation, returned decision, immutable reconstruction and proposal request identity before acceptance. `RuntimeIntelligenceAdapter` exposes an assigned runtime through the canonical `Intelligence` contract.

The composition root exposes the runtime boundary slot only and does not select or install a concrete provider/runtime.

**Rationale:**
This keeps provider/runtime replacement explicit while preserving the canonical Intelligence decision boundary and fail-closed trust model.

**Consequences:**
- Runtime outputs are untrusted and validated before use.
- Request identity cannot be substituted across the runtime boundary.
- Provider/model selection and provider routing remain outside the Intelligence runtime contract.
- Credentials, Workspace mutation, scheduler/runtime orchestration, execution and persistence remain outside this boundary.
- A future local, external, Web or hybrid runtime can be attached without changing the canonical Intelligence contract.

**Implementation:**
Phase 19 Batch 4; PR #194 merged as `0012c85731e276a310c7f617dc2b335bb21ca6ef`.


## ADR-023 — Bounded TaskGraph Scheduling Boundary
**Status:** Accepted

**Context:**
Phase 19 requires an explicit orchestration seam between the canonical TaskGraph and concrete task execution. Scheduling must respect dependency readiness and bounded parallelism without moving execution, provider selection or Workspace authority into the scheduler.

**Decision:**
Introduce `TaskScheduler` and `TaskDispatcher` as replaceable contracts. `DeterministicTaskScheduler` uses the canonical `TaskGraph.ready_task_ids(completed)` dependency model, selects deterministic waves up to `TaskGraph.max_parallelism`, validates exact task identity in dispatcher outcomes, and stops on terminal failed/blocked/cancelled outcomes. Concrete execution remains owned by the injected dispatcher.

**Rationale:**
A dedicated scheduler boundary makes bounded orchestration explicit while preserving TaskGraph as the sole dependency authority and keeping execution replaceable. Parallel waves are independent scheduling units; a failure in one task does not retroactively invalidate a successfully completed independent task from the same wave, but it prevents downstream dependent dispatch.

**Consequences:**
- TaskGraph remains authoritative for dependency readiness and parallelism limits.
- Scheduler cancellation propagates through the async dispatcher boundary.
- Scheduler has no provider/model selection, credential, Workspace, Action execution, persistence or Intelligence reasoning authority.
- No autonomous retry/replan loop is introduced by this boundary.
- Malformed dispatcher outputs and task-identity substitutions fail closed.

**Implementation:**
Phase 19 Batch 5; PR #195 merged as `7f542c316eeb019d27fe91c2bfd8c918176f069f`.


## ADR-024 — Provider / Intelligence Assignment and Non-Executable Structured Result Boundary
**Status:** Accepted

**Context:**
Phase 19 needs an explicit seam between task-level provider selection and the replaceable Intelligence runtime. Provider selection is already owned by `TaskRouter`; the next boundary must bind the selected provider without silently re-routing and must represent provider/runtime output without granting execution authority.

**Decision:**
Introduce `IntelligenceAssignment` as an immutable binding of task/request identity to an existing `RoutingDecision`. `IntelligenceAssignmentBoundary` accepts only a routable decision with a selected provider and preserves that selection without re-routing.

Introduce `StructuredIntelligenceResult` as a bounded, typed, non-executable result envelope. `StructuredIntelligenceResultBoundary` validates provider/request identity, success/failure shape, bounded text and structured action mappings before canonicalization. Structured actions remain data and cannot directly execute.

**Rationale:**
This keeps provider selection, Intelligence runtime adaptation, semantic interpretation and Action execution as distinct trust boundaries. It also makes provider/result identity substitutions fail closed before downstream semantic/action processing.

**Consequences:**
- `TaskRouter` remains the sole provider-selection authority.
- Assignment cannot substitute or choose a provider.
- Structured results cannot mutate Workspace or execute Actions.
- The canonical downstream path remains Semantic → ActionProtocol → ActionValidator → ActionExecutor.
- Credentials, scheduling, persistence, retry/failover and autonomous recovery/replan remain outside this boundary.
- Batch 7 may consume structured result data through the existing Semantic/Action contracts without duplicating execution authority.

**Implementation:**
Phase 19 Batch 6; PR #196 merged as `f74b97476f9527836feec9fd4eeeaa03694726e9`.


## ADR-025 — Semantic-to-Action Autonomous Execution Boundary
**Status:** Accepted

**Context:**
Phase 19 Batch 7 must connect the non-executable `StructuredIntelligenceResult` produced by the Intelligence/provider boundary to the existing Action execution architecture without allowing Intelligence output to bypass semantic interpretation, canonicalization, validation or the established execution authority.

**Decision:**
Introduce `StructuredIntelligenceActionExecutionBoundary` in the Semantic layer. Structured Intelligence actions are converted to `SemanticOperation`, mapped through the existing `ActionMapper`, canonicalized with `ActionProtocol.normalize_many_strict()`, and all canonical actions are validated before any action is executed. Only then are actions delegated to `ActionExecutor`.

**Rationale:**
This preserves the canonical execution trust boundary and prevents a later validation failure from causing partial execution of an earlier action. Structured Intelligence output remains data-only and cannot directly mutate the Workspace.

**Consequences:**
- `ActionExecutor` remains the sole execution authority.
- `ActionProtocol` remains the canonical executable-action boundary.
- Provider routing, credentials, scheduler, persistence, verification, diagnosis/recovery and Workspace authority are not added to the Intelligence result boundary.
- Batch execution fails closed before the first execution when any action fails validation.


## ADR-026 — Bounded Verification / Diagnosis / Recovery / Replan Decision Loop
**Status:** Accepted

**Context:**
Phase 19 requires a single deterministic boundary that can evaluate task execution against acceptance criteria, diagnose failures, apply bounded recovery policy, and emit retry/replan decisions without creating an autonomous unbounded execution loop.

**Decision:**
Introduce `VerificationDiagnosisRecoveryLoop` as a composition boundary over the existing `VerificationEngine`, `DiagnosisEngine`, `RecoveryManager`, and `RecoveryIntegrationBoundary`. Completed executions are verified before diagnosis; failed/blocked/cancelled execution outcomes bypass verification and enter diagnosis directly. Recovery budgets and policy remain authoritative. Retry and replan are emitted through the existing integration boundary and are not executed by this loop.

**Rationale:**
This composes existing Phase 15 recovery primitives without duplicating their authorities. It makes the autonomous recovery decision path explicit while preserving fail-closed terminal behavior and bounded attempts.

**Consequences:**
- Verification remains authoritative for completed task acceptance.
- Diagnosis remains deterministic and provider-neutral.
- Recovery remains bounded by explicit policy and budget.
- Retry/replan integration remains downstream execution/planning authority.
- No provider selection, credentials, Workspace, scheduler, persistence, or Action execution authority is added.
- The loop cannot itself create an unbounded retry/replan cycle.

**Implementation:**
Phase 19 Batch 8; PR #198 merged as `c450aaeb969deca5a7727444eed52c6f8b23b546`.


## ADR-027 — Deterministic Local Intelligence Runtime
**Status:** Accepted

**Context:**
Phase 19 requires a concrete local implementation behind the replaceable `IntelligenceRuntime` seam while preserving the strict authority boundaries established in Batches 1–8. The first local implementation must be useful for deterministic integration validation without prematurely selecting an LLM stack, external provider, or autonomous execution mechanism.

**Decision:**
Introduce `DeterministicLocalIntelligenceRuntime` as the first concrete runtime. It delegates bounded intent interpretation to `DeterministicIntentUnderstanding`, produces a bounded `IntelligenceProposal` only for explicit mission intent with acceptance criteria, and returns `CLARIFY` for unsupported ambiguity or narrower project/task scope.

The runtime is exposed through the existing `RuntimeIntelligenceAdapter` and does not replace the canonical Intelligence, materialization, scheduler, provider, action, verification, recovery, or persistence authorities.

**Rationale:**
A deterministic local runtime establishes a real executable seam for Phase 19 integration and acceptance tests without coupling the architecture to a specific model, vendor, network service, or local LLM distribution.

**Consequences:**
- Runtime behavior is deterministic for the same request identity and input.
- Proposal identities are derived deterministically from `request_id`.
- At most one task is proposed with `max_parallelism=1` and `max_tasks=1`.
- Unsupported ambiguity fails closed through `CLARIFY`.
- No Workspace, provider credentials/routing, scheduler, execution, persistence, verification, recovery, or replan authority is added.
- A future model-backed runtime can replace this implementation behind the same contract.

**Implementation:**
Phase 19 Batch 9; PR #199 merged as `d11fd0f51bf28ba9323bc85f5a19acdbec0a54ad`.


## ADR-028 — Autonomous Product E2E Acceptance Composition
**Status:** Accepted

**Context:**
Phase 19 requires evidence that the Intelligence, materialization, execution, verification and completion boundaries compose into one bounded representative autonomous product path without creating a second execution authority.

**Decision:**
Introduce AutonomousProductE2EAcceptanceBoundary as a composition-only acceptance boundary. It consumes MissionIntakeRequest, obtains a proposal from the deterministic local Intelligence runtime, materializes through MissionProjectPlanMaterializationBoundary, delegates mission execution to the existing SoftwareFactoryMissionE2ECompositionBoundary, and requires terminal mission finalization before returning acceptance evidence.

The deterministic local runtime emits the generated Mission with MissionStatus.ACTIVE, matching the existing completion-finalization precondition. Finalization remains responsible for producing terminal COMPLETED mission evidence.

**Rationale:**
The final Phase 19 acceptance seam demonstrates the complete architecture without duplicating provider routing, scheduling, action execution, Workspace mutation, verification, recovery, replan execution or persistence authority.

**Consequences:**
- Phase 19 has a concrete local representative end-to-end acceptance path.
- Existing downstream boundaries remain the sole authorities for routing, execution, lifecycle, verification and completion.
- Acceptance fails closed when Intelligence does not propose or when terminal finalization is absent.
- The deterministic local runtime remains replaceable behind the existing Intelligence runtime contract.

**Implementation:**
Phase 19 Batch 10; PR #200 merged as 4cfa94c0a2be7051a32cfc7aeaa813e3bb95b3df.


## ADR-024 — Canonical Multilingual Natural-Language Intent Resolution

**Status:** Accepted

**Context:**
Manual Product Acceptance exposed that the Semantic Layer depended on sentence-shape-specific keyword/regex checks. Equivalent user requests could therefore enter different execution paths, and an explicitly routed coding request could skip the safe local semantic path. This is incompatible with a product boundary in which natural-language requests should resolve to the same canonical intent before execution.

**Decision:**
Introduce a bounded `NaturalLanguageIntentResolver` as the canonical language-to-intent boundary for supported actionable semantic intents. Language-specific vocabulary is isolated in this boundary; downstream planning, semantic conversion, ActionProtocol, validation and execution remain language-independent.

For safe local intents, `ExecutionEngine` must not disable canonical local semantic execution merely because an explicit Provider name is present. Provider output remains untrusted and all mutation continues through the existing Action/Orchestrator boundary.

The resolver is replaceable and non-executing. Missing semantic slots or unsupported/ambiguous requests fail closed rather than being guessed into an executable action.

**Rationale:**
Separating language understanding from execution prevents phrase-by-phrase routing growth, establishes semantic equivalence across languages, and preserves the existing security boundary.

**Consequences:**
- English, Persian and German can map equivalent requests to one canonical intent contract.
- Language-specific parsing is localized to the semantic boundary instead of duplicated across Action/Execution code.
- Existing ActionProtocol/ActionValidator/ActionExecutor remain the only mutation path.
- High-level project intent is distinguishable from literal file operations and is not silently downgraded to a file action.
- Future provider-backed or model-backed understanding can replace/augment the resolver without changing execution authorities, subject to the same canonical contract and validation.


## ADR-029 — Existing Provider-backed Natural-Language Understanding

**Status:** Accepted

**Context:**
The NaturalLanguageIntentResolver must support arbitrary human language, wording, sentence structure and multi-intent requests. A deterministic keyword/regex resolver cannot provide that semantic coverage. MYAGENT already has a user-managed Provider system with install/remove/configure and runtime routing.

**Decision:**
Use the existing configured Provider system as the Natural Language Understanding runtime. No default NLU provider and no local LLM/Ollama runtime are introduced.

A bounded provider-backed semantic adapter asks a selected connected Provider to translate the user request into MYAGENT's canonical intent graph containing language, confidence, goal, entities, requirements, constraints, operations and dependencies. The graph is untrusted semantic data and is validated before downstream conversion.

If no connected user-managed Provider exists, the request fails closed with an explicit configuration-required result instructing the user to add and activate a Provider.

Provider selection does not grant execution authority. Workspace mutation, ActionProtocol, ActionValidator, ActionExecutor, TaskGraph and ProjectExecutionLoop remain downstream authorities.

**Rationale:**
The existing Provider management architecture already represents the product's supported external intelligence boundary. Reusing it avoids a second provider system, avoids embedding a multi-gigabyte local model, preserves user control over providers, and keeps NLU replaceable without changing execution authority.

**Consequences:**
- Any human language can be submitted to the configured Provider without language-specific regex growth in MYAGENT.
- Multiple goals, requirements, constraints and dependencies can be represented in one canonical semantic graph.
- No provider is silently installed or selected as a permanent default.
- No provider output is executed directly.
- Invalid provider semantic output fails closed.
- Without a configured Provider, natural-language execution reports a clear Provider-required state.
- The existing Provider registry/manager remains the source of provider availability and lifecycle.

## ADR-030 — Atomic Project Preparation Transaction

**Status:** Accepted

**Context:**
Project preparation currently crosses three authorities: project workspace creation, durable project bootstrap metadata and lifecycle readiness. Without an explicit transaction boundary, a failure after one mutation can leave partial project state that is not equivalent to either the pre-preparation or post-preparation state.

**Decision:**
Introduce ProjectPreparationTransaction as the orchestration boundary for canonical project preparation. It snapshots project metadata, delegates workspace and metadata mutations to their existing authorities, commits lifecycle readiness only after all preparation mutations succeed, and rolls back newly created workspace plus metadata on failure. Existing workspace identity is validated and is never deleted during rollback. Rollback failure is fail-closed through ProjectPreparationTransactionError.

The transaction does not acquire planning, provider, Action, verification, recovery or replan authority.

**Rationale:**
Project preparation is a lifecycle boundary and must have all-or-nothing semantics before downstream autonomous execution can consume a READY project. Keeping mutation authorities unchanged preserves the existing security and ownership model while making partial preparation observable and recoverable.

**Consequences:**
- ProjectBootstrapIntegrator.initialize_project() no longer exposes a partially committed preparation sequence.
- A failed preparation cannot leave a workspace created solely by the failed transaction.
- Pre-existing project state is restored rather than destructively recreated.
- Downstream execution receives a project only after preparation reaches READY.
- The explicit-workspace compatibility method remains outside this batch.


## ADR-031 — Resumable Project Lifecycle Operation Execution

**Status:** Accepted

**Context:**
Phase 23.1 made project preparation atomic, but bounded lifecycle operations still executed without coupling their real process execution to the existing checkpoint persistence boundary. A cancellation or process interruption could therefore produce a lifecycle pause without a durable operation checkpoint that can safely identify the exact operation to resume.

**Decision:**
Extend `ProjectLifecycleExecutor` so every bounded build/test/lint/format operation persists a checkpoint before execution through the existing `ProjectLifecycleCheckpointStore`. The executor remains the sole lifecycle execution authority and continues to delegate process execution through `ActionExecutor` → `ProcessAction` → `ProcessManager`.

When the canonical process result reports cancellation, or when execution raises unexpectedly, the executor persists a `PAUSED` checkpoint containing only lifecycle identity, operation metadata, bounded step information and a non-secret resume token. Successful and terminal failed operations delete their checkpoint.

Resume is exposed through the existing executor/composer boundary. It requires `PAUSED` state plus an identity-matching checkpoint whose operation ID and bounded resume token match the requested operation. The checkpoint is restored into canonical `ProjectLifecycleState`; no second execution authority is introduced.

**Rationale:**
This connects the already-existing lifecycle checkpoint contract to the real bounded execution path without duplicating process management, scheduling, provider routing or recovery authority. Fail-closed identity/token validation prevents a checkpoint from one operation or project from being replayed against another.

**Consequences:**
- A cancellation or interruption leaves durable resumable lifecycle evidence.
- Successful and terminal failed operations do not leave stale resumable checkpoints.
- Resume cannot substitute project/workspace identity or operation identity.
- Checkpoints contain no credentials, raw process output or filesystem content.
- Process execution remains owned by the existing Action/Process pipeline.
- Provider selection, scheduling, verification, recovery and replan remain outside this boundary.
- This batch does not claim full restart acceptance across the higher-level ProjectExecutionState; that remains subject to a later evidence-driven batch.

**Implementation:**
Phase 23.2 — Resumable Project Lifecycle Operation Execution.

## ADR-032 — Durable Project Execution Restart & Resume Composition

**Status:** Accepted

**Context:**
Phase 23.2 made bounded lifecycle operations checkpoint-aware, but the durable `ProjectExecutionState` and lifecycle checkpoint remain independent persistence records. A process restart can therefore recover neither a single validated project execution context nor a guaranteed association between task progress and the paused lifecycle operation.

**Decision:**
Introduce a composition-only durable restart/resume boundary that loads the existing `ProjectExecutionStateStore` and `ProjectLifecycleCheckpointStore`, validates their project/workspace identity and resumable-operation consistency, and exposes an immutable validated recovery context. The composition boundary does not execute operations and does not mutate persistence merely by loading or validating state.

Actual resume remains owned by the existing `ProjectLifecycleExecutor.resume()`, which continues to execute through `ActionExecutor` → `ProcessAction` → `ProcessManager`. `ProjectExecutionState` remains the authoritative task-progress record and `ProjectLifecycleCheckpoint` remains the authoritative lifecycle-operation progress record; the new boundary composes them rather than duplicating either authority.

Recovery fails closed when either record is missing, corrupt, malformed, identity-mismatched, or inconsistent with the requested operation. No task progress or operation identity may be reconstructed by inference.

**Rationale:**
Restart recovery needs a deterministic association between durable task progress and the exact lifecycle operation that may be resumed. Keeping the two persistence authorities independent preserves their existing ownership while a narrow composition boundary provides one validated restart seam without creating a second executor, scheduler, retry engine, provider router, or recovery authority.

**Consequences:**
- Process restart can recover a validated pair of project execution state and lifecycle checkpoint before any operation is resumed.
- Project/workspace identity is checked across both durable records.
- Task progress is loaded from persisted `ProjectExecutionState` and is never guessed or reconstructed from the lifecycle checkpoint.
- Lifecycle operation identity is loaded from the persisted checkpoint and is never inferred from task progress.
- Actual execution remains exclusively owned by `ProjectLifecycleExecutor`.
- Loading/recovery is fail-closed and side-effect free with respect to execution and persistence mutation.
- Planner replan, autonomous retry, provider failover, concurrent resume and project-level orchestration remain outside this boundary.

**Implementation:**
Phase 23.3 — Durable Project Execution Restart & Resume Composition.



## ADR-033 — Durable Project Execution-State Resume Integration

**Status:** Proposed

**Context:**
Phase 23.3 established a durable restart/resume composition between
`ProjectExecutionStateStore` and `ProjectLifecycleCheckpointStore`, but the
validated recovery context is not yet connected to durable
`ProjectExecutionState` transitions around the actual resumed lifecycle
operation.

This leaves a consistency gap: a resumed operation can execute through the
canonical `ProjectLifecycleExecutor`, while the project-level execution record
does not necessarily persist the corresponding RUNNING, PAUSED, FAILED, or
terminally admitted state.

The gap is especially important because `ProjectExecutionState` deliberately
does not keep an active task while PAUSED. Therefore resume must not guess a
task from checkpoint step information or arbitrary task ordering.

**Decision:**
Introduce a narrow execution-state resume integration boundary that:

- reuses the Phase 23.3 validated durable recovery context;
- requires an explicit, canonically validated task binding for the resumed
  operation;
- persists `ProjectExecutionState = RUNNING` with that task as
  `active_task_id` before process execution begins;
- delegates actual execution only to the existing
  `ProjectLifecycleExecutor.resume()`;
- persists PAUSED state on cancellation/interruption without falsely completing
  the task;
- persists a non-stale terminal project execution state after lifecycle
  termination;
- uses the existing `ProjectExecutionStatus.READY` as the durable non-terminal
  idle state after a successful bounded operation when verification has not yet
  admitted task/project completion;
- admits project `COMPLETED` only through the existing
  `ProjectExecutionState` and verification invariants;
- uses the existing atomic `ProjectExecutionStateStore.save()` boundary and
  does not claim a cross-store transaction;
- preserves the existing lifecycle checkpoint ownership and cleanup semantics.

Task identity is never reconstructed from checkpoint ordering, step index,
operation ID, or arbitrary READY/PENDING task selection. If the canonical task
binding cannot be validated, resume fails closed before process execution.

No second executor, scheduler, retry/recovery engine, provider router, planner,
or verification authority is introduced.

**Rationale:**
Durable restart/resume is incomplete if the process can be resumed but the
project execution record can remain stale or claim an active execution that no
longer exists. Integrating the existing execution-state persistence boundary
around the already-authoritative lifecycle executor closes this consistency gap
without moving execution authority into persistence or duplicating the lifecycle
checkpoint.

Requiring an explicit task binding is necessary because the current PAUSED
execution-state invariant intentionally clears `active_task_id`. Inferring a
task would make restart behavior nondeterministic and could resume an operation
against the wrong task.

**Consequences:**
- Restart/resume can preserve task progress while making the resumed execution
  durably observable.
- Process execution cannot start until the corresponding RUNNING state is
  durably persisted.
- Cancellation leaves a durable PAUSED project state and a resumable lifecycle
  checkpoint.
- Terminal lifecycle failure cannot leave a stale RUNNING project state.
- A successful bounded process operation is not treated as project completion
  without the existing verification/completion invariants.
- `ProjectExecutionStatus.READY` records successful bounded execution without
  falsely claiming task or project verification/completion.
- The two persistence stores remain independent authorities; no cross-file
  atomic transaction is claimed.
- Step-level process checkpointing and artifact reconciliation remain future
  concerns.
- Existing Action/Process/Workspace/verification authorities remain unchanged.

**Implementation:**
Phase 23.4 — Durable Execution-State Resume Integration.

## ADR-034 — Resumable Project Execution Loop Composition

**Status:** Proposed

**Context:**
Phase 23.1–23.4 established durable preparation, lifecycle checkpointing, restart/resume composition and execution-state transitions. The remaining repository gap is at the project orchestration level: ProjectExecutionLoop currently requires a fresh INITIALIZED state, while durable restart/resume can restore a paused bounded lifecycle operation.

This leaves durable lifecycle recovery and the canonical task scheduler/verification/terminal-admission path as separate compositions.

**Decision:**
Add a composition-only resumable entry path around the existing ProjectExecutionLoop.

The composition must accept fresh INITIALIZED execution unchanged; accept only validated PAUSED execution through the Phase 23.3/23.4 recovery path; preserve explicit task and lifecycle operation identity through a narrow non-authoritative resume bridge; require the selected task to be the next canonical runnable task; persist RUNNING before resumed process execution; delegate bounded execution only to ProjectLifecycleExecutor; adapt its result into the existing ProjectTaskExecutor boundary only so the canonical loop can perform its existing verification/recovery handling; preserve the existing scheduler, routing, recovery/replan and persistence authorities; and fail closed on durable identity/checkpoint/model mismatches.

No second scheduler, executor, verifier, recovery engine, planner or persistence authority is introduced.

**Rationale:**
The canonical ProjectExecutionLoop already contains the task-level verification, bounded recovery and terminal completion semantics. The missing capability is composition with durable restart/resume, not another execution model.

**Consequences:**
- restarted project execution can continue without reinitializing durable state;
- lifecycle resume remains bounded and identity-safe;
- task verification remains authoritative after resumed execution;
- existing recovery/replan behavior remains the same authority;
- COMPLETED + VERIFIED remains governed by existing domain invariants;
- byte-level process continuation and artifact reconciliation remain out of scope;
- max_parallelism=1 remains in force.
- the resume bridge does not infer lifecycle operations from task metadata, checkpoint ordering or task titles;
- already COMPLETED + VERIFIED durable tasks are not re-executed during resumed scheduling;
- lifecycle cancellation remains durably PAUSED and resumable rather than being silently converted into a retry;


**Implementation:**
Phase 23.5 — Resumable Project Execution Loop Composition.

## ADR-035 — Durable Replan & Revisable Project Execution

### Decision
Phase 23.6 introduces a bounded Project Execution Revision / Replan Composition Boundary between the existing recovery/replan intent and the canonical ProjectExecutionLoop. The boundary admits immutable plan revisions, validates the new TaskGraph, reconciles old/new task state deterministically, persists revision lineage and replan-budget consumption, and then returns control to the existing ProjectExecutionLoop. It does not become a planner, scheduler, executor, verifier or recovery engine.

### Context
The repository already has TaskReplanRequest, RecoveryStrategy.REPLAN, ReplanPolicy and durable ProjectExecutionState.replan_attempts, but replan remains an emitted intent. ProjectExecutionLoop does not execute a replan, while ProjectPlan and TaskGraph are immutable and durable execution state has no revision lineage.

Phase 23.1–23.5 established durable preparation, operation checkpoints, restart/resume, durable execution-state integration and canonical paused-loop resume. The remaining architectural gap is revisability: admitting a new plan revision without corrupting valid evidence or introducing a parallel execution authority.

### Rationale
- Preserve the existing planner as the plan-generation authority.
- Keep revision admission separate from plan generation and execution.
- Preserve valid completed evidence and explicitly invalidate only affected evidence.
- Make plan revision identity durable so restart/resume cannot execute against a stale plan.
- Re-enter the existing canonical execution, verification and recovery boundaries after revision admission.
- Fail closed on ambiguous task reconciliation or persistence failure.

### Consequences
- Replan becomes durable and resumable rather than a terminal intent.
- Old/new plan lineage becomes explicit.
- Task reconciliation becomes a first-class deterministic contract.
- Execution state needs revision lineage beyond the current fixed plan_id.
- Additional negative-path and restart/resume coverage is required.

### Status
**Accepted for Phase 23.6. Batches 23.6.1–23.6.11 are implemented and documentation-closed. Phase 23.6.11 established production multi-generation revised execution and restart-safe replan continuation without introducing a new planner, scheduler, executor, verifier, recovery engine or execution loop. Phase 23.6 remains active for future bounded slices.**
## ADR-036 — Project Revision Control Plane

**Status:** Accepted for Phase 24

**Context:** The original Phase 23 contract defines a full revisable lifecycle, but the repository implementation reached durable task-level replan/revised execution without a complete project-level Change Request, target resolution, dependency graph, impact/preview, conflict, transaction, version history and arbitrary-editing control plane.

**Decision:** Introduce a bounded Project Revision Control Plane as Phase 24. It owns change admission, exact target resolution, project dependency/impact analysis, revision planning/preview, conflict control, transactional revision activation and revision history. It does not own plan generation, task execution, provider routing, Action execution or verification.

The ProjectDependencyGraph is independent from TaskGraph. Existing task-level reconciliation/replan and ProjectExecutionLoop remain authoritative and are integrated rather than replaced.

**Rationale:** Project-level change semantics cannot be safely represented as task-level replan alone. Arbitrary user changes require stable targets, dependency-aware impact propagation, version lineage, ownership protection, conflict handling and atomic activation before execution can safely consume the revised state.

**Consequences:**
- Project changes become explicit immutable requests bound to a project version.
- Revision impact is deterministic and previewable before mutation.
- User-owned artifacts gain an explicit protection boundary.
- Revision application can fail without replacing the previous active project version.
- Existing durable revised execution can consume the resulting active revision without a second execution loop.
- The separate NLU provider-routing gap remains outside Phase 24.

**Implementation:** Phase 24 — Batches 24.1–24.5.


## ADR-041 — Phase 24.1 Canonical Project Target Resolution

**Status:** Accepted

**Context:** Phase 24 requires project-level change requests to bind to exact canonical targets without introducing a second project lifecycle authority. Existing task-level revision/reconciliation is insufficient for target resolution across PROJECT through VERIFICATION.

**Decision:** Batch 24.1 introduces immutable `ProjectChangeRequest`, deterministic `TargetResolver`, canonical per-project `ProjectTargetCatalog`, cross-project exact-reference detection and a composition-only `ProjectRevisionTargetResolutionComposition` wired through `AgentContainer`. Resolution is exact and fail-closed for not-found, ambiguity, cross-project, workspace-boundary and stale-reference conditions.

The composition seam receives canonical lifecycle/version/artifact/verification state explicitly. It does not persist project versions, mutate artifacts, execute actions, plan revisions or replace existing task-level reconciliation.

**Consequences:**
- All nine Phase 24 target kinds have one canonical resolution contract.
- Cross-project references are detected explicitly without fuzzy matching or guessing.
- Production construction is available without creating a new execution or persistence authority.
- Batch 24.2 can consume a resolved canonical target and build the independent ProjectDependencyGraph.

**Validation:** 71/71 local tests PASS; compileall PASS; diff checks PASS. Validated head: `cd966c3e7cbca05442365b4d90fad7dbfd56f5b4`.

## ADR-042 — Transactional Project Revision Activation and Crash Recovery

**Status:** Accepted

**Context:** Batch 24.4 required project-level revision application to survive failures across staging, application, verification, commit and the separate execution-state activation window. A revision must not become active before durable commit, and a process interruption must not leave the project version and execution state ambiguously split.

**Decision:** Use a durable revision transaction with explicit STAGED, APPLIED, VERIFIED and COMMITTED states. The previous active project version remains authoritative until commit. Project version snapshots are append-only. Commit is idempotent and can complete a partial active-pointer update when the exact new snapshot is already durable. After project commit, revised execution activation is represented by a durable pending marker and recovered only when exact project version, revision and execution lineage match. In-execution revision requires a pre-existing durable PAUSED lifecycle checkpoint; revision transaction stages are mirrored into that checkpoint. Existing TaskGraph reconciliation and ProjectExecutionLoop/replan authorities remain authoritative.

**Rationale:** The project state and execution state cross two durable boundaries. Explicit transaction stages, a pending activation marker and exact identity checks make restart behavior deterministic without introducing a distributed transaction system or a second execution/recovery engine.

**Consequences:**
- failures before commit leave the old project version authoritative;
- a crash after project commit but before execution activation is recoverable;
- retry of a partially completed commit does not create a second project version;
- revised execution cannot activate against a stale version, revision or lineage;
- revision during execution cannot fabricate a pause and must start from a real durable PAUSED checkpoint;
- existing task-level reconciliation and execution authorities are preserved.

**Validation:** 91/91 local tests PASS; compileall PASS; git diff checks PASS; focused activation-interruption and partial-commit recovery tests PASS.
\n\n\n## ADR-043 — Generic Autonomous Project Orchestration & Provider-Backed Project Intake\n\n**Status:** Accepted as the Phase 25 architectural definition; implementation pending.\n\n**Context**\n\nPhases 23, 24 and 24.5 established durable, resumable, revisable Project execution and the Project Revision Control Plane. The remaining product-level gap is generic natural-language Project intake: a user should not need a domain-specific `project:` or `mission:` prefix, and the system must distinguish Project intent from ordinary task/chat/question traffic before constructing a Project.\n\nHistorical PR #230 contains partial evidence for this direction, but its branch predates the current `main` architecture and is not a merge source for Phase 25.\n\n**Decision**\n\nIntroduce a bounded orchestration layer with the following responsibilities:\n\n`User Request → Generic Intent Resolution → Provider-backed Project Planning → Plan Normalization/Validation → Durable Project Control Plane → Capability/Modality-aware Task Routing → Existing ProjectExecutionLoop`.\n\nIntent resolution admits exactly PROJECT, TASK, CHAT, QUESTION or AMBIGUOUS. Ambiguous or malformed provider output fails closed. Project planning is provider-backed but non-mutating. Materialization persists validated control-plane state without Workspace mutation. Task routing assigns provider capacity but does not execute Tasks.\n\nAll actual Project execution remains in the existing ProjectExecutionLoop. All Workspace mutation remains in `ActionProtocol → ActionValidator → ActionExecutor`. Existing verification, recovery/reconciliation and Project Revision Control Plane remain authoritative.\n\n**Rationale**\n\nThis closes the architectural gap without duplicating execution authority. Keeping semantic reasoning above deterministic execution preserves the established trust boundary: providers can reason and plan, while canonical local execution remains validated, auditable and bounded.\n\n**Consequences**\n\n- generic natural-language Project admission becomes a first-class contract;\n- Project planning becomes domain-independent and provider-backed;\n- Task routing can consume explicit capability/modality requirements;\n- existing durable execution/revision infrastructure is reused rather than replaced;\n- real Desktop E2E becomes the final product-level acceptance boundary;\n- no claim is made that Phase 25 is implemented until its Batches are locally validated and merged.\n\n**Implementation**\n\nPhase 25 — Batches 25.1–25.7. Definition: `docs/history/PHASE25_DEFINITION_2026-09-28.md`.\n

## ADR-045 — Semantic Admission Is Not Task Execution

**Status:** Accepted for PR #294 implementation; local validation pending.

**Context**

Generic natural-language admission uses the existing Provider/WebView runtime to resolve a request into CHAT, QUESTION, TASK or PROJECT semantics. The same task request ID may therefore participate in two provider interactions: semantic admission and, when appropriate, user-facing response generation. The previous bridge path treated every stable provider response as an execution completion event, allowing the NLU JSON response to complete the task lifecycle before the user-facing response.

**Decision**

Carry an explicit provider interaction kind through the ProviderSession → WebView bridge boundary. Semantic admission uses `semantic_admission`; user-facing generation uses `execution`. The Desktop bridge emits `execution_completed` only for `execution` interactions. The backend remains authoritative for RequestStateManager terminal state; the Desktop event is observational and must not create a second lifecycle authority.

Prompt-string filtering is not the lifecycle boundary. The interaction kind is the explicit protocol discriminator.

**Rationale**

Semantic reasoning and provider response generation are distinct lifecycle phases even when they use the same provider, WebView and task request ID. An explicit protocol field makes the separation deterministic, provider-agnostic and testable.

**Consequences**

- NLU provider responses cannot independently complete a task.
- User-facing provider execution remains eligible for exactly one completion event.
- Existing request correlation by task `request_id` is preserved.
- Provider-specific prompt text is not used as lifecycle authority.
- Local macOS E2E remains required before acceptance.

**Implementation**

PR #294 — Task Result Lifecycle / Capability Routing.

---

## ADR-044 — Desktop Project-Orchestration Presentation Boundary

**Status:** Accepted for Phase 25.8; implementation pending.

**Context:**

Phase 25 defines generic Project intent, provider-backed planning, durable Project materialization, capability/modality routing and canonical ProjectExecutionLoop execution. The current Desktop remains primarily task-oriented and does not expose the backend's Mission → Project → TaskGraph → Execution → Verification/Result hierarchy as a coherent product workflow. The existing Phase 19 UX audit already identified this presentation gap.

**Decision:**

Batch 25.8 introduces a presentation-only Desktop composition boundary:

`Stable Backend/API Contracts → Read-only Presentation Projection → Desktop Screen Models → Design System → User Interaction`

The Desktop may reshape canonical backend payloads for presentation and invoke already-supported user operations, but it must not create lifecycle semantics, execute Tasks, mutate Workspace, bypass Action validation, or become a provider/recovery/verification authority.

Project requests will be presented through Mission, Project, Plan/TaskGraph, Execution, Verification/Result, Workspace and Activity surfaces. Provider routing/session information is secondary observational detail.

**Rationale:**

The product's current backend capabilities are materially broader than the task-centric Desktop information architecture. Making the Project lifecycle visible improves observability and user control without moving domain authority into Flutter.

**Consequences:**

- Mission/Project becomes a first-class Desktop context for Project requests.
- Execution and verification remain visibly distinct.
- TaskGraph, routing evidence and lifecycle state become inspectable through canonical read data.
- Existing task/chat/question flows remain compatible.
- The existing design system is reused and extended only with presentation primitives where necessary.
- No second scheduler, ProjectExecutionLoop, Task executor, verifier, recovery engine or Workspace mutation boundary is introduced.

**Implementation:**

Phase 25 Batch 25.8 — Desktop Project-Orchestration UX & Lifecycle Observability.


## ADR-044 — Definition-driven Provider Runtime Adapters

**Status:** Accepted

**Context**

The Dynamic Provider architecture requires a fresh installation to contain no implicit vendor Provider instances. The previous composition root still seeded vendor-specific Web adapters, which made `ProviderManager` a second source of runtime Provider identity and caused the runtime list to contain Providers that the user had never configured.

The Provider Definition Registry is already the durable source of truth for user-managed Providers. Runtime registration must therefore be derived from those definitions rather than from a hard-coded vendor list.

**Decision**

The canonical runtime composition is:

`ProviderDefinition → ProviderRegistry → ProviderRuntimeAdapterFactory → ProviderManager → ProviderBridge`

The composition root does not register vendor-specific Providers.

The adapter factory selects a bounded runtime adapter from the declarative Provider type and validated configuration:

- `web` → existing generic `DynamicWebProvider`;
- `api` / `local` → generic declarative HTTP runtime;
- `custom` → only an explicitly supported trusted adapter manifest; unsupported custom execution fails closed.

Adding a Provider never executes arbitrary user code and never generates executable source code. A supported runtime adapter is instantiated immediately during Provider Registry synchronization after create/update/enable and removed after disable/delete.

Runtime identity is the user-defined Provider ID. Display names, vendor names and endpoint hostnames are not runtime selection keys.

**Consequences**

- A fresh installation has no implicit runtime Providers.
- Arbitrary user-managed Provider IDs can participate in routing without adding vendor-specific code.
- Multiple instances of the same service remain independently addressable.
- API/local Providers can use the generic HTTP runtime when their declarative contract is valid.
- Unsupported custom runtimes fail closed instead of loading arbitrary code.
- Existing Provider routing, health/quota and Bridge boundaries remain authoritative.
- Static vendor adapter classes may remain only as compatibility implementation artifacts; they are not production runtime registrations.

**Security**

Provider configuration remains non-secret. Credentials are resolved only through the existing credential resolver and are injected ephemerally into runtime requests. No arbitrary plugin/code execution is introduced by Provider creation.


## ADR-046 — Provider Execution Must Satisfy the Task Acceptance Contract

**Status:** Accepted for Phase 25.7 implementation; local validation pending.

**Context**

The real Phase 25.7 Desktop run exposed a verification gap: a successful provider Action execution was not sufficient evidence that the Task acceptance criteria had been satisfied. Provider-generated filesystem requests could also contain a malformed path while the execution state was still promoted to verified.

**Decision**

Provider execution is admitted and verified against the concrete Task acceptance contract before and after mutation.

- Before mutation, concrete file/path acceptance criteria must be represented by matching provider Actions with the expected workspace-relative path and, when specified, exact content.
- After mutation, every acceptance criterion receives independent evidence derived from the actual Workspace state.
- Provider execution evidence is scoped to the current Task; evidence from previous provider Tasks cannot satisfy the current Task.
- Unsupported acceptance semantics fail closed rather than being converted into generic provider-success evidence.
- No path normalization may silently remove or reinterpret quote characters. Provider output remains untrusted and must match the canonical acceptance contract exactly.

The existing ActionProtocol → ActionValidator → ActionExecutor mutation boundary remains unchanged.

**Rationale**

Execution success proves only that an authorized Action completed. It does not prove that the Action satisfied the semantic acceptance contract. Independent criterion evidence prevents one successful operation from being copied across unrelated criteria and prevents malformed provider paths from being accepted as valid project artifacts.

**Consequences**

- A malformed provider path cannot be promoted to verified merely because the filesystem mutation succeeded.
- Missing or incorrect artifacts fail the Task even when the provider runtime reports success.
- Multi-task provider execution cannot cross-contaminate verification evidence.
- Existing generic execution, routing, recovery and Workspace mutation authorities remain unchanged.

**Validation**

Developer-machine validation is pending. Phase 25.7 remains OPEN / NOT PASS until the focused regression suite and the required real macOS Desktop E2E pass with correct Workspace artifacts.


## 2026-10-17 — ADR-049 supplemental platform evidence (BLOCKED / NOT ACCEPTED)

**Evidence record**

- Supplemental bounded source findings are tracked in [Issue #311](https://github.com/MiladShzDev/workflow/issues/311#issuecomment-6233468731).
- Backend CI's Ubuntu 22.04 / Python 3.12 runner is not a declaration of supported production deployment environments. The absence of deployment files at a few inspected paths is not proof that no other deployment configuration exists.
- Reviewed native APIs `renameat2`, `renamex_np`, and `ReplaceFileW` did not establish a documented atomic primitive for replacing a target only when its current bytes match an expected SHA-256.

**Decision remains unchanged**

External Workspace editing is permitted and must be treated as a source of concurrent writes. Do not impose exclusive ownership to exclude external editors, terminals, or sync clients. Existing-target replacement remains fail-closed until an owner-approved backend OS/filesystem/mount/container/VM support matrix exists and a suitable primitive's comparison, publication, identity, durability, crash, and conflict semantics are evidenced for each supported entry. No runtime change or validation is implied by this source-only record.


## 2026-10-17 — Universal portability target clarified (ADR-049; BLOCKED / NOT ACCEPTED)

**Owner product requirement**

The application must work on Linux, Windows, and macOS, with any filesystem type and any deployment environment. External Workspace editing remains permitted.

**Engineering interpretation**

This is the intended compatibility target, not proof that all OS/filesystem/mount/container/VM combinations provide atomic content-hash-conditioned replacement. Do not narrow the product goal or exclude external editors to simplify the CAS problem. Existing-target replacement remains fail-closed wherever the required atomic compare-and-publish guarantee cannot be established. No fallback to hash-then-replace, advisory locks, or post-write read-back may be described as CAS. New-file no-replace publication must be assessed separately, including filesystem-specific guarantees. A portable protocol may be investigated, but must account for external concurrent writers and must not claim atomicity without evidence.

Owner decision recorded in [Issue #311](https://github.com/MiladShzDev/workflow/issues/311#issuecomment-6233527286). No runtime code changed and no validation was run. ADR-049 remains BLOCKED / NOT ACCEPTED pending a technically proven implementation or explicit handling of unsupported environments.

## 2026-10-17 — Portable conditional-publication adapter design gate (DESIGN ONLY; BLOCKED)

**Purpose:** define a safe abstraction boundary without pretending a cross-platform capability exists before it is proven.

**Contract for a future publication adapter:**

- Keep publish-new-if-absent and replace-if-prior-sha256-matches as distinct operations. Evidence for atomic no-replace does not establish content-conditioned replacement.
- Define a provider interface whose replacement operation is one indivisible backend/filesystem primitive: it must compare the current target state with expected_prior_sha256 and publish the new bytes at the same linearization point. A sequence of stat/read/hash/rename is not an implementation of this interface.
- The default provider is UNSUPPORTED; capability is opt-in only for an explicitly identified and validated deployment/filesystem combination. OS name, filesystem labels, a successful ordinary rename, or a one-time probe cannot by themselves prove resistance to concurrent external writers.
- If the actual mount/server/filesystem semantics cannot be reliably identified or are outside the validated matrix, report replacement as unsupported and leave the existing target unchanged. Do not silently downgrade to check-then-replace or advisory locking.
- Preserve explicit outcomes for unsupported primitive, missing expected target, prior-state mismatch, invalid target type, and I/O failure. A mismatch or unsupported result must not publish bytes or register an artifact as successful.
- A successful primitive should return a publication receipt bound to operation identity, normalized Workspace-relative path, prior digest, resulting size and digest, and the provider/semantics identifier. This receipt is provenance for that operation, not a promise that the file cannot be changed afterwards.
- Artifact registration remains a separate follow-up step requiring secure Workspace read-back and exact content/size/SHA-256 validation. Read-back detects some inconsistent observations but does not substitute for CAS and cannot prevent a later external edit.
- External editing remains permitted. Therefore a provider is eligible only if its documented semantics remain atomic in the presence of non-cooperating external writers; a process-local lock or a “do not edit now” policy is insufficient unless the product changes that policy and enforces it (which is not the current decision).

**Feasibility result from current evidence:** no reviewed standard primitive and no declared specialized dependency currently implements this contract across Linux, Windows, macOS and arbitrary filesystem/deployment types. A portable interface can standardize dispatch and fail-closed errors, but cannot manufacture the missing atomic primitive. Implementing only the interface now would add indirection without unlocking replacement, so no runtime refactor is accepted at this gate.

**Next decision/evidence required:** identify a concrete primitive/provider and prove its linearization, external-writer race behavior, crash/durability behavior, target identity, and failure semantics for each environment where replacement will be enabled. If the requirement truly includes every possible filesystem, retain a valid unsupported outcome for filesystems without such a primitive; universal application availability must not be misrepresented as universal availability of this operation.

Status remains **BLOCKED / NOT ACCEPTED**. No runtime code changed; tests and runtime validation NOT RUN.


## 2026-10-17 — Native primitive feasibility check (OFFICIAL API DOCS; BLOCKED)

**Question checked:** is there a concrete standard OS primitive to atomically replace a pathname only if the target's current bytes hash to an expected SHA-256, while arbitrary external writers remain permitted?

**Evidence reviewed:**

- Linux `renameat2(2)`: the documented `RENAME_NOREPLACE` rejects an already-existing destination and requires support from the underlying filesystem; `RENAME_EXCHANGE` swaps two existing pathnames. Neither operation accepts an expected content digest or conditionally replaces based on bytes. [Linux man-pages: rename(2)](https://man7.org/linux/man-pages/man2/renameat2.2.html)
- macOS: Apple's documented volume capability flags describe support for exclusive rename (`RENAME_EXCL`) and swap rename (`RENAME_SWAP`), i.e. destination existence or path swapping, not expected-content comparison. [Apple: volumeSupportsExclusiveRenaming](https://developer.apple.com/documentation/foundation/urlresourcevalues/volumesupportsexclusiverenaming) · [Apple: volumeSupportsSwapRenaming](https://developer.apple.com/documentation/foundation/urlresourcevalues/volumesupportsswaprenaming)
- Windows `ReplaceFileW`: the documented operation replaces one file with another and preserves selected metadata; its documented parameters do not include an expected prior digest or a content-conditioned precondition. [Microsoft Learn: ReplaceFileW](https://learn.microsoft.com/windows/win32/api/winbase/nf-winbase-replacefilew)
- Repository dependency inspection: `backend/requirements.txt` does not declare a specialized conditional-replacement provider. The project implements a Linux `renameat2(RENAME_NOREPLACE)` path for no-replace rename, but that is not content CAS; the fallback is not a general cross-process atomic no-replace guarantee.

**Result / scope:** no concrete standard OS primitive or existing project dependency was found that satisfies the required content-CAS contract across Linux, Windows, macOS and arbitrary filesystem/mount/deployment types. This is a bounded API/dependency review, not proof that no specialized storage server or filesystem-specific extension could ever offer conditional updates. No such provider is currently identified or evidenced in this repository.

**Decision:** do not add a nominal adapter or enable replacement without a real provider. Existing-target replacement remains fail-closed. A future provider must identify the actual storage backend and prove linearizable expected-digest comparison and publication against non-cooperating writers, plus target identity, crash/durability and failure semantics. Any unknown/unverified backend must return unsupported. The owner's universal portability target remains recorded; it cannot be interpreted as universal availability of every mutation capability.

No runtime code changed. Tests, formatter, analyzer, linter, build, link checker, CI and Desktop E2E were NOT RUN. ADR-049 remains BLOCKED / NOT ACCEPTED.


## 2026-10-17 — Stable file publication failure codes (ADR-049; BLOCKED / NOT ACCEPTED)

**Decision:** file publication conflicts surfaced by `FileSystemManager` now carry stable codes and file Actions expose those codes as `ActionResult.data.error_code`: `PRECONDITION_FAILED`, `TARGET_MISSING`, `TARGET_EXISTS`, and `UNSUPPORTED_ATOMIC_CAS`. Callers must not parse the human-readable message to distinguish these conditions.

**Rationale:** callers need to distinguish a failed precondition from a missing/existing target and from an unsupported safety capability. This improves deterministic error handling without weakening the safety gate.

**Consequences:** this is an error-contract improvement only. It does not create an atomic compare-and-swap primitive; `UNSUPPORTED_ATOMIC_CAS` remains the expected result for matching-digest replacement on the current backend, and no fallback to hash-then-replace is allowed. External Workspace editing remains permitted. ADR-049 remains BLOCKED / NOT ACCEPTED.

**Validation:** regression tests were added/updated but not run under the current project constraint. No runtime test result is claimed.


### Follow-up — Workspace REST error propagation (2026-10-17; NOT VALIDATED)

The same stable publication codes are now preserved by the direct `/api/v1/workspace/file/create` and `/api/v1/workspace/file/write` endpoints as HTTP 409 structured detail: `{error_code, message}`. This closes the known API serialization gap for these endpoints, without changing CAS guarantees. Regression assertions were added to `backend/tests/test_workspace_publication.py`; tests remain NOT RUN.


## 2026-10-17 — Conditional object-storage APIs are not universal filesystem CAS (RESEARCH; BLOCKED)

**Official provider evidence reviewed**
- Amazon S3 documents conditional writes using `If-Match` (current object ETag precondition) and `If-None-Match: *` (create only when absent): https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html
- Google Cloud Storage documents `ifGenerationMatch` preconditions, rejecting a mutation when the current object generation differs: https://docs.cloud.google.com/storage/docs/request-preconditions
- Azure Blob Storage documents optimistic concurrency using the current ETag with `If-Match`, returning HTTP 412 when another process changed the blob: https://learn.microsoft.com/en-us/azure/storage/blobs/concurrency-manage

**Finding**
These are genuine conditional-write capabilities at the respective object-storage service boundary. They do not establish conditional replacement for arbitrary local/network filesystems, and they cannot protect a local file from a direct IDE/editor/terminal write that bypasses the object-storage API. Provider-issued generation/version tokens or ETags must not be assumed to equal SHA-256; use the provider's documented concurrency token and separately verify content digests where required.

**Decision**
Do not add an interface-only adapter to the current local filesystem implementation and do not enable replacement based on these references alone. An optional object-storage-backed Workspace could be investigated only if the authoritative storage model and every-writer behavior are explicitly defined, including how permitted external editors interact with that storage. Until then, existing-target replacement remains fail-closed and ADR-049 remains BLOCKED / NOT ACCEPTED. The product goal of supporting arbitrary filesystems/deployments does not imply every environment supports CAS; unsupported environments must report `UNSUPPORTED_ATOMIC_CAS`.

No runtime code changed. No tests or runtime validation were run. This is external-documentation research, not proof that an object-storage provider has been integrated or that the project's complete requirements are met.


## ADR-050 — Plan-first Project Creation and explicit Resume Build (2026-10-18)

**Status:** ACCEPTED PRODUCT/ARCHITECTURE REQUIREMENT; implementation and acceptance remain NOT VALIDATED.

### Context
The target is a generic natural-language request that creates a durable, reviewable plan under the configured project Workspace and stops before implementation. The user explicitly selects Resume Build after reviewing architecture, technology choices, phases, batches, tasks, dependencies and verification criteria. The source audit found that the previous generic provider-backed path could invoke ProjectExecutionApplication in the same submission after project initialization.

### Decision
1. Separate plan admission/materialization from implementation with a durable `planning_review_required` gate.
2. Persist the validated plan and review files before declaring the plan ready.
3. Do not execute implementation tasks until explicit Resume Build. Initial Resume Build reloads the validated plan and reconciles review files; subsequent retries are permitted only from explicitly recoverable states. Conflicting or edited files are not silently executed.
4. Resume through existing provider routing and `ProjectExecutionApplication` / `ProjectExecutionLoop` / `ActionProtocol → ActionValidator → ActionExecutor → Workspace` boundaries.
5. Keep `.myagent/` control-plane files separate from technology-specific implementation roots. Source outputs must be under a selected technology root; `.myagent/` is prohibited as an implementation target.
6. Preserve dependency ordering, idempotency, durable recovery and no-duplicate execution. Do not add a parallel scheduler, executor, mutation or recovery authority.
7. Desktop state projects durable backend state and exposes plan, tasks, routing requirements, lifecycle and verification.

### Rationale
The review gate gives the user control before implementation side effects and makes technology/dependency decisions inspectable. Reusing the existing execution and mutation boundaries avoids competing authorities and duplicate effects.

### Consequences
Project creation and Resume Build are separate lifecycle operations. Plan files and state must be durable, versioned, path-contained and idempotent. Modified files fail closed until a validated replan/revision path is used. Provider capability labels alone are insufficient routing evidence. Automated tests and real Desktop/provider E2E are required before Phase 25.7 acceptance.

### Validation
Source changes and regression tests exist, but tests/format/analyze/Desktop E2E have NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/PROJECT_CREATION_CONFORMANCE_AUDIT_2026-10-18.md` and `docs/history/VALIDATION_LOG.md`.


## ADR-050 — Transport-neutral provider response and staged Planner migration (PROPOSED)

### Decision
Separate provider transport completion from planner acceptance. Provider adapters must return a typed, request-correlated result with an explicit outcome; the canonical planner independently validates the payload and the existing durable Project lifecycle remains the only path to plan review and execution. SSE, DOM text, HTTP 200, and provider terminal markers are transport evidence only, not proof of a valid plan.

### Context
Recent real Desktop traces include a completed SSE capture with no extractable semantic response and earlier completed captures whose candidate was not JSON. A separate trace can therefore fail at transport reconstruction, provider output shape, or planner normalization. Current evidence does not justify collapsing these into one root cause. Repeatedly changing capture limits or terminal heuristics is not an adequate long-term architecture.

### Consequences
- Introduce a transport-neutral typed response envelope and stable outcome taxonomy before adding another transport.
- Correlate every result with the originating logical request; reject stale/duplicate completions.
- Keep planner schema/domain validation, bounded correction, persistence and execution lifecycle as separate boundaries.
- Incomplete or invalid results cannot create a reviewable plan or mutate Workspace.
- Preserve Local Agent and ActionProtocol → ActionValidator → ActionExecutor boundaries; providers do not write Workspace directly.
- A first-party model API may be evaluated as another adapter only after credential, privacy, deployment, model and cost constraints are verified. Its availability is not assumed.
- Avoid multi-agent complexity and avoid a second execution engine in this migration.

### Migration
1. Record this contract and audit the current provider/planner/lifecycle call paths.
2. Implement the typed envelope and deterministic adapter tests.
3. Centralize canonical plan schema validation and separate it from transport terminal handling.
4. Verify durable plan persistence, review stop and explicit Resume Build idempotency/recovery.
5. Add an alternative transport only if deployment requirements permit it.
6. Run focused/full relevant tests and real Desktop E2E.

### Status
PROPOSED / IMPLEMENTATION NOT ACCEPTED. The normative draft is docs/protocols/PROVIDER_RESPONSE_CONTRACT.md. Phase 25.7 remains OPEN / NOT ACCEPTED until real Desktop acceptance evidence exists.


## ADR-054 — Native in-process multi-format inference engine (PROPOSED)

### Decision
Introduce a native, in-process local inference service behind the existing Backend / Agent Core / Provider Router boundary. Target Windows and macOS from the initial design, isolate model formats behind runtime adapters, and optimize for running the largest compatible models within available RAM and accelerator memory. Start with GGUF via llama.cpp; consider Safetensors and ONNX as separately validated follow-on adapters.

### Context
The requested product direction is local model inference without a mandatory Ollama server, support for Windows and macOS, multiple model formats, and resource-aware execution on constrained memory. The current project architecture and source must be audited before selecting exact integration points, dependency versions, API changes, and packaging strategy. A diagram or proposal is not implementation evidence.

### Rationale
A runtime-adapter boundary avoids coupling agent routing to a single inference library. Preflight inspection and resource planning make compatibility and memory assumptions explicit before loading expensive model artifacts. A staged format rollout reduces the risk of promising support that has not been validated on both operating systems.

### Consequences
- The engine is a provider/runtime capability, not a second Agent Core, planner, scheduler or executor.
- Provider output remains untrusted; Workspace mutation continues only through ActionProtocol → ActionValidator → ActionExecutor.
- Model inspection, system profiling, runtime resolution, resource planning, activation, generation, cancellation and deactivation have explicit typed contracts and outcomes.
- Runtime/model compatibility is declared, not inferred from file extension alone. GGUF is the first implementation target; Safetensors and ONNX remain planned until their dependency, license, packaging and platform requirements are validated.
- Resource estimates must include model weights and runtime/context/KV-cache overhead, reserve application/OS headroom, and reject unsupported plans safely.
- Windows and macOS need separate platform capability tests, including relevant CPU/GPU/Metal paths. A successful test on one platform does not establish cross-platform acceptance.
- Existing WebView and its bridge are explicitly out of scope and must not be changed by this workstream.
- The normative contract is `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`.

### Status
**PROPOSED — design baseline only. Implementation and acceptance have not started.** This decision does not close or supersede Phase 25.7 or the Manual Product Acceptance Gate.


## ADR-055 — Trusted Runtime Manifest Verification Boundary

**Date:** 2026-10-23
**Status:** DESIGN ACCEPTED; SIGNATURE VERIFIER IMPLEMENTED IN SOURCE; LOCAL VALIDATION PENDING

### Decision
Runtime package metadata must not be trusted for installation based only on HTTPS, an allowlisted host, or a package SHA-256. The application will verify a detached Ed25519 signature over the exact UTF-8 manifest payload bytes using a public key pinned in a release-controlled local trust store. The signed payload includes schema version, monotonic manifest sequence, issue/expiry timestamps, and package metadata. Verification and freshness checks are fail-closed and side-effect-free.

### Context
The initial `RuntimePackageManifest` validates fields, platform targets, host allowlists, digest syntax, package sizes, and ambiguous selection. It does not authenticate the publisher, prevent replay, or protect against a party able to replace both the manifest and package. The backend requirements currently do not list an Ed25519-capable cryptographic package.

### Rationale
Signing exact payload bytes avoids inventing canonical JSON rules and ensures any payload edit invalidates the signature. Ed25519 is a single fixed algorithm for this contract; a maintained cryptographic library must be reviewed and pinned rather than implementing cryptography locally. A locally trusted key store prevents a remote manifest from introducing its own trust root. Persisted sequence/digest state adds replay protection independently of signature validity.

### Consequences
- The detached signature envelope and signed payload are separate; JSON is not reserialized before verification.
- Trust roots are updated through reviewed application releases. Key rotation/revocation must be constrained and auditable.
- Signature verification, freshness/replay checks, package download, archive extraction, installation, activation, consent, and rollback remain separate responsibilities.
- HTTPS redirects must be validated hop-by-hop; archive extraction must be bounded and traversal-safe.
- Offline startup must preserve the last known-good installed runtime. No runtime may be downloaded, installed, replaced, or activated without explicit user approval.
- The verifier uses the maintained `cryptography` package, pinned as `cryptography==50.0.2` after checking its current PyPI release metadata and license expression. Local dependency installation and tests have not been run in this session.

### Validation
The side-effect-free verifier and focused tests are now present in source. This repository-only session could not run the local test suite; validation remains pending. No downloader, installer, durable replay-state store, trust-store rotation service, consent flow, activation, or rollback implementation was added.

## ADR-061 — App-managed native runtime and dependency lifecycle

**Date:** 2026-10-24
**Status:** PRODUCT DIRECTION ACCEPTED; IMPLEMENTATION AND RELEASE VALIDATION OPEN
**Related:** ADR-054, ADR-055, ADR-060; `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`

### Context

The product owner has confirmed that MYAGENT itself must download and manage the native inference runtime and all dependencies from the beginning, rather than requiring users to install a runtime manually. Existing source contains bounded manifest/download/update primitives, but they are not wired into a complete user-approved lifecycle. The checked-in acquisition configuration is an intentionally rejected `{}` placeholder; production trust roots, endpoint, and replay-state provisioning are not available to invent.

### Decision

1. MYAGENT owns runtime lifecycle and its files beneath a platform-specific application-managed data directory. It must not install into system directories, mutate PATH globally, or overwrite a user-managed runtime.
2. The runtime release manifest describes a complete, target-specific dependency closure. A selected runtime candidate is installable only when every required runtime/library/helper dependency is either included in the exact reviewed package or independently pinned with version, target/ABI, size, digest, license, source and provenance. Optional accelerators are separate candidates and must not be required for the CPU baseline.
3. The user reviews and explicitly approves the exact candidate/dependency closure before network artifact downloads. Consent is bound to the signed manifest identity and all package identities; any manifest or dependency change requires renewed review.
4. Downloads are HTTPS-only, bounded, redirect-rejecting, and verified against signed metadata and SHA-256. Archive extraction rejects traversal, symlinks and resource-limit violations. Installation is staged, health-checked, and activated atomically; the previous known-good version is retained for rollback.
5. Model artifacts are a separate lifecycle from runtime binaries. A model candidate must be pinned to an immutable source revision and digest, display license/provenance and size, use explicit user consent, download into managed model storage, verify the completed bytes, and be revalidated before loading. A model file is never treated as executable runtime code.
6. Startup performs discovery/status only; it must not provision trust/replay state or download/install/activate a runtime or model implicitly. First-time setup and updates are explicit user-triggered operations. Existing installed versions remain usable offline when compatible.
7. The native runtime is exposed through the existing Native Inference service and, only after verified load/generation integration, through the existing Provider Router. It does not create a parallel Agent Core or execution path. Provider output remains untrusted and all Workspace changes remain behind ActionProtocol → ActionValidator → ActionExecutor.
8. The first supported format remains GGUF through llama.cpp. Windows and macOS require separately pinned and validated CPU baseline artifacts. Metal/other acceleration, Safetensors, and ONNX remain optional follow-on targets until each dependency closure and platform behavior are evidenced.
9. The application reports deterministic setup states and actionable failures: unavailable catalog, unsupported target, insufficient disk/RAM, download interruption, digest/signature rejection, extraction/health-check failure, activation/rollback result, missing model, and offline availability. It must never report a dependency as installed merely because metadata was discovered.

### Rationale

A complete dependency closure prevents a nominally installed executable from failing at runtime due to missing dynamic libraries or helpers. Separate runtime and model trust/lifecycles keep executable supply-chain trust distinct from large model-data acquisition. Candidate-bound consent, staging, health checks and rollback make the app-managed flow reviewable and recoverable.

### Implementation sequence

- **Batch A — lifecycle contracts and inventory:** define signed runtime dependency closure, managed storage layout, platform/ABI selection, disk-space preflight, status/error states, and model artifact lifecycle contracts.
- **Batch B — runtime acquisition orchestration:** connect existing signed catalog, replay owner, candidate-bound consent, bounded downloader and updater to explicit API operations; add a real Desktop review/consent UI. Keep blocked without reviewed release trust configuration.
- **Batch C — model acquisition:** implement immutable-revision model catalog/review, consent, bounded download, digest verification, cancellation/resume policy, storage quota and cleanup.
- **Batch D — runtime health and inference:** validate executable and linked dependency closure, load a pinned GGUF model, perform bounded real generation, and connect to the existing Provider Router.
- **Batch E — platform/release acceptance:** test clean install, interrupted transfer, tampering, insufficient disk/RAM, rollback, offline use and updates on macOS and Windows, then record local evidence.

### Acceptance constraints

This ADR records the product direction and implementation plan only. It does **not** enable downloading or inference. The checked-in empty acquisition configuration must remain fail-closed until release-owned trust material, endpoint/host allowlist and replay-state lifecycle receive explicit review. Every batch needs focused local validation and evidence in `docs/history/VALIDATION_LOG.md`. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## ADR-068 — قرارداد یکپارچهٔ Local AI Setup و lifecycle مدل‌ها

**Date:** 2026-10-28
**Status:** ACCEPTED AS PRODUCT/ARCHITECTURE CONTRACT; IMPLEMENTATION NOT STARTED

### Decision

صفحهٔ Local AI Setup به سه بخش سطح‌بالا محدود می‌شود: (1) System & Inference Engines، (2) Model Storage، و (3) Models. بخش Models شامل Downloaded Models و Discovery Models است و یک provider selector واقعی برای Hugging Face و Ollama دارد. جزئیات قطعی UI، API، امنیت، دانلود/cancellation و acceptance criteria در `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md` تعریف شده است.

### Context

وضعیت فعلی runtime ممکن است پیام‌های متناقض نمایش دهد؛ integrity verification با real generation proof یکی نیست. مخزن مدیریت‌شدهٔ GGUF می‌تواند خالی باشد و UI فعلی هم انتخاب فایل محلی و چرخهٔ دانلود کامل و قابل توقف را در تجربهٔ واحد فراهم نمی‌کند.

### Rationale

یک قرارداد مشترک مانع از آن می‌شود که UI وضعیت موتور را حدس بزند، درصد دانلود ساختگی نشان دهد، مدل ناقص را نصب‌شده اعلام کند یا storage مدل‌های Ollama را با فایل‌های GGUF یکی فرض کند. status، model inventory، runtime verification و generation proof باید معنای مستقل و قابل تست داشته باشند.

### Consequences

- Backend باید reason code سازگار، status واقعی storage، local model import و lifecycle دانلود دارای progress/cancellation ارائه دهد.
- Flutter باید فقط سه بخش تعیین‌شده، engine/system cards، storage path editor/local file picker و model grids/pagination/provider filter را پیاده‌سازی کند.
- دانلود فقط با رضایت صریح کاربر شروع می‌شود؛ تکمیل، verification و انتقال اتمیک پیش‌شرط نمایش مدل به‌عنوان دانلودشده است.
- اجرای موفق inference واقعی داخل برنامه همچنان معیار جداگانهٔ پذیرش Native Inference است.
- ثبت این ADR به معنی پیاده‌سازی یا validation نیست؛ Phase 25.7 همچنان OPEN / NOT ACCEPTED باقی می‌ماند.



### ADR-075 Batch 2C — workspace/filesystem evidence adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added `WorkspaceEvidenceAdapter` as a declaration-only READ_ONLY capability (`workspace.filesystem` / `workspace.files`) with `read_text_file` and `list_directory` operations. It is registered by trusted `AgentContainer` composition into the existing `TrustedCapabilityRegistry` alongside macOS Accessibility.
- Evidence acquisition requires explicit project/workspace identity, revalidates the persisted workspace identity per call, canonicalizes trusted OS aliases in ancestor path components (for example macOS `/var` → `/private/var`), rejects a symlink at the workspace root itself, then pins the canonical root and descendant directory descriptors with `O_DIRECTORY|O_NOFOLLOW`; rejects traversal/descendant symlinks/special files, strictly validates UTF-8 and enforces 256 KiB file, 256-entry directory and 64 KiB listing bounds. It captures exact bytes through the existing request-owned evidence store; content remains untrusted.
- No recursive search, active-workspace access, mutation, ActionProtocol/approval/ActionExecutor changes or execution-gate change. Browser/DOM, terminal/process, IDE and local-application adapters remain excluded.
- Added focused tests for capability shape, evidence ownership/digest, directory listing, traversal, symlinks, invalid UTF-8, size limits, special files and identity. A developer-reported initial focused run found four errors caused by rejecting the macOS `/var` ancestor alias; source and regression corrections are now committed on `main`. **Local revalidation pending; no PASS claimed.** Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve `backend/data/` artifacts. Contract and acceptance criteria: `docs/protocols/COMPUTER_USE_WORKSPACE_EVIDENCE_ADAPTER.md`.


### ADR-075 Batch 2E — IDE Integration Framework & Generic Adapter Contract (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- The product does not require the user to choose one IDE and does not attempt to ship a Backend adapter for every IDE. The canonical integration point is a generic versioned local IDE Bridge contract. Product-specific extensions/bridges may implement that contract and advertise only the capabilities supported by their exact IDE/version.
- Added `IDEBridgeClient` and `IDEIntegrationAdapter` in `backend/agent/computer_use/ide_integration_adapter.py`. The adapter exposes a fixed allowlist of read-only project state, open files, active editor, diagnostics, Problems, run configurations and test results operations.
- Added strict schema-v1 discovery and collection validation: exact field sets, supported versions, capability allowlist, exact request/project/workspace/application/operation identity, completeness taxonomy, JSON-object payload and 256 KiB serialized evidence limit. Missing bridge and unsupported capabilities fail closed.
- The exact generic facade is registered by trusted `AgentContainer` composition and uses the existing `TrustedCapabilityRegistry` / `EvidenceEnvelope`. Bridge content is `LOCAL_SOURCE_UNTRUSTED_CONTENT`; request ownership, digest, TTL and read-time verification remain owned by the existing registry.
- No vendor extension, transport listener, arbitrary extension loader, process launch, IDE mutation, Action dispatch, approval or execution-gate change is introduced. A real IDE is unavailable until a trusted local bridge client is injected by a separately reviewed Desktop/extension integration. LSP is an optional future bridge implementation detail, not a universal replacement for IDE-specific state.
- Added fake-bridge tests for capability negotiation, unavailable bridge, successful request-bound capture, identity mismatch, unsupported operations, oversize payload and untrusted evidence; added exact AgentContainer registration coverage.
- Protocol: `docs/protocols/COMPUTER_USE_IDE_INTEGRATION_ADAPTER.md`. Developer-reported local validation at exact checkout `c5cf202b2c97a965e40fe30daf38290c5ea9a2cb`: focused 50 tests OK, full Backend 2,500 tests OK (11 skipped), compileall successful and diff-check clean. No vendor IDE extension or live IDE acceptance is implied. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and `RUN_PROCESS` denied.


### ADR-075 Batch 2F — Generic Local Application Integration Framework (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added `LocalApplicationBridgeClient` and `LocalApplicationIntegrationAdapter` as a generic Backend facade for app-specific stable local APIs/structured bridges. The product does not require selecting one application or shipping one Backend adapter per application.
- The fixed READ_ONLY capability `local_application.read_only` exposes only `read_application_state`, `read_open_documents`, `read_active_document` and `read_document_metadata`. Each trusted bridge advertises only supported operations for its exact application/version.
- Schema-v1 discovery and collection enforce exact field sets, application/request/operation identity, exact application and bridge version continuity, completeness, JSON-object payloads, finite JSON values and a 256 KiB serialized evidence cap. Evidence uses `LOCAL_APPLICATION_API`, the existing request-owned `TrustedCapabilityRegistry` and `EvidenceEnvelope`; content remains untrusted.
- AgentContainer registers the exact facade, but no bridge is configured or auto-loaded by default. Applications without a reviewed trusted bridge remain unavailable. A real app-specific bridge/IPC transport is a separate future integration and acceptance task.
- No UI scraping, screen capture, process launch/control, terminal, browser/DOM, application mutation, Action dispatch, approval, ActionExecutor or execution-gate changes. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset, `RUN_PROCESS` and `CLOSE_APPLICATION` disabled, and `READ_SCREEN` retired.
- Protocol: `docs/protocols/COMPUTER_USE_LOCAL_APPLICATION_INTEGRATION_ADAPTER.md`. Focused/full local tests, compileall and diff-check are pending developer execution; no PASS is claimed.



### ADR-075 Batch 2G — Action Outcome Verification (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a fail-closed, typed postcondition verification contract and integrated it after the existing canonical ActionExecutor dispatch. An ActionResult.success flag or dispatch receipt no longer promotes an action to SUCCEEDED.
- Verification requests bind request ID, durable execution ID, canonical action, exact application target, action-specific allowlisted postcondition ID, dispatch timestamp and SHA-256 of approved parameters. Attestations must match all bindings.
- Verification service requires a READ_ONLY capability resolved from the exact trusted TrustedCapabilityRegistry adapter, complete evidence, trusted local acquisition provenance, request-owned evidence bytes, recomputed SHA-256, and a fresh timezone-aware observation strictly after dispatch (30-second maximum age; 2-second future clock tolerance).
- Confirmed postcondition yields SUCCEEDED; a complete exact observation showing the postcondition false yields FAILED; missing/ambiguous/stale/untrusted/incomplete evidence or absent verifier yields UNVERIFIED/unknown. Uncertain execution remains non-replayable.
- The existing macOS adapter's post-action System Events process-state check is now carried as an exact local receipt and accepted only for LAUNCH_APPLICATION (process exists) and FOCUS_APPLICATION (frontmost). This is a narrow action-specific verifier, not a generic claim based on helper completion.
- Current AgentContainer does not compose a generic action-specific outcome verifier. CLICK, TYPE_TEXT, PRESS_KEY and IMPORT_PAYLOAD therefore remain UNVERIFIED after dispatch until a reviewed verifier/matcher is composed. The action postcondition map is a verification allowlist, not an execution allowlist.
- No new dispatch/approval/mutation path, Provider trust, Browser/DOM source, or execution-gate change. ActionExecutor remains the sole dispatch path. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset; RUN_PROCESS/CLOSE_APPLICATION remain disabled; READ_SCREEN remains retired.
- Protocol: docs/protocols/COMPUTER_USE_ACTION_OUTCOME_VERIFICATION.md. Focused tests added, but local test execution, compileall and diff-check are pending developer validation; no PASS is claimed.



### ADR-075 amendment — macOS execution capability projection (2026-11-09)

- The approval API's `execution_enabled` response field reflects the composed platform/runtime capability gate. It is not a statement that the current request is active, approved, admitted, or otherwise eligible to execute.
- On macOS, the default-on platform gate is therefore `true` in API projections for proposal creation, decision and cancellation responses, including a cancelled request. Individual execution still requires the independent request lifecycle, durable per-action approval, identity/intent binding, canonical Action validation and execution admission checks.
- A typed `disabled` result from a particular execution attempt does not rewrite the composed platform capability flag.
- This amendment clarifies the existing gate contract; it does not add an execution path or weaken request/action controls. Local regression retest pending.


### ADR-075 amendment — durable Operation Action execution consumer (2026-11-09)

- The new internal Operation Action consumer accepts only a durable `admitted` ledger entry and exact RequestStateManager Operation/Action fence. It re-derives and compares the trusted descriptor before using the existing ActionExecutor → ComputerUseEngine → platform adapter path.
- Action-level outcome verification is a separate fresh read-only System Events query through the exact registered macOS capability. Evidence is request-owned, digest-checked, complete and time-bounded; dispatch receipts and Provider output are not sufficient.
- A verified Action outcome is persisted before releasing the exact Action fence. Unexpected executor unwind or persistence uncertainty retains the fence. Action success does not imply Operation success; the existing Operation terminal-attestation boundary remains separate.
- This amendment adds no HTTP route and no default execution permission. The AgentContainer composition factory defaults to disabled; the process gate still requires explicit local macOS opt-in. Operation execution remains limited to LAUNCH_APPLICATION and FOCUS_APPLICATION.
- Local validation and live macOS/TCC acceptance remain pending; no PASS is claimed.


## ADR-077 — Durable Operation evidence before verified Action ledger outcomes

**Date:** 2026-11-09  
**Status:** ACCEPTED — B1B EVIDENCE STORE FOCUSED LOCAL VALIDATION REPORTED PASS; TERMINAL VERIFICATION SOURCE UPDATED / LOCAL VALIDATION PENDING

### Decision

Persist exact independently acquired Action evidence in an immutable, bounded, Operation-scoped durable store before writing a verified terminal Action outcome. The Action ledger stores only the opaque evidence ID. A separate Operation scope stores evidence for the independent terminal verifier; the verifier revalidates all Action evidence and the exact canonical success-condition set before atomic Operation finalization.

### Context

The current TrustedCapabilityRegistry is request-scoped and in-memory. Its evidence bytes expire or disappear on process restart, while the Operation and Action ledger are durable. A terminal Operation verifier cannot safely reconstruct an evidence chain from volatile evidence references or ledger status flags alone.

### Rationale

Durable content plus exact identity/digest bindings permits a trusted verifier to re-open and re-hash evidence after restart. Persisting evidence before the verified ledger transition ensures that succeeded/failed never points to evidence that was only present in volatile memory. Failure to persist evidence therefore yields unknown, not a weaker success claim.

### Consequences

- OperationEvidenceStore is composed beside the existing Operation record root and stores bounded immutable JSON records with raw evidence bytes and provenance metadata.
- Action evidence binds Operation ID/digest, request/conversation, Action ID/digest, verifier/capability, target, postcondition, timestamp and content digest.
- Durable reads require the complete identity tuple and recompute content SHA-256.
- The store uses an instance-local lock and does not coordinate multiple store instances or processes sharing a path; it does not define retention deletion.
- Storage is bounded to 10,000 records / 256 MiB globally, 128 records per Operation and 1 MiB per evidence payload.
- Evidence content remains untrusted and cannot be submitted by Provider/client.
- The internal terminal-verification service is composed by AgentContainer, defaults disabled, and is not exposed through HTTP or Provider input.
- RequestStateManager serializes the short verifying/terminal durable transitions against cancellation; its lock is not held during read-only OS evidence acquisition.
- Operation success/failure evidence is persisted before terminal status. The request Operation scope is released only after the terminal record is durable; uncertainty remains unknown/fenced.
- The current macOS verifier is limited to one approved application target and application_running/application_focused. No Action allowlist expansion, OS input dispatch or execution-gate change is included.
- B1B focused evidence-store and Action integration validation was developer-reported PASS (5/5 and 74/74 selection, with five prior failures rerun individually). New terminal-verification tests remain NOT RUN; this source slice is SOURCE UPDATED / LOCAL VALIDATION PENDING.


### Terminal-verification implementation amendment — 2026-11-09

**Implementation commit:** `5b326d5b8f94b4f4608145ea04bd18787af94a23`

The initial Operation evidence schema is now consumed by a trusted internal terminal-verification service. Before terminal success, it reopens and verifies every Action evidence record, atomically transitions the Operation to verifying (closing further admission), checks a fresh independent application-state attestation against the exact approved Operation condition set, and durably stores Operation-scope evidence. A verified miss produces failed with a durable failure-evidence reference; verifier or persistence uncertainty produces unknown. Final terminal writes are serialized against request cancellation through the RequestStateManager active-scope guard. Scope release follows durable terminal persistence. The service remains disabled by default and has no HTTP/Provider surface. Local validation for this amendment is pending.

nables existing Computer Use capabilities; it does not expand existing Action or Operation catalogues or claim platform acceptance. Unsupported platform/TCC/adapter operations may still fail through their existing typed paths.

#### Consequences

- Computer Use no longer requires a process-level environment variable to execute an approved Action.
- Product Chat inventory can be exercised through its normal proposal → approval → execution → evidence path.
- The proposal in `docs/protocols/COMPUTER_USE_RUNNING_APPLICATIONS_VALIDATION_PERMIT_PROPOSAL.md` is withdrawn and deleted.
- Local validation is required before claiming implementation acceptance. Preserve `backend/data/`.


### Amendment — Desktop Operation lifecycle transport validation (2026-11-10)

**Status:** TRANSPORT IMPLEMENTED; TARGETED LOCAL FLUTTER VALIDATION PASS (DEVELOPER-REPORTED); UI ORCHESTRATION OPEN

- The Desktop transport is implemented in `desktop/lib/services/computer_use_operation_service.dart`, covering Operation create/list/read, decision, Action admission, execution by admitted Action ID, and terminal finalization.
- Its eight mocked HTTP tests passed locally. The targeted analyzer reported no issues for the service and test files on source baseline `b2eb69e7199f56bf505dce32eb1f5b8a6d3572d4`.
- This validation establishes the transport/API-client slice only. It does not establish conversation timeline integration, a single approval surface in the UI, native dispatch, macOS/TCC acceptance, or end-to-end Operation completion.
- Backend remains authoritative for canonicalization, digest/approval identity, durable admission, execution and terminal verification. Desktop must not synthesize trusted descriptors or bypass Backend lifecycle boundaries.
- The next implementation slice is the bounded conversation-timeline Operation card and its single approval surface, wired to this service with focused UI/orchestration tests.
- The process-wide Execution Gate remains fully removed and MUST NOT be reintroduced in any default-off, opt-in, environment-flagged or equivalent form.



### Amendment B — Desktop Operation card and single approval surface (2026-11-10)

**Status:** SOURCE IMPLEMENTED; LOCAL FLUTTER VALIDATION PENDING; ACTION ADMISSION/EXECUTION UI OPEN

1. Desktop local-model output may express an application-launch/focus-only goal as one untrusted `computer_use_operation` proposal. This output shape is restricted to the current Backend descriptor catalogue: `LAUNCH_APPLICATION` / `FOCUS_APPLICATION` and their exact effects/postconditions. Goals requiring click, text entry, key press or another unsupported effect continue through the legacy Action proposal path.
2. Desktop submits the proposal to the existing authenticated Operation API. Backend canonicalization and policy validation remain authoritative for identity, provider/model/request binding, workspace identity, digest, Action allowlist and durable approval state. Model-authored Backend identity/digest/approval fields are rejected by the existing strict proposal contract.
3. Conversation Timeline displays one Operation card containing the full canonical intent and bounded scope. A pending Operation has one Approve Operation and one Reject Operation decision surface, bound to the Backend-generated approval ID and digest. No constituent Action receives its own approval prompt.
4. Approval only records the Operation decision. This amendment does not add Action descriptor construction, Action admission, native dispatch, terminal verification orchestration, or a per-Action UI. Those remain a subsequent bounded batch. Existing legacy Action cards remain available for unsupported Operation effects during migration.
5. Rejection closes the associated request-scoped Computer Use session. Conversation switching/reopening reloads Operations using the conversation-scoped list API.

**Validation:** focused Flutter widget/parser tests and analyzer are added but local execution is pending. No implementation acceptance or end-to-end/macOS acceptance is claimed.

**Invariant:** the process-wide Execution Gate remains fully removed and MUST NOT be reintroduced, including default-off, opt-in, environment/feature-flagged equivalents. Backend remains authoritative; preserve `backend/data/`.



### Batch 1 Desktop runner validation evidence — 2026-11-10

- Developer-reported local validation on checkout HEAD `5ab37f64f3555e4203ba5ae2d026b1a17d58e754`, after applying `dart format` to five Desktop source/test files.
- Focused Flutter tests: runner **7/7**, timeline **12/12**, Operation transport **8/8** and native inference **43/43** — **70/70 PASS**.
- Targeted `flutter analyze`: **0 errors, 0 warnings, 27 info-level notices**. `git diff --check` completed without reported errors.
- This evidence covers the Desktop Operation runner/integration regressions only. It does not establish full Flutter/Backend validation, packaged macOS/TCC behavior, native OS acceptance or end-to-end Computer Use acceptance. The local working tree also contained generated/modified `backend/data/` artifacts, which were not part of this change and must be preserved.


### Amendment D — Batch 7 native Action integration and macOS end-to-end acceptance

**Date:** 2026-11-12  
**Status:** ACCEPTED BY PRODUCT OWNER; TYPE_TEXT OPERATION INTEGRATION AND INDEPENDENT VERIFIER IMPLEMENTED; SEMANTIC CHECKBOX CLICK AND TAB FOCUS-MOVEMENT VERIFIERS IMPLEMENTED; CANDIDATE CLICK/PRESS_KEY/TYPE_TEXT DESCRIPTOR AND INTENT CONTRACTS IMPLEMENTED; FOCUSED BACKEND VALIDATION PASSED FOR CANDIDATE CONTRACTS (45 PASSED, 27 SUBTESTS) AND CANCELLATION/DEADLINE/OPERATION-FENCE REGRESSIONS (95 PASSED, 7 SUBTESTS ON CHECKOUT 87093266442336c7de321c90e35d01cd0c3f80d3); DEFAULT CATALOGUE STILL CLOSED TO THESE ACTIONS; LIVE QUARTZ/CGEvent, TCC, LIVE CANCELLATION/DEADLINE AND DESKTOP/macOS E2E PENDING
**Scope approval:** The Product Owner explicitly approved adding `TYPE_TEXT` to Batch 7 alongside `CLICK` and `PRESS_KEY`. This approval authorizes implementation within the constraints below; it does not authorize typing credentials, secrets or other sensitive values.


#### Focused validation update — candidate Action descriptor and intent contracts (2026-11-12)

- Source commit: `40d0b63d0cc4367bab2956f9ce30560b7d2bf753`.
- Added Backend-owned candidate descriptor contracts and intent guards for semantic checkbox `CLICK`, Tab-only `PRESS_KEY` and bounded `TYPE_TEXT`; Desktop Operation Runner now maps these interaction types to canonical effects and postconditions.
- Developer-reported local validation on that exact checkout: **45 passed, 27 subtests passed in 0.22s** across the Action descriptor builder, catalogue and Operation Action admission suites. Exact command and provenance are in `docs/history/VALIDATION_LOG.md`.
- These are candidate contracts, not activation. The production default catalogue remains closed to all three Actions; Launch/Focus remain the only enabled entries. No capability is inferred from metadata.
- This focused result does not prove live Quartz/CGEvent effects, TCC attribution, live cancellation/deadline, packaged-app behavior or Desktop/macOS E2E. Batch 7 remains incomplete.


#### Focused validation update — request cancellation and native helper deadline fencing (2026-11-12)

- Source commit `f837fa1196049880d31cdda0a8aa2a2ff098f094` adds request-scoped cancellation tombstones and serializes cancellation against helper spawn, terminates an active request-owned helper, allows cancellation during a bound durable Operation Action without dropping its Action fence, rechecks Operation/request identity and deadline after target revalidation, and passes the exact Operation deadline into the Swift helper for pre-event checks.
- Regression correction commit `87093266442336c7de321c90e35d01cd0c3f80d3` makes synchronous RequestWorker cancellation latching idempotent and prevents release of an Operation scope after the request is cancelled.
- Developer-reported local validation on exact checkout `87093266442336c7de321c90e35d01cd0c3f80d3`: the five focused Backend modules returned **95 passed, 7 subtests passed in 2.94s**. The preceding run exposed two regressions (duplicate latch and cancelled scope release); both were corrected before the passing rerun. Exact command and evidence: `docs/history/VALIDATION_LOG.md`.
- This closes the focused unit/regression gate for these cancellation/deadline paths only. It does not prove live helper cancellation, actual Quartz/CGEvent delivery, real TCC responsible-process attribution, live deadline enforcement under macOS scheduling, packaged-app behavior or Desktop/macOS E2E.
- The production default durable Action catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled. Batch 7 remains incomplete.

#### Focused validation update — observation freshness fixture (2026-11-11)

- On developer-confirmed checkout `aed10774ec2d7b452f13fe397c06dba400b12d97`, the command from `backend/`:
  ```bash
  pytest -q \\
    tests/test_computer_use_adapter_hardening.py \\
    tests/test_macos_computer_use_adapter.py
  ```
  reported **64 passed, 3 subtests passed in 0.11s**.
- The preceding test-only correction replaced a fixed stale observation timestamp in the macOS adapter test fixture with a current UTC timestamp. Production freshness policy is unchanged.
- This is evidence for the two named modules only. It does not close the separate observation-snapshot registry coverage or any live Quartz/CGEvent, TCC, cancellation/deadline or Desktop/macOS E2E gate. Full Batch 7 acceptance remains OPEN; no Action is newly enabled.

#### Domain boundary

Complete the existing ADR-076 path from Operation-bound AX/visual observation and target resolution through trusted native macOS input, durable Action execution, independent outcome verification, cancellation/unknown-outcome handling and the existing Desktop Operation runner. Exercise the integrated path on the developer's macOS environment with real TCC attribution and bounded live UI scenarios. The Backend remains the authority for intent, immutable Operation scope, policy, Action admission, dispatch eligibility, evidence and terminal outcomes.

Only these three additional Action types are in this Batch:

- `CLICK`: semantic AX target click and visual-evidence-bound point click, only where the exact target and an independent action-specific postcondition can be established.
- `PRESS_KEY`: a narrowly allowlisted, non-destructive key event against a freshly revalidated semantic focused target. Arbitrary key codes, modifier combinations, shortcuts, raw event flags and destructive/system-level key sequences are excluded.
- `TYPE_TEXT`: insertion of exact, bounded, non-sensitive text explicitly present in and approved by the immutable Operation. Text must be bound into the canonical Action/Operation digest; no Provider-generated, inferred, substituted or subsequently modified text may be typed.

No other Action type, general-purpose keyboard automation, clipboard/pasteboard injection, shell/AppleScript execution, browser/DOM control, remote visual disclosure or workspace mutation is included.

#### Mandatory TYPE_TEXT restrictions

1. Reject secure text controls and any target whose secure/editable/focused state cannot be established from fresh trusted AX evidence. Revalidate the same application process instance, window, element identity, role, focused state and editability immediately before dispatch.
2. Fail closed when the target or its surrounding semantic context indicates a password, passcode, one-time code, authentication/recovery code, API/access token, private key, secret, payment/card/bank credential or other credential/security-sensitive field. Ambiguous classification is a rejection, not a prompt to guess.
3. Never type passwords, credentials, secrets, OTPs, recovery phrases, payment credentials or equivalent sensitive values, even if a Provider proposes them or they appear in the Operation. This approval is not an exception to that prohibition.
4. Require the exact text to be visible in the user-approved Operation summary and cryptographically bound to its immutable digest. Enforce strict UTF-8 validity, Unicode/control-character policy, a small explicit byte/character ceiling, and reject empty, oversized or malformed input. Do not log, trace, persist in diagnostics or include plaintext in error messages.
5. Use only the fixed-purpose Swift/Quartz native input implementation. No clipboard, pasteboard, AppleScript, shell, arbitrary executable or generic event injection fallback is permitted.
6. The independent verifier must establish the exact expected non-sensitive text effect from fresh trusted local evidence. Compare the observed value to the approved value within the trusted verifier; evidence/logging should retain only the minimum result and digest/reference, not plaintext. Missing, redacted, ambiguous, stale or inaccessible read-back yields UNKNOWN/UNVERIFIED, never success.

#### Shared security and lifecycle invariants

- One explicit approval for one immutable Operation; every Action remains in-scope and independently canonicalized, policy-authorized, target-revalidated, durably admitted and fenced by the Backend.
- AX and visual target bindings remain request/Operation-owned, freshness-bounded and revalidated at the final native dispatch boundary. Visual evidence remains local-only and is never sent to a Provider.
- macOS Accessibility, Screen Recording and any applicable input-control TCC permissions are independent prerequisites. Validate the actual responsible signed/debug application identity and real dispatch attribution; do not infer permission from a helper probe or a successful unit test.
- Native dispatch receipts are not success evidence. Each Action needs a trusted, independent, action-specific verifier and fresh evidence bound to the exact request, Operation, Action, target, parameters digest and postcondition.
- Cancellation and deadline are checked at the last safe pre-dispatch boundary. If dispatch may have occurred and its outcome is uncertain, stop the sequence, retain the appropriate fence and never automatically replay. Resume only a durable verified-success prefix under the existing Batch 6 rules.
- No process-wide Execution Gate, replacement global gate, one-shot bypass, new approval surface, mutable Operation scope, parallel dispatch, retry/replan or automatic rollback.

#### Dependencies and expected implementation areas

- Reuse Batch 2 observation lifecycle, Batch 3 Operation-bound semantic/visual target resolution, Batch 4 `macos_native_input.py/.swift`, Batch 5 descriptor/runtime/verifier contracts, and Batch 6 durable sequencing and Desktop runner.
- Expected Backend areas include the Action descriptor catalogue/builder and intent guards, runtime registry/composition, Operation Action execution, native adapter integration, independent outcome verification and trusted macOS evidence acquisition. Source audit confirmed `macos_native_input.py/.swift` and `test_computer_use_macos_native_input.py` for the first native-input slice; Operation runtime/execution, Action Executor context, AgentContainer composition, trusted verifier and their direct/regression tests remain to be implemented.
- Expected Desktop areas include the existing Operation runner/plan projection and approval-summary rendering only where required to show the exact approved text and support the three in-scope Actions. No second execution authority or approval path may be introduced.
- Direct/regression tests must cover descriptor and intent binding, sensitive-field rejection, text limits and digest binding, target freshness/identity, TCC/permission denial, adapter dispatch uncertainty, verifier absence/mismatch/staleness, cancellation/deadline, durable admission/fencing, no-replay and Desktop sequential stop/resume behavior.

#### Acceptance criteria

1. The production catalogue enables only CLICK, PRESS_KEY and TYPE_TEXT after each has complete trusted target strategy, intent guard, risk/capability/timeout/cancellation policy, native adapter binding and independent verifier. Any incomplete Action remains unavailable; metadata alone never enables it.
2. CLICK works only for freshly revalidated semantic or visual targets and reaches a verified, action-specific postcondition. Ambiguous or non-verifiable clicks remain unavailable or UNKNOWN.
3. PRESS_KEY accepts only the explicit safe allowlist, revalidates the exact focused semantic target, and reaches its independently verified postcondition. Unlisted keys and unsupported modifier/system combinations fail closed.
4. TYPE_TEXT meets every mandatory restriction above. Tests prove sensitive controls and ambiguous fields are rejected before dispatch, plaintext is not leaked to logs/evidence, and only exact digest-bound approved text can be typed.
5. Native helper input/output schemas are strict, bounded and version-compatible; cancellation/timeout/ambiguous helper completion is treated as potentially dispatched and is non-replayable.
6. TCC is validated on the actual packaged/debug app responsible for dispatch. Record which macOS permission was required, which process identity was responsible, the observed grant/denial, and the real UI dispatch result. No TCC database manipulation or permission bypass.
7. Independent verifier tests establish VERIFIED only from fresh, complete, trusted, exact-identity evidence after dispatch. Missing/ambiguous/stale evidence yields UNKNOWN/UNVERIFIED; a verified false postcondition yields FAILED.
8. Live macOS E2E covers explicit Operation approval, AX observation, visual observation where separately consented, target resolution, each enabled Action, independent verification, cancellation, deadline, permission denial and safe stop/resume. Include a non-sensitive text field only for TYPE_TEXT acceptance.
9. Existing Launch/Focus and Batch 2–6 regressions remain intact; no full-suite claim is required unless separately requested. Developer runs the minimum essential local tests and live scenarios one command/step at a time and supplies evidence with exact checkout SHA.
10. After evidence, synchronize ADR-076, relevant domain docs, Project Context, Current Phase, Validation Log and Changelog. Until then status remains SOURCE IMPLEMENTED / LOCAL VALIDATION PENDING or NOT STARTED, never PASS.

#### Explicit non-goals

- Typing credentials, passwords, OTPs, API keys/tokens, recovery phrases, payment/banking details or other sensitive values.
- Arbitrary keyboard/mouse automation, global shortcuts, destructive keys, key chords or unbounded text entry.
- Enabling IMPORT_PAYLOAD, filesystem/workspace mutation, RUN_PROCESS, CLOSE_APPLICATION or any other Action.
- Remote screenshot/image disclosure, browser/DOM automation, clipboard/pasteboard, AppleScript, shell or generic script execution.
- Relaxing any ADR-076 approval, Backend-authority, TCC, evidence, cancellation, deadline, fencing or no-replay rule.

**Status (updated 2026-11-11):** Batch 7 scope remains accepted and incomplete. In addition to the native semantic Unicode primitive (`196c0e59449f8115e6c069b99aec5ae23f7d53ec`) and trusted approved-text resolver seam (`aca162bab52a9c55c111a91b2f2b317a1885104e`), source now composes the resolver with AgentContainer/payload-store lifecycle (`c13f0df9fd30107c0ea1ce4b50f710fe8cfef949`, `404cb7d379f6ee40de98fc64d113256f726111e0`), constrains it to an admitted, executing, TYPE_TEXT-only durable Operation Action (`1268512bc085a876dce114c9d00f53d57e09e84a`, `4aa13ef478aa0ba7869c88b603004c5757660d37)), keeps the default catalogue/action allowlists closed (`f70d2094671645258bd0d24c775ae1f3d60745e9`), and adds an authenticated exact-content approval preview (`7789dd975781b14c8efc584413fd6c163dcf1aa6`, `a78c0e9776211385ad3d9f12097c83d3dc473cc3`, `6222b76ed06bb32a7bc2ad0ccd350bafe680b108`, `20c7c97b295a79bcee0cd22e444e583d1b8ed402`, `9795a597853da5765afd9f2fbb403db7ab7df25b`, `e50d561132094958f73e129aa0c01b447c0de052`). The trusted Operation execution path now carries a target locator from the native dispatch receipt into an independent verifier. That verifier uses the trusted approved-text digest/byte length, a fresh request-owned pre-dispatch AX baseline, sensitive-target checks, process/window/element identity revalidation and fresh AX read-back; evidence stores hashes/lengths rather than plaintext. Verifier source commits: `c9a91af75f8f0742c8f6b27434af4051cc186005`, `494e2dc90ed8c000fb48a8285f1bdb26eb37829b`, `1880eeea202b3d4536f781b5e275c60b981af0a1`, `89c49614e8b3795c31667a12ba5d39e5fde1a145`, `d7a7dc68dae6dc0039d1c894da9d1368c9250897`, and `e7a4786089dcca0205887ad7fa22990bddbed69e`; integration/test correction commit: `03938a6250bba3aaeac5cead0d58f1a39aab6201`. Developer-reported focused Backend validation passed **47/47** across the four modules recorded in `docs/history/VALIDATION_LOG.md`; the exact tested checkout SHA was not included in the terminal output. This does not establish live native dispatch, real UI effects or TCC. CLICK and PRESS_KEY still lack completed independent verifiers, no new Action catalogue entry is enabled, and Batch 7 remains open. Preserve `backend/data/`.


#### Batch 7 implementation increment — semantic native-input target receipts (2026-11-12)

- Source commit: `0de90668e1ae2bfaaa50788dfc096c020a40fd37`.
- The fixed-purpose Python native-input adapter now attaches an immutable, bounded semantic target locator to successful *dispatch-unverified* receipts for semantic CLICK and PRESS_KEY. The locator carries only the source observation reference, application/window/element identity, process ID/instance identity, AX role, label and AX identifier. It does not contain Provider parameters beyond the trusted resolved target, approved text, screenshot bytes or event payload.
- This is an evidence-handoff prerequisite only. It does not independently verify a postcondition, connect CLICK/PRESS_KEY to the durable Operation executor, change the descriptor catalogue, enable any Action, or prove that Quartz events changed the UI.
- Direct regression assertions were added to `backend/tests/test_computer_use_macos_native_input.py` for exact locator content and immutability. Tests were not run during implementation under Amendment C; local validation is pending.
- The default durable Action catalogue remains unchanged and closed. Live macOS dispatch, TCC attribution and end-to-end acceptance remain open.


#### Batch 7 implementation increment — Native Input receipt regression validation (2026-11-11)

- Developer-confirmed tested checkout: `d59defd7b6acbd704cfd751e0676e1dcc3770c65`; the developer supplied matching `git rev-parse HEAD` output.
- Focused local command from `backend/`: `pytest -q tests/test_computer_use_macos_native_input.py` — **23 passed, 7 subtests passed in 0.11s**.
- This closes the focused test gate for the current Native Input adapter/semantic receipt regression set only. It does not establish real Quartz/CGEvent UI effects, live TCC responsible-process attribution, durable CLICK/PRESS_KEY execution or their independent verifiers, cancellation under live dispatch, Desktop E2E or overall Batch 7 acceptance.
- TYPE_TEXT remains bounded to exact approved Operation content and non-sensitive editable semantic targets; all three Actions remain disabled in the default durable catalogue. Batch 7 remains incomplete.


#### Batch 7 implementation increment — semantic checkbox CLICK and Tab focus verification (2026-11-11)

- **Production source:** `backend/agent/computer_use/outcome_verification.py`, `observation_snapshot_registry.py`, `macos_native_input.py/.swift`, `macos_accessibility_observer.swift`, `macos_adapter.py` and `operation_action_execution.py` now enforce the bounded semantic action slice. Direct/regression coverage was added in the corresponding six Backend test modules recorded in the Validation Log.
- **CLICK restriction:** only an exact semantic AX checkbox is accepted. The native adapter requires an enabled checkbox and known canonical baseline state; the Swift helper re-reads the live AX value and requires it to match the expected baseline before dispatch. The independent verifier requires a fresh same-process/window observation, stable target identity, enabled state and a changed canonical boolean value. Unchanged state is FAILED; missing, stale or ambiguous evidence is UNKNOWN/UNVERIFIED.
- **PRESS_KEY restriction:** only Tab is accepted, and only when the baseline semantic target is enabled and focused. The independent verifier requires a fresh same-application/window/process observation with exactly one focused enabled control and a different stable AX identifier. Ambiguous focus is UNKNOWN/UNVERIFIED.
- **Durable handoff:** the immutable semantic target locator from the native dispatch receipt is forwarded into the independent verifier. Dispatch receipts themselves are not treated as success evidence.
- **Developer-reported local validation:** six focused Backend modules passed **104 tests, 1 skipped, 7 subtests passed** in two commands. Exact commands, times and evidence provenance are in `docs/history/VALIDATION_LOG.md`. The terminal output did not contain `git rev-parse HEAD`; tested checkout SHA remains unconfirmed.
- **Acceptance boundary:** focused tests only. No live Quartz/CGEvent UI effects, TCC responsible-process attribution, live cancellation/deadline or Desktop E2E is evidenced. The default durable Action catalogue remains closed; CLICK, PRESS_KEY and TYPE_TEXT are not enabled by this increment. Batch 7 remains open.

#### Batch 7 Desktop semantic interaction orchestration — focused validation (2026-11-12)

## 2026-11-12 — ADR-076 Batch 7 Desktop interaction orchestration (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Validated source checkout: `941af91b8e88fb0af905e3669a4f532befb06ace` on `main`. The developer fetched and fast-forward checked out this exact HEAD before running the focused Flutter tests.
- Developer-run command from `desktop/`: `flutter test test/native_inference_service_test.dart test/services/computer_use_operation_runner_test.dart`.
- Result: **60 tests passed**; Flutter reported `All tests passed!`.
- Covered Desktop scope: bounded semantic target-resolution prompt construction and strict response parsing; AX observation sanitization; Local-provider/model identity binding; Operation Runner support for semantic CLICK, Tab-only PRESS_KEY and sole-action TYPE_TEXT; target/action parameter binding against Backend admission receipts; fail-closed behavior for malformed, changed or mismatched target data.
- Evidence provenance: command and terminal output were supplied by the developer from the local Mac. The assistant did not execute tests. No test duration was included in the supplied output.
- Acceptance boundary: this is focused Desktop unit-test evidence only. The Backend durable Action catalogue remains closed to CLICK, PRESS_KEY and TYPE_TEXT (Launch/Focus remain the only enabled entries); therefore this Desktop integration seam does not itself make those Actions executable. Live Quartz/CGEvent effects, macOS TCC attribution, live cancellation/deadline, packaged-app behavior and full Desktop/macOS E2E remain unvalidated. Batch 7 remains incomplete.
- No formatter, analyzer, compile, build, smoke test or additional validation was run. This evidence does not imply full-suite acceptance. Preserve all local `backend/data/` artifacts.


#### Batch 7 Native Input runtime capability composition — focused Backend validation (2026-11-12)

- MacOSNativeInputAdapter declares adapter identity macos.native-input, capability ui.native.input and risk class medium.
- OperationActionExecutionUseCase accepts the trusted native-input dependency and supplies it to runtime binding composition. AgentContainer injects its trusted adapter and the configured descriptor catalogue.
- The runtime registry validates the adapter's required operation dispatch methods before composing its declared capability/risk. Engine cancellation remains sourced from the Engine, and Engine policy authorization remains a separate mandatory decision. A runtime binding is not an authorization grant.
- Developer-reported local validation on exact checkout 25a4b8e64eee90e52be59bc7e2c7a4963d13a59d: 38 passed, 5 subtests passed in 0.25s across the runtime, Operation Action execution and AgentContainer composition suites. See docs/history/VALIDATION_LOG.md for the exact command and evidence.
- The final regression correction only changes a test assertion to inspect the adapter's actual _resolver dependency slot; production source was unchanged by that fix.
- The default durable Action catalogue remains Launch/Focus only. CLICK, PRESS_KEY and TYPE_TEXT remain disabled. No live Quartz/CGEvent, TCC, live cancellation/deadline or Desktop/macOS E2E acceptance is established. Batch 7 remains open.
- This is a docs-only synchronization commit; no tests or validation commands were run for it.


### Amendment — ADR-076 Batch 7 candidate-only Visual CLICK AX binding (2026-11-12)

**Implementation commit:** `f69b7bd1308986b9de760019d989fa025dcb70b0`.  
**Focused regression correction:** `a719858316eb0ae26cab535fc770d143f76a61c6`.  
**Status:** candidate implementation and focused Backend regression PASS; production Action remains disabled; Batch 7 OPEN.

- Visual CLICK uses a separate candidate descriptor catalogue and the `visual_semantic_action_target_v1` strategy. It binds the visual evidence reference, AX observation reference, application/process identity, native/AX window identity and image pixel coordinates.
- The Backend resolver requires an exact, fresh AX snapshot and exactly one stable, enabled `AXCheckBox` with the expected label, identifier and baseline boolean value. The native helper revalidates the frontmost process/window and performs AX hit-testing at the mapped pixel; its receipt must identify the same checkbox.
- The helper receipt is not success evidence. The existing independent semantic AX verifier performs a fresh post-dispatch observation and requires the checkbox value to toggle. Missing or malformed post-dispatch identity is uncertain and must not trigger replay.
- Visual candidate dispatch is routed only through the dedicated native visual method. It is not a semantic-click or engine fallback. The default durable Action catalogue is unchanged: Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled.
- **Geometry-binding follow-up:** candidate visual CLICK now requires a typed `visual_point` plan that digest-binds the exact native/AX window, image dimensions, capture-time window frame, pixel coordinate, and expected checkbox role/label/identifier. Admission requires the Action locator to match those approved fields; fresh Operation-owned evidence and AX observation must match the same geometry, and the fixed-purpose helper rechecks the live window before dispatch and requires the hit-tested AX identity to match. The existing independent AX checkbox read-back remains the success verifier. This resolves the prior capture-frame binding gap in source/tests only; it does not establish live Quartz/CGEvent or TCC acceptance.
- DOUBLE_CLICK, SCROLL, DRAG, and HOTKEY remain unsupported and absent from both candidate descriptor catalogues because this increment has no complete independent, action-specific outcome verifier for them. The production catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled.
- Developer-reported local regression validation on the synchronized source/test checkout: the eight-module command in `docs/history/VALIDATION_LOG.md` passed **139 tests and 38 subtests in 0.33s**. This is focused Backend test evidence only; no live Quartz/CGEvent, TCC attribution, live cancellation/deadline, packaged-app or Desktop/macOS E2E evidence is established.
- The follow-up test-only correction aligns the request-id cancellation regression fixture with the trusted action boundary by using Launch rather than constructing a CLICK request without trusted context. Production source was not changed by that correction.
- No process-wide gate or `backend/data/` modification was introduced.


## ADR-079 — Vision-Enabled, Approval-Bound Computer Use

**Date:** 2026-11-12
**Status:** HISTORICAL / SUPERSEDED AS CURRENT COMPUTER USE AUTHORITY BY ADR-080; Vision privacy and security requirements consolidated into ADR-080
**Supersedes:** ADR-076 v1's prohibition on remote Provider visual disclosure, and its text-only Operation proposal boundary, only as explicitly amended below. All unrelated ADR-076/ADR-077 controls remain binding.

### Context

The product goal is a closed-loop Computer Use experience: the selected model proposes a bounded Operation, the user reviews and approves it once, the Desktop observes the approved application, and the Backend admits, dispatches and independently verifies each Action. Local visual capture and Provider image input are separate privacy boundaries. Existing Provider runtime interfaces are text-only; a declared capability label alone does not prove that an image transport exists.

### Decision

1. A model may propose an immutable, bounded Operation. Natural-language regular expressions are not an execution authorization mechanism. The exact Operation, target, Action sequence, content, and any requested image disclosure must be shown before the user's one-time approval. Every interactive Action carries an ordered, exact semantic target selector in the canonical Operation envelope; the Desktop displays it and the Backend requires the freshly observed AX control to match it before admission/dispatch. The selector is included in the Operation digest. Approval binds to the canonical Operation digest; any changed scope, target, content, destination, or Action sequence requires a new approval.
2. The only approved runtime target for this implementation is one explicitly identified macOS application and its unique visible window. Actions are admitted only from a Backend-owned, versioned catalogue and are independently target-revalidated and outcome-verified. Unknown outcomes are non-replayable.
3. Supported Action families may include application launch/focus, semantic or screenshot-bound click, exact approved text entry, allowlisted keys/hotkeys, bounded double-click, scroll and drag. Coordinates must be derived from a fresh, request-owned observation bound to the exact window and capture-time geometry; unrestricted desktop coordinates, arbitrary CGEvent payloads, shell/AppleScript execution, and unbounded key combinations are prohibited.
4. Native capture is one-shot and local to the exact approved visible application window. Capture requires both the user's Operation-scoped consent and the Runner's Screen Recording TCC grant. Bytes are bounded, short-lived, and never written to ordinary logs, conversation history or telemetry.
5. Image processing is a distinct, default-denied consent from local capture. Local inference consent binds to the exact original Local Provider/model; API Provider disclosure consent binds to the exact remote Provider, model, protocol, and HTTPS endpoint fingerprint at approval time. Any destination change invalidates that consent before evidence is read or sent. In either case, image bytes may be sent only through a trusted typed image-input adapter that affirmatively declares that exact model's image-input capability. No inferred capability, fan-out, fallback, WebView injection, or opaque payload reference is accepted as image transport. Unsupported Providers/models fail closed.
6. User approval does not grant macOS TCC permission; TCC permission does not imply user intent or Provider disclosure consent. The existing local Desktop authentication, durable Operation digest, request/action fencing, deadline/cancellation, trusted ActionExecutor path, evidence persistence and independent terminal verification remain mandatory.
7. Release is gated on local Backend/Desktop regression tests and live Debug macOS acceptance for actual image delivery destination, screen-content privacy, native UI effects, cancellation/deadline, TCC attribution and end-to-end observe/act/verify. No Action is enabled in the production catalogue before its complete acceptance gate passes.

### Consequences

- The Operation contract and approval UI need separate local-model processing and remote Provider-disclosure consents, each bound to the exact selected Provider/model; local capture consent alone is insufficient.
- The approved implementation scope is configured API and Local model adapters; WebView providers remain text-only and are not automated for image upload. Typed, HTTPS-only text/image adapters and a request-bound Chat path support allowlisted OpenAI Chat Completions, Anthropic Messages, and Gemini GenerateContent models. API target resolution may use the approved model with fresh AX text and the Operation prompt without sending a screenshot; image disclosure additionally requires separate Desktop consent bound to the exact API Provider/model/protocol/endpoint, and screenshot evidence remains Operation-owned. Other API protocols/models and non-Ollama local vision runtimes remain unsupported. Existing text-only HTTP and native inference implementations must not receive image bytes until a matching typed adapter is implemented and tested.
- Action descriptor, policy, native macOS input, semantic target resolution, visual geometry binding and independent verifiers must be extended together. Candidate descriptors are not production authorization.
- Historical note: ADR-076 was the base Operation, evidence, approval, cancellation and verification contract at the time. ADR-080 and the unified Session Contract now consolidate the applicable Computer Use rules; this ADR remains historical evidence for the Vision decision.
### Implementation progress — 2026-11-13

- **Local Ollama Vision final image-egress fence — source implemented; focused Backend validation PASS (developer-reported):** source commit `08dfb483dc2b967d2f68e4d6922775a544041af2` adds Operation/request/deadline/consent/evidence revalidation before local visual evidence access and a mandatory callback after Ollama model capability discovery, immediately before the image-bearing generation POST. The callback revalidates the exact Operation scope and visual evidence metadata; image requests without an authorization callback fail closed.
- **Developer-run focused commands on exact checkout `a8aebc45bcfe6c0a6a7a3a0d5389884f3927df81`:** `pytest -q backend/tests/test_native_inference_api.py` — **45 passed, 18 subtests passed**; `pytest -q backend/tests/test_ollama_inference.py` — **7 passed, 3 subtests passed**. The test-only correction commit `a8aebc45bcfe6c0a6a7a3a0d5389884f3927df81` updates the cancellation regression to expect rejection before a second metadata read.
- This closes only the focused Local Ollama Backend lifecycle/final-egress regression slice. It does not prove live Ollama image delivery, macOS capture/TCC attribution, Desktop E2E, remote API image disclosure or full ADR-079 acceptance. ADR-079 remains **IMPLEMENTATION IN PROGRESS**; no production Action is enabled. Exact evidence and limits: `docs/history/VALIDATION_LOG.md`.


- **API Vision Request lifecycle and deadline fencing — source implemented; focused Backend validation PASS (developer-reported):** the active RequestState fence from commits `53b33ef87fe0e69e5c397a4c6458646b24a09697` and `a9e14a980ec4964171d722675c4bc99b298aaeed` is retained. Follow-up source commit `3c2e38e780b528d776475879b71c8a941e3595ca` rejects malformed/expired Operation deadlines before Provider lookup or visual-evidence access, revalidates RequestState before evidence access and immediately before remote disclosure, and re-reads durable Operation identity/status/deadline before typed API Vision invocation. Test commit `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1` adds expired-deadline, cancellation-race and positive exact-destination regressions.
- Developer-run command: `pytest -q backend/tests/test_computer_use_operation_api.py` — **20 passed, 6 subtests passed in 0.49s**.
- The developer's branch status was `main...origin/main`; the supplied output omitted `git rev-parse HEAD`, so the exact local tested SHA is not independently established. The remote `main` source/test head is `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1`.
- This closes the focused API lifecycle/deadline/cancellation-fence regression slice only. Local-model image delivery, full Backend/Desktop regression, live API destination/privacy, Debug macOS/TCC attribution, native UI effects, and end-to-end observe/act/verify acceptance remain open. No production Action is enabled; `backend/data/` remains untouched.

- **API Vision Request lifecycle fence — source implemented and focused local validation PASS (developer-reported):** commit `53b33ef87fe0e69e5c397a4c6458646b24a09697` requires the associated RequestState to remain exactly `awaiting_computer_use` before API Vision inference proceeds. This check is applied before Provider lookup and before visual-evidence metadata or image bytes are accessed.
- Regression commit `a9e14a980ec4964171d722675c4bc99b298aaeed` covers inactive states `created`, `queued`, `running`, `completed`, `failed` and `cancelled`, and asserts no Provider lookup, evidence access or image inference occurs.
- Developer-supplied local result: `pytest -q backend/tests/test_computer_use_operation_api.py` — **17 passed, 6 subtests passed in 0.52s**. The terminal output did not include a post-test checkout SHA; this evidence is recorded as developer-reported.
- This closes only the focused API lifecycle-guard regression slice. Full Backend/Desktop regression, actual image-delivery destination and privacy acceptance, live Debug macOS/TCC, native UI effects, cancellation/deadline and end-to-end observe/act/verify acceptance remain required by ADR-079. No production Action is enabled by this increment; no `backend/data/` file was changed.


- **Desktop one-shot visual acquisition ledger — source implemented; focused Flutter validation PASS (developer-reported):** commits `e88ab8faa454940c18c323848a8762d27273d8f2`, `408427f5d9db6de126ec2a90ad8b089810c58eac`, `7f6937b9d617beb22e155f91fea522f627394bcc` and test-fixture correction `01be8d329ea62c0d97d9387b130f7c937a00d61a` add an Operation-keyed capture-attempt ledger and connect it to semantic target resolution and final observation. It prevents a second capture attempt for the same Operation, retains only the opaque Backend evidence reference, rejects conflicting references and clears state at terminal cleanup. Semantic target-resolution capture is guarded by the Operation deadline.
- **Developer-run focused command on exact checkout `01be8d329ea62c0d97d9387b130f7c937a00d61a`:** from `desktop/`, `flutter test test/services/computer_use_visual_capture_ledger_test.dart` — **5 tests passed**.
- This closes only the focused ledger unit-test slice. Live ScreenCaptureKit capture, TCC responsible-process attribution, cancellation during capture, packaged-app behavior, full Desktop/macOS E2E, API/Local live image delivery and overall ADR-079 acceptance remain open. ADR-079 remains **IMPLEMENTATION IN PROGRESS**; no production Action is enabled. Exact evidence and limitations: `docs/history/VALIDATION_LOG.md`.




## ADR-080 — Task-Level Computer Use Session and Unified Provider Tool Contract

**Date:** 2026-11-13  
**Status:** ACCEPTED BY PRODUCT OWNER — CU-A source implementation complete; CU-E code implementation complete for its fixed single-batch scope. CU-B includes exact-model OpenAI/Ollama capability discovery and production turn composition; CU-D has a narrow trusted propose_operation consumer that persists pending approval only. CU-E implements both verified terminal Operation feedback and explicit ApprovalDecided(rejected) feedback, same-Request and exact Provider/Model continuation, atomic Request-fenced feedback claims, bounded data-only projection, and the applicable fixed-scope lifecycle/recovery paths. CU-E tests and validation were NOT RUN; no PASS or correctness claim is made. **CU-G Provider Capability Matrix source and focused local validation are complete (31 tests passed, targeted Ruff and compileall clean); live API/Ollama/WebView acceptance remains OPEN** and is tracked in `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md`. The production Tool Registry remains closed to reviewed schemas only, and full ADR-080 end-to-end plus operational macOS/TCC acceptance are not claimed.  
**Canonical contract:** [COMPUTER_USE_SESSION_CONTRACT.md](protocols/COMPUTER_USE_SESSION_CONTRACT.md) — sole normative Computer Use contract  
**Architecture overview:** [COMPUTER_USE_ARCHITECTURE.md](computer-use/COMPUTER_USE_ARCHITECTURE.md)  
**Supersedes:** ADR-076 and ADR-079 as the current normative Computer Use authority. Their historical decisions, security controls and implementation evidence are retained and consolidated here and in the canonical contract. This does not supersede unrelated decisions outside Computer Use.

### Context

The existing implementation has a durable, bounded Operation lifecycle, Backend-owned Action admission, explicit approval, deadline/cancellation fencing, evidence persistence and independent terminal verification. It also has Desktop AX/visual observation components and typed Local/API Vision adapters.

However, the product Task lifecycle does not yet expose one generic Provider Tool Interface or a durable Task-level Session that coordinates repeated observe → propose → approve → execute → verify → feedback → replan cycles.

The existing `POST /api/v1/computer-use/sessions` endpoint is a Request-bound ingress/bootstrap path. It registers request identity and returns an initial `created` state; it is not a durable Task-level Session Orchestrator, does not own iteration history, does not route generic Provider Tool Calls and does not implement replanning.

The Task API's `computer_use_enabled` flag and single-Provider validation do not themselves create Tool integration. The inspected ProviderBridge execution path remains text-oriented. The durable production Action catalogue currently enables only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; candidate interaction descriptors are not production authorization.

### Decision

1. **One durable Task-level Session:** Every Computer Use-enabled Task is coordinated by a Backend-owned Session bound to exactly one Request, Conversation, Provider/Model fingerprint, effective policy and Workspace identity where applicable. Session lifetime cannot exceed Request deadline.
2. **Unified Provider Tool Interface:** Local and supported API Provider adapters receive a versioned, typed, allowlisted Tool surface. Tool calls are correlated to Session, iteration and Provider interaction. A Provider never chooses or instantiates an OS adapter.
3. **Session and Operation are distinct:** Session coordinates the full Task and may contain multiple sequential Operations and Workspace Actions. A Computer Use Operation remains immutable, bounded, digest-bound and scoped to one Application Target.
4. **No Task-wide approval:** Every UI-mutating Operation requires its own explicit user approval. Session approval, blanket consent and automatic scope expansion are prohibited. Each constituent Action still passes Backend admission, policy, target revalidation, deadline/cancellation, idempotency and independent verification.
5. **Closed-loop feedback:** Trusted Operation results and Evidence are routed back to the same Session and original Provider fingerprint. Provider may replan only after the prior Tool/Operation outcome is resolved. Unknown side effects require reconciliation and are never automatically replayed.
6. **Separate execution ownership:** Computer Use Agent owns visible UI observation and interaction. Local Agent owns Workspace inspection/mutation and test execution through Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace. Provider has no direct OS or filesystem authority.
7. **Observation and Vision controls:** AX observation, Visual Capture and Image Processing/Disclosure are separate boundaries. Visual Capture requires operation-scoped user consent and macOS Screen Recording TCC. Image processing is default-deny and requires exact local model or API Provider/model/protocol/HTTPS endpoint binding plus a typed image adapter. WebView Providers remain text-only. No fan-out, fallback or WebView injection.
8. **Capability is implementation-derived:** Provider tools and Action availability are determined by trusted Backend catalogues and adapter capability checks, not enum values, candidate descriptors, model output or documentation. No new Action is enabled by this ADR.
9. **Durable state and recovery:** Session state and iteration events are persisted with monotonic revisions. Idempotency keys prevent duplicate Tool dispatch. Cancellation/deadline fences prevent late continuations. Interrupted operations with uncertain outcomes enter reconciliation; they are not replayed.
10. **Bounded resources:** Each Session has finite, Backend-owned limits for lifetime, iterations, Tool Calls, Operations, evidence/payload size and concurrency. Provider cannot raise these limits.
11. **Sequential cross-application tasks:** A Task may use multiple applications through separate Operations. Each Operation remains bound to one application and its uniquely identified visible window; cross-application Operations are prohibited.
12. **Single normative contract:** All current Computer Use protocol rules are maintained in `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`. Architecture overview, UI notes, TCC acceptance and validation records may describe or prove behavior but cannot define competing contracts. Retired standalone contracts are removed after their relevant technical content is consolidated.
13. **Durable Provider interaction correlation:** A newly created Session snapshot MUST persist at most one active `provider_interaction_id`, bound to its active `iteration_id`. ProviderInteractionCompleted and ToolCall lifecycle events MUST match the exact active interaction and iteration; an interaction cannot complete while a Tool Call remains active, and an iteration cannot complete while either remains active. Existing snapshots/event ledgers without this optional field remain replayable under their legacy Tool Call payload shape. This state-machine primitive does not authorize Tool dispatch or capability activation.

### ADR-080 Amendment — Provider capability discovery declaration and proof boundary (2026-11-30; APPROVED BY PRODUCT OWNER)

**Context:** The existing CU-B handshake accepts a versioned untrusted capability declaration, but the repository has no concrete OpenAI/Ollama discovery adapters. The two supported wire protocols do not provide a common, authoritative model-capability metadata endpoint. In particular, API-level acceptance of a `tools` field or a model metadata response is not proof that the selected model will produce a valid Tool Call.

**Decision:**

1. OpenAI Chat Completions and Ollama Chat discovery adapters MUST be explicit, versioned Backend implementations selected only through the closed adapter-pair registry and the exact Session-bound Provider configuration.
2. The initial discovery input is an optional, model-keyed Provider configuration declaration named `computer_use_tool_capabilities`. Its value for the exact configured model MUST use the existing v1 envelope: `{"schema_version":"1.0","tools":[{"name":"…","schema_version":"1.0"}]}`. No wildcard model key, model-name inference, generic Provider specialty, or implicit default is permitted.
3. This configuration declaration is advisory and MUST be parsed as untrusted capability data. It can only narrow the Backend trusted adapter profile and closed Tool Schema Registry; it cannot add a Tool, alter a schema, select an adapter, change a destination, or grant execution authority. Missing, malformed, duplicate, stale, or mismatched declarations yield no advertised Tools or fail closed according to the canonical parser contract.
4. This initial discovery step is local configuration inspection only. It MUST NOT make an extra Provider/network request, incur model inference cost, transmit user content, or claim to verify model behavior. No universal OpenAI model-list or Ollama model-show response is treated as proof of Tool Calling support.
5. Actual protocol acceptance is observed only when the normal, Session-bound Tool-enabled request is sent and a response is strictly decoded. A valid Tool Call is still untrusted and must pass Request-fenced durable admission. Transport rejection, malformed response, or unsupported model behavior fails closed; no fallback Provider is permitted.
6. Capability leases remain descriptive, short-lived and bound to exact Session ID/revision, Request, Conversation, Provider, Model, fingerprint and adapter. Any Session revision/destination change requires a fresh negotiation. Provider I/O MUST remain outside Request/Session locks.
7. This amendment does not add Tool handlers, dispatch, Operations, Actions, Workspace access, feedback/replanning, or new production Action authority. An admitted Tool Call is not execution. Request/interaction lifecycle must not report successful Task completion while an admitted Tool Call remains unresolved.
8. Concrete discovery adapters and production composition are enabled only for the exact reviewed OpenAI Chat Completions v1 and Ollama Chat v1 transport pairs. WebView and other runtimes remain text-only/unsupported for this path.

**Consequences:** Capability discovery is a bounded, fail-closed advertisement step, not a model capability guarantee. Runtime Tool-call decoding and admission remain separate enforcement boundaries. Discovery adapters and RequestWorker/ProviderBridge source composition are implemented; CU-B remains partial because the production Tool Registry is empty, no trusted Tool dispatch consumer exists, and closed-loop feedback/replanning remain later work.

### Consequences

- The product architecture becomes Task-oriented without weakening Operation-level approval and execution fencing.
- CU-A through CU-H are required before the full closed-loop product capability can be claimed.
- Existing Request-bound ingress, Operation approval, Action ledger, Desktop capture and Vision adapters remain reusable components; they are not misrepresented as the complete Session implementation.
- Existing legacy and candidate paths must be explicitly mapped to the unified Tool boundary; no compatibility path may bypass the canonical Backend execution authority.
- The production durable Action catalogue remains Launch/Focus only until each additional Action completes its complete implementation and acceptance gate.
- ADR-076 and ADR-079 remain historical records; their security/privacy constraints continue only as consolidated by this ADR and the canonical Session contract. No unrelated ADR decision is silently deleted.
- This is the accepted architecture decision; implementation progress is tracked in CU-A. Task admission, Request/Session lifecycle reconciliation, Action-level Launch/Focus outcome reconciliation, read-only Operation terminal recovery, Operation-to-Session CAS reconciliation and immutable identity fences have developer-reported focused/full Backend validation recorded in the Validation Log. The Session completion API now rejects client-asserted completion and preserves Request/Approval/Operation/Evidence state, with focused API regression validation. This is only a fail-closed boundary: Backend-owned Task completion attestation, independently verified Task postconditions, Desktop cancellation/rejection/failure lifecycle adaptation, concrete Provider adapter bindings, generic Tool-call admission/dispatch, Provider feedback/replanning, live macOS/TCC and E2E acceptance remain open. CU-A source implementation is complete but validation/operational acceptance is pending. CU-B's adapter handshake primitive is source-implemented; local validation and TaskRunner integration remain pending.

### CU-B-02 implementation note — trusted Tool Schema Registry (2026-11-14)

- Source implementation adds an immutable, Backend-composed closed registry for reviewed Tool definitions and a bounded strict JSON-schema subset. Unknown Tool names and invalid arguments fail closed.
- The registry is a validation and schema-projection boundary only. Its default instance contains no definitions; the logical Tool names listed in the Session Contract are not thereby enabled. Each Tool still requires an individually reviewed schema, capability requirements, trusted handler, policy checks and execution lifecycle.
- Developer-reported focused local Mac validation on checkout `aad78d626621f5c853193541644db710c104d26f`: `pytest -q backend/tests/test_provider_tool_registry.py` — **13 passed, 15 subtests passed in 0.09s**. Exact checkout matched `origin/main`; full Backend suite and live macOS/TCC were not run.

### CU-B-03 implementation note — Provider Tool Capability Negotiation (2026-11-14)

- Source/test implementation adds a trusted adapter capability profile bound to exact Provider, Model and Provider fingerprint, strict untrusted Provider declaration parsing, and deterministic intersection with the trusted Tool Schema Registry.
- Provider claims cannot expand trusted adapter support. Unknown Tools are unsupported; schema mismatches are not advertised; trusted profile/Registry disagreement and destination mismatch fail closed.
- Negotiation output is advertisement metadata only. It does not authorize Tool Calls, Operations, Actions, OS execution or Workspace access.
- Source/test commits: `b70ef98494969836990f6743a7e995f356c19b8a`, `3ccb43a5bf12aa2ff8e0abc44a48e801b4168946`. Developer-reported focused local Mac validation on checkout `59d83f4c69f4a2a679db726dfbf2c8931a23884b`: capability, registry and envelope regression modules — **38 passed, 60 subtests passed in 0.11s**. Full Backend suite and live macOS/TCC were not run.

### CU-B-04 implementation note — Session-bound Provider Tool adapter handshake (2026-11-30)

- Added a typed capability-discovery-only Provider Tool adapter Protocol and a fail-closed handshake coordinator in `backend/agent/computer_use/provider_tool_adapter.py`.
- The handshake binds the trusted adapter/profile to the Session's exact Provider ID, Model ID and provider fingerprint; rejects terminal, cancelled and expired Sessions; parses Provider claims as untrusted data; intersects them with the trusted profile and closed Registry; and returns capabilities bound to the Session ID and revision. Consumers must re-check the live Session revision before reuse.
- The adapter interface intentionally exposes no Tool invocation method. This batch creates no Tool-call admission, dispatch, Operation, Action or Workspace authority. Concrete provider-specific adapters and TaskRunner integration remain open.
- Source commits: `f779ed1713a4cb963f24b92109fc7a2359730e25`, `072dc6f3bbeb27f23148063e29c279815e2f83be`, `685bafd47720c13e314a090da0055e628bd47e7e`. Regression commits: `c349fff45389e05297f0a59e2ce8e35fe2618f28`, `5ce82799a8ecb35bd7df743afa1c884db6973609`, `cee64e78d9eb6d713cdd8a486e31102dd93e74ed`.
- Local focused tests, Ruff/format and compile validation have not been run; no PASS is claimed. No real Provider handshake, Computer Use operation or E2E was executed.


### CU-B-07 implementation note — Provider Tool request schema projection (2026-11-30)

- Added `backend/agent/computer_use/provider_tool_request_adapter.py` with OpenAI Chat Completions and Ollama Chat function-tool declaration projection.
- Projection is bound to the Session capability lease adapter ID and includes only canonically ordered negotiated names that resolve in the closed trusted Registry. Unsupported schema versions, unknown names and adapter mismatches fail closed; returned schema objects are defensive copies.
- This does not perform provider capability discovery, transport, TaskRunner wiring, Tool admission/dispatch or execution. ProviderBridge remains text-oriented.
- Regression source: `backend/tests/test_provider_tool_request_adapter.py`. No tests, lint, formatter, compile or live Provider operation were run by request; validation remains NOT RUN.
- Source commit: `05863897fba39ce8adbe0417245833d41963572a`.

### CU-B-05 implementation note — Request-bound Provider Tool admission (2026-11-30)

- Added `RequestStateManager.run_computer_use_tool_admission` and serialized ordinary Request status transitions with the same cancellation/admission lock. The lock is held while Request status, deadline and exact Request/Session identity are checked and the durable Session admission callback runs; terminal cleanup remains outside the lock.
- Added `ProviderToolRequestAdmissionService` to compose that Request fence with the existing Session-bound capability lease and CAS-based `ToolCallAdmitted` event.
- Regression source covers valid admission and fail-closed terminal/cancelled Request and identity-drift cases. No tests, formatter, static analysis or compilation were run by request; no PASS is claimed.
- This remains admission-only. Concrete Provider-specific adapters, TaskRunner response wiring and trusted Tool dispatch remain open.
- Commits: `d3ae2ada23baae2b2d8fad055bfeade715c2d778`, `442a540869d7f02f3701d9ea6700d10421768c56`, `1da0245e3943364837854377e2c493d7f090fee6`, `c403743e4750ea3a021c3cad59129735b92470e7`.

### CU-B-06 implementation note — Provider response decoding and admission ingress (2026-11-30)

- Added strict OpenAI Chat Completions and Ollama Chat wire decoders. Provider-selected call IDs are mapped to Backend-owned opaque IDs; idempotency is Backend-canonical and bound to Session/iteration/interaction. Ollama responses without a Provider call ID use a deterministic argument digest for replay identity.
- Duplicate JSON keys, malformed/non-object arguments, unsupported envelopes and multiple parallel Tool calls are rejected. The current Session contract permits one active Tool Call per interaction.
- Added an admission-only ingress that requires the response decoder ID to match the Session-bound capability lease and delegates to Request-bound admission. No Tool invocation, Operation creation, Action authorization or Workspace access is introduced.
- TaskRunner transport/response wiring and trusted dispatch remain open. Regression source is committed, but tests/lint/format/compile were not run by request; no PASS is claimed.
- Commits: `04d189c6ab7628b771ab58868d56bfbb2994ed5b`, `535f0d266cbe83bc0ec089a2ab45709277619571`, `5d43da9ea584af0be1c01e9cd45ef891df198618`, `aaa2a83e954c74882012613e02725e0cb940007f`, `609e99fd9711c940f22034dfb657a6fe62979641`, `a0f6e38469d0c7c279dc906b6f1409d88c464eba`, `585f1dcde8f95f32f669a6924dfbce5c046f3452`, `86c4f8173ebbc45a6bd54d018f2f7710111f6201`.

### CU-B-08 implementation note — RequestWorker Provider-turn lifecycle integration (2026-11-30)

- Added `ProviderToolInteractionHandle` and atomic `begin_request_interaction` / `complete_request_interaction` operations. Each operation runs under the parent Request cancellation/deadline/identity fence and persists the Session transition events through SessionStore CAS.
- Production `RequestWorker` now requires the lifecycle service for Computer Use-enabled Requests, begins the Provider interaction before invoking the existing ExecutionEngine/ProviderBridge path, and completes the exact interaction/iteration after a response returns. Missing lifecycle composition fails closed before Provider dispatch.
- AgentContainer composes the lifecycle service using its canonical RequestStateManager and ComputerUseSessionStore. Regression source covers the lifecycle sequence and RequestWorker integration.
- This does not yet send negotiated Tool declarations to Provider transport or connect raw Provider responses to `ProviderToolResponseIngress`. ProviderBridge remains text-oriented; Tool dispatch, Operation creation, Action authorization and Workspace access remain out of scope.
- Validation: NOT RUN by explicit request; no PASS is claimed.
- Source + regression commit: `8023587f3f6dbb9d58d7a73c2d01f16d5a0383a0`.

### CU-B-11 implementation note — exact-model configured discovery adapters (2026-11-30)

- Added `provider_tool_discovery_adapters.py` with concrete `OpenAIChatCompletionsToolDiscoveryAdapter` and `OllamaChatToolDiscoveryAdapter` implementations for the exact reviewed adapter IDs.
- Discovery receives both Provider ID and Model ID, verifies the exact enabled Provider definition, exact selected adapter and unambiguous configured model, then reads only the exact model key from optional `computer_use_tool_capabilities`. Missing declarations return an empty v1 envelope; wildcard/fallback model lookup is not performed. The returned declaration is still parsed as untrusted data by the existing handshake and can only narrow the trusted profile/closed Registry.
- The adapters perform local configuration inspection only; they make no network request or inference and do not claim to prove model behavior. Actual Tool-call wire acceptance remains observable only through the normal Tool-enabled response decoder and Request-fenced admission.
- Regression source was added to `backend/tests/test_provider_tool_capability_negotiation.py` and the handshake fixture in `backend/tests/test_provider_tool_adapter.py` was updated for exact Provider binding.
- Production AgentContainer/RequestWorker/ExecutionEngine/ProviderBridge composition is source-implemented in CU-B-12. The production Tool Registry remains empty, so no Tool is advertised or sent. Tool dispatch, Operation/Action/Workspace authority and feedback/replanning remain out of scope. Tests, Ruff, formatting, compileall and live Provider calls were NOT RUN; no PASS is claimed.
- Source commits: `9f0530565029e46be72077d4eb9e52ed06391be6`, `fd87952eabaf99f644e5b15151f67c835e1cc5bc`. Regression commits: `6afbbc0ca18575c87bec72722b190968f20df2ae`, `3781bc04bbf96457a088fae6d752abf10145b861`, `d497afb790e6fd7dae8f44fb921c89136c06a1d1`.

### CU-B-12 implementation note — production capability lease and Provider-turn composition (2026-11-30)

- AgentContainer now composes the closed request/response adapter registry, exact-model discovery adapters, trusted capability-profile resolver, Session-bound negotiation service, durable Tool admission service and Request-fenced admission service.
- RequestWorker now requires a composed Provider Tool turn-preparation callback for Computer Use-enabled Requests. After opening the exact Session iteration/interaction, it negotiates capabilities and creates a turn context bound to the same Session/iteration/interaction. Missing composition fails closed before ExecutionEngine dispatch.
- ExecutionEngine forwards the typed context to ProviderBridge. ProviderBridge's existing dynamic HTTP path projects only the negotiated declarations, strictly decodes the matching response and passes Tool Calls to Request-fenced admission. Response-only CHAT/QUESTION routing cannot silently bypass the Tool turn.
- The production Tool Schema Registry is intentionally empty. Therefore no Tool is currently advertised or sent; a reviewed schema and trusted dispatch consumer are still required before any Tool can be enabled. This composition does not create Operation, Action or Workspace authority and does not implement feedback/replanning.
- Regression source updates cover RequestWorker turn preparation. No tests, Ruff, formatting, compileall, static/type checks or live Provider calls were run; validation is NOT RUN and no PASS is claimed.
- Source commits: `d265e5d5fde00de3b88008dc001883628ace1ebb`, `3c7a977fe0ae0fdb189d046824e2d6f35571599e`, `e131ce154c477f6f8c4860a7bc6333d6f36a5f68`. Regression commit: `166ace185b8a4387b2800de1e7b17ab811044424`.

### CU-B-13 implementation note — fail-closed handling for admitted calls without a dispatcher (2026-11-30)

- RequestWorker now recognizes the typed `ProviderToolResponseAdmission` returned through ExecutionEngine and verifies Session/iteration/interaction/Tool Call correlation plus the durable admission receipt identity.
- Because no trusted dispatcher is registered in the current CU-B composition, the exact admitted call is explicitly rejected under the owning Request fence using `ToolCallRejected`; only then are the exact Provider interaction and iteration completed.
- The Request returns `computer_use_tool_dispatch_unavailable` as a failure. The raw Provider arguments and admission object are not copied into the durable Request response. No Operation, Action, Workspace authority or execution success is created.
- Regression source covers exact active-call rejection and the RequestWorker path. Tests, Ruff, formatting, compileall, static/type checks and live Provider calls were NOT RUN; no PASS is claimed.
- Source commits: `deb73279e727ca05f5b29dc57cac58814c012401`, `e7b17d69cf70c73622ab00d4dbc73b80aaae985b`, `c7b25485f5d57b8f57ca08cf853d45f8c029cc29`, `c7b7f951aec8b9d6a7c831986a564fb9e9f43d8c`. Regression commit: `e5d4056360415e3a22cecf673754dfedc9392858`.

### Implementation plan

- CU-A — Session Domain, identity, state machine, durable store and event ledger.
- CU-B — Provider Tool Interface and capability negotiation.
- CU-C — AX/Visual Observation integration and consent.
- CU-D — Operation Coordinator.
- CU-E — Feedback routing and replanning.
- CU-F — Local Agent / Workspace integration.
- CU-G — Local/API/WebView Provider capability matrix.
- CU-H — Task-level end-to-end, cancellation, recovery, privacy and platform acceptance.

The detailed schemas, invariants, lifecycle, error model and acceptance criteria are normative only in the canonical Session Contract. Provider interaction correlation state is source-implemented with regression tests; local validation is pending.

### ADR-080 amendment — Desktop-triggered Backend Task completion verification (2026-11-14)

18. **The local Desktop completion route is a verification trigger, not a completion authority.** An authenticated POST /api/v1/computer-use/sessions/{request_id}/complete may ask Backend to evaluate a Task, but its call, model completion signal, natural-language result and any Desktop-supplied value are never evidence. Backend first binds the Request, Conversation and durable Session, and accepts the trigger only while the parent Request is awaiting_computer_use. It then performs fresh Backend-owned postcondition Evidence capture and independent verification outside the Request cancellation lock, persisting the immutable attestation. Only a prepared attestation may be handed to RequestStateManager.set_response(..., completion_prepared=True), whose existing serialized completion guard commits SessionCompleted and the terminal Request transition. If criteria are absent, capture/verification fails, identity/revision drifts, or cancellation wins, the route returns a non-success result and does not claim Task completion; unverified evidence leaves the Request open for further work. This route does not accept client Evidence references and does not create or relax postconditions. It is a local authenticated trigger, not a public or caller-authorized completion endpoint.

19. **The trigger response reflects the durable Request result, not the setter's boolean alone.** After requesting the serialized completion commit, Backend re-reads RequestState and returns success only when the persisted parent Request is actually completed. A failed finalizer/Session CAS that causes RequestStateManager to terminalize as failed must never be projected to Desktop as successful completion.


### ADR-080 implementation note — completion Request/Session identity fence (2026-11-15)

**Focused validation update (2026-11-15):** developer-reported local Backend test result is **71 passed, 12 subtests passed in 0.62s** for the seven-file completion/attestation/Request-guard suite. This confirms focused regression coverage only; it does not close CU-A acceptance or authorize CU-B. Live macOS/TCC and end-to-end evidence remain open.


- The Task completion finalizer now validates the Request's immutable Conversation, Provider ID, Computer Use Provider ID, Model ID and Provider fingerprint against the durable Session before capture, after capture and before commit.
- SessionStore repeats the same binding check under the Request completion guard and Session-store lock immediately before attestation-backed `SessionCompleted` CAS persistence. This closes Request identity drift between evidence preparation and terminal commit.
- Source commits: `980727c187605d8a46215ee979e6fc1526da82d5`, `f095976f552f579cc80acf2710787ebc3a8a387f`; regression tests: `5b408e182c850eae26f6346225dfa4cf8ba64975`.
- Local focused validation is pending. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 CU-A Task postcondition evidence provenance and process-instance binding

- Corrected Task completion evidence capture to use the trusted read-only Swift Accessibility helper instead of the osascript / System Events process query. The helper requires Accessibility trust, resolves the exact bundle ID, reads the AX application role, and for application_focused cross-checks NSWorkspace.frontmostApplication with the target application's AX focused window. It does not activate or focus the target.
- Capture now emits a versioned schema_version=1 observation and binds PID and launch-date-derived process-instance identity, re-resolves the bundle ID after observation, and fails closed if the process instance changes. The independent Task verifier requires the exact process-instance field in the persisted evidence.
- The public evidence provenance remains macos.accessibility / ui.accessibility, now aligned with the actual capture mechanism. Operation-level System Events paths are unchanged.
- Source commits: Swift helper a6da902751c849a812267c8c412552dc6436ec1e, Python observer 3a80209b97a8d287f6da51c607f61b519980c6bf, adapter d1bb727f36f0b23781d1d313e69396a176504890 and strict validation 1c233de5fd6ff2a5196072292c117e7c89e5def1, evidence capture/verifier b2d60900a40b6ce7af9f40ce9de9e32a2fb94f80 and 17d504c4ea7ee65be6d66fbb57aedb5297831799; regression commits are recorded in the Validation Log.
- Local validation pending: focused Backend pytest modules, Swift helper type-check and compileall must be run on the developer Mac. No test/build PASS is claimed. Live helper TCC responsible-process attribution and Desktop/macOS E2E remain open. CU-A remains PARTIAL; CU-B remains BLOCKED.
### CU-A implementation note — bounded Desktop Session prompt context (2026-11-15)
- Source/test commits: `0342c650eae0ed37399484db7595b4675e5daa67`, `3d7fedcb38ca0e745df457edb55bbf0c91602cf3`, `4f5d4ad203cd4e93d027cff2d65db387a796a093`, `8335cd7ba55de7b90bd3ebf237a7ce04184a3402`.

- Desktop's original-prompt continuation context is now held in a shared bounded registry (default 32 entries) for both Local and API Provider paths. Confirmed parent Task cancellation removes the exact Request entry; cancelling one Operation preserves the parent Session context.
- Three focused Flutter regressions cover capacity/eviction, refresh/removal and invalid input. Local Flutter validation is pending. This does not change Backend authority, Tool capability, Operation approval or native execution scope. CU-A remains PARTIAL; CU-B remains BLOCKED.

### ADR-080 amendment — Desktop active Session prompt-capacity fence (2026-11-15)

**Status:** SOURCE + REGRESSION COMMITTED — LOCAL VALIDATION PENDING

#### Context

Desktop retains the original User prompt in memory so later approved Operations can continue within the same parent Request/Session. The registry is bounded to 32 entries and is shared by Local and API Provider paths. FIFO eviction at capacity could silently discard the prompt of a still-active Session, making later continuation unavailable even though the Backend Session remained non-terminal.

#### Decision

1. The Desktop prompt registry MUST reject a new Request context when all 32 slots are occupied; it MUST NOT evict another Request's retained context.
2. Updating an existing Request entry remains allowed and does not consume another slot.
3. Both Local and API Provider entry points MUST check the registry result before persisting or starting the new Task/Session. Capacity refusal is surfaced to the user and leaves existing Sessions untouched.
4. Exact Request cleanup frees its slot. This cache remains volatile Desktop continuation context; it is not a Backend lifecycle authority, durable Session store, or evidence of Session completion.
5. Operation-level cancellation MUST continue to preserve the parent Request prompt; confirmed parent Task cancellation and Backend-confirmed Session completion retain their existing exact-request cleanup behavior.

#### Consequences

- Capacity pressure fails closed for the new Task rather than degrading an already-active Session.
- This does not implement generic Provider feedback/replanning, change Backend cancellation/reconciliation, enable new Actions, or satisfy native macOS/TCC acceptance.
- Regression tests cover capacity refusal without eviction, slot reuse after removal, existing-entry refresh and invalid input.
- Local validation is pending: from `desktop/`, run `flutter test test/native_inference_service_test.dart` and `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

**Implementation commits:** `79e06ffcdbf504d8655490f0b0f47903e5a9cff3`, `f115236cae28f3f7230da474268c5a8b8d114840`; test commit: `32825c7ff757065e036310e649904ea97b0c8bca`.


### ADR-080 implementation sequencing — final E2E gate

- All ADR-080 E2E tests are deferred until the complete contract implementation (CU-A through CU-H and required dependencies) is finished. No E2E workflow is to be run as an intermediate development gate.
- Intermediate validation is limited to focused unit/regression tests, static checks, type-checking, compilation and contract checks. Bounded platform diagnostics such as TCC attribution investigation may be performed, but must not be represented as E2E acceptance.
- Run and record the complete ADR-080 E2E matrix only at the final acceptance gate. Until it passes, overall ADR-080 acceptance must not be claimed and CU-B remains blocked according to the CU-A completion criteria.

## ADR — Hugging Face download credential isolation (2026-11-16; implementation, validation pending)

- Decision: use the existing OS-native `SecretStore` rather than settings files, environment variables, plaintext storage, or the download journal.
- Decision: require the local Desktop bearer credential for token management; expose credential presence only.
- Decision: send Hugging Face bearer authorization only to the canonical Hugging Face origin and strip it on redirect.
- Decision: retain resumable partial bytes and existing atomic digest-verified publication; report network, HTTP and storage failures as stable codes.
- Consequence: gated/private repository access requires a configured read token; public downloads remain available without one. Ollama remains unchanged.
- Validation: pending focused Backend/Flutter tests and manual gated/public/resume/Ollama checks.


## ADR — Hugging Face native Desktop authentication via public OAuth PKCE (2026-11-16; SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

**Context:** Requiring users to create and paste personal access tokens into a model-download screen is poor UX and creates unnecessary handling of long-lived credentials. MYAGENT is a native Desktop client and cannot safely embed an OAuth Client Secret.

**Decision:**
- Use Hugging Face's public OAuth Authorization Code flow with PKCE (S256) and the MYAGENT public Client ID; no Client Secret is embedded or requested.
- Request only `gated-repos` (public gated-repository read); do not request `read-repos`, private-repository or write access. Register `http://127.0.0.1/oauth/callback`; Desktop uses a random ephemeral port on the same loopback host and callback path.
- Public model discovery/review/download remains usable without connecting an account. When a gated download reports authentication required, the catalog offers **Connect Hugging Face**. The system browser handles login/consent, then redirects automatically to the one-shot loopback callback; no user code is copied.
- Desktop validates random OAuth state, keeps the PKCE verifier and authorization code transiently in memory, and exchanges the code using S256 proof. The loopback listener is bound only to 127.0.0.1 and closed on all terminal paths.
- The resulting OAuth access token is sent only to the authenticated loopback credential endpoint and persisted by Backend in the existing OS-native SecretStore. Status APIs return credential presence only. Disconnect deletes the stored credential.
- If a package task was blocked by authentication, Desktop automatically retries that exact pinned package after successful authorization.
- Existing Backend origin restriction, CDN/Xet redirect stripping, transient package-task token handling, resumable partial files and Ollama isolation remain unchanged.

**Consequences:** Users no longer enter tokens or one-time codes manually. Account authorization remains an explicit approval in the Hugging Face browser. Private repository access and write operations are not requested. The OAuth app must register the loopback redirect URI and have the intended read scopes. The access token is not automatically refreshed; users can reconnect after expiry.

**Validation:** Desktop OAuth success/denial and loopback callback regressions are added. Local Dart formatting, Flutter tests, analyzer and manual browser authorization plus gated/public model download/resume checks remain pending; no PASS is claimed. See `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md` and `docs/history/VALIDATION_LOG.md`.



## ADR-085 — Apple Silicon local image generation through MLX-Gen (2026-11-17; SOURCE COMMITTED, LOCAL VALIDATION PENDING)

**Context:** Batch 3 needs a local image-generation engine for Apple Silicon and must reuse the existing Local AI Setup model download lifecycle rather than introduce a parallel downloader or cache.

**Decision:**
- Select MLX-Gen `0.38.0` as the initial Apple Silicon image-generation engine. Integrate through the documented public `mlxgen` CLI (`capabilities`, `generate --json-events`) and local model paths; do not bind MYAGENT to model-family internals.
- Run only on macOS arm64 when Metal support is explicitly reported. Require the pinned runtime executable inside Managed Inference Storage `runtimes/mlx-gen`; do not search arbitrary PATH or auto-install at startup.
- Reuse `HuggingFaceModelPackageTaskManager`, `HuggingFaceModelPackageDownloader`, `ManagedInferenceStorage.model_root`, the existing HF credential store, package task journal, explicit consent, pinned revision, resume and cancellation. Add `package_type=mlx_image` to the existing package endpoint. GGUF remains the default and retains its parser gate.
- Accept both LFS SHA-256 and pinned Git blob SHA-1 for model snapshot files. Verify the selected source digest while streaming; record computed SHA-256 for every completed file. Permit nested relative file paths only after traversal/symlink checks.
- Activation verifies exact local package integrity, runtime version, Apple Silicon/Metal and available-RAM floor, then asks MLX-Gen for the model's text-to-image capability. This result is `declared`, not verified.
- Only a successful real generation registers the exact runtime/model fingerprint as `IMAGE_GENERATION=VERIFIED` in the existing manual capability registry. No automatic model substitution or remote fallback.
- Generation is offline, serial per Backend process, bounded by prompt/dimensions/pixel count, a 30-minute timeout and process cleanup. The output is registered through ChatAssetManager as a transient generated asset; durable save remains explicit and uses the existing asset API.
- Use the model-native quality defaults rather than imposing one steps/guidance profile on every model family.

**Consequences / limitations:**
- Runtime installation is a separate explicit provisioning step. This batch does not implement a runtime binary downloader or a new model-download UI; it exposes the package type through the existing Desktop service so Local AI Setup can route image packages through the shared lifecycle.
- Image editing, inpainting, LoRA selection, warm-worker optimization and unified Chat UI remain later batches.
- The 8 GiB available-RAM threshold is only an admission floor, not a per-model memory guarantee.
- No image-generation acceptance is claimed until focused local tests, pinned runtime installation and real Apple Silicon generation/asset-save checks pass.

**References:** `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`; MLX-Gen public API docs and project metadata.


### ADR-085 Amendment A — Capability-gated local image editing (Batch 4; 2026-11-17; SOURCE COMMITTED, VALIDATION PENDING)

**Context:** The same managed MLX-Gen runtime can expose image-to-image edit/reference, latent variation and masked inpainting for selected model rows. Editing must not introduce a second model lifecycle or mutate the original Chat asset.

**Decision:**
- Extend the existing MLX-Gen adapter and authenticated image-generation API; do not add another runtime, downloader, model store or asset manager.
- Declare image editing only when the exact activated model's capabilities JSON explicitly advertises the image-to-image public task and an applicable internal mode. Declare inpainting only when the exact capability explicitly advertises mask support.
- Accept only request/conversation-owned opaque source and mask asset IDs. Read their bytes through ChatAssetManager; never expose filesystem paths.
- Keep the original source immutable. Publish each successful edit as a distinct transient generated asset with source_asset_id lineage. Existing explicit authenticated save remains the only durable persistence path.
- Reuse the existing offline subprocess environment, serial execution lock, managed executable verification, timeout/cancellation/reaping and private temporary-directory cleanup.
- Merge separately verified IMAGE_GENERATION and IMAGE_EDITING evidence for the same exact runtime/model fingerprints in the capability registry; duplicate evidence for the same task remains rejected.

**Consequences / limitations:**
- Models without explicit image-to-image modes remain unavailable for editing. Models without explicit mask support remain unavailable for inpainting.
- Mask pixels are normalized to binary grayscale with white meaning repaint and black meaning preserve; source/mask dimensions must match exactly.
- Capability metadata is only a dispatch contract, not visual-quality evidence. Local Apple Silicon image-to-image and inpainting visual QA, save/reload and cancellation/timeout validation remain mandatory.
- Unified Chat UI remains in Batch 5; Computer Use remains text-only and unchanged.

**Status:** Source and focused regression tests are committed on main. Local validation and real-device visual acceptance are pending. See docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md and docs/history/VALIDATION_LOG.md.

## ADR-089 — Activate manually managed MLX image model folders (2026-11-19)

**Decision:** Direct child model folders copied into the configured managed model root may be offered in Chat's Image generation & editing selector when they contain a valid root `config.json` and at least one non-empty `.safetensors` file. They use a folder-derived opaque model identity and the existing MLX-Gen activation/generation/edit lifecycle.

**Context:** Generic folder discovery made manually copied models visible in Downloaded Models, but the image-generation inventory and activation path accepted only completed Hugging Face package manifests. A manually copied FLUX.2 Klein folder therefore could not be selected or activated.

**Rationale:** Reuse the pinned MLX-Gen adapter, runtime probe, capability declaration, serial process lifecycle, request-bound assets and existing Desktop activation contract. A synthetic repository/revision identity keeps the current API and Desktop service payload backward-compatible without trusting a client-supplied absolute path.

**Consequences:**
- Discovery is metadata-only and read-only. It excludes hidden/reserved folders, completed Hugging Face packages, symlinks and non-regular files; it bounds recursive inventory to 20,000 files.
- Activation resolves only a validated direct-child folder under the canonical managed model root and requires a valid JSON config plus non-empty safetensors weights. The pinned runtime must explicitly report text-to-image support; folder presence never enables generation.
- Activation and every generate/edit request compare a deterministic inventory fingerprint containing file path, size, modification/change timestamps and inode. Changed inventory invalidates the activation.
- Existing Hugging Face package resolution remains unchanged. This adapter supports only folders compatible with the pinned MLX-Gen CLI; it does not imply generic runtime support for arbitrary model formats.
- No model files are moved, rewritten, deleted or downloaded.

**Status:** Source committed; local Backend tests, compile checks and real Apple Silicon FLUX activation/generation/edit acceptance remain pending.


## ADR-090 — Unified local model inventory and automatic Local Provider registration (2026-11-19; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Context:** ADR-086 deliberately kept generic imports storage-only, while ADR-088 exposed copied folders without registering Providers. MLX image models also had a separate inventory and section in Downloaded Models. This fragmented model identity and required users to perform a second manual Add-to-Chat operation for some formats.

**Decision:**
1. Downloaded Models is one inventory across managed GGUF artifacts, imported local packages, manually copied model folders, and downloaded MLX image models. Specialty is metadata on the model card, not a separate inventory section.
2. Every safely discovered managed model artifact is idempotently reconciled into ProviderRegistry as a provider_type=local definition with a stable identity derived from its canonical managed path. Imported packages and direct folders use the same reconciliation path; image-model discovery also reconciles its completed package/folder candidates.
3. Reconciled definitions are marked managed_model=true and retain model identity, canonical path, source kind, artifact kind, detected capabilities, capability-evidence state and runtime state. Model architecture metadata may declare specialties; a filename or extension alone must not.
4. Automatic registration is metadata-only and fail-closed. New definitions remain disabled with runtime_state=unverified; no generic HTTP endpoint is fabricated and no unsupported model is admitted to inference. A verified task-specific adapter is required before a definition can be enabled.
5. The Local Providers panel displays managed entries and their detected specialties/runtime state. Managed entries cannot be edited or enabled through the generic HTTP Provider controls; users may remove the registry entry. Chat continues to load only enabled executable Providers.
6. Existing MLX-Gen activation remains the preparation path for eligible image-generation models and is exposed as an action on the unified Downloaded Models card. The separate image-generation inventory is retained as a backend API contract but is no longer a separate Desktop inventory section.
7. Discovery remains read-only with respect to model payloads. It must not move, rewrite, delete or hash model weights as part of Provider registration. Canonical path checks and existing importer/inventory integrity rules remain mandatory.

**Rationale:** One stable inventory and Provider identity removes the manual registration gap while separating model discovery, specialty classification, runtime compatibility and executable readiness. Unsupported formats remain visible without being falsely advertised as runnable.

**Consequences:** Provider registration occurs when the corresponding managed inventory endpoint is refreshed. GGUF, Ollama and MLX inference continue to use their existing task-specific adapters; this ADR does not claim universal runtime support. Local Backend/Flutter tests, formatter/analyzer and live macOS FLUX acceptance are pending.

**Status:** Backend reconciliation, unified Desktop cards and Local Providers metadata presentation are source-committed on main; local validation is pending.


## ADR-091 — Separate local model inventory from explicit Provider registration (2026-11-20; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Context:** ADR-090 incorrectly coupled read-only model discovery to automatic ProviderRegistry reconciliation. This caused every discovered Downloaded Model to appear in the Providers list, contrary to the required user-controlled Add Local AI Providers workflow.

**Decision:**
1. Downloaded Models and the Backend model-inventory APIs are discovery/catalog surfaces only. Refreshing, importing or copying a model must not create, enable, or otherwise register a Provider.
2. The Providers page lists only user-added Provider definitions. Legacy managed_model=true metadata entries are filtered from the Provider list and cannot be enabled or edited through generic Provider endpoints.
3. Add Local AI Providers is populated from the local Ollama, GGUF, imported-package/direct-folder and downloaded MLX image inventories. Architecture-derived specialties are attached to inventory entries without writing ProviderRegistry state.
4. Models with a known specialty are grouped under that specialty. Models whose architecture cannot be safely classified appear under **Unclassified local models**; filenames/extensions alone must not be used to invent a task capability.
5. Selecting a model may create a Provider only when a compatible task-specific runtime adapter exists. Inventory-only models remain visible but non-selectable until that adapter is implemented and verified. This preserves the distinction between discovery, user registration and runtime readiness.
6. The existing GGUF and Ollama Provider creation paths remain explicit user actions. MLX image models retain their separate Prepare/Activate lifecycle until a typed image-generation Provider adapter is available.

**Rationale:** The inventory is a catalog of locally available artifacts, not a Provider registry. Explicit selection gives users control over which artifacts become Providers, while runtime admission remains tied to verified task-specific adapters.

**Consequences:** Backend discovery annotates specialty metadata without mutating ProviderRegistry. Provider-definition listing excludes legacy auto-discovered metadata. Desktop Add Local AI Providers merges inventory sources and displays unsupported/unclassified artifacts without fabricating an executable endpoint. Local Backend/Flutter validation and macOS UI acceptance are required before this correction is considered complete.

**Status:** Source changes committed to main; developer-local validation pending.


## ADR-092 — Separate managed runtime inventory from inference executable resolution (2026-11-20; SOURCE COMMITTED; LOCAL VALIDATION PASS)

**Context:** The existing `RuntimeRegistry` in `backend/agent/inference/runtime.py` resolves an already-configured executable and is used by GGUF inference. It is not a durable inventory of multiple installed runtime versions. Reusing or expanding it directly would conflate inference readiness with installation ownership and risk changing the existing execution path while the unified runtime lifecycle is still being introduced.

**Decision:**
1. Add a distinct `ManagedRuntimeRegistry` and immutable `RuntimeRecord` data model in `backend/agent/inference/runtime_registry.py`. Keep the existing inference-time `RuntimeRegistry` unchanged.
2. Define exact installed identity as runtime ID, version and all four `PlatformTarget` dimensions: OS, architecture, backend and ABI.
3. Bind every record to the package SHA-256, signed manifest sequence/digest and reviewed candidate fingerprint. Persist only safe managed-root-relative package and entrypoint paths; never persist arbitrary absolute paths, download URLs, credentials or model paths.
4. Store the schema-versioned inventory in a private atomic JSON file beneath an already-existing application state root. Registry construction and reads must not create directories or files.
5. Permit multiple installed versions per runtime/target but at most one metadata record marked active for each runtime/target. Registry activation methods mutate metadata only; they do not update the updater's active pointer or assert executable health.
6. Do not wire the inventory into Backend startup, inference dispatch, downloader, updater, API or Desktop in Batch 01. Later lifecycle batches own those integrations and must preserve the existing consent/trust gates.

**Rationale:** Installed-runtime inventory, executable resolution, and runtime acquisition have different trust and lifecycle responsibilities. A separate typed inventory gives later batches a stable source of installed-version metadata without granting it execution or filesystem authority.

**Consequences:** Batch 01 adds the registry, data model and focused tests only. Runtime installation remains gated. The existing GGUF executable resolution behavior is unchanged. User-reported local validation passed: 14 focused tests, compileall, and Ruff. Packaged-runtime and end-to-end acquisition acceptance remain outside this batch.

**Contracts:** `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md` and `docs/protocols/RUNTIME_REGISTRY_CONTRACT.md`.

## ADR-094 — Resolve version-pinned runtime candidates from verified manifests (2026-11-21; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Context:** UMRMP Batch 01 and Batch 02 separate installed-runtime inventory and model capability inspection. The existing signed Manifest v2 parser, trust loader and dependency-closure primitive provide lower-level contracts, but callers need one deterministic catalog boundary that consumes only trust-verified manifests and returns complete candidate identities without taking acquisition authority.

**Decision:**
1. Add a pure `TrustedRuntimeCatalogResolver` that accepts only `TrustedRuntimeManifestV2`; parsing an unsigned or structurally valid manifest is not sufficient.
2. Require exact OS, architecture, backend and ABI matching, explicit application semantic version and explicit duplicate-free capability requirements.
3. Pin each candidate to the exact signed package version. Resolve required dependencies by exact runtime ID/version/target and return dependency-first closure; every dependency must also satisfy app-version and required-capability policy. Missing, mismatched, incompatible, ambiguous, duplicate or cyclic dependency graphs reject the candidate.
4. Fingerprint canonical identity using manifest sequence/digest and every package's target, version, artifact digest/size/URL, entrypoint, resources, dependencies, capabilities, license and provenance metadata.
5. Preserve incomplete license/provenance candidates for discovery but mark them not review-ready. Metadata presence does not attest to the truth of the claim.
6. Keep this resolver read-only. No network, persistence, consent, download, install, activation, health-check, API, Desktop or inference wiring is added.

**Rationale:** One immutable, version-pinned candidate identity prevents target drift, implicit upgrades and dependency changes from being hidden between review and later consent/acquisition stages. Keeping trust verification and acquisition as separate authorities preserves fail-closed behavior.

**Consequences:** Batch 03 adds a deterministic package-resolution domain service and focused tests. Runtime acquisition remains disabled until subsequent consent, installer, activation, recovery and packaged-release gates pass. Developer-local validation is pending.

**Contract:** `docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md`.


## ADR-095 — Candidate-bound UMRMP consent with revalidation and single-use approval (2026-11-21; SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Context:** Batch 03 provides a deterministic resolver over trust-verified Manifest v2 candidates. A user decision must be tied to the exact signed candidate and must not become a blanket permission. The release-owned acquisition configuration and replay-state provisioning are not currently available in the checked-in macOS resource.

**Decision:**
1. Add a dedicated authenticated UMRMP v2 review/consent router at `/api/v1/native-inference/runtime-consent`; do not revive retired legacy catalog/install routes.
2. Build review candidates only through a release-configured provider that fetches the manifest on explicit user action, verifies signature/freshness/replay using the already-existing replay checkpoint, resolves the exact host target and dependency closure, and emits only complete signed review metadata. Missing config/checkpoint fails closed; startup does not fetch or provision state.
3. Issue random, bounded, 15-minute server-owned review sessions. Desktop submits only the review ID, decision action and strict explicit-update flag. Package URLs, digests, paths and trust data are never accepted from the client.
4. Re-fetch, re-verify and re-resolve the candidate before recording every decision. Exact identity equality covers manifest sequence/digest, candidate fingerprint, runtime ID/version and full OS/architecture/backend/ABI target. Drift or candidate removal requires a new review.
5. Persist decisions atomically in a private journal under the existing app-state root. Approval expires after 15 minutes and is consumable once for the exact identity. Decline and Defer never create approval. No decision authorizes startup acquisition.
6. Require a separate confirmation dialog and `explicit_update_approval=true` when an active managed runtime version would be replaced. Bind the decision to the exact previous installed version and require that same baseline at one-time consumption.
7. Keep download, installation, health check, activation and rollback disconnected. Consent API responses must explicitly report no acquisition side effects.

**Rationale:** The server-owned review session prevents a client from substituting package metadata, fresh revalidation detects candidate drift, and single-use expiry limits replay. Keeping the installer out of this batch ensures that approval cannot accidentally trigger acquisition before the v2 installer lifecycle is accepted.

**Consequences:** Batch 04 implements the consent domain/store, authenticated API, lazy trusted candidate provider and Desktop review UI. Because the packaged acquisition configuration remains empty, the signed-bundle `MYAGENT_APP_VERSION` handoff is not yet exercised in a release build, and replay state is not provisioned, production candidate review currently fails closed. Local validation and packaged release acceptance remain pending; Native Inference / Phase 25.7 stays OPEN / NOT ACCEPTED.

**Contracts:** `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`, `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`.

### Batch 06 implementation note — trusted candidate lookup

Activation candidate resolution reuses the consent provider's existing trust-verified catalog path and exact runtime/version identity. It does not provision trust/replay state, activate a runtime, or bypass the packaged app-bundle inference precedence established by ADR-066. Focused local validation passed (41 tests, 11 subtests, compileall and Ruff); production composition and inference routing remain separate gates.




## ADR-104 — macOS managed Runtime Probe memory isolation remains an explicit release gate (2026-11-22; DECISION RECORDED; ACCEPTANCE OPEN)

**Context:** Batch 06 bounds probe wall-clock duration, output, concurrency and per-process CPU. The POSIX runner deliberately does not apply `RLIMIT_AS` on Darwin because that limit is not a reliable macOS memory-isolation mechanism. Windows Job Objects have separate per-process limits; neither implementation is an aggregate process-tree quota or an OS sandbox.

**Decision:**
1. Do not claim hard per-process memory isolation on macOS and do not substitute `RLIMIT_RSS` or another unproven limit.
2. Keep macOS managed Runtime Probe memory isolation marked unsupported until a separately reviewed native mechanism is implemented and exercised on supported macOS versions.
3. Keep packaged Runtime acceptance and Batch 06 OPEN while this platform gate is unresolved. A release may not silently reinterpret CPU/time/output bounds as a memory sandbox.
4. Preserve ADR-066: managed Runtime Activation does not replace the signed app-bundled Native Inference engine or establish inference readiness.

**Rationale:** A false memory-safety guarantee is worse than an explicit limitation. Resource enforcement semantics differ by OS and must be demonstrated by native acceptance rather than inferred from a portable API name.

**Consequences:** The new `backend/scripts/runtime_batch06_preflight.py` reports `not_provided_on_darwin` and never marks Batch 06 accepted. The preflight also reports managed-runtime inference routing as disabled and leaves the ADR-066 bundled-engine gate separate. No runtime activation behavior or production release configuration is changed.

**Validation:** Source and regression tests are committed; developer-local pytest, compileall and Ruff are pending. This ADR records the current guarantee boundary, not successful platform acceptance.

**Status:** Decision recorded; macOS memory-isolation implementation and packaged acceptance remain OPEN.

## ADR-105 — Aggregate Windows Runtime Probe Job Object memory ceiling (2026-11-22; SOURCE IMPLEMENTED; WINDOWS VALIDATION PENDING)

**Context:** ADR-101 bounded Windows probe memory per process at 512 MiB, but a probe could create multiple descendants inside the supervised Job Object. A per-process ceiling alone did not bound their aggregate committed memory.

**Decision:**
1. Keep the existing 512 MiB `JOB_OBJECT_LIMIT_PROCESS_MEMORY` ceiling for each process.
2. Also set `JOB_OBJECT_LIMIT_JOB_MEMORY` with `JobMemoryLimit = 512 MiB` on the same kill-on-close Job Object. This bounds aggregate committed memory charged to the supervised job, including descendants assigned before the primary process resumes.
3. Keep the limits code-owned; do not accept memory values from Desktop, HTTP, or the signed manifest.
4. Do not describe this as a complete OS sandbox or as aggregate CPU/disk/network isolation. Windows native-host validation is still required.
5. This decision does not solve Darwin memory isolation. ADR-104 remains in force: macOS hard per-process memory isolation is unsupported until a separately reviewed native mechanism is implemented and tested.
6. Preserve ADR-066; managed Runtime activation and probe acceptance do not establish bundled Native Inference readiness.

**Rationale:** The Job Object already owns the complete supervised process tree. A job-wide committed-memory limit closes the gap where multiple child processes could each remain below the per-process limit while collectively consuming unbounded memory.

**Consequences:** `WindowsJobProcessRunner` now configures both `ProcessMemoryLimit` and `JobMemoryLimit` to the code-owned 512 MiB ceiling and sets both corresponding Job Object limit flags before resuming the suspended process. Structural regressions assert both limits. Windows-native execution and resource-exhaustion behavior remain unverified until a Windows host run.

**Validation:** Source and structural tests are committed; developer-local pytest/compileall/Ruff are pending. Existing macOS skipped Windows tests are not Windows acceptance.

**Status:** SOURCE IMPLEMENTED; WINDOWS-NATIVE VALIDATION PENDING. Batch 06 remains OPEN.

## ADR-107 — Open-world model requirement discovery and Runtime adapter extensibility (2026-11-23; DECISION RECORDED; IMPLEMENTATION PARTIAL)

**Context:** The product allows users to download models across specialties. A closed list of model tasks/formats/engines in API, Desktop or signed Runtime metadata would make UMRMP incapable of describing future model families. Conversely, guessing a Runtime from a filename or accepting arbitrary executable metadata would create unsafe compatibility and installation claims.

**Decision:**
1. UMRMP MUST use bounded open identifiers for model formats, tasks/specialties, architectures and capabilities. Built-in values are not an allowlist.
2. Format-specific metadata inspection MUST be supplied through trusted application-owned adapters. An adapter must be bounded, non-executing, deterministic where possible, and return incomplete/unsupported when evidence is insufficient.
3. Model identity comes from the managed inventory; clients never provide a filesystem path. Format extension/suffix is only a discovery hint and is not sufficient evidence for architecture, task or compatibility.
4. Model requirements are matched only against fresh, signature-verified Runtime Manifest v2 capability declarations and the exact host target. A compatibility match is not evidence of installation, health, activation or inference readiness.
5. Runtime recommendation and installation remain candidate-bound and consent-gated. Unknown, conflicting or incomplete metadata fails closed; no default Runtime is guessed.
6. Runtime lifecycle and inference adapters preserve bundled, managed and external-daemon trust boundaries. New adapters extend application composition without adding closed branches to the central resolver.
7. The model download lifecycle must eventually trigger discovery automatically and persist readiness against the same model ID; after Runtime installation, readiness is recomputed without downloading the model again.

**Rationale:** Open identifiers and trusted adapters permit new model specialties and engines to be added independently while retaining deterministic compatibility checks and a fail-closed trust boundary.

**Consequences:** The compatibility API, domain identifiers and signed model compatibility parser are being made extensible. The current implementation remains partial: generic package inventory, concrete non-GGUF inspectors, automatic download-completion handoff, per-runtime lifecycle/inference adapters and end-to-end UI routing remain required. No claim is made that arbitrary model bytes are self-describing or universally executable.

**Status:** Decision recorded and source implementation partial on main; focused local regression validation PASS (2026-11-23); production/operational acceptance and Batch 08 remain OPEN.

### 2026-11-23 implementation addendum — application adapter registration

The first implementation slice now connects generic Hugging Face model packages to model-scoped Runtime discovery:

- Discovery uses source-pinned pipeline metadata and bounded package file manifests; task labels are no longer inferred from model names or tags.
- Generic package identities are exposed through the managed inventory. GGUF and Safetensors have concrete bounded inspectors; additional formats require trusted application-owned inspectors.
- Runtime acquisition capabilities are contributed by registered runtime inference adapters rather than a fixed engine list.
- Candidate review is restricted to signed compatible candidates for which a trusted inference adapter is registered.
- Desktop automatically checks a completed package, rechecks the same model after Runtime activation/rollback, and offers inference only when the exact active Runtime and adapter are ready.
- Generic managed inference dispatch is adapter-based. The only concrete execution adapter currently registered is GGUF text generation through `llama.cpp-cli`.

This is a connected source implementation for the registered adapter set, not universal model support. Safetensors discovery does not itself provide a Safetensors inference engine. Other formats/tasks/engines need their own signed runtime packages and trusted adapters. Release-owned trust/replay/artifact inputs, ADR-104/105 OS isolation and local validation remain open.

**Updated status:** Decision implemented partially on `main`; local validation pending; Batch 08 remains OPEN.


### ADR-107 — 2026-11-23 focused validation status update

Developer-reported local validation for source baseline `425ade9e4e5aedf37f23aaf51e3cdc5172294862` passed the focused regression matrix: Backend **227 tests**, compileall over 23 files, Ruff over 15 files; Desktop model-presentation tests **15/15**, native-inference-service tests **95/95**, formatter check **4 files / 0 changed** after formatting, and Flutter analysis **69 infos / 0 warnings / 0 errors**. This updates the local regression-validation status only. It does not change ADR-107’s implementation boundary or claim arbitrary model execution, production Runtime acquisition, platform security acceptance or end-to-end operational readiness. Batch 08 remains OPEN.


## ADR-111 — Universal Runtime Extension & Management Platform (2026-11-24; ACCEPTED DIRECTION; BATCH 1 SOURCE COMMITTED)

**Context:** Current Runtime discovery uses app-owned static upstream repository and Homebrew formula collections. runtime_source_catalog.json contains one static llama.cpp-cli record. ManagedRuntimeInferenceAdapterRegistry is an in-process registry with only the llama.cpp-cli GGUF/text_generation adapter. Homebrew installation is macOS-only and system-managed. Existing Manifest v2 dependency closure resolves Runtime package dependencies but not arbitrary host requirements declared by a Runtime. This does not meet the requirement to add Runtime engines without adding a hardcoded core entry for each engine.

**Decision:**
1. Adopt a Universal Runtime Extension & Management Platform based on signed, versioned declarative Runtime Descriptors.
2. Descriptors declare publisher/source identity, OS/architecture/ABI/accelerator targets, immutable artifacts, host requirements, Runtime dependencies, installer operations, inference protocol/capabilities and probes.
3. Add a dynamic Source Registry, host capability inventory, deterministic requirement/dependency resolver and declarative install-plan compiler.
4. Use trusted core operation implementations for common install semantics. Runtime-specific behavior that cannot be represented by supported operations or standard inference protocols requires a separately signed, versioned, ABI-compatible sandboxed Extension with explicit capability grants.
5. Reuse existing UMRMP signed Manifest v2, consent, installer, inactive Registry publication, activation, signed probes, rollback and recovery as the only managed lifecycle. No parallel install/Registry path is permitted.
6. Descriptors cannot supply arbitrary commands, scripts, unrestricted URLs/paths, environment mutation or dynamic imports. Structural parsing never grants publisher trust or install authorization.

**Rationale:** Runtime identity and package facts should be data-driven; only genuinely new behavior should require a signed Extension. This removes fixed engine catalogs without creating an unrestricted code execution surface.

**Consequences:** A new Runtime using existing source, installation and inference contracts can be added through trusted catalog data without a core release. New source kinds, operation kinds, protocols or probes still require explicit reviewed implementations. Unsupported requirements fail closed. The four previously approved engines are acceptance examples, not a fixed product list.

**Implementation batches:**
- Batch 1: Descriptor v1, strict parser, trust-state separation and code gap audit.
- Batch 2: dynamic source connectors, host inventory, requirement/dependency resolver and deterministic install plans.
- Batch 3: signed sandboxed Extension Host and standard inference protocol adapters.
- Batch 4: descriptor-to-Manifest-v2 mapping, full UMRMP lifecycle integration and dynamic Desktop UI.

**Status:** Batch 1 source committed in d3c3a50453f6018303199516ceed312967269c05. Local validation pending. Descriptor signature verification, remote catalog, host resolver, sandbox and installation are not implemented by Batch 1.

**Protocol and roadmap:** docs/protocols/RUNTIME_EXTENSION_CONTRACT.md; docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md; docs/roadmap/RUNTIME_EXTENSION_GAP_ANALYSIS.md.

 
## ADR-111 implementation progress — Batch 3 source update (2026-11-24)

The source foundation adds signed Extension Manifest v1 admission, Ed25519 verification under a dedicated extension trust domain, publisher/key binding, extension revocation checks, bounded WASM module digest validation, explicit capability grants and a fail-closed sandbox dispatch interface. It also adds a bounded OpenAI-compatible HTTP protocol adapter. Local validation is pending.

The concrete WASM sandbox engine is not yet shipped. The dispatch interface alone is not a security sandbox; no extension module executes unless a trusted application-owned implementation enforces every declared isolation guarantee. Durable consent-backed grants and runtime registry/adapter integration remain open. ADR-111 remains in progress; Batch 3 is not accepted yet.


### ADR-111 implementation progress — durable Extension authorization and dispatch (2026-11-24)

The Batch 3 follow-up connects signed Extension identity to the installed/active Runtime lifecycle without changing the UMRP RuntimeRecord schema:

1. Durable Extension state is a bounded sidecar under Application State Root. Consent records bind the package identity (Extension ID, version, publisher, signing-key ID, module digest) and exact granted capability subset.
2. Extension-ID revocation is a persistent tombstone; capability revocation is a separate tombstone bound to exact package identity and capability. Neither can be cleared in schema v1; both block future authorization for their scope.
3. A binding references an exact Runtime ID/version/target and trusted protocol identifier. The existing ManagedRuntimeRegistry remains authoritative for installation and active state; the sidecar cannot publish or activate runtimes.
4. RuntimeExtensionProtocolDispatcher re-verifies the manifest/signature and module digest on every invocation and requires the exact bound Runtime to be active before invoking the sandbox.
5. The application-owned ManagedRuntimeInferenceAdapterRegistry accepts protocol dispatchers only through explicit composition registration. No descriptor, model metadata or Extension guest code can register a dispatcher.

The state store and dispatcher do not provision trust roots, expose an HTTP consent endpoint, automatically wire FastAPI startup, or map descriptors to Manifest v2. Revocation prevents subsequent dispatch; an already-running bounded guest invocation may complete.

**Status:** source implementation committed in 47882611dc7bf0bab1cc4572f20c4fec398cdde2, cd415134a16fc470930e2f511a0b5c7ab2998c24 and 05fc6cadf5f876a7b6a6a9481ac33927a65acac7; developer-local Ruff, focused unit tests and compileall pending. Batch 3 remains OPEN pending validation and application-composition integration. Batch 4 remains separate.


## ADR-111 implementation addendum — Release-owned Extension trust and capability consent (2026-11-24)

Extension publisher trust is a distinct release-owned trust domain, delivered only by the signed app bundle in Release builds; Debug trust is external and isolated. Extension package consent is a separate authenticated user decision bound to the exact signed package identity and a supported capability subset. Consent never installs, binds, activates or executes an Extension. Detailed schema, API and lifecycle contract: `docs/protocols/RUNTIME_EXTENSION_CONSENT_CONTRACT.md`. The checked-in Release trust resource remains empty until reviewed production public-key and publisher-binding values are supplied.

## ADR-112 — Publisher-bound Runtime Descriptor signatures

Accepted direction and source implementation: exact-byte Ed25519 verification for Descriptor v1, release-owned descriptor publisher bindings, and descriptor-ID revocation. See `docs/architecture/ADR-112-runtime-descriptor-signatures.md` and `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`. Local validation remains pending; current upstream GitHub discovery remains unverified because no signed descriptor envelope is supplied.

## ADR-113 — Bind signed Runtime Extension plans to UMRMP v2 candidates

Accepted direction and source implementation: never synthesize a Manifest v2 document from Descriptor v1. Verify the descriptor set and bind its exact artifact/dependency/target claims to one independently trust-verified current UMRMP v2 catalog candidate. Reuse existing consent, durable approval, operation tracking, downloader and installer. See `docs/architecture/ADR-113-runtime-extension-umrmp-candidate-binding.md`. Source implementation is committed; developer-local validation is pending. Current upstream connector and Release trust inputs still prevent live admission.

## ADR-114 — Explicit active-Runtime Extension protocol binding and invocation

Accepted direction and source implementation: authenticated explicit binding and dispatch APIs route a signed, consented Extension through the app-owned protocol dispatcher for the exact active managed Runtime. Runtime identity is server-derived; binding, durable consent, revocation and package signatures are rechecked. Package bytes are re-supplied per request and not persisted. See `docs/architecture/ADR-114-runtime-extension-active-dispatch.md`. Developer-local validation and real signed-package/Runtime smoke testing are pending.

## ADR-115 — Unified Desktop Runtime Discovery composition

**Status:** Accepted direction; source implemented; local validation pending.

**Decision:** Converge Legacy Runtime Discovery and Runtime Extension Discovery at the Desktop service/presentation boundary. Keep their Backend contracts and security authorities independent. Normalize Extension descriptor records for the shared list only while retaining provenance and trust/compatibility fields. Force Extension discovery records to remain unverified and non-installable until the separate descriptor-signature and exact UMRMP candidate admission path succeeds.

**Context:** The model-scoped Legacy endpoint owns exact model inventory resolution and legacy runtime source results. The Extension endpoint owns measured-host descriptor discovery and requirement/dependency planning. Treating either as a replacement for the other would lose source identity or host-plan visibility; treating their fields as interchangeable would incorrectly promote trust or installability.

**Rationale:** A single Desktop-consumable flow improves discovery coherence without collapsing trust, compatibility, installability or lifecycle boundaries. Independent source status lets one discovery family remain useful when the other is unavailable.

**Consequences:** Desktop owns the composition and shared list. Extension records expose explicit discovery origin, publisher/source identity, trust state and host compatibility. The existing signed candidate review/consent and UMRMP lifecycle remain the only managed installation path. Local Desktop validation is required before T4 acceptance.

See [ADR-115](../architecture/ADR-115-unified-runtime-discovery.md), `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md` and `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.

## ADR-118 — Native-only federated Runtime discovery catalog

Accepted direction and source implementation: use a versioned app-owned JSON catalog for exact official Runtime project identities, plus bounded unverified public GitHub search. Discovery and release metadata remain read-only; Homebrew formula discovery/install is removed from the active Runtime Discovery API. Native host packages only; Docker/containers and external package managers are outside the MYAGENT installation model. Existing signed UMRP v2 trust, review, consent and installer gates remain authoritative. See `docs/architecture/ADR-118-native-runtime-catalog.md` and `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`. Developer-local validation is pending.


## 2026-11-30 — ADR-080 CU-B concrete Provider adapter pair registry (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added a closed `ProviderToolAdapterRegistry` that binds the OpenAI Chat Completions request projector to its matching response decoder and the Ollama Chat request projector to its matching response decoder. Binding construction accepts only the exact reviewed concrete pairs; unknown IDs, mismatched pairs, duplicate IDs, mutable binding collections and Session capability adapter-identity drift fail closed. Capability-based resolution requires the negotiated adapter ID to equal the Session-bound lease adapter ID.

This is a composition/allowlist primitive only. It does not select Provider configuration, perform capability discovery or network transport, wire TaskRunner/ProviderBridge, admit Tool Calls, dispatch Tools, create Operations, authorize Actions or access Workspace. No provider-specific live call is made. Regression source covers the closed pair catalogue and fail-closed conditions.

Scope: `backend/agent/computer_use/provider_tool_adapter_bindings.py`, `backend/tests/test_provider_tool_adapter_bindings.py`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use runtime, macOS/TCC or E2E were executed. No PASS is claimed. CU-B remains partial; TaskRunner/Provider transport integration and trusted dispatch remain open.


## 2026-11-30 — ADR-080 CU-B Request-fenced Provider Interaction lifecycle (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added `ProviderToolInteractionLifecycle` to persist Session activation, IterationStarted, ProviderInteractionStarted, ProviderInteractionCompleted and IterationCompleted through SessionStore CAS. Iteration and Provider-interaction IDs are generated by the Backend. Every transition re-reads the current Session and executes under a new RequestStateManager cancellation/deadline/identity fence; stale correlation, Request terminalization, Request/Session identity drift, active Tool Call slots and invalid Session state fail closed. The existing Request-bound Tool admission method now delegates to the shared Request-fenced transition primitive while preserving its additional execution-admission guard.

This batch provides durable lifecycle orchestration only. It does not connect TaskRunner or ProviderBridge to real Provider transport, perform capability discovery, build/send Provider requests, decode/admit responses, dispatch Tools, create Operations, authorize Actions or access Workspace. The existing ProviderBridge remains text-oriented; no real Provider call or Computer Use operation was executed.

Source: `backend/agent/core/request_state.py`, `backend/agent/computer_use/provider_tool_interaction_lifecycle.py`. Regression source: `backend/tests/test_provider_tool_interaction_lifecycle.py`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, macOS/TCC or E2E were executed. No PASS is claimed. CU-B remains partial; Provider transport/TaskRunner integration, response ingress wiring and trusted Tool dispatch remain open.

Implementation commit: `b6997bfdc0e00d3bcc9c9e7ea81a0d9c588a25a0`.


### CU-B-09 implementation note — typed Provider Tool transport seam (2026-11-30)

- Added `ProviderToolTurnContext`, which revalidates the exact Session capability revision and active iteration/interaction before projecting declarations or decoding a response. It resolves the closed adapter pair, uses the trusted Tool schema Registry and delegates response decoding/admission to the Request-bound ingress.
- `ProviderBridge.execute` now accepts this typed context. The supported `DynamicHTTPProvider` path emits the OpenAI Chat Completions or Ollama Chat message/tool request envelope only when the configured runtime adapter exactly matches the negotiated Session adapter. Reserved protocol-field collisions and non-JSON tool-mode responses fail closed.
- The matching response decoder and Request-bound admission ingress are invoked on the raw response. Raw Tool arguments remain transient and are not persisted into the Session event ledger.
- This is not yet production TaskRunner wiring: AgentContainer has no trusted capability-profile resolver/concrete handshake adapter and RequestWorker does not supply the context. WebView/legacy runtimes remain unsupported; admitted Tool Calls are not dispatched and do not create Operations or authorize Actions.
- Regression source added for typed OpenAI/Ollama request construction and adapter mismatch. Validation NOT RUN by explicit request; no PASS is claimed.
- Source commits: `16d7d92d82aa860a2d0203060ef690822e39f278`, `8eddc6da7aa2255dc35fbc548e5ce49b79ef1fad`.

## 2026-11-30 — ADR-080 CU-B trusted Provider capability profile resolution

Added `ProviderToolCapabilityProfileResolver`. It resolves a trusted capability ceiling only when the exact Session destination still matches an enabled API/Local `DynamicHTTPProvider`, its immutable Provider/Model fingerprint, and an explicitly configured adapter from the closed OpenAI Chat Completions / Ollama Chat request-response pair registry. The profile's Tool names and schema versions come exclusively from the Backend-owned closed Tool Schema Registry; Provider configuration cannot add Tool names. Empty Registry remains an empty profile. Runtime-definition drift, ambiguous Model configuration, disabled/non-dynamic Providers, stale destination fingerprints and unsupported adapters fail closed.

This is trusted profile resolution only. It does not perform a remote Provider capability handshake, create a Session capability lease, send Tool declarations, wire TaskRunner/ProviderBridge, admit/dispatch Tools, create Operations, authorize Actions or access Workspace. Added regression source in `backend/tests/test_provider_tool_capability_profile_resolver.py`.

Source commit: `e5367caa881eb1711dd7a49d157095a451344201`; regression source commit: `62418cc1bb9919bbc847ebddec576b8a9d9550c6`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use operations or E2E were executed. No PASS is claimed.


## 2026-11-30 — ADR-080 CU-B Session-bound capability negotiation composition

Added ProviderToolDiscoveryAdapterRegistry and ProviderToolCapabilityNegotiationService. The service composes the trusted Provider capability profile resolver, the closed reviewed request/response transport catalogue, an explicitly injected discovery adapter, the Backend Tool Schema Registry and the durable Session Store. After asynchronous discovery it re-reads the Session and rejects stale revision or destination results. Missing adapters and malformed declarations fail closed.

This is composition infrastructure only: no concrete remote OpenAI/Ollama discovery implementation is registered, no AgentContainer/RequestWorker/ProviderBridge integration is added, and no negotiated Provider request, Tool dispatch, Operation, Action authorization or Workspace access occurs. The lease is descriptive and in-memory.

Source commits: 121b1bf0dba30fba9981e85c85b34935a91f61fc, 333a4b87981250cb9b5150c77f55607332d0c2ae, d8d4243fcad1c4b4d19cff232c608b4e4beb21bc, caf1c19a5c766eba9dd08bd1b3b3b1ab28f4bf0d. Regression source commit: 46af5150540fc9431a63cd043de1074d11ae8f6d. Validation: NOT RUN by explicit request; no PASS is claimed. CU-B remains partial.


### ADR-080 implementation note — CU-B Request-fenced capability lease completion (2026-11-30)

**Decision refinement:** Capability discovery is bracketed by the existing RequestStateManager Computer Use cancellation/deadline/identity fence. The exact Request/Conversation/Provider/Model/fingerprint binding is checked before discovery and after its asynchronous completion. The post-await callback re-reads the durable Session and validates the lease revision while the Request lock is held. Provider/network I/O remains outside the lock.

**Rationale:** A Session-only re-read does not serialize lease publication against parent Request cancellation or terminalization. The Request fence closes that publication race without holding the lock across network I/O.

**Consequences:** A stale Session, changed destination, cancelled/terminal Request or elapsed Request deadline fails closed. The lease remains descriptive and in-memory. No concrete remote discovery adapter, production RequestWorker/ProviderBridge context wiring, Tool dispatch, Operation or Action authority is added.

**Status:** Source and regression code committed; validation NOT RUN by explicit request. No PASS is claimed.

## 2026-11-30 — ADR-080 CU-B selected Chat specialty eligibility

The trusted capability-profile resolver now requires the exact enabled API/Local Provider definition bound to the Session to declare either `chat` or `text-generation` before it can receive a Computer Use Tool profile. This aligns CU-B eligibility with the existing Add Model **Text & conversation** specialty and prevents a Coding-only, Research-only, Vision-only or otherwise non-chat Provider from entering the text Tool transport path merely because its protocol adapter is configured.

Specialty metadata is an eligibility signal only. It does **not** establish Tool Calling support, select a Tool adapter, expand the Backend Tool Schema Registry or grant execution authority. The adapter remains an explicit trusted Provider configuration value from the closed OpenAI Chat Completions / Ollama Chat pair catalogue. Provider wire declarations remain untrusted and are intersected with the Backend-owned schema ceiling. Tool admission remains separate from dispatch, Operation/Action authorization and Workspace access.

Regression source adds negative cases for empty, Coding-only and Research-only capability declarations. Validation was NOT RUN by explicit request; no PASS is claimed.

**Status:** Source and regression code committed; validation NOT RUN by explicit request.

## ADR-081 — Provider output-only request contract (2026-11-30)

**Decision:** Web/Cloud Providers do not classify original user requests. Generic requests bypass Provider-backed semantic admission and continue unchanged through the local request path. Explicit local project prefixes retain the existing deterministic local admission behavior. Every text request sent through ProviderBridge is wrapped in a single output-only instruction contract that requires the requested artifact/answer only, forbids unsolicited prefaces/conclusions/follow-up offers, and follows explicit user output formats. Internal lifecycle metadata remains transport-only and is not interpolated into prompt text.

**Context:** The former Provider-first admission flow sent user prompts to a Provider for CHAT/QUESTION/TASK/PROJECT classification and then issued a separate request. ProviderBridge also included the interaction kind in the response prompt and carried broad media-oriented instructions that could lead to unnecessary commentary.

**Rationale:** Request classification is not a Provider responsibility. A single deterministic output contract reduces extra prose and keeps the original user request authoritative. Explicitly requested explanations remain valid output; the contract suppresses only unsolicited explanation.

**Consequences:** Generic requests no longer depend on Provider classifier confidence or classification retries. Response/action parsing and the ActionProtocol → ActionValidator → ActionExecutor security boundary remain in place. Local validation and live WebView E2E are required before acceptance.

**Status:** IMPLEMENTED IN SOURCE / NOT LOCALLY VALIDATED.


## ADR-080 amendment — fail closed when Session-admission failure cannot terminalize its Request (2026-12-01)

**Decision:** If durable Task-level Session creation fails, TaskRunner MUST check the result of transitioning the owning Request to failed. A false result MUST be reported as computer_use_session_admission_terminalization_rejected; an ordinary exception MUST be reported as computer_use_session_admission_state_unavailable. The result MUST expose request_terminalized=false unless the Request transition returned true. Session-admission diagnostics MUST contain only Request ID and exception type; exception messages and tracebacks MUST NOT be logged.

**Context:** The Session-creation exception path previously used logger.exception and ignored the boolean/exception outcome of RequestStateManager.update_status. This could disclose storage details and report a failed admission while the durable Request remained non-terminal.

**Rationale:** A failure response is not evidence that the parent Request was durably terminalized. CU-E must preserve this distinction and must not continue to Worker admission when either Session creation or its compensating Request transition is uncertain.

**Consequences:** The path now reports a stable unavailable/rejected state when Request terminalization cannot be confirmed and does not reach Worker submission. This does not create a cross-store transaction or repair a Session event that may have been fsynced before a later snapshot-write failure.

**Status:** Source and regression code committed on main; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## ADR-080 amendment — recover interrupted Task-level Session admission (2026-12-01)

**Decision:** During Request startup recovery, a Request in `created` state MUST be failed as an interrupted admission only when it is a Task-level Computer Use Request with a complete persisted binding: Computer Use enabled, non-empty conversation/provider/model identities, and a lowercase 64-character Provider fingerprint. The manager MUST re-read the live Request under the admission lock and revalidate the same predicate before persisting. Ordinary Requests and local-chat Computer Use registrations without the Task-level binding MUST remain untouched.

**Context:** TaskRunner persists the parent Request before creating the durable Session. A process interruption or SessionStore failure after the SessionCreated event is durable but before Request admission advances can leave a created Request and a created Session. The existing restart recovery handled queued/running Requests but left this Task-level admission window unclassified.

**Rationale:** A created Task-level Request cannot have crossed Worker admission. Failing it during startup is safe, and its existing terminal callback reconciles the matching Session from the durable Request identity. Session reconciliation preserves the active-Operation fence and never fabricates an Operation outcome.

**Consequences:** Startup recovery now assigns the stable reason `computer_use_session_admission_interrupted`, persists the Request as failed, and invokes the existing terminal callback. The callback reconciles a matching created Session to a terminal Session event; a mismatch or storage failure remains fail-closed and enters the existing terminal-cleanup retry path. This is a recovery protocol, not a cross-store transaction.

**Status:** Source and regression code committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## ADR-080 amendment — isolate each startup Request recovery candidate (2026-12-01)

**Decision:** `RequestStateManager.recover_interrupted_requests` MUST snapshot each Request independently while holding the admission lock. A non-dictionary state, invalid Request-store key, key/state Request-ID mismatch, or ordinary exception during one candidate's deep copy MUST be logged with metadata-only diagnostics and skipped. It MUST NOT abort recovery of independent Requests. Before terminalizing a candidate, the live Request MUST be re-read under the admission lock and its Request ID and status MUST still match the candidate identity.

**Context:** Feedback snapshot enumeration already isolated individual malformed Request records, but the general startup interruption-recovery pass still deep-copied the entire Request mapping in one list comprehension. A single uncopyable in-memory field could therefore abort startup recovery before unrelated valid queued/running or interrupted Task-level admission Requests were considered.

**Rationale:** Every startup recovery pass needs the same per-record fault isolation. The durable state of one malformed Request must not block lifecycle recovery for independent Requests, and a stale or mismatched key must never be terminalized under another Request identity.

**Consequences:** Recoverable candidates are isolated individually; invalid/unreadable records remain unchanged and are skipped for that pass. Live identity/status are revalidated before persistence. Diagnostics include only a bounded Request ID (or the literal invalid marker) and exception/state type. Process-control BaseExceptions are not caught.

**Status:** Source and regression code committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## ADR-080 amendment — isolate startup Recovery persistence failures (2026-12-01)

**Decision:** The Request startup-recovery loop MUST isolate ordinary persistence failures per candidate. A failed recovery save MUST NOT abort processing of unrelated Requests, and the failed candidate MUST NOT be reflected as transitioned in memory without evidence. Because `RequestStore.save` can raise after the atomic file replacement (for example, during directory fsync), Backend MUST read back the exact Request and confirm Request ID, target status, update timestamp and recovery reason before treating a raised save as committed. If read-back cannot prove the transition, the candidate remains unchanged in memory and is skipped. An uncertain durable-completion write MUST NOT be followed by a contradictory interrupted-failure transition.

**Context:** Candidate snapshot failures were already isolated, but an exception from the per-candidate `store.save` still escaped `recover_interrupted_requests` and could stop recovery of later Requests. The RequestStore implementation replaces the target file before syncing its parent directory, so a raised exception does not necessarily mean the replacement did not occur.

**Rationale:** Recovery must be resilient to one Request's storage fault while remaining truthful about the persistence outcome. A positive read-back is required to reconcile a post-replace error; absent that evidence, preserving uncertainty is safer than mutating memory or overwriting a potentially completed Request.

**Consequences:** Recovery terminalization and durable-completion recovery use a bounded persistence/read-back helper. Unconfirmed writes are skipped independently with metadata-only diagnostics. A confirmed post-replace transition updates in-memory state and proceeds with the existing terminal callback. This remains a single-Request-store read-back check, not a cross-store transaction or exactly-once guarantee.

**Status:** Source and regression code committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## ADR-080 amendment — validate Request-store identity during startup snapshot enumeration (2026-12-01)

**Decision:** `RequestStateManager.snapshot_requests` MUST reject invalid Request-store keys and any candidate whose embedded `request_id` does not exactly match its store key. Ordinary exceptions raised while reading that identity MUST be isolated per candidate, logged with only the bounded store key and exception type, and skipped without aborting independent snapshots. Process-control `BaseException` subclasses MUST propagate.

**Context:** Startup feedback recovery enumerates Request snapshots before the central resume path re-reads durable state. The snapshot method previously copied dictionary-shaped values without proving that the embedded Request identity matched the mapping key. A corrupted or manually inconsistent in-memory mapping could therefore introduce a candidate under an identity different from its storage slot.

**Rationale:** Candidate enumeration must preserve the same key-to-record identity invariant enforced by live startup terminal reconciliation. Filtering at the snapshot boundary prevents ambiguous records from entering recovery bookkeeping while retaining per-candidate fault isolation.

**Consequences:** Invalid keys, unreadable identity fields and key/state identity drift are skipped with metadata-only diagnostics. Independent valid snapshots remain deep-copied under the admission lock and still require the full central feedback proof and Worker admission fences. No Provider/Tool/Action replay or execution authority is added.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. ADR-080 CU-E remains PARTIAL.


## ADR-080 amendment — require built-in string identity at startup snapshot boundary (2026-12-01)

**Decision:** Startup Request snapshot enumeration MUST accept only exact built-in string types for both the Request-store key and embedded `request_id`. The embedded value MUST be type-checked before equality; arbitrary objects and string subclasses MUST NOT execute custom comparison behavior while recovery candidates are being enumerated. Invalid identity representations are skipped as mismatches, while independent valid candidates continue.

**Context:** The existing snapshot identity fence checked key/state equality after reading the embedded field. Equality itself can invoke user-defined `__eq__` for arbitrary objects or string subclasses, allowing ordinary exceptions or unexpected code execution to escape the per-candidate identity-read boundary.

**Rationale:** The Request ID contract is a canonical bounded string identifier. Requiring the built-in representation makes the equality operation deterministic and side-effect-free at this trust boundary.

**Consequences:** Non-built-in-string keys and embedded IDs fail closed before equality; malformed candidates are not copied or returned. Existing lock consistency, per-candidate fault isolation, metadata-only diagnostics and downstream central proof requirements remain unchanged. No replay or Provider execution authority is added.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. ADR-080 CU-E remains PARTIAL.


## ADR-080 amendment — exact identity at refused feedback-claim cleanup (2026-12-01)

**Decision:** `RequestStateManager.clear_computer_use_feedback_preparation` MUST require exact built-in string types for its Request ID, Operation ID and feedback digest inputs. It MUST type-check the stored Request ID, lifecycle status, feedback Operation ID, feedback digest and feedback-claim state before equality. The stored Request record MUST be a built-in dictionary. Invalid representations MUST fail closed without invoking custom comparison behavior or mutating/persisting Request state.

**Context:** The refused-dispatch cleanup path already matched the full Request/Operation/digest/queued claim, but its lower-level guard still accepted string subclasses and compared stored claim fields before proving their representation. This left a gap after TaskRunner exact-claim cleanup checks.

**Rationale:** The exact-identity invariant must extend through the final cleanup boundary. A known Worker refusal may release only the exact unqueued claim; malformed or custom-comparison values cannot prove that identity.

**Consequences:** Cleanup is deterministic and fail-closed for malformed input or persisted claim fields. A successful cleanup still performs one Request-store transition from queued to awaiting_computer_use. Ambiguous Worker submission continues to preserve its claim and cannot be cleaned or replayed automatically.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `5ec77784da0786d142c0315a00d29193f07c3845`.
Regression commit: `3cc72a7bde561e1535a906f1f9e823a070f63e12`.


## ADR-080 amendment — exact identity at standalone feedback-claim preparation (2026-12-01)

**Decision:** The compatibility helper `RequestStateManager.prepare_computer_use_feedback` MUST accept exact built-in string Request ID, Operation ID and feedback digest inputs. Its stored Request must be a built-in dictionary; stored Request ID and lifecycle status must be exact built-in strings before equality; optional Operation-scope and existing feedback Operation IDs must be `None` or exact built-in strings before comparison. Invalid representations fail closed without mutation or persistence.

**Context:** The canonical atomic scope-release/feedback-claim transition already enforces exact identity, but the retained standalone preparation helper remained a weaker alternate mutation boundary.

**Rationale:** Every callable feedback-claim mutation primitive must preserve deterministic identity semantics, even when it is not used by the production TaskRunner path.

**Consequences:** The helper rejects string subclasses and arbitrary stored identity values before comparison. It remains compatibility-only: production CU-E MUST continue to use `release_operation_scope_and_prepare_computer_use_feedback` so scope release and claim persistence share one durable Request write.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `b8f1d643bafb81b9c70a97e2add0ea058e9099d4`.
Regression commit: `1b09016f6eed4abeb97445d98ed611fd9a235139`.


## ADR-128 — Diffusers offline bundle Consent and private archive intake

See [ADR-128](architecture/ADR-128-diffusers-offline-bundle-consent.md). The transferred Diffusers archive uses a source-specific offline_bundle Consent identity and private digest-addressed intake. Archive integrity alone does not authorize execution: approval remains blocked until wheel security review and deny-network isolation gates pass.


## ADR-080 amendment — exact lifecycle state at atomic feedback claim and Worker admission (2026-12-01)

**Decision:** The atomic Operation-scope-release/feedback-claim transition and the final Worker dispatch-admission fence MUST require a built-in Request dictionary. The claim transition MUST type-check the stored Request ID and lifecycle status as exact built-in strings before equality, require `status=awaiting_computer_use`, `computer_use_enabled is True`, and `computer_use_execution_admitted` absent/`None` or exactly `False`, and validate optional Operation/feedback Operation IDs as `None` or exact built-in strings. Worker admission MUST independently require exact built-in Request ID, status, feedback Operation ID, digest and claim-state strings, `status=queued`, `computer_use_enabled is True`, and an absent/`None` or exactly `False` `computer_use_execution_admitted` value before invoking its callback.

**Context:** Existing fences validated Request/Operation/digest identity fields but compared the stored lifecycle status and feedback-claim state without first validating their representation. They also accepted non-`True` execution-admission values as equivalent to not admitted. A custom mapping could execute accessor code, and a custom string could execute equality at the final mutation/registration boundary.

**Rationale:** Every read of durable state at the atomic claim and Worker registration boundary is a fresh trust boundary. Identity validation alone is insufficient if lifecycle or admission-state values remain malformed.

**Consequences:** Malformed mappings, string subclasses and inconsistent execution-admission state fail closed before Request persistence or Worker callback execution. The single durable Request write, cancellation lock, Session guard and at-most-once ambiguous-submission semantics remain unchanged; no exactly-once Provider guarantee is introduced.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `791fdbd2da8da992079fec2f839bfbda43855498` (follow-up preserves the existing absent/`None` execution-fence semantics).
Regression commit: `5d214adf05e8e6f05ae7a2bb5d69494bea94e703`.


## ADR-080 amendment — exact identity and feedback-claim metadata at startup recovery (2026-12-01)

**Decision:** Startup Request recovery MUST accept only exact built-in string store keys, built-in Request dictionaries, and exact built-in embedded Request ID and lifecycle status values before equality or lifecycle classification. It MUST revalidate the live Request dictionary, Request ID and status under the admission lock before persistence. The specialized interrupted-feedback classification MUST require exact built-in feedback-state, Operation ID and digest strings before comparison/format validation.

**Context:** The normal feedback claim and Worker admission paths had exact-type fences, but startup recovery still accepted string subclasses through `isinstance` and compared embedded identities/status/feedback state before proving their representation. That could execute custom comparison behavior or incorrectly classify malformed durable claim metadata.

**Rationale:** Startup recovery is a privileged lifecycle mutation boundary. Its snapshot and live compare-and-persist checks must be at least as strict as the normal admission path; malformed feedback evidence must never be mistaken for a valid at-most-once claim.

**Consequences:** Invalid Request mappings/identities/statuses are isolated and skipped. Malformed feedback claim metadata receives only generic interrupted-Request recovery, while a fully valid claim is terminalized with the specialized interruption reason and never replayed. Independent candidates continue through recovery.

**Status:** Source and regression committed on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `070a1e1c564a7b9aef3e1bb7285c8e56c0c71ca3`.
Regression commit: `2cce58020086d7ad67fdb40ac7f46ff50f607b60`.



## ADR-080 amendment — exact built-in snapshots at feedback-resume admission (2026-12-01)

**Decision:** The central CU-E feedback-resume path MUST require exact built-in dictionaries for the parent Request snapshot and owning Session snapshot. The final Worker Session re-read MUST independently enforce the same rule. Session resource-budget metadata MUST be an exact built-in dictionary before equality comparison. Custom mapping subclasses MUST fail closed before feedback proof reads or Worker admission.

**Context:** Exact built-in identity strings were already enforced at the central resume entry, and custom Request mappings were rejected in startup recovery and atomic Request mutation paths. The central resume and final Worker Session guard still accepted dictionary subclasses, allowing overridden accessors to execute while reading durable proof fields.

**Rationale:** Durable Request/Session snapshots are security-sensitive evidence. Their access semantics must be deterministic and must not invoke custom mapping behavior at admission boundaries.

**Consequences:** Custom Request/Session mappings are rejected before downstream feedback proof or admission work. A custom final Session snapshot is treated as an unavailable guard proof; the durable queued feedback claim remains preserved and the parent Request follows the existing fail-closed Worker rejection path. This does not change the at-most-once/uncertain-submission rule or claim exactly-once Provider execution.

**Status:** Source and regression committed directly on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commits: `581907f7b26f6380aeb5eead0e77a95ba5e1deef` (initial fence), `5ee2221c4b7e4354fe03a2cc593b9e4593e100ca` (final Worker guard classification correction).
Regression commit: `466296c85d382005837bc7ae7619732647bdf456`.


## ADR-080 amendment — exact built-in canonical JSON tree for digest-bound feedback (2026-12-01)

**Decision:** Both persisted Operation-feedback validators MUST reject any feedback value that is not an exact built-in JSON tree before inspecting fields or comparing its digest. The tree is limited to exact built-in dictionaries, lists, strings, integers, floats, booleans and None; dictionary keys must be exact built-in strings. Cycles, non-JSON values, custom subclasses, depth greater than 32 and more than 4096 visited values fail closed. The top-level feedback projection must be an exact built-in dictionary. Canonical serialization continues to reject non-finite numbers.

**Context:** CU-E already fences the outer Event Ledger, event, payload and feedback projection containers. However, the digest validator accepted generic Mapping/list subclasses within the feedback projection, including nested Action outcome objects. A digest over permissively serialized custom structures is not a deterministic built-in canonical JSON proof.

**Rationale:** Feedback digest validation is part of durable authorization evidence. Every nested value must have deterministic built-in JSON semantics; custom accessors, iteration and scalar conversion must not execute while validating the proof.

**Consequences:** Both Operation feedback and approval-rejection feedback are checked as bounded built-in JSON trees before schema access and SHA-256 recomputation. Malformed trees fail before Request claim/terminalization, Worker admission or Provider continuation. The feedback schema and at-most-once/uncertain-submission policy remain unchanged.

**Status:** Source and regression committed directly on main; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: 1feeae643c3ef8b8dd78a396a26b36c1d7fb4b9b.
Regression commits: 2c69c084fd3638c22b43c0bb84ad26ada310c213, 05ed42b2f0014b77626c048f2717a658697a8570, 4f244932888b89fc660e3f251900099682efbb00.


CU-E bounded traversal follow-up: the canonical JSON tree walker now checks remaining node budget before expanding each built-in container, preventing an oversized list/dictionary from causing an unbounded traversal-stack allocation. Added a wide-tree regression source. Source follow-up: a20a6e7221842b46f9654340b31859a4b6e7c89c. Regression follow-up: 128aa3d0eb83818f71cfa1f8572036da6ab629c6. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


CU-E traversal-budget correction: the bounded walker now accounts for both already-pending nodes and the next container's children before expansion, so aggregate breadth cannot exceed the 4096-node work bound. Regression source covers nested breadth in addition to a wide single container. Source follow-up: d2f75f8ca409c47b7eb33e85c5175088f875d495. Regression follow-up: 4ccf1596ca2faa6d5a88f77c4455ae46c0e63a12. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


Regression fixture refinement: the nested-breadth case now exceeds the aggregate 4096-node bound after accounting for the enclosing feedback object and sibling values. Regression source commit: 20464e09fe160a76030249d2c506127d2a97e30d. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## ADR-080 amendment — bounded source-snapshot proof for feedback construction and Operation reconciliation (2026-12-01)

**Decision:** The Operation-feedback and approval-rejection feedback builders MUST accept only exact built-in Session/Operation dictionaries and validate their complete source snapshots as bounded canonical JSON trees before field access. Their replay validators MUST independently validate the exact built-in Session snapshot and exact built-in Operation identity/status/digest arguments. Cross-store terminal Operation reconciliation MUST validate Request, Operation and fresh Session snapshots before reading proof fields, and MUST validate the complete prior Session event ledger before accepting OperationVerified/Reconciled evidence.

**Context:** The persisted feedback projection already had a bounded canonical JSON validator, but its source builders accepted generic Mapping objects and used permissive isinstance checks for nested Operation data. The cross-store reconciliation path also read Request/Operation/Session fields and searched prior events without applying the same exact built-in snapshot/ledger rules used by TaskRunner feedback resume.

**Rationale:** Durable feedback construction and reconciliation are authorization-sensitive boundaries. A custom mapping accessor, scalar subclass or malformed historical event must not participate in proof construction or authorize release of an active Operation fence.

**Consequences:** Malformed source snapshots and reconciliation ledgers fail closed before Session event append, Operation-scope release or Provider feedback. The existing verifier catalogue, terminal evidence requirements, digest schema, Session revision/CAS behavior and at-most-once continuation claim are unchanged. No additional Action, Operation or replay authority is introduced.

**Status:** Source and regression code committed directly on main; tests and static validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commits: 29a73a57f38113e50c79930e212ccd554903ffcb, a2b7373efd2e21e55362d1dc640d5e65d47562df.
Regression commits: 777031c18511cb22d1ed5aee1f165ca89b4950cd, 1c6b610385d6b8fbad48e3ae8fc7bc339be101fd, 3477a8b7b028d15d6605b8dc175ef1f03e776945.


## ADR-080 amendment — exact Request/Session snapshots for terminal lifecycle reconciliation (2026-12-01)

**Decision:** The shared Request/Session binding assertion MUST accept only exact built-in dictionaries and exact built-in strings for all immutable binding fields before equality. Terminal Request-to-Session reconciliation MUST validate the bounded canonical JSON shape of the complete Request and freshly loaded Session snapshots before lifecycle reads or event writes. An executing Session's active Operation ID MUST be an exact built-in string before creating ReconciliationRequired.

**Context:** The terminal Operation reconciliation path had been hardened, but terminal Request reconciliation and the shared binding helper still used permissive mapping/string checks. This left cancellation, rejection and failure cleanup with a weaker source-snapshot boundary.

**Rationale:** Every cross-store terminal transition must establish the same immutable Request/Session identity proof before changing durable Session state. A malformed snapshot cannot authorize cancellation intent, Operation reconciliation fencing or terminalization.

**Consequences:** Custom mapping/scalar values fail closed before Session event writes. Existing revision/CAS, cancellation intent, active-Operation uncertainty and no-replay behavior are unchanged.

**Status:** Source and regression code committed directly on main; tests and static validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: cca24399e93ded3a0425716a2a0d51cefce36b62.
Regression commit: 20793cae1a0f61c94a6cab95d616b16f3d5933e2.

## ADR-080 amendment — exact Session lifecycle scalar proof at feedback boundaries (2026-12-01)

**Decision:** CU-E MUST validate exact built-in Session lifecycle scalar representations before equality at every feedback authorization boundary. Session ID, lifecycle status and cancellation state MUST be exact built-in strings; revision MUST be an exact positive built-in integer; active Operation/Iteration/Provider-interaction/Tool-call IDs MUST be `None` or exact built-in strings. The initial Session snapshot and every fresh snapshot used by terminalization, atomic claim preparation and final Worker admission MUST satisfy this rule.

**Context:** Exact built-in dictionary checks prevent custom mapping accessors, but a built-in dictionary can still contain arbitrary scalar objects. Comparing a custom revision/status/identity value before checking its type can execute caller-defined equality at the last durable admission boundaries.

**Rationale:** Session revision and lifecycle comparison is authorization evidence. It must remain deterministic and side-effect-free, including when persisted or adapter-returned values are malformed.

**Consequences:** Malformed scalar values fail closed before Request scope release, feedback claim persistence or Worker registration. Existing immutable binding, revision compare-and-claim, atomic Request-store save and at-most-once/uncertain-submission semantics are unchanged. No exactly-once Provider guarantee is introduced.

**Status:** Source and regression committed directly on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commits: `d9d1ed08c89f248e8f29e1eb4b318d2435f71880`, `d235f6b2f9b371854fcec29dadc22fb68d1ddb1e, `2b4464a40d37b071a85bb27f29d5b92b19409c54``.
Regression commit: `45b8fa93e6dfcce63acfa31a47d01a816b2092b8`.

## ADR — Project- and Conversation-owned context; Provider statelessness (2026-12-01)

**Decision:** Context ownership is determined by the user-facing scope, never by the selected Provider. Main-screen Chat uses one durable transcript/context per Conversation ID. Project execution history uses one durable ProjectContext per Project ID. Providers are stateless execution adapters with respect to MYAGENT memory and must not own or share application context across Conversations or Projects.

**Context:** The global ExecutionEngine previously reused one default ProjectContext for every project execution, while a global ContextEventListener appended Provider/action events from all requests into that same default context. This allowed cross-project history contamination. Response-only CHAT/QUESTION requests also created Project task-history entries even though their prior-turn context was separately assembled from the ConversationStore.

**Rationale:** Memory boundaries must follow the user's Chat/Project lifecycle. A Conversation can be deleted independently, and its transcript must no longer contribute to future turns. Project history must remain attached to its owning Project. Provider identity, switching, and routing must not change memory ownership.

**Consequences:** ExecutionEngine resolves ProjectContext by Project ID and records project execution metadata in that scope. Response-only Chat/Question requests do not write Project task history or return unrelated Project context; their history is assembled only from the explicit Conversation ID. The global event listener that wrote into the default Project context is no longer subscribed in production; execution metadata is recorded at the project-scoped execution boundary. ConversationStore remains responsible for per-Conversation transcript persistence and deletion.

**Status:** Source and regression tests committed on main; local validation pending. Existing persisted default-project history is not migrated or deleted by this change.

## ADR — Conversation ID gates ProjectContext persistence for Chat requests (2026-12-02)

**Decision:** A Request with a non-null `conversation_id` MUST NOT read from or persist execution metadata to `ProjectContext`. `RequestWorker` propagates this ownership fact to `ExecutionEngine`, which uses a request-local transient context. The Request continues through its existing Provider and validated Action lifecycle; context ownership must not be used as an execution-authority or semantic-intent signal.

**Context:** Generic Provider requests now pass through local admission unchanged and use the normal `execution` transport contract. The previous response-only ProjectContext exclusion depended on `semantic_intent.requires_execution is False`, but the current generic admission boundary intentionally returns no semantic intent. Consequently, a Conversation-bound Chat request could be treated as an ordinary Project task for context persistence even though its transcript is owned by `ConversationStore`.

**Rationale:** Context namespace is selected by the user-facing lifecycle, not by Provider, transport label, or inferred request semantics. A Conversation ID is the explicit ownership key already validated and persisted in Request state. Suppressing ProjectContext reads/writes for those requests closes the memory-boundary gap without reintroducing retired Provider classification or disabling legitimate Actions requested from Chat.

**Consequences:**
- Conversation-bound Requests do not resolve a durable ProjectContext and cannot append task, decision, file-change or Provider-history metadata to a Project.
- The normal Provider `execution` interaction and ActionProtocol → ActionValidator → ActionExecutor path remain unchanged.
- Requests without a Conversation ID retain ProjectContext behavior.
- The transient context is request-local and non-persistent; it supplies the existing execution interfaces without exposing unrelated Project history.
- Local regression validation is required before acceptance.

**Status:** Source and regression tests committed on `main`; developer-local validation pending.

---


## ADR-080 amendment — preserve terminal cleanup after initial Request snapshot-copy failure (2026-12-02)

**Decision:** Startup Request snapshot enumeration MUST isolate a failed candidate copy and retain an eligible terminal Computer Use Request in the in-process terminal cleanup retry set. Eligibility requires an exact built-in Request dictionary, `computer_use_enabled is True`, and an exact built-in terminal status string.

**Context:** `reconcile_terminal_requests()` receives the output of `snapshot_requests()`. The latter already deep-copies and isolates each Request. If that first copy fails, the candidate never reaches the later live-state copy guard that previously populated `_terminal_cleanup_pending`, so a terminal cleanup callback could be omitted without a retry marker.

**Rationale:** Per-candidate isolation must not silently convert a transient/unreadable snapshot into permanent omission of terminal cross-store cleanup. The Request remains unchanged and no callback runs from the failed snapshot pass; the existing retry sweep owns later attempts.

**Consequences:** `snapshot_requests()` records only eligible terminal Computer Use Request IDs in the existing process-local retry set when its per-candidate copy fails. Independent candidates continue. The retry sweep still copies state under the admission lock and runs cross-store callbacks outside it. This does not add durable retry state, cross-store atomicity, Provider continuation, or action replay.

**Status:** Source and regression committed directly on `main`; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `25eb26babdac6914b2835c7f2027faa3cd911c48`.
Regression commit: `e5164c8470d681207573a4f331b2c4d5a6edf7ec`.


## ADR-080 amendment — CU-F Workspace mutation requires a separate explicit Operation approval (2026-12-02)

**Decision:** Every Workspace mutation initiated through CU-F MUST be represented by a Backend-owned, immutable, bounded Operation and MUST receive a separate explicit user approval before any mutating Action is admitted or executed. The user's Task request, Provider Tool Call, proposed diff, or prior approval for a Computer Use UI Operation MUST NOT imply Workspace mutation consent.

1. Read-only Workspace inspection and file reading may use the independent Local Agent boundary only after Request/Session identity, workspace binding, path containment, output bounds, cancellation and deadline checks.
2. `propose_workspace_changes` is proposal-only. It MUST NOT write files, create directories, move/delete files, launch processes, or execute tests.
3. A Workspace mutation proposal MUST bind the exact Request, Session, Conversation, Provider/Model, Workspace identity, canonical ActionProtocol payload, allowed paths/effects, policy fingerprint, deadline and content/diff digest into one immutable Operation envelope.
4. The Operation MUST remain pending until an explicit user decision is durably recorded. Only the exact approved Operation digest may reach ActionProtocol → ActionValidator → ActionExecutor through the trusted Local Agent. Provider-supplied approval state is never trusted.
5. Any changed path, content, Action type, effect, Workspace identity or material scope expansion requires a new Operation and a new explicit approval. Rejection, expiry, cancellation, stale revision, or identity mismatch fails closed.
6. `run_workspace_tests` is execution, not observation: it MUST use a separately approved bounded Operation and the existing Local Agent/ProcessManager policy. No shell, arbitrary executable, or Provider-selected command authority is introduced.
7. The existing Computer Use Operation approval does not authorize Workspace Actions; the two boundaries remain independently approved and may be consumed sequentially by one Task.

**Consequences:** CU-F may reuse the existing ActionProtocol, ActionValidator, ActionExecutor, WorkspaceManager and ProcessManager, but MUST NOT create a parallel filesystem/process execution path. Tool schemas alone do not enable dispatch. The trusted consumer must verify the exact durable approval and Operation binding before dispatch.

**Status:** Product Owner decision confirmed. Partial source implementation now exists for bounded read-only Workspace inspection/reading and the separate immutable Workspace proposal/approval boundary. Workspace Action execution, test/process execution, full recovery and validation remain pending; CU-F is not complete.


## ADR-080 CU-F implementation progress — independent Workspace proposal approval (2026-12-02)

The source now implements the side-effect-free `propose_workspace_changes` Tool, a separate durable Workspace Operation namespace, ActionProtocol canonicalization and Workspace-relative path derivation, exact-digest authenticated Desktop approval/rejection endpoints, and terminal Request cancellation of pending/approved proposals. The Workspace Operation record is distinct from the Computer Use UI Operation record, so one approval cannot authorize the other.

This is only the proposal/approval source slice. No Workspace mutation or test process is dispatched yet; `execute_workspace_action` and `run_workspace_tests` remain unavailable until trusted at-most-once admission, ActionValidator/ActionExecutor and ProcessManager paths plus unknown-outcome recovery are implemented. Tests and static validation NOT RUN by explicit instruction.

## ADR-080 CU-F implementation progress — durable single-consumption claim (2026-12-02)

The separate Workspace Operation store now contains source-level claim/result transitions: only an exact approved digest and matching Request/Session/Conversation/Workspace/policy binding can move to `executing`; repeat claims fail closed; a known result is persisted only for the active exact-digest claim; interrupted claims may be converted to `outcome_unknown` and are never replayed. Regression source covers one-time claim, stale policy rejection, unknown-outcome recovery and exact-digest terminalization.

This does not enable Action execution. The store lock is process-local, so cross-process/multi-worker exclusion and startup recovery wiring remain open before the execution handler can be registered. `execute_workspace_action` and `run_workspace_tests` remain unavailable. Validation NOT RUN by explicit instruction.

## ADR-080 CU-F progress — cross-process Workspace Operation ledger lock (2026-12-02)

The Workspace Operation store now serializes all ledger transactions with a persistent OS-level lock file in addition to its process-local lock. POSIX uses `flock`; Windows uses a one-byte `msvcrt` lock. The opened lock descriptor is checked as a regular file, symlink following is disabled where supported, and unsupported OS locking fails closed. Regression source exercises simultaneous claim attempts from two spawned processes and expects one winner.

This does not yet establish execution-worker leases or startup recovery safety. Recovery cannot be wired as an unconditional startup sweep because another process may own a live `executing` record. ActionExecutor/ProcessManager dispatch remains unconnected; execution Tools remain unavailable. Validation NOT RUN.

## ADR-080 CU-F — closed Workspace Action parameter schema (2026-12-02)

**Decision:** The Provider-facing proposal schema uses a bounded closed `parameters` object with explicit properties, required list and `additionalProperties=false`. Since it represents a union of fields, the trusted Store enforces exact per-Action required/allowed keys before deriving paths or issuing a digest.

**Rationale:** Closed Provider input plus action-specific trusted validation prevents arbitrary keys and cross-Action parameter smuggling while retaining ActionProtocol canonicalization.

**Consequences:** The five Workspace Actions have exact parameter contracts; content is bounded; optional prior digest is lowercase SHA-256. No ActionExecutor/ProcessManager dispatch is enabled.

**Status:** Source and regression committed on main; local validation pending developer execution.


## ADR-131 — Ad-hoc macOS development profile without App Group provisioning (2026-12-02)

### Decision

Support a development-only, non-executing macOS XPC profile that can be built and exercised locally without a paid Apple Developer Program membership, subject to target-host verification. This profile MUST retain App Sandbox on the XPC service and inherited Worker, MUST NOT grant network or user-file entitlements to either, and MUST keep execution_enabled=false unconditionally. It MUST NOT execute CPython, pip, wheels, or any package-controlled code.

The development profile MUST NOT request the production App Group entitlement. Its staging root is a private directory inside the XPC service's own sandbox container; Runner accesses it only through the bounded XPC API. The service and Worker remain separate signed bundle products. Ad-hoc signing is permitted only for this local non-executing profile. Its peer check must bind the exact expected code-signing identifiers and reject unsigned peers; it is explicitly not equivalent to the production Team-ID trust policy.

The production profile remains Team-bound and retains strict Worker signature/entitlement verification, inherited App Sandbox and no network-client entitlement. Its App Group now uses the macOS team-prefixed identifier specified by ADR-132, without Developer Portal registration or provisioning. Only that Team-signed production profile may be considered for future package execution, and only after the existing security and target-host acceptance gates pass.

### Context

ADR-129 selected a dedicated XPC App Sandbox boundary and a shared App Group container for production staging. At the time ADR-131 was drafted, the registered group identifier required provisioning and blocked local development with a free Personal Team. ADR-132 subsequently adopted the macOS team-prefixed App Group identifier for Team-signed builds, removing that registration/provisioning dependency while retaining the ten-character Team-ID-bound XPC identity. ADR-131 remains a separate ad-hoc profile design for environments that cannot use a Team-signed build. Removing App Sandbox or falling back to unrestricted in-process/subprocess execution would violate ADR-129 and is not acceptable.

### Rationale

The service's own sandbox container is sufficient for a development-only stage because Runner does not need direct filesystem access: all stage operations already cross the bounded XPC interface. Omitting App Group avoids the production shared-container entitlement in the local profile. Ad-hoc code identity can be used only as a local build/test identity; it is not a production publisher/team identity and cannot authorize package execution.

### Consequences

- Add an explicit build configuration/profile discriminator; never infer development mode from a missing Team ID at runtime in a production build.
- Use the XPC service's private Application Support container as the development staging root. Validate the container root with no-follow metadata checks and retain StageStore's owner markers, quotas, descriptor-relative operations and symlink protections.
- Use exact bundle identifiers for local ad-hoc peer authentication, with unsigned peers rejected. Keep production Team-ID requirements unchanged.
- The Worker runtime probe must still prove App Sandbox enabled, sandbox inheritance enabled, network-client entitlement disabled and execution disabled. A probe pass is not proof of effective filesystem/network policy enforcement.
- Keep all CPython/pip/package execution disabled in the local profile. No Backend installer adapter may treat local capability readiness as install permission.
- Add separate tests for profile selection, service-container path safety, local peer requirements and the invariant that both profiles report execution_enabled=false.
- Verify locally on macOS whether XPC launch, ad-hoc signatures, App Sandbox inheritance and the service container behave as expected. If any requirement cannot be established, the profile remains unavailable; do not remove sandbox entitlements or add an unsandboxed fallback.
- Production Team identity, nested signing, effective App Group entitlement validation, network denial, filesystem confinement and end-to-end install validation remain mandatory before package execution or Registry publication.

### Status

Accepted design; implementation and macOS validation pending. ADR-129 remains authoritative for production isolation. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry activation remain disabled.


## ADR-132 — Team-prefixed macOS App Group for Personal Team compatibility (2026-12-02)

### Decision

Use the macOS team-prefixed App Group identifier `<DEVELOPMENT_TEAM>.dev.miladshz.myagent.offline-runtime` for Runner, OfflineRuntimeService and the inherited Worker/client staging boundary. Derive the value from the effective Xcode `DEVELOPMENT_TEAM` build setting in both entitlements and Info.plists. Runtime code MUST validate that the configured identifier exactly matches the ten-character signed Team ID before resolving the shared container.

### Context

The previous `group.dev.miladshz.myagent.offline-runtime` identifier required Developer Portal registration and a provisioned App Group entitlement, which blocked the developer's free Personal Team setup. Apple's macOS-specific team-prefixed App Group form uses the developer Team identifier as the prefix and does not require registration or a provisioning profile. This exception is macOS-only; it is not portable to iOS-family platforms. See [Apple's macOS App Group container guidance](https://developer.apple.com/documentation/xcode/accessing-app-group-containers).

### Rationale

This keeps the existing shared staging container and XPC architecture while removing the App Group provisioning dependency. It does not weaken the security boundary: Runner, service, Worker and helper remain Team-signed; reciprocal XPC requirements continue to require exact bundle identifiers and the same Team ID; App Sandbox and the Worker inheritance policy remain unchanged.

### Consequences

- The identifier is `<Team ID>.dev.miladshz.myagent.offline-runtime`, without a `group.` prefix.
- Runner Debug/Profile/Release and OfflineRuntimeService entitlements MUST use the same build-setting-expanded identifier.
- Runner and service Info.plists expose the expanded identifier; runtime code compares it with the identifier derived from `MyAgentExpectedTeamIdentifier` before resolving a container.
- OfflineRuntimeClient derives the same identifier from the Team ID passed by the trusted Runner and fails closed if the Team ID is absent or malformed.
- The identifier form is macOS-specific. Other Apple platforms must continue to use their supported registered App Group identifier form.
- Ad-hoc signing does not provide a Team identity and MUST NOT use this profile. ADR-131 remains a separate optional non-executing local profile design.
- `execution_enabled=false` remains invariant. This decision does not authorize CPython, pip, wheel or package-controlled execution.

### Status

Accepted; source and regression changes committed. Xcode signing, effective entitlement expansion, App Group container resolution and live XPC validation require execution on the developer's macOS host.


## ADR-080 amendment — CU-G canonical Provider capability matrix (2026-12-03)

### Decision

Computer Use Provider capability MUST be resolved from one Backend-owned immutable matrix, not from broad Provider specialty metadata, UI declarations, Provider/model self-description, or a candidate adapter's existence. The matrix MUST distinguish Provider class, exact wire protocol/model and concrete adapter family.

- API Tool support is limited to the closed OpenAI Chat Completions v1 and Ollama Chat v1 request/response pairs. Local Tool support is limited to the Ollama Chat v1 pair. WebView and Custom Providers have no Tool adapter in this matrix.
- API Vision is limited to the exact protocol/model allowlist in the matrix. Local Ollama Vision is dynamic and requires a live `/api/show` model capability check plus the existing immediate pre-image-send authorization callback. Local GGUF remains text-only for Computer Use; its separate ordinary-Chat Vision adapter does not widen this boundary. WebView remains text-only with no hidden image or Tool channel.
- A Provider declaration may narrow the trusted Tool profile only. It cannot widen the matrix, the closed adapter registry, or the Backend-owned Tool Schema Registry.
- No automatic Provider fallback or model substitution is permitted. Capability support does not authorize Tool dispatch, Operation approval, Action execution, or Workspace mutation.

### Context

The repository already had independent API Vision model allowlists, live Ollama Vision probing, GGUF ordinary-Chat Vision, and a closed OpenAI/Ollama Tool adapter registry. These facts were not represented in one CU-specific policy boundary. Broad WebView product-specialty metadata includes image-related labels, but those labels are not Computer Use transport support and must not be interpreted as such.

### Rationale

A canonical matrix makes the distinction between declared specialty, implemented transport and runtime model capability explicit. It prevents provider-type/adapter mismatches and keeps dynamic Local Vision evidence separate from static API allowlists.

### Consequences

The new `backend/agent/provider_capability_matrix.py` is the source of truth for CU Tool adapter eligibility and API Vision model eligibility. The trusted Tool profile resolver rejects unsupported Provider-type/adapter combinations before resolving the closed adapter registry. The API Vision adapter delegates model eligibility to the matrix. Ollama continues to perform its live model probe and re-check image-send authorization immediately before dispatch.

### Status

Source and regression tests committed on `main`; local unittest/pytest, Ruff and compileall validation are pending. WebView remains text-only. No Tool/Action/Workspace execution authority is granted.

---

## ADR-133 — Delete the Provider-side ChatGPT conversation after a captured response (2026-12-04)

### Decision

After a WebView Provider response has been fully captured and validated, the Desktop bridge makes one bounded, best-effort attempt to delete the remote conversation that this Request created. Only ChatGPT is implemented. The target is the `/c/{id}` conversation bound to the current Request ID and fresh-thread generation after exact outbound-prompt verification; no other conversation is addressed. Failure (no session, HTTP error, timeout) is logged without prompt/response text and never changes the delivered response.

### Context

ADR/COC-001 T4 isolates requests by navigating to a fresh Provider thread but deliberately left remote history in the account. The developer requested that the Provider-side chat be removed once the answer is received.

### Rationale

This keeps MYAGENT's Backend-owned Conversation as the only context owner and avoids accumulating one remote thread per Request.

### Consequences

The ChatGPT deletion uses the Provider's same-origin, undocumented web API (`PATCH /backend-api/conversation/{id}` with `is_visible:false`, authorized with the page session token); it may break when ChatGPT changes. The page waits (bounded) for ChatGPT to stop streaming, retries the hide request up to three times and verifies the thread is hidden/absent before reporting success. Typical added latency is about a second or two; the worst case on failure is bounded at roughly 20 seconds. The persistent WebKit login is not cleared. Other Providers are unchanged until a verified deletion path is added. This supersedes the "does not delete account state" statement in `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` for ChatGPT conversations only.

### Status

Source committed; local Flutter validation and live ChatGPT acceptance pending.


## ADR-080 CU-I.1 — Native response ingress provenance enforcement (2026-12-04)

**Decision:** Every native Provider Tool response must be normalized into the existing ProviderToolCall v1 and wrapped in a Backend-constructed ProviderToolIntent before Request-bound admission. The original task digest comes from the admitted Session task manifest; the projection digest is computed from the exact outbound Provider prompt before dispatch; the Tool schema digest/version comes from the closed Backend Tool Registry. The intent is matched against the trusted active Session snapshot before the existing admission service is called.

**Rationale:** Provider output is untrusted and must not author its own Request, Session, Provider, model, task or schema provenance.

**Consequences:** No ProviderToolCall v1 or Session event/replay migration is introduced. Admission, TrustedProviderToolConsumer, Operation approval and Action execution remain the sole existing path. Missing or stale provenance fails closed. This integration enables only the reviewed native route; structured-output and mediator routes remain disabled pending their own reviewed implementations.

**Status:** Source committed on main; focused local revalidation pending.
## ADR-080 CU-I.3 Implementation Amendment — Explicit OpenAI structured-output route (2026-12-04)

**Status:** Source-wired on main; developer-local validation pending.

**Decision:** Implement the strict structured-output route only when trusted Provider configuration explicitly sets computer_use_tool_mode=structured_output. The default is native. The only currently supported structured-output transport is openai_chat_completions_v1. The mode is bound through the trusted capability profile and Session-bound capability lease; it is not inferred from Provider response data. AgentContainer selects the corresponding decoder only for that lease. The typed ProviderToolTransportRequest carries the strict closed JSON-Schema response_format, and DynamicHTTPProvider enforces configuration/mode agreement before sending response_format without native tools.

**Security and reuse:** The decoder is bound to the exact negotiated Tool-name set and schema versions, rejects malformed/oversized/ambiguous output, and normalizes one accepted intent into the existing ProviderToolCall v1. ProviderToolResponseIngress constructs the structured_output provenance envelope from the trusted decoder and sends it through the existing Request-bound admission service. No alternate dispatcher, Tool executor, approval authority, free-text parser, silent fallback or automatic route switch is introduced. Native mode remains unchanged and default.

**Acceptance status:** Source and regression tests are committed; local pytest/Ruff/compile validation and live Provider compatibility acceptance are pending. This amendment does not close CU-I.3 acceptance or CU-H.


## ADR-080 CU-I.4 — Trusted optional mediator profile and identity (2026-12-04)

**Status:** Source and regression tests committed; focused developer-local validation PASS (132 pytest tests, 48 subtests, one non-failing AnyIO warning; targeted Ruff clean; Backend compileall clean). Live mediator calls and orchestration remain unvalidated.

**Decision:** Mediator selection is opt-in through the primary Provider's trusted `computer_use_mediator` configuration. Missing or disabled configuration resolves to no mediator. An enabled selection must identify a distinct enabled API or supported local Provider, exact model and explicit configuration revision. Only reviewed text-generation protocols are accepted (OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and local Ollama Chat). The resolver binds a separate immutable mediator role identity and independently reconstructed non-secret Provider fingerprint.

**Credential handling:** Secret references are resolved only for an availability check through the injected ProviderCredentialResolver. Secret values are not copied into the mediator profile, serialized, logged or included in prompts. A configured secret reference without an available resolver/value fails closed. Credential-free Provider endpoints remain possible where the Provider is intentionally configured without secret references.

**Boundary:** This decision adds configuration resolution only. It does not dispatch a mediator request, expose the primary prompt/history, create Tool intents, admit/execute Tools, approve Operations, change primary Request/Session ownership or introduce fallback. CU-I.5 owns bounded orchestration and projection; CU-I.6 owns primary continuation.

**Consequences:** Primary and mediator identities are separately typed and fingerprint-bound. Same-Provider selection, unsupported runtime/protocol, missing/disabled Provider, model ambiguity/drift, stale/cancelled primary Session and credential resolution failure are rejected. No Session event/replay schema or ProviderToolCall v1 contract is changed.

## ADR-080 amendment — CU-I.5 constrained mediator orchestration (SOURCE COMMITTED; VALIDATION PENDING)

CU-I.5 adds an explicit mediator turn only when trusted primary Tool negotiation returns an empty advertised Tool set and the separately configured mediator identity resolves. The route is selected in AgentContainer and handed through ProviderBridge/RequestWorker; it does not catch or convert a failed primary capability handshake into a fallback. DynamicHTTPProvider exposes a dedicated one-shot mediator transport for the reviewed OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat protocols, with a 2,048-token ceiling, 8 KiB projection/output text caps, a 64 KiB response-envelope cap and a maximum 15-second deadline bounded by Request/Session expiry.

The orchestrator projects only the exact admitted Task, validated Task postconditions, authorized application targets and selected Backend Tool Registry schemas. It rejects credential-like Task text, requires exactly one completed strict versioned JSON intent, validates the Tool schema and Task target/postcondition scope, and constructs Backend-owned Tool identity and mediator provenance. A new durable `MediatorInvocationStarted` Session event is committed under the Request cancellation fence before remote submission; it is never rolled back, so uncertain outcomes cannot be replayed in the same interaction. The resulting call is admitted through the existing Request-bound admission and consumed only by the existing TrustedProviderToolConsumer. The mediator receives no dispatch, Action, approval, Workspace or primary-identity authority.

CU-I.5 source and regression tests are committed; local pytest/Ruff/compileall validation is pending. CU-I.6 primary continuation, CU-I.7 Desktop disclosure and CU-I.8 integrated/live acceptance remain open.

---

## ADR-134 — Durable local storage of WebView Provider answer images (2026-12-05)

### Decision

Images shown inside a WebView Provider's chat answer are downloaded by the trusted Desktop bridge **inside the Provider WebView** (so login-protected URLs work), uploaded to a new Backend `AnswerImageStore` through `POST /api/v1/answer-images`, and referenced from the assistant message only by opaque markers `[MYAGENT_ANSWER_IMAGE:ans_<id>:<width>:<height>]` placed at the image's original position, with its rendered size. Provider URLs never enter the response text or transcript. This supersedes the interim URL-embedding of Stage 1 (`<img src=https://…>`), which violated the "Provider URLs never enter the transcript" rule of `provider_output_ingress.py`.

### Context

ADR-related ingest (`/chat-assets/provider-output`) is a narrow exception for explicit image-generation requests: at most 4 images, transient 15-minute lifetime, no size/position metadata. Provider answer images need a durable per-conversation lifetime and a separate, narrower trust path.

### Rationale

A separate store keeps the generated-image exception untouched while giving answer images the lifetime of their conversation. Download inside the WebView is the only place the Provider session cookies exist.

### Security and limits

- Request binding: ingest requires a `running` Backend Request whose Provider matches, not Computer Use, with a conversation ID; images are stored under that conversation only and are read back only with the matching conversation ID.
- Types: JPEG/PNG/WebP only (other types are converted to PNG in the WebView), decoded with the existing bounded pixel/dimension checks; no animated images. At most 12 images per Request, 4 MiB each (16 MiB aggregate per Request in the bridge), 96 images / 64 MiB per conversation, 4096 images / 512 MiB total.
- Stored files are private (`0600`), integrity-checked by SHA-256 on read, and deleted with the conversation (`DELETE /conversations/{id}`).
- Failure is non-fatal: an image that cannot be downloaded or stored is omitted; the text answer is unchanged.

### Consequences

Chat renders markers as inline `AnswerImageView` widgets at the recorded size (scaled down only to fit the column); copy and next-turn prompt context strip the markers. Side-by-side layouts from the Provider page are stacked. Position outside ChatGPT `<AsyncImage>` placeholders is heuristic. Images are not part of the "saved images" library.

### Status

Backend source and tests (`backend/tests/test_answer_image_store.py`) pass locally in the repository environment; Desktop source and tests are committed but not run; live Provider acceptance pending.


## ADR-136 — Local GGUF Computer Use through CU-I constrained structured output (2026-12-06)

### Decision

Local GGUF Providers that declare the Text & conversation specialty may use the reviewed `llama_cpp_chat_completions` protocol, mapped to the existing `openai_chat_completions_v1` adapter pair in **structured-output mode only**. The Backend projects the already-negotiated, Backend-owned Tool Registry into the existing strict JSON Schema envelope. A new GGUF Computer Use inference service starts the verified bundled `llama-server` for one interaction, binds it to a unique private Unix-domain socket (UDS) path ending in `.sock`, authenticates with a per-interaction random API key, sends the exact model and constrained response format, and terminates/reaps the child on every exit path. The pinned llama.cpp revision documents `--host` as accepting UNIX socket paths; HTTPX connects through that socket and no TCP port is opened. The server lease is process-wide and limited to one active GGUF Tool turn.

### Context

The ordinary GGUF text path uses `llama-cli`, which does not implement the OpenAI Chat Completions Tool request/response transport. The existing GGUF Vision path starts `llama-server` for one image request but does not expose Tool Calling. CU-I already owns Tool discovery, request/response contracts, provenance, admission, trusted consumption and continuation; a second dispatcher or an untrusted model-supplied Tool list would violate those boundaries.

### Rationale

Strict structured output uses the existing CU-I OpenAI-compatible response decoder and JSON Schema contract, avoiding dependence on each GGUF checkpoint's native function-call template. The server is used only as an inference transport. It cannot execute Tools, approve Operations or access Workspace. Model path and optional mmproj remain bound to the exact Local Provider configuration and package; server startup is allowed only from the verified bundled executable.

### Security and lifecycle

- Only local Provider type + `model_kind=gguf` + exact `llama_cpp_chat_completions` protocol maps to the adapter; an Ollama protocol spoof is rejected.
- The model ID is bound to the immutable Session destination and Provider fingerprint. The Provider endpoint is pinned to the exact Backend loopback origin/path; the model path must match across the Provider's top-level model binding, ordinary inference body and Computer Use body, and the optional mmproj path must match in both configuration locations.
- The Backend supplies the strict JSON Schema and owns all advertised Tool definitions; incoming response text remains untrusted and must pass CU-I response decoding and Request-bound admission.
- llama-server binds only to a unique private UDS socket under a mode-restricted temporary directory; the socket path is passed through `--host` and HTTPX uses `AsyncHTTPTransport(uds=...)`. No TCP listener or ephemeral TCP port probe is used. A per-request random API key remains enabled, proxy environment inheritance is disabled, and the child is terminated/reaped before the socket directory is removed on success, error or cancellation.
- A process-wide one-slot lease bounds model-server resource use. No automatic retry or fallback is introduced.
- Missing server verification, invalid model/projector paths, malformed schemas, timeout, cancellation and resource contention fail closed.
- The text transport does not add screenshot bytes or widen the existing visual-evidence disclosure policy.

### Consequences

New GGUF Providers created through Desktop carry the exact model ID, protocol, adapter, structured-output mode and dedicated same-origin Backend Tool endpoint. Ordinary GGUF generation remains unchanged. GGUF Providers become eligible for primary Computer Use selection when their existing text/chat capability is present. They are not enabled as optional mediators by this decision. Runtime-level JSON-schema support and each checkpoint's ability to produce useful valid intents still require local testing; transport compatibility is not a quality guarantee.



### Existing GGUF Provider upgrade

Before Chat or Settings presents providers, Desktop automatically upgrades each eligible existing GGUF Provider only if the Provider type is Local, its endpoint is the canonical local GGUF generation endpoint, and its configured model path exactly matches the selected package. The upgrade keeps the Provider ID and model path, adds the reviewed llama.cpp structured-output Computer Use protocol and preserves the exact optional projector. A mismatched path or other Provider type is rejected; it is never silently retargeted.

### Status

Source implementation and regression tests are committed to `main`. Local Backend/Flutter validation and real-model Computer Use acceptance are **PENDING**. This ADR does not claim full CU-GGUF or CU-H acceptance.



## ADR-137 — Hybrid GGUF and Core ML Inference on Apple Silicon (2026-12-06)

### Decision

Introduce a separately selectable Core ML route for eligible GGUF-origin text-generation models while preserving the direct GGUF llama.cpp CPU/Metal route. Core ML must execute a separately identified, validated derived artifact from a bounded model-specific conversion workflow; GGUF itself is not directly executable by ANE.

The adapter requests `MLComputeUnits.all` by default. This permits Core ML/the operating system to schedule supported work across available CPU, GPU and Neural Engine resources; it does not guarantee simultaneous use or ANE placement. The application must not claim actual ANE utilization without supported evidence.

Explicit Core ML selection fails closed when host, model conversion, artifact or runtime prerequisites are unavailable. Auto may select Core ML only when its derivative and runtime are validated; otherwise it may use Native GGUF with route disclosure. Existing Ollama behavior and saved Native GGUF settings remain backward-compatible.

### Context

Local AI Setup exposes Native GGUF tuning for `auto`, `cpu` and `gpu`; the direct path applies CPU thread and GPU-layer options to llama.cpp. Repository inspection found no Core ML conversion or inference adapter. The bounded GGUF parser extracts limited metadata and does not inspect tensor payloads, tensor-level quantization, tokenizer assets or graph operators. Official Core ML Tools inputs are TensorFlow/PyTorch graph/model forms, not GGUF files.

### Rationale

The design preserves the working GGUF path, isolates model-specific conversion risk, provides a truthful compute-unit contract, and prevents unsupported model or hardware claims. Conversion eligibility, artifact provenance, runtime readiness and actual inference remain separate observable states.

### Consequences

- Protocol: `docs/protocols/LOCAL_GGUF_COREML_ANE_INFERENCE_CONTRACT.md`.
- T1 matrix: `docs/protocols/LOCAL_GGUF_COREML_ANE_COMPATIBILITY_MATRIX.md`.
- Implementation is divided into LGCF-ANE-T1 through LGCF-ANE-T8.
- Initial scope is Apple Silicon macOS text generation for explicitly validated model families only.
- Derived Core ML artifacts remain separate; original GGUF packages remain intact.
- Existing GGUF CPU/Metal and Ollama behavior must remain regression-compatible.
- Real Apple Silicon model-backed acceptance and local validation are mandatory before enabling the route by default.

### T1 feasibility research and inspector update (2026-12-06)

A separate bounded GGUFCompatibilityInspector now inventories tensor descriptors and fingerprints GGUF tokenizer arrays/template metadata without reading tensor payloads or changing the existing metadata parser. This is inspection evidence only; it does not establish tensor byte lengths, graph/operator support, tokenizer runtime behavior or model equivalence.

### T1 reference-model selection amendment (2026-12-06)

**Decision:** Select Gemma 3 4B IT as the sole representative reference model for LGCF-ANE-T1, using the developer-inspected `gemma-3-4b-it-q4_0.gguf` artifact. This explicitly supersedes the prior exploratory Phi-4-mini Q8_0 candidate; Phi-4-mini is no longer the T1 target.

**Reported artifact evidence:** SHA-256 `76aed0a8285b83102f18b5d60e53c70d09eb4e9917a20ce8956bd546452b56e2`; size 3,155,051,328 bytes; architecture `gemma3`; GGUF v3; 444 tensors (F32:205, F16:1, Q4_0:238); tokenizer metadata model `llama`, vocabulary 262,144, BOS=2/EOS=1/padding=0/unknown=3. This is developer-reported local inventory evidence, not independently re-hashed by the documentation environment.

**Consequences:** The next T1 feasibility work must target Gemma 3-specific graph reconstruction, exact tensor mapping, tokenizer behavior and Q4_0 handling. The previous `videlalvaro/ane-book` review is Phi-specific and is not a candidate converter for Gemma 3 without a separate complete review. No converter, architecture/quantization conversion profile, tokenizer equivalence or Core ML support is approved by this selection.

### Status

**Accepted design; LGCF-ANE-T1 remains PARTIAL / BLOCKED.** Gemma 3 is selected as the reference target, but converter feasibility, tokenizer/numerical parity, Core ML conversion/load/generation and ANE execution remain unvalidated.


### T1 embedded-tokenizer evidence and source-asset limitation amendment (2026-12-06)

**Developer-provided source availability:** the selected Gemma 3 4B IT reference currently has only the GGUF artifact available. The original Google tokenizer.model, tokenizer.json and model config.json were not supplied. T1 therefore continues using the tokenizer metadata embedded in the GGUF; absence of the original tokenizer assets is an explicit evidence limitation, not a reason to stop the inventory work.

**Embedded evidence recorded from the developer-generated inventory:** tokenizer model llama, pre-tokenizer default, 262,144 token entries, 262,144 score entries and 262,144 token-type entries; BOS=2, EOS=1, padding=0 and unknown=3; add_bos_token=true, add_eos_token=false. SHA-256 fingerprints: tokens 0f5f28467b50e7d88480a68038cc9522ecc35035ff760a13e067c91c0994588b; scores 0165197854ff1db71b553f9fcccbfa7eae8d7ef6af5b7108dae7a2890ce8509d; token types 79d78b4150e065afd795b84d973fa6fa37757c85d1dbb16fea32b6345b137f02; chat template 6d2d8fdb903d7014b50a7c1430dff8e61b21d6a861d81e196197ccd6ac855d59. tokenizer_merges, tokenizer_added_tokens and huggingface_tokenizer_json_sha256 are null in the supplied inventory. Architecture metadata was enriched from pinned llama.cpp revision c8abb2d842ab729f9a5fb819f6348fd0d62518ef.

**Decision / limitation:** continue structural and internal-consistency analysis using the embedded GGUF token arrays, special-token IDs/flags and template fingerprint. The tokenizer_model=llama label is descriptive GGUF metadata only; it is not proof that the artifact's tokenizer is behaviorally identical to Google's canonical tokenizer. Without an independently sourced canonical tokenizer/config reference, exact token-ID mapping, normalization/pre-tokenization parity, special-token parity and chat-template parity cannot be established. Do not mark tokenizer behavioral parity PASS or approve conversion on this evidence alone.

**Status:** embedded tokenizer inventory is available for further analysis; canonical-source comparison and behavioral parity remain BLOCKED pending original tokenizer assets or another independently authenticated canonical reference. LGCF-ANE-T1 remains PARTIAL / BLOCKED.


### T1 embedded-tokenizer inventory consistency check (2026-12-06)

A local Python inspection of the supplied base inventory JSON confirmed 10 structural conditions: architecture is gemma3; token, score and token-type counts are each 262,144 and mutually equal; BOS/EOS/padding/unknown IDs (2/1/0/3) are within the vocabulary range; add_bos_token is true; add_eos_token is false; the canonical Hugging Face tokenizer JSON fingerprint is absent; and merges/added-token inventories are null. All 10 checks passed against the inventory summary. This is a metadata consistency check only: the JSON contains counts and SHA-256 fingerprints, not the underlying token strings/scores/types, and the raw GGUF was not available in this runtime. It does not test tokenization behavior or canonical parity.


---

## ADR-139 — Computer Use Visual Grounding and Input Orchestration

**Date:** 2026-12-09 \
**Status:** ACCEPTED ARCHITECTURE AMENDMENT; SOURCE IMPLEMENTATION NOT STARTED; LOCAL AND LIVE ACCEPTANCE OPEN \
**Parent authority:** ADR-080 — Task-Level Computer Use Session and Unified Provider Tool Contract \
**Normative contract:** CU-J amendment in `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` \
**Task plan:** `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md`

### Context

The current Repository already contains reusable AX observation, request-owned observation snapshots, one-shot ScreenCaptureKit capture, Runner/TCC checks, a bounded VisualEvidenceStore, a one-shot capture ledger, AX/visual evidence projection, target resolution, native input helpers, durable Operation approval/execution, candidate interaction descriptors and independent verification.

The remaining limitation is not the absence of all vision/input infrastructure. It is the incomplete end-to-end composition and deliberately narrow production allowlists:

- The production Provider Tool Registry exposes `observe_application` and `propose_operation`; the latter currently allows only one `LAUNCH_APPLICATION` or `FOCUS_APPLICATION` Action and disables visual capture/disclosure.
- The production Action descriptor catalogue currently authorizes only launch/focus. Interaction descriptors and visual click exist only in candidate/test catalogues.
- The visual capture/evidence pipeline is bounded and one-shot, but the complete consented perception → grounded target → approved Action → independent verification loop is not yet a generally available Provider workflow.
- Existing native input support is narrow; enum values for double-click, hotkey, scroll and drag do not authorize or prove those operations.
- No logical pointer registry or input scheduler with focus/resource arbitration was found.
- ADR-073 establishes text-only as the default model boundary, while ADR-080 defines a narrow consented Visual Evidence/Vision boundary. The permitted exception must be explicit and bounded.

### Decision

1. **No parallel Computer Use stack.** CU-J MUST extend ADR-080's existing Session, Provider Tool Registry/consumer, OperationCoordinator, approval store, ActionProtocol, ActionValidator/ComputerUsePolicy, ActionDescriptorCatalogue, OperationActionExecutionUseCase, ActionExecutor/ActionRegistry, ComputerUseEngine, trusted adapter and verification/evidence boundaries. No replacement or duplicate dispatcher, approval system, Session store, evidence store, capture service or native input authority is permitted.
2. **Reuse existing visual infrastructure.** AX observer/snapshot registry, ScreenCaptureKit Runner bridge, one-shot capture ledger, VisualEvidenceStore, ObservationToolResultAssembler and OperationTargetResolver remain canonical. New code may extend these components but MUST NOT recreate their ownership or lifecycle responsibilities.
3. **Text-only remains the default.** Visual capture is one-shot, Operation-bound and requires explicit user consent plus the actual Runner's Screen Recording TCC grant. Image processing is default-deny and may occur only through the exact consented, supported local/API Vision adapter and exact Provider/Model/protocol destination. No implicit provider fallback, fan-out, WebView image injection or unsupported Local GGUF image path is allowed. Tool Results contain bounded textual projections and opaque evidence references, never raw image bytes.
4. **Clarify ADR-073 narrowly.** ADR-073's text-only rule remains the default and continues to prohibit unrestricted media exchange. Its prohibition is amended only for the explicit ADR-080 Visual Evidence path described in this decision and the CU-J normative contract. The exception does not authorize general binary payload transfer, continuous recording, arbitrary screenshot disclosure or bypass of consent/TCC.
5. **AX-first, visual-assisted grounding.** Accessibility remains the primary semantic source. Visual perception/OCR supplements incomplete or ambiguous AX data. A model-proposed coordinate is never sufficient authorization: target identity, evidence freshness, application/window/process identity and coordinate transforms must be validated and revalidated through the trusted resolver/native adapter immediately before dispatch. Unsupported or ambiguous targets fail closed.
6. **Promote Actions only through the existing catalogue.** `ComputerUseAction` enum membership and candidate descriptors do not confer production authority. Each mouse/keyboard Action must have a reviewed Provider schema, Operation shape, immutable descriptor, intent guard, target strategy, policy/risk classification, trusted adapter capability, bounded cancellation/deadline behavior and independent postcondition verifier before it can be advertised.
7. **Logical multi-pointer model.** CU-J may create multiple request/session-scoped Logical Pointer contexts with independent IDs, target/window bindings, coordinate state and bounded queues. This is not a promise of multiple simultaneous physical macOS cursors. Native input MUST be scheduled through a bounded trusted scheduler; operations sharing cursor, keyboard, focus or window state are serialized and protected by resource locks. Concurrency is permitted only for proven independent read-only preparation/observation.
8. **Input state cleanup is mandatory.** Mouse buttons and keyboard modifiers/keys MUST be released on success, failure, timeout and cancellation. Stale target/window/process/geometry, queue overflow, focus drift and expired deadlines prevent dispatch. The scheduler cannot bypass ActionExecutor or directly accept Provider-authored OS events.
9. **Preserve ADR-080 approval and Task semantics.** Every mutating Operation requires its own explicit approval. An Operation remains scoped to one application target. Multi-application Tasks use separate sequential Operations within the same Task-level Session. Dependent Actions proceed only after independent verification; unknown side effects are reconciled and never automatically replayed.
10. **Incremental delivery.** Implementation follows CU-J.0 through CU-J.8 in `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md`. No candidate Action is promoted and no runtime capability is enabled by documentation alone. Each task requires focused local regression, relevant macOS/Flutter validation and evidence before acceptance.

### Consequences

- Existing visual capture, AX, evidence, approval and execution code is retained as the implementation foundation.
- The principal new work is integration, capability promotion, robust visual grounding, missing native input semantics, logical pointer scheduling and end-to-end Session workflow.
- Current production Tool/Action allowlists remain unchanged until the corresponding CU-J implementation and validation gates pass.
- macOS does not gain a general multi-cursor guarantee; the product-level abstraction is multiple logical pointer contexts over safely scheduled native input.
- ADR-080 remains the parent architecture and the Computer Use Session Contract remains the sole normative protocol. CU-J is an amendment/task plan, not a second Computer Use contract.


### ADR-139 implementation amendment — CU-J.0 source reconciliation freeze (2026-12-09)

**Status:** SOURCE RECONCILIATION COMPLETE; ONE-APPLICATION INVARIANT CORRECTED; DEVELOPER-LOCAL VALIDATION PENDING.

The frozen source review distinguishes two existing surfaces that MUST NOT be conflated:

1. **ADR-080 Task-level Provider Tool path:** production Tools are `observe_application` and `propose_operation`. Observation currently returns request-owned AX data; the proposal schema permits one application, one Action and only launch/focus, with visual capture/disclosure fixed false. `ObservationToolResultAssembler` has an optional visual-reference projection seam, but this does not activate visual capture in the current Provider Tool handler/registry.
2. **Per-Operation Chat/Approval API path:** existing routes separately handle one-shot visual capture, consent, API Vision inference, Action admission/execution, reconciliation and finalization. Desktop ScreenCaptureKit, Runner TCC, the one-shot capture ledger, `VisualEvidenceStore`, `DualObservationLifecycle` and `OperationTargetResolver` are existing owners and MUST be reused. This path is not a second Provider Tool transport.

ADR-073 remains the text-only default. ADR-080 Decision 7 is the narrow exception for Operation-consented one-shot capture and exact-destination image processing. It does not revive unrestricted media exchange, continuous recording, WebView image transport or implicit Provider fallback. No general local OCR implementation or logical multi-pointer scheduler was found; these remain CU-J.2 and CU-J.6 work.

The review also found that `ComputerUseOperation.from_proposal` accepted multiple application targets when an explicit action plan was supplied, although the action plan bound to the first target and ADR-080 requires one application per Operation. CU-J.0 now enforces exactly one application target and adds a regression test. Source commit: `a5eb5d13e19136d0f246aa59bbda968c2503fbc3`; test commit: `cb26ee1959e55639e8b875708ee4db5e83e949f2`. Local validation remains pending.

Detailed component/test inventory and compatibility rules: `docs/computer-use/CU-J_SOURCE_RECONCILIATION.md`. This amendment does not activate any new Tool or Action.


---

## ADR-144 — Universal Video Model-Family Driver Architecture (2026-12-11)

**Decision:** MYAGENT video registration, capability resolution, API and Chat routing MUST be family-neutral. Each supported family/engine uses a separately qualified application-owned Driver registered through the existing `VideoGenerationExecutionRegistry`. Core routing MUST NOT gate downloaded models with family-name regexes. Exact model revision, package/artifact manifest, task/mode, Driver, Runtime version/fingerprint and host target are resolved before one-shot dispatch. Missing support is represented as a stable actionable blocked state, never as a misleading Wan-only error.

**Lifecycle boundary:** Reuse existing UMRMP/Runtime trust, consent, installation, activation, rollback and recovery. No parallel Runtime registry, installer, trust root, consent flow or remote fallback.

**Context:** ADR-124 and VG-02.A establish the model-agnostic target and typed dispatch primitive, but the production Provider path still contains Wan-specific model/component detection. Wan, CogVideoX and ComfyUI have different current implementation and host boundaries; ComfyUI video is not established by its T2I adapter. ADR-145 remains the separate resource-aware scheduling decision.

**Consequences:** Wan and CogVideoX production paths must migrate to the shared dispatch contract; ComfyUI video requires a restricted, separately qualified Driver; additional families are admitted only after exact artifact, dependency, Runtime, host and real-model evidence. Existing scheduler, cancellation, progress, output inspection and Chat asset ownership remain mandatory. The Batch B registry uses immutable application-owned Driver descriptors, unique Driver IDs, deterministic zero/one/multiple-match handling and result provenance bound to Driver, Runtime, model, host and artifact manifest. Exact Runtime version/build qualification remains UVG-05.

**Status:** Accepted target architecture; Batch A source-contract and Batch B / UVG-03 Backend composition slices locally validated; Batch C / UVG-04 exact model-resolution source committed with developer-local validation pending. Production Driver qualification, route migration and full architecture acceptance remain open. No runtime capability is enabled by this ADR. Contract: `docs/protocols/UNIVERSAL_VIDEO_GENERATION_RUNTIME_CONTRACT.md`. Tasks: `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`. Full decision: `docs/architecture/ADR-144-universal-video-model-family-drivers.md`.


---

## ADR-146 — General ComfyUI image/video and managed node integration (2026-12-12)

**Decision:** MYAGENT will integrate with ComfyUI through one general, local workflow execution Driver for image and video generation. Model support is capability-driven from the exact ComfyUI build, model artifact manifest, installed/admitted node packages, workflow schema, host target and output contract; it is not a hard-coded model-family allowlist. Custom Nodes are executable third-party code and may be installed only through an explicit, provenance-bound, isolated and reviewed extension lifecycle.

**Context:** The existing `ComfyUIManagedInferenceAdapter` is a fixed core-node T2I implementation. It does not use the ComfyUI server/API, accept workflow graphs or load Custom Nodes. UVG-08 correctly left ComfyUI video blocked because the repository had no admitted workflow/API contract, node provenance, model manifest or signed Runtime closure. The product requirement is broader: use the ComfyUI ecosystem for image and video models, including models that require Custom Nodes.

**Rationale:** ComfyUI is a workflow engine whose executable graph is assembled from node classes, schemas, model artifacts and versioned dependencies. A fixed per-model adapter cannot scale to its ecosystem. Conversely, accepting arbitrary workflow JSON or installing arbitrary Custom Nodes would make untrusted workflow data and third-party Python code executable inside the application trust boundary. A typed workflow compiler, exact node/package admission and isolated execution provide a scalable boundary without treating metadata as authority.

**Consequences:**
- Additive normative contract: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md`.
- One application-owned ComfyUI integration owns local API lifecycle, capability inventory, workflow validation/compilation, image/video dispatch, output inspection and provenance.
- Model/workflow support is determined by exact capabilities, not model-family name lists. Unsupported modes or missing dependencies remain blocked with actionable reasons.
- Custom Node installation requires exact immutable source identity, reviewed package/file manifest, license/provenance, pinned hash-verified dependency closure, explicit consent, isolated environment, bounded probes and atomic publication.
- Raw caller workflow JSON is never submitted directly. Imported graphs must be compiled from a typed specification after every node/edge/schema is admitted.
- Runtime and extension installation must reuse existing UMRMP acquisition, consent, durable operation, staging, recovery and registry authorities; no parallel Runtime registry, installer, trust root or consent store.
- Arbitrary Python, shell, script/command nodes, mutable/unreviewed extensions, unbounded dependency resolution and default network egress remain prohibited.
- The legacy ComfyUI T2I adapter, Wan path and CogVideoX path remain unchanged until the replacement passes local regression and migration gates.
- “All ComfyUI models” means all models compatible with the installed/admitted node and Runtime capabilities, not an unconditional guarantee for arbitrary upstream code, host targets or model modes.

**Status:** Architecture baseline approved by product requirement; contract and decision are source-committed. Implementation, security review, local validation, exact model-backed image/video execution and visual/provenance acceptance remain pending.


### ADR-146 implementation increment 1 — read-only discovery client (2026-12-12)

Source now includes a bounded read-only ComfyUI API client and focused regression tests. The client accepts only explicit numeric loopback HTTP endpoints, disables environment proxy inheritance for its owned transport, rejects redirects, limits response bytes and concurrency, and reads only fixed metadata routes. Its `/object_info` projection is immutable discovery metadata, not an executable node allowlist or proof of model readiness.

This is a preparatory source slice only. It is not wired to an app-owned ComfyUI process and does not submit workflows, start ComfyUI, install Custom Nodes, register image/video Drivers or expose a new Chat capability. The existing fixed T2I path remains unchanged. Developer-local validation is pending; see the Validation Log.


### ADR-146 implementation increment 2 — typed workflow compiler (2026-12-12)

Added a typed, fail-closed ComfyUI workflow compiler. It compares live discovered socket schemas against separate application-owned admission records, validates graph links/types/cycles/output nodes and task declarations, bounds graph resources, and creates a deterministic fingerprint bound to admitted package fingerprints. Path-bearing sockets require opaque managed references resolved by the trusted MYAGENT artifact inventory; raw paths and URL-like literals are rejected.

This remains an isolated compiler component. It is not connected to a trusted extension-admission service, workflow catalog, ComfyUI process/API submission lifecycle, Driver registry or Chat. The compiler's admission and reference maps must come from trusted application services before production composition. No new ComfyUI capability is advertised; local validation is pending.


### ADR-146 implementation increment 3 — filesystem-backed managed artifact resolver (2026-12-12)

Added a bounded filesystem verification component for ComfyUI managed references. It reuses a future trusted MYAGENT inventory as its input and does not introduce another artifact store or trust root. The resolver supports only fixed ComfyUI namespaces for model categories, input/mask/video assets and request-owned output prefixes. File-backed records are verified with no-follow directory/file-descriptor traversal, regular-file checks, exact size and SHA-256; output prefixes require a safe single component and an empty request output directory. A typed immutable resolution result carries a deterministic artifact fingerprint, and the workflow compiler binds that fingerprint into its canonical graph fingerprint.

**Decision status remains unchanged:** this is a preparatory filesystem boundary, not a production ComfyUI process, node admission, workflow submission or image/video Driver. Trusted inventory provenance, exclusive request output ownership and OS-level process isolation must be established by the later lifecycle composition. Developer-local validation is pending; no new ComfyUI capability is enabled.

Implementation source commits: `b1feb6462b065416fb38c2e1a138194cea786396` (resolver/compiler/docs/tests) and `01f617e0d689697452f93fcd121b76818a063a29` (exact workflow-reference set binding).

### ADR-146 managed artifact hard-link guard (2026-12-12)

File-backed ComfyUI artifacts with `st_nlink != 1` are now rejected to prevent an artifact inside the managed namespace from retaining a writable alias elsewhere. The link count is rechecked after hashing alongside device/inode/size/mtime. Source commit: `1f201cc29c118b91109a3578c733839e8c9c3215`. Local validation pending.


### ADR-146 implementation increment 9 — pre-install node-set plan identity

The existing Runtime/node-set binding consumes verifier-measured installed package identities and therefore is a post-install check, not a sufficient pre-install consent identity. Added an immutable recursive package-set plan derived from the app-owned approved node catalog. The plan fingerprint binds catalog ID/version/fingerprint, canonical requested root package IDs and every package ID/version/fingerprint in the exact dependency closure. A separate Runtime plan binding joins this desired package set to the exact signed Runtime candidate/target/Manifest identity. After a future install, the verifier-measured inventory must match the plan exactly. The compiler-admission projection now consumes this same recursive closure, preventing transitive dependencies from being omitted between planning and schema admission.

This increment adds no acquisition, consent persistence, operation, package publication, activation, process launch or Custom Node execution. The next lifecycle integration must reuse existing UMRP consent and durable operation authorities while explicitly assigning package acquisition/publication/rollback ownership. The dedicated macOS Helper/XPC isolation gate remains open. Developer-local validation is pending.

### ADR-144 Batch F amendment — native ComfyUI host network-isolation boundary (2026-12-12)

**Decision:** The dedicated ComfyUI XPC service remains fail-closed until a supported macOS architecture proves both the required MYAGENT↔ComfyUI local control channel and denial of direct network egress from ComfyUI, admitted Custom Nodes and their subprocesses.

**Context:** The current helper has App Sandbox only and no network client/server entitlement. Stock ComfyUI exposes its control API over TCP/HTTP. Apple's network client/server entitlements authorize outgoing/incoming connection initiation; for TCP they do not constrain data flow and do not encode a destination allowlist. Adding them is not proof of loopback-only access or hostile-node egress denial.

**Rationale:** Custom Nodes are arbitrary Python code and may bypass ComfyUI's HTTP client, proxy settings and application-level offline controls by opening sockets or spawning subprocesses. A control-plane convention is not an OS-enforced security boundary.

**Consequences:** No launch or Custom Node execution is enabled. Loopback binding, origin checks, proxy settings and `--offline` are insufficient qualification evidence. The next increment must prove the network enforcement mechanism in a signed Release build and adversarially test direct TCP/UDP/DNS, IPv4/IPv6 and subprocess egress while preserving the explicit local control path. Exact filesystem scope, process-incarnation attestation, cancellation and orphan reaping remain mandatory independent gates. If the required split cannot be enforced with a supported macOS mechanism, execution remains unavailable or requires a separately approved stronger isolation architecture.

**Status:** BLOCKED — design/proof required. Normative contract: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.11. The ComfyUI video readiness reason remains `VIDEO_DRIVER_NOT_REGISTERED`.

### ADR-144 Batch F amendment — inherited sandbox / AF_UNIX candidate (2026-12-12)

**Decision:** Do not adopt a Network Extension Content Filter as the default consumer host dependency. Evaluate an inherited App Sandbox child with private AF_UNIX ComfyUI control transport as a test-only candidate; do not enable production launch.

**Context:** Apple's Network Extension deployment note identifies macOS content filters as System Extensions, while NEFilterManager documentation restricts product-build filter configuration to supervised devices. Apple's App Sandbox documentation describes child-process inheritance and a constrained entitlement pair for App Store helper tools. aiohttp provides a UnixSite HTTP server. None of these documents proves the complete MYAGENT isolation property.

**Rationale:** A system-wide content filter introduces a supervised-device deployment constraint that conflicts with the default consumer desktop target. A private AF_UNIX channel may preserve local control without granting the ComfyUI child TCP/UDP network entitlements, while the XPC service remains the only exposed control boundary. The claim is only a hypothesis until the actual signed child is tested.

**Consequences:** The next increment is a test-only proof harness, not a production launcher. It must prove AF_UNIX local HTTP works under the exact XPC sandbox and that direct AF_INET/AF_INET6 TCP, UDP, DNS and subprocess/grandchild egress fail at the syscall. It must also prove exact Runtime/node/model/temp/output filesystem scope, bookmark behavior, process identity, cancellation and orphan cleanup. No broad App Group, loopback TCP, or fake capability flag is accepted. If any gate fails, retain the fail-closed host or pursue a separately approved stronger isolation substrate.

**Status:** CANDIDATE ONLY — no implementation or capability enablement. Normative protocol: §11.12.

## 2026-12-16 — Managed ComfyUI request-scoped cancellation amendment

**Decision:** A ComfyUI execution cancellation MUST be scoped to the exact accepted `prompt_id`. The client MUST delete that ID from the pending queue, request targeted interruption for the same ID, and verify that the ID is absent from both running and pending queue projections within a bounded deadline. Global interruption is prohibited for request-scoped cancellation.

**Rationale:** A global interrupt can affect unrelated ComfyUI work. The queue and interrupt endpoints return empty successful responses in supported ComfyUI implementations, so command transport must validate HTTP success without requiring a JSON response body. Queue removal is the strongest evidence available through this API boundary.

**Consequence / evidence boundary:** The contract reports confirmation only when the exact job disappears from ComfyUI's running/pending queue. This is not a claim that arbitrary node-spawned child processes or accelerator kernels have terminated, and it does not permit terminating a user-owned ComfyUI server. Wan/CogVideoX continue to terminate and reap their owned subprocess process groups. Local validation is pending; Batch G remains PARTIAL.

---

## 2026-12-16 — ComfyUI cancellation-failure quarantine amendment

If a submitted ComfyUI job cannot be confirmed absent from the running/pending queue, the application-composed execution client is quarantined. Subsequent requests through that same client fail closed with `COMFYUI_EXECUTION_CLIENT_QUARANTINED`; explicit request cancellation surfaces `COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED`. This prevents a second submission from reusing the client while the previous job's terminal state is unknown. The quarantine is process-local, not durable across Backend restart, and does not terminate the user-owned ComfyUI server or prove child-process/accelerator termination. A focused regression is committed; local validation is pending.

---

### ADR-144 amendment — Separate Product payload parameters from execution parameters (2026-12-16)

**Decision:** The immutable VideoGenerationDriverDescriptor.parameter_names remains the allowlisted low-level execution parameter set used by supports and VideoExecutionRequest. Product request splitting MUST use a separate Driver-owned product_parameter_names tuple when present; Drivers without a distinct public schema continue to inherit descriptor parameter names. The registry validates this tuple against bounded, unique, non-empty names before the API adapter uses it.

**Context:** Wan's public Product schema is profile-oriented (resolution_preset, duration_frames, output container/codec), while the Driver descriptor describes normalized runtime options (width, height, num_frames, scheduler settings). Reusing the execution names for API splitting silently sent Product fields to the common payload and caused defaulted/overlapping fields or schema failures. CogVideoX's current Product fields happen to match its descriptor names.

**Rationale:** Public Product validation and low-level execution capability are distinct contracts. Keeping them separate preserves descriptor semantics and allows each model-family Driver to own its request schema without weakening execution request validation.

**Consequences:** The Wan Driver declares its public Product field names explicitly; CogVideoX and existing Drivers retain descriptor fallback unless they declare an override. Cross-field CogVideoX frame-sequence validation occurs in Product orchestration, where the stable typed INVALID_COGVIDEOX_FRAME_COUNT error is preserved, rather than being collapsed into generic parameter-normalization failure. Local regression re-run is pending.

**Status:** SOURCE + REGRESSION COMMITTED; DEVELOPER-LOCAL VALIDATION PENDING. Batch G remains PARTIAL.

## ADR-148 — ComfyUI unsigned portable offline bundle trust model (2026-12-18)

**Status:** Accepted

### Decision

MYAGENT permits ComfyUI Base Runtime installation from a user-selected portable offline bundle without an MYAGENT Ed25519 signature or signed release manifest. This exception is scoped to `runtime_id=comfyui` and the dedicated `source_kind=comfyui_offline_bundle`; it does not weaken Runtime Manifest v2 verification or change the existing Diffusers `offline_bundle` contract.

The bundle manifest is untrusted input. The application must validate a strict schema and exact archive inventory, reject unsafe ZIP members, and verify the archive and every declared artifact's size and SHA-256 before extraction and again at the install boundary. A matching digest establishes byte integrity relative to the selected manifest only; it does not authenticate the publisher, upstream origin, or code safety.

Candidate review and one-time consent bind the exact Runtime ID, version, target, source commit, Python ABI, bundle fingerprint, and archive SHA-256. The UI/API must disclose `publisher_identity_verified=false` and `signed_candidate_bound=false`. Installation is strictly offline and must not invoke package indexes, online resolvers, or fallback acquisition.

### Context

The prior ComfyUI implementation path required signed Runtime Manifest v2 candidate review. That path could not satisfy the requested portable download-then-install workflow and was also blocked by absent release trust configuration. Existing Diffusers `offline_bundle` Registry validation is runtime-specific and must not be repurposed by silently changing its semantics.

### Rationale

This decision removes MYAGENT release-signing as a prerequisite while preserving deterministic artifact-integrity checks, explicit user consent, exact candidate binding, and reuse of the Managed Runtime lifecycle. It makes the trust trade-off visible instead of representing a locally hashed archive as publisher-authenticated.

### Consequences

- Add a ComfyUI-specific unsigned bundle verifier and candidate model.
- Add `comfyui_offline_bundle` to the existing Registry/Consent/operation lifecycle without creating a parallel registry or installer.
- Keep installability fail-closed until the target-specific Python ABI, complete dependency closure, wheelhouse, license/SBOM review, offline installation, and runtime probes are evidenced.
- Never claim sandboxing, malware safety, or publisher authentication from SHA-256 checks or user consent.
- Preserve ADR-147 ownership boundaries for user models, workflows, and Custom Nodes.

### Rejected alternatives

- Requiring MYAGENT Ed25519 signing: conflicts with the product requirement and packaged trust configuration is currently unavailable.
- Treating a locally calculated archive digest as publisher authentication: cryptographically incorrect.
- Reusing Diffusers' current `offline_bundle` source kind without a runtime-specific contract: current Registry validation is explicitly Diffusers-only.
- Falling back to online PyPI/GitHub acquisition when a local bundle is incomplete: violates offline installation and makes candidate identity ambiguous.