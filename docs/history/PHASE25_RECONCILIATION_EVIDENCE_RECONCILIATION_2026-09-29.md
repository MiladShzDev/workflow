# Phase 25 Reconciliation — Evidence Reconciliation Pass

Date: 2026-09-29

## Purpose

This record reconciles the valuable implementation contracts, acceptance definitions, tests, and historical audits from the remaining divergent Phase 25 branches with the current R1 reconciliation branch.

This is an evidence/documentation reconciliation slice. It does **not** merge historical branches wholesale and does not replace the current R1 production composition.

## Source branches audited

- `phase25-batch25-5-generic-project-execution-composition`
- `phase25-batch25-6-remove-domain-admission-dependency`
- `phase25-batch25-7-real-desktop-e2e-acceptance`
- `phase25-batch25-9-provider-runtime-generalization`
- `phase25-final-acceptance-batch25-1-evidence`
- `phase25-generic-autonomous-project-orchestration`

## Reconciliation matrix

| Historical source | Current R1 disposition | Reason |
|---|---|---|
| Batch 25.5 execution composition | **SUPERSEDED / RECONCILED** | R1 retains the canonical execution authority and replaces the historical composition with `GenericProjectExecutionApplicationAdapter` over `ProjectExecutionApplicationBoundary`. The historical composer must not be reintroduced. |
| Batch 25.6 domain-admission independence | **RECONCILED** | R1 contains the canonical five-class generic intent boundary and domain-neutral admission coverage. The historical application-integration test is not copied because the current `test_generic_intent_resolution.py` covers the same contract at the canonical boundary and R1 must avoid duplicate/legacy acceptance authorities. |
| Batch 25.7 real Desktop E2E | **OPEN ACCEPTANCE GATE** | The definition is valid and remains applicable. No real Desktop developer-machine evidence has been produced by R1, so this criterion is not closed or implied by focused backend tests. |
| Batch 25.9 provider runtime generalization | **CODE RECONCILED** | The definition-driven provider runtime code is already present in R1. Later R1 container/composition changes intentionally supersede the historical container snapshot. Provider-runtime tests remain part of the preserved baseline. |
| Batch 25.1 acceptance audit | **HISTORICAL GAP RECONCILED BY LATER IMPLEMENTATION** | The audit identified the missing canonical PROJECT/TASK/CHAT/QUESTION/AMBIGUOUS contract and domain-specific admission dependency. R1 now contains `GenericIntentKind`, provider-backed normalization, fail-closed confidence handling, explicit prefix compatibility, and domain-neutral admission tests. The old audit remains historical evidence; it must not be treated as the current state. |
| Generic aggregate orchestration branch | **HISTORICAL SOURCE ONLY** | Its production orchestration implementation was superseded by R1. Valuable contracts and evidence are preserved selectively; wholesale merge would reintroduce competing composition/history. |

## Batch 25.1 gap closure mapping

The historical acceptance audit identified these gaps:

1. canonical five-class intent semantics;
2. provider output normalization;
3. confidence/evidence fail-closed behavior;
4. explicit `project:` / `mission:` compatibility;
5. domain-independent generic admission;
6. canonical positive/negative coverage.

Current R1 evidence for these items is:

- `backend/agent/domain/generic_intent.py`
- `backend/tests/test_generic_intent_resolution.py`
- `backend/agent/semantic/nlu.py`
- `backend/agent/runtime/application_intent_integration.py`
- `backend/tests/test_phase25_reconciliation_batch_r1.py`
- the R1 focused validation record: 50/50 PASS.

The historical audit therefore remains useful as a record of the original gap, but its implementation conclusion is no longer the current repository state.

## Batch 25.5 reconciliation

The historical Batch 25.5 implementation introduced generic Project execution composition around `ProjectExecutionLoop`.

R1 intentionally does not restore the old composer as an additional authority. The canonical path is now:

```
Generic Project Orchestration
        ↓
GenericProjectExecutionService
        ↓
GenericProjectExecutionApplicationAdapter
        ↓
ProjectExecutionApplicationBoundary
        ↓
ProjectExecutionLoop
        ↓
Durable Operation Execution
        ↓
ActionProtocol → ActionValidator → ActionExecutor
        ↓
Workspace
```

The historical Batch 25.5 execution-composition test remains represented by the current R1 adapter/delegation and authority-uniqueness tests. No second execution loop or composer should be restored merely to make the historical branch byte-identical.

## Batch 25.6 reconciliation

The historical Batch 25.6 test explicitly proved that an unrelated-domain PROJECT request can be admitted without consulting the Flutter/Android Studio/counter recognizer.

R1's canonical intent suite now directly tests:

- provider-backed PROJECT resolution;
- unrelated-domain PROJECT admission;
- low-confidence PROJECT fail-closed behavior;
- malformed provider output rejection;
- explicit `project:` compatibility;
- explicit `mission:` compatibility;
- preservation of literal file/task requests as TASK;
- all five canonical intent kinds.

The historical Batch 25.6 test is therefore retained as historical evidence, not as a second admission contract.

## Batch 25.7 reconciliation

The historical definition remains a mandatory acceptance gate for Phase 25:

- real Desktop submission;
- unprefixed natural-language PROJECT request;
- provider-backed planning;
- durable materialization;
- capability/modality routing;
- canonical ProjectExecutionLoop execution;
- ActionProtocol mutation boundary;
- real Workspace artifact;
- durable terminal state;
- verification evidence;
- exactly-once/resume safety;
- provider isolation;
- domain independence.

R1 focused backend validation does **not** satisfy these real Desktop criteria. Therefore Batch 25.7 remains OPEN.

No claim of Phase 25 closure or Phase 26 readiness is made by this record.

## Batch 25.9 reconciliation

The definition-driven provider runtime work is preserved in the R1 codebase.

The historical provider runtime changes that remain authoritative include:

- definition-driven runtime adapter selection;
- WEB/API/LOCAL/CUSTOM runtime resolution;
- custom HTTP runtime validation;
- unsupported runtime rejection before persistence;
- dynamic provider registration/unregistration;
- provider isolation from Workspace mutation.

R1's later container changes are intentionally retained where they compose the canonical generic Project execution path. The historical Batch 25.9 container snapshot must not replace the R1 composition root.

## Cleanup decision

The six divergent branches must **not** be deleted solely because R1 exists.

They become cleanup candidates only after:

1. the evidence above is preserved on R1;
2. Batch 25.7 real Desktop acceptance is either completed or explicitly retained as the only outstanding Phase 25 acceptance gate;
3. no unique production code or required regression test remains only on a divergent branch;
4. the final branch-containment/content audit is repeated;
5. the unrelated local stash remains preserved until cleanup is complete.

Remote branch deletion is intentionally outside this reconciliation record.

## Validation status

This pass was performed by repository inspection through the GitHub repository source. No new developer-machine test execution is claimed by this record.

The previously recorded R1 developer-machine evidence remains:

- 50/50 focused tests PASS;
- `python -m compileall agent tests` PASS;
- `git diff --check` PASS;
- `git diff main...HEAD --check` PASS.

These results are historical R1 validation evidence and are not presented as a new validation run for this documentation-only reconciliation pass.

## Result

**Evidence reconciliation: COMPLETE for the audited historical contracts.**

**Phase 25 acceptance: OPEN — Batch 25.7 real Desktop E2E remains outstanding.**

**Branch cleanup: NOT YET AUTHORIZED.**

The next bounded action is a final content/containment audit of the six divergent branches against this reconciled R1 state, followed by local developer-machine validation of any newly migrated tests if such tests are found to be uniquely required.
