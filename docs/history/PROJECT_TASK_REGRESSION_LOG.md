### 2026-10-26 — Runtime artifact size-boundary regressions (VALIDATION PENDING)

- **Gap:** header validation had unit coverage, but the downloader did not have focused regressions proving that a declared-size mismatch is rejected before reading the body and that an oversized streamed response removes partial output.
- **Change:** added two tests in `backend/tests/test_native_inference_api.py` covering both cases with a controlled fake response/opener. No production code or trust configuration changed.
- **Validation:** pending macOS-local unittest, compile and diff checks. No PASS is claimed.
- **Status:** test-only change committed; Windows work remains deferred. Production catalog/install-to-inference acceptance remains OPEN / BLOCKED on reviewed trust inputs and clean-machine E2E.

---

# Project/Task regression work log

## 2026-10-26 — Startup reconciliation for all terminal Task states (DEVELOPER-REPORTED PASS)

- **Developer-supplied local output:** `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` passed **12/12 tests** in 0.744s; unittest reported `OK`.
- The passing suite includes `test_startup_reconciles_completed_task_without_client_polling` and the real Backend subprocess startup/recovery regression.
- `python -m compileall -q api/task.py main.py tests/test_conversation_terminal_persistence.py tests.test_api_task_recovery` and `git diff --check` returned to the shell without reported errors.
- **Evidence boundary:** this is developer-reported local validation; the assistant did not execute the commands. It validates this focused regression batch only, not full Project/Task lifecycle acceptance.
- **Status:** terminal transcript startup reconciliation regression PASS. Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E.

---


### 2026-10-26 — Startup transcript reconciliation (DEVELOPER-REPORTED PASS)

- **Validation:** developer-supplied local output confirms `tests.test_conversation_terminal_persistence` and `tests.test_api_task_recovery` passed **11/11 tests** in 0.744s; unittest reported `OK`.
- Targeted `compileall` and the requested `git diff --check` returned without reported errors.
- **Evidence boundary:** local validation output was provided by the developer; the assistant did not execute the commands. This is focused regression evidence, not complete lifecycle acceptance.
- **Status:** startup transcript reconciliation regression PASS. Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E.

---### 2026-10-26 — Project-plan projection repair and symlink safety (DEVELOPER-REPORTED PASS)

- **Validation evidence supplied by developer:** focused admission suite passed **7/7** tests; six-module Project/Task regression suite passed **34/34** tests in 0.832s, `OK`.
- **Coverage:** corrupt canonical `project-plan.json` projection is repaired from durable Control Plane state; a symlinked projection is rejected without modifying its target. Existing fail-closed and corrupt-record cases logged expected exceptions but their tests passed.
- **Compile/diff:** targeted `compileall` and `git diff --check` returned without reported errors.
- **Evidence boundary:** local output was supplied by the developer; the assistant did not independently execute these commands. This is focused backend regression evidence, not full lifecycle acceptance.
- **Status:** regression validation PASS. Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E.

---
### 2026-10-26 — Cross-endpoint terminal transcript idempotency regression (VALIDATION PENDING)

- **Gap:** existing recovery integration coverage exercised repeated Task status reads, while terminal cancellation's transcript reconciliation was asserted separately with a mocked helper. The cross-endpoint behavior had not been tested against the real ConversationStore.
- **Change:** extended test_restart_recovery_persists_terminal_conversation_turn_idempotently to call GET status twice and then POST cancel for the same recovered terminal Task, asserting cancellation is rejected and the transcript remains one user + one assistant message.
- **Files:** backend/tests/test_conversation_terminal_persistence.py and this lifecycle documentation set.
- **Validation:** pending developer-local unittest, compile and diff checks. No PASS is claimed.
- **Test commit:** ae2f8ad47c922c50e2dd0cd5abfd41c2c7af9890.
- **Status:** implementation/test committed; local validation pending. lifecycle acceptance remains OPEN.

---

### 2026-10-26 — Terminal Task cancellation reconciles conversation transcript (DEVELOPER-REPORTED PASS)

