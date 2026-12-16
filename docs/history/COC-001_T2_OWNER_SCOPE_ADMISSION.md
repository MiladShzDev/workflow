# COC-001 / T2 — Canonical Memory Owner Admission

## 2026-12-03 — COC-001 T2 focused local validation PASS (DEVELOPER-RUN)

Extended the corrective batch after reviewing the developer's exact 89-test/Ruff output. Feedback-ledger validation now rejects custom event/payload mappings as malformed ledger data while allowing feedback dictionary subclasses to reach the intended validation/projection fail-closed boundaries. Recovery inspects dictionary-subclass Request snapshots inside its guarded per-candidate path; regression fixtures now include the required approval digest and Session revision, and isolate terminalization-adapter failure from feedback-schema validation. The capability-failure test now mocks the decomposer method correctly. Ruff findings addressed in the reported scope: three justified broad-exception suppressions at fail-closed boundaries, `RuntimeError` → `TypeError` for a non-callable admission capability, import ordering, and two combined context-manager statements. Commits: `6ef6a6596986ca8531426483bb4a148dde59ace4`, `085e8e2b365556ebc00f0cedf82c3c88a4e5ab66`, `7f85cb8027dc494b63415263b087654f1358d670`, `c43511fe109f172aa47f5fbbe72a37077bfe38a9`, `a2a62f792c74876350a315c72fd39ac749548b6e`, `c345278f52549aed073a1377233b216c8b620232`. No owner-scope contract or Action execution boundary changed. The final developer-local focused unittest, Ruff and compileall commands have now passed; detailed evidence is recorded in Section 4 and docs/history/VALIDATION_LOG.md. T2's scoped validation gate is closed.


## 2026-12-03 — COC-001 T2 feedback recovery corrective source fixes (HISTORICAL; VALIDATION LATER PASSED)

Corrected two confirmed issues on `main`: the live feedback-resume path now classifies a non-canonical event-ledger container as `COMPUTER_USE_FEEDBACK_EVENT_LEDGER_INVALID` (rather than an entry-read failure), and the capability-failure regression now installs an explicit `Mock` for the decomposer method before configuring its exception. Commits: `0fe471118c9f2ebb2ddf3a1f232fd5cd16aca954`, `43de29d6a00d28461497d650332a2efd6d247668`. No COC-001 owner-scope semantics or Action execution boundaries changed. At the time of this corrective-source entry, local validation had not yet been rerun. The later developer-reported PASS is recorded in Section 4 and the validation log.


**Contract:** COC-001 — Context Ownership and Provider Isolation  
**Decision:** ADR-131  
**Branch:** main  
**Source status:** IMPLEMENTED IN SOURCE  
**Local validation:** PASS — developer-reported macOS unittest, Ruff and compileall  
**Acceptance:** T2 scoped acceptance COMPLETE

## 1. Scope delivered

T2 establishes one canonical Backend owner identity for every Request:

- `conversation` — exact validated Conversation ID.
- `project` — exact validated Project ID.
- `ephemeral` — request-local, with no durable Conversation or Project context.

The canonical value is persisted in Request state as:

```json
{"kind":"ephemeral","owner_id":null}
```

Conversation and Project use their exact ID as `owner_id`. Conversation and Project IDs are mutually exclusive.

## 2. Source changes

### Canonical identity and Request persistence

- Added `backend/agent/core/memory_owner_scope.py` with immutable `MemoryOwnerScope` and `MemoryOwnerKind`.
- Scope decoding is strict; unknown keys/kinds, non-canonical IDs and malformed owner identities are rejected. RequestWorker also checks that mirrored Request owner fields still agree with the canonical scope.
- Project owner IDs are bounded and cannot be path components or contain path separators.
- `RequestStateManager.create()` resolves and persists the owner scope, mirrors the exact owner ID into the existing Request fields, and rejects conflicting/mismatched owner arguments.
- Requests created without either owner now persist Ephemeral scope. Legacy in-flight Requests without the new field resolve from their existing Conversation/Project ID; legacy unscoped Requests resolve to Ephemeral.
- Local Computer Use registration is explicitly Ephemeral; Main Chat Computer Use Requests created through TaskRunner remain Conversation-owned.

### API admission

- `POST /api/v1/task` rejects simultaneous `conversation_id` and `project_id`.
- Conversation IDs continue to be validated through ConversationStore before dispatch.
- Project IDs are validated using ProjectManager's existing path-safe validator and must refer to an existing Project before dispatch.
- Unscoped Task API requests are Ephemeral; explicit Project requests pass their exact Project ID into TaskRunner.
- Provider Panel cloud `POST /api/v1/providers/{provider}/send` explicitly creates an Ephemeral Request and submits with no Project ID. It no longer supplies `project_id="default"`.

### Worker and Engine handoff

- TaskRunner derives owner scope before Request creation, binds it to deferred identity checks, and submits only the exact Project ID for Project-owned Requests.
- Project Resume Build Requests are tagged with their exact Project owner.
- Computer Use feedback continuation no longer supplies the default Project ID.
- RequestWorker resolves the immutable scope from Request state. Project scope requires an exact matching Project ID; Conversation and Ephemeral scopes call ExecutionEngine with no Project ID and `persist_project_context=False`.
- ExecutionEngine accepts an ownerless transient execution identity. Its transient branch does not resolve or load ProjectContext.

