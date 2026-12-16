# Phase 19/20/21 Roadmap Realignment — 2026-09-22

## Decision

1. Phase 19 — Intelligence & Autonomous Product Orchestration
2. Phase 20 — Full Application Validation & Product Acceptance
3. Phase 21 — UI/UX & Presentation Experience

## Rationale

Phase 18 provides substantial downstream runtime/domain composition, but functional validation exposed that the application lacks a genuine upstream Intelligence boundary between raw user intent and Mission / Project / ProjectPlan / TaskGraph materialization.

Full product validation is therefore moved after the new architecture, and UI/UX follows validation so presentation is built on verified runtime behavior.

## Repository state

- Phase 18 is formally closed at Batch 33.
- PR #183, #184 and #186 are merged and remain part of main.
- PR #185 is closed unmerged.
- PR #188 is closed unmerged and retained only as implementation material for a later reworked recovery loop.
- UI work is deferred to Phase 21.

## Target architecture

User Intent → Intent Intake → Intelligence Layer → Mission → Project → ProjectPlan → TaskGraph → Scheduler/Runtime → Local Intelligence / External Provider → Structured Result → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace → Verification → Diagnose / Recover / Replan

## Next phase gate

Phase 19 begins with the Intelligence/Intent contract boundary. A local LLM runtime is not selected or installed until that contract is defined and validated.
