## 2026-12-11 — Batch E package resolution source slice (VALIDATION PENDING)

Added `cogvideox_video_model.py` to resolve completed pinned generic model packages into the canonical video package contract. It validates source/completion marker agreement, exact model revision and CogVideoX/Diffusers T2V metadata, a single Safetensors primary artifact, complete file-set membership, symlink/path boundaries and SHA-256 integrity before returning a `VideoModelResolution`. Focused resolver regressions are committed; developer-local validation is pending. This resolver is not yet called by the generation API, and it does not qualify the signed CUDA Runtime or enable production dispatch.

## 2026-12-11 — Batch E diagnostics normalization validation update

Developer-local validation on `main` HEAD `8d15c00bd86de46279577b06e0cd7b934e4468b7`: focused Backend unittest selection passed **74/74**, scoped Ruff passed, targeted compileall and root `git diff --check` completed without diagnostics. This accepts the diagnostics-normalization source slice only. The API route remains Wan-specific; CogVideoX request payload mapping/dispatch, package manifest resolution, progress/Chat response integration and real model/Runtime qualification remain open. See `docs/history/VALIDATION_LOG.md`.

# UVG-01 — Repository Source Reconciliation

**Status:** UVG-01/02 source inventory and canonical package contract accepted; UVG-03 Backend composition and Batch C / UVG-04/05 focused Backend validation accepted locally; Batch D / UVG-06 Wan Driver/API focused Backend validation accepted locally (115/115 tests, scoped Ruff clean, compileall and Git integrity checks passed). Batch E / UVG-07 has a partial CogVideoX Driver registered in the sole composition. Its Driver/composition validation passed 43 tests; the subsequent API/Chat asset-delivery compatibility slice passed 74/74 focused Backend tests, scoped Ruff, compileall and root diff-check at `95b392c6303f93d1298df6ac5f56c9197044d65e`. The API change fixes MP4/AVI asset filename extensions only. A subsequent CogVideoX Driver source slice normalizes execution diagnostics to the shared API output vocabulary (`output_inspection`, `duration_seconds`, `effective_settings`); its local validation is pending and it does not dispatch API requests. CogVideoX generation request mapping, progress/Chat response integration, exact model/Runtime qualification and real inference remain pending. Production Runtime/Driver qualification, actual device/accelerator qualification, real inference and UVG-09/10 Provider/API/Chat generalization remain open. Batch F / UVG-08 delivered the documented blocked-decision alternative: ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`; no ComfyUI video Driver is registered. The exact re-entry prerequisites are in `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md`.
**Reviewed branch/base:** `main` / `b23c2c65ea80c75cc10cd44f89c97eea4f5ee425` (pre-Batch F)
**Status:** UVG-01/02 source inventory and canonical package contract accepted; UVG-03 Backend composition and Batch C / UVG-04/05 focused Backend validation accepted locally; Batch D / UVG-06 Wan Driver/API focused Backend validation accepted locally (115/115 tests, scoped Ruff clean, compileall and Git integrity checks passed). Batch E / UVG-07 has a partial CogVideoX Driver source implementation registered in the sole composition; local validation, API/Chat asset/progress integration, exact model/Runtime qualification and real inference remain pending. Production Runtime/Driver qualification, actual device/accelerator qualification, real inference and UVG-09/10 Provider/API/Chat generalization remain open.
**Scope:** UVG-01 repository inventory and UVG-02 canonical model-package/capability contract.

## 1. Current source inventory

| Boundary | Repository source | Verified current behavior | Status / implication |
|---|---|---|---|
| Provider registration | `backend/agent/inference/video_generation_providers.py` | Provider records store opaque model ID/display name/enabled values and use a family-neutral `video-provider-` identity. Family regex and component discovery were removed from this store. The legacy Wan registration endpoint delegates model-ID validation to `is_supported_wan_model_id` in the Wan Driver. | Provider persistence is family-neutral; the remaining Wan-specific registration surface is tracked for full UVG-09 Provider/API/Chat generalization. |
| Video API | `backend/api/video_generation.py` | The legacy registration endpoint delegates to the Wan Driver validator. Generation resolves the exact Wan package, VAE/UMT5 provenance and Runtime identity, then dispatches through the sole execution registry. | UVG-06 source migration committed; local validation pending. UVG-09 still owns fully family-neutral Provider/API/Chat selection. |
| Typed execution | `backend/agent/inference/video_generation_execution_contract.py` | Immutable model identity, resolved absolute artifact references, typed request/result, explicit application-owned Driver protocol/registry, one-shot dispatch, timeout/cancellation and exact Runtime/model result provenance already exist. | Reuse and extend this primitive; do not add a second execution registry. |
| Wan adapter | `backend/agent/inference/wan_video_driver.py`, `backend/agent/inference/stable_diffusion_cpp_video_adapter.py` | Application-owned Wan Driver resolves exact canonical artifacts and Runtime identity, then invokes the existing fixed offline stable-diffusion.cpp adapter through the sole registry. | UVG-06 source migration committed; developer-local validation and real model-backed acceptance remain pending. |
| CogVideoX adapter | `backend/agent/inference/diffusers_video_runtime_adapter.py` | Narrow offline CogVideoX T2V adapter; local model directory and pre-provisioned Linux x86_64 CUDA Runtime constraints; separate from production Chat asset integration. | Candidate integration is partial; no broader host/mode claim. |
| CogVideoX Driver | `backend/agent/inference/cogvideox_video_driver.py`, `backend/agent/inference/diffusers_video_runtime_adapter.py`, `backend/main.py` | Application-owned Diffusers Driver descriptor is registered in the sole video execution composition; it is restricted to CogVideoX T2V / Linux x86_64 CUDA and resolves an exact active signed Runtime entrypoint. | Batch E source slice partial; API/Chat asset/progress path, exact package/model revision audit, signed Runtime qualification and local validation remain pending. No production support claim. |
| ComfyUI adapter | `backend/agent/inference/comfyui_runtime_adapter.py` | Fixed core-node text-to-image path; executable `supported_tasks` contains only `text_to_image`; generic `generate()` fails closed. It does not call the ComfyUI server/API or accept workflow JSON/custom nodes. | Batch F / UVG-08 delivered a documented blocked decision; no ComfyUI video Driver is registered. Video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`; exact prerequisites: `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md`. |
| Cross-family fixtures | `backend/tests/test_video_cross_model_acceptance.py` | Synthetic Wan and CogVideoX fixtures exercise identity, artifact-role/digest, Runtime and host separation through the typed registry. | Contract fixture evidence only; not real model inference or visual acceptance. |
| Existing contract tests | `backend/tests/test_video_generation_execution_contract.py` | Covers explicit registration, parameter immutability, unsupported task, one-shot dispatch, timeout and result provenance. | Regression suite for additive package-contract work. |
| API tests | `backend/tests/test_video_generation_api.py` | Existing generation fixtures and provider/component behavior remain Wan-specific; new asset-delivery regression covers MP4 and AVI Content-Disposition. | Asset response compatibility is source-validated (74 focused tests); CogVideoX request mapping and family-neutral API/Chat selection remain later work. |
| Desktop model/provider UI | `desktop/lib/screens/native_inference_screen.dart`, `desktop/lib/widgets/chat_model_selection.dart`, `desktop/lib/widgets/video_generation_preflight_dialog.dart` | Local provider discovery and current video preflight are integrated with the existing local model and video profile flows. | No family-neutral capability/readiness integration is claimed. |
| Runtime lifecycle | `backend/agent/inference/runtime_registry.py` and existing UMRMP contracts | Existing managed Runtime lifecycle and trust authorities are present. | Reuse them; Batch A introduces no installer, registry or trust root. |

