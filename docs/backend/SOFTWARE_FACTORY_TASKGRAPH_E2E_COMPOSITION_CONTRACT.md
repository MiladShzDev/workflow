# Software Factory TaskGraph E2E Composition Contract

## Purpose

Define the smallest bounded Phase 18 Batch 13 composition boundary that lifts the already-validated one-task E2E slice to a finite TaskGraph without introducing a scheduler, autonomous loop, parallel execution engine, retry loop, or second execution authority.

## Repository Evidence

The current repository provides:
- TaskGraph.ready_task_ids(...) for dependency-aware admission;
- TaskGraph.dependencies_of(...) for dependency inspection;
- TaskGraph.topological_order() for deterministic finite ordering;
- TaskGraph.max_parallelism as a graph constraint;
- SoftwareFactoryE2ECompositionBoundary.run_task(...) as the existing one-task E2E composition boundary;
- SoftwareFactoryRun with a globally non-repeating canonical stage sequence.

The last point is an architectural constraint: a single SoftwareFactoryRun cannot append ROUTING → PROVIDER_EXECUTION → ... → COMPLETION once for Task A and then repeat those stages for Task B. Batch 13 therefore MUST NOT model a multi-task run by repeating stages inside one SoftwareFactoryRun.

## Canonical Batch 13 Shape

Mission + Project + ProjectPlan/TaskGraph
→ SoftwareFactoryBootstrapBoundary
→ TaskGraph dependency admission / deterministic order
→ SoftwareFactoryE2ECompositionBoundary.run_task(task=A)
→ task result A
→ dependency admission for next ready task
→ SoftwareFactoryE2ECompositionBoundary.run_task(task=B)
→ ...

The Batch 13 result is a TaskGraph-level composition envelope containing:
1. one canonical bootstrap result for Mission/Project/TaskGraph identity;
2. an ordered immutable collection of per-task SoftwareFactoryE2ECompositionResult values;
3. the completed task-id set / terminal stopping reason required to explain why traversal stopped.

Each per-task result retains its own SoftwareFactoryRun. The TaskGraph-level envelope is therefore a composition of bounded task runs, not a new global stage sequence.

## Dependency Semantics

For each next task:
1. the task MUST belong to the bootstrapped TaskGraph;
2. all declared dependencies MUST be present in the completed-task set;
3. task admission MUST follow TaskGraph.topological_order() or equivalent deterministic ordering derived from the existing TaskGraph API;
4. a task is completed only after its one-task E2E result reaches terminal COMPLETED;
5. a terminal failed/blocked/cancelled task stops the Batch 13 composition;
6. a recoverable verification path that reaches RECOVERY also stops the composition.

Batch 13 MUST NOT reinterpret task status or mutate the TaskGraph to manufacture readiness.

## Execution Semantics

Batch 13 is a finite sequential composition boundary.

It MUST:
- invoke the existing one-task E2E boundary exactly once per admitted task;
- pass the real TaskGraph task and existing dependency/input objects through;
- preserve task identity and project/mission identity;
- stop on the first non-success terminal task result;
- return immutable evidence describing the tasks actually traversed.

It MUST NOT:
- create a scheduler;
- create a daemon or polling loop;
- create an autonomous/infinite loop;
- add parallel worker orchestration;
- add retry/restart semantics;
- automatically execute recovery intent;
- add provider-selection or provider-execution authority;
- add Action execution authority;
- add lifecycle, verification, diagnosis, recovery, artifact, or completion authority;
- mutate TaskGraph, ProjectPlan, Task, or Workspace state for orchestration purposes;
- add persistence authority.

## max_parallelism Boundary

TaskGraph.max_parallelism is an existing graph constraint, but Batch 13 MUST NOT turn it into a parallel execution scheduler.

The initial Batch 13 slice is intentionally sequential. It may validate that the graph is structurally valid and deterministic, but it does not promise parallel execution merely because max_parallelism > 1.

Any future parallel execution scope requires a separate contract and explicit architectural inspection.

## Failure and Recovery

Successful task: ... → ARTIFACT → COMPLETION

Terminal task failure: ... → terminal failed/blocked/cancelled stage

Recoverable verification: ... → VERIFICATION(recoverable) → Diagnosis → RECOVERY → STOP

Batch 13 MUST NOT restart the recovered task and MUST NOT continue to unrelated downstream tasks after a recovery stop.

## Result Invariants

A valid Batch 13 result MUST prove:
- exactly one bootstrap identity envelope;
- every traversed task belongs to the same canonical TaskGraph;
- task results are in deterministic traversal order;
- every task after the first has all dependencies in the completed-task set;
- no task result is repeated;
- no task result is present after a stopping terminal result;
- every task result is a valid existing SoftwareFactoryE2ECompositionResult;
- no repeated stages are forced into any individual SoftwareFactoryRun;
- the composition contains no hidden retry/restart behavior.

## Acceptance Gate

Implementation may proceed only if the real constructor/input contracts allow the TaskGraph-level adapter to call the existing one-task boundary without:
- changing one-task E2E semantics;
- duplicating any existing authority;
- introducing synthetic task/domain objects;
- mutating TaskGraph/ProjectPlan;
- introducing scheduler/parallel/retry semantics;
- weakening dependency validation;
- weakening terminal/recovery stop semantics.

If these conditions cannot be met with a thin adapter, Batch 13 MUST stop at the contract and the architecture must be re-evaluated before production implementation.

## Explicit Non-Goals

- scheduler
- parallel execution engine
- worker pool
- autonomous loop
- polling/daemon
- retry engine
- automatic recovery restart
- provider routing/execution implementation
- Action execution implementation
- lifecycle/verification/diagnosis/recovery implementation
- artifact/completion implementation
- persistence
- TaskGraph mutation
- ProjectPlan mutation
- Workspace orchestration authority

## Proposed Focused Validation

The implementation, if admitted by the acceptance gate, should prove at minimum:
1. a two-task dependency chain executes in deterministic order;
2. independent tasks are still traversed deterministically without claiming parallelism;
3. an unmet dependency cannot be admitted;
4. a terminal task failure stops traversal before downstream tasks;
5. recoverable verification stops after RECOVERY without restarting the task;
6. each task retains its own non-repeating SoftwareFactoryRun stage sequence;
7. task identity and graph identity mismatches are rejected.