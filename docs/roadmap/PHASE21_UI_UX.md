# Phase 21 — UI/UX & Presentation Experience

## Status

**REFERENCE WORKSTREAM — future execution consolidated into Phase 27**

The former Phase 21 planning remains the canonical historical source for the UI/UX workstream. Future execution is consolidated into reserved Phase 27, which expands the scope with contemporary product-wide visual excellence and cross-platform presentation requirements.

## Architectural boundary

Stable Backend/API Contracts → Desktop Presentation → Design System / App Shell / Screen Models → User Interaction

The UI must not own provider authority, Workspace mutation, Action execution, routing, verification/recovery, persistence or backend orchestration.

## Existing foundation

- Former Phase 19 Batch 1 UX Audit + Information Architecture: accepted.
- Former Phase 19 Batch 2 Design System Foundation: PR #179, merged at e8467ca91de5c2dd096ab5196cecebdc9acb701a.
- Former Phase 19 Batch 3 Application Shell Presentation Boundary: PR #181 remains a deferred draft candidate and must be validated against the Phase 19/20 runtime before merge.

## Planned sequence

1. Application Shell Presentation Boundary
2. Core Workflow Screen Composition
3. Mission / Project / TaskGraph presentation
4. Task / Execution / Evidence / Result surfaces
5. Workspace / Artifact presentation
6. Provider and connection surfaces
7. Responsive/adaptive desktop refinement
8. Accessibility and interaction-quality hardening
9. Visual regression / golden coverage where valuable
10. Final real-desktop UX acceptance


Future consolidated phase: docs/roadmap/PHASE27_UI_UX_PRODUCT_EXCELLENCE.md.
