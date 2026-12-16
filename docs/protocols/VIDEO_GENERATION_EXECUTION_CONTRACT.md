## 2026-12-15 — Wan/CogVideoX Driver-owned readiness integration validated

Wan and CogVideoX Drivers now implement the same optional asynchronous `resolve_readiness(inventory_model)` hook. The shared Backend helper resolves package manifests off the event loop, obtains the application-composed signed Runtime compatibility resolver, and verifies the returned `VideoRuntimeIdentity` against the Driver's exact Runtime ID and platform target. A ready projection includes exact model and Runtime fingerprints plus the Driver-owned preflight descriptor; missing resolvers, package failures, Runtime qualification failures or identity mismatches remain blocked with stable reason codes. The API delegates registered managed Driver readiness to `VideoGenerationExecutionRegistry.resolve_readiness`, which validates the projection against the immutable registered descriptor. Managed ComfyUI and user-owned Native ComfyUI retain their separate boundaries.

Developer-reported local Backend validation passed **105/105** focused tests, scoped Ruff, targeted compileall and repository-root `git diff --check` at source HEAD `5b36909c93d72589ae799344b7e0f25eae1fcfdc`. See `docs/history/VALIDATION_LOG.md`. This is Provider-readiness evidence only; it does not complete UVG-10 unified generation request construction/API dispatch or establish model-backed inference and universal compatibility.

---

## Generic Driver-owned Provider readiness dispatch — validated (2026-12-15)

The Provider readiness endpoint now delegates registered non-CogVideoX Driver IDs to `VideoGenerationExecutionRegistry.resolve_readiness`; the existing dedicated Wan and ComfyUI paths remain distinct, and CogVideoX retains its model/package/runtime-specific resolver. The registry invokes an optional sync or async Driver-owned readiness hook, validates the response against the registered descriptor and projects only the allowed readiness fields. The unreachable generic branch and premature family-specific fallback were corrected in source commit `3376bad32437609ae6315f50b3e34d8e085c7220`.

Developer-reported local Backend validation passed **85/85** focused unittests across Provider API, execution registry, CogVideoX and Wan Driver suites; scoped Ruff passed, targeted compileall completed without errors, and repository-root `git diff --check` completed without diagnostics. This validates the generic dispatch contract and its regression coverage, not live inference or production Runtime/model-family qualification.

---

## Wan Provider candidate projection — Driver-owned matcher (2026-12-15)

Wan inventory recognition is owned by `WanStableDiffusionCppVideoDriver.matches_inventory_model`, which accepts only the supported Wan model identity when the inventory record explicitly declares the `video-generation` capability. Provider registration and legacy Provider listing/readiness resolve candidates through the trusted execution registry projection; API-side model-family fallback is not used. No-match remains unavailable and multiple matches remain ambiguous/fail-closed. Regression coverage includes the legacy Wan Provider migration and matcher identity/capability boundaries.

Developer-reported local validation passed **78/78** focused Backend unittests (`test_video_generation_api`, `test_video_generation_execution_contract`, `test_cogvideox_video_driver`, `test_wan_video_driver`), scoped Ruff, targeted compileall and repository-root `git diff --check`. This evidence does not establish model/runtime qualification or universal compatibility.

---

## Provider candidate projection — legacy fallback regression validated (2026-12-15)

The legacy Provider listing/readiness projection preserves explicitly persisted known Driver IDs when inventory retrieval is unavailable, without treating arbitrary Safetensors models as CogVideoX candidates. Legacy/unknown inventory records continue to require exactly one trusted Driver-owned matcher; ambiguity and no-match remain fail-closed. Source correction: `3dca34e996c09528bc93cc36b616744b90922086`. Developer-reported local validation passed **68/68** focused Backend unittests, scoped Ruff, targeted compileall and repository-root diff-check. This evidence is limited to the Provider projection/fallback regression and does not establish model/runtime qualification or universal compatibility.

---

## Driver-owned Provider candidate projection — 2026-12-15 (SOURCE COMMITTED; DEVELOPER LOCAL VALIDATION PASS)

The sole `VideoGenerationExecutionRegistry` exposes `inventory_candidate_driver_ids(inventory_model)` as a read-only registration-time projection. It calls only an optional `matches_inventory_model` hook implemented by trusted, application-owned Drivers, returns sorted matching Driver IDs, and does not resolve artifacts, install/activate a Runtime, or dispatch inference. A Driver without the hook is not an inventory candidate. No registration-order winner is selected: callers must treat multiple candidate IDs as ambiguous and fail closed. Candidate recognition is not package readiness, Runtime qualification, or permission to execute; the canonical request, exact package resolver, Runtime/host resolver and normal one-shot registry dispatch remain authoritative.