## 2. Contract gap matrix

| Requirement | Current evidence | Batch A disposition |
|---|---|---|
| Exact model identity | `VideoModelIdentity` already includes model ID, revision, architecture, task, format and SHA-256 fingerprint. | Reused without a duplicate identity type. |
| Exact package artifact manifest | Execution request has absolute-path artifact references, but no versioned package-relative manifest with required/optional role metadata. | Added `VideoArtifactManifestEntry` and `VideoModelPackageManifest`. |
| Capability descriptor | No canonical family-neutral typed descriptor for modes, input requirements, parameter bounds, dimensions, frame/FPS limits, output formats and optional features. | Added strict versioned `VideoCapabilityDescriptor`. |
| Unknown versus unsupported | Existing execution failures are fail-closed, but package capability state is not represented by a shared schema. | Added explicit `known`, `unknown` and `unsupported` descriptor states. |
| Strict schema parsing | No canonical manifest parser with duplicate-key and unknown-field rejection. | Added v1 parser and JSON Schema. |
| Artifact integrity | Batch A manifest entries verify package-relative paths, symlink status, file size and SHA-256. | Batch C adds typed readiness integration and dispatch-time revalidation for package-root-bound artifacts; local validation pending. |
| Driver qualification and composition | Typed protocol/registry and explicit Backend application composition exist. | UVG-03 focused Backend composition source validation accepted locally; no production Driver is registered. |
| API/Chat readiness | Current API still rejects non-Wan IDs and names Wan sidecars. | Unchanged by design; UVG-09/10. |

## 3. Batch A implementation boundary

Added:

- `backend/agent/inference/video_model_package.py`: immutable package/artifact/capability types, strict v1 parser, canonical manifest fingerprint and artifact verification.
- `backend/tests/test_video_model_package.py`: schema, parser, fingerprint, bounds, path traversal, symlink, missing/optional artifact and digest/size regression coverage.
- `docs/protocols/schemas/video-model-package-manifest.v1.schema.json`: machine-readable JSON Schema.
- Protocol and roadmap references to the canonical package/capability contract.

No production Provider, API, Chat, Wan, CogVideoX, ComfyUI or Runtime dispatch behavior was changed by Batch A. No additional family or host is enabled. Batch C / UVG-04 now adds the application-owned package-readiness resolver and rechecks package-root-bound artifact identity at dispatch; local validation is pending.

