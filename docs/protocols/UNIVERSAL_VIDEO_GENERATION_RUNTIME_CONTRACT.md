# Universal Video Generation Runtime Contract

**Contract ID:** UVG-01

**ADR-147 scope clarification (2026-12-14):** The managed model-package/Runtime/Driver qualification flow below remains normative for MYAGENT-managed video Drivers. It is not the admission path for a user's own ComfyUI installation. The separate user-owned ComfyUI Product path accepts the user's native API-format image/video graph and relies on the selected ComfyUI environment for model, node and dependency compatibility; it must not be gated by this contract's MYAGENT-managed template or package catalogs. This distinction does not claim model-backed runtime qualification or universal compatibility. See ADR-147 and `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md`.
**Status:** Batches A–D retain their accepted focused local Backend evidence. Batch E / UVG-07 remains PARTIAL and its latest Provider/readiness/preflight/Chat bridge still requires developer-local validation. Batch F / ADR-144 has a source-implemented family-neutral ComfyUI video Driver and an opt-in Backend production-composition seam that binds the Driver to the exact process supervisor, Runtime identity and loopback endpoint. The composition increment is awaiting developer-local validation. The native XPC Host remains fail-closed, production model/template/node-package catalogs are not populated, and no ComfyUI model-backed inference or production Driver registration is claimed. Trusted Local is the MVP posture; it is not an assertion of sandbox isolation. Overall UVG-01 through UVG-13 acceptance remains open.
**Architecture decision:** ADR-144 — Universal Video Model-Family Driver Architecture
**Parent capability:** ADR-124 — Model-Agnostic Video Generation Runtime and Chat Integration
**Normative implementation foundation:** `docs/protocols/VIDEO_GENERATION_EXECUTION_CONTRACT.md`
**Related contracts:** `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`, `docs/protocols/VIDEO_OUTPUT_INSPECTION_CONTRACT.md`, `docs/protocols/VIDEO_CROSS_MODEL_ACCEPTANCE_CONTRACT.md`, `docs/protocols/RUNTIME_REGISTRY_CONTRACT.md`, `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`

## 1. Purpose

MYAGENT video generation MUST be independent of any single model family, model identifier, weight format, inference engine or host accelerator. A downloaded model MUST NOT be rejected merely because its family name is absent from a core allowlist. Instead, MYAGENT resolves the exact model package and task requirements, then selects an explicitly registered, trusted, source-specific Driver/Adapter whose declared capabilities match the model, artifacts, Runtime and host.

The platform is extensible: a new model family or inference engine is added by implementing and qualifying a Driver/Adapter against this contract, not by adding family-specific branches to the common API, Provider store, Chat UI or core dispatcher.

This contract does not claim that every arbitrary model can execute without a compatible Driver, Runtime, dependencies and host. When one is missing, MYAGENT MUST report the precise blocked stage and stable reason code; it MUST NOT report the model as ready or fail with a misleading family-specific allowlist message.

## 2. Normative principles

1. **No family allowlist in the core path.** Core routing MUST NOT use model-name regexes or a compiled list of supported families as the support decision.
2. **Explicit trusted registration.** Only application-owned Drivers registered by trusted composition may execute. Model metadata, downloaded files and third-party descriptors MUST NOT register executable code or Drivers.
3. **Exact identity.** Dispatch MUST bind to the exact model ID, immutable revision, architecture, task, format, model fingerprint, artifact-role/digest manifest, Runtime ID/version/fingerprint and host target.
4. **Capabilities, not names.** Support is determined by typed task/mode/parameter/artifact/runtime/host capabilities and Driver qualification, not display names or repository naming conventions.
5. **Reuse lifecycle authorities.** Runtime discovery, trust, consent, installation, activation, rollback and recovery MUST reuse existing UMRMP/Runtime lifecycle services. This contract MUST NOT create a parallel installer, Runtime registry, trust root or consent flow.
6. **No inferred readiness.** Downloaded, discovered, structurally valid, compatible, installable, installed, active, probed, model-ready and generation-verified are distinct states.
7. **Fail closed and explain.** Missing metadata, unknown dependencies, unsupported modes, host mismatch, absent Driver, failed probes or artifact drift MUST block dispatch with a stable reason and actionable evidence. No silent fallback, retry to another Driver, cloud routing or implicit conversion is allowed.
8. **No privileged side effects.** Drivers receive only resolved, bounded artifact references and request data. They do not gain Workspace mutation authority, unrestricted filesystem access, arbitrary shell execution, network access or permission to install/activate Runtimes.
9. **One dispatch, owned lifecycle.** A request is dispatched once to the exact resolved Driver. Deadline, cancellation, process cleanup, resource admission and result provenance remain enforced by the owning scheduler/registry.
10. **Model-specific truth.** T2V, I2V, V2V and other modes, audio, conditioning, resolutions, frame counts, codecs and post-processing are independent capabilities. Support for one does not imply support for another.

## 3. Component boundaries

### 3.1 Model Package Resolver
### 3.1.1 Canonical package manifest foundation (Batch A)

The v1 package schema is `docs/protocols/schemas/video-model-package-manifest.v1.schema.json`. Its Backend implementation is `backend/agent/inference/video_model_package.py`, which defines `VideoModelPackageManifest`, `VideoArtifactManifestEntry`, `VideoCapabilityDescriptor`, strict parsing and deterministic manifest fingerprinting. Artifact entries use package-relative paths, explicit required/optional status, byte size and SHA-256. Resolution rejects traversal and symlinks, verifies regular-file containment, size and digest, and omits only missing optional artifacts. Batch C / UVG-04 adds the application-owned readiness resolver and dispatch-time TOCTOU revalidation for package-root-bound artifacts.


Consumes trusted inventory identity and the completed local package manifest. Produces immutable canonical model identity and a complete artifact manifest. It resolves primary weights and required sidecars (for example VAE, text encoder, tokenizer, conditioner, decoder or motion modules) using package manifests, exact repository/revision metadata and approved deterministic rules. It MUST NOT guess missing files from filename similarity.

### 3.1.2 Exact package resolution and component readiness (Batch C / UVG-04)

`backend/agent/inference/video_model_resolution.py` implements `VideoModelPackageResolver`. The caller supplies the canonical `VideoModelIdentity` from trusted Backend inventory, the completed v1 manifest and the already-approved local package root. The resolver requires exact equality across model ID, immutable revision, architecture, task, artifact format and model fingerprint; it does not derive identity from display names or filenames.

The resolver returns immutable `VideoModelResolution` and per-role `VideoModelComponentReadiness` records. A ready result requires known capabilities, a supported selected mode, at least one verified artifact, and every manifest-required or mode-required role verified. A missing optional role is reported as `missing_optional` and does not block unless the caller marks that role required for the selected mode. Unknown/unsupported capabilities, identity mismatch, missing components and invalid artifact metadata produce blocked results with stable reason codes. Public-facing reason mapping reuses `MODEL_IDENTITY_UNRESOLVED`, `MODEL_REVISION_UNVERIFIED`, `MODEL_ARTIFACT_MANIFEST_INVALID`, `MODEL_COMPONENT_MISSING`, `MODEL_COMPONENT_DIGEST_MISMATCH` and `VIDEO_MODE_UNSUPPORTED` where applicable. No dependency is downloaded or guessed.

