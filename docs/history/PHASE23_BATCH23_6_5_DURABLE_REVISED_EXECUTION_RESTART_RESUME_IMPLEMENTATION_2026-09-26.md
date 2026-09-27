# Phase 23.6.5 — Durable Revised Execution Restart/Resume & Revision Identity Hardening

## Status

CLOSED — locally validated and documentation-closed.

## Objective

Batch 23.6.5 closes the restart/resume acceptance boundary for an already durably activated revised execution state. The canonical ProjectExecutionLoop now requires exact active revision identity for revised restart/resume, while fresh initial execution remains backward-compatible.

## Implementation

### Revision-aware restart/resume admission

ProjectExecutionLoop now validates persisted revised-state revision identity after durable project/plan/workspace/task-model binding:

- revised state with a missing plan_revision_id is rejected;
- stale/incorrect plan_revision_id is rejected;
- exact active revision identity is required before revised execution resumes;
- initial execution with no replan attempts remains backward-compatible.

The guard is intentionally located at the canonical restart/resume boundary and does not introduce another orchestration authority.

### Process-recreation regression

The revised execution loop regression suite now covers:

- persisted revised state consumed after loop recreation;
- stale revision rejection before executor/verifier invocation;
- missing revision rejection before execution;
- exact revision requirement for revised PAUSED resume;
- old-plan rejection before execution;
- preservation of execution lineage and durable revised state across reload;
- continuation of only the expected next runnable task.

## Acceptance Evidence

The supplied developer-machine validation completed successfully:

- focused Phase 23.6.5 / revised execution restart-resume suite: **16/16 PASS**;
- relevant Phase 23.6.1–23.6.4 regression suite: **42/42 PASS**;
- directly reported total: **58/58 PASS**;
- python -m compileall agent tests: **PASS**;
- git diff main...HEAD --check: **PASS**;
- git status --short: clean in the supplied validation output.

Local developer-machine validation is the acceptance authority; GitHub Actions is ancillary.

## Commits

- 965c0bf15ac4e6d9cdbfdfd25678545039767b21 — fix(phase23.6.5): require revision identity for revised resume
- 648543c5eb65990ce4cac5cebfc8ad684527bc96 — test(phase23.6.5): cover revised restart resume identity

## Architectural Result

Durable Revised ExecutionState → Revision-aware Restart/Resume Admission → Existing ProjectExecutionLoop → Existing Routing/Execution/Verification/Recovery

No second planner, scheduler, executor, verifier, recovery engine or execution loop was introduced.

## Closure

Batch 23.6.5 is closed. Phase 23.6 remains active for a fresh repository/code/contract audit before the next bounded architectural slice is defined.
