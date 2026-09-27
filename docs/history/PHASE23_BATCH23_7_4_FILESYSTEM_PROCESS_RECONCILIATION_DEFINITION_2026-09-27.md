# Phase 23.7.4 — Filesystem / Process Side-Effect Reconciliation — Definition

**Status:** CLOSED — implementation and local validation complete
**Date:** 2026-09-27
**Issue:** #239

## 1. Architectural intent

Batch 23.7.3 established durable operation outcome states and fail-closed handling of unresolved `IN_PROGRESS` operations. The remaining bounded gap is to determine, from observable evidence, whether a filesystem or local-process side effect definitely occurred, definitely did not occur, or remains unknown.

Target boundary:

`Durable UNKNOWN → Operation-specific Evidence → Reconciliation Result → existing recovery/ProjectExecutionLoop`

This batch owns evidence collection and classification only. It does not own retry, scheduling, recovery policy, verification, or execution.

## 2. Fresh repository audit

The current `main` state was audited after the merge of Phase 23.7.3 at `1a2712cd25a44179b02e3c60be0581aaf03d3011`.

Observed implementation:

- `FileSystemManager` provides workspace-confined, symlink-aware operations for create/write/delete/move and can read file content/metadata including SHA-256.
- `create_file` currently delegates to `FileSystemManager.write_text`, therefore its concrete runtime semantics are overwrite/create rather than exclusive-create. Reconciliation must follow actual runtime semantics, not the action name.
- `write_file` writes/truncates a file and fsyncs the file descriptor.
- `delete_file` unlinks one file.
- `move_file` uses `os.rename` and can replace the destination according to platform filesystem semantics.
- `ProcessAction` permits only `flutter` and `dart`, while `CommandAction` uses a bounded non-shell allowlist.
- `ProcessManager` retains live subprocess objects only in memory; process identity is not durable across process recreation.
- `CommandExecutor` and `ProcessManager` expose exit/result data when execution returns normally, but a crash after process start can leave no authoritative durable execution evidence.
- `ProjectLifecycleCheckpointStore` is an atomic checkpoint store, not a side-effect evidence ledger.
- `OperationOutcomeStore` now preserves `UNKNOWN`, but it does not itself determine whether the external effect occurred.

## 3. Reconciliation model

Reconciliation must return exactly one bounded classification:

- `EFFECT_PRESENT`: observable evidence proves the intended effect is present.
- `EFFECT_ABSENT`: observable evidence proves the intended effect is absent.
- `EFFECT_UNKNOWN`: available evidence cannot prove either state.

The result must retain operation identity and must never mutate the workspace merely to obtain evidence.

## 4. Filesystem evidence rules

### create_file / write_file

For the actual runtime semantics of these actions:

- expected target absent + exact expected content present → `EFFECT_PRESENT`;
- expected target absent + target absent → `EFFECT_ABSENT`;
- exact expected content cannot be established, or an incompatible pre-existing state makes the intended transition ambiguous → `EFFECT_UNKNOWN`.

For a pre-existing target, the reconciler must use a durable precondition/evidence record when one exists. It must not infer that a matching final file proves this invocation performed the write if the same state could have existed before the operation.

### delete_file

- target absent with evidence that it existed before the operation → `EFFECT_PRESENT` (deletion occurred);
- target still present and its pre-operation identity/content remains consistent → `EFFECT_ABSENT`;
- conflicting or insufficient evidence → `EFFECT_UNKNOWN`.

### move_file

The reconciler must consider source and destination state together:

- source absent + destination matches the intended moved object and durable precondition proves source was the object → `EFFECT_PRESENT`;
- source still present with unchanged identity/content and destination unchanged → `EFFECT_ABSENT`;
- both sides, neither side, or conflicting identities without sufficient precondition evidence → `EFFECT_UNKNOWN`.

Destination pre-existence must be represented in the evidence model where it affects ambiguity.

## 5. Process / command evidence rules

A process result returned normally is already a known execution outcome and is not an UNKNOWN reconciliation case.

For a crash after durable `IN_PROGRESS`:

- no durable OS-level process identity currently survives process recreation;
- therefore a generic post-crash probe cannot prove that `flutter`, `dart`, or an allowed command did not run;
- process/command reconciliation must use explicit observable postconditions only when the operation contract provides one;
- otherwise the result is `EFFECT_UNKNOWN` and the operation remains fail-closed.

A process name, stale PID, or current process-list observation alone is not authoritative proof that the historical operation did or did not execute.

## 6. Evidence authority

Evidence collection may read:

- workspace filesystem metadata/content;
- durable operation identity and precondition evidence;
- bounded process result data when execution returned;
- explicitly declared operation postconditions.

Evidence collection must not:

- execute the operation again;
- invoke a shell;
- mutate files;
- terminate or restart processes;
- change OperationOutcome status directly;
- bypass ActionProtocol/ActionValidator/ActionExecutor.

## 7. Required bounded API shape

The implementation should introduce a small operation-specific reconciliation boundary, not a generic recovery engine. A reconciliation result should carry:

- exact operation identity;
- effect classification;
- bounded reason/evidence;
- no executable callback or retry instruction.

Filesystem and process/command reconcilers may be separate adapters behind that boundary because their evidence models differ.

## 8. Integration boundary

Batch 23.7.4 must consume the existing `OperationOutcomeStatus.UNKNOWN` records and produce reconciliation evidence for the later canonical recovery path. It must not itself decide retry.

`OperationOutcome UNKNOWN → Reconciler → EFFECT_PRESENT / EFFECT_ABSENT / EFFECT_UNKNOWN → later recovery handling`

Existing `ProjectExecutionLoop` remains the orchestration authority.

## 9. Safety invariants

1. Reconciliation never executes the operation again.
2. Reconciliation never mutates workspace state.
3. Identity, revision, lineage, task and workspace mismatches fail closed.
4. Missing precondition evidence never becomes optimistic success.
5. Ambiguous filesystem state becomes `EFFECT_UNKNOWN`.
6. Historical process execution is not inferred from a current PID/process-list observation alone.
7. Known terminal outcomes remain immutable.
8. Verification remains separate from side-effect reconciliation.
9. No exactly-once arbitrary external-system guarantee is introduced.
10. Existing ActionProtocol/ActionValidator/ActionExecutor remain the only mutation boundary.

## 10. Non-goals

- generic rollback;
- transactional filesystem;
- distributed transactions or locks;
- arbitrary external exactly-once semantics;
- process checkpointing or durable OS process resurrection;
- a new recovery engine;
- a new scheduler/executor/verifier;
- automatic retry policy;
- concurrent reconciliation;
- Desktop/API changes unless a concrete existing contract dependency is proven.

## 11. Acceptance scope

Focused tests must cover:

- write/create present, absent and ambiguous precondition cases;
- delete present/absent/unknown cases;
- move source/destination combinations and pre-existing destination;
- normal process/command result handling;
- post-crash process/command unknown classification;
- stale/mismatched operation identity;
- proof that reconciliation performs no mutation and no execution.

Regression validation must cover the existing OperationIntent, SideEffectClassification, OperationOutcome, Action and ProjectExecutionLoop contracts.

## 12. Entry gate

Implementation may begin only after this definition and contract are present on the repository and the developer machine is synchronized to the resulting commit. Local validation remains authoritative; GitHub Actions is not acceptance evidence.
