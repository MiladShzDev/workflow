# Phase 25 Batch 25.1 Acceptance Audit — 2026-09-29

## Status

**NOT CLOSURE-ELIGIBLE — IMPLEMENTATION GAP IDENTIFIED**

This audit examines the current `main` implementation against the canonical Batch 25.1 contract. It does not assume that the batch is absent merely because a historical closure record is missing.

## Canonical Batch 25.1 Contract

Boundary:

`User Request → Provider-backed Semantic Resolution → Canonical Intent`

Required scope:

- immutable generic intent-resolution contract;
- normalized provider classification output;
- exactly five intent semantics: PROJECT / TASK / CHAT / QUESTION / AMBIGUOUS;
- confidence/evidence/fail-closed rules;
- compatibility with explicit `project:` / `mission:` inputs;
- no production dependency on domain-specific recognizers at the admission boundary.

Required acceptance:

- positive and negative tests for all five intent classes;
- ambiguous/low-confidence input fails closed;
- malformed provider output is rejected deterministically;
- generic requests are not classified by domain allowlists;
- existing explicit-prefix behavior regresses cleanly.

## Repository Findings

### 1. A reusable provider-backed semantic boundary already exists

The current repository contains:

- `backend/agent/semantic/nlu.py`
  - provider-backed semantic interpretation;
  - structured payload normalization;
  - bounded operation allowlist;
  - deterministic rejection of malformed semantic payloads.
- `backend/agent/domain/canonical_application_intent.py`
  - fail-closed projection of a `create_project` semantic result.
- `backend/agent/runtime/application_intent_integration.py`
  - async provider-backed admission path;
  - explicit `project:` / `mission:` compatibility;
  - canonical application-intent adaptation;
  - rejection of insufficient/ambiguous project semantics.
- `backend/agent/domain/intelligence.py`
  - immutable request/decision/proposal boundaries.

These are valid implementation foundations for Batch 25.1.

### 2. The canonical five-class Batch 25.1 contract is NOT implemented

The current `NaturalLanguageIntent` / `IntentKind` model exposes:

- `create_file`
- `create_project`
- `ambiguous`

It does **not** define the required canonical five-class contract:

- PROJECT
- TASK
- CHAT
- QUESTION
- AMBIGUOUS

The older `IntakeKind` contract also does not satisfy the Phase 25 contract because it exposes:

- TASK
- PROJECT
- MISSION
- AMBIGUOUS

and has no CHAT or QUESTION class.

Therefore the current implementation cannot be marked as satisfying C2 / Batch 25.1.

### 3. Explicit prefix compatibility exists, but only through the older intake contract

`backend/agent/domain/intent_understanding.py` recognizes:

- `mission:`
- `project:`
- `task:`

and preserves conservative fail-closed behavior for unmarked input.

This is useful regression infrastructure, but it is not yet the Phase 25 five-class semantic contract.

### 4. Domain-specific admission dependency remains in production

`backend/agent/domain/project_workflow_intent.py` contains a deterministic allowlist for:

- Flutter;
- Android Studio;
- counter;
- project/create/run vocabulary.

`ApplicationIntentIntegrationBoundary` checks this recognizer before generic semantic admission.

This directly conflicts with Batch 25.1's requirement that generic Project admission not depend on domain-specific recognizers.

The recognizer may remain as a legacy/domain acceptance fixture where needed, but it must not be a prerequisite for generic Project admission.

### 5. Provider-backed generic project admission is partially present

The existing async path can accept a provider semantic payload whose first operation is `create_project`, and tests already cover:

- generic inventory project admission;
- multilingual semantic convergence;
- ambiguous project semantics;
- missing project identity;
- contradictory project identity;
- literal file intent staying on the action path;
- request_id preservation;
- provider execution-operation injection rejection.

This is meaningful existing evidence, but it does not prove the complete Batch 25.1 contract because the five canonical intent classes are not represented.

