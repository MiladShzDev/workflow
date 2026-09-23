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
6. enter the bounded Verification → Diagnosis → Recovery/Replan boundary on execution failure/blocking;
7. invoke the injected verifier after successful execution;
8. enter the bounded Verification → Diagnosis → Recovery/Replan boundary on verification failure/blocking;
9. on `RETRY`, persist the updated recovery budget and re-enter the same Task execution boundary;
10. on `REPLAN`, emit the existing immutable `TaskReplanRequest` through `RecoveryIntegrationBoundary`; this batch does not execute planner replan;
11. on terminal `FAILED`/`BLOCKED`, persist the outcome and stop downstream scheduler work;
12. on verified success, persist the Task as completed and verified;
13. continue through the canonical deterministic scheduler.

The recovery loop remains bounded by the existing `RecoveryPolicy` and persists recovery/replan counters in `ProjectExecutionState`.

When the scheduler completes, the project state is terminal `COMPLETED` with verification `VERIFIED`.

## State Persistence

State is persisted after every meaningful transition. A successfully completed task is persisted as `PAUSED` between scheduler tasks because the current Phase 21.5 state contract permits only one active task and requires `RUNNING` to identify an active task.

A new run currently requires an `INITIALIZED` project state. Recovery/replan is now bounded through the Phase 21.9 recovery boundary; full planner replan execution remains outside this loop.

## Concurrency Boundary

The loop requires canonical `TaskGraph.max_parallelism == 1`.

This is intentional. Phase 21.5 persistent state currently models at most one active task. The loop must fail closed rather than create a state representation that cannot accurately describe multiple concurrent tasks.

## Authority Boundary

The loop does not:

- interpret provider text as executable instructions;
- construct or execute `ActionRequest` directly;
- mutate Workspace directly;
- execute provider-specific behavior directly;
- implement an independent retry/recovery policy;
- execute planner replan directly;
- replace the canonical scheduler, router or persistent state contracts.

Concrete execution and verification behavior remains injected.

## Terminal Failure Semantics

Routing failures and non-routable results enter the existing diagnosis/recovery boundary. Execution and verification failures may consume bounded retry budget. Once recovery/retry budget is exhausted, the existing recovery manager may emit `REPLAN`; this batch records the replan intent and counters but does not execute the replan. Terminal `BLOCKED` or `FAILED` outcomes are persisted and downstream scheduler work is not executed.

## Validation

Batch 21.9 acceptance validation covers execution-failure retry followed by success, verification-failure retry followed by success, recovery-budget exhaustion with replan intent emission, persistence of recovery/replan counters, terminal failure after bounded recovery/replan, and routing/executable-operation/execution-state regression coverage.

Local developer validation is the acceptance authority.