Every resolved `VideoModelArtifact` retains its canonical approved package root. Immediately before Driver resolution/dispatch, the existing execution registry re-resolves and re-hashes package-bound artifacts, rechecking path containment, symlink/regular-file status, size and SHA-256. Drift fails before Driver invocation. Legacy absolute-path artifacts without a package-root binding remain under their existing caller contract until their production route is migrated; they are not represented as Batch C readiness evidence.

This resolver owns package/model readiness only. It does not claim Driver qualification, Runtime compatibility/activation/probing, host or accelerator qualification, Provider/API/Chat integration, or model-backed inference.

### 3.2 Video Capability Resolver

Resolves a typed capability record for the exact model package:
- architecture and task;
- supported generation modes;
- input requirements and conditioning types;
- accepted artifact roles and formats;
- parameter schema and bounds;
- native dimensions, aspect ratios, frame-count and FPS constraints;
- output media/container/codec capabilities;
- optional audio, upscale, interpolation and post-processing features;
- required Runtime capabilities and host target constraints.

Unknown or incomplete mandatory capability data results in a blocked state.

### 3.3 Driver Registry and Driver

A Driver is application-owned and registered under a stable Runtime/Driver identity. It declares supported Runtime identity/version, host targets, model architectures, tasks/modes, artifact roles/formats and parameter schema. Its `supports` check MUST be deterministic, side-effect-free and fail closed. Its execution method consumes only a validated canonical request and returns a typed result with exact provenance.

The existing `VideoGenerationDriver` and `VideoGenerationExecutionRegistry` in `backend/agent/inference/video_generation_execution_contract.py` are the initial execution boundary. This contract extends and wires that boundary; it does not create a competing registry.

### 3.4 Runtime and Host Resolver

Uses the existing Runtime Registry, signed catalog, compatibility resolver, host inventory and activation/readiness probes. It resolves an exact active Runtime and host target. It MUST NOT infer GPU/Metal/CUDA/ANE execution from device presence, model labels or a planned stage assignment.

#### 3.4.1 Exact Runtime/host/compute readiness (Batch C / UVG-05)

`backend/agent/inference/video_runtime_resolution.py` implements `VideoRuntimeCompatibilityResolver`. Application composition supplies the same `ManagedRuntimeRegistry`, `InstalledRuntimeClosureResolver` backed by the fresh signed-catalog provider, `RuntimeProbeCallbacks` whose policies are signed and bound to the exact installed record, and the sole application-owned `VideoGenerationExecutionRegistry`. The resolver obtains the immutable registration-time Driver descriptor by ID from that registry; it never accepts a caller-supplied descriptor. The resolver accepts only an exact active signed-manifest Runtime closure and checks Runtime ID, version and exact `candidate_fingerprint` (signed package-closure fingerprint), package digest, manifest sequence/digest, and the complete OS/CPU/backend/ABI target. It probes every closure entry through the existing bounded non-shell probe boundary and checks both signed package-required capabilities and the registration-time descriptor from the sole application-owned `VideoGenerationExecutionRegistry`, including Driver `required_runtime_capabilities` and `required_compute_capabilities`. Non-CPU targets require at least one explicit Driver compute requirement and exact matching Runtime probe evidence; otherwise the resolver returns `VIDEO_COMPUTE_BACKEND_UNQUALIFIED`. An unregistered Driver is blocked before Runtime probing.

The Driver descriptor declares its Runtime capability requirements; its architecture/task/mode/artifact/host declarations remain a separate compatibility dimension. The readiness projection reports the measured host target, exact Runtime build identity, probed Runtime capabilities and Driver requirements independently. `actual_device_selection` is always `unverified` at this stage: a host target or Runtime capability probe does not prove which device executed a model. Missing, inactive, wrong-target, untrusted, catalog-unavailable, unprobed or capability-incomplete Runtimes return blocked states with stable reason codes. Accelerator backends remain blocked unless the exact active build probe reports every Driver-required capability.

This resolver is composed only when the existing release-owned UMRMP activation composition is configured; it does not fetch manifests, provision replay state, install or activate a Runtime. It does not create a second registry, installer, trust root or consent flow. Readiness is a snapshot, not an execution lease; a production dispatch path must re-resolve under its lifecycle ownership before execution. The current UMRMP audit has no accepted video Runtime identity, so this source implementation does not qualify or enable a production video Runtime.

#### 3.4.2 Wan / stable-diffusion.cpp Driver migration (Batch D / UVG-06)

`backend/agent/inference/wan_video_driver.py` implements the application-owned `WanStableDiffusionCppVideoDriver`. Its descriptor is restricted to the exact Wan 2.2 TI2V GGUF model identity, the existing stable-diffusion.cpp Runtime ID, the macOS arm64 CPU host target and prompt-only `text_to_video` mode. It does not declare Metal, ANE, CUDA or image-to-video support. Family identification, model revision checks and the exact GGUF artifact constraints live in the Wan Driver validator, not the generic Provider store.

The resolver binds the primary GGUF artifact to the trusted inventory entry and the exact `.myagent-package.json` / `.myagent-package-complete.json` repository, revision, file size and digest records. The VAE must be either in that exact model package or have an independently verified component-provenance record from the same Wan repository revision. The UMT5 text encoder must have one exact source-provenance record from the pinned UMT5 repository revision. The existing downloader's digest-verified completion callback writes the provenance index atomically under a serialized update; dependency planning checks the exact repository/revision/source path/filename/size/SHA-256 rather than filename presence. The canonical `VideoModelPackageResolver` then emits package-root-bound artifacts, and the execution registry revalidates their paths and digests immediately before Driver selection.

The generic `VideoExecutionRequest` carries a typed immutable `VideoRuntimeIdentity` (Runtime ID/version, target, signed candidate/package/manifest fingerprints and sequence), not an executable path. The registered Driver receives an application-owned resolver callback; immediately before launch it re-reads the Managed Runtime registry, compares every identity field to the readiness result, validates the entrypoint containment/symlink/executable state, and resolves the exact executable. The `VideoExecutionResult` must return the same Runtime identity, and the registry rejects result-identity drift. The existing stable-diffusion.cpp adapter, serial resource/thermal scheduler, progress callback, cancellation cleanup, FFmpeg conversion, output inspection and transient asset lifecycle remain the execution implementation.

`backend/main.py` registers the Wan Driver in the existing single `VideoGenerationExecutionComposition` before lifecycle sealing. The generation API resolves package and Runtime readiness and dispatches through that registry; it does not call the Wan adapter directly. The Provider store is family-neutral; the legacy Wan registration endpoint delegates its model-ID check to the Wan Driver validator while UVG-09 completes general Provider/API/Chat selection.

**Current qualification boundary:** source implementation is committed, but developer-local validation is pending. The UMRMP inventory still contains no accepted video Runtime identity, so the route remains fail-closed. The generic capability response does not claim CPU route qualification; actual device selection remains `unverified`. This is not evidence of production Driver qualification, accelerator support, or real model inference.

#### 3.4.3 CogVideoX / Diffusers Driver (Batch E / UVG-07 — PARTIAL)

`backend/agent/inference/cogvideox_video_driver.py` defines the application-owned `CogVideoXDiffusersVideoDriver` and registers through the existing `VideoGenerationExecutionComposition`. Its immutable declaration is limited to the `cogvideox_t2v` architecture, `video_generation` task, prompt-only `text_to_video` mode, Safetensors package format, one manifest-bound `primary_model` artifact, and Linux x86_64 / generic ABI / CUDA host. It requires the exact `diffusers` Runtime identity, the `video_generation` Runtime capability and explicit CUDA compute qualification. The Runtime entrypoint resolver re-reads the existing Managed Runtime registry and compares version, target, signed candidate/package fingerprints and manifest identity before returning an executable.

