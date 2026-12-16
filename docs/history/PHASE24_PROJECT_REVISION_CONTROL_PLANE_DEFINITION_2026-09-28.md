# Phase 24 — Project Revision Control Plane Definition — 2026-09-28

## Definition

Phase 24 is formally defined as the bounded completion of the remaining project-level revision capabilities from the original 40-item Phase 23 contract.

Phase 23 implementation is not being reopened. Existing durable preparation, resumable execution, revised execution state, replan/reconciliation and crash-safe recovery remain authoritative.

The gap established by the post-Phase-23 audit is the absence of a complete Project Revision Control Plane capable of accepting arbitrary user changes at project/mission/architecture/phase/batch/task/file/artifact/verification targets and safely propagating those changes through dependency analysis, preview, conflict handling, transactional apply, selective regeneration, verification and version history.

## Remaining Scope

- 21–23: Change Request / Target Resolution
- 24–28: ProjectDependencyGraph / Impact / Scope / Plan / Preview
- 29–32: Versioning / Ownership / Conflict Detection / Resolution
- 33–34: Transactional Revision / Revision During Execution
- 36: Selective Regeneration
- 39–40: Revision History / Arbitrary-point Editing

Items 35, 37 and 38 are treated as existing capabilities requiring integration and acceptance rather than parallel reimplementation.

## Batches

1. Batch 24.1 — Change Request & Target Resolution
2. Batch 24.2 — Project Dependency Graph & Impact Planning
3. Batch 24.3 — Versioning, Ownership & Conflict Control
4. Batch 24.4 — Transactional Revision & In-Execution Revision
5. Batch 24.5 — Revision Verification, History & Arbitrary Editing Acceptance

## Architectural Invariants

- ProjectExecutionLoop remains the sole project orchestration authority.
- Planner remains the plan-generation authority.
- ProjectDependencyGraph is independent from TaskGraph.
- Provider output remains untrusted and has no mutation authority.
- All workspace mutation remains behind ActionProtocol → ActionValidator → ActionExecutor.
- Revision application is transactional and fail-closed.
- User-owned artifacts cannot be silently overwritten.
- Stale project versions cannot become active.
- Revision history is append-only.
- Restart/resume consumes the exact durable active revision.

## Source of Truth

- Contract: docs/backend/PROJECT_REVISION_CONTROL_PLANE_CONTRACT.md
- Roadmap: docs/roadmap/PHASE24_PROJECT_REVISION_CONTROL_PLANE.md
- Existing replan contract: docs/backend/PROJECT_REPLAN_REVISION_CONTRACT.md
- Existing Phase 23.7 crash recovery remains closed and unchanged.

## Start Gate

Implementation begins only after repository/context inspection on current main, direct inspection of existing revision/replan/taskgraph/versioning authorities, Batch 24.1 scope confirmation, preservation of unrelated working-tree changes and definition of local validation before implementation.

Status: **DEFINED — not implemented.**