The current CogVideoX Driver hook recognizes only pinned Hugging Face Safetensors T2V metadata naming `CogVideoXTransformer3DModel` at a 40-character immutable revision. The Provider API stores that Driver candidate without invoking package resolution. Unrecognized video models remain blocked with a null Driver. Developer-reported local Backend validation passed: 67 focused unittests, scoped Ruff, compileall and repository-root git diff-check. Exact local HEAD SHA was not supplied; see `docs/history/VALIDATION_LOG.md`. This validates candidate projection only, not production Runtime qualification or universal model-family compatibility.

---

# VG-02.A — Model-Agnostic Execution Contract

**Status:** Batch B / UVG-03, Batch C / UVG-04 + UVG-05, and Batch D / UVG-06 Wan Driver/API migration focused Backend source validation are accepted locally. Batch D passed 115 focused unittests, scoped Ruff, compileall and Git integrity checks. Batch E / UVG-07 has a registered partial CogVideoX Diffusers Driver; focused Driver/composition validation passed 43 tests, and the API/Chat asset-delivery compatibility slice passed 74 focused Backend tests, scoped Ruff, compileall and Git diff-check at `95b392c6303f93d1298df6ac5f56c9197044d65e`. The API change preserves MP4/AVI asset filename extensions but does not yet migrate the Wan-specific generation contract or enable CogVideoX request dispatch. CogVideoX request mapping, progress/Chat response integration, exact model/package and signed CUDA Runtime qualification, and real inference remain open. No production Runtime/Driver qualification or actual device/accelerator qualification is established.
**Scope:** Backend execution boundary and the current Wan Driver migration. Source registration is not production qualification; no new Runtime, accelerator or Chat family matrix is claimed.

## CogVideoX Driver source boundary (Batch E / UVG-07 — PARTIAL)

`CogVideoXDiffusersVideoDriver` is an application-owned Driver registered in the same execution composition as Wan. Its descriptor is intentionally narrow: CogVideoX T2V architecture, prompt-only `text_to_video`, Safetensors package, one verified `primary_model` package artifact, and Linux x86_64 generic CUDA. It resolves the executable from the exact active signed Diffusers Runtime identity and delegates to the existing offline-only Diffusers adapter. The execution registry retains dispatch deadline, cancellation and result-provenance enforcement.

This does not yet migrate the Wan-specific `/generate` API contract. CogVideoX request payload mapping, request-owned transient Chat asset creation, progress projection and Chat response wiring remain pending. No exact CogVideoX model revision/package closure or active signed Diffusers Runtime has been accepted; the Driver registration alone does not advertise readiness. Focused local validation and real CUDA/decoded-frame acceptance are pending.

## Purpose

Define one typed execution boundary shared by video-generation engines without making the application API, model inventory, or scheduler depend on a concrete engine or model family. Concrete drivers remain application-owned and translate the neutral request into a fixed native invocation.

## Normative rules

1. **Identity before dispatch:** trusted inventory supplies canonical model ID, immutable revision, architecture, exact task, artifact format and SHA-256 model fingerprint. Display names, filenames and catalog declarations are not compatibility evidence.
2. **Explicit Runtime selection:** each request pins one Runtime ID and exact RuntimeInferenceHostTarget. Only drivers registered by trusted application composition enter the registry; model metadata cannot register or instantiate a driver.
3. **Declarative Driver qualification:** every application-owned Driver MUST expose an immutable `VideoGenerationDriverDescriptor` with a unique `driver_id`, exact Runtime ID, architecture, task, mode, artifact format/roles, host targets, accepted parameter names, required Runtime capabilities and required compute capabilities. Non-CPU host targets require explicit compute-capability requirements backed by the exact Runtime probe. Registry matching is deterministic and occurs before the Driver's side-effect-free `supports` check. Missing or ambiguous matches fail closed; no implicit fallback, fan-out, model substitution or retry.
4. **Artifacts are inputs:** references identify already-resolved absolute local paths, roles, sizes and SHA-256 values. Canonical package-resolver outputs also retain the trusted package root and are revalidated by the registry immediately before Driver selection. The contract does not download, install, move or mutate model files.
5. **Engine-neutral parameters:** bounded JSON-compatible scalar values only. Native flags, shell fragments, executable paths, remote URLs and driver-specific command strings are excluded.
6. **Single dispatch:** one request reaches one selected driver once. The request deadline bounds execution. Cancellation propagates; timeout is a stable failure. No retry or reroute is allowed for uncertain outcomes.
7. **Response provenance:** result MUST identify the exact Runtime, model, selected Driver, host target and canonical artifact-manifest fingerprint, return bounded video bytes, and include bounded dimensions, frame count and finite frame rate. Any provenance mismatch is rejected.
8. **Existing trust boundaries:** Runtime installation/activation/readiness, model-component readiness, resource admission, request ownership, asset inspection/storage and Chat selection remain separate gates. Drivers gain no Workspace or filesystem mutation authority.

