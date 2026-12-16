# Software Factory Mission Completion Admission Contract

## Purpose

Define the smallest bounded Phase 18 Batch 15 boundary between the validated finite TaskGraph E2E composition and mission-level completion eligibility.

The boundary is an evidence/admission adapter only. It does not change Mission, Project, ProjectPlan or TaskGraph state and does not become a second completion authority.

## Repository Evidence

The repository already provides:

- immutable Mission / Project / ProjectPlan / TaskGraph identity;
- `SoftwareFactoryE2ECompositionBoundary` for one Task;
- `SoftwareFactoryTaskGraphE2ECompositionBoundary` for deterministic finite TaskGraph traversal;
- one independent `SoftwareFactoryRun` per traversed Task;
- successful terminal `COMPLETION` evidence for a completed Task run.

Batch 15 closes the remaining composition gap: there was no bounded boundary proving that the complete TaskGraph result is admissible as mission-level E2E completion evidence.

## Canonical Shape

```
Mission + Project + ProjectPlan/TaskGraph
    ↓
SoftwareFactoryTaskGraphE2ECompositionResult
    ↓
SoftwareFactoryMissionCompletionAdmissionBoundary
    ↓
Mission completion eligibility evidence
```

The output is an immutable admission result. It is not a mutation of `Mission.status`.

## Admission Contract

Admission succeeds only when all of the following hold:

1. The supplied TaskGraph result is a `SoftwareFactoryTaskGraphE2ECompositionResult`.
2. Its bootstrap Mission, Project and ProjectPlan are the exact supplied identity objects.
3. The ProjectPlan TaskGraph is the same canonical graph carried by the bootstrap result.
4. TaskGraph mission/project identities match the supplied Mission and Project.
5. Every TaskGraph task appears exactly once in the traversed task results.
6. `completed_task_ids` equals the complete TaskGraph task-id set.
7. No `stopped_task_id` or `stop_reason` is present.
8. Every task result uses the same Mission, Project and ProjectPlan identity envelope.
9. Every task run has terminal status `COMPLETED`.
10. Every task run ends with one successful `COMPLETION` stage whose task identity matches that task.

Any mismatch is rejected fail-closed.

## Failure Semantics

The boundary rejects:

- partial TaskGraph traversal;
- terminal failed/blocked/cancelled task evidence;
- recoverable verification/recovery stop evidence;
- missing Task results;
- duplicate Task results;
- non-completed terminal task runs;
- identity substitution across Mission, Project, ProjectPlan or TaskGraph;
- completion evidence whose final stage is not successful `COMPLETION`.

No failure is converted into a retry, recovery restart, replan or alternate execution.

## Authority and Mutation Rules

The boundary MUST:

- consume existing immutable TaskGraph E2E evidence;
- preserve canonical identity;
- validate the complete finite result;
- return immutable evidence.

The boundary MUST NOT:

- mutate `Mission.status`, `Project.status`, Task status or TaskGraph;
- append another `COMPLETION` stage;
- execute Tasks;
- schedule Tasks;
- retry or restart Tasks;
- execute recovery intent;
- persist mission state;
- introduce a Mission executor;
- introduce a second completion authority.

The existing per-task `SoftwareFactoryCompletionBoundary` remains responsible for producing each Task's canonical `COMPLETION` stage. Batch 15 only admits the already-completed finite graph as mission-level evidence.

## Empty Graph

An empty TaskGraph is already invalid under the canonical TaskGraph contract. Batch 15 therefore does not define an empty-mission completion case.

## Acceptance Gate

Batch 15 is admitted only as a thin immutable validation adapter. If mission-level completion requires mutating lifecycle state, persistence, scheduling or a new execution authority, that work belongs to a separate contract and is not part of Batch 15.

## Focused Validation

The Batch 15 tests prove at minimum:

1. a fully completed two-task dependency graph is admitted;
2. a partial graph is rejected;
3. a stopped graph is rejected;
4. Mission identity substitution is rejected;
5. ProjectPlan identity substitution is rejected;
6. non-completed terminal task evidence is rejected;
7. admission does not mutate the domain objects.

## Explicit Non-Goals

- Mission status mutation
- Project lifecycle mutation
- Task status mutation
- scheduler
- parallel execution
- retry engine
- recovery restart
- replan execution
- persistence
- new executor
- new completion authority
