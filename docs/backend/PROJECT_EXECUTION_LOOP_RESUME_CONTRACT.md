# Phase 23.5 — Resumable Project Execution Loop Composition Contract

## Scope
Batch 23.5 closes the remaining orchestration gap between the durable restart/resume boundaries of Phase 23.1–23.4 and the canonical ProjectExecutionLoop.

Phase 23.4 can durably resume one bounded lifecycle operation, but the canonical project execution loop currently requires a fresh INITIALIZED ProjectExecutionState and does not compose durable restart/resume with its scheduler, task routing, task execution, verification, recovery and terminal completion semantics.

This batch composes the existing durable resume path with the existing ProjectExecutionLoop without creating a second scheduler, executor, verifier, recovery engine or persistence authority.

## Repository Evidence
- ProjectExecutionStateStore remains the durable task/project execution-state authority.
- ProjectLifecycleCheckpointStore remains the lifecycle-operation checkpoint authority.
- ProjectLifecycleExecutor remains the bounded BUILD / TEST / LINT / FORMAT execution authority.
- ProjectExecutionRestartResumeComposer remains the validated restart/resume composition boundary.
- ProjectExecutionLoop remains the canonical scheduler → routing → task execution → verification → recovery/replan → terminal-state orchestration boundary.
- ProjectExecutionLoop.run() currently requires ProjectExecutionStatus.INITIALIZED.
- ProjectExecutionLoop already owns canonical task-level verification and can admit COMPLETED + VERIFIED through its existing state/verification semantics.

## Problem
Durable lifecycle recovery and canonical project orchestration are not yet one composition. A restarted project must not require fresh initialization merely because the process restarted, and lifecycle resume must not bypass the canonical task scheduler, routing, verification, recovery or terminal admission.

## Decision
Introduce a narrow resumable ProjectExecutionLoop composition boundary that:
1. loads and validates existing durable ProjectExecutionState;
2. distinguishes fresh INITIALIZED execution from resumable PAUSED execution;
3. uses the Phase 23.3/23.4 restart/resume composition for paused lifecycle recovery;
4. preserves explicit task identity and lifecycle operation identity;
5. delegates bounded lifecycle execution only to the existing ProjectLifecycleExecutor;
6. returns resumed execution to the existing canonical task-level verification and terminal-state admission path;
7. preserves deterministic scheduler ordering and max_parallelism=1;
8. persists meaningful transitions through ProjectExecutionStateStore;
9. preserves lifecycle checkpoint ownership and cleanup semantics;
10. fails closed on state, checkpoint, model, task, operation or verification inconsistencies.

## Resume Bridge Contract
The repository does not currently have a direct dependency from ProjectExecutionLoop to ProjectLifecycleExecutor. Therefore the resume composition must use an explicit, non-authoritative bridge rather than inference or a second execution path.

The bridge input is immutable and must explicitly bind:
- selected task_id;
- lifecycle operation;
- operation_id;
- resume token;
- project/workspace identity;
- current ProjectExecutionModel/task coverage.

The bridge must validate the selected task against the durable execution state and the canonical TaskGraph readiness order. It must not infer lifecycle operation from task ordering, checkpoint step index, operation kind, or task title.

The bridge may adapt the existing ProjectLifecycleExecutor result into the existing ProjectTaskExecutor contract solely so the canonical ProjectExecutionLoop can perform its existing task verification and recovery handling. This adapter is not a new execution authority: actual bounded process execution remains exclusively owned by ProjectLifecycleExecutor → ActionExecutor → ProcessAction → ProcessManager.

For resumed execution, the canonical loop must treat already COMPLETED+VERIFIED durable tasks as already admitted and avoid re-executing them, while preserving the same deterministic scheduler and TaskGraph. The explicitly bound resume task must be the next canonical runnable task; otherwise resume fails closed.

The bridge must persist/validate RUNNING before resumed process execution through the Phase 23.4 restart/resume boundary. A lifecycle cancellation must return the project to the durable PAUSED state and retain its lifecycle checkpoint; it must not be converted into an unrelated retry that loses resumability.

## Required Semantics
Fresh INITIALIZED execution continues through the existing ProjectExecutionLoop unchanged.

Persisted PAUSED execution may resume only when project/workspace/plan/task coverage matches the current model, a matching PAUSED lifecycle checkpoint exists, checkpoint and operation identities match exactly, the explicit resume bridge binding is valid, the selected task is the next canonical runnable task, and RUNNING execution state is durably persisted before process execution.

No task may be inferred from checkpoint step index, task ordering or arbitrary READY/PENDING selection.

A lifecycle PAUSED result remains resumable. A terminal lifecycle failure enters the existing task/project failure or recovery semantics. A successful bounded lifecycle operation is execution evidence only and must re-enter the existing verification boundary before task or project completion is admitted.

The existing verifier remains authoritative for task verification. Existing recovery/replan components remain authoritative for retry/recovery decisions.

COMPLETED may be persisted only when existing invariants are satisfied: every task completed, every completed task verified, and project verification VERIFIED.

## Persistence and Identity
Required ordering: durable PAUSED state + checkpoint → restart recovery validation → durable RUNNING state → resumed bounded execution → verification/recovery/terminal admission → durable post-step state.

This batch does not claim a cross-file transaction between execution-state and checkpoint stores. Required persistence failures fail closed.

Exact identity must remain stable for project_id, workspace_id, plan_id, task coverage, selected task_id, lifecycle operation, operation_id, resume token and verification identity.

## Concurrency
The existing TaskGraph.max_parallelism == 1 constraint remains unchanged. No multi-task concurrent resume is introduced.

## Acceptance Path
canonical execution → durable RUNNING task → real interruption/cancellation → durable PAUSED execution state + PAUSED lifecycle checkpoint → process restart → validated Phase 23.3/23.4 recovery → explicit resume bridge binding → canonical next-task validation → durable RUNNING → existing ProjectLifecycleExecutor.resume() → existing task verification → existing recovery/replan boundary when applicable → durable terminal state → COMPLETED + VERIFIED only when existing invariants admit it.

Acceptance must demonstrate both fresh INITIALIZED execution and persisted PAUSED execution, with the latter resuming without reinitialization.

Minimum evidence:
- valid paused-state resume;
- missing/corrupt/mismatched durable state and checkpoint fail closed;
- explicit task mismatch fails before execution;
- RUNNING persists before resumed execution;
- cancellation remains resumable;
- successful resumed execution reaches existing verification;
- verification success can admit existing COMPLETED + VERIFIED;
- verification failure enters existing recovery semantics;
- terminal failure does not leave stale RUNNING;
- identity remains exact across restart;
- fresh execution regression remains green.

## Explicit Non-Goals
- step-level process checkpointing;
- byte/offset process continuation;
- stdout/stderr reconstruction;
- filesystem/artifact reconciliation;
- autonomous retry beyond the existing recovery policy;
- planner replan execution;
- provider failover;
- concurrent resume;
- TaskGraph redesign;
- changing the scheduler into a second scheduling authority;
- new verification engine;
- new scheduler;
- new recovery engine;
- new Action/Process authority;
- Desktop UI;
- /api/v1/task changes;
- cross-file transaction guarantees;
- GitHub Actions as acceptance evidence.

## Authority Boundary
ProjectExecutionLoop remains the orchestration authority. Existing scheduler, routing, task executor, verifier, recovery/replan and persistence authorities remain unchanged. Durable resume delegates bounded execution to ProjectLifecycleExecutor, which continues through ActionExecutor → ProcessAction → ProcessManager.

No second authority may be introduced.