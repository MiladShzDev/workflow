# Phase 25 Batch 25.8 Definition — Desktop Project-Orchestration UX & Lifecycle Observability — 2026-09-28

## Status

**DEFINED — READY TO IMPLEMENT**

## Evidence Basis

A fresh repository audit against `main` after Phase 24.5 and the Phase 25 definition confirms a presentation-layer gap:

- Phase 25 defines generic Project intent, provider-backed planning, durable materialization, capability/modality routing and canonical ProjectExecutionLoop execution.
- The Desktop entry point in `desktop/lib/main.dart` remains primarily task-oriented: task submission, Recent Tasks, Workspace and TaskExecutionViewer.
- The existing Phase 19 UX audit explicitly records a P0 presentation gap between the backend's Mission → Project → TaskGraph → Execution → Verification/Result model and the task-centric Desktop information architecture.
- The supplied Desktop screenshot is consistent with that repository evidence: the primary surface says “Describe a task…” / “Run task”, while no Mission/Project/TaskGraph/Verification product hierarchy is exposed.
- The existing design-system foundation is already present and must be reused rather than replaced.

Therefore Batch 25.8 is a bounded Desktop presentation slice. It does not reopen Phase 25 backend orchestration and does not introduce any execution or mutation authority.

## Objective

Expose the existing Project lifecycle as a coherent Desktop product workflow:

`Intent → Mission → Project → Plan/TaskGraph → Execution → Verification → Result`

while preserving the existing backend contracts and authority boundaries.

## Scope

Implementation started with a read-only project API plus Desktop project navigation/overview. No execution authority is introduced.


1. Project/Mission-aware Desktop information architecture.
2. Project overview surface:
   - objective/intent;
   - project identity;
   - workspace;
   - lifecycle state;
   - active revision/version when available.
3. Plan/TaskGraph presentation:
   - phases/batches;
   - task dependencies;
   - task state;
   - active/blocked/failed/completed work.
4. Execution and verification separation:
   - execution state is not presented as verification success;
   - verification evidence/result is presented separately.
5. Provider routing/session evidence as progressive disclosure.
6. Project-aware activity/history navigation.
7. Existing resume/revision/conflict state presentation where canonical read APIs expose it.
8. Loading, empty, offline, error and cancellation states.
9. Responsive/adaptive Desktop layout using the existing design-system tokens/primitives.
10. Accessibility and keyboard/focus conventions at the new component/surface boundaries.
11. Read-only presentation models/adapters where the existing API payloads are not suitable for direct widget consumption.

## Architectural Boundary

```
Stable Backend/API Contracts
        ↓
Read-only Presentation Projection / Adapter
        ↓
Desktop Screen Models
        ↓
Design System Components
        ↓
User Interaction
```

The UI may invoke already-supported backend operations such as task submission, cancellation or workspace selection. It MUST NOT execute Tasks directly, mutate Workspace, invoke ActionExecutor, reinterpret provider output, or synthesize lifecycle/verification state.

## Non-Goals

- New ProjectExecutionLoop.
- New scheduler, Task executor, verifier or recovery engine.
- Provider filesystem access.
- Action/Workspace mutation changes.
- Reimplementation of Phase 25 intent resolution/planning/materialization/routing.
- New Project revision authority.
- Vendor/framework/domain-specific presentation logic.
- Replacing the Phase 19 design system.
- Claiming Phase 25 completion.

## Required Product Model

For a Project request, the primary navigation/context must make these concepts discoverable without forcing the user to inspect raw control-plane files:

`Mission → Project → Plan → TaskGraph → Task Execution → Verification → Result`

Task-only requests remain supported through the existing task workflow.

## Acceptance Criteria

### A. Information Architecture

- Project requests have a first-class Project/Mission context.
- Workspace remains visible as context, not as the whole Project model.
- Task History remains available but is not the only Project navigation model.
- Project Plan/TaskGraph is inspectable without executing anything.

### B. State Truth

- UI lifecycle labels are derived from canonical backend state.
- No UI-only execution state is introduced.
- Execution success and verification success are visibly distinct.
- Missing evidence is presented as missing/unknown rather than inferred success.

### C. Execution Transparency

- Current/next task and dependency context are visible where data exists.
- Provider/session routing evidence is available as secondary detail.
- Failure/cancellation/recovery/revision states are distinguishable.

### D. Interaction Safety

- UI controls map only to supported backend operations.
- No direct filesystem mutation occurs from presentation code.
- No provider output is treated as executable UI command data.
- Repeated refresh/selection cannot cause duplicate execution.

### E. Responsive / Accessibility

- Existing minimum Desktop window boundary remains valid.
- Main Project surfaces remain usable at supported desktop widths.
- Keyboard focus and semantic labels exist for primary actions/navigation.
- Loading and disabled states prevent accidental repeated submission.

### F. Validation

Required local evidence:
- focused Flutter unit/widget tests for new presentation models/components;
- relevant existing Desktop regression suite;
- `flutter analyze`;
- `flutter test`;
- real macOS Desktop run covering Project navigation and lifecycle presentation;
- `git diff --check`.

GitHub Actions is supplementary only; local developer-machine validation is authoritative.

## Bounded File Strategy

Expected implementation is limited to the Desktop presentation slice, principally under:

- `desktop/lib/main.dart` or extracted shell/screen boundaries;
- `desktop/lib/screens/`;
- `desktop/lib/services/` only for read-only API adapters required by the presentation;
- `desktop/lib/design_system/` only when a reusable presentation primitive is genuinely required;
- `desktop/test/` for focused widget/model regression;
- `docs/desktop/` and `docs/history/` for the contract/evidence.

No unrelated backend execution files should be modified unless a read-only API projection is demonstrably required by existing canonical state and can be added without changing execution authority.

## Dependency Constraints

Reuse:
- existing TaskService;
- existing WorkspaceService;
- existing Provider/metrics services;
- existing Event/Bridge services;
- existing design-system tokens/theme/components;
- canonical backend Project/Task/verification/revision state.

Do not duplicate:
- ProjectExecutionLoop;
- routing authority;
- verification authority;
- recovery/reconciliation;
- revision control;
- Workspace mutation.

## Expected Evidence Chain

`Desktop Project request → Project context visible → Plan/TaskGraph visible → execution state visible → verification/result evidence visible`

The acceptance evidence must identify the actual backend source for each displayed state.
