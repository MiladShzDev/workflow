# Phase 25.6 — Removal of Domain-specific Production Admission Dependencies

## Status

**IMPLEMENTED — LOCAL VALIDATION PENDING**

- Issue: #275
- Branch: `phase25-batch25-6-remove-domain-admission-dependency`

## Audit finding

The repository audit identified one remaining domain-specific admission dependency in:

`backend/agent/runtime/application_intent_integration.py`

The synchronous `evaluate()` path previously instantiated and consulted `DeterministicProjectWorkflowIntent`, whose allowlist required:

- Flutter;
- Android Studio;
- counter;
- project/create/run markers.

That recognizer was a compatibility-era acceptance mechanism, not the canonical Phase 25 semantic admission boundary.

The canonical asynchronous production path already performs:

`NaturalLanguageIntentResolver → Phase25IntentResolutionBoundary → CanonicalApplicationIntentAdapter → ProviderProjectPlanningAdapter`

## Implementation

Batch 25.6 removes the recognizer from the production admission decision.

- `evaluate()` now handles explicit `project:` / `mission:` compatibility only.
- Unprefixed natural-language Project admission remains on `evaluate_async()`, where provider-backed semantic resolution is canonical.
- The legacy `project_workflow` constructor input remains accepted for compatibility but is no longer consulted.
- No domain-specific recognizer is imported or instantiated by the production admission boundary.
- Added focused regression coverage proving:
  - unrelated-domain generic Project admission;
  - Flutter/counter/Android Studio content through the same generic path;
  - a failing legacy recognizer cannot block generic admission;
  - explicit `project:` compatibility remains intact.

## Boundary

`User Request → Phase25IntentResolutionBoundary → ProviderProjectPlanningAdapter → Generic Project Plan`

## Safety / non-goals

- No change to provider planning contracts.
- No change to Project materialization, routing or execution.
- No second semantic classifier or planner.
- Domain-specific content remains valid user input and acceptance data.
- The legacy recognizer implementation is not an authority for generic Project admission.

## Validation

Local validation is pending. Closure requires focused Batch 25.6 tests, Phase 25.1/25.2 regressions, compileall, diff checks and a clean working tree.