### Regression source added/updated

- `backend/tests/test_memory_owner_scope.py`: factories, strict serialization, mutually exclusive IDs, invalid IDs, default Ephemeral Request state, explicit Project Request state and mismatched scope rejection.
- `backend/tests/test_request_worker_context_scope.py`: Conversation, Ephemeral, exact Project and mismatched Project ID behavior.
- `backend/tests/test_api_task_memory_owner_admission.py`: unscoped Task, exact existing Conversation forwarding, conflicting IDs, invalid/missing Project and exact existing Project forwarding.
- `backend/tests/test_api_provider_queue_saturation.py`: Provider Panel Request is Ephemeral and submits without a Project ID.
- `backend/tests/test_task_runner_computer_use_feedback_recovery.py`: continuation submission expects no implicit Project ID.

## 3. Safety and compatibility boundaries

- No existing Conversation or Project records were deleted, migrated or rewritten.
- No default Project data cleanup was performed.
- Project execution remains available only with an explicit, existing Project ID or through the existing Project Resume Build boundary.
- Conversation transcript admission and terminal persistence remain unchanged.
- Provider output, ActionProtocol, ActionValidator, ActionExecutor, cancellation, timeout and request concurrency policies were not redesigned.
- This is Backend owner admission only. T3 remains responsible for complete context-projection enforcement; T4 remains responsible for fresh remote WebView threads.

## 4. Validation boundary

**Developer-reported local validation (macOS, CPython 3.14, Backend virtual environment; after pulling origin/main):**

- The six-module focused unittest selection completed **89 tests, OK** (0 failures, 0 errors). The developer ran it twice; both runs reported 89 tests and `OK`.
- The exact targeted Ruff command below reported **All checks passed!**
- `python -m compileall -q agent api tests` completed without errors/output.

Expected error-level diagnostics from negative-path regression cases were emitted in the unittest output; the runner nevertheless completed with `OK`. They are exercised fail-closed paths, not test failures.

This evidence validates only the focused T2 Backend unittest selection, the listed Ruff targets and Backend compileall scope. Flutter tests/analyzer, live WebView/macOS behavior and full COC-001 acceptance are not implied. GitHub Actions is not treated as project validation.

The exact commands reported by the developer were:

```bash
cd backend
python -m unittest tests.test_memory_owner_scope tests.test_request_worker_context_scope tests.test_api_task_memory_owner_admission tests.test_api_provider_queue_saturation tests.test_api_task_queue_saturation tests.test_task_runner_computer_use_feedback_recovery
ruff check agent/core/memory_owner_scope.py agent/core/request_state.py agent/task_runner.py agent/execution/request_worker.py agent/execution/execution_engine.py api/task.py api/providers.py tests/test_memory_owner_scope.py tests/test_request_worker_context_scope.py tests/test_api_task_memory_owner_admission.py tests/test_api_provider_queue_saturation.py tests/test_task_runner_computer_use_feedback_recovery.py
python -m compileall -q agent api tests
```

If any command fails, T2 remains unaccepted until the failure is diagnosed and the same focused suite is rerun.

## 5. T2 disposition

**Source implementation: COMPLETE. Focused local validation: PASS.**  
**COC-001 T2 scoped acceptance: COMPLETE.**  
**Next:** T3 — Context Projection Enforcement. This does not mark the overall COC-001 workstream complete; T3–T7 remain separate work packages.

## 6. Follow-up — canonical Mapping boundaries

Developer-reported local focused unittest result after the prior corrective batch: 89 tests ran, 87 passed, and 2 failed. The remaining cases showed that custom `dict` subclasses were accepted at two proof boundaries. The source now requires an exact built-in Request snapshot before Request field access and an exact built-in feedback dictionary during durable event-candidate validation. The expected classifications remain `request_not_resumable` and `feedback_event_ledger_unavailable`; no owner-scope semantics or Action execution boundary changed.

Source commit on `main`: `3fc4bdf78b3a0c6169a9d1349d5ed31a6331f318`. This was the pre-final correction state; its pending validation was superseded by the subsequent commits `2327c153` / `5a429410` and the developer-reported successful rerun recorded in Section 4. **Historical status: PENDING at that time; current T2 focused validation: PASS.**

## 7. Follow-up — guarded custom Mapping access

The developer's next local run on the preceding revision reported 89 focused tests with 3 failures. Targeted Ruff passed (`All checks passed!`) and `python -m compileall -q agent api tests` completed without errors. The failures showed that requiring exact built-in dictionaries at the outer Request/feedback snapshot boundary prevented intentionally hostile `dict` subclasses from reaching the guarded field-read and projection paths. The implementation now accepts dictionary subclasses but catches accessor exceptions before Session reads, before durable claims, and during feedback validation/projection. Non-dictionary envelopes and payload mappings remain rejected. The feedback accessor regression now asserts the correct validation-stage failure classification.

Source commit on `main`: `2327c153dfacf85091e89c113b3a7b8a25f8dad6`; regression test commit: `5a4294105ecb49243de8fea751f0e5274cced6ba`. The reported Ruff/compileall results apply to the prior revision only. **Post-fix local validation:** superseded by the developer-reported PASS recorded in Section 4 and docs/history/VALIDATION_LOG.md.
