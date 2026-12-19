## 2026-12-16 — Batch G Product progress admission ownership (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The application-scoped VideoGenerationProductService now owns the bounded progress-record admission policy, including its synchronization lock, 64-record capacity, terminal-only retention/eviction, duplicate Request ID protection and malformed-state fail-closed behavior. It reports a transport-neutral VideoGenerationProgressReservationError; the family orchestration adapter maps that domain failure to VideoGenerationProductError without introducing FastAPI dependencies. Wan and CogVideoX use the same service-owned admission path. Native ComfyUI's independent progress lifecycle is unchanged.

Added service-level regressions for invalid reservation bindings and retained active/unknown records, plus a mapping regression proving the typed service failure is translated without mutating the prior record. Existing capacity and terminal-eviction cases now exercise the application service directly.

Implementation commit: `bbdcf5847f1160191cdc82057c8241d26acb9dc7`. This is an ownership/lifecycle boundary increment, not a claim that the full family orchestration has moved into Driver implementations. Local pytest, Ruff, targeted compileall and repository-root git diff --check have not been run in this GitHub-connected environment. No validation PASS is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Managed video Product progress admission boundary

The application-scoped VideoGenerationProductService owns synchronized reservation of managed Wan/CogVideoX progress records. Family orchestration calls the service and translates its transport-neutral admission failure into the Product domain error; the FastAPI adapter remains responsible for HTTP translation. Native ComfyUI progress remains on its separate lifecycle. This is a bounded lifecycle ownership improvement; the remaining family orchestration and Chat integration work is still tracked by ADR-144 / UVG-01.

## 2026-12-12 — ADR-146 ComfyUI node and workflow catalog foundations (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added immutable application-owned domain models for reviewed node-package manifests and versioned workflow templates. Node package identity binds immutable source revision, license/provenance, exact file inventory, pinned dependency fingerprints, declared capabilities and reviewed class socket schemas. The node catalog resolves only the exact package/dependency fingerprint set required by a template and compares every selected class against the live read-only ComfyUI schema. The template catalog binds exact versioned graph structure and required parameters; template fingerprints now participate in canonical compiled graph fingerprints. A composed workflow catalog binds both node-admission and template-catalog revisions, including review/revocation state, into each resolved workflow spec. Resolution requires exact installed package IDs, versions and fingerprints for the complete declared dependency closure. The new catalog suite contains 19 focused regressions (expected total focused ComfyUI suite: 68 tests); local validation is pending.

This is catalog-domain source only. No production package/template records are populated, no installed-package verifier or process owner exists, and no Custom Node is installed or executed. The catalog does not create a trust root, consent store, installer or Runtime registry. Existing UMRMP authorities remain authoritative. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. The immediately preceding source HEAD `136f72400cdbdcb9ea038627cb034b10b37e57e4` passed 49 focused ComfyUI tests, Ruff, compileall and diff-check; this catalog increment is not included in that run.

---

## 2026-12-12 — ADR-144 Batch F / UVG-08 ComfyUI video blocked decision

Batch F selected the UVG-08 documented blocked-decision deliverable. The existing ComfyUI adapter is a fixed T2I-only path and does not invoke the ComfyUI server/API or accept executable workflows. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`; no video Driver is registered and no production code is changed. The existing upstream source pin is not a video workflow/API contract or an admitted Runtime. Re-entry prerequisites are recorded in `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md`. This is not a video-support claim.

---

## 2026-12-12 — ADR-144 Batch E CogVideoX API lifecycle regression (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a positive Backend API regression for the restricted CogVideoX Chat path. It verifies exact preflight fingerprint binding, dispatch through the application-owned Driver registry, request/conversation-owned transient MP4 asset creation, completed progress state, and bounded adapter invocation. The test uses a deterministic adapter fixture; it is not real model inference or CUDA evidence. Source test commit: `8986d1253a86b02e5aa7d9382be46367f805d009`. Developer-local Backend/Ruff/compileall validation is pending.

## 2026-12-12 — ADR-144 Batch E CogVideoX Chat dispatch boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The restricted CogVideoX Chat path now follows an explicit readiness/confirmation/dispatch sequence without changing Wan routing:

1. Flutter loads Provider records carrying an application-owned `driver_id`; legacy Provider-store v1 records remain readable and are migrated to schema v2 on write.
2. For a CogVideoX candidate, Flutter requests Backend readiness. Backend re-resolves and verifies the exact Safetensors package, resolves the registered Driver and evaluates the exact signed Diffusers Runtime/host/compute closure. It returns a generic Driver preflight descriptor plus the model-manifest and Runtime-candidate fingerprints. This is read-only; it never provisions or activates a Runtime.
3. The shared Chat preflight panel renders the returned parameter descriptor. On confirmation, Flutter sends the exact fingerprints with the request to the distinct CogVideoX endpoint.
4. Backend re-resolves the package and Runtime immediately before Driver dispatch. Any fingerprint drift returns `VIDEO_CAPABILITY_CHANGED`; Chat requires the user to submit again and review the current preflight.
5. Successful execution reuses the existing request/conversation progress record, transient Chat video asset ownership, asset retrieval and timeline lifecycle.

This is a source-implemented integration slice only. It is not yet developer-locally validated and does not qualify a real model/Runtime or advertise CogVideoX production support. The accepted target remains Linux x86_64 generic CUDA, CogVideoX T2V, prompt-only `text_to_video`, Safetensors and Diffusers.
## 2026-12-11 — ADR-144 / UVG Batch C Runtime and host readiness source boundary

UVG-05 adds `VideoRuntimeCompatibilityResolver` as a read-only readiness layer over the existing managed Runtime authorities. Release composition shares the exact `ManagedRuntimeRegistry`, `InstalledRuntimeClosureResolver` (fresh signed-catalog candidate lookup), `RuntimeProbeCallbacks` used by activation and the sole application-owned `VideoGenerationExecutionRegistry`. The resolver binds a Driver declaration to one exact active signed Runtime closure, rechecks installed records, resolves the exact OS/CPU/backend/ABI target, runs bounded health/capability probes for closure members and compares signed package requirements plus Runtime capability requirements from the exact registration-time descriptor in the sole application-owned `VideoGenerationExecutionRegistry`; an unregistered Driver blocks before Runtime probing.

The evidence layers remain separate: host target is supplied by the platform capability boundary; Runtime build capabilities come from exact-record-bound probes; Driver support comes from application-owned descriptor declarations; non-CPU targets require explicit Driver compute-capability declarations backed by the exact Runtime probe. Actual device selection remains `unverified` until a model-backed execution proves it. Readiness is a snapshot and does not replace lifecycle execution leases or dispatch-time revalidation. The current UMRMP inventory has no accepted video Runtime identity, so this source boundary does not activate or qualify a production video Driver or accelerator. UVG-05 local validation is pending; Batch C remains open until UVG-04 and UVG-05 are both locally accepted.

---

## 2026-12-09 — VG-02.5 adapter-side CPU-only enforcement

The stable-diffusion.cpp video adapter independently rejects non-CPU stage plans before process launch. This prevents a direct caller or malformed scheduler handoff from converting a typed `metal`/`ane` enum into CLI module placement while the managed Runtime remains CPU-only. Accelerator activation requires trusted Runtime/build/model qualification at the adapter boundary; device enumeration and caller-created plans are not authorization.

---

## 2026-12-09 — Computer Use CU-J architecture extension

ADR-139 extends ADR-080 without introducing another Computer Use runtime. The existing Session/Provider Tool/Operation/approval/Action execution boundaries remain canonical. CU-J reuses AX observation, ScreenCaptureKit one-shot capture, VisualEvidenceStore, evidence projection, target resolution and the trusted native input bridge. It adds only the missing integration, perception/grounding, reviewed Action promotion and logical-pointer scheduling.

Visual processing remains default-deny and requires exact Operation consent, Runner Screen Recording TCC and an exact supported CU-G Vision destination. AX remains primary; visual/OCR observations are untrusted evidence. Tool Results never contain raw screenshot bytes. Logical pointers are independent request/session-scoped contexts, not simultaneous physical macOS cursors; native input is serialized when cursor, keyboard, focus or window state is shared. See ADR-139, the CU-J amendment in the Session Contract and `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md`.

**Status:** architecture registered; implementation and local/macOS acceptance not started.

---

## 2026-12-09 — VG-02.5 scheduler-to-adapter stage-plan data flow

After a video request acquires the scheduler's single execution slot and passes thermal admission, the scheduler takes a second fresh host-memory sample and creates a typed, canonical stage plan from the request's declared pipeline requirements and current qualified backend capabilities. The plan is passed directly to the fixed stable-diffusion.cpp adapter operation. The adapter validates stage completeness/order and translates stages to the CLI's module assignment surface: `te`, `diffusion`, `vae`, and CPU-only host video encoding. Model parameter residency is passed separately through `--params-backend`.

The current managed Runtime target qualifies CPU only. Unknown per-stage memory estimates are accepted only for CPU stages under the scheduler's existing host reserve and in-flight guards; accelerator selection requires an explicit qualification and a measured working-set estimate. Metal and ANE are not enabled. The adapter remains one serial CLI process, so this is module placement, not independent stage scheduling or concurrency.

---

## 2026-12-09 — Video-generation resource admission lifecycle (VG-02.5)

The local Wan video-generation route has a dedicated lifecycle alongside (not inside) the generic Agent RequestWorker lifecycle. FastAPI application state owns one VideoGenerationScheduler. Requests pass through strict profile validation, bounded queue admission, active/queued request-ID de-duplication, memory-headroom admission, a bounded thermal-throttle recheck and one fixed stable-diffusion.cpp adapter invocation. The selected effective resource profile is persisted with the request-owned transient video asset. Client disconnect/cancellation propagates through the scheduler to the adapter's process-group termination and temporary-directory cleanup.

The current adapter remains CPU-only and serial, so scheduler concurrency is exactly one. This boundary does not create an alternate Agent/Action execution path, allow Provider access to Workspace, or imply Metal/ANE execution. Detailed request/error semantics and profile values are in docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md and ADR-124/ADR-145.

---

## 2026-12-08 — Downloaded-model dependency lifecycle

The Backend resolves model dependencies using a versioned repository manifest, curated repository rules, and conservative architecture rules. It owns metadata validation, immutable source pins, and the download task lifecycle. Desktop owns consent and progress presentation. Dependency artifacts use the managed video-components directory and the existing digest-verifying downloader.

## 2026-12-06 — Diffusers Offline Runtime XPC streaming data boundary (DRX-01)

The Diffusers offline-install transport keeps execution authority in the signed macOS Runner → inherited OfflineRuntimeClient → existing XPC Service/Worker chain while moving bulk data across bounded streams instead of Backend App Group filesystem access.

- **Wheel input ownership:** Backend inspects and hashes the exact wheel inventory, then streams the framed request and wheel bytes to Runner. Runner launches only the fixed signed Helper operation; Helper forwards bounded chunks through the existing XPC stage APIs, where StageStore remains authoritative for inventory, offsets, sizes and digests.
- **Runtime Output ownership:** Helper streams the validated manifest and manifest-ordered file bytes through XPC/Runner stdout. Backend receives into a bounded disk spool, validates request/manifest identity, paths, modes, inventory, lengths and hashes, then reconstructs only in Backend-owned private temporary storage.
- **Cleanup ownership:** failed transfer cleanup/discard remains XPC-stage-owned through the fixed relay; Runtime Output cleanup is restricted to the exact Backend-owned request tree. Backend does not open, enumerate, create, read or delete App Group stage/output paths.
- **Transport invariants:** four-byte big-endian length prefixes, bounded JSON headers, exact wheel payload/EOF, bounded chunking, aggregate limits, concurrent pipe draining, timeout/cancellation termination and fail-closed partial-output cleanup.

This is a data-transport boundary using the existing signed XPC and Worker design, not a new execution authority or a relaxation of sandbox, entitlement, consent, capability, network or Registry gates. Source-level focused Runner and Backend validation is recorded in `docs/history/VALIDATION_LOG.md`; signed live XPC transfer and a real Diffusers installation remain unvalidated runtime acceptance gates. Contract: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
 
## 2026-12-03 — COC-001 T3 Backend context projection

The Backend context-selection boundary is centralized in MemoryContextProjection and driven by the typed MemoryOwnerScope persisted in Request state. TaskRunner may construct a bounded ConversationStore prompt projection only for a definitively response-only CHAT/QUESTION turn in Conversation scope; the exact Conversation ID is verified and the transcript is not used for TASK/PROJECT routing or action authorization. The projected provider_prompt is passed transiently through RequestWorker and ExecutionEngine separately from the original task, so Request metadata, local routing/capability selection, event metadata and response envelopes retain the original user request.

RequestWorker passes the persisted owner scope to ExecutionEngine. ExecutionEngine validates consistency between owner, project_id and the ProjectContext persistence flag, then resolves only the exact ProjectContext for Project scope or a request-local transient execution context for Conversation/Ephemeral scope. Single- and multi-Provider paths share the same resolved context; response-only aggregation does not write Project task/provider history or dispatch Action proposals. Project telemetry remains scoped to the exact ProjectContext, never the global default by fallback.

This is Backend context projection only. The existing TaskRunner → RequestWorker → ExecutionEngine lifecycle and ActionProtocol → ActionValidator → ActionExecutor mutation boundary are unchanged. Provider-side WebView thread isolation remains T4 and requires separate Desktop/live acceptance. Source and local validation boundary: docs/history/COC-001_T3_CONTEXT_PROJECTION.md.

---

## 2026-12-01 — ADR-127 cloud WebView image-output transfer (SOURCE IMPLEMENTED; VALIDATION PENDING)

The four WebView Providers whose fixed profiles declare image generation (ChatGPT, Gemini, Copilot and Perplexity; Claude is excluded) can now return typed generated image bytes through the Desktop capture path. Desktop uses the active bridge Request ID and DOM capture generation, enforces per-image/aggregate byte and raster-dimension limits, and posts media to the authenticated `/api/v1/chat-assets/provider-output` route. Backend derives conversation identity from active Request state, validates/decodes images into transient `purpose=generated` assets, and binds capture generation into asset metadata. ProviderBridge verifies the opaque asset references before appending `[MYAGENT_IMAGE_ASSET:...]` markers to the response; the conversation transcript stores no Base64 or remote URL.

The current implementation is source-only. Provider-specific DOM selector compatibility, local Backend/Flutter tests and static checks, and live macOS WebView-to-Chat image rendering remain acceptance gates. See ADR-127 and the updated Chat Asset and Desktop WebView contracts.

---

## 2026-11-30 — Current cloud Provider request architecture (ADR-126)

The active generic request path supersedes the older Provider-first semantic classification diagrams and notes below. The five built-in cloud WebView Providers use fixed, code-owned Capability Profiles. Generic requests are not sent to a cloud Provider for CHAT/QUESTION/TASK/PROJECT classification or semantic operation-graph generation. The original user request is sent directly through the shared output-only prompt contract; local code retains request identity, bounded local Action resolution, policy, validation and execution authority.

Explicit mission:/project: prefixes remain local compatibility contracts. Provider output remains untrusted. Workspace mutation still requires ActionProtocol → ActionValidator → ActionExecutor. Explicit image-generation requests on the four image-generation-capable cloud WebView Providers (ChatGPT, Gemini, Copilot and Perplexity; Claude is excluded by its fixed profile) now have a separate source-level typed media path: request-correlated fresh assistant-node extraction in Desktop, authenticated Backend Chat Asset ingress, capture-generation-bound transient assets, ProviderBridge reference verification, and opaque assistant transcript markers. Local validation and live WebView rendering remain pending; a prompt or Provider text claim alone is not delivery evidence.

See ADR-126, docs/protocols/PROVIDER_CONTRACT.md, docs/protocols/PROVIDER_CAPABILITY_TAXONOMY.md and docs/protocols/REQUEST_LIFECYCLE.md. Earlier semantic-admission descriptions below are historical and superseded for generic requests.

---

## 2026-11-30 — ADR-080 CU-B typed Provider Tool transport seam

Added `ProviderToolTurnContext` to bind request projection and response admission to the exact live Session revision and backend-owned iteration/interaction IDs. `ProviderBridge.execute` accepts this typed context; for the supported dynamic HTTP runtime it sends only the negotiated OpenAI Chat Completions or Ollama Chat declaration shape, and sends nothing when the runtime adapter is missing or mismatched. The response is passed through the matching strict decoder and Request-bound admission ingress. Raw Tool arguments remain transient and are not copied into the durable Session event ledger.

This is a transport/ingress seam, not full production TaskRunner integration: no AgentContainer capability-profile resolver or per-Provider handshake adapter is composed yet, and the current RequestWorker does not supply a turn context. WebView and legacy Provider runtimes remain unsupported for Tool transport. An admitted call is not dispatched; no Operation, Action authorization or Workspace access is created. A trusted in-memory consumer/Operation Coordinator is still required before this path can be enabled for production Computer Use.

Source + regression commit: `16d7d92d82aa860a2d0203060ef690822e39f278`; field-collision hardening: `8eddc6da7aa2255dc35fbc548e5ce49b79ef1fad`. Regression source was added for the dynamic HTTP OpenAI/Ollama request shape and adapter mismatch. Validation was NOT RUN by explicit request; no PASS is claimed.

## 2026-11-30 — ADR-080 CU-B RequestWorker Provider-turn lifecycle integration

The production RequestWorker now opens a durable Provider turn for each Computer Use-enabled Request: under the owning Request cancellation/deadline/identity fence it activates the Session, starts one iteration and starts one Provider interaction before dispatching the existing ProviderBridge request. On a returned Provider response, it closes the exact interaction and iteration under the same Request fence. AgentContainer composes the lifecycle service into the production RequestWorker. Missing lifecycle composition fails closed before Provider dispatch.

This is lifecycle integration only. ProviderBridge remains text-oriented: no negotiated Tool declarations are yet sent over the Provider transport, response ingress is not wired into the TaskRunner/RequestWorker path, and no Tool dispatch, Operation creation, Action authorization or Workspace access is added. Failed/cancelled terminal Requests continue through the existing Session reconciliation path.

Source + regression commit: `8023587f3f6dbb9d58d7a73c2d01f16d5a0383a0`. Regression source covers atomic Request-turn lifecycle transitions and RequestWorker integration. Validation was NOT RUN by explicit request; no PASS is claimed. CU-B remains partial.

## T5 — source-aware exact signed Runtime Candidate binding (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The candidate-review flow now joins T3's canonical model selector to the signed UMRP catalog without introducing a second resolver:

```text
Downloaded Model exact source selector
  → Unified Model Inventory re-resolution
  → approved-root artifact inspection + canonical task
  → current verified signed Manifest v2 profiles + measured host target
  → compatible candidates with adapter/installability facts
  → exact (runtime_id, version, target, candidate_fingerprint) intersection
      with current RuntimeConsentReview records
  → short-lived server-owned review session
  → explicit one-use consent + fresh signed-manifest/replay/candidate revalidation
  → existing UMRP install operation + inactive dependency-closure publication
