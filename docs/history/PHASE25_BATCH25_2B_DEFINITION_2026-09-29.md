# Phase 25.2B — Provider Planner Production Composition

## Status

**CLOSED — LOCALLY VALIDATED**

## Parent

Phase 25 — Generic Autonomous Project Orchestration

## Parent Batch

Batch 25.2 — Provider-backed Generic Project Planning

## Issue

#265

## Objective

Wire the already-validated Batch 25.2A provider planning boundary into the real generic PROJECT production-admission path without creating a second planning, materialization, execution, routing, or mutation authority.

## Canonical boundary

`Canonical PROJECT Intent → Canonical Planning Request → ProviderProjectPlanningAdapter → Deterministic Normalization/Validation → Validated ProjectPlan`

## Required behavior

1. Generic PROJECT requests admitted by the Phase 25.1 boundary must use `ProviderProjectPlanningAdapter` for Project planning.
2. The adapter must receive canonical request identity, project/workspace identity, mission objective/acceptance constraints and bounded planning limits.
3. Provider output remains untrusted semantic data and must cross the existing deterministic validation/materialization seams.
4. The validated plan returned to the application boundary must retain the canonical project identity and request correlation.
5. TASK, CHAT, QUESTION and AMBIGUOUS requests must retain their current admission behavior.
6. Explicit `project:` and `mission:` compatibility must remain intact.
7. Planning must remain non-mutating: no Workspace write, Project persistence, scheduler start, Task execution, provider execution session, or ActionExecutor invocation.
8. The legacy domain-specific Flutter/counter recognizer is not removed here; that is Batch 25.6.

## Acceptance

- Production generic PROJECT composition reaches the provider planning adapter.
- Provider planning failure fails closed.
- Malformed/unsupported provider planning responses fail closed.
- At least two unrelated generic domains can produce validated plans through the production composition seam.
- Existing Phase 25.1 intent regressions remain green.
- Explicit Project/Mission compatibility remains green.
- Planning produces no Workspace or execution side effect.
- No duplicate planning/execution/mutation authority is introduced.

## Non-goals

- Durable Project materialization (25.3).
- Capability/modality routing integration (25.4).
- Generic ProjectExecutionLoop composition (25.5).
- Removal/isolation of domain-specific recognizers (25.6).
- Desktop E2E (25.7).


## Implementation checkpoint — 2026-09-29

The production composition slice is now implemented on the Batch 25.2B branch.

Implemented boundary:

`Canonical PROJECT Intent → Canonical ProjectPlanRequest → ProviderProjectPlanningAdapter → ValidatedProviderProjectPlan → existing TaskRunner Project path`

The generic natural-language PROJECT path no longer invokes the deterministic local Intelligence runtime for planning. The existing deterministic local Intelligence path remains available for explicit legacy `mission:` / `project:` compatibility and the later Batch 25.6 recognizer-removal work.

The composition remains planning-only. Durable Project materialization, routing integration, execution composition and legacy domain-recognizer removal remain outside this batch.

Local validation has not yet been claimed; developer-machine validation is the next acceptance step.


## Closure Evidence — 2026-09-29

Batch 25.2B is closed after developer-machine validation of the production composition and its Phase 25.1 regressions.

### Local validation command

```bash
python -m unittest \
  tests.test_provider_project_planning \
  tests.test_phase25_batch25_1_intent_resolution \
  tests.test_natural_language_intent_resolver \
  tests.test_application_intent_integration

python -m compileall agent tests

git diff --check
git diff main...HEAD --check

git status --short
```

### Result

- **50/50 tests PASS**
- `compileall`: PASS
- `git diff --check`: PASS
- `git diff main...HEAD --check`: PASS
- `git status --short`: clean (no output)

The two initial compatibility-test failures were caused by tests using the production planner default and therefore depending on the connected-provider registry. The tests were corrected to inject deterministic provider-planning transports; production generic PROJECT composition remains provider-backed.

### Closure conclusion

The production generic PROJECT path is provider-planner composed, fail-closed on planning failure, and remains planning-only. Existing Phase 25.1 intent-resolution coverage remains green. Durable materialization, routing integration, generic execution composition, recognizer removal, and Desktop E2E remain later bounded batches.