The Driver delegates only to the existing offline `DiffusersVideoGenerationAdapter`, which uses the fixed `CogVideoXPipeline`, local-only Safetensors loading and common MP4 inspection. The registry continues to own one-shot dispatch, request deadline, cancellation propagation and result provenance. No CPU/MPS fallback, I2V/V2V, arbitrary pipeline class, remote Hub resolution or runtime provisioning is enabled.

**Acceptance boundary:** the Backend now exposes a distinct prompt-only CogVideoX generation endpoint, strict package-verified Provider registration, and a read-only readiness endpoint that resolves the exact package plus signed Runtime closure/probes. The readiness response carries a generic Driver preflight descriptor and exact model-manifest / Runtime-candidate fingerprints. Desktop Chat has a source-implemented bridge: it presents the descriptor through the shared preflight widget, submits the fingerprint snapshot to the CogVideoX endpoint, and the Backend rejects package or Runtime drift with `VIDEO_CAPABILITY_CHANGED`. Provider-store schema v2 persists Driver identity while reading legacy v1 records. This bridge is source-committed but local Backend/Flutter validation is pending. It does not activate or provision a Runtime. Exact production model evidence, active signed Diffusers CUDA Runtime qualification, real CUDA inference and decoded-frame/visual/provenance acceptance remain open; no CogVideoX production support is advertised.

### 3.5 Component/Dependency Readiness

Verifies all required artifacts by role, canonical path boundary, size and digest, plus required Runtime and package dependencies. Optional components are represented explicitly. A model is not ready until every required dependency is present and verified.

### 3.6 Unified API, Provider and Chat

The API exposes the same typed model selection, capability, readiness, request, progress, cancellation and result semantics regardless of family. Provider records store opaque model identities without family regexes; any legacy family-specific registration surface must delegate to the corresponding application-owned Driver validator, never a common Provider allowlist. Chat renders only capability-supported controls and submits the exact selected model/runtime binding. Existing conversation ownership and transient asset lifecycle remain authoritative.

**CogVideoX bridge implementation (local validation pending):** Provider-store v2 persists the selected application-owned Driver ID and migrates v1 records without discarding opaque model identities. The Provider list projects the Driver candidate; the read-only readiness endpoint re-resolves the package and signed Runtime rather than trusting list metadata. Its Driver preflight descriptor is consumed by a generic Flutter panel. The exact model manifest fingerprint and signed Runtime candidate fingerprint are carried through confirmation and compared again immediately before execution. A mismatch blocks dispatch and requires the user to submit the prompt again for renewed readiness/confirmation. The Wan request/profile path remains unchanged. This is a restricted CogVideoX bridge, not completion of cross-Driver API/UI unification.

## 4. Required state model

The following states MUST remain distinct and machine-readable:

`DISCOVERED → DOWNLOADED → PACKAGE_VERIFIED → MODEL_RESOLVED → DRIVER_AVAILABLE → RUNTIME_COMPATIBLE → RUNTIME_INSTALLED → RUNTIME_ACTIVE → RUNTIME_PROBED → MODEL_READY → GENERATION_VERIFIED`

Not every transition is linear or applicable to every installation strategy. A state may be reported only when its owner has supplied evidence. In particular, downloading a model MUST NOT auto-mark it ready, and registering a Provider MUST NOT imply execution support.

The readiness response MUST include:
- canonical model identity and revision;
- exact package/artifact manifest fingerprint;
- required and missing component roles;
- Driver identity and qualification status;
- Runtime identity/version/fingerprint and lifecycle state;
- host target and required capability comparison;
- supported and rejected modes with reason codes;
- next actionable remediation step.

## 5. Canonical dispatch contract

Before dispatch, the Backend MUST resolve and validate, in order:

1. authenticated request and conversation ownership;
2. canonical model identity and immutable revision;
3. exact artifact manifest and all required component digests;
4. requested task/mode and strict parameter schema;
5. one explicitly registered Driver whose declared capabilities match;
6. exact Runtime record, version/fingerprint, active state and successful source-specific probe;
7. host target and qualified compute capabilities;
8. resource admission and request deadline;
9. output limits and request-owned temporary workspace.

The dispatcher MUST call exactly one Driver. It MUST NOT retry another Driver, silently change model, change task/mode, download dependencies, install a Runtime or use a remote service. Cancellation MUST reach the owned process/task and cleanup MUST finish before resources or request workspace are released.

The result MUST prove exact request, model, artifact-manifest and Runtime provenance and MUST pass the common output inspector before a Chat asset is registered. Failed, partial, malformed or mismatched output MUST NOT create a successful Chat asset.

## 6. Driver implementation requirements

Every family/engine Driver MUST provide:
- stable Driver ID and Runtime identity;
- supported architecture/task/mode matrix;
- exact accepted model/artifact formats and required component roles;
- strict parameter validation and model-specific constraints;
- exact Runtime version/build/dependency requirements;
- supported host targets and qualified compute backends;
- source-specific install/startup health and capability probes, where the Driver depends on a managed Runtime;
- bounded process invocation (fixed executable, argument vector, no shell), environment, stdout/stderr, time, memory/output and temporary storage;
- cancellation and process-group/task cleanup;
- typed progress only from trustworthy runtime counters/events; no fabricated percentages;
- output container/codec and metadata validation;
- stable failure mapping and structured diagnostics;
- focused unit tests, contract fixture tests and real model-backed acceptance evidence.

Drivers MUST NOT claim a mode, accelerator, output format or platform merely because the upstream library generally supports it. Claims are tied to the exact admitted build and tested model/host tuple.

## 7. Initial migration and candidate families

The first implementation wave MUST reconcile the currently documented paths rather than assume they are production-ready:

- **Wan / stable-diffusion.cpp:** preserve the existing supported Wan path while migrating its model-specific provider detection, component resolution and dispatch behind the common contract.
- **CogVideoX / Diffusers:** retain its exact currently documented host and package constraints; complete production dispatch, output inspection and Chat asset integration before advertising it as ready.
- **ComfyUI video:** the existing ComfyUI T2I adapter is not video support. Batch F / UVG-08 has selected the documented blocked-decision alternative: ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. A restricted MYAGENT-owned video Driver may be added only after exact video workflow, API, node allowlist, security, Runtime, artifact and output contracts are implemented and qualified. See `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md`.
- **Additional families/engines:** add as separate Driver qualification tasks (for example LTX-Video, HunyuanVideo, Mochi or future families) only after exact upstream interfaces, artifacts, dependency closure, host targets and licensing/provenance are audited. The names are candidate examples, not current support claims.

No candidate becomes supported solely by being listed here.

## 8. Stable failure semantics