```

The review API accepts `source_kind`, source `model_id`, optional immutable `revision`, package-relative `artifact_id` and optional canonical `task`. It delegates to the existing T3 compatibility API implementation, never accepts a Desktop path or package metadata, and creates review sessions only for exact signed candidates that are both installable and backed by a registered inference adapter. The API echoes the full source selector and Desktop rejects identity drift; the pending approval scope includes source kind/model/revision/artifact/task.

Legacy managed-GGUF callers remain backward-compatible. Ollama daemon-owned models remain outside managed UMRP installation. Upstream discovery and Homebrew system-managed installation remain separate from signed managed candidates. Runtime Extension's existing bridge still requires a publisher-signed descriptor and independently signed Manifest v2 closure; the current upstream connector has no descriptor signature envelope and the Release descriptor trust config is empty, so Extension discovery remains non-installable.

No new trust root, signature, Manifest, artifact digest, dependency declaration, installer or consent store is introduced. Installation remains inactive; activation/readiness/inference are not part of T5.

## T3 — Source-aware model-to-runtime compatibility data flow (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Local AI Setup integration path now preserves a strict separation between model discovery, compatibility, candidate trust and runtime lifecycle:

```text
Downloaded Models
  → Unified Model Inventory (canonical source/model/revision/artifact/task)
  → Runtime Discovery (read-only upstream source search)
  → Runtime Compatibility API (re-resolve exact source selector)
  → approved-root bounded model inspection
  → verified signed Manifest v2 model-compatibility profiles
  → measured host target (OS / CPU architecture / backend / ABI)
  → compatible candidate set + independent adapter/installability facts
  → existing signed candidate review / consent / UMRP lifecycle
```

The compatibility API never accepts a Desktop filesystem path or caller-supplied architecture/format metadata. Hugging Face/local-file artifacts are inspected only from the server-owned managed inventory path. Missing task/artifact/inspection evidence returns `requirements_incomplete`; a complete requirement set with a non-empty signed profile set and no exact match returns `incompatible`; no signed compatibility profiles or unavailable evidence returns `unknown`; exact matches return `compatible`. Ollama daemon-owned model data remains outside managed UMRP artifact inspection and is `unknown` for this recommendation path.

Compatibility does not imply adapter support, installability, installation, activation, health or readiness. The existing lifecycle remains authoritative for those facts. T3 is source-implemented on `main`; developer-local validation is pending. See ADR-116 and `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`.

---

### Batch 06 — atomic activation-closure Registry synchronization (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Runtime activation and recovery now update active flags for the complete selected dependency closure with one Managed Runtime Registry atomic replacement. Exact installed record metadata is checked before publication; older versions for the same runtime/target are deactivated in that same write. Recovery with no valid active pointer clears all active flags in one publication. This prevents process termination between per-record Registry writes from leaving a partially synchronized closure and reduces redundant fsyncs. The active pointer and Registry remain separate files; startup recovery still reconciles them after an interruption between their commits. Focused local validation is pending; see `docs/history/VALIDATION_LOG.md`.

### Batch 06 — process-restart activation recovery regression (FOCUSED LOCAL VALIDATION PASS — DEVELOPER-REPORTED)

The activation regression suite launches child Python processes at two commit boundaries: after publishing the previous-pointer backup but before replacing the active pointer, and after committing the new active pointer but before Registry synchronization. A fresh manager in the parent process runs recovery and verifies that the prior activation is retained in the first case and the healthy new activation is retained in the second. Developer-reported local macOS validation passed: **22 tests**, targeted compileall completed successfully and Ruff returned **`All checks passed!`**. This validates the focused activation test module only, not power-loss durability or packaged release startup. No ADR-066 inference routing changed. Batch 06 remains open; see `docs/history/VALIDATION_LOG.md`.

### Batch 06 — managed runtime startup recovery gate (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The FastAPI lifespan delegates runtime recovery to `runtime_activation_startup.py`. Configured synchronous controller recovery runs in a worker thread, and its result is accepted only when it is one of `active`, `rolled_back` or `deactivated`. The app records the result independently from the recovery error. Missing recovery capability, exceptions and unexpected result values set a fail-closed error consumed by the existing activation API gate (503). Normal startup without a release-configured controller is explicitly marked `not_configured`; it does not imply runtime readiness or enable managed-runtime operations.

This is lifecycle orchestration only: it does not provision release trust/replay state, fetch manifests, invent probe commands, or alter ADR-066 inference routing. Focused local validation is pending; see `docs/history/VALIDATION_LOG.md`.

### Batch 06 — signed-manifest runtime probe policy integration (FOCUSED LOCAL VALIDATION PASS)

Runtime Manifest v2 now accepts an optional signed per-package `probe_policy` containing separate health/capability argument vectors, a bounded timeout and an allowlisted environment. Candidate fingerprints bind the policy when present while preserving the previous canonical fingerprint for packages without it. The consent provider resolves policy only when the installed artifact matches the trust-verified manifest sequence/digest, candidate fingerprint, target, package digest and entrypoint, including dependency packages. The policy resolver does not cache converted policy objects and consults the provider on each callback. Only the provider may reuse its bounded verified-manifest cache while the manifest is unexpired and its sequence/digest match the installed record.

Activation composition now creates the bounded callback adapter from this signed policy resolver; Desktop/HTTP cannot provide command arguments or environment. Missing signed policy fails closed at activation. No llama.cpp flags or capability semantics are invented. Developer-reported focused local validation passed on 2026-11-21: pytest **104 passed, 38 subtests passed in 5.46s**, targeted compileall completed without errors, and targeted Ruff returned **All checks passed!** after the final UP037 annotation correction (`5b3be23a455bd6651cf4bc5b90ebadb98055aed0`). The fixture timeout was increased to 10 seconds before the successful pytest rerun. This is not full Batch 06 acceptance; see ADR-100 and `docs/history/VALIDATION_LOG.md`. Windows process-tree supervision, OS resource isolation, concrete production policy values, packaged trust/replay and real inference routing remain open.

### Batch 06 — bounded runtime probe execution boundary (FOCUSED LOCAL VALIDATION PASS)

Release-owned runtime probes now have a reusable POSIX process-execution primitive. It executes a package-contained absolute executable without a shell or inherited environment, bounds arguments and environment, caps each output stream during reading, limits timeout and concurrency, and terminates the process group on timeout/output overflow. It returns structured bounded process evidence; runtime-specific command policy and capability interpretation remain outside the runner. This is not an OS sandbox or resource quota and is not yet connected as the default activation callback. Windows process supervision and production release policy remain open. Focused local validation passed on 2026-11-21: 9 tests, targeted compileall, targeted Ruff. This does not establish production probe policy or integration. See ADR-098 and `docs/history/VALIDATION_LOG.md`.

### Managed runtime installation — cross-process publication boundary (FOCUSED LOCAL VALIDATION PASS)

Final developer-reported focused validation passed: **73 pytest tests and 11 subtests**, targeted compileall without errors, and targeted Ruff (All checks passed!). The installer lock serializes cooperating installer lifecycles; the shared runtime transaction lock covers only final package publication and registry commit, not network download/extraction. External writers and interrupted-install crash recovery remain outside the guarantee. See docs/history/VALIDATION_LOG.md.

### Managed runtime activation — cross-process transaction boundary (FOCUSED LOCAL VALIDATION PASS)

The managed-runtime registry and activation lifecycle now share an application-state-root advisory lock. Registry read-modify-write mutations and activation/rollback/recovery hold the same process lock, preventing lost registry updates between cooperating Backend processes. Controller status uses the same lock for a consistent pointer/registry snapshot. Read-only registry access remains non-provisioning. The guarantee is cooperative only; direct external writes are not serialized. Developer-reported focused validation passed: **68 pytest tests and 11 subtests**, targeted compileall without errors, and Ruff **All checks passed!** See `docs/history/VALIDATION_LOG.md`.

### Managed runtime installation — cross-process publication boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The explicit Runtime Manifest v2 installer now holds a dedicated application-state-root install lock across download, extraction and install lifecycle, preventing cooperating installer instances from racing over shared candidate-bound resumable artifacts and staging. It does not hold the activation transaction lock during download/extraction. Final immutable package-directory publication, registry reconciliation, inactive inventory publication and failure cleanup run under the shared runtime transaction lock used by registry mutation and activation/rollback/recovery. Lock order is install lock then runtime transaction lock; recursive same-thread installation is rejected and progress/checkpoint callbacks remain outside the transaction lock. Both locks are advisory and do not serialize external writers; interrupted install crash recovery remains separate. Focused local validation is pending; see `docs/history/VALIDATION_LOG.md`.

### Managed runtime activation — bounded capability evidence

The activation manager validates release-owned capability probe output against the Runtime Manifest Contract v2 maximum of 64 identifiers and its identifier grammar. Malformed or oversized evidence is rejected before active-pointer publication. User-reported focused validation passed: **60 tests + 11 subtests**, targeted compileall without errors, and targeted Ruff (`All checks passed!`). This guard does not replace concrete release-owned platform probes or establish timeout/process isolation.


The activation manager validates release-owned capability probe output against the Runtime Manifest Contract v2 maximum of 64 identifiers and its identifier grammar. Malformed or oversized evidence is rejected before active-pointer publication. This guard does not replace concrete release-owned platform probes or establish timeout/process isolation.


### Batch 06 — release-owned activation composition hook (SOURCE COMMITTED; VALIDATION PENDING)

Backend now exposes an explicit release composition path for managed runtime activation. The builder joins the existing consent provider's validated storage/replay context and exact trusted-candidate lookup with a single shared ManagedRuntimeRegistry, RuntimeActivationManager, InstalledRuntimeClosureResolver and RuntimeActivationController. It performs no manifest fetch, installation, activation or replay provisioning while composing. User-reported focused local validation passed: **56 tests + 11 subtests**, targeted compileall without reported errors, and targeted Ruff (`All checks passed!`). This confirms the composition implementation slice only; production probe implementation and packaged release wiring remain open.

Release bootstrap must call configure_release_runtime_activation() before lifespan startup and supply a verified host target. Probe arguments and environment are resolved from the trust-verified signed Runtime Manifest v2 package policy; the normal application startup keeps the controller unset. A configured controller is recovered by the existing lifespan hook before requests are served; late configuration and replacement are rejected. This lifecycle remains distinct from Native Inference readiness and cannot override the signed app-bundle path protected by ADR-066. Focused local validation is pending.

### Batch 06 — shared trusted candidate lookup for activation (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

`RuntimeConsentCandidateProvider` now exposes `resolve_trusted_candidate(runtime_id, version)` for `InstalledRuntimeClosureResolver`. The method shares the same release acquisition configuration, pre-existing replay checkpoint, signed-manifest verifier, platform target detection and trusted catalog resolver used by consent review. Exact identity and review-metadata completeness are required. No startup fetch or replay provisioning occurs. The new release composition hook remains opt-in and requires externally supplied bounded non-shell probes; the app-bundle routing boundary under ADR-066 is unchanged. User-reported focused validation: 41 tests + 11 subtests passed, targeted compileall completed without errors and targeted Ruff returned `All checks passed!`. Source commits: `6ca496acbac1372afe73b11d0a28d58e56709c5f`, Ruff cleanup `448ed0e4916257fb41f39eefa2565a4b3d60bfe2`, import ordering `9ddfb12819437d163eb7bd237629973d41b549e3`, tests `aeecc99ac672b871b0bc94ed966ea357a1d27140`, Ruff correction `94b71f6d467f47605714cba8261576949adb6946`.

---

### Batch 06 routing-boundary regression follow-up — 2026-11-21

Ruff findings from the first local run were corrected: `SUPPORTED_PLATFORMS` now has a `ClassVar[set[str]]` annotation, test imports are sorted, and the competing managed-runtime fixture contains a valid pointer and executable. The user-reported post-fix run passed: 8 focused tests, targeted compileall and targeted Ruff (`All checks passed!`). See `docs/history/VALIDATION_LOG.md`.

### Batch 06 — managed activation and inference routing boundary (2026-11-21; SOURCE COMMITTED; VALIDATION PENDING)

`RuntimeActivationController` manages the installed-runtime lifecycle, but the active pointer is not a universal inference-routing override. In the Desktop-launched macOS app, `MYAGENT_APP_BUNDLE_PATH` takes precedence and `build_runtime_registry()` resolves only the executable under the signed `.app` bundle; explicit executable and managed-root overrides are ignored in that composition. This preserves ADR-066 and ensures managed activation cannot bypass bundled artifact verification or real-generation readiness. The unbundled development composition retains its existing managed-pointer resolution behavior. A regression test was added for the precedence boundary; focused local pytest (8 passed), compileall and Ruff passed. See `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.
## UMRMP Batch 06 — Activation controller snapshot consistency (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