### 6. Existing test coverage is incomplete for Batch 25.1

Current tests in `backend/tests/test_application_intent_integration.py` provide useful project-admission coverage, but there is no canonical Phase 25 acceptance suite proving all of:

- PROJECT positive/negative;
- TASK positive/negative;
- CHAT positive/negative;
- QUESTION positive/negative;
- AMBIGUOUS positive/negative;
- low-confidence fail-closed behavior at the canonical five-class boundary;
- malformed provider output at that boundary;
- explicit `project:` / `mission:` compatibility through the same canonical contract;
- domain-independence of generic admission.

Therefore existing tests cannot be promoted to Batch 25.1 closure evidence.

## Acceptance Matrix

| Criterion | Current state | Evidence |
|---|---|---|
| Immutable generic intent contract | PARTIAL | `NaturalLanguageIntent`, `CanonicalApplicationIntent` |
| PROJECT | PARTIAL | provider `create_project` path |
| TASK | PARTIAL / LEGACY | `IntakeKind.TASK` |
| CHAT | MISSING | no canonical Phase 25 class |
| QUESTION | MISSING | no canonical Phase 25 class |
| AMBIGUOUS | PARTIAL | legacy intake + NLU fallback |
| Confidence/fail-closed | PARTIAL | confidence normalized; project adapter is fail-closed |
| Malformed provider output rejection | PRESENT | `NaturalLanguageIntentResolver._canonicalize` |
| Explicit prefix compatibility | PRESENT / LEGACY | `intent_understanding.py` and application integration |
| Domain-independent admission | FAIL | Flutter/Android Studio/counter recognizer remains admission prerequisite |
| Five-class positive/negative tests | FAIL | no canonical suite |
| No execution/mutation in admission | PRESENT | current boundaries remain non-executing |

## Decision

Batch 25.1 is **not merely missing documentation**. A bounded implementation gap exists.

The correct next action is therefore a dedicated **Batch 25.1 implementation/contract slice**, not merely an evidence-recording update.

## Next Bounded Implementation Slice

### Batch 25.1A — Canonical Five-Class Intent Resolution & Domain-Neutral Admission

Boundary:

`User Request → Provider-backed Semantic Resolution → Canonical Phase-25 Intent → Existing downstream routing`

Scope:

1. Introduce one canonical immutable Phase 25 intent classification contract with exactly:
   - PROJECT
   - TASK
   - CHAT
   - QUESTION
   - AMBIGUOUS
2. Normalize provider output into that contract.
3. Define deterministic confidence/evidence thresholds and fail-closed behavior.
4. Preserve explicit `project:` / `mission:` compatibility.
5. Keep literal low-level file/action semantics on the existing action path without misclassifying them as Project requests.
6. Remove the Flutter/Android Studio/counter recognizer as a prerequisite for generic Project admission while preserving any required legacy/domain-specific tests as non-authoritative fixtures.
7. Add focused positive/negative tests for all five classes and malformed/low-confidence provider outputs.
8. Do not introduce planning, TaskGraph execution, scheduler, Workspace mutation, verification or a second execution authority.

Non-goals:

- no generic Project planner implementation beyond the existing boundary;
- no Project materialization redesign;
- no routing engine;
- no ProjectExecutionLoop changes;
- no Workspace mutation changes;
- no Desktop E2E in this slice.

## Required Local Validation for the Implementation Slice

The implementation batch must be validated locally on the developer machine with:

- focused Batch 25.1 tests;
- relevant existing intent/application integration regressions;
- `python -m compileall agent tests`;
- `git diff --check`;
- `git diff main...HEAD --check`;
- clean working tree.

After successful local validation, the canonical Batch 25.1 closure evidence must be recorded in `docs/history/`, and project context/roadmap/checklist/changelog synchronized before merge.

## Final Phase Constraint

Phase 25 remains **OPEN**. This audit does not close Batch 25.1, does not close Phase 25, and does not authorize Phase 26.
