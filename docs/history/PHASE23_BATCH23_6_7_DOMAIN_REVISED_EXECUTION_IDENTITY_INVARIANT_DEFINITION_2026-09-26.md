# Phase 23.6.7 — Domain Revised-Execution Identity Invariant Hardening — DEFINITION

Date: 2026-09-26
Status: CLOSED

## Audit Basis

Phase 23.6.6 closed the persistence-boundary gap: revised persisted JSON now requires explicit non-empty `plan_revision_id` and `execution_lineage_id`.

A fresh repository/code/contract audit found a remaining bounded domain-model gap:

1. `ProjectExecutionState.__post_init__` still synthesizes `plan_revision_id` and `execution_lineage_id` when those fields are omitted, even when `replan_attempts > 0`.
2. Therefore an in-memory revised `ProjectExecutionState` can still be constructed without explicit durable revision/lineage identity.
3. `ProjectExecutionState.matches_model(..., plan_revision_id=None)` does not itself enforce exact revision identity for revised state; the canonical loop currently supplies the additional fail-closed check separately.
4. The existing persistence hardening therefore protects the durable JSON boundary, but the domain object itself does not yet encode the same revised-state identity invariant.

This is a bounded consistency gap, not a request for a new orchestration authority.

## Objective

Make the domain execution-state invariant itself revision-aware:

`replan_attempts > 0` ⇒ explicit non-empty `plan_revision_id` + explicit non-empty `execution_lineage_id`

and make model matching reject revised state without an exact requested revision.

Fresh initial/legacy state (`replan_attempts == 0`) must retain current backward-compatible identity behavior.

## Scope

### 1. Domain Constructor Invariant

Update `ProjectExecutionState.__post_init__` so:

- initial/legacy state with `replan_attempts == 0` may continue to receive deterministic legacy identity when fields are omitted;
- revised state with `replan_attempts > 0` must receive both identities explicitly;
- missing, null, empty or malformed revised identity fails closed;
- no synthetic revised revision/lineage identity is created.

### 2. Model-Match Invariant

Update `ProjectExecutionState.matches_model` so:

- initial state remains compatible with omitted `plan_revision_id`;
- revised state requires an explicit requested `plan_revision_id`;
- revised state with a stale/missing requested revision returns false or fails closed according to the existing method contract;
- exact revision remains required before canonical execution.

### 3. Regression Coverage

Add focused tests for:

- revised state construction without `plan_revision_id` is rejected;
- revised state construction without `execution_lineage_id` is rejected;
- revised state with null/empty/malformed identity is rejected;
- explicit revised state remains valid;
- initial legacy state without identities remains backward-compatible;
- revised `matches_model` requires an exact revision;
- stale revision is rejected;
- omitted revision is rejected for revised state;
- initial `matches_model` remains compatible without explicit revision.

### 4. Canonical Loop Compatibility

Preserve the existing `ProjectExecutionLoop` restart/resume behavior and ensure the stronger domain invariant does not introduce a second execution authority or duplicate validation path beyond necessary defense-in-depth.

### 5. Documentation Hygiene

Update the Phase 23.6 replan/revision contract only where the domain invariant changes the documented contract.

## Non-Goals

- No new planner.
- No new scheduler.
- No new executor/verifier.
- No new recovery engine.
- No new persistence protocol.
- No new restart/resume protocol.
- No change to execution lineage semantics.
- No removal of genuine legacy initial-state compatibility.
- No unrelated refactor.

## Required Acceptance Scenarios

### Scenario A — Revised State Requires Explicit Identity

A revised state constructed with `replan_attempts > 0` and missing either identity is rejected before execution.

### Scenario B — Revised Explicit Identity Is Valid

A revised state with exact non-empty revision and lineage identity constructs and round-trips successfully.

### Scenario C — Legacy Initial Compatibility

An initial state with `replan_attempts == 0` and omitted identity remains valid and retains deterministic compatibility behavior.

### Scenario D — Revised Model Match Requires Exact Revision

A revised state must not match a model when the requested revision is omitted or stale.

### Scenario E — Initial Model Match Compatibility

An initial state continues to match its model when no explicit revision is supplied.

### Scenario F — Existing Restart/Resume Regression

The Phase 23.6.5/23.6.6 restart/resume suite remains green without changing canonical execution semantics.

## Validation Gate

Focused:

- `tests.test_project_execution_state`
- revised restart/resume regression tests

Regression:

- Phase 23.6.1–23.6.6 relevant suites

Additional:

- `python -m compileall agent tests`
- `git diff main...HEAD --check`
- `git status --short`

Closure requires:

1. all focused and regression suites green on the developer machine;
2. compileall PASS;
3. diff-check PASS;
4. clean working tree;
5. implementation history document;
6. validation log update;
7. changelog/context/roadmap/contract synchronization where applicable;
8. real implementation commit SHA recorded.

## Architectural Boundary

The intended boundary remains:

`Persisted/constructed ProjectExecutionState → domain identity invariant → existing revision-aware ProjectExecutionLoop`

Phase 23.6.7 strengthens the existing state model; it does not create a new lifecycle authority.

## Closure Rule

This document records the bounded batch definition only. It must not be marked CLOSED until implementation and real local validation evidence satisfy the acceptance gate.


## Closure Evidence

Implementation commits:
- a01d2cdc83dab48a16bcda8bb9ea6c053347f076 — enforce revised execution identity in domain state.
- 261410a1edc4a57d0cb97f2e731f3c6552183121 — enforce domain revised identity regression coverage.
- 8fece7258a82b0e3e936aef577e8325e9043c0c4 — normalize replan contract EOF.

Local acceptance:
- Focused revised-state/restart-resume suite: 37/37 PASS.
- Relevant Phase 23.6.1–23.6.6 regression suite: 52/52 PASS.
- compileall: PASS.
- diff-check: PASS after EOF normalization.
- working tree: clean.

History: docs/history/PHASE23_BATCH23_6_7_DOMAIN_REVISED_EXECUTION_IDENTITY_INVARIANT_IMPLEMENTATION_2026-09-26.md.

Status: CLOSED — implementation and real developer-machine validation complete. Next: fresh repository/code/contract audit.
