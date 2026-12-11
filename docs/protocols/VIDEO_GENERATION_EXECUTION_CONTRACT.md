# VG-02.A — Model-Agnostic Execution Contract

**Status:** Batch B / UVG-03 focused Backend source validation passed locally (28 focused unittests, targeted Ruff, compileall and diff checks). Batch C / UVG-04 package-resolution source is committed; developer-local validation is pending. No production Driver is registered and route migration remains out of scope.
**Scope:** Backend execution boundary only. This contract does not enable a new model family, Runtime, host target, or Chat route.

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

`backend/agent/inference/video_generation_execution_contract.py` defines `VideoModelIdentity`, `VideoModelArtifact`, `VideoExecutionRequest`, `VideoExecutionResult`, `VideoGenerationDriverDescriptor`, `VideoGenerationDriver` and the sole `VideoGenerationExecutionRegistry`. The registry is keyed by application-owned Driver ID (not Runtime ID), so multiple Drivers may target one Runtime when their declarations are disjoint. Duplicate Driver IDs and multiple matching Drivers are rejected. Registration captures the immutable descriptor; later reassignment of a Driver object's descriptor cannot alter the registered match. Declarative matching checks exact Runtime ID, architecture, task, mode, artifact format and role set, host target and parameter-name allowlist. The selected Driver's `supports` method remains an additional side-effect-free qualification check. Result provenance is bound to the registration-time Driver ID, Runtime/model identity, request host and deterministic role/size/digest artifact fingerprint. Registry lifecycle events carry the selected `driver_id` as a dedicated validated `VideoRuntimeEvent` field; pre-resolution failures correctly omit it because no Driver has been selected. UVG-05 adds `VideoRuntimeCompatibilityResolver`, which reads only the immutable registration-time descriptor from this registry and binds it to the exact active signed Runtime candidate fingerprint, package/manifest identity, host target and exact-record-bound probe evidence. Runtime and compute capability requirements are distinct; actual device selection remains `unverified` until model-backed execution.


### Backend composition lifecycle

`backend/main.py` owns one `VideoGenerationExecutionComposition` and publishes its single `VideoGenerationExecutionRegistry` on `app.state`. Trusted application code registers Drivers through `register_video_generation_driver()` before FastAPI lifespan startup. Startup seals the composition; subsequent registration attempts fail closed. Model packages and downloaded descriptors are never imported or used as registration sources. The registry is intentionally empty until a concrete Driver has independently passed the required artifact and Runtime/host qualification gates. This composition hookup does not enable a production model route.

### Canonical package/capability manifest

The package-level schema is defined by `docs/protocols/schemas/video-model-package-manifest.v1.schema.json` and implemented by `agent/inference/video_model_package.py`. It extends, rather than replaces, the execution request's resolved absolute-path `VideoModelArtifact` inputs. The package manifest binds the existing `VideoModelIdentity` to package-relative role/digest declarations and a versioned capability descriptor. The parser rejects unknown/duplicate fields and unsupported versions; artifact resolution verifies approved-root containment, non-symlink regular files, size and SHA-256. Batch C / UVG-04 adds application package readiness through `VideoModelPackageResolver`; resolved artifacts retain the approved package root and the execution registry revalidates path, symlink status, size and SHA-256 immediately before Driver selection. Legacy unbound absolute-path inputs retain the prior contract until their production route is migrated.

## Compatibility and migration

The production path remains the current Wan 2.2 TI2V + stable-diffusion.cpp route. It is not silently routed through this registry in this batch: its API profile, component discovery, scheduler contract, output inspector and Chat asset lifecycle remain engine/model-specific. Diffusers/CogVideoX remains separately constrained and is not promoted to a supported route.

Batch B wires the sole family-neutral registry into explicit Backend application composition. The composition is locally validated, but no production Wan/CogVideoX Driver is registered and no API/Provider/Chat dispatch is migrated. Batch C / UVG-04 package readiness source is now implemented and awaits developer-local validation; UVG-05 remains responsible for exact Runtime/host qualification, while UVG-06/07 own family Driver adapters and production migration. Existing capability and readiness gates remain binding.

## Failure semantics

Stable failures reuse RuntimeInferenceFailureCode: missing adapter, unsupported task, deadline exceeded, execution failure and invalid response. Cancellation propagates so the owning scheduler can perform process/resource cleanup.

## Validation

Required local Backend checks:
- ruff check agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py
- python -m unittest tests.test_video_generation_execution_contract
- python -m compileall agent/inference/video_generation_execution_contract.py
- repository-root git diff --check

Batch B local validation evidence and Batch C pending-validation commands are recorded in `docs/history/VALIDATION_LOG.md`. Batch C has not yet been locally accepted and does not establish production Driver qualification or route migration.
