# Phase 25 Definition — 2026-09-28

## Status

**DEFINED — READY TO START**

## Why Phase 25 Exists

Phases 23, 24 and 24.5 established the durable, resumable, revisable and crash-aware Project execution foundation. The remaining architectural/product gap is the generic intake and orchestration composition that turns an ordinary natural-language request into a Project without requiring a domain-specific prefix.

## Evidence Basis

The definition is based on the current `main` architecture and the documented post-Phase-24.5 audit.

Historical PR #230 contains partial implementation evidence for generic project orchestration, but its branch is not the Phase 25 base and must not be merged blindly. Phase 25 is independently specified against current `main`.

## Phase 25 Batches

1. 25.1 — Generic Intent Resolution Contract & Admission
2. 25.2 — Provider-backed Generic Project Planning
3. 25.3 — Generic Project Materialization & Durable Control Plane
4. 25.4 — Capability / Modality-aware Task Routing Integration
5. 25.5 — Generic Project Execution Composition
6. 25.6 — Removal of Domain-specific Production Admission Dependencies
7. 25.7 — Real Desktop E2E & Product Acceptance

## Acceptance Model

Each Batch requires:

- bounded architectural scope;
- direct unit/contract tests;
- required regression tests;
- local developer-machine validation;
- no unrelated working-tree changes;
- documentation synchronization;
- commit SHA and evidence record.

Final Phase 25 acceptance additionally requires a real Desktop E2E request without `project:` or `mission:`.

## Architectural Invariants

- Provider is reasoning/planning only.
- Semantic normalization precedes execution.
- Project materialization is control-plane persistence, not Workspace mutation.
- Task routing is not Task execution.
- ProjectExecutionLoop remains the sole Project execution authority.
- ActionProtocol → ActionValidator → ActionExecutor remains the sole Workspace mutation boundary.
- Verification, recovery/reconciliation and revision remain existing authorities.
- No duplicate scheduler/executor/verifier/recovery engine is introduced.

## Expected Final Evidence

The final evidence record must show:

`Desktop Request → Generic Intent → Project Plan → Durable Project → TaskGraph → Routing → Existing ProjectExecutionLoop → Canonical Action Execution → Workspace Artifact → Terminal State → Verification`

and must include enough identity/evidence to rule out duplicate execution and direct provider mutation.

