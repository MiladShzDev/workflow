# ADR-144 — Universal Video Model-Family Driver Architecture

**Date:** 2026-12-11
**Status:** Batch A, Batch B / UVG-03, Batch C / UVG-04 + UVG-05, and Batch D / UVG-06 focused Backend source validation are accepted locally. Batch E / UVG-07 remains PARTIAL: the CogVideoX Driver diagnostics/API asset compatibility selection passed 74 focused local tests; a strict completed-package resolver and regression suite have since been committed, with local validation pending. API dispatch and exact signed CUDA Runtime/model-backed acceptance remain open. Batch D / UVG-06 Wan Driver/API migration passed 115 focused unittests, scoped Ruff, compileall and Git integrity checks. Batch E / UVG-07 remains PARTIAL (a preparatory CogVideoX Driver diagnostics-normalization source change is committed; local validation pending): the CogVideoX Driver is registered in the sole application composition; its focused Driver/composition validation passed 43 tests, and the subsequent API/Chat asset-delivery compatibility slice passed 74 focused Backend tests, scoped Ruff, targeted compileall and root diff-check at `95b392c6303f93d1298df6ac5f56c9197044d65e`. The latter corrects MP4/AVI asset filename extensions; it does not activate CogVideoX generation or complete API/Chat family integration. Exact CogVideoX model/package evidence, active signed Diffusers CUDA Runtime qualification, real CUDA inference, decoded-frame/visual acceptance, full route acceptance and full architecture acceptance remain open.
**Parent:** ADR-124 — Model-Agnostic Video Generation Runtime and Chat Integration
**Related:** ADR-145 — Video Generation Resource-Aware Scheduling
**Normative contract:** `docs/protocols/UNIVERSAL_VIDEO_GENERATION_RUNTIME_CONTRACT.md`
**Implementation plan:** `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`

## Decision

MYAGENT video generation MUST be model-family- and engine-neutral in its common registration, capability resolution, API and Chat routing. Each supported family/engine MUST be implemented as a separately qualified, application-owned Driver/Adapter registered through the existing `VideoGenerationExecutionRegistry`. The common path resolves exact model identity, package/artifact manifest, task/mode capabilities, Runtime identity/version, host target and readiness before one-shot dispatch.

The common path MUST NOT gate models using family-name regexes or a compiled list of model families. A model without a qualified Driver, complete package, compatible Runtime or supported host remains blocked with a stable, actionable reason; it is not marked ready and is not rejected with a misleading Wan-only message.

Runtime discovery, trust, consent, provisioning, installation, activation, rollback and recovery MUST reuse existing UMRMP and Runtime lifecycle authorities. No parallel Runtime registry, installer, trust root, consent flow or remote fallback is introduced.

## Context

ADR-124 establishes model-agnostic local video generation and exact model/revision/artifact/mode/Runtime/host resolution. The existing VG-02.A implementation added a typed one-shot execution primitive, and VG-02.E added a cross-model fixture matrix. Neither migrates the production Wan route or completes real CogVideoX/ComfyUI video integration.

The Provider store now persists opaque model identities without a family regex; Wan identification and artifact/source constraints live in the Wan Driver. The legacy Wan registration endpoint delegates to that Driver validator until UVG-09 generalizes Provider/API/Chat selection. The documented Wan path is the existing stable-diffusion.cpp route; CogVideoX is a separate Diffusers path with distinct host/package constraints and incomplete production Chat asset integration; the ComfyUI adapter is T2I-only.

## Rationale

A family name is not a reliable compatibility contract. Model packages differ in exact artifacts, sidecars, task modes, parameter constraints, dependency closure, runtime interface, host requirements and output behavior. Explicit Driver declarations plus exact package/Runtime/host evidence provide extensibility without trusting model metadata as executable authority.

Separating model download, package verification, capability resolution, Driver availability, Runtime lifecycle, readiness and generation prevents a downloaded model from being represented as executable before all requirements are satisfied.

## Consequences

- Wan, CogVideoX, ComfyUI video and future families require separate Drivers and independent qualification; listing a family is not a support claim.
- The existing typed execution contract remains the single dispatch primitive and is extended/wired rather than duplicated. Its registry is keyed by unique application-owned Driver ID, supports multiple Drivers per Runtime, snapshots descriptors at registration, resolves against immutable declarations, rejects ambiguous matches, and validates Driver/host/artifact provenance on results.
- Model component discovery moves from common family-specific filename patterns to exact manifest/role-based resolution.
- Provider registration becomes Backend-authoritative and records canonical identity/readiness rather than deciding support from a model-name regex.
- API and Chat become capability-driven and family-neutral.
- Existing Wan scheduler, progress, cancellation, output conversion/inspection and Chat asset ownership remain mandatory compatibility constraints.
- Unsupported models receive precise readiness states and remediation guidance.
- No arbitrary model execution, user-supplied code/workflow execution, unrestricted ComfyUI workflow, implicit fallback or unqualified accelerator is enabled.

## Backend composition

`backend/main.py` owns one `VideoGenerationExecutionComposition` and exposes its single `VideoGenerationExecutionRegistry` through application state. Trusted Backend startup code may call `register_video_generation_driver()` before lifespan startup. Lifespan seals registration before serving requests; late registration fails closed. The composition layer never imports code or descriptors from model packages. `main.py` now registers the application-owned Wan Driver in the sole registry before lifespan sealing. Registration is not qualification: each request still requires exact package/sidecar readiness, an exact active signed Runtime identity and the Driver's macOS arm64 CPU declaration. The current UMRMP inventory has no accepted video Runtime identity, so the migrated route remains fail-closed and no production Wan execution is qualified. CogVideoX is registered as a partial, fail-closed Driver but is not production-qualified or API/Chat-enabled; ComfyUI video remains unregistered.

## Security and reliability constraints

Downloaded model metadata and workflow files remain untrusted. Only application-owned Drivers execute. Artifact paths/digests are verified; Runtime probes are source-specific; accelerator qualification requires exact Runtime/model/host evidence. Driver execution is bounded, cancellable and observable, with no shell-based arbitrary execution, no Workspace mutation authority and no silent retries.

## Migration and acceptance

Implementation is tracked in UVG-01 through UVG-13. Existing production routes remain active until their individual migrations pass local direct/regression/API/Desktop validation and exact model-backed acceptance. Contract fixtures do not count as real inference evidence. The final supported matrix is published per model revision × mode × Driver/Runtime build × host target.

Batch A adds the canonical package/capability schema and source inventory. Batch B adds the family-neutral Driver descriptor, deterministic single-registry resolution, duplicate/ambiguity rejection and exact result provenance. Batch C adds exact manifest-to-inventory identity binding, typed required/optional component readiness, package-root artifact verification and dispatch-time drift revalidation; its focused Backend validation is accepted. Batch D adds the Wan Driver, exact sidecar provenance, Runtime-identity-bound executable resolution and API dispatch through the same registry; its focused local Backend validation is accepted. Batch E adds a partial CogVideoX Diffusers Driver and registers it in the same composition, but does not yet wire API/Chat asset/progress integration or establish exact production model/Runtime qualification; local validation and real inference remain pending. Overall architecture acceptance remains open until all required batches and exact model-backed gates pass.