The activation controller serializes lifecycle operations. Status acquires the controller and activation-manager transaction locks while reading managed inventory, active identity, rollback availability and recovery marker. This prevents API consumers from observing a mixed snapshot while the active pointer and registry flags are reconciled. A threaded regression covers lock-boundary behavior. User-reported validation: 30 tests + 11 subtests passed, targeted compileall completed without errors and targeted Ruff returned `All checks passed!`. Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, `13563d285c1a8a9ba65c71b885ecc1c574c29481`, `606c27243e92baec4d1c919de16c3ef5fd153dd8`. Release-owned trusted-candidate lookup/probes, packaged acceptance and real inference remain open.

The activation controller serializes lifecycle operations. Status acquires the controller and activation-manager transaction locks while reading the managed inventory, active identity, rollback availability and recovery marker. This prevents API consumers from observing a mixed snapshot while the active pointer and registry flags are being reconciled. A threaded regression covers lock-boundary behavior. Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d` and `606c27243e92baec4d1c919de16c3ef5fd153dd8`. Focused local validation is pending. Release-owned trusted-candidate lookup/probes, packaged acceptance and real inference remain open.

## UMRMP Batch 06 — Runtime activation and recovery boundary (2026-11-21; CORE AND API/DESKTOP FOCUSED LOCAL VALIDATION PASS; RELEASE COMPOSITION OPEN)

The installed-runtime inventory remains separate from the inference-time executable resolver. `RuntimeActivationManager` owns the transaction that validates contained entrypoints, invokes release-owned health/capability probes, persists the prior active-pointer snapshot and atomically replaces `active-runtime.json`; the pointer is the activation commit point and registry active flags are reconciled afterward. `InstalledRuntimeClosureResolver` maps a currently trusted exact catalog candidate to the unique installed dependency-first records by target, package digest, manifest sequence/digest, candidate fingerprint and entrypoint. `RuntimeActivationController` composes that resolver with the manager and produces the bounded lifecycle API response. Required capabilities come from signed package metadata, never Desktop input. Candidate lookup and bounded non-shell probes remain release-owned; `app.state.runtime_activation_controller` is still unset by default. Explicit rollback/recovery preserve immutable package directories. Authenticated Backend routes and Desktop confirmation controls remain fail-closed while composition is unavailable. User-reported controller validation: 29 tests + 11 subtests, targeted compileall and targeted Ruff PASS (`All checks passed!`); the import-order correction is committed in `d0eb00d3050f5eb58fbc40500dc7c434851802d0`. Packaged trust/replay provisioning, concrete release probe adapters, packaged platform acceptance and real model inference remain open. See ADR-097, `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

Focused user-reported local validation after syncing through `28f11af4d8cd0ec9a785e93181f2d7139f03df48`: targeted Backend tests **35 passed, 11 subtests passed**; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. Production probe composition, API/Desktop wiring, startup recovery invocation, packaged platform validation and real inference smoke tests remain open. See `docs/history/VALIDATION_LOG.md`.

---

## Ordinary Chat Asset Management boundary — ADR-084 (2026-11-17)

Ordinary Chat image assets are owned by the Backend `ChatAssetManager`, a separate boundary from Computer Use's `VisualEvidenceStore`. The manager issues opaque asset IDs and binds transient input/generated assets to an exact request and conversation. The API never returns local filesystem paths; local inference adapters receive bounded bytes or an opaque asset handle, not ambient filesystem authority.

Input images and generated outputs remain memory-only for 15 minutes by default, with bounded full raster decoding, one-frame-only JPEG/PNG/WebP support, per-image and aggregate memory quotas, and process-shutdown cleanup. A generated result becomes durable only after an explicit authenticated Desktop save action. Saved generated assets use a private app-state `assets/` directory, SHA-256 manifest, atomic staging-directory publication, disk quotas and explicit deletion. User input assets cannot be saved through this contract.

The current GGUF/Ollama vision endpoints still accept their existing Base64 payloads; this batch adds the separate asset lifecycle/API but does not yet migrate inference dispatch or the Flutter attachment UI. AgentContainer terminal cleanup now releases transient inputs on successful completion and all transient assets on failure/cancellation, while preserving generated outputs for display/save; TTL and shutdown remain backstops. Later Chat orchestration must pass request-bound asset IDs and preserve source lineage for edits. This Chat asset lifecycle does not replace or alter the separate Operation-bound Computer Use VisualEvidenceStore and ADR-080 CU-G consent/adapter boundary. See ADR-084, ADR-080 and `docs/backend/CHAT_ASSET_MANAGEMENT_CONTRACT.md`.

---

## Ordinary Chat multimodal capability boundary — ADR-083 (2026-11-16)

Ordinary Chat uses a local-only, manually selected task/model flow. The exact selected `runtime_id` + `model_id` + immutable runtime/model fingerprints must have verified evidence for the requested task in the Backend Multimodal Capability Registry. The registry is an admission check, not an automatic router: no model ranking, substitution, fan-out, cloud execution or fallback is allowed. The quality target is highest quality for the selected model/runtime; it is not a cross-model benchmark ranking.

The target Chat flow is Flutter Desktop → manual task/model selection → FastAPI multimodal request orchestration → capability registry → one local adapter → typed response/managed asset reference. Existing Local GGUF/Ollama text and vision paths remain intact. Ordinary Chat image generation/editing are available only through the exact manually selected, verified MLX-Gen 0.38.0 local runtime and its dedicated transient Chat asset path; there is no automatic model substitution, cloud fallback or implicit routing. The Backend forwards the runtime's JSONL progress events through a request/conversation-scoped authenticated read endpoint, and Desktop polls only while that exact request is active. The percentage is runtime-derived, monotonic and reaches 100 only after successful transient asset registration. See ADR-125 and the Multimodal Chat Contract.

Computer Use does not use the Ordinary Chat multimodal asset/attachment path. Its separate, Operation-bound visual-evidence path is governed by ADR-080 CU-G: API image processing requires exact allowlisted protocol/model/HTTPS destination and explicit per-Operation consent; Local Ollama requires live `/api/show` Vision capability and dispatch-time authorization. WebView and Local GGUF remain text-only for Computer Use. Providers/adapters cannot mutate Workspace; Workspace mutation remains ActionProtocol → ActionValidator → ActionExecutor. See ADR-080, ADR-083 and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## Current ordinary Chat attachment boundary — 2026-11-16 (ADR-082)

Ordinary Chat uses one general paperclip picker. The picker accepts arbitrary file types, but dispatch is capability-gated: bounded UTF-8 text/reference files are converted to untrusted prompt data for Local GGUF/Ollama; JPEG/PNG/WebP images go only to a verified GGUF vision runtime or an Ollama model whose live `/api/show` capability includes `vision`. Other formats and Providers without an attachment contract fail closed with `Not supported`. Selected bytes are transient and are not persisted in conversation history.

This is distinct from Computer Use: the Ordinary Chat attachment route rejects image attachments on Computer Use Requests. Computer Use visual evidence is held in its separate Operation-bound VisualEvidenceStore and may be processed only through the ADR-080 CU-G typed API/Local Ollama adapters after the required one-shot capture and exact-destination consent. WebView and Local GGUF remain text-only; no generic attachment, hidden Tool channel or fallback is permitted. See ADR-080, ADR-082, ADR-073 and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

# 2026-11-11 — ADR-076 Batch 2: Dual Observation Runtime (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The source now coordinates the existing semantic Accessibility observer and a separate local Visual Capture path under one approved Backend-owned Operation. The two modalities have independent result states, timestamps and references. AX failure does not trigger Visual Capture; Screen Recording failure does not disable AX.

Visual Capture requires both (1) a separate, default-off Desktop consent decision that Backend binds to the original Operation proposal digest and exact Operation/request/conversation identity, and (2) Screen Recording TCC granted to the actual native capture client: the Flutter macOS Runner. The Runner capture call performs a passive TCC preflight, requires the approved application to be frontmost and exactly one visible window, and captures one bounded frame through ScreenCaptureKit. The capture path does not request TCC permission itself; the explicit Settings permission action remains separate.

Desktop runs the observation callback after verified launch/focus Actions and before terminal Operation finalization. The Backend observation endpoint revalidates active request/Operation identity, Operation digest, deadline and consent. The native `SCWindow.windowID` is retained as the exact capture locator. AX uses the existing trusted helper and request-scoped snapshot registry. Visual PNG bytes use a distinct in-memory evidence store with per-Operation ownership, one-shot enforcement, a 4 MiB image limit, 4,194,304-pixel limit, 16 MiB aggregate memory budget, 64-entry cap and maximum 30-second retention with active expiry cleanup; animated PNG chunks are rejected. Bytes are never returned in the API response and never enter Provider context, Action results, conversation history, telemetry or logs. Text-only `EvidenceEnvelope` validation is unchanged.

Request cancellation cancels request-owned ProcessManager helpers and clears AX snapshots and visual evidence. Operation deadline expiry rejects observation and clears request-owned evidence. Desktop checks the Operation deadline before invoking native capture. The native capture call is bounded by a 15-second Desktop timeout and revalidates the same visible window ID and frontmost app after the capture. No screenshot is persisted to disk, no audio/cursor/continuous stream is captured, and there is no AX/Visual fallback.

**Source status:** Backend, Desktop and native Runner integration plus focused direct/regression test source are committed on `main`. No tests, formatters, analyzers or native builds have been run in this environment at the user's request. Live macOS Screen Recording/Accessibility TCC behavior, actual ScreenCaptureKit capture and end-to-end acceptance remain open.

See ADR-076 Batch 2 in `docs/03_ARCHITECTURE_DECISIONS.md` for the normative scope and test matrix.
---

> **2026-11-10 — ADR-076 Batch 1 runtime slice:** Operation Action dispatch enforces the immutable Operation deadline immediately before the native side-effect boundary and limits the Action timeout to the remaining whole-second budget. An Action that reaches its dispatch boundary after expiry is durably closed without dispatch. Startup recovery marks interrupted durable Operations unknown before recovering their persisted request lifecycles. Developer-reported local validation on `0f5130ca9c56ea458b8fa69a20589849aadd5b48`: 49/49 focused tests PASS; compileall and diff-check completed without reported errors. Remaining Batch 1 work and full Backend/macOS acceptance remain open. No process-wide Execution Gate exists or may be reintroduced.

