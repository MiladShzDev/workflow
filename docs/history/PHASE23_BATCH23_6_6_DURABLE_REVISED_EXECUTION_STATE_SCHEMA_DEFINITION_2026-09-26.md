# Phase 23.6.6 — Durable Revised Execution-State Schema & Legacy Identity Hardening — Definition

Date: 2026-09-26
Status: CLOSED — implemented, locally validated and documentation-closed

## Objective

Close the remaining persistence/schema gap identified by the post-23.6.5 repository audit: a persisted revised execution state must never be reconstructed with synthetic revision or lineage identity when the durable JSON omits those identities.

## Evidence-backed gap

- ProjectExecutionState currently synthesizes plan_revision_id when absent.
- ProjectExecutionState currently synthesizes execution_lineage_id when absent.
- ProjectExecutionStateStore accepts legacy payload shapes without either identity and delegates to that synthesis.
- Therefore a payload with replan_attempts > 0 can be reconstructed without its explicit durable revision identity, weakening the Phase 23.6.5 fail-closed restart/resume invariant.

## Scope

1. Revised persisted state (`replan_attempts > 0`) requires explicit `plan_revision_id`.
2. Revised persisted state requires explicit `execution_lineage_id`.
3. Missing or malformed revised identity is rejected by persistence before execution can consume the state.
4. Initial/legacy state (`replan_attempts == 0`) remains backward-compatible with existing legacy payloads.
5. Persistence round-trip coverage explicitly proves revision and lineage identity are retained exactly.
6. Regression coverage proves malformed/legacy revised JSON fails closed and does not synthesize identity.
7. Preserve the existing atomic persistence, workspace-boundary, schema-version and size-limit behavior.
8. Remove the duplicated Phase 23.6.5 contract closure section and duplicated `@runtime_checkable` decorator as bounded hygiene only.

## Non-goals / authority guardrails

- No new planner authority.
- No new scheduler authority.
- No new executor authority.
- No new verifier authority.
- No new recovery authority.
- No new restart/resume protocol beyond hardening the durable schema consumed by the existing canonical ProjectExecutionLoop.
- Do not remove compatibility for genuinely legacy initial state unless repository evidence requires it.

## Required implementation boundary

`Persisted JSON → ProjectExecutionStateStore schema validation → ProjectExecutionState → existing revision-aware ProjectExecutionLoop`

Persistence remains the source of truth after process restart.

## Acceptance scenarios

A. A revised persisted state with both explicit identities round-trips unchanged.
B. A revised persisted state missing `plan_revision_id` is rejected before execution.
C. A revised persisted state missing `execution_lineage_id` is rejected before execution.
D. A revised persisted state with malformed identity values is rejected before execution.
E. A legacy initial payload without revision/lineage fields remains loadable and receives only the existing backward-compatible identity behavior.
F. Existing corruption, malformed-state, symlink, workspace-identity and size-boundary protections remain green.

## Validation gate

Required before closure:
- focused Phase 23.6.6 persistence/state tests PASS;
- Phase 23.6.1–23.6.5 relevant regression tests PASS;
- `python -m compileall agent tests` PASS;
- `git diff main...HEAD --check` PASS;
- `git status --short` clean after documentation closure;
- implementation and validation evidence recorded in `docs/history/VALIDATION_LOG.md` and a dedicated implementation history document.

## Closure rule

This definition does not claim implementation or closure. The batch becomes CLOSED only after real local developer-machine validation is supplied and the repository documentation is synchronized with that evidence.