The public API MUST expose stable machine-readable reason codes, including at minimum. For ComfyUI video before a separately qualified Driver is registered, readiness MUST remain unavailable with `VIDEO_DRIVER_NOT_REGISTERED`; catalog declarations or the existing T2I adapter MUST NOT be projected as video readiness:
- `MODEL_IDENTITY_UNRESOLVED`
- `MODEL_REVISION_UNVERIFIED`
- `MODEL_ARTIFACT_MANIFEST_INVALID`
- `MODEL_COMPONENT_MISSING`
- `MODEL_COMPONENT_DIGEST_MISMATCH`
- `VIDEO_DRIVER_NOT_REGISTERED`
- `VIDEO_TASK_UNSUPPORTED`
- `VIDEO_MODE_UNSUPPORTED`
- `VIDEO_PARAMETER_UNSUPPORTED`
- `VIDEO_RUNTIME_NOT_FOUND`
- `VIDEO_RUNTIME_INACTIVE`
- `VIDEO_RUNTIME_PROBE_FAILED`
- `VIDEO_HOST_INCOMPATIBLE`
- `VIDEO_COMPUTE_BACKEND_UNQUALIFIED`
- `VIDEO_RESOURCE_ADMISSION_FAILED`
- `VIDEO_OUTPUT_INVALID`
- `VIDEO_RESULT_PROVENANCE_MISMATCH`
- `VIDEO_GENERATION_DEADLINE_EXCEEDED`
- `VIDEO_GENERATION_CANCELLED`

Existing stable codes MUST be reused where semantically equivalent; this list does not authorize breaking existing API error contracts. Mapping and deprecation policy must be documented before changing a public code.

## 9. Security and reliability

- Treat downloaded model metadata, workflow files, config files and Driver inputs as untrusted.
- Reject symlink escapes, path traversal, absolute paths outside approved model/runtime roots and artifact TOCTOU drift.
- Never execute model-provided scripts, arbitrary ComfyUI nodes, custom Python, shell snippets or workflow-defined commands.
- ComfyUI workflows, if admitted, MUST use a MYAGENT-owned node/operation allowlist and a restricted local API boundary.
- Enforce bounded request/response sizes, parameter serialization, process output, temporary disk, concurrency and queue length.
- Consider race conditions, duplicate request IDs, timeout/cancellation races, orphan tasks/processes and cleanup failures.
- Do not log prompts, credentials, model contents or unbounded raw process output. Diagnostics are bounded and redact secrets.
- No network access during inference unless a separately reviewed capability explicitly requires it; default is local/offline execution.

## 2026-12-16 — Batch G Product progress capacity invariant

For managed Wan/CogVideoX Product requests, the shared in-memory progress registry is bounded to 64 records. Reservation MUST check an existing active request ID before modifying the registry. Only terminal records (completed, failed, cancelled) may be removed for retention cleanup or capacity eviction; an active or unknown/non-terminal record MUST NOT be evicted to admit a new request. If capacity is full and no terminal record is available, admission MUST fail closed with stable VIDEO_PROGRESS_CAPACITY_REACHED (HTTP 429). This preserves duplicate-request exclusion, progress visibility and request ownership under concurrency. Native ComfyUI remains on its separate Product lifecycle.
## 10. Compatibility and migration

The existing Wan API, scheduler, progress endpoint, output conversion/inspection and Chat asset lifecycle remain in place during migration. Migrations are incremental and must preserve existing request ownership, cancellation, resource and output guarantees. No legacy route is removed until its replacement passes direct, regression, API, Desktop and real model-backed acceptance.

The current `VIDEO_GENERATION_EXECUTION_CONTRACT.md` remains the normative typed one-shot dispatch primitive. This document defines the system-level family-neutral resolution, readiness, Driver qualification and integration requirements around it. Where lower-level contracts are more restrictive, the stricter requirement applies until an explicit reviewed amendment is accepted.

## 11. Definition of Done

The universal capability is accepted only when:
- no family-specific regex/allowlist remains in the common model registration, provider selection, API or Chat routing path;
- a downloaded model is resolved through exact metadata/artifact manifests and receives a precise readiness state;
- every advertised family/mode maps to an explicitly registered and qualified Driver;
- Wan and CogVideoX production paths use the common dispatch contract without losing existing safety/lifecycle guarantees;
- ComfyUI video is either implemented under its restricted Driver contract or explicitly remains unavailable with an accurate reason;
- unsupported families/models return actionable structured readiness errors rather than a generic Wan-only message;
- each supported family has real model-backed inference and output/visual acceptance on each advertised host target;
- local Backend and Desktop validation, API integration, cancellation/resource tests and documentation synchronization are complete;
- no unsupported family, mode, platform, codec or accelerator is advertised as ready.

## 12. Implementation task plan

The exact ordered task breakdown and acceptance criteria are maintained in `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`. That roadmap is part of this contract's implementation authority.

## ADR-144 — ComfyUI universal video Driver binding

The application MUST register one ComfyUI video-family Driver through the existing `VideoGenerationExecutionRegistry`; it MUST NOT introduce a parallel ComfyUI-specific Driver registry. The Driver descriptor may use the explicit wildcard token `*` for model architecture, artifact format, workflow mode, artifact roles and parameter names. Wildcards are singleton declarations, not mixed allowlists. Task and native host target remain exact.

A wildcard Driver descriptor means that the adapter can receive a family identity; it does not imply that a model is executable. The trusted managed-model inventory supplies the exact architecture/format identity, and `ComfyUIWorkflowExecutionService.execute_compatible()` MUST resolve exactly one versioned application-owned template for task + architecture + artifact format + mode. Missing or ambiguous templates fail closed. The template graph MUST bind the exact primary model reference.

Before workflow execution, the Driver MUST invoke the application-composed process-readiness authority and resolve artifact records through the trusted MYAGENT inventory. It MUST NOT accept provider-supplied workflow JSON, filesystem paths, package identities or executable node code. The existing package closure, live node inventory, artifact resolver, compiler, execution transport and output inspector remain the execution authorities.

The current video result contract carries one media payload; therefore this Driver MUST reject zero or multiple video outputs until a versioned multi-output result contract is introduced. It MUST preserve exact model/runtime/host/Driver/artifact provenance and inspected media metadata.

**Status:** reusable Backend Driver source added; local validation pending. Production registration, a capable ComfyUI Host, production workflow/package catalogs and model-backed qualification remain separate gates.


### ADR-144 ComfyUI Driver Runtime binding

The ComfyUI Driver requires a non-null exact `VideoRuntimeIdentity` matching its registered Runtime ID and the request host target. Its process-readiness callback receives the complete immutable request so the application-owned ComfyUI process supervisor can resolve and verify the exact Runtime launch identity before workflow dispatch. Missing Runtime identity is rejected before Driver execution; wildcard family matching does not wildcard Runtime identity or host target.


## 2026-12-13 — ComfyUI T2V API and Chat integration contract

The existing universal Driver registry remains the only execution dispatch. The Backend API obtains candidate models from the canonical model inventory projection over managed artifacts, not caller paths or caller-provided metadata. Provider registration requires an exact registered ComfyUI Driver plus application-owned model/Runtime request and readiness resolvers.

Readiness is a preflight contract, not a family-name heuristic. A ready response binds the exact Runtime ID, model architecture, model fingerprint, Runtime candidate fingerprint and typed parameter schema. Desktop must echo the two fingerprints in the generation request; Backend resolves the request again and rejects any mismatch before dispatch. The current Chat bridge is deliberately T2V-only (text_to_video) and accepts bounded scalar parameters, never a raw ComfyUI graph.

The VideoExecutionResult is accepted only when Driver, model, Runtime, host and artifact provenance exactly match the request. The current Chat asset contract limits output to supported MP4/AVI media, 1280px maximum dimensions, at most 121 frames and integer 1–24 FPS. Other modes, input-media references, codecs outside the Chat asset manager, and multi-output workflows remain unavailable until separately versioned and qualified.

