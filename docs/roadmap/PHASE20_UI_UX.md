# Phase 20 — Product UI/UX Design System and Visual Excellence

## Status

**Planned / next major product-design workstream.**

The UI/UX work originally scoped as Phase 19 is formally reassigned to Phase 20. Completed Phase 19 UI work remains valid implementation evidence and becomes Phase 20 foundation.

## Objective

Evolve the existing Flutter Desktop application into a coherent, product-quality AI-agent workspace with consistent information hierarchy, lifecycle feedback, responsive desktop behavior, accessibility and reusable visual primitives.

## Architectural boundary

Stable Backend/API Contracts → Desktop Presentation → Design System / App Shell / Screen Models → User Interaction

The Desktop UI consumes stable backend/API contracts. It must not redefine execution semantics or acquire provider, Workspace mutation, Action execution, routing, verification/recovery, persistence or backend orchestration authority.

UI state must represent real backend lifecycle state.

## Foundation already completed

### UX Audit + Information Architecture

Completed in former Phase 19 Batch 1, PR #178.

Principal structure:

Home → Missions → Mission → Project → Overview / Task Graph → Task → Execution / Lifecycle / Workspace / Result / Artifact

Supporting surfaces:

Activity / Providers / Settings

Workflow presentation model:

Intent → Context → Plan → Execution → State → Evidence → Result

### Design System Foundation

Completed in former Phase 19 Batch 2, PR #179, merge e8467ca91de5c2dd096ab5196cecebdc9ac701a.

### Application Shell Presentation Boundary

PR #181 is preserved as the next UI implementation slice but remains open/draft. It is now a Phase 20 workstream item and must not be accepted until local validation and the current functional-validation workstream establish that the application behavior remains correct.

## Planned Phase 20 sequence

1. Application Shell Presentation Boundary
2. Core Workflow Screen Composition
3. Mission / Project / TaskGraph presentation
4. Task Execution / Evidence / Result surfaces
5. Workspace / Artifact presentation
6. Provider and connection surfaces
7. Responsive / adaptive desktop refinement
8. Accessibility and interaction-quality hardening
9. Visual regression / golden coverage where valuable
10. Final real-desktop UX acceptance

## Validation

Phase 20 validation combines Flutter unit/widget/layout tests, golden/snapshot tests where valuable, real Desktop rendering, real interaction checks and accessibility checks.

Phase 20 does not replace Phase 19 product acceptance. UI work must consume the stable, validated behavior established by the application-validation workstream.
