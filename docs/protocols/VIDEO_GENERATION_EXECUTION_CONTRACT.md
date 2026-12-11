# VG-02.A — Model-Agnostic Execution Contract

**Status:** Contract foundation added to source; adapter migration and local validation pending.  
**Scope:** Backend execution boundary only. This contract does not enable a new model family, Runtime, host target, or Chat route.

## Purpose

Define one typed execution boundary shared by video-generation engines without making the application API, model inventory, or scheduler depend on a concrete engine or model family. Concrete drivers remain application-owned and translate the neutral request into a fixed native invocation.

## Normative rules

1. **Identity before dispatch:** trusted inventory supplies canonical model ID, immutable revision, architecture, exact task, artifact format and SHA-256 model fingerprint. Display names, filenames and catalog declarations are not compatibility evidence.
2. **Explicit Runtime selection:** each request pins one Runtime ID and exact RuntimeInferenceHostTarget. Only drivers registered by trusted application composition enter the registry; model metadata cannot register or instantiate a driver.
3. **Request-specific capability:** a driver explicitly accepts the complete typed request. Missing drivers and unsupported model/task/mode/host combinations fail closed. No implicit fallback, fan-out, model substitution or retry.
4. **Artifacts are inputs:** references identify already-resolved absolute local paths, roles, sizes and SHA-256 values. The contract does not download, install, move or mutate model files. Drivers retain responsibility for path containment and byte verification.
5. **Engine-neutral parameters:** bounded JSON-compatible scalar values only. Native flags, shell fragments, executable paths, remote URLs and driver-specific command strings are excluded.
6. **Single dispatch:** one request reaches one selected driver once. The request deadline bounds execution. Cancellation propagates; timeout is a stable failure. No retry or reroute is allowed for uncertain outcomes.
7. **Response provenance:** result must identify the exact requested Runtime and model identity, return bounded video bytes, and include bounded dimensions, frame count and finite frame rate. Mismatched or malformed results are rejected.
8. **Existing trust boundaries:** Runtime installation/activation/readiness, model-component readiness, resource admission, request ownership, asset inspection/storage and Chat selection remain separate gates. Drivers gain no Workspace or filesystem mutation authority.

## Source contract

backend/agent/inference/video_generation_execution_contract.py defines VideoModelIdentity, VideoModelArtifact, VideoExecutionRequest, VideoExecutionResult, VideoGenerationDriver and VideoGenerationExecutionRegistry.


### Canonical package/capability manifest

The package-level schema is defined by `docs/protocols/schemas/video-model-package-manifest.v1.schema.json` and implemented by `agent/inference/video_model_package.py`. It extends, rather than replaces, the execution request's resolved absolute-path `VideoModelArtifact` inputs. The package manifest binds the existing `VideoModelIdentity` to package-relative role/digest declarations and a versioned capability descriptor. The parser rejects unknown/duplicate fields and unsupported versions; artifact resolution verifies approved-root containment, non-symlink regular files, size and SHA-256. Application readiness integration and dispatch-time artifact-drift revalidation remain later UVG tasks.

## Compatibility and migration

The production path remains the current Wan 2.2 TI2V + stable-diffusion.cpp route. It is not silently routed through this registry in this batch: its API profile, component discovery, scheduler contract, output inspector and Chat asset lifecycle remain engine/model-specific. Diffusers/CogVideoX remains separately constrained and is not promoted to a supported route.

A subsequent bounded migration must adapt one existing driver, add a second model-family fixture, then move API dispatch only after exact model/task/runtime/host and component manifests are resolved by trusted inventory. Existing capability and readiness gates remain binding.

## Failure semantics

Stable failures reuse RuntimeInferenceFailureCode: missing adapter, unsupported task, deadline exceeded, execution failure and invalid response. Cancellation propagates so the owning scheduler can perform process/resource cleanup.

## Validation

Required local Backend checks:
- ruff check agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py
- python -m unittest tests.test_video_generation_execution_contract
- python -m compileall agent/inference/video_generation_execution_contract.py
- repository-root git diff --check

No local validation is claimed by this contract registration.