This source contract does not create production Runtime/catalog configuration. The app composition hook remains opt-in; without the release-owned request/readiness resolvers, versioned workflow templates, admitted node-package closure and a functioning Host, Provider registration/readiness remains unavailable. Trusted Local is not an OS isolation boundary. Local Backend/Desktop validation remains pending.
# Universal Video Generation Runtime Contract

**Contract ID:** UVG-01

**ADR-147 scope clarification (2026-12-14):** The managed model-package/Runtime/Driver qualification flow below remains normative for MYAGENT-managed video Drivers. It is not the admission path for a user's own ComfyUI installation. The separate user-owned ComfyUI Product path accepts the user's native API-format image/video graph and relies on the selected ComfyUI environment for model, node and dependency compatibility; it must not be gated by this contract's MYAGENT-managed template or package catalogs. This distinction does not claim model-backed runtime qualification or universal compatibility. See ADR-147 and `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md`.
**Status:** Batches A–D retain their accepted focused local Backend evidence. Batch E / UVG-07 remains PARTIAL and its latest Provider/readiness/preflight/Chat bridge still requires developer-local validation. Batch F / ADR-144 has a source-implemented family-neutral ComfyUI video Driver and an opt-in Backend production-composition seam that binds the Driver to the exact process supervisor, Runtime identity and loopback endpoint. The composition increment is awaiting developer-local validation. The native XPC Host remains fail-closed, production model/template/node-package catalogs are not populated, and no ComfyUI model-backed inference or production Driver registration is claimed. Trusted Local is the MVP posture; it is not an assertion of sandbox isolation. Overall UVG-01 through UVG-13 acceptance remains open.
**Architecture decision:** ADR-144 — Universal Video Model-Family Driver Architecture
**Parent capability:** ADR-124 — Model-Agnostic Video Generation Runtime and Chat Integration
**Normative implementation foundation:** `docs/protocols/VIDEO_GENERATION_EXECUTION_CONTRACT.md`
**Related contracts:** `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`, `docs/protocols/VIDEO_OUTPUT_INSPECTION_CONTRACT.md`, `docs/protocols/VIDEO_CROSS_MODEL_ACCEPTANCE_CONTRACT.md`, `docs/protocols/RUNTIME_REGISTRY_CONTRACT.md`, `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`

## 1. Purpose

MYAGENT video generation MUST be independent of any single model family, model identifier, weight format, inference engine or host accelerator. A downloaded model MUST NOT be rejected merely because its family name is absent from a core allowlist. Instead, MYAGENT resolves the exact model package and task requirements, then selects an explicitly registered, trusted, source-specific Driver/Adapter whose declared capabilities match the model, artifacts, Runtime and host.

The platform is extensible: a new model family or inference engine is added by implementing and qualifying a Driver/Adapter against this contract, not by adding family-specific branches to the common API, Provider store, Chat UI or core dispatcher.

This contract does not claim that every arbitrary model can execute without a compatible Driver, Runtime, dependencies and host. When one is missing, MYAGENT MUST report the precise blocked stage and stable reason code; it MUST NOT report the model as ready or fail with a misleading family-specific allowlist message.

## 2. Normative principles

1. **No family allowlist in the core path.** Core routing MUST NOT use model-name regexes or a compiled list of supported families as the support decision.
2. **Explicit trusted registration.** Only application-owned Drivers registered by trusted composition may execute. Model metadata, downloaded files and third-party descriptors MUST NOT register executable code or Drivers.
3. **Exact identity.** Dispatch MUST bind to the exact model ID, immutable revision, architecture, task, format, model fingerprint, artifact-role/digest manifest, Runtime ID/version/fingerprint and host target.
4. **Capabilities, not names.** Support is determined by typed task/mode/parameter/artifact/runtime/host capabilities and Driver qualification, not display names or repository naming conventions.
5. **Reuse lifecycle authorities.** Runtime discovery, trust, consent, installation, activation, rollback and recovery MUST reuse existing UMRMP/Runtime lifecycle services. This contract MUST NOT create a parallel installer, Runtime registry, trust root or consent flow.
6. **No inferred readiness.** Downloaded, discovered, structurally valid, compatible, installable, installed, active, probed, model-ready and generation-verified are distinct states.
7. **Fail closed and explain.** Missing metadata, unknown dependencies, unsupported modes, host mismatch, absent Driver, failed probes or artifact drift MUST block dispatch with a stable reason and actionable evidence. No silent fallback, retry to another Driver, cloud routing or implicit conversion is allowed.
8. **No privileged side effects.** Drivers receive only resolved, bounded artifact references and request data. They do not gain Workspace mutation authority, unrestricted filesystem access, arbitrary shell execution, network access or permission to install/activate Runtimes.
9. **One dispatch, owned lifecycle.** A request is dispatched once to the exact resolved Driver. Deadline, cancellation, process cleanup, resource admission and result provenance remain enforced by the owning scheduler/registry.
10. **Model-specific truth.** T2V, I2V, V2V and other modes, audio, conditioning, resolutions, frame counts, codecs and post-processing are independent capabilities. Support for one does not imply support for another.

## 3. Component boundaries

### 3.1 Model Package Resolver
### 3.1.1 Canonical package manifest foundation (Batch A)

The v1 package schema is `docs/protocols/schemas/video-model-package-manifest.v1.schema.json`. Its Backend implementation is `backend/agent/inference/video_model_package.py`, which defines `VideoModelPackageManifest`, `VideoArtifactManifestEntry`, `VideoCapabilityDescriptor`, strict parsing and deterministic manifest fingerprinting. Artifact entries use package-relative paths, explicit required/optional status, byte size and SHA-256. Resolution rejects traversal and symlinks, verifies regular-file containment, size and digest, and omits only missing optional artifacts. Batch C / UVG-04 adds the application-owned readiness resolver and dispatch-time TOCTOU revalidation for package-root-bound artifacts.


Consumes trusted inventory identity and the completed local package manifest. Produces immutable canonical model identity and a complete artifact manifest. It resolves primary weights and required sidecars (for example VAE, text encoder, tokenizer, conditioner, decoder or motion modules) using package manifests, exact repository/revision metadata and approved deterministic rules. It MUST NOT guess missing files from filename similarity.

### 3.1.2 Exact package resolution and component readiness (Batch C / UVG-04)

`backend/agent/inference/video_model_resolution.py` implements `VideoModelPackageResolver`. The caller supplies the canonical `VideoModelIdentity` from trusted Backend inventory, the completed v1 manifest and the already-approved local package root. The resolver requires exact equality across model ID, immutable revision, architecture, task, artifact format and model fingerprint; it does not derive identity from display names or filenames.

The resolver returns immutable `VideoModelResolution` and per-role `VideoModelComponentReadiness` records. A ready result requires known capabilities, a supported selected mode, at least one verified artifact, and every manifest-required or mode-required role verified. A missing optional role is reported as `missing_optional` and does not block unless the caller marks that role required for the selected mode. Unknown/unsupported capabilities, identity mismatch, missing components and invalid artifact metadata produce blocked results with stable reason codes. Public-facing reason mapping reuses `MODEL_IDENTITY_UNRESOLVED`, `MODEL_REVISION_UNVERIFIED`, `MODEL_ARTIFACT_MANIFEST_INVALID`, `MODEL_COMPONENT_MISSING`, `MODEL_COMPONENT_DIGEST_MISMATCH` and `VIDEO_MODE_UNSUPPORTED` where applicable. No dependency is downloaded or guessed.

