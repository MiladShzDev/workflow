# Phase 19 Batch 5 — Autonomous Task Scheduling & Orchestration Contract

## Scope

This contract introduces the bounded scheduling boundary between the canonical TaskGraph and task execution.

The scheduler is responsible for:
- dependency-aware task admission;
- deterministic ready-task ordering;
- bounded parallelism using TaskGraph.max_parallelism;
- task lifecycle stop semantics for failed, blocked, or cancelled outcomes;
- cancellation propagation through the injected dispatcher boundary.

The scheduler is **not** responsible for:
- Intelligence reasoning or intent interpretation;
- provider selection, credentials, or provider routing;
- Workspace/filesystem mutation;
- ActionProtocol validation or ActionExecutor execution;
- persistence;
- unbounded autonomous retry or replanning.

## Contracts

### TaskScheduler

TaskScheduler.run(graph, dispatcher) accepts a canonical immutable TaskGraph and an injected TaskDispatcher.

The scheduler validates:
- the graph is a TaskGraph;
- the dispatcher implements the dispatcher contract;
- all initial graph tasks are PENDING or READY.

### TaskDispatcher

TaskDispatcher.dispatch(task) owns concrete task execution and returns a TaskExecutionOutcome.

The scheduler verifies that the returned task_id is exactly the dispatched task identity.

### Scheduling semantics

1. TaskGraph.ready_task_ids() remains authoritative for dependency readiness.
2. Ready tasks are consumed in canonical graph order.
3. At most TaskGraph.max_parallelism tasks are dispatched per wave.
4. A dependency is released only after its predecessor returns TaskStatus.COMPLETED.
5. A FAILED, BLOCKED, or CANCELLED outcome stops the schedule; downstream tasks are not dispatched.
6. Scheduler cancellation propagates through the async dispatcher call boundary.
7. The scheduler never mutates the TaskGraph.

## Failure model

Malformed dispatcher output, task identity substitution, invalid graph/task state, and invalid outcome values fail closed with ValueError.

No scheduler result is treated as successful unless every graph task was dispatched exactly once and every task returned COMPLETED.

## Composition root

AgentContainer.task_scheduler exposes the deterministic scheduler implementation. No execution provider or Workspace dependency is injected into the scheduler itself.

## Validation

Direct tests are defined in backend/tests/test_task_scheduler.py.

Local validation is required before the batch is accepted or merged. GitHub Actions is not the acceptance authority.