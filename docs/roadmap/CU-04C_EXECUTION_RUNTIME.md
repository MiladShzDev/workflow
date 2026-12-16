## 2026-11-02 — Explicit macOS input target binding and Unicode text transport (SOURCE UPDATED; CU-BD-03A VALIDATION PENDING)

- \`CLICK\`, \`TYPE_TEXT\` and \`PRESS_KEY\` proposals continue to require an exact \`target_application\` process name. Click/key input resolves exactly one matching System Events process, checks frontmost state and dispatches through that process object.
- \`TYPE_TEXT\` now uses the trusted Swift/CoreGraphics helper. In one managed ProcessManager child it resolves the exact target process through System Events, verifies frontmost/live identity, preflights event-posting permission and posts bounded Unicode events to that PID without relying on the active keyboard layout.
- The approved proposal digest still binds the exact target and text. Helper completion reports only \`helper_completed\`; it does not prove that the UI visibly inserted the text. The helper does not read or mutate the shared clipboard and does not perform hidden screenshots/OCR.
- Focused Backend tests, compileall, packaged macOS backend build and controlled live TextEdit Unicode verification have **NOT RUN** after this source update. Keep \`enabled=False\` and \`execution_enabled=False\` unchanged.

---

## 2026-11-02 — CU-04C live macOS Debug, managed process lifecycle and Workspace regression (USER-REPORTED LOCAL PASS; FULL ACCEPTANCE OPEN)

### Latest local acceptance evidence

- [x] Real macOS Debug Calculator launch/focus/close checks returned verified application state through `MacOSComputerAdapter(process_manager=ProcessManager())`.
- [x] READ_SCREEN returned a valid PNG through the real adapter (**1,756,931 bytes** in the final probe; an earlier run reported 1,865,448 bytes).
- [x] ProcessManager cancellation and timeout probes both cleaned up all active child processes; the focused ProcessManager / execution-use-case / approval-API regression command passed **39/39**.
- [x] Workspace regression command passed **53 tests + 2 subtests** across Workspace contracts/publication/visibility, TerminalProcessBoundary, composition, Action integration and adapter hardening.
- [x] Terminal-context Screen Recording and System Events probes returned success.
- [ ] Independently verify TCC permissions for the Flutter app identity and packaged Release app.
- [ ] Exercise permission-denied behavior and verify fail-closed error propagation without bypassing TCC.
- [ ] Independently observe the resulting UI state for click/type/key actions; helper exit status alone is not effect verification.
- [ ] Complete final security review, including packaged-app boundary and end-to-end execution lifecycle.
- **Evidence classification:** all PASS results above are developer-reported local terminal output; not independently executed here.
- **Status:** macOS Debug and Workspace checks have meaningful local PASS evidence, but CU-04C remains **PARTIAL / NOT ACCEPTED**. API composition remains `enabled=False`; `execution_enabled=False` remains unchanged. Do not activate OS Actions.

---

## 2026-11-02 — CU-04C focused Backend validation result (USER-REPORTED PASS; LIVE MACOS ACCEPTANCE OPEN)

- [x] Run `tests.test_macos_computer_use_verification` — 7/7 PASS.
- [x] Run `tests.test_process_manager`, `tests.test_macos_computer_use_adapter`, `tests.test_computer_use_execution_use_case`, and `tests.test_computer_use_approval_api` — 66/66 PASS.
- [x] Run `python -m compileall agent api tests` — PASS.
- [ ] Run the opt-in real macOS Debug smoke test with real TCC permissions.
- [ ] Validate live launch/focus/close verification, Screen Recording permission behavior, timeout and controlled cancellation behavior.
- [ ] Run Workspace non-regression tests, including the Workspace-rooted TerminalProcessBoundary.
- **Evidence:** developer-supplied local terminal output; 73 focused tests total. This is not independent runtime acceptance.
- **Safety:** keep API composition `enabled=False` and `execution_enabled=False`; do not activate OS Actions.

---

## 2026-11-02 — macOS managed cancellation + post-action verification (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- [x] Keep Chat execution disabled and preserve one-approved-proposal/one-Action semantics.
- [x] Route macOS helper execution through the shared request-scoped ProcessManager; cancellation remains bound to the exact parent request ID.
- [x] Add regression coverage that invokes ComputerUseActionExecutor and terminates its exact managed helper process through ProcessManager.cancel.
- [x] Return explicit verification metadata for launch (process exists), focus (frontmost), and close (process absent).
- [x] Mark pointer/keyboard helper success as helper_completed only; do not claim visual/UI-state verification.
- [x] Keep READ_SCREEN as a separate approved Action; no hidden screenshot/OCR verification is introduced.
- [ ] Run focused Backend tests and compileall locally.
- [ ] Validate live macOS app launch/focus/close verification and cancellation with Debug Backend, including permission-denied and timeout behavior.
- [ ] Run the Computer Use API cancellation/status tests and Workspace non-regression.
- **Status:** source updated on main; local validation pending. API execution remains disabled (enabled=False); execution_enabled=False is unchanged.

---

## 2026-11-02 — Chat proposal cancellation UI wiring (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- [x] Add authenticated Desktop cancellation client for the existing proposal-scoped API route.
- [x] Wire Cancel from Chat proposal card through AgentHome to the authenticated client; guard duplicate submissions and expose an in-flight state.
- [x] Preserve `outcome=unknown` after cancellation and communicate that helper termination does not prove rollback of an OS side effect.
- [x] Retain explicit execution status refresh and structured terminal result rendering.
- [ ] Run focused Flutter service and timeline tests locally; run the full Flutter suite.
- [ ] Validate the cancellation UI against a controlled macOS Debug session after the Backend cancellation path is accepted.
- **Status:** Execute/Status/Cancel source wiring is present; local validation pending. Backend execution remains disabled (`enabled=False`); no OS Action is enabled by this UI change.

---

## 2026-11-01 — Batch 2 Cancellation UI Integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Desktop now tracks the active request ID for Local Ollama/GGUF generation as well as Task API-backed provider requests. The Cancel control is disabled until the Local user turn is persisted and the request ID is available; a progress state prevents duplicate cancellation submissions.
- Local generation sends its opaque `request_id` even when Computer Use is disabled. Backend registers the request in the existing RequestStateManager, transitions it through queued/running/completed/failed/cancelled, and reuses the existing `POST /api/v1/task/{request_id}/cancel` endpoint.
- Added a request-scoped Local inference coroutine registry. Task cancellation signals the matching active handler. GGUF cancellation kills and awaits the exact `llama.cpp` child; Ollama cancellation closes the in-flight HTTP request and does not claim rollback of daemon-side computation.
- Late Local inference responses/errors are ignored in Desktop after Backend-confirmed cancellation. Cancellation is not reported as successful unless the same request ID is confirmed in cancelled state.
- Regression tests added for ordinary Local request registration, registry identity/races, Task API cancellation fan-out, Flutter request-ID propagation, TaskService cancellation response validation, and AgentHome Cancel-control enable/progress widget coverage. **Tests have NOT been run locally; no PASS is claimed.**
- Canonical Desktop lifecycle: `docs/desktop/LOCAL_INFERENCE_CANCELLATION.md`. Source implementation tip before documentation synchronization: `0006e17f06eb6304083241114334577d613962bc`. Computer Use proposal approval remains review-only and OS Action execution remains disabled.

# CU-04C — Trusted Execution Runtime

**Status:** DIRECT BACKEND VALIDATION PASS (USER-REPORTED) · EXECUTION STILL DISABLED

> **Current status — 2026-11-01:** Source includes AgentContainer composition and authenticated Execute/Status routes. The API composition passes `enabled=False`, so no OS Action is dispatched. Older checklist/history statements in this roadmap that say the use case is unwired or that Execute/Status routes do not exist are superseded. This roadmap records the development sequence; the full source inventory and remaining gaps are in `docs/history/COMPUTER_USE_FULL_REPOSITORY_AUDIT_2026-11-01.md`.

## Entry criteria

- [x] CU-04A approval claim / finish / startup recovery source exists.
- [x] CU-04B authenticated local Desktop boundary source exists.
- [x] Developer-reported CU-04B local Debug validation is recorded.
- [x] Repository inventory of approval store, ActionExecutor, ComputerUseEngine, macOS adapter, workflow orchestrator and RequestWorker is documented.
- [x] Execution Runtime contract drafted.
- [ ] Contract review and acceptance criteria approved.\n- [x] Add a shared RequestStateManager lock for cancellation and approval claim; persist an execution-admitted fence before releasing the lock. Cancellation is rejected after admission. Local race tests still required.
- [x] Typed single-action execution request/result, bounded coordinator and disabled-by-default use case source added.\n- [x] Direct Backend tests added for canonical ActionExecutor dispatch, replay, digest/identity checks, cancellation and unknown timeout outcomes.\n- [x] Local validation of the new direct Backend tests (36/36 PASS; developer-reported, 2026-11-01).
- [x] Add authenticated execute/status API routes; execute route is wired to a disabled-by-default use case and cannot dispatch OS actions yet.
- [ ] Confirmed macOS cancellation and bounded non-blocking execution implemented.
- [ ] Concurrency, replay, crash/restart and failure tests pass locally.
- [ ] Flutter integration and controlled macOS E2E pass locally.
- [ ] Workspace non-regression evidence recorded.

## Architectural constraints

- Exactly one proposal and one explicit approval authorize exactly one Action.
- Server-side proposal data is authoritative; clients cannot submit executable parameters at execution time.
- Claim before side effects; persist result with execution-ID fencing.
- Unknown outcomes are terminal for automatic retry: never replay.
- Dispatch only through ActionExecutor → ComputerUseEngine → trusted injected adapter.
- Do not reuse multi-step workflow orchestration for per-action Chat approvals.
- Keep the approval JSON store single-process only until a cross-process-safe store exists.
- Keep OS Action execution disabled until local validation and macOS acceptance pass.

## Canonical contract

`docs/backend/COMPUTER_USE_EXECUTION_RUNTIME_CONTRACT.md`

## Next implementation batch

Next: add deterministic concurrent cancel-vs-admission tests, validate persistence-failure behavior and crash/restart semantics, then implement cooperative OS-operation cancellation. Execute API remains disabled pending local acceptance.


## Current implementation boundary

The typed use case is composed through AgentContainer and the authenticated API exposes Execute/Status routes, but execution remains disabled by default. The coordinator reserves bounded capacity before consuming an approval and retains capacity for a timed-out worker until its thread exits. RequestStateManager now serializes cancel() with the durable approval claim and persists a per-request execution-admitted fence; cancel() refuses cancellation after that fence is committed. This prevents a successful cancellation response from racing past an accepted Action. The new concurrency/persistence behavior still requires local tests; it is not yet accepted as validated.


## Local validation evidence — 2026-11-01

Developer-reported command from `backend/`:

```bash
python -m unittest tests.test_computer_use_execution_use_case tests.test_computer_use_approval_execution_claim tests.test_computer_use_approval_store tests.test_computer_use_action_integration -v
python -m compileall agent api tests
```

Result: **36/36 tests PASS** (`OK`); compileall completed without reported errors. Evidence is developer-supplied, not independently executed here. This validates only the direct Backend slice. The use case is composed and Execute/Status routes exist, but the API keeps execution disabled. The then-current validation report does not establish OS execution acceptance.


## 2026-11-01 — Atomic admission source update (VALIDATION PENDING)

- Added RequestStateManager lock shared by cancellation and the durable approval claim callback. A committed execution-admitted marker is persisted before the lock is released; cancellation is rejected after admission.
- ComputerUseExecutionUseCase now requires an explicit atomic admission callback. AgentContainer composes the use case with the canonical ActionExecutor, RequestStateManager, bounded coordinator, and conversation-ownership lookup.
- Added authenticated POST execute and GET execution-status routes. They are wired to the use case but the use case is hard-disabled in the API composition; no OS Action can execute through these routes yet.
- Updated direct use-case tests to provide the admission contract and changed the cancellation race case to assert that cancellation wins before the approval is claimed.
- Source commits: `caecfe606433c382fe7d374368c5fdb5df69c2d9`, `b464b51a915b46183feac3640d7707ff214c3657`, `cc3106ba97e1d7a178aef76e9d810206866e5c83`, `d644543ad6c478c6704b2d46b8dd361ac63fc64f`, `1b9a142d7dd217d9cd10cca05006aad19b5a6e8b`, `319b4224a09d9bb52379d639d326337f0a667ae5`.
- NOT RUN: Backend focused/full tests, Python compileall, Flutter tests/analyzer, macOS build/manual UI, actual OS cancellation/permissions, and Workspace regression. No PASS is claimed.
- Remaining blockers: add and run deterministic manager-level race tests (including store-save failure), implement cooperative cancellation for OS subprocesses, connect Flutter controls/status UI, run restart/failure/concurrency integration tests, and perform controlled macOS plus Workspace validation.


## 2026-11-01 — cancel/admission race tests and Desktop execution client (SOURCE UPDATED; VALIDATION PENDING)

- Added deterministic RequestStateManager tests for cancel-before-admission, admission-before-cancel, and admission-fence persistence failure. The persistence-failure test asserts that the approval claim is returned only to the internal caller and that no admission fence is published; cancellation remains possible because execution was not admitted.
- Added authenticated Flutter service methods for POST execute and GET execution status. The client validates the response contract and accepts only the currently fail-closed `execution_enabled: false` state; it does not retry and does not expose an OS-cancel operation because the Backend contract has no cooperative cancellation endpoint.
- This is service-layer connectivity only. The conversation proposal card does not yet expose execution state/actions, and the API runtime remains disabled.
- NOT RUN in this editing environment: Backend tests/compileall, Flutter tests/analyzer, macOS build, Accessibility/Screen Recording permission tests, click/type/read-screen acceptance, and Workspace regression.
- No PASS is claimed. Do not enable execution until local validation and controlled macOS acceptance are complete.

## 2026-11-01 — Focused cancellation/admission and Desktop auth tests validated

- [x] Local cancellation/admission regression tests: **18/18 PASS** (developer-reported); includes cancellation before admission, cancellation rejected after durable admission fence, and fence-persistence failure.
- [x] Python compile check: `python -m compileall agent api tests` completed without errors (developer-reported).
- [x] Focused Desktop BackendSupervisor tests: **3/3 PASS** (developer-reported) after commit `d2320fc631aa1451207a7d6b152011b5a0c48999`.
- [ ] Rerun the full Flutter suite; the earlier full run had three failures in this test file before the auth-aware test fix.
- [ ] Resolve/review existing Flutter analyzer warnings and rerun analyzer.
- [ ] Complete macOS Debug/Release validation, local auth handshake checks, permission-gated UI observation, and safe cancellation tests.
- [ ] Implement and validate cooperative cancellation before any OS execution enablement.
- **Status:** focused tests PASS; CU-04C remains PARTIAL / NOT ACCEPTED. Execute API remains hard-disabled and no OS Action can be dispatched.


## 2026-11-01 — Batch 2 cancellation UI / local inference focused validation

- [x] Backend cancellation registry, Task API fan-out, and Native Inference API focused tests: **41/41 PASS** (developer-reported).
- [x] Backend `python -m compileall agent api tests`: completed without reported errors (developer-reported).
- [x] Flutter NativeInferenceService, TaskService, and AgentHome cancellation widget tests: **63/63 PASS** (26 + 35 + 2; developer-reported).
- [ ] Review the 34 Flutter analyzer warning/info findings; no error-severity findings were shown, but analyzer is not clean.
- [ ] Run full Backend/Flutter suites and complete macOS Debug/Release, device-level cancellation, and Workspace regression acceptance.
- **Status:** Batch 2 focused local test targets PASS; analyzer cleanup and broader product acceptance remain open. OS Action execution remains disabled.
- Detailed evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-01 — Batch 2 focused tests and analyzer cleanup follow-up

- [x] Focused Backend cancellation/native-inference tests: **41/41 PASS** (developer-reported); Backend compileall completed.
- [x] Focused Flutter cancellation tests: **63/63 PASS** (developer-reported).
- [x] Analyzer source follow-up committed: async BuildContext guards, dead Native Inference code, deprecated opacity/state APIs, and TaskService null-aware entry.
- [ ] Rerun `dart format`, focused Flutter tests, full Flutter suite and `flutter analyze` against the updated source.
- [ ] Run the full Backend suite and compileall against the current checkout.
- [ ] Complete macOS Debug/Release builds and manual Ollama/GGUF cancellation acceptance on-device.
- [ ] Complete Workspace regression checks and retain OS Action execution disabled.
- **Status:** focused tests pass on the pre-cleanup code; analyzer cleanup source is updated but unvalidated. Full product acceptance remains OPEN.
- Evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-01 — GGUF cancellation cleanup test coverage added

- Added two mocked subprocess cancellation tests in `backend/tests/test_gguf_inference.py` for child kill/reap and the `ProcessLookupError` already-exited case.
- Commit: `7d228c63d0fffbc9c1f42058434282cc5b93017c`.
- [ ] Run `python -m unittest tests.test_gguf_inference -v` locally; these tests were added after the 41-test Batch 2 validation run.
- [ ] Verify real Ollama request cancellation and GGUF process termination on macOS with a controlled test prompt/model.
- **Status:** test coverage added, not yet validated. Do not interpret mocked subprocess tests as macOS acceptance.


## 2026-11-02 — Batch 3 Execution Result & Observation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- [x] Persist bounded structured `ActionResult.data` for successful execution, fenced by the exact execution ID and included in terminal idempotency comparison.
- [x] Extend the typed execution result and authenticated Execute/Status API with execution ID, result payload and start/finish timestamps.
- [x] Render structured execution details and PNG READ_SCREEN observation in the Desktop proposal card.
- [x] Add Approval Store regression tests for durable result-data round-trip and payload validation.
- [ ] Run new and existing focused Backend tests, full Backend suite and compileall locally.
- [ ] Run focused Flutter timeline tests, dart format, full Flutter suite and flutter analyze locally.
- [ ] Verify authenticated API status reload, image payload transport limits, macOS Screen Recording behavior and Workspace non-regression.
- **Status:** source updated on `main`; validation pending. API composition remains `enabled=False`; no OS Action execution is enabled or accepted.


- [x] Add UI-side Base64/decoded-size bounds and PNG-signature validation before rendering READ_SCREEN observations.
- [x] Add malformed and oversized observation widget regressions.
- [ ] Run the new focused Flutter tests and formatter locally; rerun full Flutter suite and analyzer as required.
- **Follow-up status (2026-11-02):** source committed on `main`; local validation is pending. This hardening does not enable OS execution.