## Source contract

`backend/agent/inference/video_generation_execution_contract.py` defines `VideoModelIdentity`, `VideoModelArtifact`, `VideoExecutionRequest`, `VideoExecutionResult`, `VideoGenerationDriverDescriptor`, `VideoGenerationDriver` and the sole `VideoGenerationExecutionRegistry`. The registry is keyed by application-owned Driver ID (not Runtime ID), so multiple Drivers may target one Runtime when their declarations are disjoint. Duplicate Driver IDs and multiple matching Drivers are rejected. Registration captures the immutable descriptor; later reassignment of a Driver object's descriptor cannot alter the registered match. Declarative matching checks exact Runtime ID, architecture, task, mode, artifact format and role set, host target and parameter-name allowlist. The selected Driver's `supports` method remains an additional side-effect-free qualification check. Result provenance is bound to the registration-time Driver ID, exact typed Runtime identity (including signed candidate/package/manifest fingerprints), model identity, request host and deterministic role/size/digest artifact fingerprint. The generic request carries Runtime identity metadata, never a native executable path; the application-owned Driver resolves and revalidates the executable immediately before dispatch, and the result must return the same Runtime identity. Registry lifecycle events carry the selected `driver_id` as a dedicated validated `VideoRuntimeEvent` field; pre-resolution failures correctly omit it because no Driver has been selected. UVG-05 adds `VideoRuntimeCompatibilityResolver`, which reads only the immutable registration-time descriptor from this registry and binds it to the exact active signed Runtime candidate fingerprint, package/manifest identity, host target and exact-record-bound probe evidence. Runtime and compute capability requirements are distinct; actual device selection remains `unverified` until model-backed execution.


### Backend composition lifecycle

`backend/main.py` owns one `VideoGenerationExecutionComposition` and publishes its single `VideoGenerationExecutionRegistry` on `app.state`. Trusted application code registers Drivers through `register_video_generation_driver()` before FastAPI lifespan startup. Startup seals the composition; subsequent registration attempts fail closed. Model packages and downloaded descriptors are never imported or used as registration sources. `main.py` registers the application-owned Wan Driver before startup sealing. Registration does not imply qualification: the Driver requires exact model/sidecar readiness and a matching active signed Runtime identity at each request. The current UMRMP inventory has no accepted video Runtime identity, so the route remains fail-closed and no production model route is qualified.

### Canonical package/capability manifest

The package-level schema is defined by `docs/protocols/schemas/video-model-package-manifest.v1.schema.json` and implemented by `agent/inference/video_model_package.py`. It extends, rather than replaces, the execution request's resolved absolute-path `VideoModelArtifact` inputs. The package manifest binds the existing `VideoModelIdentity` to package-relative role/digest declarations and a versioned capability descriptor. The parser rejects unknown/duplicate fields and unsupported versions; artifact resolution verifies approved-root containment, non-symlink regular files, size and SHA-256. Batch C / UVG-04 adds application package readiness through `VideoModelPackageResolver`; resolved artifacts retain the approved package root and the execution registry revalidates path, symlink status, size and SHA-256 immediately before Driver selection. Legacy unbound absolute-path inputs retain the prior contract until their production route is migrated.

## Compatibility and migration

The existing Wan 2.2 stable-diffusion.cpp generation API is now source-migrated through the registry. The Driver resolves exact GGUF/VAE/UMT5 artifacts, uses the existing serial scheduler and adapter, and preserves progress, cancellation, FFmpeg conversion, output inspection and transient asset ownership. Only prompt-only `text_to_video` is declared; image-to-video is not enabled. Diffusers/CogVideoX remains separately constrained and is not promoted to a supported route.