Every resolved `VideoModelArtifact` retains its canonical approved package root. Immediately before Driver resolution/dispatch, the existing execution registry re-resolves and re-hashes package-bound artifacts, rechecking path containment, symlink/regular-file status, size and SHA-256. Drift fails before Driver invocation. Legacy absolute-path artifacts without a package-root binding remain under their existing caller contract until their production route is migrated; they are not represented as Batch C readiness evidence.

This resolver owns package/model readiness only. It does not claim Driver qualification, Runtime compatibility/activation/probing, host or accelerator qualification, Provider/API/Chat integration, or model-backed inference.

### 3.2 Video Capability Resolver

Resolves a typed capability record for the exact model package:
- architecture and task;
- supported generation modes;
- input requirements and conditioning types;
- accepted artifact roles and formats;
- parameter schema and bounds;
- native dimensions, aspect ratios, frame-count and FPS constraints;
- output media/container/codec capabilities;
- optional audio, upscale, interpolation and post-processing features;
- required Runtime capabilities and host target constraints.

Unknown or incomplete mandatory capability data results in a blocked state.

### 3.3 Driver Registry and Driver

A Driver is application-owned and registered under a stable Runtime/Driver identity. It declares supported Runtime identity/version, host targets, model architectures, tasks/modes, artifact roles/formats and parameter schema. Its `supports` check MUST be deterministic, side-effect-free and fail closed. Its execution method consumes only a validated canonical request and returns a typed result with exact provenance.

The existing `VideoGenerationDriver` and `VideoGenerationExecutionRegistry` in `backend/agent/inference/video_generation_execution_contract.py` are the initial execution boundary. This contract extends and wires that boundary; it does not create a competing registry.

### 3.4 Runtime and Host Resolver

Uses the existing Runtime Registry, signed catalog, compatibility resolver, host inventory and activation/readiness probes. It resolves an exact active Runtime and host target. It MUST NOT infer GPU/Metal/CUDA/ANE execution from device presence, model labels or a planned stage assignment.

#### 3.4.1 Exact Runtime/host/compute readiness (Batch C / UVG-05)

`backend/agent/inference/video_runtime_resolution.py` implements `VideoRuntimeCompatibilityResolver`. Application composition supplies the same `ManagedRuntimeRegistry`, `InstalledRuntimeClosureResolver` backed by the fresh signed-catalog provider, `RuntimeProbeCallbacks` whose policies are signed and bound to the exact installed record, and the sole application-owned `VideoGenerationExecutionRegistry`. The resolver obtains the immutable registration-time Driver descriptor by ID from that registry; it never accepts a caller-supplied descriptor. The resolver accepts only an exact active signed-manifest Runtime closure and checks Runtime ID, version and exact `candidate_fingerprint` (signed package-closure fingerprint), package digest, manifest sequence/digest, and the complete OS/CPU/backend/ABI target. It probes every closure entry through the existing bounded non-shell probe boundary and checks both signed package-required capabilities and the registration-time descriptor from the sole application-owned `VideoGenerationExecutionRegistry`, including Driver `required_runtime_capabilities` and `required_compute_capabilities`. Non-CPU targets require at least one explicit Driver compute requirement and exact matching Runtime probe evidence; otherwise the resolver returns `VIDEO_COMPUTE_BACKEND_UNQUALIFIED`. An unregistered Driver is blocked before Runtime probing.

The Driver descriptor declares its Runtime capability requirements; its architecture/task/mode/artifact/host declarations remain a separate compatibility dimension. The readiness projection reports the measured host target, exact Runtime build identity, probed Runtime capabilities and Driver requirements independently. `actual_device_selection` is always `unverified` at this stage: a host target or Runtime capability probe does not prove which device executed a model. Missing, inactive, wrong-target, untrusted, catalog-unavailable, unprobed or capability-incomplete Runtimes return blocked states with stable reason codes. Accelerator backends remain blocked unless the exact active build probe reports every Driver-required capability.

This resolver is composed only when the existing release-owned UMRMP activation composition is configured; it does not fetch manifests, provision replay state, install or activate a Runtime. It does not create a second registry, installer, trust root or consent flow. Readiness is a snapshot, not an execution lease; a production dispatch path must re-resolve under its lifecycle ownership before execution. The current UMRMP audit has no accepted video Runtime identity, so this source implementation does not qualify or enable a production video Runtime.

#### 3.4.2 Wan / stable-diffusion.cpp Driver migration (Batch D / UVG-06)

`backend/agent/inference/wan_video_driver.py` implements the application-owned `WanStableDiffusionCppVideoDriver`. Its descriptor is restricted to the exact Wan 2.2 TI2V GGUF model identity, the existing stable-diffusion.cpp Runtime ID, the macOS arm64 CPU host target and prompt-only `text_to_video` mode. It does not declare Metal, ANE, CUDA or image-to-video support. Family identification, model revision checks and the exact GGUF artifact constraints live in the Wan Driver validator, not the generic Provider store.

The resolver binds the primary GGUF artifact to the trusted inventory entry and the exact `.myagent-package.json` / `.myagent-package-complete.json` repository, revision, file size and digest records. The VAE must be either in that exact model package or have an independently verified component-provenance record from the same Wan repository revision. The UMT5 text encoder must have one exact source-provenance record from the pinned UMT5 repository revision. The existing downloader's digest-verified completion callback writes the provenance index atomically under a serialized update; dependency planning checks the exact repository/revision/source path/filename/size/SHA-256 rather than filename presence. The canonical `VideoModelPackageResolver` then emits package-root-bound artifacts, and the execution registry revalidates their paths and digests immediately before Driver selection.

The generic `VideoExecutionRequest` carries a typed immutable `VideoRuntimeIdentity` (Runtime ID/version, target, signed candidate/package/manifest fingerprints and sequence), not an executable path. The registered Driver receives an application-owned resolver callback; immediately before launch it re-reads the Managed Runtime registry, compares every identity field to the readiness result, validates the entrypoint containment/symlink/executable state, and resolves the exact executable. The `VideoExecutionResult` must return the same Runtime identity, and the registry rejects result-identity drift. The existing stable-diffusion.cpp adapter, serial resource/thermal scheduler, progress callback, cancellation cleanup, FFmpeg conversion, output inspection and transient asset lifecycle remain the execution implementation.

`backend/main.py` registers the Wan Driver in the existing single `VideoGenerationExecutionComposition` before lifecycle sealing. The generation API resolves package and Runtime readiness and dispatches through that registry; it does not call the Wan adapter directly. The Provider store is family-neutral; the legacy Wan registration endpoint delegates its model-ID check to the Wan Driver validator while UVG-09 completes general Provider/API/Chat selection.

**Current qualification boundary:** source implementation is committed, but developer-local validation is pending. The UMRMP inventory still contains no accepted video Runtime identity, so the route remains fail-closed. The generic capability response does not claim CPU route qualification; actual device selection remains `unverified`. This is not evidence of production Driver qualification, accelerator support, or real model inference.

#### 3.4.3 CogVideoX / Diffusers Driver (Batch E / UVG-07 — PARTIAL)

