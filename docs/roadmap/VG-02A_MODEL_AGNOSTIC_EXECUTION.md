# VG-02.A — Model-Agnostic Execution Contract

**Batch type:** bounded Backend contract foundation.  
**Parent:** VG-02 — Model-Agnostic Video Generation Runtime and Chat Integration.  
**Architecture:** ADR-124.  
**Normative contract:** docs/protocols/VIDEO_GENERATION_EXECUTION_CONTRACT.md.

## Objective

Create a model- and engine-neutral typed execution boundary while preserving trusted application-owned adapters and existing Runtime/model/host readiness gates.

## Scope

- Add immutable canonical model identity, resolved artifact, request and result values.
- Add an explicit application-owned driver protocol and allowlist registry.
- Enforce exact Runtime/model result provenance, bounded JSON parameters and bounded media output.
- Enforce one driver dispatch, request deadline, cancellation propagation and no retry/fallback.
- Add focused unit coverage for validation, explicit registration, capability rejection and response provenance.

## Explicit non-goals

- Do not migrate the existing Wan 2.2/stable-diffusion.cpp API path in this batch.
- Do not enable Diffusers/CogVideoX, ComfyUI video, Metal, ANE, new host tuples or new model families.
- Do not change Chat UI, model inventory, component discovery, resource scheduler, Runtime installation/activation, asset persistence or API payloads.
- Do not create a second Runtime registry, installer, consent flow, Workspace authority or remote inference path.

## Acceptance

- [ ] Contract types are immutable and reject malformed identities, artifacts, parameters and results.
- [ ] Only explicitly registered drivers can execute.
- [ ] Unsupported requests fail before driver execution.
- [ ] Dispatch occurs once and never retries or silently falls back.
- [ ] Results match exact requested Runtime and model identity.
- [ ] Focused local Ruff, unittest, compileall and root diff-check pass.
- [ ] Existing video API, scheduler and stable-diffusion.cpp adapter regression suites pass locally.
- [ ] Protocol, roadmap, ADR, changelog, validation log and root context are synchronized after validation.

## Current status

Source files and focused regressions are added. Local validation and migration of production adapters remain pending. This is a contract foundation, not end-to-end model-agnostic execution acceptance.