- **Gap:** `POST /api/v1/task/{request_id}/cancel` returned early for an already-terminal Task, bypassing the existing idempotent terminal transcript persistence helper. After recovery, a client that retried cancellation could leave the correlated user message pending until a later status read.
- **Change:** terminal cancellation now calls the existing `_persist_terminal_conversation_turn` helper before returning; it still does not call `runner.cancel` for terminal Tasks. Added a regression assertion that checks persistence is invoked and cancellation is not re-executed.
- **Files:** `backend/api/task.py`, `backend/tests/test_api_task_recovery.py`, `docs/protocols/REQUEST_LIFECYCLE.md`.
- **Validation:** developer reports the focused unittest command passed 11/11 tests in 0.725s; the documented `compileall` and `git diff --check` commands returned without errors. Evidence is developer-supplied, not assistant-executed. Focused validation PASS; broader lifecycle acceptance remains OPEN.
- **Commits:** implementation `b8bdd781e7ef8c6e84136337bcfa6a047154bd09`; regression `c52b0e1f2ef64b64a8d872ee9e255045ad18f7b9`.
- **Status:** source/test committed; focused local validation PASS. full Task/conversation lifecycle acceptance remains OPEN.

---

### 2026-10-26 — Full backend subprocess restart regression: local focused validation passed; compile/diff confirmed

- **Developer-reported evidence:** from `backend/`, `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` passed **11/11 tests** in 0.737s.
- The passing output includes `test_backend_restart_recovers_task_and_transcript_in_subprocess`, which launches a fresh OS process, imports the real FastAPI app, and checks Task recovery plus terminal transcript persistence.
- Developer then ran the documented `python -m compileall -q agent/core/request_state.py agent/storage/request_store.py agent/storage/conversation_store.py api/task.py tests/test_conversation_terminal_persistence.py tests/test_api_task_recovery.py` and `git diff --check`; both returned to the shell without errors.
- Evidence is supplied by the developer and was not independently executed by the assistant.
- **Status:** focused tests, compile check, and diff check PASS. lifecycle acceptance remains OPEN.
- Test commit: `68626c8e0f1be987433d5881afcb69e40feb5e0c`.

---

### 2026-10-26 — Full backend subprocess restart regression added; validation pending

- Added `test_backend_restart_recovers_task_and_transcript_in_subprocess`. One process persists a queued request and pending user transcript; a fresh process imports `main.app`, triggers real application-container startup recovery, reads Task status, and checks the assistant transcript.
- This is intended to cover full app import/startup across a real OS process boundary, unlike the prior request-store-only subprocess test. Local execution is still required to verify that startup works under the isolated temporary working directory.
- **Status:** NEEDS-LOCAL-VALIDATION. lifecycle acceptance remains OPEN.
- Commit: `68626c8e0f1be987433d5881afcb69e40feb5e0c`.

---

### 2026-10-26 — Durable Task restart/transcript regression: local validation passed

- **Developer-reported evidence:** focused suite `tests.test_conversation_terminal_persistence` + `tests.test_api_task_recovery` passed **9/9**; `compileall` and `git diff --check` reported no errors.
- Evidence is user-supplied terminal output, not an assistant-side execution.
- The new test simulates process relaunch by reconstructing managers against durable temporary stores; actual OS process kill/relaunch is not covered.
- **Status:** focused regression PASS; and lifecycle acceptance remains OPEN pending broader restart/relaunch coverage.
- Test commit: `2c2d7dc9f7c86241bc301215e40a60ff819964b8`.

---

### 2026-10-26 — Durable Task restart/transcript regression added; local validation pending

- **Source audit:** `RequestStateManager` loads JSON-backed request state and `AgentContainer` calls `recover_interrupted_requests()` during startup, converting persisted queued/running requests to failed. `ConversationStore` persists transcripts separately; terminal assistant turns are written on Task status reads/cancellation, not directly by the recovery loop.
- **Regression added:** `backend/tests/test_conversation_terminal_persistence.py::test_restart_recovery_persists_terminal_conversation_turn_idempotently`, commit `2c2d7dc9f7c86241bc301215e40a60ff819964b8`. It reconstructs managers over temporary durable stores, checks recovery to failed, calls the status endpoint twice, and verifies a single correlated assistant message.
- **Evidence boundary:** this simulates relaunch at the durable-store boundary; it is not an actual subprocess kill/relaunch test. No production code changed. Test, compile and diff validation have not been run by the assistant.
- **Required local validation from `backend/`:** `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v`; `python -m compileall -q agent/core/request_state.py agent/storage/request_store.py agent/storage/conversation_store.py api/task.py tests/test_conversation_terminal_persistence.py tests/test_api_task_recovery.py`; `git diff --check`.
- **Next:** obtain local output, fix any failures, then decide whether a true subprocess restart test is warranted. Task/conversation lifecycle acceptance remains OPEN.