`backend/agent/inference/cogvideox_video_driver.py` defines the application-owned `CogVideoXDiffusersVideoDriver` and registers through the existing `VideoGenerationExecutionComposition`. Its immutable declaration is limited to the `cogvideox_t2v` architecture, `video_generation` task, prompt-only `text_to_video` mode, Safetensors package format, one manifest-bound `primary_model` artifact, and Linux x86_64 / generic ABI / CUDA host. It requires the exact `diffusers` Runtime identity, the `video_generation` Runtime capability and explicit CUDA compute qualification. The Runtime entrypoint resolver re-reads the existing Managed Runtime registry and compares version, target, signed candidate/package fingerprints and manifest identity before returning an executable.

The Driver delegates only to the existing offline `DiffusersVideoGenerationAdapter`, which uses the fixed `CogVideoXPipeline`, local-only Safetensors loading and common MP4 inspection. The registry continues to own one-shot dispatch, request deadline, cancellation propagation and result provenance. No CPU/MPS fallback, I2V/V2V, arbitrary pipeline class, remote Hub resolution or runtime provisioning is enabled.

**Acceptance boundary:** the Backend now exposes a distinct prompt-only CogVideoX generation endpoint, strict package-verified Provider registration, and a read-only readiness endpoint that resolves the exact package plus signed Runtime closure/probes. The readiness response carries a generic Driver preflight descriptor and exact model-manifest / Runtime-candidate fingerprints. Desktop Chat has a source-implemented bridge: it presents the descriptor through the shared preflight widget, submits the fingerprint snapshot to the CogVideoX endpoint, and the Backend rejects package or Runtime drift with `VIDEO_CAPABILITY_CHANGED`. Provider-store schema v2 persists Driver identity while reading legacy v1 records. This bridge is source-committed but local Backend/Flutter validation is pending. It does not activate or provision a Runtime. Exact production model evidence, active signed Diffusers CUDA Runtime qualification, real CUDA inference and decoded-frame/visual/provenance acceptance remain open; no CogVideoX production support is advertised.

### 3.5 Component/Dependency Readiness

Verifies all required artifacts by role, canonical path boundary, size and digest, plus required Runtime and package dependencies. Optional components are represented explicitly. A model is not ready until every required dependency is present and verified.

### 3.6 Unified API, Provider and Chat

The API exposes the same typed model selection, capability, readiness, request, progress, cancellation and result semantics regardless of family. Provider records store opaque model identities without family regexes; any legacy family-specific registration surface must delegate to the corresponding application-owned Driver validator, never a common Provider allowlist. Chat renders only capability-supported controls and submits the exact selected model/runtime binding. Existing conversation ownership and transient asset lifecycle remain authoritative.

**CogVideoX bridge implementation (local validation pending):** Provider-store v2 persists the selected application-owned Driver ID and migrates v1 records without discarding opaque model identities. The Provider list projects the Driver candidate; the read-only readiness endpoint re-resolves the package and signed Runtime rather than trusting list metadata. Its Driver preflight descriptor is consumed by a generic Flutter panel. The exact model manifest fingerprint and signed Runtime candidate fingerprint are carried through confirmation and compared again immediately before execution. A mismatch blocks dispatch and requires the user to submit the prompt again for renewed readiness/confirmation. The Wan request/profile path remains unchanged. This is a restricted CogVideoX bridge, not completion of cross-Driver API/UI unification.

## 4. Required state model

The following states MUST remain distinct and machine-readable:

`DISCOVERED → DOWNLOADED → PACKAGE_VERIFIED → MODEL_RESOLVED → DRIVER_AVAILABLE → RUNTIME_COMPATIBLE → RUNTIME_INSTALLED → RUNTIME_ACTIVE → RUNTIME_PROBED → MODEL_READY → GENERATION_VERIFIED`

Not every transition is linear or applicable to every installation strategy. A state may be reported only when its owner has supplied evidence. In particular, downloading a model MUST NOT auto-mark it ready, and registering a Provider MUST NOT imply execution support.

The readiness response MUST include:
- canonical model identity and revision;
- exact package/artifact manifest fingerprint;
- required and missing component roles;
- Driver identity and qualification status;
- Runtime identity/version/fingerprint and lifecycle state;
- host target and required capability comparison;
- supported and rejected modes with reason codes;
- next actionable remediation step.

## 5. Canonical dispatch contract

Before dispatch, the Backend MUST resolve and validate, in order:

1. authenticated request and conversation ownership;
2. canonical model identity and immutable revision;
3. exact artifact manifest and all required component digests;
4. requested task/mode and strict parameter schema;
5. one explicitly registered Driver whose declared capabilities match;
6. exact Runtime record, version/fingerprint, active state and successful source-specific probe;
7. host target and qualified compute capabilities;
8. resource admission and request deadline;
9. output limits and request-owned temporary workspace.

The dispatcher MUST call exactly one Driver. It MUST NOT retry another Driver, silently change model, change task/mode, download dependencies, install a Runtime or use a remote service. Cancellation MUST reach the owned process/task and cleanup MUST finish before resources or request workspace are released.

The result MUST prove exact request, model, artifact-manifest and Runtime provenance and MUST pass the common output inspector before a Chat asset is registered. Failed, partial, malformed or mismatched output MUST NOT create a successful Chat asset.

## 6. Driver implementation requirements

Every family/engine Driver MUST provide:
- stable Driver ID and Runtime identity;
- supported architecture/task/mode matrix;
- exact accepted model/artifact formats and required component roles;
- strict parameter validation and model-specific constraints;
- exact Runtime version/build/dependency requirements;
- supported host targets and qualified compute backends;
- source-specific install/startup health and capability probes, where the Driver depends on a managed Runtime;
- bounded process invocation (fixed executable, argument vector, no shell), environment, stdout/stderr, time, memory/output and temporary storage;
- cancellation and process-group/task cleanup;
- typed progress only from trustworthy runtime counters/events; no fabricated percentages;
- output container/codec and metadata validation;
- stable failure mapping and structured diagnostics;
- focused unit tests, contract fixture tests and real model-backed acceptance evidence.

Drivers MUST NOT claim a mode, accelerator, output format or platform merely because the upstream library generally supports it. Claims are tied to the exact admitted build and tested model/host tuple.

## 7. Initial migration and candidate families

The first implementation wave MUST reconcile the currently documented paths rather than assume they are production-ready:

- **Wan / stable-diffusion.cpp:** preserve the existing supported Wan path while migrating its model-specific provider detection, component resolution and dispatch behind the common contract.
- **CogVideoX / Diffusers:** retain its exact currently documented host and package constraints; complete production dispatch, output inspection and Chat asset integration before advertising it as ready.
- **ComfyUI video:** the existing ComfyUI T2I adapter is not video support. Batch F / UVG-08 has selected the documented blocked-decision alternative: ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. A restricted MYAGENT-owned video Driver may be added only after exact video workflow, API, node allowlist, security, Runtime, artifact and output contracts are implemented and qualified. See `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md`.
- **Additional families/engines:** add as separate Driver qualification tasks (for example LTX-Video, HunyuanVideo, Mochi or future families) only after exact upstream interfaces, artifacts, dependency closure, host targets and licensing/provenance are audited. The names are candidate examples, not current support claims.

No candidate becomes supported solely by being listed here.

## 8. Stable failure semantics