> **2026-11-11 — Computer Use execution policy update:** The process-wide `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` opt-in gate has been removed by ADR-078 Amendment F. Computer Use is enabled by default in the local runtime; ordinary per-Action approval, request admission, policy validation, cancellation and platform adapter checks remain in force. Historical references below to a default-off global gate are superseded by this update.

> **2026-11-04 — Batch 6 source status:** Main Chat's Local Ollama Computer Use path now supports explicit text-file selection, authenticated request-bound staging, a blocking digest-bound approval dialog and one-time Backend release of approved UTF-8 text as untrusted reference content. This is source-only status; focused Backend/Flutter tests, formatter, analyzer, full suites and packaged macOS/TCC/Ollama E2E remain NOT RUN. Keep both Computer Use execution gates disabled.

# Current Computer Use architecture — Text-only OS and application control (2026-11-04)

**Status:** TARGET ARCHITECTURE ACCEPTED; BATCH 6 SOURCE UPDATED; LOCAL VALIDATION PENDING (2026-11-04)  
**Decision:** ADR-073 supersedes ADR-072's multimodal transfer scope. ADR-069/070/071 remain binding where compatible.

## Architectural boundary

Computer Use is a local operating-system and application-control capability. The selected model communicates with it only through bounded textual commands and textual/structured-text results. No image, screenshot, audio, video, binary attachment, Base64 media or multimodal payload is exchanged with the model.

```text
User
  ↓
Flutter Desktop Chat
  ↓
Selected Provider / Model (reasoning only)
  ⇅ text / structured text only
Semantic normalization
  ↓
ActionProtocol (canonicalization + strict schema)
  ↓
ActionValidator + ComputerUsePolicy
  ↓
Immutable per-Action approval (user consent)
  ↓
ComputerUseExecutionUseCase / Coordinator
  ↓
ActionExecutor → ActionRegistry → ComputerUseEngine
  ↓
Trusted local OS adapter
  ├─ application/window discovery (text metadata)
  ├─ launch / focus / close supported applications
  ├─ pointer and keyboard operations
  ├─ bounded, allowlisted process operations
  └─ local Accessibility / OCR observation
          ↓
     sanitized bounded text result
          ⇅
Selected Provider / Model
```

## Data and trust rules

- Model → Computer Use: typed action proposals, textual parameters, identifiers and structured metadata. No arbitrary scripts, shell fragments, executable payloads or media.
- Computer Use → Model: action status, errors, application/window metadata and text extracted locally through Accessibility/UI Automation/OCR. No screenshots or media.
- Local OCR/Accessibility may inspect pixels or native UI structures internally where technically required, but only text/structured text crosses the model boundary.
- Observations are untrusted input. They do not grant authority, alter policy, or bypass ActionProtocol, validation or approval.
- Each mutating or privacy-sensitive action remains independently approved and bound to the canonical action digest, request, conversation and selected Provider/model.
- Process execution is a separately constrained capability; adapter support does not imply policy authorization. No unrestricted shell.
- Workspace mutation remains outside Provider authority and must continue through the canonical Local Agent execution boundary.

## Shared local evidence provenance

Local evidence metadata uses the versioned `EvidenceEnvelope` contract (`docs/protocols/COMPUTER_USE_EVIDENCE_CONTRACT.md`). Each envelope carries the owning request, source adapter/category, exact target, source locator, source timestamp, opaque content reference and digest, text-only content type, completeness and trust classification. The envelope is a metadata DTO: it does not fetch or verify bytes, establish freshness, or authorize actions. Referenced UI, filesystem, terminal, IDE and application content remains untrusted data.

The existing `ComputerUseDataEnvelope` describes text payload transfer and remains separate. The request-scoped UI `ObservationSnapshotRegistry` also remains a distinct store; integration between snapshot records and the shared envelope, approval digest binding and pre-dispatch freshness checks are future slices, not completed by the DTO alone.

## Reuse versus migration

**Retain and reuse:** ActionProtocol, ActionValidator/ComputerUsePolicy, ActionExecutor/ActionRegistry, ComputerUseEngine, trusted adapter boundary, app/window discovery metadata, durable approval store/digest, Desktop authentication, request/provider/model identity binding, execution coordinator, cancellation/timeout/terminal fencing, status UI and existing tests where compatible.

**Migrated in Batch 5:** screenshot/window capture routes and capture-service composition retired; obsolete screen-capture/observation modules and stale exports removed; `READ_SCREEN` removed from adapter support and policy allowlists (legacy enum retained only for compatibility and rejected fail-closed); Desktop ingress narrowed to session registration and bounded UTF-8 text-file upload. The read-only Accessibility observer and `OBSERVE_UI_TEXT` remain the supported text observation path. The text upload service is not yet connected to the main Chat file-picker UI. Remaining migration/acceptance: full Backend/Flutter validation, packaged macOS build/TCC, end-to-end Chat proposal/approval/execution/verification and any remaining stale documentation/UI references.

**Do not assume:** all applications expose Accessibility text; every process action is authorized; a helper's completion proves a UI mutation; or the disabled execution path is operational. The current macOS observer reads only the unique frontmost focused window and fails closed when focus/identity is absent, ambiguous or changes during traversal.

## Target lifecycle

1. User enables Computer Use for one Chat turn and selects one Provider/model.
2. Backend admits and binds the request identity; no Provider fallback or fan-out.
3. Provider proposes a supported textual action.
4. Semantic layer normalizes it; ActionProtocol parses and canonicalizes it.
5. Validator and policy check schema, target, capabilities, risk, scope and limits.
6. User approves that exact action and digest.
7. Local execution coordinator claims it once and dispatches through ActionExecutor/Registry/Engine to the trusted adapter.
8. Adapter performs only the explicitly approved Action and returns its bounded result. It must not invoke a hidden observer as a side effect.
9. If read-back is required, `OBSERVE_UI_TEXT` is proposed as a separate read-only Action and requires its own explicit approval; the macOS observer reads only the unique focused window of the frontmost target app and rechecks focus after traversal.
10. Backend validates and correlates each Action result to its own action/request identity; the selected Provider receives bounded text only. Cancellation, timeout, failure, unknown outcome and terminal cleanup remain explicit and fail-closed.

## Current implementation posture

Historical Batch 5 snapshot: legacy screenshot/window READ_SCREEN transport was retired and text ingress / Accessibility observation remained. This dated status note is not a current global execution-gate rule. Current Computer Use authority is ADR-080 and its Session Contract; runtime availability is determined by request identity, explicit per-Operation approval, policy, the production Action catalogue, TCC and validation evidence.

---

## 2026-10-31 — Chat-wide Local Computer Use architecture contract (DESIGN BASELINE)

Chat Composer Computer Use is defined as a Chat-level capability, independent of Workspace ownership. The user-approved decisions are Local execution, Selected provider/model only, and separate explicit approval for every Action. The trusted flow is Chat request → selected provider proposal → semantic normalization → ActionProtocol → ActionValidator/ComputerUsePolicy → Pending Approval → Local Agent / ComputerUseRuntime → OS adapter → observation/verification → response through the same selected provider.

Provider output and observed screen content are untrusted. Approval is bound to the immutable canonical Action and digest; it does not bypass validation or policy. Multi-provider routing, silent fallback, direct provider OS/filesystem access, and batch execution under one approval are prohibited. Chat, Workspace and Computer contexts remain separate.

Historical ADR-069 design reference. Current Computer Use behavior is governed only by ADR-080 and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-10-27 — Bundled macOS inference engines (implementation partial)


For the macOS Apple Silicon target, runtime-engine discovery and engine binary acquisition are being replaced with a local application-bundle inventory. The target engine families are llama.cpp, ONNX Runtime (with CoreML where built and verified), MLC LLM, and whisper.cpp. Engine runtimes and model weights remain separate. A local metadata asset and UI are in place; the native artifacts, build phases, code signing/notarization integration, and real engine smoke tests are not yet accepted. The UI no longer triggers runtime catalog discovery, and external PATH executables do not enable inference while bundled-engine readiness is false. See ADR-066 and docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md.

## 2026-10-25 — Durable runtime-install operation status (IMPLEMENTED; VALIDATION PENDING)

Runtime-install operation metadata is now stored in a SQLite database under the configured per-user application state root, rather than existing only in process memory. The store retains sanitized identity, progress, terminal status, error code, timestamps, and cancellation intent. Existing app-state storage must already exist and pass private-directory checks; the API fails closed with a service-unavailable response if durable state cannot be opened. It does not create storage as a side effect of starting an operation.

At backend startup, persisted operations left queued/running are marked failed with RUNTIME_INSTALL_INTERRUPTED_BY_RESTART; the installer is not resumed automatically because its in-flight trust, download, extraction, and activation state cannot be safely reconstructed from a status record alone. This recovers operation observability, not execution resumption. The implementation still assumes a single active backend process for cooperative cancellation delivery; multi-worker cancellation signaling and full installer crash recovery remain open. Runtime acquisition stays fail-closed and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Development runtime acquisition API/UI wired (VALIDATION PENDING)

An explicit runtime install API and Desktop consent flow now connect the signed schema-v2 catalog to the existing dependency-closure installer, resource preflight, bounded HTTPS artifact retrieval, digest/size verification, safe extraction, health checks, atomic activation, and post-activation registry refresh. Signed license, upstream source, immutable source revision, and provenance metadata are required for every package. The API currently caps aggregate download size at 512 MiB because the coordinator buffers the closure in memory. The bundled acquisition configuration remains empty; development requires separately supplied trusted configuration and replay state. Progress/cancellation, packaged validation, and real download-to-generation E2E remain open. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Managed Runtime activation-to-inference boundary (VALIDATION PENDING)

Runtime Manifest v2 activation writes an atomic `active-runtime.json` containing the package-directory map and signed-manifest-defined entrypoint paths. At startup, the inference registry validates this pointer and resolves the activated executable; bootstrap may derive the managed runtime root from the launcher-owned `MYAGENT_APP_STATE_ROOT`. Startup remains read-only and never creates storage, fetches manifests, or installs artifacts. The v2 installer is still not connected to an explicit API/UI acquisition flow, and real runtime download-to-generation is not proven. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Native Inference boundary — current source status (2026-10-23; not accepted)

The current implementation separates read-only Native Inference status from runtime acquisition and model generation. Backend startup resolves only already-installed runtime configuration and must not fetch manifests, download/install runtime artifacts, provision replay state, or load a model implicitly. Batch 04 adds an explicitly user-triggered, authenticated UMRMP v2 candidate review/consent API. The lazy provider verifies the signed manifest and existing canonical replay checkpoint on review and decision requests; the checked-in acquisition config remains empty, so production candidate review fails closed.

The macOS Desktop source has a BackendSupervisor, Application Support root handoff, and signed-bundle app-version handoff. This source-level slice remains locally and package-unvalidated, and no equivalent Windows supervisor has been established. The setup UI now includes candidate-bound Approve/Decline/Defer consent controls, but no consent decision invokes the updater or starts acquisition. The v2 downloader/installer/activation/health-check/rollback integration, separate trusted model catalog/lifecycle, real GGUF smoke generation, and integration through the existing Provider Router remain incomplete. Inference output remains untrusted and must stay behind the canonical Agent Core / ActionProtocol / ActionValidator / ActionExecutor boundaries. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Semantic frame recovery at the Desktop Provider boundary (2026-10-21; validation pending)

The Desktop SSE extractor has a narrowly scoped recovery for the observed case where the request-framed semantic JSON body and its valid 20-hex END marker are present but the leading BEGIN marker is absent. Recovery is allowed only when the captured prefix is a complete non-template JSON object with both required classification fields (`intent_class` and `operations`). It restores framing metadata only; it does not rewrite the JSON body or the END token. Missing/invalid END markers, malformed JSON, template payloads, and already-present BEGIN markers are not repaired.

The backend remains responsible for correlating the preserved END token to the outer request ID before parsing/admitting the classification. This does not authorize a user-facing answer or any Workspace action. CHAT/QUESTION still follows isolated classification → fresh Provider conversation → original user prompt → response-only answer; classification JSON remains internal. Local Flutter tests and live macOS/backend E2E are pending, so the flow is not accepted.

---

## Isolated Provider classification and response generation (2026-10-21; local validation required)

The first Provider conversation is now explicitly scoped to request-type classification. It returns a bounded classification envelope and is not allowed to answer the user or produce a plan/operation graph. After that conversation completes, CHAT/QUESTION is routed to a separate response-only Provider interaction with the original request. ChatGPT's Desktop bridge must confirm a fresh conversation before sending that second interaction.

Current incremental boundary:
- CHAT/QUESTION: isolated classification → new response-only interaction → correlated response extraction.
- TASK: isolated classification → separate structured semantic resolution → ActionProtocol/ActionValidator/ActionExecutor boundary.
- PROJECT: isolated classification → dedicated project-planning template in a separate interaction → request-correlated plan validation → durable admission and approval gate. No implementation is queued before approval.
- AMBIGUOUS or classification/semantic disagreement: fail closed; no side effects.

The classifier, response-only, and project-planning stages share the outer request ID but have distinct provider interactions. Chat answers and project plans require matching request-specific BEGIN/END markers; extractors remove only the markers and preserve the body. The classifier's JSON is internal routing metadata, never a user-visible answer. Local backend tests and real macOS E2E are still required.

---

## Durable Project admission path (implementation status: validation pending)

The system-level request path remains unchanged: user request → provider-backed semantic classification → deterministic validation/routing → controlled execution boundary. Provider output is untrusted proposal data and cannot itself authorize an Action.

For a validated PROJECT plan, `ProjectCreationAdmissionBoundary` now connects the planning result to the existing `ProjectMissionInitializationBoundary` / bootstrap integration and `ProjectControlPlaneMaterializer`. The provider send route returns `planning_review_required` only after this admission path completes. It does not queue the plan to the ordinary `RequestWorker`, and this boundary does not execute Tasks. Execution remains gated behind the explicit Project `Resume Build` flow and the canonical ActionProtocol → ActionValidator → ActionExecutor path.