---

### 2026-10-26 — Local focused validation confirmed by developer

- Admission suite: **5 tests passed** (`python -m unittest tests.test_project_creation_admission -v`).
- Project/Task regression suite: **29 tests passed** (`tests.test_provider_api_admission`, `tests.test_project_creation_admission`, `tests.test_project_api`, `tests.test_api_task_request_identity`, `tests.test_api_task_recovery`, `tests.test_conversation_terminal_persistence`).
- `compileall` and `git diff --check` returned without reported errors.
- Evidence is developer-provided terminal output; tests were not executed by the assistant.
- **Next:** inspect Task API terminal conversation persistence under process restart/relaunch and assess lifecycle integration gaps. full Project/Task lifecycle acceptance remains OPEN.

---
### 2026-10-26 — Existing-plan projection retry and reconciliation regression

- Source review confirmed `ProjectControlPlaneMaterializer.reconcile_workspace_files(project_id)` already rebuilds workspace plan files from the durable Control Plane payload; this capability is reused rather than duplicated.
- Added `test_existing_control_plane_projection_failure_preserves_state_and_reconciles` in `backend/tests/test_project_creation_admission.py` and committed it as `3bc5b498a30f2bf1184de1fa56dc14f625307be4`.
- The test covers a missing plan projection, failure during an existing-plan retry, preservation of previously admitted state, explicit reconciliation, and a successful idempotent retry.
- **Validation:** Developer-reported 4/4 admission tests were from before this new regression; the new test remains NEEDS-LOCAL-VALIDATION. No tests were executed by the assistant.
- **Next:** Run the focused admission suite, then the Project/Task API regression suite listed in `docs/history/VALIDATION_LOG.md`. If green, record the exact local output. Then inspect Task API terminal conversation persistence/restart behavior. .

---

### 2026-10-26 — Post-persistence admission compensation regression

- Added `test_workspace_projection_failure_after_control_plane_persist_compensates_new_admission` to `backend/tests/test_project_creation_admission.py`.
- It injects failure in workspace projection after Control Plane persistence and asserts rollback of newly admitted project and workspace state.
- Commit: `d779670abb9dab64f6317ac504f3ce20b3835ed0`.
- **Validation:** Pending local execution; the developer-provided 27-test run happened before this addition.
- **Next:** Run the focused admission suite and the agreed Project/Task regression suite locally. If it passes, inspect existing-plan projection failure/retry and reconciliation behavior; do not treat this test as full Project/Task lifecycle acceptance.



### 2026-10-26 — Project/Task admission source audit

- **Baseline:** `main` HEAD before this documentation batch: `b975694bc095a5e9c730ae4cb2b67f9d3eddfeb5`.
- **Scope:** read the current project rules, checklist, root/project context, validation/changelog history, Native Inference self-contained contract, and current Provider/Project/Task admission source and direct tests.
- **Findings:** Provider project plans use the dedicated admission boundary and are not queued to the ordinary RequestWorker. Durable plan creation is delegated to `ProjectControlPlaneMaterializer`; successful admission stops at `planning_review_required`. Task status reads/cancel requests trigger terminal conversation persistence.
- **Open:** local execution of the identified tests; atomicity/reconciliation across control-plane persistence and workspace plan-file projection; full Task API/conversation integration; process termination/relaunch recovery; clean-machine lifecycle E2E.
- **Validation:** source inspection only. No local test command, compile check, or `git diff --check` was executed; no PASS claimed.
- **Status:** Project/Task lifecycle acceptance remains OPEN.
- **Next task:** inspect and test the materializer's failure/retry behavior around control-plane persistence versus workspace-file projection, then validate Task API terminal conversation persistence with a real local focused suite.

### 2026-10-26 — Provider credential exception-chain validation follow-up

- **Changes:** Recorded developer-reported local validation for resolver and secret-store regression tests; no production code changed in this documentation-only follow-up.
- **Evidence:** From `backend/`, `python -m unittest tests.test_provider_credential_resolver tests.test_provider_secrets -v` reported 14 tests, `OK`; `python -m compileall -q agent/providers tests/test_provider_credential_resolver.py` and `git diff --check` reportedly completed without errors.
- **Evidence boundary:** The assistant did not execute these commands. The result covers the focused tests only and does not establish application-wide secret-safe logging.
- **Status:** Provider exception-chain regression: PASS (user-reported local validation). Broader logging/telemetry audit remains OPEN. Project plan persistence remains an audit target; do not infer acceptance from source inspection alone.
- **Next task:** Continue source-to-diagram audit of project-plan persistence and execution/restart boundaries, then select one concrete gap with a focused regression test.