The public API MUST expose stable machine-readable reason codes, including at minimum. For ComfyUI video before a separately qualified Driver is registered, readiness MUST remain unavailable with `VIDEO_DRIVER_NOT_REGISTERED`; catalog declarations or the existing T2I adapter MUST NOT be projected as video readiness:
- `MODEL_IDENTITY_UNRESOLVED`
- `MODEL_REVISION_UNVERIFIED`
- `MODEL_ARTIFACT_MANIFEST_INVALID`
- `MODEL_COMPONENT_MISSING`
- `MODEL_COMPONENT_DIGEST_MISMATCH`
- `VIDEO_DRIVER_NOT_REGISTERED`
- `VIDEO_TASK_UNSUPPORTED`
- `VIDEO_MODE_UNSUPPORTED`
- `VIDEO_PARAMETER_UNSUPPORTED`
- `VIDEO_RUNTIME_NOT_FOUND`
- `VIDEO_RUNTIME_INACTIVE`
- `VIDEO_RUNTIME_PROBE_FAILED`
- `VIDEO_HOST_INCOMPATIBLE`
- `VIDEO_COMPUTE_BACKEND_UNQUALIFIED`
- `VIDEO_RESOURCE_ADMISSION_FAILED`
- `VIDEO_OUTPUT_INVALID`
- `VIDEO_RESULT_PROVENANCE_MISMATCH`
- `VIDEO_GENERATION_DEADLINE_EXCEEDED`
- `VIDEO_GENERATION_CANCELLED`

Existing stable codes MUST be reused where semantically equivalent; this list does not authorize breaking existing API error contracts. Mapping and deprecation policy must be documented before changing a public code.

## 9. Security and reliability

- Treat downloaded model metadata, workflow files, config files and Driver inputs as untrusted.
- Reject symlink escapes, path traversal, absolute paths outside approved model/runtime roots and artifact TOCTOU drift.
- Never execute model-provided scripts, arbitrary ComfyUI nodes, custom Python, shell snippets or workflow-defined commands.
- ComfyUI workflows, if admitted, MUST use a MYAGENT-owned node/operation allowlist and a restricted local API boundary.
- Enforce bounded request/response sizes, parameter serialization, process output, temporary disk, concurrency and queue length.
- Consider race conditions, duplicate request IDs, timeout/cancellation races, orphan tasks/processes and cleanup failures.
- Do not log prompts, credentials, model contents or unbounded raw process output. Diagnostics are bounded and redact secrets.
- No network access during inference unless a separately reviewed capability explicitly requires it; default is local/offline execution.

## 10. Compatibility and migration

The existing Wan API, scheduler, progress endpoint, output conversion/inspection and Chat asset lifecycle remain in place during migration. Migrations are incremental and must preserve existing request ownership, cancellation, resource and output guarantees. No legacy route is removed until its replacement passes direct, regression, API, Desktop and real model-backed acceptance.

The current `VIDEO_GENERATION_EXECUTION_CONTRACT.md` remains the normative typed one-shot dispatch primitive. This document defines the system-level family-neutral resolution, readiness, Driver qualification and integration requirements around it. Where lower-level contracts are more restrictive, the stricter requirement applies until an explicit reviewed amendment is accepted.

## 11. Definition of Done

The universal capability is accepted only when:
- no family-specific regex/allowlist remains in the common model registration, provider selection, API or Chat routing path;
- a downloaded model is resolved through exact metadata/artifact manifests and receives a precise readiness state;
- every advertised family/mode maps to an explicitly registered and qualified Driver;
- Wan and CogVideoX production paths use the common dispatch contract without losing existing safety/lifecycle guarantees;
- ComfyUI video is either implemented under its restricted Driver contract or explicitly remains unavailable with an accurate reason;
- unsupported families/models return actionable structured readiness errors rather than a generic Wan-only message;
- each supported family has real model-backed inference and output/visual acceptance on each advertised host target;
- local Backend and Desktop validation, API integration, cancellation/resource tests and documentation synchronization are complete;
- no unsupported family, mode, platform, codec or accelerator is advertised as ready.

## 12. Implementation task plan

The exact ordered task breakdown and acceptance criteria are maintained in `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`. That roadmap is part of this contract's implementation authority.

## ADR-144 — ComfyUI universal video Driver binding

The application MUST register one ComfyUI video-family Driver through the existing `VideoGenerationExecutionRegistry`; it MUST NOT introduce a parallel ComfyUI-specific Driver registry. The Driver descriptor may use the explicit wildcard token `*` for model architecture, artifact format, workflow mode, artifact roles and parameter names. Wildcards are singleton declarations, not mixed allowlists. Task and native host target remain exact.

A wildcard Driver descriptor means that the adapter can receive a family identity; it does not imply that a model is executable. The trusted managed-model inventory supplies the exact architecture/format identity, and `ComfyUIWorkflowExecutionService.execute_compatible()` MUST resolve exactly one versioned application-owned template for task + architecture + artifact format + mode. Missing or ambiguous templates fail closed. The template graph MUST bind the exact primary model reference.

Before workflow execution, the Driver MUST invoke the application-composed process-readiness authority and resolve artifact records through the trusted MYAGENT inventory. It MUST NOT accept provider-supplied workflow JSON, filesystem paths, package identities or executable node code. The existing package closure, live node inventory, artifact resolver, compiler, execution transport and output inspector remain the execution authorities.

The current video result contract carries one media payload; therefore this Driver MUST reject zero or multiple video outputs until a versioned multi-output result contract is introduced. It MUST preserve exact model/runtime/host/Driver/artifact provenance and inspected media metadata.

**Status:** reusable Backend Driver source added; local validation pending. Production registration, a capable ComfyUI Host, production workflow/package catalogs and model-backed qualification remain separate gates.


### ADR-144 ComfyUI Driver Runtime binding

The ComfyUI Driver requires a non-null exact `VideoRuntimeIdentity` matching its registered Runtime ID and the request host target. Its process-readiness callback receives the complete immutable request so the application-owned ComfyUI process supervisor can resolve and verify the exact Runtime launch identity before workflow dispatch. Missing Runtime identity is rejected before Driver execution; wildcard family matching does not wildcard Runtime identity or host target.


## 2026-12-13 — ComfyUI T2V API and Chat integration contract

The existing universal Driver registry remains the only execution dispatch. The Backend API obtains candidate models from the canonical model inventory projection over managed artifacts, not caller paths or caller-provided metadata. Provider registration requires an exact registered ComfyUI Driver plus application-owned model/Runtime request and readiness resolvers.

Readiness is a preflight contract, not a family-name heuristic. A ready response binds the exact Runtime ID, model architecture, model fingerprint, Runtime candidate fingerprint and typed parameter schema. Desktop must echo the two fingerprints in the generation request; Backend resolves the request again and rejects any mismatch before dispatch. The current Chat bridge is deliberately T2V-only (text_to_video) and accepts bounded scalar parameters, never a raw ComfyUI graph.

The VideoExecutionResult is accepted only when Driver, model, Runtime, host and artifact provenance exactly match the request. The current Chat asset contract limits output to supported MP4/AVI media, 1280px maximum dimensions, at most 121 frames and integer 1–24 FPS. Other modes, input-media references, codecs outside the Chat asset manager, and multi-output workflows remain unavailable until separately versioned and qualified.

This source contract does not create production Runtime/catalog configuration. The app composition hook remains opt-in; without the release-owned request/readiness resolvers, versioned workflow templates, admitted node-package closure and a functioning Host, Provider registration/readiness remains unavailable. Trusted Local is not an OS isolation boundary. Local Backend/Desktop validation remains pending.
