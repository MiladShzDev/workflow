# VG-02.E — Cross-Model Acceptance Contract

**Status:** Exact model/Runtime/host/artifact-manifest fixture matrix committed on `main`; local validation of the latest regression expansion is pending. Real model-backed acceptance is not claimed.

## Purpose

Define one acceptance boundary for distinct video model families without treating a model name, Runtime registration, package smoke, or synthetic fixture as proof of real inference. Reuse the VG-02.A execution contract, VG-02.B observability, VG-02.C benchmark ledger and VG-02.D output inspector. Preserve ADR-124's independent model, task, artifact, Runtime and host resolution.

## Current candidate matrix

| Candidate | Exact execution scope currently documented | Output inspection | Acceptance state |
|---|---|---|---|
| Wan 2.2 TI2V | stable-diffusion.cpp; macOS arm64 CPU; GGUF and exact VAE/UMT5 sidecars; existing Chat path | AVI/MJPEG frame decode and diagnostics | Real model-backed and hardware acceptance remain external |
| CogVideoX T2V | Diffusers; Linux x86_64 CUDA; pre-provisioned Runtime/model; adapter exists, but no production Chat asset integration | MP4 container/timing metadata only; no frame decode | Real model-backed and hardware acceptance remain external |
| ComfyUI video | No MYAGENT video adapter; current adapter is T2I-only | Not applicable | Excluded; must not be reported as a video candidate |

The matrix is a record of current implementation boundaries, not a declaration that these candidates are production-ready on every host.

## Acceptance layers

1. **Typed contract acceptance:** exact model identity, revision, architecture, task, artifact format/fingerprint, Runtime ID and host target bind to one request. The explicitly registered driver must accept the complete tuple; unsupported tuples fail before dispatch.
2. **Execution acceptance:** one dispatch, bounded deadline, cancellation propagation, exact Runtime/model result provenance and no retry/fallback. A successful fixture proves only the contract behavior.
3. **Real model acceptance:** run the exact model artifacts through the exact managed Runtime build on the declared host. Record immutable artifact digests, Runtime build, application commit, host identity, requested/effective settings, output digest and stable outcome. Package import/export smoke is not model inference.
4. **Output acceptance:** apply the format-specific VG-02.D inspector. AVI/MJPEG requires bounded per-frame JPEG decode and request-consistent metadata. MP4 currently proves container/sample timing only; decoded-frame and pixel metrics remain unavailable and cannot satisfy visual acceptance.
5. **Human quality acceptance:** review the complete generated clip for prompt adherence, temporal coherence, subject consistency, motion and artifacts. Automated luma/variance signals are triage only.
6. **Resource/hardware acceptance:** record only measurements from trustworthy process/runtime/host collectors. Actual backend/device use must have positive process-level evidence. Planned backend, host capability or device enumeration is not execution proof.

## Cross-model comparison rules

- A model subject is the exact Runtime ID/build, canonical model ID/fingerprint and sorted artifact SHA-256 set recorded by VG-02.C.
- Comparison is valid only when host fingerprint, application commit, scenario ID and scenario fingerprint match. The existing benchmark framework enforces this boundary.
- Different hosts, OS versions, chips or memory capacities are separate acceptance records. Do not rank or compare their latency, memory, thermal or quality metrics as if controlled.
- A shared prompt/seed/parameter tuple does not make different model families semantically equivalent. Model-specific unsupported parameters must be rejected or mapped by a separately versioned, reviewed scenario contract; never silently coerce them.
- Unavailable measurements remain unavailable with a reason code; they are never encoded as zero or inferred from unrelated host telemetry.

## Regression matrix

`backend/tests/test_video_cross_model_acceptance.py` uses deterministic fixture drivers for the currently documented Wan and CogVideoX identity/Runtime/host tuples. It verifies exact allowlist selection against the complete model identity (model ID, revision, architecture, task, artifact format and fingerprint), exact sorted `(artifact role, SHA-256)` manifest, host tuple, one execution per request, exact result provenance, separate benchmark subject/host identities, and rejection of cross-host benchmark comparison. Wan fixtures include distinct primary-model, VAE and UMT5 text-encoder artifacts; CogVideoX uses its own primary-model fixture.

These fixtures do **not** load model weights, invoke stable-diffusion.cpp or Diffusers, decode generated media, or prove that either host has a usable Runtime. Fixture artifact bytes and hashes are synthetic test inputs, not real model package digests. They are contract regression only.

## Explicit non-goals

- No new model, Runtime, host tuple, Provider, Chat route or accelerator is enabled.
- No migration of the existing Wan Chat route into the VG-02.A registry.
- No claim that CogVideoX has production Chat asset lifecycle integration.
- No ComfyUI video support.
- No MP4 frame decoder, visual-quality score, automatic model ranking or automatic model selection.
- No synthetic real-model, human-review, process-memory, thermal or device-selection evidence.

## Required real-host evidence before acceptance

For each candidate independently, attach:
- exact MYAGENT commit and host/OS/chip/memory identity;
- canonical model revision and SHA-256 for every required artifact/sidecar;
- exact active Runtime ID/build and positive readiness evidence;
- exact supported host tuple and adapter identity;
- fixed scenario, effective parameters, repetition count and sequential execution record;
- output SHA-256, media type, dimensions, frame count, FPS/duration and inspector report;
- complete-clip human review with reviewer and outcome;
- trustworthy latency, process memory, thermal and actual-device evidence, or explicit unavailable reason codes.

**Acceptance status remains PARTIAL until each model has its own real model-backed output and required host/output/quality evidence.** A passing fixture matrix or GitHub Actions run cannot substitute for developer-local execution and evidence.