This implementation has source-level review only. Tests, rollback fault injection, full backend validation, and real macOS Desktop E2E have not yet run; therefore this describes the intended code path, not accepted end-to-end behavior.

## 2026-10-19 — Project-creation architecture conformance audit

### Canonical Project Creation lifecycle (the supplied `architecture.png`)

The system-level request flow above and the Project Creation lifecycle below are separate views. The former is the outer request/security architecture; the image is authoritative for the Project Creation subflow:

1. Classify the request and identify PROJECT intent independently of ordinary task execution.
2. Initialize a durable Workspace and stable Project identity/control structure.
3. Persist a complete reviewable plan: architecture and technology choices, documentation responsibilities, phases, batches, Tasks, dependencies, routing requirements, output contracts, and verification intent.
4. Stop in `planning_review_required`. No implementation Task may start at this stage.
5. Only an explicit Resume Build request may transition the Project to execution.
6. Resume selects eligible Tasks using dependency, phase, Batch, and execution-state information; each Task is routed to a Provider selected for its capabilities and complexity.
7. Source artifacts are written to the intended Workspace paths through the canonical ActionProtocol → ActionValidator → ActionExecutor boundary. Project-control metadata and plan records remain separate from generated source files.

### Repository conformance finding (2026-10-19)

Source review found that `backend/api/providers.py::send_prompt` currently returns `awaiting_plan_persistence` for an admitted Project plan and deliberately does not queue it to the ordinary RequestWorker. That is fail-closed, but it is not completion of the image's lifecycle: this route does not yet call the canonical Project bootstrap and `ProjectControlPlaneMaterializer` to create the Workspace, persist the validated plan, and establish the review-required pause. Existing `backend/api/project.py` exposes Project inspection and Resume endpoints, but their presence alone does not prove the initial plan is durably materialized.

Therefore the Project Creation integration remains **NOT COMPLETE / NOT ACCEPTED**. Do not describe a returned `awaiting_plan_persistence` response as a persisted plan or a successful Project creation. The next implementation batch must wire bootstrap + validated-plan materialization with atomic failure/recovery behavior, then add route-level integration tests proving: durable Workspace and plan files/control-plane state; phase/Batch/Task/dependency persistence; no build before explicit Resume Build; idempotent/retry-safe admission; and no orphaned partial Project on failure. Local backend tests and real macOS Desktop E2E are required before acceptance.

---

# Provider-First Semantic Request Architecture (2026-10-19)

The detailed protocol is `docs/protocols/SEMANTIC_REQUEST_CONTRACT.md`; see ADR-050 in `docs/03_ARCHITECTURE_DECISIONS.md`.

```text
User → Flutter Desktop UI → WebView Provider UI → Flutter Bridge
     → FastAPI / RequestWorker → Provider Semantic Admission
     → Semantic Canonicalizer + Policy Validation → Intent Router
        ├─ CHAT / QUESTION → Provider Execution → Response Parser → User
        ├─ TASK → ActionProtocol → ActionValidator → ActionExecutor → Workspace
        ├─ PROJECT → Provider Planner → durable plan → approval pause
        │           → explicit Resume Build → task execution
        └─ AMBIGUOUS / invalid → clarify or fail closed
```

Provider is the natural-language intent interpreter, not the authority to mutate Workspace. Deterministic code remains responsible for request identity/lifecycle, schema validation, allowlists, policy, authorization, Action validation, execution, persistence and recovery. Semantic response parsing and user-facing response parsing are distinct. CHAT/QUESTION answers can be ordinary text; they are not forced into the Action JSON contract. Raw rich content cannot implicitly become a filesystem operation.

The provided architecture image's durable Workspace/project planning, phase/task/dependency structure, pause-before-build, Resume Build, specialized Provider routing, and separation of project source from control-plane metadata remain intact. Provider-first admission is inserted before routing, not in place of the existing Local Agent safety boundary.

Implementation status: contract and focused tests committed; local tests and real macOS Desktop E2E have not run. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-17 — ADR-049 capability matrix baseline

The current support target spans Linux, Windows, macOS and arbitrary filesystem/deployment configurations, while direct external Workspace editing remains permitted. Since the repository has no per-environment evidence proving atomic digest-conditioned replacement against competing writers, all OS/storage classes remain unverified and disabled for existing-target CAS by default. Unknown targets return `UNSUPPORTED_ATOMIC_CAS`; new-file no-replace is a separate capability. This table is a conservative enablement status, not a claim that every environment is inherently incapable. See ADR-049 and Issue #311.

---

## 2026-10-17 — Workspace conditional replacement operating boundary

The product requires Linux/Windows/macOS and arbitrary filesystem/deployment compatibility while allowing direct external Workspace edits. This does not prove universal CAS. Existing-target conditional replacement may be enabled only where a specific target's atomic expected-state primitive is proven against all relevant writers; otherwise return `UNSUPPORTED_ATOMIC_CAS` and preserve the current file. No fallback to hash-then-replace, advisory locks, staging, or read-back. Runtime unchanged; ADR-049 remains BLOCKED / NOT ACCEPTED pending per-environment evidence.

---

## 2026-10-17 — Workspace CAS guarantee boundary (DESIGN ONLY; OWNER DECISION REQUIRED)

The canonical Local Agent Action path is not equivalent to exclusive physical write authority over Workspace. WorkspaceManager lifecycle/config writes, child processes, IDE/Computer Use, and external editors can mutate local files outside FileSystemManager. Therefore a FileSystemManager lock or an object-storage conditional-write adapter alone cannot guarantee expected-content CAS over arbitrary shared local files.

Before changing runtime behavior, the product owner must define whether CAS applies only to a separately managed target with mediated/synchronized writes, or is required despite unrestricted direct edits to the same target. The latter remains unsupported unless a concrete primitive is evidenced for every supported OS/filesystem/deployment and concurrent-writer model. See Issue #311 and ADR-049. No runtime code changed.

---
## 2026-10-17 — Workspace mutation invariant qualification (DESIGN ONLY)

The invariant that Local Agent is the canonical Workspace mutation authority describes the in-product Action path; it does not prove that every physical write (WorkspaceManager lifecycle/configuration writes, child processes, IDEs, or external editors) is mediated by FileSystemManager or excluded by OS permissions. Expected-state replacement remains blocked until the product/deployment ownership contract and supported backend OS/filesystem matrix are explicit. See ADR-049.

---
## 2026-09-27 — Phase 23.7.3 Durable Outcome & Crash Recovery Boundary

Batch 23.7.3 defines the operation-level crash recovery boundary:

`OperationIntent + SideEffectClassification → DurableOperationOutcome → RecoveryClassification → ProjectExecutionLoop`

The durable outcome lifecycle is `NOT_STARTED → IN_PROGRESS → SUCCEEDED | FAILED | UNKNOWN`. `IN_PROGRESS` must be persisted before external side-effect execution. After restart, unresolved `IN_PROGRESS` is not reset to `NOT_STARTED`; it becomes `UNKNOWN` unless authoritative terminal evidence exists. `UNKNOWN` cannot be silently retried and is handed to the later reconciliation boundary or fail-closed handling.

The outcome ledger is evidence/state authority only. Mutation remains `ActionProtocol → ActionValidator → ActionExecutor`, and `ProjectExecutionLoop` remains the sole orchestration authority. Execution success is distinct from verification success. Exactly-once execution of arbitrary external systems is not claimed.

---


## Crash-Safe Side-Effect Recovery

Phase 23.7 extends the existing execution architecture with a narrow durable operation-recovery boundary:

```text
Task / Revision / Lineage
 → Durable Operation Intent + Identity
 → ActionProtocol
 → ActionValidator
 → ActionExecutor
 → External Side Effect
 → Durable Outcome / Evidence
 → Verification / Reconciliation
 → Recovery Classification
 → ProjectExecutionLoop
```

The operation record is state/evidence authority, not an execution authority. Recovery must distinguish `NOT_STARTED`, `IN_PROGRESS`, `SUCCEEDED`, `FAILED` and `UNKNOWN`. `UNKNOWN` cannot silently become retry. Supported side effects require evidence-based classification and bounded reconciliation. Exactly-once for arbitrary external systems is not claimed.
# MYAGENT — System Architecture

## Canonical Flow

```text
User
 → Flutter Desktop UI
 → WebView Provider UI
 → Flutter Bridge
 → FastAPI Backend
 → Agent Core
 → Local Agent
 → Workspace
```

## Agent Core
Task Intake → Classification → Planning → Provider Routing → Multi-Provider Execution → Response Parsing → Action Extraction → Decision/Aggregation.

## Local Agent
ActionPlanner → ActionProtocol → ActionValidator → ActionExecutor → Workspace/FileSystemManager. ActionRegistry منبع Actionهای مجاز است.

## Trust Boundary
Provider output untrusted است. Semantic Layer آن را به intent/action canonical تبدیل می‌کند. فقط validator/executor اجازه mutation دارند.

## Request Control Plane
RequestStateManager و RequestStore هویت/persistence/lifecycle را کنترل می‌کنند. RequestWorker اجرای asynchronous، concurrency، cancellation و timeout را کنترل می‌کند. علاوه بر سقف execution concurrency، تعداد taskهای queued/running نیز با `max_pending_requests` محدود می‌شود تا backlog حافظه بدون bound رشد نکند.

## Multi-Provider Plane
MultiProviderExecutor fan-out محدود و جمع‌آوری result را انجام می‌دهد. DecisionAggregator winner را deterministic انتخاب می‌کند. ExecutionEngine فقط Actionهای winner را downstream اجرا می‌کند.

## Invariants
1. Provider → Workspace مستقیم ممنوع.
2. Raw LLM output → Executor مستقیم ممنوع.
3. Action execution بیش از یک‌بار برای winner ممنوع.
4. Failure یک Provider نباید بدون contract semantics کل aggregation را مبهم کند.
5. همه filesystem mutationها داخل Workspace boundary هستند.
6. Request backlog نباید بدون resource bound رشد کند.

## Autonomous Orchestration Architecture

The existing deterministic execution boundary remains authoritative. A new bounded orchestration layer sits above it:

```text
Mission
 → Mission Analyzer
 → Project Manager
 → Mission Planner
 → TaskGraph / Scheduler
 → Task Router
 → Provider Intelligence / Session
 → Existing ExecutionEngine
 → Verification
 → Recovery / Replan
 → Artifact / Completion
```

The orchestration components are MissionIntake, MissionAnalyzer, ProjectManager, MissionPlanner, TaskGraph, TaskScheduler, TaskRouter, ProviderIntelligence, ProviderSessionManager, AutonomousExecutor, VerificationEngine, RecoveryManager and ArtifactManager. ExecutionEngine remains the deterministic execution boundary and must not become a God Object.

### Mission, Project and Task

Mission is the user-level objective. Project is the workspace-scoped software/product state. Task is the smallest independently verifiable unit. TaskGraph records dependencies and bounded parallelism.

### Dynamic Provider Intelligence

Provider specialization is evidence-based and non-exclusive. CapabilityProfile is built from provider metadata, standardized probes, real outcomes, verification and history. Routing considers capability match, complexity, context, modality, health, quota/rate-limit state, historical success and resource policy.

### Provider Availability

Operational states include ACTIVE, DEGRADED, RATE_LIMITED, COOLDOWN, AUTH_REQUIRED, UNAVAILABLE and DISABLED. RATE_LIMITED/COOLDOWN providers leave normal routing; compatible providers may be selected with bounded failover. Re-entry requires cooldown followed by probe.

### Verification and Recovery

Task success requires verification evidence. On failure: Diagnose → Recovery Strategy → Retry/Replan → Execute → Verify. Retry, recovery and Mission budgets are explicit and bounded.

### Memory

Mission Memory, Task Memory and Provider Session Memory are separate, bounded and provenance-aware. Secrets/credential values are never stored in these records.


## Phase 24 — Project Revision Control Plane

Project revision is a control-plane concern above task-level replan:

```
User Change
 → ProjectChangeRequest
 → Target Resolution
 → ProjectDependencyGraph
 → Impact Analysis
 → Revision Plan / Preview
 → Conflict Detection / Resolution
 → Transactional Revision
 → Selective Invalidation / Regeneration
 → Existing TaskGraph Replan
 → Revision-aware Verification
 → Version / Audit History
 → Existing ProjectExecutionLoop
```

ProjectDependencyGraph is independent from TaskGraph. It models cross-level dependencies from Mission through Verification; TaskGraph remains the executable task dependency graph.

The Revision Control Plane does not execute Actions, mutate Workspace directly, replace the Planner, or create a second ProjectExecutionLoop. All mutation continues through the canonical ActionProtocol → ActionValidator → ActionExecutor boundary.

Revision activation is versioned and transactional. A failed revision leaves the previous active project version authoritative. Restart/resume requires the exact durable active revision identity.

User-owned artifacts are protected by explicit ownership metadata and conflict checks. Silent overwrite is prohibited.

Existing task-level selective invalidation, replanning and verification are integrated into this control plane rather than duplicated.
\n\n\n## Phase 25 — Generic Autonomous Project Orchestration\n\nPhase 25 adds a bounded generic intake/orchestration layer above the existing Project execution and revision authorities:\n\n```\nUser Request\n → Generic Intent Resolution\n → PROJECT / TASK / CHAT / QUESTION / AMBIGUOUS\n → Provider-backed Project Planning\n → Plan Normalization / Validation\n → Durable Project Control Plane\n → Capability / Modality-aware Task Routing\n → Existing ProjectExecutionLoop\n → ActionProtocol → ActionValidator → ActionExecutor\n → Workspace\n → Existing Verification / Recovery / Revision Control Plane\n```\n\nIntent resolution and Project planning are semantic/provider-backed boundaries. They have no Workspace mutation authority. Project control-plane materialization persists validated state but does not execute Actions. Task routing assigns compatible Provider capacity but does not execute Tasks.\n\nGeneric admission must not depend on hard-coded Flutter, Android Studio, counter-app, vendor, framework or domain recognizers. Explicit `project:` / `mission:` inputs remain compatible.\n\nThe existing ProjectExecutionLoop remains the sole Project-level execution authority, and `ActionProtocol → ActionValidator → ActionExecutor` remains the sole Workspace mutation boundary. Verification, recovery/reconciliation and Project Revision Control Plane remain existing authorities.\n\nPhase 25 architecture details: `docs/backend/GENERIC_PROJECT_ORCHESTRATION_ARCHITECTURE.md`.\n

