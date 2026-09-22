# Phase 18 — Batch 33: Negative-Path Application E2E Acceptance — 2026-09-21

## Scope

Batch 33 closes the negative-path acceptance gap left after Batch 32's happy-path integrated Software Factory application E2E.

The bounded acceptance coverage proves that negative outcomes propagate through the real application/runtime/domain composition without producing false artifact or completion success.

## Implemented

- Added provider-execution failure acceptance coverage.
- Added blocked-routing acceptance coverage.
- Added recoverable-verification acceptance coverage.
- Hardened Mission E2E composition so stopped TaskGraph execution does not invoke Mission completion admission/finalization.
- Hardened Project E2E composition so an ineligible Mission E2E result does not invoke Project completion admission/finalization.
- Preserved completed-path identity and completion semantics.
- Preserved existing provider, verification, recovery, artifact and completion authorities.

## Acceptance Evidence

### Provider execution failure

- Provider execution is forced to fail with a bounded single-attempt orchestration policy.
- Terminal task status is `failed`.
- Final stage is `PROVIDER_EXECUTION`.
- Artifact is `None`.
- Completion is `None`.

### Blocked routing

- Provider registry is empty.
- Terminal task status is `blocked`.
- Final stage is `ROUTING`.
- Artifact is `None`.
- Completion is `None`.

### Recoverable verification

- External verification evidence fails while operation criteria are empty to avoid criterion overlap.
- The task enters bounded `RECOVERY`.
- Recovery stage succeeds and diagnosis/recovery evidence is present.
- Artifact is `None`.
- Completion is `None`.

## Validation

Local validation was run from `backend`:

- Focused integrated application acceptance and related Phase 18 regression: **34/34 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.

The Batch 33 acceptance file also retains the Batch 32 happy-path assertion that the terminal Mission result is `COMPLETED` while the original Mission object identity remains available through TaskGraph bootstrap evidence.

## Merge

- Implementation PR: **#175**
- PR head validated before merge: `6b0d0c904cd01bca2f8d65981b50d1f4ff463d63`
- Squash merge commit on `main`: `ae23386291cab65953dfdd7b8d67cb14c491cc70`

## Files

Implementation:
- `backend/agent/domain/software_factory_mission_e2e_composition.py`
- `backend/agent/domain/software_factory_project_e2e_composition.py`
- `backend/tests/test_software_factory_application_e2e_acceptance.py`

No new standalone contract was introduced; the batch closes an acceptance/composition propagation gap over existing canonical authorities.

## Architectural Boundary

No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

The production change is limited to preventing Mission/Project completion admission from running after a stopped TaskGraph/failed application path, allowing the existing negative terminal outcome to propagate to the application-level result.

## Post-merge closure correction — PR #190

A post-merge full-suite validation pass isolated a Phase 18 composition regression affecting Mission completion admission for stopped/partial TaskGraph evidence, preservation of the admitted Mission object identity in Project E2E results, and the distinction between the admitted Mission and the separately finalized completion Mission.

The correction remained bounded to the existing Mission/Project E2E composition and tests and introduced no new authority.

Final local validation after correction:
- targeted Mission/Project/application E2E: **17/17 PASS**;
- full backend unittest discovery: **955/955 PASS, 2 skipped**;
- `python -m compileall -q agent api core main.py`: **PASS**;
- `git diff --check`: **PASS**.

PR #190:
- Title: `Fix Phase 18 E2E composition admission regressions`;
- Merge commit: `87b694b9f78e75a7c42c35b4c507dfab8dd3ce73`;
- validated head before merge: `231be0ce014725231bcf3a716ef3860920e6ebfa`.

## Status

**PASS — Batch 33 acceptance and its post-merge correction are closed. Phase 18 remains formally CLOSED. Phase 19 is the active next phase.**