## 4. Batch C / UVG-04 implementation boundary

Added `backend/agent/inference/video_model_resolution.py` with an immutable `VideoModelPackageResolver`, `VideoModelResolution` and per-component readiness records. The resolver binds the exact manifest identity to a trusted Backend inventory identity, requires known capabilities and the selected mode, accounts for selected-mode required roles, and verifies all present manifest artifacts under the supplied trusted package root. Required missing components, identity/capability/mode mismatches and path, symlink, size or digest failures block readiness. Missing optional artifacts are reported without blocking unless required by the selected mode.

Package-resolved `VideoModelArtifact` values retain the approved package root. `VideoGenerationExecutionRegistry.execute()` revalidates those bound artifacts immediately before Driver selection and refuses dispatch on drift. Legacy absolute-path artifacts without a package-root binding are intentionally unchanged until production route migration. No Provider/API/Chat route, Runtime lifecycle or production Driver is enabled. Focused adversarial tests are in `backend/tests/test_video_model_resolution.py`.

## 5. Validation boundary

UVG-01/02 source-contract validation and Batch B / UVG-03 focused Backend composition validation are accepted on their recorded developer-local HEADs. Batch C / UVG-04 source is committed but developer-local validation is pending; no PASS is claimed for its new resolver or dispatch-drift checks. Exact evidence and commands are recorded in `docs/history/VALIDATION_LOG.md`.

## 6. Architecture decision numbering

The project-owner-approved contract is authoritative: ADR-144 is Universal Video Model-Family Driver Architecture (Batch A–I / UVG-01–UVG-13). The existing Video Generation Resource-Aware Scheduling decision and its stage-planning amendment are retained as ADR-145. The corresponding architecture records are docs/architecture/ADR-144-universal-video-model-family-drivers.md and docs/architecture/ADR-145-video-generation-resource-aware-scheduling.md.


## Batch F / UVG-08 source reconciliation decision

The current ComfyUI source is T2I-only. Existing tests cover the supported-task allowlist, generic `generate()` rejection and fixed built-in-node script boundary. The historical source pin for ComfyUI `v0.46.4` does not include an accepted video API/workflow/node contract or an admitted signed Runtime closure. No ComfyUI video Driver is registered in the sole video execution composition. Batch F records the documented blocked-decision alternative rather than making an unsupported code change. Stable unavailable reason: `VIDEO_DRIVER_NOT_REGISTERED`. See `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md` for the complete prerequisite matrix.


## 2026-12-13 — UVG-01 Provider/API/Chat source update (VALIDATION PENDING)

The ADR-144 ComfyUI T2V API/Chat integration is now source-present: explicit Driver-ID Provider registration, canonical managed-inventory projection, typed request-factory bridge, fingerprint-bound readiness/preflight, registry dispatch, transient Chat asset delivery, and Desktop Chat routing through the same progress/asset lifecycle. This is not a family-neutral replacement for all Wan/CogVideoX registration yet; it is a separate explicit ComfyUI Driver path. The current Chat route supports text_to_video only.

The integration remains opt-in and unavailable without release-owned request/readiness resolvers, exact Runtime identity, versioned workflow templates, admitted node-package closure and a functioning local ComfyUI Host. No production model-backed generation or local validation is claimed. See ADR-144 and the protocol update.


## 2026-12-13 — Explicit Desktop ComfyUI Provider registration (SOURCE COMMITTED; VALIDATION PENDING)

Desktop Provider management now offers pinned Hugging Face Safetensors video artifacts with a declared video task and architecture as explicit ComfyUI Driver candidates. The user must choose Add Local AI Provider; Desktop sends only the canonical repository:revision identity and Driver ID, never a path. Backend reprojects the canonical managed inventory and still requires configured release-owned request/readiness resolvers. The existing GGUF/Wan component-download flow is unchanged. No model is auto-registered merely because it was downloaded.

This source increment has not been run through Flutter tests/analyzer/format. Production readiness remains blocked until exact Runtime, workflow and node-package catalogs plus a functioning Host are configured.


## 2026-12-16 — Batch G explicit Product request capabilities validation follow-up

The scoped Ruff rerun after the import-order correction passed on the developer's post-pull local checkout (`All checks passed!`); the exact local checkout SHA was not supplied. The earlier 128-test focused pytest result, compileall and diff-check evidence remains associated with its explicitly reported pre-correction SHA and is not silently promoted to the corrected checkout. This closes the lint follow-up only. Batch G remains PARTIAL; real model-backed inference, production Runtime/hardware qualification, external process cancellation and universal compatibility remain unproven.


## 2026-12-16 — Batch G Product dependency bundle fail-fast validation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Product request context now requires the application-composed dependency bundle, and the API context factory no longer accepts an omitted dependency argument. The dependency bundle validates all seven adapter slots as callable during construction, before generation orchestration can begin. Regression tests cover missing/untyped bundles and each invalid adapter. This is a narrow dependency-contract hardening; lifecycle behavior and Native ComfyUI remain unchanged. Local pytest, Ruff, compileall and diff-check are pending. Batch G remains PARTIAL.
