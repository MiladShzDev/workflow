# Phase 23.6.8 — Production Replan Composition & Canonical Loop Wiring — IMPLEMENTATION & CLOSURE

Date: 2026-09-26
Status: CLOSED

## Objective

Close the production composition gap identified after Phase 23.6.7 by wiring the canonical `TaskReplanRequest` through the existing planner, revision admission, deterministic reconciliation, revised-state materialization, context activation and durable execution-state boundaries back into the existing `ProjectExecutionLoop`.

No second planner, scheduler, executor, verifier, recovery engine or execution loop was introduced.

## Implementation

### Durable revised execution-state persistence

The existing `ProjectExecutionStateStore` now round-trips the complete immutable active-revision metadata required by the existing admission authority:

- revision_id
- project_id
- mission_id
- workspace_id
- execution_lineage_id
- parent_revision_id
- parent_plan_id
- plan_id
- revision_number
- triggering_task_id
- triggering_request_id
- replan_attempt

The decoder preserves genuine legacy initial payloads, accepts the existing nullable `active_revision` field for initial state, and fails closed for malformed revised identity. Revised state still requires explicit revision and execution-lineage identity.

### Production composition

The production composition in `backend/agent/domain/project_replan_composition.py` provides the bounded `ProjectProductionReplanComposition` path.

It consumes the canonical `TaskReplanRequest`, binds against the current canonical execution state/model/context, delegates to the existing planner/admission authority, preserves revision/reconciliation lineage, materializes revised durable execution state, activates the revised operation/routing context, persists revised state before returning the revised execution context, and returns control to the existing `ProjectExecutionLoop`.

### Composition-root wiring

`backend/agent/runtime/project_execution_application.py` wires the production replan composition into the existing `ProjectExecutionLoop` without introducing a new execution authority.

### Failure atomicity

The canonical loop retains the parent's existing replan-attempt count until revised activation succeeds. A failed composition therefore cannot expose a parent state that falsely claims the revised attempt is active.

### Acceptance coverage

`backend/tests/test_project_replan_composition.py` covers planner delegation, durable activation ordering, evidence preservation, revised graph continuation, identity invariants, stale/duplicate protection and failure safety. Existing execution-state and revised-loop/context suites cover persistence and restart/resume invariants.

## Local Acceptance Evidence

Developer-machine validation on 2026-09-26:

- `python -m compileall agent tests` → PASS
- Focused production/revised-execution suite → **40/40 PASS**
- Relevant revision/admission/loop regression suite → **55/55 PASS**
- `git diff main...HEAD --check` → PASS
- `git status --short` → clean in the supplied final validation output

The final local output reported `Ran 40 tests ... OK` followed by `Ran 55 tests ... OK` after pulling commit `a32567b3c60b15cd6fd78361f9b19fff37331e41`.

Local developer-machine validation is the acceptance authority; GitHub Actions is not acceptance evidence.

## Acceptance Result

All required 23.6.8 local acceptance gates passed:

- production composition path: PASS
- existing planner/revision authorities: PASS
- durable revised-state activation ordering: PASS
- preserved verified evidence and revised TaskGraph execution semantics: PASS
- exact revision and execution-lineage identity: PASS
- stale/duplicate activation protection: PASS
- failure safety: PASS
- restart/resume compatibility through the existing revised execution suites: PASS
- compileall, diff-check and clean-tree gates: PASS

## Architectural Result

`Recovery/Diagnosis → TaskReplanRequest → ProjectProductionReplanComposition → existing Planner → ProjectReplanAdmissionBoundary → TaskGraph Revision Reconciliation → ProjectRevisedExecutionStateMaterializer → ProjectRevisedExecutionContextActivationBoundary → durable revised state → ProjectExecutionLoop → existing Scheduler/Routing/Execution/Verification/Recovery`

The production composition remains orchestration glue only. It does not schedule or execute project work itself.

## Closure

Phase 23.6.8 is CLOSED after implementation, local developer-machine acceptance, persistence/restart regression coverage, validation-log recording and roadmap/context/contract/changelog synchronization.

Next step: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.
