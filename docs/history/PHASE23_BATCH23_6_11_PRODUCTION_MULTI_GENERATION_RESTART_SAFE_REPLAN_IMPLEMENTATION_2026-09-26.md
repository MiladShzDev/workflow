# Phase 23.6.11 — Production Multi-Generation Revised Execution & Restart-Safe Replan Continuation

## Status

CLOSED — implementation, local acceptance and documentation closure complete.

## Implementation head

`52794a84ce838c366fcc2ebc9f3ec4c1412bdfd1`

This is the validated implementation head before the documentation-closure commits.

## Scope delivered

Phase 23.6.11 closes the production lifecycle gap in which a process-recreated revised execution could be rehydrated but a later REPLAN could not continue from the active revised generation into the next durable revision.

The production path now establishes the following bounded composition:

`durable active Revision N → production rehydration → canonical ProjectExecutionLoop → REPLAN → existing planner → revision admission/reconciliation → durable Revision N+1 activation → canonical ProjectExecutionLoop`

The implementation remains composition-only. Existing planner, revision admission, TaskGraph reconciliation, revised-state activation, Action execution, verification, recovery and ProjectExecutionLoop authorities are reused.

## Production changes

### 1. Active durable revision is the replan source after restart

Revised resume reconstructs the current `ProjectPlan` from the durably active `ProjectExecutionModel` and active revision identity rather than reconstructing the original parent TaskGraph.

The resumed production replan handler is created for revised resumes when the existing replan planner is available, and it receives the rehydrated current plan as its source of truth.

### 2. Replan admission continues from the active generation

The production replan composition validates that its current plan matches the durable execution model and that the active revision belongs to the same project/workspace/lineage.

On REPLAN it delegates to the existing `ProjectReplanAdmissionBoundary`, passing the active durable revision as `parent_revision`. Candidate generation remains owned by the existing planner.

### 3. Revision N+1 activation remains durable and atomic at the existing boundary

The admitted candidate is reconciled against the active generation and activated through the existing `ProjectRevisedExecutionContextActivationBoundary`.

The revised execution state, model, operation binding and routing remain mutually consistent. The parent revision is not advanced unless the revised activation succeeds.

### 4. Canonical loop remains the only orchestration authority

After successful N+1 activation, control returns to the existing `ProjectExecutionLoop`.

The loop validates the new project/plan/revision/lineage/model/binding/routing identities before continuing execution. No second scheduler, executor, verifier, recovery engine or loop was introduced.

### 5. Preserved evidence and revised work semantics

Existing reconciliation semantics remain authoritative:

- unaffected COMPLETED + VERIFIED tasks are preserved;
- preserved verified tasks are not re-executed;
- modified/dependency-changed tasks follow deterministic invalidation;
- added tasks enter the normal canonical execution path;
- Action execution remains behind ActionProtocol/ActionValidator/ActionExecutor.

### 6. Stale identity and failure-closed behavior

The production composition rejects inconsistent active revision, plan, execution model, project/workspace, lineage or executable binding identities before continuing.

A failed N+1 admission/activation does not replace or mutate Revision N as the authoritative active revision.

## Acceptance coverage

Test:
`backend/tests/test_phase23_6_11_production_multi_generation_restart_acceptance.py`

The acceptance test uses real production composition rather than manually seeding a revised durable state:

1. A real first `ProjectExecutionApplicationBoundary` admits and durably activates Revision 1.
2. The actual durable Revision 1 state is read back.
3. A valid paused checkpoint is derived from that actual durable state so the next application boundary can represent process recreation without introducing a step-level checkpointing mechanism.
4. A fresh `ProjectExecutionApplicationBoundary` is constructed with a fresh process manager and planner.
5. The fresh boundary resumes using the exact Revision 1 identity and rehydrates the active revised execution context.
6. The canonical `ProjectExecutionLoop` reaches REPLAN from active Revision 1.
7. The existing planner/admission/reconciliation path creates and durably activates Revision 2.
8. The canonical loop executes newly admitted work and preserves unaffected verified work.
9. Durable Revision 2 state, model and operation binding are reloaded and checked for consistency.

The test verifies, among other invariants:

- exact Revision 1 → Revision 2 parentage and numbering;
- stable `execution_lineage_id`;
- consistent `plan_revision_id`, `plan_id`, model and operation binding;
- exactly bounded replan-attempt consumption;
- preserved COMPLETED + VERIFIED evidence;
- no re-execution of preserved verified tasks;
- canonical execution and verification of newly admitted work;
- durable post-activation state consistency.

## Validation evidence

Executed on the developer machine:

```
python -m unittest \
  tests.test_phase23_6_9_production_revised_execution_acceptance \
  tests.test_phase23_6_11_production_multi_generation_restart_acceptance

.........
----------------------------------------------------------------------
Ran 9 tests in 0.098s

OK
```

Additional validation:

```
python -m compileall agent tests
```

PASS — no compilation errors.

```
git diff main...HEAD --check
```

PASS — no whitespace errors reported.

```
git status --short
```

PASS — clean working tree.

Local developer-machine validation is authoritative. GitHub Actions is not acceptance evidence.

## Process-recreation boundary clarification

The acceptance test does not claim literal operating-system process crash recovery or step-level checkpointing.

Instead, it proves the production rehydration boundary by taking the actual durably activated Revision 1 state, creating a valid paused checkpoint representation from that durable state, constructing a fresh application boundary, and requiring that boundary to rehydrate the exact active revision before replanning.

This is the narrow evidence supported by the current architecture and remains consistent with the batch non-goal excluding step-level checkpointing.

## Architectural non-goals preserved

- no new planner;
- no new scheduler;
- no new executor;
- no new verifier;
- no new recovery engine;
- no provider failover;
- no concurrent replanning;
- no concurrent multi-task resume;
- no step-level checkpointing;
- no filesystem/artifact rollback;
- no distributed cross-store transaction semantics;
- no Desktop/API changes;
- no GitHub Actions acceptance dependency.

## Closure

Phase 23.6.11 is **CLOSED**.

The production lifecycle now supports multi-generation revised execution continuation across the validated process-recreation boundary while keeping the active durable revision authoritative and returning all execution to the canonical ProjectExecutionLoop.

Next architectural gate: perform a fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.