## Canonical Project Creation → Plan Review → Resume Build architecture (2026-10-18)

**Status:** Target architecture contract; implementation conformance and real Desktop acceptance are not yet established. This section must not be read as evidence that every component is implemented.

### Component responsibilities

1. **Desktop request surface** submits the user's unprefixed natural-language request and renders canonical backend state. It does not classify project intent authoritatively, create task graphs locally, or infer success from HTTP/SSE events.
2. **Canonical intent resolver** classifies `PROJECT`, `TASK`, `CHAT`, `QUESTION` or `AMBIGUOUS`. PROJECT admission is domain-independent; ambiguous essential requirements trigger clarification.
3. **Project planning application** derives requirements, technology decisions, architecture, acceptance criteria, phase/batch/task plan, dependency graph, capability requirements and verification oracles. Provider responses are untrusted proposal data and must pass deterministic schema/invariant validation.
4. **Project materializer** creates an idempotent project identity and writes the plan/control-plane records under the configured `myagentworkspace` root. It creates implementation roots only for technologies selected in the plan. It must preserve unrelated existing files and fail visibly on conflicts.
5. **Plan review gate** marks the durable project `PLANNING_REVIEW_REQUIRED`, returns a read-back representation and blocks build execution until an explicit Resume Build command is accepted.
6. **Resume application** reloads durable state, validates schema/version/dependencies and recovers prior execution state through existing contracts. It selects eligible pending tasks deterministically in phase → batch → task order.
7. **Capability-aware TaskRouter** compares task requirements with provider definitions/profiles and evidenced capability outcomes. Selection/fallback/rejection is auditable; an unknown capability is not treated as verified.
8. **Existing ProjectExecutionLoop** remains the sole orchestration authority for execution, sequencing, cancellation, concurrency and recovery.
9. **Canonical action boundary** remains `ActionProtocol → ActionValidator → ActionExecutor → Workspace`. Provider output never directly mutates files.
10. **Independent verifier and durable evidence** verify declared task outputs, project-level acceptance criteria and terminal state. Verification is evidence, not a second execution or recovery authority.
11. **Desktop projection** refreshes from durable backend records and displays project, phase, batch, task, dependencies, routing, artifact locations, verification and failure/partial states.

### Data ownership and directory boundary

`myagentworkspace/<project-id>-<slug>/.myagent/` is the project control plane: schema-versioned project manifest, requirements, architecture, technology decisions, phase/batch/task records, dependency graph, execution state, routing decisions, verification evidence and history. Technology-specific implementation roots (for example `flutter_app/` and `fastapi_backend/`) are distinct sibling directories created only when selected by the accepted plan. Exact schema and file names must be centralized in the project materialization contract, versioned, and migrated deliberately.

Control-plane writes and implementation artifact writes share the configured Workspace security boundary but have different schemas and purposes. Both remain subject to path containment, pre-existing-file conflict rules and durable outcome handling. No provider is granted direct filesystem mutation access.

### Lifecycle and transition authority

```text
RECEIVED
  → CLASSIFYING
    → NEEDS_CLARIFICATION → RECEIVED (new clarified request)
    → PLANNING
      → MATERIALIZING
        → PLANNING_REVIEW_REQUIRED
          -- explicit Resume Build -->
          → BUILDING → VERIFYING → COMPLETED
             ↘ BLOCKED / FAILED / CANCELLED / PARTIAL / RECOVERY_REQUIRED
```

Only the canonical backend/project lifecycle owner may authorize transitions. The planning/materialization stage has a hard barrier: implementation tasks are ineligible until `PLANNING_REVIEW_REQUIRED` is durably established and the user explicitly resumes. UI rendering is a projection of this state, not its owner.

### Determinism, durability and restart

- Project, phase, batch, task, plan revision and execution identities are stable and persisted before dependent side effects.
- Materialization is idempotent for the same project/plan identity; a conflicting pre-existing path is never silently overwritten.
- Dependency edges are validated for valid references and cycles before build eligibility.
- Resume re-reads persisted state, validates the plan revision and selects only tasks whose dependencies are verified terminal successes.
- A previously verified task is not repeated without an explicit revision/re-execution policy.
- Unknown side-effect outcomes use the existing durable outcome/reconciliation policy; no new retry/recovery authority is created.
- Provider capability declarations are distinguished from probes and observed outcomes.
- Desktop progress and completion are derived from canonical task/project terminal-state contracts.

### Required integration boundaries

The implementation must integrate with existing intent resolution, project mission initialization, task graph, Phase 25 materialization, provider routing, `ProjectExecutionLoop`, ActionProtocol/Validator/Executor, Workspace and current durable recovery services. Before code changes, the audit must identify the exact existing classes, persistence models, API routes and UI entry points. New parallel orchestration or mutation systems are prohibited.

### Architecture conformance gate

The architecture is considered implemented only after source-level mapping and tests establish: (a) plan-only creation with no task execution before review; (b) durable control-plane and technology-root materialization; (c) explicit Resume Build; (d) dependency-aware ordered execution through the existing loop; (e) evidence-based provider routing; (f) independent artifact and terminal-state verification; and (g) refreshed Desktop agreement with durable state. Until real Desktop/provider evidence is recorded, Phase 25.7 remains OPEN / NOT ACCEPTED.


### Implementation checkpoint — plan-first gate and Resume Build (2026-10-18)

The first implementation slice wires provider-backed Project plans into ProjectControlPlaneMaterializer, writes review files into an initialized Workspace, records lifecycle state, and stops generic natural-language Project submission at planning_review_required. The Desktop Project API exposes plan/task/lifecycle data and Resume Build; the existing ProjectExecutionApplicationBoundary remains the execution target. Resume Build reloads the validated plan, compares review files to canonical content, serializes submissions per project in-process, and only then transitions to building.

**Validation status: NOT RUN.** These source changes are not verified runtime behavior. Local tests, formatter/analyzer, duplicate/resume/restart tests, provider-routing evidence, generated project checks and real Desktop E2E remain outstanding. The workspace root follows WorkspaceManager configuration (default folder name in code is MyAgentWorkSpaces).


### Project Creation admission regression coverage (2026-10-20; USER-REPORTED PASS)

Added `backend/tests/test_project_creation_admission.py` for the canonical admission boundary with a validated provider plan. The user reports running `python -m unittest discover -s tests -p 'test_project_creation_admission.py' -v` from `backend/`: all 3 tests passed in 0.013s. Coverage includes durable control-plane/task graph and review-file materialization, `planning_review_required` as the admission stop state (rather than Build execution), idempotent identical retries, and compensation after injected materialization failure. This focused result does not establish full lifecycle conformance, Resume Build end-to-end behavior, restart/recovery, provider routing, or Desktop E2E. Phase 25.7 remains OPEN / NOT ACCEPTED.


### Project Creation admission focused validation (2026-10-20; USER-REPORTED PASS)

The user ran `python -m unittest discover -s tests -p 'test_project_creation_admission.py' -v` from `backend/`. All 3 tests passed: plan/control-plane persistence and stopping at `planning_review_required`, idempotent identical retry, and compensation after injected materialization failure. Runtime reported 3 tests in 0.013s, OK. This is focused backend test evidence only; it does not establish full lifecycle conformance, explicit Resume Build behavior end-to-end, provider routing, restart/recovery, Desktop E2E, or full-suite health. Phase 25.7 remains OPEN / NOT ACCEPTED.


### Full backend test suite (2026-10-20; USER-REPORTED PASS)

The user-provided local output for `python -m unittest discover -s tests -v` from `backend/` reports 1,651 tests in 5.620 seconds and `OK (skipped=4)`, with no failures or errors shown. The four skip reasons are not present in the output. This validates the backend unittest discovery run for the user's checkout, but is not evidence of Flutter/macOS Desktop E2E; Phase 25.7 remains OPEN / NOT ACCEPTED pending its full acceptance criteria.


### CHAT/QUESTION response-content preservation boundary (2026-10-20)

Ordinary CHAT/QUESTION responses are provider-owned content and must be carried to the user-facing renderer without whitespace normalization or MYAGENT/DIL-specific rewriting. The renderer may convert Markdown for presentation and must sanitize active HTML, but the response string itself remains unchanged; unsafe active content is not executed. PROJECT responses remain on the dedicated project parsing/materialization contract. Desktop changes and regression tests have been authored for this boundary; local Flutter validation and live macOS E2E are pending. Phase 25.7 remains OPEN / NOT ACCEPTED.


### Historical: Semantic-admission conversation isolation (superseded by CPC-001)

For ChatGPT-backed flows, a `semantic_admission` interaction marks the provider session as requiring a clean conversation before the next user-facing `chat` or `question`. The bridge clicks a visible New Chat control and verifies a composer is available before sending the user prompt. If it cannot establish the new conversation, it fails closed with `fresh_conversation_unavailable` rather than risking an answer contaminated by the internal classification turn. This is a UI-dependent safeguard; live macOS E2E validation is required. Phase 25.7 remains OPEN / NOT ACCEPTED.


### Proposed Native Inference Engine architecture (2026-10-22)

The proposed native local-inference capability is documented in `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` and ADR-054. It sits behind the existing Backend / Agent Core / Provider Router boundary and is composed from ModelCatalog, ModelInspector, SystemProfile/ResourceProfiler, ResourcePlanner, RuntimeRegistry/RuntimeAdapter, InferenceEngine, MemoryManager and InferenceTelemetry. Runtime-specific support is explicit: GGUF/llama.cpp is the first proposed vertical slice; Safetensors and ONNX are follow-on adapters only after platform, dependency, licensing and packaging validation.

The target OSes are Windows and macOS. Resource planning must account for model weights, runtime/context/KV-cache overhead and available RAM/device memory, reserve system/application headroom, and fail safely when no supported execution plan fits. Provider output remains untrusted and Workspace mutation continues through ActionProtocol → ActionValidator → ActionExecutor. The existing WebView and bridge are out of scope and must remain unchanged.

**Status: PROPOSED / NOT IMPLEMENTED / NOT VALIDATED.** This proposal does not change the status of Phase 25.7 or the Manual Product Acceptance Gate.

## 2026-10-31 — CU-01 — Chat Composer and Backend request-intent wiring

- Composer Computer Use state is now owned by AgentShell and controlled by AgentHome; the web-search toggle retains its prior local behavior.
- Provider-backed Chat sends the explicit `computer_use_enabled` boolean (default `false`) with the selected provider and conversation ID. The one-turn value is captured and reset after submission; new/opened conversations reset it as well.
- When the selected provider is Local and Computer Use is enabled, Chat refuses the send with an explanatory message. The Local inference path is intentionally not modified in CU-01.
- Backend rejects non-boolean values and requires exactly one selected provider when enabled. The flag is stored in RequestState and propagated through deferred TaskRunner execution. No proposal, approval, OS action, or Workspace execution path is invoked by this batch.
- Workspace non-regression is binding: this change adds a Chat request path only; no Workspace Computer Use runtime, adapter, policy, or execution code was changed.
- Source commits: `23b067ff9c05fc674fbabde8779f21a8476ef2e9`, `df5f98c31e9091646a8f221d6a2e275945d9bd1b`, `1f0a57093fef914576a402b7402434914eec6c35`, `2341dab6445b64a898639da041158c14c5736f63`, `b2f226278f933f5f69cda0f17ff213844501a39e`, `b1c58f824d18afbee9d98b26cda6852c47766435`, `fa73d95ba32843f28b1a4890e6838f8181bec095`, `1af590883ff0c06e6fc087afcdec5b50f47f3a96`, `f6d4b9703abb5f9ecd642af95df8278155f83ee5`, `557f29f1f1a0284853cbeb97ebb35f2898d50fff`, `223c9e36903e06b14d9996d43acfcd44a8d94582`.
- Local validation: NOT RUN. Focused Backend/Flutter tests, full suites, analyzer, macOS build and explicit Workspace Computer Use regression checks remain required. No PASS is claimed.
- Historical ADR-069 reference; current contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; current architecture decision: ADR-080.



## 2026-11-05 — ADR-075 Batch 1C: UI Observation Binding and Dispatch-time Freshness

The macOS Accessibility observer now carries process PID plus a launch-time process-instance discriminator and explicit per-element AXIdentifier stability metadata. A unique AXIdentifier is required for actionable binding; path-derived IDs are display-only, and duplicate identifiers remain visible but non-actionable. The request-scoped registry produces a frozen `ObservationTargetBinding` only when request ownership, observation TTL, exact application/window scope and process identity all match.

CLICK and TYPE_TEXT proposals now include the exact observation and target identity in their canonical approved parameters. Admission requires an enabled element and in-bounds coordinate for CLICK, or a focused/editable AX text element for TYPE_TEXT. The existing approval digest covers these parameters. The execution use case revalidates the target immediately before ActionExecutor; the trusted macOS adapter repeats live re-observation and verifies the same process instance, focused window, unique AX identifier, element ID and role. Current bounds/enabled state and current focus/editability are checked per action.

Stale, expired, truncated, unavailable, missing, changed or ambiguous targets fail closed. This narrows but cannot eliminate the OS-level TOCTOU interval. TYPE_TEXT remains postcondition-unverified until a separate approved read-back. The canonical execution path is unchanged; no Browser/DOM, adapter router or gate activation is introduced.

