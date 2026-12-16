# Phase 23.6.11 — Production Multi-Generation Revised Execution & Restart-Safe Replan Continuation

## Status

CLOSED — implementation and local acceptance validated.

## Context

Phase 23.6.10 closed the production process-recreation gap for an already-active revised execution: durable revised execution state can be rehydrated with the active revised execution model and executable operation binding.

A fresh repository/code/contract audit identified the next production lifecycle gap. When a resumed revised execution later emits REPLAN, the production application boundary currently suppresses production replan composition for revised resumes. In addition, the production replan composition is still coupled to the original parent plan rather than treating the durably active revised plan as the source of the next generation.

The required lifecycle is therefore not yet proven end-to-end:

Revision N → process restart → rehydrate Revision N → REPLAN → Revision N+1 → durable activation → canonical ProjectExecutionLoop.

## Target

Enable production replan continuation across process recreation and multiple revision generations while keeping the durably active revision authoritative.

## Architectural boundary

durable active Revision N
→ production rehydration
→ canonical ProjectExecutionLoop
→ REPLAN
→ existing planner
→ revision admission/reconciliation
→ durable Revision N+1 activation
→ canonical ProjectExecutionLoop

This batch owns only the narrow production composition/state-source correction required for the above path.

It must not become a planner, scheduler, executor, verifier or recovery authority.

## Required invariants

1. After restart, the active durable revision is the source of truth for the next replan; the original parent plan is never silently substituted.
2. A REPLAN emitted from active Revision N can admit Revision N+1 through the existing planner/admission/reconciliation path.
3. Revision parentage and revision numbering remain exact across generations.
4. execution_lineage_id remains unchanged across generations.
5. plan_revision_id, plan_id, execution model and executable operation binding remain mutually consistent after each activation.
6. Replan budget is consumed exactly once for each admitted generation and is not reset by process recreation.
7. Unaffected COMPLETED + VERIFIED evidence is preserved and such tasks are not re-executed.
8. Modified/dependency-changed evidence follows the existing deterministic reconciliation contract; added work enters normal canonical execution.
9. Failure to admit or activate Revision N+1 leaves Revision N durably authoritative and does not falsely advance lineage.
10. Stale parent-plan or stale-revision resume/replan requests fail closed.
11. ProjectExecutionLoop remains the sole project orchestration authority.
12. Action execution remains exclusively behind the existing ActionProtocol/ActionValidator/ActionExecutor boundary.

## Acceptance path

The acceptance must use real production composition rather than manually seeding a revised durable state:

real Revision N admission
→ durable activation
→ process recreation
→ Revision N rehydration
→ canonical execution
→ REPLAN
→ real Revision N+1 admission
→ durable activation
→ canonical execution of newly admitted work
→ verification / recovery / terminal handling

At minimum, acceptance must prove that the second generation is created after the process-recreation boundary and that its source plan is the active Revision N rather than the original parent plan.

## Failure semantics

Activation/replan continuation must fail closed for:

- missing or ambiguous active revision;
- mismatch between active revision, plan, execution model or executable operation binding;
- stale parent plan or revision identity;
- invalid lineage transition;
- exhausted or inconsistently consumed replan budget;
- invalid planner candidate or reconciliation result;
- persistence/activation failure for Revision N+1;
- any attempt to mutate or replace Revision N when N+1 activation fails.

## Non-goals

- new planner;
- new scheduler;
- new executor;
- new verifier;
- new recovery engine;
- provider failover;
- concurrent replanning;
- concurrent multi-task resume;
- step-level checkpointing;
- filesystem/artifact rollback;
- distributed cross-store transaction semantics;
- Desktop/API changes unless an existing production composition concretely requires them;
- GitHub Actions as acceptance evidence.

## Expected validation

Local developer-machine validation only:

- focused Phase 23.6.11 tests;
- real production multi-generation restart/replan acceptance;
- prior Phase 23.6 revision/restart/replan regression suite;
- python -m compileall agent tests;
- git diff main...HEAD --check;
- clean working tree before closure.

GitHub Actions is not acceptance evidence.