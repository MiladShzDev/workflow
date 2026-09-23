# Phase 20 — Full Application Validation & Product Acceptance

## Status

**CURRENT — validation / gap-discovery phase**

Phase 20 validates the real product after the Phase 19 Intelligence & Autonomous Product Orchestration work. Validation has now identified an architectural product-construction gap that is broader than a bounded defect fix.

## Canonical acceptance path

Application Startup → Intent Intake → Intelligence → Mission / Project / ProjectPlan / TaskGraph → Project Workspace → Architecture / Technology Plan → Phase / Batch / Task State → Scheduling → Capability Routing → Local Intelligence / External Provider → Task → Executable Operation → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace → Verification / Computer Use → Diagnosis / Recovery / Replan → Verified Project Completion

## Acceptance batches

1. Application Startup & Infrastructure
2. Intent Intake & Intelligence Runtime
3. Mission / Project / TaskGraph lifecycle
4. Provider / WebView / Bridge
5. Task scheduling and lifecycle
6. Software Factory end-to-end
7. Computer Use / IDE end-to-end
8. Workspace / Artifact / Verification
9. Failure / Recovery / Replan / Negative Paths
10. Full Real Product Acceptance

## Current Batch 2 finding

Slices 2.1 and 2.2 are merged and locally validated.

Slice 2.3 established a proposal-to-Software-Factory application handoff but its real macOS Flutter/Android Studio probe failed. The production path reached a project execution task, but task execution was effectively delegated to a provider prompt. The provider reported that the required local project-bootstrap action was not available in its session.

This is treated as evidence of a missing **Task → Executable Operation Binding** and related project execution-state/workspace integration, not as evidence that the existing TaskGraph or Software Factory primitives should be replaced.

PR #207 remains unmerged and is superseded by the Phase 21 architectural implementation plan.

## Validation-first rule

Phase 20 defects may be fixed by bounded implementation only when the fix remains within existing architecture. When validation reveals a cross-cutting architectural gap, the gap is recorded and handed off to the next implementation phase rather than concealed as a local validation patch.

## Exit criteria

Phase 20 closes only after:
- its supported validation scope has reproducible evidence;
- successful and negative/recovery paths are recorded;
- unresolved architectural gaps are explicitly handed off;
- no incomplete execution seam is accepted as full product construction.

Phase 21 — Autonomous Project Execution & Product Construction — is the next implementation phase for the identified gap.
