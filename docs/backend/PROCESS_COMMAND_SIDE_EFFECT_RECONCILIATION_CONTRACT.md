# Production Command Filesystem-Effect Reconciliation Contract

**Status:** Accepted — Batch 23.7.7 locally validated
**Phase:** 23.7.7
**Issue:** #244

## Contract

Only command: touch and command: mkdir are currently eligible for crash reconciliation, and only when a durable precondition proves the target was absent before execution.

Canonical flow:
OperationIntent + UNKNOWN OperationOutcome → durable target precondition + authoritative filesystem observation → ReconciliationResult → ProjectExecutionLoop recovery

## Supported effects

### touch
- target absent in the durable precondition and target exists as the expected file after crash → EFFECT_PRESENT;
- target remains absent → EFFECT_ABSENT;
- target existed before execution, target metadata changed, or target state is otherwise ambiguous → EFFECT_UNKNOWN.

### mkdir
- target absent in the durable precondition and target exists as a directory after crash → EFFECT_PRESENT;
- target remains absent → EFFECT_ABSENT;
- target existed before execution, target is not a directory, or state is ambiguous → EFFECT_UNKNOWN.

The exact argument grammar must be derived from the current CommandExecutor implementation before coding. No shell syntax or additional command grammar may be introduced.

## Evidence-only requirements

The observer MUST NOT execute the command, retry it, invoke ProcessManager, mutate the workspace, terminate/control processes, modify durable outcome state directly, or create a new recovery authority.

## Identity binding

Evidence MUST be evaluated against the same project_id, workspace_id, task_id, plan_id, plan_revision_id, execution_lineage_id, operation_id, action_name, parameters_fingerprint and attempt. Stale or mismatched identity MUST fail closed.

## Unsupported actions

All process actions and all command actions except the explicitly supported touch/mkdir filesystem mutations remain EFFECT_UNKNOWN after crash unless a separate authoritative postcondition contract is later introduced.

PID/process-list state, process absence, timing, stdout/stderr and generic workspace changes are not historical proof.

## Recovery

- PRESENT → canonical loop completes/reconciles without duplicate execution.
- ABSENT → existing bounded recovery policy decides whether execution may continue.
- UNKNOWN → canonical loop blocks/fails closed.

## Production acceptance

The acceptance MUST use the real production application composition and a literal process-recreation boundary. Test doubles may induce the crash, but may not replace durable stores, filesystem evidence, lifecycle orchestration or mutation authority.

## Closure gate

1. focused 23.7.7 tests PASS;
2. relevant 23.7 regression PASS;
3. literal production process-crash/recreation acceptance PASS for a supported command mutation;
4. python -m compileall agent tests PASS;
5. git diff --check PASS;
6. git diff main...HEAD --check PASS;
7. clean working tree;
8. validation log, context and architecture documentation synchronized with actual local evidence.