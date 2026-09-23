# Project Execution Loop Contract

## Purpose

`ProjectExecutionLoop` is the bounded orchestration seam that composes the existing project execution contracts into one deterministic task lifecycle.

## Inputs

The loop requires:

- `ProjectExecutionModel`;
- project `workspace_id`;
- exact `ProjectExecutableOperationBinding`;
- exact `ProjectTaskRoutingRequirements`;
- `ProjectExecutionStateStore`;
- provider registry, capability profiles, health and quota state;
- injected `ProjectTaskExecutor`;
- injected `ProjectTaskVerifier`;
- non-empty request-id prefix.

The loop rejects model/binding/routing/state identity mismatches.

## Lifecycle

For each scheduler-selected Task:

1. persist the Task as `RUNNING`;
2. resolve its typed executable operation;
3. route the Task through `ProjectTaskCapabilityRoutingBoundary`;
4. fail closed on routing errors or non-routable results;
5. invoke the injected executor;
6. fail closed on executor exceptions or non-terminal-success execution results;
7. invoke the injected verifier;
8. fail closed on verifier exceptions or non-verified results;
9. persist the Task as completed and verified;
10. continue through the canonical deterministic scheduler.

When the scheduler completes, the project state is terminal `COMPLETED` with verification `VERIFIED`.

## State Persistence

State is persisted after every meaningful transition. A successfully completed task is persisted as `PAUSED` between scheduler tasks because the current Phase 21.5 state contract permits only one active task and requires `RUNNING` to identify an active task.

A new run currently requires an `INITIALIZED` project state. Resume/recovery/replan behavior is deliberately deferred to Batch 21.9.

## Concurrency Boundary

The loop requires canonical `TaskGraph.max_parallelism == 1`.

This is intentional. Phase 21.5 persistent state currently models at most one active task. The loop must fail closed rather than create a state representation that cannot accurately describe multiple concurrent tasks.

## Authority Boundary

The loop does not:

- interpret provider text as executable instructions;
- construct or execute `ActionRequest` directly;
- mutate Workspace directly;
- execute provider-specific behavior directly;
- implement retry, recovery or replan;
- replace the canonical scheduler, router or persistent state contracts.

Concrete execution and verification behavior remains injected.

## Terminal Failure Semantics

Routing, execution and verification failures are persisted as project/task failure or blocked states. Downstream scheduler work is not executed after a terminal task failure/block.

## Validation

The Batch 21.8 acceptance suite covers dependency ordering, operation/routing identity, successful execution and verification, execution failure, verification failure, routing blocking, concurrency-state rejection and runtime-checkable executor/verifier protocols.