### 2026-10-26 — Project restart recovery test assertion correction

- **Scope:** Replaced a tautological self-equality assertion with comparison against `ProjectExecutionState.initial(...)` in `backend/tests/test_project_execution_restart_resume.py`.
- **Commit:** `d65f3b2d83d41858a2831f4c6fe7c171bb6e37bc`.
- **Validation:** Not run by the assistant. Status: NEEDS-LOCAL-VALIDATION. Run the focused restart/resume and lifecycle persistence suites, compileall, and `git diff --check` from `backend/` as recorded in the validation log.
- **Scope limit:** Improves the test's assertion strength only; it does not accept the overall Project/Task lifecycle or prove restart E2E.

### 2026-10-26 — Project restart recovery validation update

- **Evidence:** Developer supplied local output from `backend/`: `python -m unittest tests.test_project_execution_restart_resume tests.test_project_lifecycle_persistence -v` — 24 tests in 0.041s, `OK`; targeted `compileall` and `git diff --check` returned without reported errors.
- **Status:** Focused restart/resume composer and lifecycle checkpoint persistence suites: PASS (user-reported local validation).
- **Limits:** The assistant did not execute these commands. Full Project/Task API integration, actual process termination/relaunch, clean-machine recovery, and end-to-end lifecycle acceptance remain OPEN.
- **Next:** Continue the Project/Task plan persistence source audit; only implement a bounded source-backed gap with a focused regression test.


### 2026-10-26 — Corrupt Workspace plan projection reconciliation (VALIDATION PENDING)

- **Gap:** the existing reconciliation regression covered a missing `project-plan.json`, but not a truncated/invalid JSON projection left by an interrupted write.
- **Change:** added `test_reconciliation_replaces_corrupt_plan_projection_from_durable_control_plane`; it corrupts the projection, invokes the existing materializer reconciliation method, and asserts the file exactly matches the durable Control Plane plan (excluding lifecycle metadata) while durable state remains unchanged.
- **Validation:** pending developer-local unittest, compile and diff checks. No PASS is claimed. Project/Task lifecycle acceptance remains OPEN.
- **Test commit:** c1b10b2b2b189c1ddb86011df9bbdfaec88cffa5.


### 2026-10-26 — Reconciliation symlink-boundary regression (FOCUSED TEST PASS; BROADER CHECKS PENDING)

- **Scope:** added `test_reconciliation_rejects_symlinked_plan_projection_without_touching_target` to `backend/tests/test_project_creation_admission.py`.
- **Expected invariant:** reconciliation may atomically repair a corrupt regular canonical `project-plan.json`, but must fail closed for a symlink and leave the linked outside target unchanged.
- **Implementation:** test-only; existing `WorkspaceManager.persist_project_plan_files` already rejects symlink targets before repair.
- **Developer-reported validation:** `python -m unittest tests.test_project_creation_admission -v` passed 7/7 tests in 0.033s, `OK`, including both projection-recovery regressions. Evidence is user-supplied; the assistant did not independently run it.
- **Still required:** focused six-module Project/Task suite, targeted `compileall`, and `git diff --check` for this revision.
- **Commit:** `cd58bf58263e818f70d7ecf5b01045200d9d7058`.
- **Status:** focused admission test PASS; broader checks pending. Project/Task lifecycle acceptance remains OPEN.

- **Scope:** added `test_reconciliation_rejects_symlinked_plan_projection_without_touching_target` to `backend/tests/test_project_creation_admission.py`.
- **Expected invariant:** reconciliation may atomically repair a corrupt regular canonical `project-plan.json`, but must fail closed for a symlink and leave the linked outside target unchanged.
- **Implementation:** test-only; existing `WorkspaceManager.persist_project_plan_files` already rejects symlink targets before repair.
- **Validation:** not run by the assistant; focused admission suite, six-module Project/Task suite, targeted compileall and `git diff --check` are required locally.
- **Commit:** `cd58bf58263e818f70d7ecf5b01045200d9d7058`.
- **Status:** NEEDS-LOCAL-VALIDATION. Project/Task lifecycle acceptance remains OPEN.