**Status:** SOURCE UPDATED; FOCUSED LOCAL VALIDATION PENDING. See `docs/protocols/COMPUTER_USE_UI_OBSERVATION_BINDING.md`. Live macOS/TCC, Swift type-check, App Build and ADR-073 acceptance remain unverified.

# ADR-075 — Local Computer Use capability boundary (2026-11-05)

Computer Use is the local macOS operating-system and installed-application capability layer used by Providers for approved actions and local evidence collection. A shared capability router selects declared source-specific adapters under common request identity, semantic intent, policy, approval, cancellation, provenance and postcondition-verification contracts.

Local adapter families: macOS Accessibility/UI; workspace/filesystem; process/terminal; IDE-specific integration; and stable application-specific local APIs. OBSERVE_UI_TEXT is one bounded, focused-window Accessibility source, not a universal application-data interface. Evidence is normalized with request and target identity, source/locator, timestamp, content reference/digest, completeness and trust classification. Collected content remains untrusted data.

**Web boundary:** browser control, website interaction, DOM/accessibility extraction, page reading and web research are expressly excluded from Computer Use. They remain owned by the separate Web Search subsystem. No browser adapter is part of ADR-075. A future change requires a separate ADR and ownership review.

Filesystem, process and UI mutations remain distinct from read/evidence capabilities and must pass the existing ActionProtocol → ActionValidator → ActionExecutor boundary, exact User-intent binding, approvals, least-privilege checks, live preconditions and action-specific outcome verification. This architecture note does not add runtime capabilities, expand the allowlist or enable any Computer Use gate; local validation and ADR-073 Debug/TCC acceptance remain pending.


## 2026-11-09 — Durable Computer Use Operation Action consumer

The Computer Use Operation path now has an internal, gated consumer for a previously admitted Action. It revalidates the durable Operation and exact request fence, rebuilds the Backend-owned descriptor, and dispatches one canonical Action through ActionExecutor and ComputerUseEngine. The macOS adapter then captures fresh read-only application-state evidence for launch/focus; the shared outcome verification service checks identity, provenance, digest and freshness before the durable Action ledger is closed. The exact cancellation fence is released only after the outcome write. An uncertain executor unwind retains the fence. This consumer is composed internally only: no HTTP route is exposed, the factory defaults disabled, Operation-level success attestation remains separate, and all other Action types remain outside this Operation execution allowlist.


## 2026-11-13 — Computer Use architecture authority

- **Current decision:** ADR-080 — Task-Level Computer Use Session and Unified Provider Tool Contract.
- **Only normative Computer Use contract:** [docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md](protocols/COMPUTER_USE_SESSION_CONTRACT.md).
- **Comprehensive implementation inventory:** [docs/computer-use/COMPUTER_USE_ARCHITECTURE.md](computer-use/COMPUTER_USE_ARCHITECTURE.md).
- ADR-076 and ADR-079 remain historical records; applicable controls are consolidated into ADR-080 and the Session Contract.
- The existing `/api/v1/computer-use/sessions` route is Request-bound bootstrap/ingress, not the future durable Task-level Session Orchestrator.
- Current durable production Operation Action catalogue remains Launch/Focus only. Task-level Session, generic Provider Tool Interface, iteration persistence, feedback/replanning and Workspace integration are not implemented.
- No runtime capability is enabled by this documentation decision.

## Hugging Face package credential and failure boundary (2026-11-16; validation pending)

Hugging Face package credentials are held by the platform SecretStore behind authenticated loopback Desktop endpoints. The downloader receives the optional token only as transient task memory; it is never serialized to the recovery journal. Authorization is origin-scoped to `huggingface.co` and is removed before any allow-listed redirect. Download task errors are mapped to stable categories for authentication, access, rate limit, timeout, network, disk capacity and storage failures. Existing partial-file and digest-verified publication boundaries remain in force. Ollama remains a separate provider/runtime lifecycle and is not routed through this credential or downloader boundary.


## Native inference — Hugging Face account authorization (2026-11-16)

Desktop owns the user-facing public OAuth Authorization Code + PKCE lifecycle for Hugging Face model acquisition. It creates a random PKCE verifier/state, opens the Hugging Face authorization URL in the system browser, and receives the authorization code through a one-shot loopback-only callback listener. Desktop exchanges the code using S256 proof and transfers the resulting access token only to the authenticated loopback Backend credential endpoint. Backend remains the sole persistence authority and stores the credential in the OS-native SecretStore. The credential value is never returned through status APIs or serialized into package task journals. Public repositories remain accessible without sign-in; after browser approval a previously blocked gated package task is automatically retried with the stored gated-repository-scoped credential. See ADR **Hugging Face native Desktop authentication via public OAuth PKCE** and `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md`.


## Local image generation runtime — Batch 3 (2026-11-17; SOURCE COMMITTED, VALIDATION PENDING)

The first Apple Silicon image-generation route is a local MLX-Gen `0.38.0` subprocess adapter. It is isolated under the existing Managed Inference Storage runtime root and requires macOS arm64 plus explicitly reported Metal support. It uses the public `mlxgen capabilities` and `mlxgen generate --json-events` interfaces, and refuses unpinned runtime versions or executables outside managed storage.

Image model acquisition is an extension of the existing Hugging Face package lifecycle, not a parallel subsystem: Local AI Setup's package task endpoint, task manager, downloader, SecretStore credential path, journal, resume/cancel semantics and managed `models/` directory are reused with an optional `package_type=mlx_image`. GGUF remains the default and retains its parser gate. Image packages support pinned LFS SHA-256 or Git blob SHA-1 integrity for nested files.

Activation is not equivalent to model verification. The adapter probes text-to-image capability and returns a declared selection. Only a successful real generation registers the exact runtime/model fingerprints as verified in the multimodal capability registry. Inference runs with Hugging Face/Transformers offline flags, serial concurrency, resource/prompt/dimension bounds and timeout cleanup. The output becomes a request-bound transient ChatAssetManager asset; persistence still requires explicit save.

Runtime installation, real-device generation, local test execution and Desktop end-to-end validation remain pending. Image editing and unified Chat UI are not part of Batch 3. See `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md` and ADR-085.

## Image editing runtime extension — Batch 4 (2026-11-17; SOURCE COMMITTED, VALIDATION PENDING)

The existing local MLX-Gen image-generation adapter now also accepts image-to-image and conditional inpainting requests. The Desktop/API boundary carries only opaque ChatAssetManager IDs and exact activation fingerprints. Backend reads request-owned source/mask bytes, invokes the managed offline CLI and registers a separate transient generated output with source lineage. Source bytes are never overwritten; explicit generated-output save remains the only durable persistence path. Editing and mask support are derived from the selected model's explicit MLX-Gen capabilities response; a model without the relevant task/mode/mask flag remains unavailable. This does not connect Computer Use or grant Provider filesystem authority. See the Batch 4 runtime contract and delivery plan.


## Unified Model Runtime Management — Batch 01 (2026-11-20; source committed, validation pending)

The managed installed-runtime inventory is a separate Backend component from the inference-time `RuntimeRegistry`:

`RuntimePackageManifest / trusted candidate → consent + updater lifecycle (future batches) → ManagedRuntimeRegistry`

The new `ManagedRuntimeRegistry` persists exact installed runtime identity and provenance metadata under the existing application state root. It stores OS, architecture, backend and ABI as target dimensions, and uses only safe paths relative to the managed runtime root. It does not create state, perform network or filesystem package operations, inspect/execute binaries, or establish model compatibility.

The existing inference-time `RuntimeRegistry` remains responsible only for resolving an already-configured executable. Batch 01 does not wire inventory reads into startup or inference dispatch and does not alter the active runtime pointer. See ADR-092 and `docs/protocols/RUNTIME_REGISTRY_CONTRACT.md`.


## Unified Model Runtime Management — Batch 02 (2026-11-20; source committed, local validation pending)

The model compatibility boundary is engine-neutral and follows this flow:

`approved-root artifact → bounded format inspection → explicit model task + capability requirements → exact host target/profile comparison → compatible candidate set or structured unsupported state`

`ModelRuntimeInspector` currently composes the existing path-safe `ModelInspector` with the bounded GGUF metadata parser. It derives the model architecture from GGUF metadata and requires the task as an explicit input. Safetensors and ONNX remain unsupported because their metadata is not parsed by this batch.

`RuntimeCompatibilityResolver` compares immutable requirements against injected declarative `RuntimeCapabilityProfile` values. A match requires exact OS, CPU architecture, backend and ABI equality, plus model format, architecture, task and all required capability IDs. The resolver returns all matching profiles and per-profile rejection reasons; it does not select a runtime version, inspect installed state, or imply executable health.

The profiles are data supplied by a future trusted catalog/adapter owner. This batch does not wire the resolver to runtime catalog, consent, installer, activation, startup, API, Desktop, Provider Router or inference execution. Unknown or incomplete metadata fails closed. See ADR-093 and `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`.

## UMRMP Batch 03 — Trusted runtime catalog and package resolution (2026-11-21; SOURCE COMMITTED; FOCUSED VALIDATION PASS)

The Backend's `TrustedRuntimeCatalogResolver` is a read-only domain boundary over `TrustedRuntimeManifestV2`. The existing loader remains responsible for Ed25519 signature, freshness and durable replay verification. The resolver filters packages by exact host target (OS/architecture/backend/ABI), app semantic version and explicit capability set, then creates exact-version candidates with deterministic dependency-first required closures. Each dependency is independently checked against the app-version and capability policy.

Candidate fingerprints bind the signed manifest sequence and payload digest plus all security-relevant package, artifact, entrypoint, resource, dependency, capability, license and provenance fields. Incomplete review metadata is surfaced as not review-ready. Rejected dependency closures carry stable reason codes; partial closures are never returned.

The resolver has no network, filesystem, persistence, consent, installation, activation or execution authority. It is not wired into startup, API, Desktop or inference dispatch. Runtime acquisition remains fail-closed. See ADR-094 and `docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md`.


## UMRMP Batch 04 — User consent and approval workflow (2026-11-21; SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The consent boundary is a separate authenticated UMRMP v2 API, not an install endpoint. A lazy release-configured provider performs signed-manifest retrieval, signature/freshness/replay verification and exact target/dependency resolution only after a local Desktop review request. It requires the existing canonical replay checkpoint and never provisions trust/replay state. The packaged acquisition configuration remains empty, so production review currently fails closed.

Backend consent sessions are server-owned, random, bounded and expire after 15 minutes. Decision requests contain only the review ID, Approve/Decline/Defer action and a strict update-approval flag. The provider re-fetches and re-resolves the candidate before recording a decision; manifest/candidate drift requires a new review. Decisions are stored atomically in a private app-state journal; approval is exact-identity, expires after 15 minutes and can be consumed once. Active-version updates require a separate Desktop confirmation. The UI shows package, manifest, source, license, provenance, dependency and candidate fingerprint details. No downloader, installer, health check or activation is invoked. See ADR-095 and `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`.

### Managed runtime activation candidate resolution

The activation controller's trusted-candidate lookup adapter is implemented through `RuntimeConsentCandidateProvider`, sharing the signed-manifest verification and catalog-resolution path with consent review. Exact runtime ID/version matching and complete review metadata are required; missing release config or replay checkpoint fails closed. Focused local Backend validation passed (41 tests, 11 subtests, compileall and Ruff). The controller is not thereby enabled in release composition, and this path does not supersede the signed app-bundle inference runtime.


## Universal Runtime Extension & Management Platform — target architecture

Runtime support is modeled as a dynamic extension domain rather than a compiled list of engines. A trusted Runtime Descriptor declares publisher/source identity, target artifacts, requirements, Runtime dependencies, installer operation needs, inference protocol/capabilities and probe requirements. Descriptor parsing is untrusted structural validation only.

The platform is decomposed into:
1. Runtime Catalog and Source Registry for bounded metadata discovery.
2. Descriptor Trust and Provenance for publisher identity, origin policy and artifact binding.
3. Host Capability Inventory and Requirement/Dependency Resolver.
4. Declarative Install Plan Compiler with explicit operation capabilities and consent.
5. Sandboxed signed Extension Host for behavior not expressible through core operations or standard protocols.
6. Standard Inference Protocol Host.
7. Existing UMRMP signed Manifest v2, installer, Registry, activation, signed probes, rollback and recovery as the sole managed lifecycle.
8. Dynamic Desktop presentation of requirements, dependency plans, extension grants and lifecycle states.

No descriptor or extension may inject arbitrary shell commands, scripts, unrestricted URLs, paths or dynamic imports. Discovery, verification, compatibility, installability, installation, activation and readiness remain distinct states.

Implementation is phased under docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md. Batch 1 provides the strict Descriptor v1 parser and has developer-reported focused validation PASS (13/13 tests, Ruff and compileall). Batch 2 source provides the dynamic trusted-core connector registry and host/dependency planning primitives; its local validation is pending. Production network connectors, Extension sandboxing, UMRMP mapping and Desktop integration remain open.


## Runtime Extension Platform — Batch 2 implementation boundary

The source layer now has an explicit registry for trusted-core injected connectors, independent of Runtime IDs. Connector output is parsed by Descriptor v1 and bound to the registered source kind and HTTPS origin policy. Discovery remains unverified and compatibility remains not assessed. Host planning evaluates declared requirements, exact target dimensions and exact Runtime dependency versions, producing deterministic dependency-first plans. Required unsatisfied requirements block the plan; optional missing dependencies are warnings.

This is not a production network connector implementation and does not grant trust or install authority. Signature verification, sandboxed signed connectors, generic artifact acquisition, signed Manifest v2 mapping, install/activation, inference protocol host and dynamic Desktop integration remain subsequent work. See docs/protocols/RUNTIME_EXTENSION_RESOLUTION_CONTRACT.md.

 
## Runtime Extension Platform — Batch 2 validation update

Batch 2 source and focused validation are complete. Developer-reported evidence: 24/24 combined focused unit tests PASS, targeted Ruff PASS, and targeted compileall completed without diagnostics. This does not validate production connectors, signatures, sandboxing, artifact acquisition, Manifest v2 installation, activation, readiness or inference. Batch 3 addresses the signed Extension Host and standard inference protocol host.

 
## Runtime Extension Platform — Batch 3 source boundary (LOCAL VALIDATION PENDING)