Batch B wires the sole family-neutral registry into explicit Backend application composition and Batch C validates exact package and Runtime readiness. Batch D / UVG-06 registers the Wan Driver and routes the existing generation API through the same registry. UVG-09 Provider registration, legacy listing and legacy readiness now use the trusted registry's Driver-owned inventory candidate projection for Wan and CogVideoX; unknown video-capable models remain persisted with a null Driver and blocked readiness, while ambiguous matches fail closed. Explicitly persisted known Driver IDs are retained when inventory retrieval is unavailable. No accepted video Runtime identity exists in the current UMRMP inventory; production qualification and real model-backed acceptance remain open.

## Failure semantics

Stable failures reuse RuntimeInferenceFailureCode: missing adapter, unsupported task, deadline exceeded, execution failure and invalid response. Cancellation propagates so the owning scheduler can perform process/resource cleanup.

## Validation

Required local Backend checks:
- ruff check agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py
- python -m unittest tests.test_video_generation_execution_contract
- python -m compileall agent/inference/video_generation_execution_contract.py
- repository-root git diff --check

Batch B local validation evidence and Batch C pending-validation commands are recorded in `docs/history/VALIDATION_LOG.md`. Batch C has not yet been locally accepted and does not establish production Driver qualification or route migration.


## UVG-09 unknown Provider readiness fallback — validated 2026-12-15

When an inventory lookup no longer returns a previously registered unknown video model, the readiness response preserves the persisted null Driver identity and returns `VIDEO_MODEL_UNAVAILABLE`. It must not infer CogVideoX or another family from absence of inventory data. Regression coverage and the developer-local 50-test API validation are recorded in `docs/history/VALIDATION_LOG.md` (source commits `7a7006643f80e924a3a836a52447357d48883ace` and `f6a3174cdbfdffacc9a46727b0ecab7290b0bd66`).

This closes only the missing-inventory fallback regression. It does not complete generic Driver-owned readiness resolution, UVG-09/10, production Runtime qualification or real model-backed inference.


## UVG-09 persisted Driver readiness fallback — validated 2026-12-15

The Provider readiness endpoint now returns a structured blocked response for an explicitly persisted Driver ID that is not registered, preserving that Driver ID and reporting `VIDEO_DRIVER_NOT_REGISTERED` instead of returning the prior CogVideoX-only conflict. The regression and developer-local validation passed **80/80** tests across Provider API, execution registry, CogVideoX and Wan Driver suites, with scoped Ruff, compileall and repository-root diff-check clean at source HEAD `f062e3c6f3957f67423f82ce241ee9e107da422d`; details are in `docs/history/VALIDATION_LOG.md`.

This is a fail-closed response-compatibility correction only. It does not supply a generic Driver-owned readiness resolver or imply readiness for an unregistered/unknown Driver. Generic readiness, UVG-09/10, production Runtime qualification and real model-backed inference remain open.

## 2026-12-15 — generic readiness dependency invariants validated

The registry now rejects contradictory readiness responses: Runtime readiness cannot be true unless package readiness is true, and a response cannot claim `ready=false` while `runtime_ready=true`. The regression is developer-locally validated at source HEAD `bbb5eb7a9f70976f1f4dc70023e845004378847b`: **86/86** focused Backend tests passed, Ruff passed, compileall completed without errors and repository-root `git diff --check` emitted no diagnostics. See `docs/history/VALIDATION_LOG.md`.

This hardens the generic response contract only. Wan/CogVideoX readiness resolution remains API-owned; generic generation dispatch and UVG-09/10 Product integration remain open.


## Driver-owned Product result finalization

The registry's `finalize_product_result` is the only supported bridge from a validated `VideoExecutionResult` to the engine-neutral `VideoGenerationProductResult`. Before invoking a Driver finalizer, it revalidates the live Driver's descriptor/runtime against the registration-time snapshot and requires exact request/result Driver, Runtime, model, host target, artifact-manifest fingerprint and typed Runtime-identity equality. A changed registration or provenance mismatch fails closed.

A Driver finalizer is synchronous and may only project the already-produced output into bounded Product metadata; it does not gain asset-store, Chat, Workspace or filesystem mutation authority. The registry verifies that Product bytes and media metadata remain identical to the execution result. The Managed ComfyUI Driver applies its MP4/AVI, dimension, frame-count and frame-rate bounds and derives duration plus model/Runtime/workflow provenance in the Product profile. The API remains responsible for request-owned transient Chat asset publication until a separate Product asset-lifecycle contract is implemented.
