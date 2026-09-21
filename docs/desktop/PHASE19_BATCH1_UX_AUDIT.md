# Phase 19 — Batch 1 UX Audit and Information Architecture

## Status

**Batch 1 — UX Audit + Information Architecture — Defined and completed as a documentation/research slice.**

No backend execution semantics, provider authority, Workspace authority, Action authority, persistence model, routing, verification/recovery authority, or API contract was changed by this batch.

## Architectural boundary

Phase 19 uses the following presentation boundary:

Stable Backend/API Contracts → Desktop Presentation → Design System / App Shell / Screen Models → User Interaction

The Desktop UI may consume and present existing lifecycle/domain information, but it must not redefine lifecycle semantics or acquire execution authority.

## Audit scope

The audit covered the current Desktop application structure and the principal product concepts already implemented by the backend:

- Agent Shell / navigation
- Home / task submission
- Project and Workspace
- Task / TaskGraph execution
- Task History / Execution Viewer
- Provider / session visibility
- Metrics
- Workspace Explorer
- WebView provider runtime
- task submission/cancellation and workspace selection flows
- current responsive behavior and shared visual patterns

## Current-state findings

### P0 — Architectural presentation gap

The backend has first-class Mission, Project, ProjectPlan, TaskGraph, Task, Provider, Verification, Recovery, Artifact and Completion concepts, while the Desktop experience is primarily organized around tasks, workspaces, providers and execution views.

**Impact:** the UI does not yet expose the product's actual mental model as a coherent hierarchy.

**Direction:** make Mission → Project → TaskGraph/Task → Execution → Verification/Result the primary product information architecture while preserving the existing backend authorities.

### P0 — No product-wide design system boundary

Visual decisions are distributed across screen-level composition and inline Flutter styling. Typography, spacing, radii, surfaces, borders, semantic states and control behavior are not yet governed by one reusable design-system layer.

**Impact:** visual drift and repeated styling logic are likely as additional screens are added.

**Direction:** introduce centralized design tokens/theme primitives before broad screen redesign.

### P1 — Lifecycle state presentation is incomplete as a product model

The backend now distinguishes meaningful execution outcomes including queued/running/waiting/blocked/failed/cancelled/recovery/completed and verification/result evidence. The Desktop needs a consistent presentation vocabulary for these states.

**Direction:** define semantic UI state mappings from existing backend contracts. The UI must not invent new execution states.

### P1 — App shell and screen composition are too monolithic

desktop/lib/main.dart currently carries substantial application state, navigation, task/workspace interactions and visual composition.

**Impact:** design-system adoption and independent screen evolution will become increasingly expensive.

**Direction:** Phase 19 should progressively move composition into reusable app-shell, screen-model and component boundaries without introducing a second business/execution authority.

### P1 — Responsive behavior is tactical

Current width checks and layout adjustments prevent some overflow cases, but there is no explicit product-wide adaptive layout model.

**Direction:** define supported desktop width classes and adaptive composition rules rather than accumulating local pixel fixes.

### P1 — Autonomous workflow transparency is fragmented

The current surfaces expose execution information, but there is not yet one coherent journey showing what the user asked, what is active, what is waiting/blocked, provider availability/failover information, verification/recovery progress, and the final artifact/result.

**Direction:** establish a single workflow narrative across Mission, Project, TaskGraph, execution, verification and result surfaces.

### P2 — Accessibility and interaction conventions are not yet centralized

Keyboard traversal, focus treatment, semantic controls, loading/disabled feedback and reduced-motion behavior need a shared product convention rather than screen-by-screen decisions.

**Direction:** encode accessibility and interaction rules into reusable primitives and test them at component/surface level.

### P2 — Settings/provider/workspace surfaces need stronger information hierarchy

Provider and workspace information is useful but currently competes with execution/task concerns.

**Direction:** separate primary workflow context from secondary diagnostics/configuration while keeping detailed observability available.

## Target information architecture

The target IA is:

MYAGENT App Shell
├── Home
│   └── Start / resume Mission
├── Missions
│   └── Mission
│       └── Project
│           ├── Overview
│           ├── Task Graph
│           │   └── Task
│           │       └── Execution / lifecycle
│           ├── Workspace
│           └── Result / Artifact
├── Activity
│   ├── Task History
│   └── Execution Detail
├── Providers
│   └── Provider/session visibility
└── Settings
    └── Product / provider / desktop configuration

This is a presentation model only. It does not create new backend relationships or execution authority.

## Workflow presentation model

The primary workflow should answer, in order:

1. **Intent** — What did the user ask MYAGENT to accomplish?
2. **Context** — Which Mission/Project/Workspace is active?
3. **Plan** — What TaskGraph/Task work is currently relevant?
4. **Execution** — What is running now?
5. **State** — Is it running, waiting, blocked, failed, cancelled, recovering or completed according to the backend contract?
6. **Evidence** — What verification/recovery evidence is relevant?
7. **Result** — What artifact/result was actually produced?

Implementation must consume existing contracts and must not synthesize execution outcomes.

## Design principles established for Phase 19

1. **State truth over visual convenience** — UI reflects backend state.
2. **One product language** — tokens and primitives are shared across all surfaces.
3. **Context before detail** — users see Mission/Project/Task context before low-level telemetry.
4. **Progressive disclosure** — detailed provider/runtime evidence remains available without dominating the primary workflow.
5. **Control without authority leakage** — UI can request supported actions but never executes Workspace/provider operations itself.
6. **Adaptive composition** — layout changes structurally with available space.
7. **Accessibility by default** — focus, keyboard, semantics and feedback are component properties.
8. **Distinctive, not derivative** — research informs patterns but MYAGENT retains its own product language.

## Focused research findings

The research pass examined current agent UX guidance and mature desktop/developer-tool patterns.

- Microsoft’s agent design guidance emphasizes human control, lifecycle design, accessibility and transparency as foundations for trustworthy agent experiences.
- Visual Studio Code uses a stable workbench model with primary/secondary sidebars, a dominant work area and persistent status context; it also supports adjustable layout density and customizable views. This supports treating MYAGENT's app shell as a reusable layout system rather than a collection of unrelated screens.
- Apple’s macOS guidance emphasizes adaptive split views, clear pane navigation and dedicated panels/settings for supplementary controls.
- Current agent UX research repeatedly emphasizes task framing, plan/progress visibility, clear distinction between thinking and doing, recovery/error visibility and user control.

External research is advisory only. MYAGENT's existing backend contracts and architectural decisions remain authoritative.

## Batch 1 acceptance criteria

- [x] Real Desktop structure and principal user journeys inspected.
- [x] Product concepts mapped to current presentation surfaces.
- [x] Prioritized UX/presentation gaps identified.
- [x] Target information architecture defined without changing backend semantics.
- [x] Phase 19 presentation boundary explicitly established.
- [x] Focused contemporary agent/desktop UX research completed.
- [x] Batch 2 dependencies identified: design tokens, theme, reusable primitives and lifecycle presentation vocabulary.

## Next bounded batch

**Batch 2 — Design System Foundation**

Scope:
- design tokens
- typography
- spacing/grid
- semantic color roles
- surfaces/borders/radii/elevation
- shared control and feedback states
- theme foundation
- reusable Flutter primitives
- lifecycle presentation vocabulary mapped to existing backend states

Non-goals:
- backend lifecycle changes
- provider/routing changes
- Workspace mutation changes
- Action pipeline changes
- persistence redesign
- broad screen redesign before the foundation is established