The Backend now contains a signed Extension package admission boundary and an OpenAI-compatible HTTP inference adapter. Extension manifests are strictly parsed and signature-checked against a dedicated release-owned extension trust domain with publisher-bound keys and extension revocation IDs. Raw WASM modules are admitted only after size, SHA-256 and format checks; declared capabilities are intersected with explicit grants.

Admission does not execute code. The dispatch boundary requires an injected application-owned sandbox that attests the required no-filesystem/no-network/no-process/no-environment and bounded memory/fuel profile; without it, execution fails closed. No concrete WASM sandbox engine is included yet, so this is not a claim of operational sandboxed extension execution. Capability grants are not yet persisted or wired to the UMRMP consent workflow.

The standard OpenAI-compatible adapter uses a fixed Chat Completions route, exact configured origin allowlists, loopback-only HTTP, no redirects/ambient proxies and bounded request/response resources. Extension-to-runtime registry dispatch and real sandbox integration remain open. See `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`.

## Unified Runtime Discovery — T4

The Desktop discovery boundary composes two independent read-only Backend contracts:
- Legacy Runtime Discovery resolves the selected model's exact source-aware inventory identity and returns legacy source records plus model context.
- Runtime Extension Discovery independently collects measured host capabilities and resolves app-owned Descriptor v1 connector records against that host.

Desktop normalizes both record families into one presentation list while preserving `discovery_origin` and source identity. The Extension normalization boundary forces `source_verified=false` and `installable=false`; host-plan compatibility is descriptive and does not establish publisher trust or install authorization. Extension source failure is reported independently so Legacy results remain usable.

No Backend trust or lifecycle boundary is merged. Publisher signature admission, exact signed Manifest v2 candidate binding, consent, UMRMP installation, Registry publication, activation, probes and inference readiness remain separate.


## 2026-11-30 — ADR-080 CU-B Request-fenced Provider Interaction lifecycle (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added `ProviderToolInteractionLifecycle` to persist Session activation, IterationStarted, ProviderInteractionStarted, ProviderInteractionCompleted and IterationCompleted through SessionStore CAS. Iteration and Provider-interaction IDs are generated by the Backend. Every transition re-reads the current Session and executes under a new RequestStateManager cancellation/deadline/identity fence; stale correlation, Request terminalization, Request/Session identity drift, active Tool Call slots and invalid Session state fail closed. The existing Request-bound Tool admission method now delegates to the shared Request-fenced transition primitive while preserving its additional execution-admission guard.

This batch provides durable lifecycle orchestration only. It does not connect TaskRunner or ProviderBridge to real Provider transport, perform capability discovery, build/send Provider requests, decode/admit responses, dispatch Tools, create Operations, authorize Actions or access Workspace. The existing ProviderBridge remains text-oriented; no real Provider call or Computer Use operation was executed.

Source: `backend/agent/core/request_state.py`, `backend/agent/computer_use/provider_tool_interaction_lifecycle.py`. Regression source: `backend/tests/test_provider_tool_interaction_lifecycle.py`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, macOS/TCC or E2E were executed. No PASS is claimed. CU-B remains partial; Provider transport/TaskRunner integration, response ingress wiring and trusted Tool dispatch remain open.

Implementation commit: `b6997bfdc0e00d3bcc9c9e7ea81a0d9c588a25a0`.


## 2026-12-09 — CU-J.0 frozen Computer Use integration boundaries

CU-J.0's source-level inventory is maintained at `docs/computer-use/CU-J_SOURCE_RECONCILIATION.md`. It distinguishes the ADR-080 Task-level Provider Tool surface from the existing per-Operation Chat/Approval API. The Provider surface remains AX observation plus one-action launch/focus proposal; the per-Operation API already owns one-shot ScreenCaptureKit/TCC capture, VisualEvidenceStore, separate Vision processing consent, target resolution and Action admission/execution. These are existing owners, not services to duplicate.

ADR-073 remains text-only by default; ADR-080 Decision 7 defines a narrowly consented visual exception. AX observer/snapshot registry, capture service/ledger, VisualEvidenceStore, dual observation lifecycle, observation result assembler, OperationTargetResolver, Action execution chain and native input helper remain canonical. CU-J adds missing integration/perception/action coverage and logical pointer scheduling only. The one-application-per-Operation validation mismatch was corrected in CU-J.0; local validation is pending.


## 2026-12-12 — ADR-146 ComfyUI managed workflow integration boundary

ComfyUI is treated as a local workflow execution engine, not as a fixed checkpoint adapter. The planned MYAGENT boundary consists of an application-owned local API client/process lifecycle, read-only capability inventory, typed workflow compiler/validator, versioned workflow catalog, provenance-bound Custom Node extension manager, image/video execution Driver and bounded output/provenance pipeline. Custom Nodes are third-party executable code and remain blocked unless their immutable source, package contents, license, dependency closure, node schemas and review status are admitted and the user approves the exact candidate.

Raw workflow JSON is untrusted input and is never forwarded directly to the ComfyUI API. The compiler must reject unknown node classes, schema drift, arbitrary scripts/commands, unapproved paths/URLs and graph/resource-limit violations. ComfyUI must remain loopback-only and isolated from Backend secrets and unrelated workspace files. Runtime/extension acquisition and consent reuse existing UMRMP authorities. See ADR-146 and `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md`.

This is an architecture baseline only. The current ComfyUI adapter remains T2I-only; no new ComfyUI image/video capability is enabled by this documentation change.


## 2026-12-12 — ComfyUI read-only discovery client source slice

Added `ComfyUIReadOnlyApiClient` as a narrow inference-layer component. It can inspect only a numeric loopback ComfyUI endpoint through fixed GET metadata routes, with redirects disabled, no inherited proxy environment on its owned HTTP client, bounded response bytes/concurrency and strict node-inventory projection. The inventory is observational metadata and cannot authorize execution. The component is not yet composed with an app-owned ComfyUI process; no prompt/workflow submission or model execution path is enabled. See COMFYUI-01 and ADR-146. Local validation is pending.


## 2026-12-12 — ComfyUI typed workflow compiler source slice

Added a compiler between typed MYAGENT workflow specifications and ComfyUI prompt-graph materialization. It requires exact node-class admission records and exact socket-schema agreement with the read-only local inventory; validates task declarations, required/optional inputs, typed links, cycles, output nodes and graph bounds; and fingerprints the canonical graph with admitted package fingerprints. File/path sockets require opaque managed references resolved by a trusted MYAGENT artifact inventory, never caller-supplied paths.

The compiler is not yet composed with a trusted extension admission catalog, artifact resolver, ComfyUI process/API lifecycle or image/video Driver. It cannot submit a graph. See COMFYUI-01 and ADR-146. Local validation remains pending.


## 2026-12-12 — ComfyUI managed artifact resolver source slice

Added a filesystem-backed resolver between opaque workflow references and ComfyUI's fixed model/input/output namespaces. It consumes exact trusted records, rejects untrusted path maps, uses no-follow directory/file-descriptor traversal, checks regular-file status, size and SHA-256, and emits an immutable path map plus artifact fingerprint. The workflow compiler now requires that typed result and binds its fingerprint into the canonical workflow fingerprint. Model categories are initially allowlisted; input/mask/video assets share the managed input namespace; output prefixes require a safe single component and an empty request-owned output directory.

The resolver does not establish inventory provenance, create/copy artifacts, own the ComfyUI process, or execute workflows. Trusted inventory composition, process isolation and exclusive output ownership remain open. No new image/video capability is enabled; local validation is pending. See ADR-146 and COMFYUI-01.

Source commits: `b1feb6462b065416fb38c2e1a138194cea786396`, `01f617e0d689697452f93fcd121b76818a063a29`.

ComfyUI managed artifact verification also rejects hard-linked files (`st_nlink != 1`) and rechecks link count after hashing, so managed namespace entries cannot silently alias another writable path. Source commit: `1f201cc29c118b91109a3578c733839e8c9c3215`; local validation pending.


## 2026-12-12 — ComfyUI admitted input-socket schema hardening (ADR-146)

The ComfyUI read-only `/object_info` projection now retains a bounded canonical schema for every required and optional input socket, including declared socket type, full ordered COMBO choices and configuration metadata. Numeric metadata is validated for finite values, valid min/max/step relationships and a valid default. The typed workflow compiler requires exact equality between the discovered schema and the application-owned admission record, enforces numeric bounds/step alignment and COMBO membership, and binds per-node schema fingerprints into the canonical workflow fingerprint.

This closes the previously documented gap where only socket names/types were pinned. It remains a discovery/compiler source increment: no trusted production admission catalog, process-owned authenticated submission lifecycle, extension isolation, output pipeline or ComfyUI image/video Driver is enabled. ComfyUI video remains unavailable. Developer-local validation of this increment is pending; the parent source revision was locally validated with 46 focused tests, Ruff, compileall and diff-check. See ADR-146, COMFYUI-01 and UVG-01.


### Managed COMBO model-path handling

ComfyUI model-loader sockets may be list-valued COMBO inputs rather than STRING inputs. The compiler permits an explicitly admitted STRING/COMBO socket to be path-bearing, but still requires an opaque managed artifact reference and a resolver-issued namespace-relative filename. For COMBO sockets, the filename must be an exact member of the admitted live option set; an installed file not visible in the exact node schema remains unavailable. This does not relax node admission or permit caller-supplied paths.

## 2026-12-14 — Native ComfyUI output joins the active Chat transcript (SOURCE COMMITTED; VALIDATION PENDING)

The Desktop ComfyUI workflow flow now reuses the active Conversation identity end-to-end: workflow execution, transient Chat asset ownership, transcript marker publication and subsequent authenticated timeline retrieval. Transcript writes use the existing `/api/v1/conversations/{conversation_id}/messages` contract and exact Request ID for retry idempotency; image/video payload bytes and local paths are never inserted into transcript content. After publication, AgentShell refreshes the transcript only if the original conversation is still active, preventing a late result from appearing in a different Chat. Video timeline rendering now supports multiple opaque video markers in one assistant turn. Explicit export/save semantics and transient asset retention are unchanged. Focused developer-local Flutter validation remains pending.

Final implementation follow-ups: `1dcda16f908bd52bf0859487ad0fd6e30462cc83`, `4e634f19b9207c9f181909b0211bc6eef9dca34c`, `0f5f2afb40f49a9432302613ae7852859236ab42`, `9c3905dece8743ae5d66f9701bc8e9780c58dc90`, `c71effc88240116c7b428aee8c362f89dc104070`. The source diff is committed on `main`; focused Flutter validation is still pending.


## 2026-12-16 — Managed ComfyUI Product request lifecycle boundary

The catalogued Managed ComfyUI video API shares the application Product service's bounded progress admission and request-task lifecycle primitives with managed Wan/CogVideoX requests. Reservation rejects duplicate IDs, prunes/evicts only recognized terminal records and fails closed at capacity; disconnect polling/cancellation/reaping is delegated to `await_request_task` with the existing HTTP 499 response. Output provenance checks and Product result/profile construction are now delegated to the exact registered ComfyUI Driver through `VideoGenerationExecutionRegistry.finalize_product_result`. The API still publishes the request-owned transient Chat asset. The user-owned Native ComfyUI workflow remains on its separate lifecycle. No remote process termination is implied.


## 2026-12-16 — Batch G Managed ComfyUI Driver-owned output finalization

The catalogued Managed ComfyUI Driver now owns the bounded Product result projection and output provenance checks through the existing registry finalization contract. The registry revalidates the exact registered Driver identity and request/result provenance. The API consumes the finalized result and still owns request-scoped transient Chat asset publication and HTTP mapping. Source/test commits: `d4f2c34b2bf9b4ac7ca2fc4c75626639a2b104a0`, `c93cac30fd03b7379b285deebd0714078842148c`. Local validation is pending. Batch G remains PARTIAL; transient asset lifecycle ownership, external process cancellation qualification, Desktop Chat acceptance, real model inference and production Runtime/hardware qualification remain open.

## 2026-12-19 — ComfyUI acquisition progress delivery (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The direct official-source acquisition now runs as a durable `RuntimeInstallOperationManager` operation. The authenticated acquire endpoint returns HTTP 202 and an opaque operation ID; Desktop polls the existing operation status endpoint and can request cooperative cancellation. Backend progress events use the existing bounded stage/completed/total projection. The source ZIP phase reports byte counts and a percentage when the upstream response supplies a valid Content-Length. The dependency phase reports bounded pip-output activity but deliberately keeps an indeterminate progress bar because pip does not expose a reliable total transfer size through the current non-TTY subprocess path. No dependency percentage is fabricated.

After successful completion, Desktop requests a dedicated result endpoint. Backend re-resolves the bundle path from its managed storage root and verifies its file type, declared size and SHA-256 before returning the local path to the authenticated Desktop. The operation snapshot itself does not expose local paths. Cancellation is checked while streaming source bytes and while pip is running; the pip child is terminated with a bounded kill fallback.

Source commits: e9265b1dae4741dc29221c37c7cb7752403b724e, 61d3eb35e880edecc515c547bf92f681fb4802f7, b7d762cc3f7b6bc3c9ac22314df400b114cc8601, f7f7918fa38cdccefa3ca9626d9adbec4a5a0b26, 83ec68a94c982081d0174b7b882dce41785bdb53, 51b2463c4179c0c2314ec14eaefb24e1abc03f07. Current implementation revision: 51b2463c4179c0c2314ec14eaefb24e1abc03f07.

No developer-local tests, Ruff, Dart format, Flutter tests/analyzer, compileall or live acquisition have been run for this increment. Validation is pending. This progress UI does not establish complete dependency closure, publisher authentication, successful offline installation, ComfyUI startup/API readiness or MPS qualification. CUI-104 remains BLOCKED and CUI-1 remains PARTIAL.

