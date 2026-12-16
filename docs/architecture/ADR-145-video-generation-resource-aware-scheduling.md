# ADR-145 — Video Generation Resource-Aware Scheduling

**Date:** 2026-12-09
**Status:** Partial source implementation committed on main; local Backend/Flutter validation and hardware benchmarks pending.
**Related:** ADR-124 — Model-Agnostic Video Generation Runtime and Chat Integration; ADR-144 — Universal Video Model-Family Driver Architecture

## Decision

**Decision:** The local video-generation API MUST use the application-scoped, bounded VideoGenerationScheduler described in ADR-124. It admits one active stable-diffusion.cpp process, limits queued requests, rejects duplicate active/queued request IDs, checks physical-memory headroom before launch, applies profile-specific queue/generation deadlines, and defers new work when an explicit macOS CPU/Scheduler thermal throttle persists across two bounded samples. Balanced, Performance and Quiet are strict request profiles. Quiet lowers the fixed CLI process priority; Performance does not activate GPU/Metal.

**Context:** The current Wan adapter is CPU-only and serial. Unbounded parallel generation would compete for unified memory and could degrade the interactive Desktop. The existing generic RequestWorker semaphore does not own this separate local video process lifecycle.

**Rationale:** An app-scoped scheduler gives every video API request one admission boundary and one cancellation/cleanup owner. Absolute-plus-relative memory reserves, bounded waiters and thermal deferral prevent avoidable resource oversubscription without inventing a GPU execution route.

**Consequences:** Maximum concurrency remains one. Memory thresholds are generic headroom heuristics; memory is checked before launch and monitored during an active CLI run every five seconds; two consecutive valid samples below the profile reserve cancel the request, while a recovered, malformed or unavailable sample resets the pressure counter. The managed CLI is now required to expose `--threads`; the scheduler computes a soft thread limit from physical cores minus the configured reserve. This is not OS affinity or a hard core reservation. CPU module-level placement is now integrated through the typed stage plan and the exact managed CLI's `--backend`/`--params-backend` surface. Independent stage execution and accelerated placement remain unqualified because a trusted Metal Runtime and measured per-stage working-set estimates are not admitted. Thermal telemetry may remain unknown on unsupported macOS versions. See the ADR-145 stage-planning amendment and the normative Video Generation Runtime and Chat Contract.

**Status:** Partial source implementation committed on main; local Backend/Flutter validation and hardware benchmarks pending. CPU module-level placement is implemented in source; independent stage scheduling, Metal/ANE execution and hardware qualification remain open.


---

## Amendment — Scheduler-integrated stage planning

**Decision:** After queue admission and a second fresh host-memory sample immediately before planning, VideoGenerationScheduler MUST create the canonical stage plan for the selected video request and pass it to the adapter-owned operation. The current stable-diffusion.cpp CPU Runtime is explicitly assigned by module: text encoder `te`, diffusion model `diffusion`, VAE `vae`; model parameters use an explicit CPU `--params-backend` assignment. Host video encoding remains CPU-only. The install/startup probe MUST verify `--backend` and `--params-backend` on the exact managed CLI before activation.

**Memory and qualification:** A CPU stage without a calibrated working-set estimate may be planned only under the scheduler's profile host-memory reserve and in-flight monitors. Metal/ANE require explicit runtime/model qualification and a non-null per-stage memory estimate; device enumeration or a host Metal probe is insufficient. Upscale remains unavailable. The adapter rejects conflicting assignments for multiple stages mapped to the same CLI module.

**Consequences:** The plan is translated to module-level assignments in one serial CLI invocation. It does not create independent stage processes, stage-level concurrency, or a Metal/ANE route. Explicit `--params-backend` disables CLI auto-fit, so the adapter intentionally omits `--auto-fit`. Local validation is pending.


Normative references: docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md and docs/02_SYSTEM_ARCHITECTURE.md.
