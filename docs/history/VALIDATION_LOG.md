## 2026-11-15 — ADR-080 CU-A postcondition capture unexpected-exception regressions (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Changed `TaskPostconditionEvidenceCapture` to convert unexpected ordinary adapter exceptions and persistence exceptions into fail-closed unverified results with empty evidence IDs. `MacOSAdapter.capture_task_postcondition` also fails closed for unexpected ordinary native-helper exceptions.
- Added tests for unexpected adapter and persistence exceptions.
- Source commits: `2081345bcd56df2f728051f325dc7e287333ea8a`, `24910545bcd39382e69ca220a26c7f8b2cee2a44`; test commit: `f0a858b0adae50ab2389a17104ef190080dbef35`.
- Required local validation from `backend/`: rerun the focused four-module pytest suite and targeted `compileall` commands from the preceding entry.
- No PASS is claimed for this change yet. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store reader serialization (DEVELOPER-REPORTED LOCAL PASS)

- Working directory: `backend/`.
- Command:
  ```bash
  pytest -q \
    tests/test_task_completion_evidence_store.py \
    tests/test_task_postcondition_evidence_capture.py \
    tests/test_task_postcondition_verifier.py \
    tests/test_task_completion_finalizer.py
  ```
- Result: **47 passed, 14 subtests passed in 0.32s**.
- Command:
  ```bash
  python -m compileall -q \
    agent/computer_use/task_completion_evidence_store.py \
    agent/computer_use/task_postcondition_evidence_capture.py
  ```
- Result: completed without reported errors.
- This run includes the threaded regression proving `read_observation` waits on the shared Store lock while a multi-record batch is partially published.
- Evidence provenance: terminal output supplied by the developer. The assistant did not execute these commands; no exact local checkout SHA was supplied.
- Scope: focused Backend unit/regression tests and Python bytecode compilation only. No E2E, live macOS/TCC attribution, packaged-app or overall ADR-080 acceptance is claimed.
- Related source/test commits: `2ff3e458fe703a34c1a264d6eb84f39b41d00611`, `c3efb9622063d65bf636a2657ef90135c34789a8`.
- Status: FOCUSED LOCAL PASS (DEVELOPER-REPORTED). CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store reader serialization (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Source: `backend/agent/computer_use/task_completion_evidence_store.py`; regression: `backend/tests/test_task_completion_evidence_store.py`.
- Source/test commits: `2ff3e458fe703a34c1a264d6eb84f39b41d00611`, `c3efb9622063d65bf636a2657ef90135c34789a8`.
- Change: `read_observation` now shares the Store's process/thread lock with batch publication and startup recovery. This prevents a concurrent reader from seeing a record while a multi-record batch is only partially published.
- Regression pauses the first batch publication and verifies a concurrent read does not complete until publication is released.
- Required local validation from `backend/`: rerun the focused four-module pytest suite and targeted `compileall` commands recorded in the preceding entry. No PASS is claimed for this change yet.
- Status: SOURCE + REGRESSION COMMITTED / LOCAL VALIDATION PENDING. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A evidence batch rollback-recovery regression (DEVELOPER-REPORTED LOCAL PASS)

- Working directory: `backend/`.
- Command:
  ```bash
  pytest -q \
    tests/test_task_completion_evidence_store.py \
    tests/test_task_postcondition_evidence_capture.py \
    tests/test_task_postcondition_verifier.py \
    tests/test_task_completion_finalizer.py
  ```
- Result: **46 passed, 14 subtests passed in 0.24s**.
- Command:
  ```bash
  python -m compileall -q \
    agent/computer_use/task_completion_evidence_store.py \
    agent/computer_use/task_postcondition_evidence_capture.py
  ```
- Result: completed without reported errors.
- This run includes the new regression that simulates a publication failure followed by rollback failure, verifies that the transaction journal is retained, and verifies startup recovery by a subsequent Store instance.
- Evidence provenance: terminal output supplied by the developer. The assistant did not execute these commands; no exact local checkout SHA was supplied.
- Scope: focused Backend unit/regression tests and Python bytecode compilation only. No E2E, live macOS/TCC attribution, packaged-app or overall ADR-080 acceptance is claimed.
- Related source/test commits: `3e09db30062cc2c783a929f576e990ebe73ed287`, `d1775c21ca672ef2dc235f140b3d280b9624067c`.
- Status: FOCUSED LOCAL PASS (DEVELOPER-REPORTED). CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A Task evidence batch persistence (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Source changes: backend/agent/computer_use/task_completion_evidence_store.py and backend/agent/computer_use/task_postcondition_evidence_capture.py.
- Source commits: b50363c97e0d5ad6562fbe08e4b88003f6852f62, 9e5804cb11dc3eb1ca2958ca4579712740e868d1, c645e0a43beb4e9d39a799c5ead8fc1de652af81 and 9a1648f46e595a4113a026b8ae7b5fae6ec7e489. Test commits: f4f60a9545221f1c9ef33fb64765016b28adc460, 695a05cdf4b81e13565d273facde3bb512f97673 and 10080529549782cc5b5aa5a19322be9a5bd00ac9.
- Regression changes: backend/tests/test_task_completion_evidence_store.py and backend/tests/test_task_postcondition_evidence_capture.py.
- The Evidence Store now provides bounded multi-record publication with preflight validation, capacity/idempotency checks under one file lock, staging/fsync before publication, and rollback of records published by the current call if publication fails. A durable transaction marker allows startup to roll back an interrupted batch after process crash and remove abandoned staging files; malformed markers fail closed. The single-observation API remains compatible and delegates to the batch API.
- Developer-reported local validation of the previous batch-only implementation: 43 passed and 14 subtests; compileall passed. The newly added crash-recovery tests have not yet been run.
- Capture persists all Task postconditions through one batch call and fails closed with an empty evidence map on storage failure.
- Added tests for successful/idempotent batch writes, injected second-publish failure rollback, and the capture-level failure result/no leftover records.
- Local validation pending: from backend/, run pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py. The assistant has not run these tests. No E2E was run or introduced.
- Status: source and regression tests are committed to main; CU-A remains PARTIAL and CU-B remains BLOCKED. These changes do not close live macOS/TCC acceptance.

---

## 2026-11-15 — Desktop terminal-Request prompt cleanup regression validation (DEVELOPER-REPORTED PASS)

- From `desktop/`, developer ran `flutter test test/services/task_service_test.dart`: **36 tests passed** (`00:01 +36: All tests passed!`).
- Developer then ran `flutter test test/native_inference_service_test.dart`: **53 tests passed** (`00:01 +53: All tests passed!`).
- Initial `dart format --set-exit-if-changed` reported all 5 target files changed. Developer then ran `dart format` and received `Formatted 5 files (0 changed)`. Therefore the final formatter invocation confirms the five files are formatted; the initial check was not a clean check because it modified files.
- Test runs occurred before the final formatting invocation. Formatting should not alter behavior, but a post-format rerun of both test suites is not evidenced in this report.
- This evidence is developer-reported and does not include the exact local checkout SHA. It is focused Desktop Flutter test evidence only; no macOS/TCC/live E2E acceptance is implied.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Desktop terminal-Request prompt cleanup race (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

- Follow-up inspection found a capacity leak: `_cancelTaskAndReleaseComputerUsePrompt` removed the retained prompt only when the cancellation endpoint returned `cancelled`. If cancellation lost a race with an already-terminal Request (for example, Backend had already marked it `failed`), cancellation returned false and the exact prompt could remain retained indefinitely.
- The helper now checks the exact Request through `TaskService.getTaskStatus` after an unconfirmed cancellation and removes the prompt only if the Backend confirms that same Request is in a terminal status. Unknown/live/mismatched status keeps the prompt.
- Source commit: `abb54002d8f920d03b9800a2eefa511211401c0e`; focused TaskService regression commit: `6fdeac5661144d1cd7648fa98cbc48f3fd2400d2`.
- **Local validation pending:** from `desktop/`, run `flutter test test/services/task_service_test.dart` and `flutter test test/native_inference_service_test.dart`; run `dart format --set-exit-if-changed lib/main.dart lib/services/task_service.dart lib/services/native_inference_service.dart test/services/task_service_test.dart test/native_inference_service_test.dart` after formatting. No PASS is claimed for this follow-up yet.
- The preceding local report of 53 passing native-inference tests predates this follow-up source/test change. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Desktop cancellation-cleanup follow-up focused Flutter validation (DEVELOPER-REPORTED PASS)

- After the Local Computer Use cancellation-cleanup helper was committed in source commit `600e3930effc0a43252dc28274ca9fb3662975d3`, the developer reran from `desktop/`: `flutter test test/native_inference_service_test.dart`.
- Supplied terminal result: `00:01 +53: All tests passed!` — **53 tests passed**.
- This is focused Flutter unit/regression evidence for the supplied local checkout. No exact local checkout SHA was provided. The clean Dart formatter check remains pending; no formatter PASS is claimed.
- This does not establish Desktop/macOS E2E, live ScreenCaptureKit/TCC attribution, packaged-app behavior, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Desktop local cancellation cleanup fence (SOURCE COMMITTED; VALIDATION PENDING)

- Found four Local Computer Use failure/rejection paths that cancel the parent Task while leaving its retained prompt entry in the Desktop registry. These paths could consume bounded capacity even after Backend cancellation succeeded.
- Added `_cancelTaskAndReleaseComputerUsePrompt`: it removes only the exact Request prompt and only when `TaskService.cancelTask` confirms cancellation. If Backend cancellation fails, the context is retained; Operation-level cancellation remains separate and does not clear the parent Session prompt.
- Updated the four local admission/disclosure failure paths to use this helper. The explicit user cancellation path retains its existing confirmed-cancellation cleanup.
- Source commit: `600e3930effc0a43252dc28274ca9fb3662975d3`.
- The previously reported 53-test Flutter PASS predates this follow-up source change. Re-run focused Flutter tests and the clean Dart formatter check after formatting. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Desktop prompt-registry capacity fence: focused Flutter validation (DEVELOPER-REPORTED PASS)

- Developer ran from `desktop/`: `flutter test test/native_inference_service_test.dart` → **53 tests passed** (`00:01 +53: All tests passed!`).
- Developer then ran `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`. The formatter reported that all three files were formatted/changed (`Formatted 3 files (3 changed)`). Because the command modified files, this is **not yet a clean format-check PASS**; rerun the same command after formatting and confirm it reports zero changed files.
- Evidence is developer-reported from the local macOS checkout; no assistant-side execution or checkout SHA is claimed. Flutter focused test PASS is recorded; formatter clean-check remains pending.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A Desktop prompt-registry capacity regression (SOURCE COMMITTED; VALIDATION PENDING)

- Source/test commits: `79e06ffcdbf504d8655490f0b0f47903e5a9cff3`, `f115236cae28f3f7230da474268c5a8b8d114840`, `32825c7ff757065e036310e649904ea97b0c8bca`.
- Regression suite updated to assert that a full 32-entry prompt registry refuses a new Task context without evicting any existing entry; removing an exact Request frees capacity. Both Local and API entry points now handle refusal before Task/Session admission.
- **Not run by the assistant:** Flutter tests and Dart formatter. **Developer local validation required from `desktop/`:** `flutter test test/native_inference_service_test.dart`; `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`.
- Status: SOURCE COMMITTED / LOCAL VALIDATION PENDING. No PASS/FAIL evidence is claimed. CU-A PARTIAL; CU-B BLOCKED.

## 2026-11-15 — ADR-080 CU-A Desktop Request-context lifecycle bound (SOURCE COMMITTED; VALIDATION PENDING)

- Scope: desktop/lib/services/native_inference_service.dart, desktop/lib/main.dart, and desktop/test/native_inference_service_test.dart.
- Change: shared bounded prompt registry (default capacity 32) for Local/API Provider Session continuation; exact Request context removal after confirmed parent Task cancellation; Operation-level cancellation retains parent context.
- Regression coverage added: bounded insertion-order eviction; refreshing an existing key; explicit removal; invalid capacity/empty identity/content rejection.
- Required local commands (from desktop/):
  - flutter test test/native_inference_service_test.dart
  - dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
- Result: NOT RUN by the assistant; developer local validation pending. No PASS is claimed. This source change does not prove live macOS/TCC or Desktop E2E. CU-A remains PARTIAL; CU-B remains BLOCKED.
- Source commits: registry `0342c650eae0ed37399484db7595b4675e5daa67`; Desktop integration and parent-cancel cleanup `3d7fedcb38ca0e745df457edb55bbf0c91602cf3`; regression tests `4f5d4ad203cd4e93d027cff2d65db387a796a093`; test formatting `8335cd7ba55de7b90bd3ebf237a7ce04184a3402`.

---

## 2026-11-15 — ADR-080 CU-A completion Request/Session identity fence (FOCUSED LOCAL PASS; DEVELOPER-REPORTED)

- The developer ran the focused suite from `backend/` after syncing the source and regression-test commits on `main`.
- Command: `pytest -q tests/test_task_completion_finalizer.py tests/test_computer_use_session_store.py tests/test_task_completion_attestation_store.py tests/test_request_completion_guard.py tests/test_request_state_computer_use_completion.py tests/test_request_worker_task_completion_preparation.py tests/test_agent_container_computer_use_composition.py`.
- Result reported: **71 passed, 12 subtests passed in 0.62s**.
- This validates the focused Task completion finalizer, durable Session completion, attestation, Request completion guard/state, worker preparation and composition test set. It does not establish full CU-A acceptance or live macOS/TCC/E2E behavior.
- Source commits: `980727c187605d8a46215ee979e6fc1526da82d5`, `f095976f552f579cc80acf2710787ebc3a8a387f`; regression tests: `5b408e182c850eae26f6346225dfa4cf8ba64975`.
- **Status: FOCUSED PASS (developer-reported); CU-A remains PARTIAL; CU-B remains BLOCKED.**

## 2026-11-15 — ADR-080 CU-A completion Request/Session identity fence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Source commits on main: Task finalizer identity checks 980727c187605d8a46215ee979e6fc1526da82d5; SessionStore persistence-boundary identity check f095976f552f579cc80acf2710787ebc3a8a387f; regression coverage 5b408e182c850eae26f6346225dfa4cf8ba64975.
- Added fail-closed checks for request_id, conversation_id, provider, computer_use_provider_id, computer_use_model_id, computer_use_provider_fingerprint, and computer_use_enabled, before observation, after observation, before commit, and again under the Request completion guard at durable Session persistence.
- Regression tests cover each identity field drift, drift after attestation preparation, and persistence-boundary rejection without changing Session status.
- Required local command (from backend/):
  pytest -q tests/test_task_completion_finalizer.py tests/test_computer_use_session_store.py tests/test_task_completion_attestation_store.py tests/test_request_completion_guard.py tests/test_request_state_computer_use_completion.py tests/test_request_worker_task_completion_preparation.py tests/test_agent_container_computer_use_composition.py
- Result: NOT RUN by assistant; developer local validation pending. No PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Accessibility title-only fixture failure and correction (LOCAL RETEST PENDING)

- Developer-reported command from `backend/`: `pytest -q tests/test_macos_accessibility_observer.py`.
- Supplied result before correction: **1 failed, 16 passed, 1 skipped**. Failure: `test_title_only_electron_accessibility_tree_is_not_reported_complete` expected `unsupported` but received `complete`.
- Diagnosis from repository source: fixture encoded `"myagent\\\\nmyagent"` as a literal backslash-n sequence. The classifier correctly treated that non-title string as content; the fixture did not represent the actual newline-delimited Swift output.
- Test-only correction committed on `main`: `fafccdc4b3125d499ab9e35b36a6786320c1c34c`, using actual newline characters. No production code changed.
- **Status: FAIL before correction / RETEST PENDING.** No post-correction pytest or Swift type-check PASS is claimed. Developer must rerun the focused pytest and `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` locally.

## 2026-11-15 — VS Code/Electron title-only Accessibility result regression (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Source/test commit directly on `main`: `210d0306eede59daca9a76e958a69b4d1cb603ec`.

- Backend observation parsing now checks whether a `complete` AX result contains text beyond the focused-window title. If the only captured strings repeat the window title and the remaining elements are unlabeled native chrome, the result becomes `unsupported` with empty text/elements; window and process identity remain available for diagnosis.
- Added a focused regression using the observed `myagent` / unlabeled-button shape, plus a source guard preventing any `AXUIElementSetAttributeValue` or `AXManualAccessibility` write/enable path.
- The change does not enable Electron accessibility, activate/focus VS Code, or alter app settings. Electron's documented manual accessibility switch is a state mutation and remains out of scope.
- **Local validation required from `backend/`:** `pytest -q tests/test_macos_accessibility_observer.py`; `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`. The assistant did not execute these commands. Live VS Code re-observation is also pending.
- This correction prevents a title-only result from being mislabeled as complete; it does not make VS Code expose its editor tree. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 macOS Runner test-target compile failure: stale backend locator tests removed (LOCAL RETEST PENDING)

- Developer supplied an `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS'` log. The attached full log's actual Swift diagnostics are three `Cannot find 'DevelopmentBackendLocator' in scope` errors in `RunnerTests.swift` (the tests that assert checkout virtualenv discovery, symlink rejection and incomplete-checkout rejection). Build failed before XCTest execution.
- Repository inspection at the then-current `main` showed no `DevelopmentBackendLocator` implementation in the complete tracked tree, and no production call site. Current Debug startup explicitly expects developers to start the source-checkout backend externally; the three old tests were orphaned from that design.
- Corrective change: removed only those three obsolete locator tests. No production backend-launch behavior or runtime artifacts were changed.
- The user's short terminal summary also mentions `OperationVisualCaptureTaskRegistry` missing `values`/`removeAll` members; those exact diagnostics do not appear in the attached full log. Current `AppDelegate.swift` encapsulates dictionary access inside the registry (`tasks.values` and `tasks.removeValue`) and has no call sites asking the registry itself for `values` or `removeAll`. That separate report is therefore not treated as fixed without a matching current compiler diagnostic/source location.
- **Validation:** no Xcode build or XCTest was run by the assistant. The developer must rerun the local Runner command after fast-forward. No Swift PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 macOS Runner Swift compile failure and correction (RETEST PENDING)

- Developer-reported command: `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS'`.
- Result: **FAILED during Swift module emission** with `Call to main actor-isolated initializer 'init()' in a synchronous nonisolated context`. Testing was cancelled because the build failed; no XCTest ran.
- Root cause: `OperationVisualCaptureTaskRegistry` had type-wide `@MainActor`, but AppDelegate initialized it from a synchronous stored-property initializer.
- Corrective source commit: `39ccbfe3821d41d11b2a6f60490eca660ac66ac3` removes the type-wide annotation. Production accesses remain inside explicit `Task { @MainActor ... }` handlers; the regression XCTest is main-actor isolated.
- **Validation pending:** rerun Runner XCTest/build after this commit, then Debug Runner launch. No PASS is claimed. Live TCC attribution remains pending; CU-A remains PARTIAL and CU-B BLOCKED.

---

## 2026-11-14 — ADR-080 native visual-capture cancellation reservation (SOURCE + SWIFT REGRESSION TEST COMMITTED; VALIDATION PENDING)

- Runner source commit: `c7b1a2721a0323e34cb491e37e98f3a9b7b9bd28`; regression-test refinement commit: `21b45f99c4e7067fba646ae87e18108800df59e0`.
- Corrected the Runner's Operation-scoped capture task lifecycle: cancellation signals the task without releasing its reservation. The reservation remains held while ScreenCaptureKit may still be awaiting a system call and is released only when the original Task exits.
- The Swift regression awaits the cancelled Task and verifies that its completion defer releases the reservation; the same Operation can then be registered again.
- **Local validation pending:** run the Runner XCTest target and launch the Debug Runner. No Swift build/test or live TCC PASS is claimed.
- Scope: no changes to capture consent, TCC permissions, image scope/retention, Provider disclosure or Backend authority. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 native visual-capture cancellation reservation (SOURCE + SWIFT REGRESSION TEST COMMITTED; VALIDATION PENDING)

- Corrected the Runner's Operation-scoped capture task lifecycle: cancellation now signals the task without releasing its reservation. The reservation remains held while ScreenCaptureKit may still be awaiting a system call and is released only when the original Task exits.
- Added `OperationVisualCaptureTaskRegistry` and `RunnerTests.testCancelledVisualCaptureRemainsReservedUntilTaskFinishes`.
- This prevents same-Operation capture overlap during cancellation unwind and prevents stale Task cleanup from removing a later Task's reservation.
- **Validation pending:** local macOS Runner XCTest, Debug Runner compilation/launch and live TCC attribution. No PASS is claimed for these checks.
- Scope: no changes to capture consent, TCC permissions, image scope/retention, Provider disclosure or Backend authority. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A Backend completion endpoint regression contract correction (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Corrected the completion API regression test to exercise the current Backend-owned finalizer contract with an explicitly valid awaiting Request and exact durable Session identity. The test now expects `task_completion_unverified` with `task_postcondition_evidence_required` and proves no Request completion or approval/evidence cleanup occurs without trusted postcondition evidence.
- Production behavior was not changed in this correction; only `backend/tests/test_computer_use_approval_api.py` was updated.
- **Exact developer-confirmed local checkout:** `ca618128e7eed3e8c611794236d420c579ea6e77` on `main`.
- **Focused test:** `pytest -q backend/tests/test_computer_use_approval_api.py::ComputerUseApprovalApiTests::test_complete_session_rejects_client_assertion_without_mutating_request_or_evidence` — **1 passed in 0.44s**.
- **Approval API module:** `pytest -q backend/tests/test_computer_use_approval_api.py` — **48 passed, 2 subtests passed in 0.72s**.
- **Full Backend:** `pytest -q backend/tests` — **3,083 passed, 11 skipped, 522 subtests passed in 17.57s**; zero failures.
- Evidence provenance: exact checkout, commands and terminal output supplied by the developer from the local Mac. The assistant did not execute these tests.
- **Acceptance boundary:** the API regression and complete Backend pytest suite pass at this checkout. This does not establish live macOS/TCC behavior, packaged-app responsible-process attribution, Desktop/macOS E2E, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED pending CU-A acceptance.

---

## 2026-11-14 — ADR-080 CU-A terminal Request reconciliation regression correction (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Corrected `reconcile_terminal_operation_session`: terminal parent Requests, cancelled Sessions, and elapsed Session deadlines durably reconcile an Operation fence without constructing or persisting Provider feedback. Strict digest/evidence requirements remain enforced for resumable feedback.
- Regression: `test_rejected_request_waits_for_unknown_operation_reconciliation` verifies the `Reconciled` event has no feedback before the parent rejection is applied.
- **Exact developer-confirmed local checkout:** `968e0c2f52adfd2fbc81bc621a4e3018218f5ed6` on `main`; the developer supplied successful fetch, fast-forward merge, and `git rev-parse HEAD` output.
- **Focused command:** `pytest -q backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_operation_feedback.py backend/tests/test_computer_use_operation_terminal_verification.py backend/tests/test_computer_use_session_store.py`.
- **Focused result:** **56 passed in 0.59s**.
- **Full Backend command:** `pytest -q backend/tests`.
- **Full Backend result:** **3,079 passed, 11 skipped, 522 subtests passed in 17.55s**; zero failures.
- Evidence provenance: exact checkout SHA, commands, and terminal output supplied by the developer from the local Mac. The assistant did not execute these tests.
- **Regression correction batch: PASS** for the four focused modules and complete Backend pytest suite at this exact checkout. This does not establish live macOS/TCC behavior, packaged-app attribution, Desktop/macOS E2E, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

---
---

## 2026-11-14 — ADR-080 CU-A durable verified Operation feedback handoff (FOCUSED LOCAL REGRESSION VALIDATION PASS; DEVELOPER-REPORTED)

- Added a bounded, versioned, digest-bound feedback projection for terminal Operations. It carries exact Session/Request/Conversation/Provider/Model/Operation identity, including Provider and policy fingerprints, independently verified Action outcomes, verified success/failure conditions and opaque evidence references only.
- Wired the projection into durable `OperationVerified` / `Reconciled` Session events and validates it during event replay. Legacy events without the optional feedback field remain readable.
- Added focused unit and terminal-verification integration regressions. No raw UI text, screenshots, prompts, Provider output or evidence contents are included.
- Provider adapter delivery and generic replanning remain unimplemented. No Tool dispatch or execution capability is enabled.
- **Focused validation (developer-reported, local Mac):** exact checkout `2713b4f10f2d1a6579aa7166250dc0a819fe423d` on `main`; the developer confirmed this SHA with `git rev-parse HEAD` after fast-forward synchronization. Command: `pytest -q backend/tests/test_operation_feedback.py backend/tests/test_computer_use_operation_terminal_verification.py backend/tests/test_computer_use_session_store.py` — **44 passed in 0.48s**.
- Evidence provenance: terminal output and checkout SHA supplied by the developer; the assistant did not execute the tests. This is focused regression evidence for these three modules only. `backend/tests/test_computer_use_task_session_lifecycle.py` and the full `pytest -q backend/tests` suite were not run for this validation. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-B-03 Provider Tool Capability Negotiation (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Source: `backend/agent/computer_use/provider_tool_capabilities.py`; tests: `backend/tests/test_provider_tool_capabilities.py`.
- Exact developer-reported local Mac checkout: `59d83f4c69f4a2a679db726dfbf2c8931a23884b` on `main`; immediately before validation, `git rev-parse HEAD` and `git rev-parse origin/main` both returned this exact SHA.
- Focused regression command: `pytest -q backend/tests/test_provider_tool_capabilities.py backend/tests/test_provider_tool_registry.py backend/tests/test_provider_tool_contract.py` — **38 passed, 60 subtests passed in 0.11s**.
- Evidence provenance: terminal output supplied by the developer from the local Mac. The assistant did not execute the tests.
- **CU-B-03 capability negotiation regression: PASS** for these three focused modules only. The full Backend suite, Provider adapter handshake, live Provider integration, Tool dispatch, OS execution, Workspace access, live macOS/TCC and end-to-end acceptance were not run. CU-B remains BLOCKED pending remaining integration and acceptance gates.

---

## 2026-11-14 — ADR-080 CU-B-02 trusted Provider Tool Schema Registry (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Source: `backend/agent/computer_use/provider_tool_registry.py`; tests: `backend/tests/test_provider_tool_registry.py`.
- The registry is immutable and closed, uses trusted Backend definitions only, enumerates deterministically, resolves exact Tool names, validates a bounded strict JSON Schema subset and returns defensive Provider-facing schema projections. The default registry remains empty; no Tool is enabled or advertised by this batch.
- Developer-confirmed local Mac checkout: `aad78d626621f5c853193541644db710c104d26f` on `main`; `git rev-parse HEAD` and `git rev-parse origin/main` matched immediately before validation.
- Focused command: `pytest -q backend/tests/test_provider_tool_registry.py` — **13 passed, 15 subtests passed in 0.09s**.
- Evidence provenance: developer-supplied local Mac terminal output. The assistant did not execute the tests. Full Backend suite was not run.
- **CU-B-02 Registry regression: PASS** for this focused test module only. This does not validate capability negotiation, Provider adapters, Tool dispatch, OS execution, Workspace access, live macOS/TCC or end-to-end acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A durable Provider interaction correlation (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `active_provider_interaction_id` to newly created Session snapshots and bound ProviderInteractionStarted/Completed plus ToolCallAdmitted/Completed/Rejected events to the exact active iteration and Provider interaction. A single Provider interaction may be active per iteration; interaction completion is rejected while a Tool Call remains active; an iteration cannot complete while either remains active.
- Existing Session snapshots and event ledgers without the new optional field retain legacy replay compatibility. Legacy Tool Call event payloads remain readable only on those legacy snapshots; new snapshots require explicit iteration and Provider-interaction correlation.
- Source: `backend/agent/computer_use/session_domain.py`. Tests: `backend/tests/test_session_provider_interaction_correlation.py` plus updated Tool Call lifecycle coverage in `backend/tests/test_computer_use_session_store.py`.
- Source commit chain: `1c355764ec785f45cc1dcdda52650d789ed9d924`, `96c1897a2f55a654718971b9ef56cfbb37198fe5`, `0796634c48250f3bd79c68f724888b95983a49c5`; test commits: `acbd0ebf4f387567b6f4d9ad256a00fe24c3f4ae`, `a7fa33493144718f95bb36b62b05fb9ff0bcce3c`, `7419d801f52364f515cb0fe077223e10e1180ab8`.
- Focused local validation command (repository root): `pytest -q backend/tests/test_session_provider_interaction_correlation.py backend/tests/test_computer_use_session_store.py`.
- No Provider adapter, Tool registry, capability negotiation, dispatch, OS execution or Workspace access is added. ProviderToolCall/Result envelope validation remains a separate primitive.
- **Validation (developer-reported, local Mac):** checkout `1b69ae772be8904e37626f1ee0cfe324d1ce0710`; command `pytest -q backend/tests/test_session_provider_interaction_correlation.py backend/tests/test_computer_use_session_store.py`; result **24 passed in 0.20s**. Assistant did not execute the tests. This validates the focused Session/Provider Interaction correlation scope only; no full Backend suite or live macOS/TCC/Desktop E2E claim. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-14 — ADR-080 CU-B Provider Tool envelope primitives (FOCUSED VALIDATION PASS; DEVELOPER-REPORTED)

- Source: `backend/agent/computer_use/provider_tool_contract.py`; tests: `backend/tests/test_provider_tool_contract.py`.
- Contract v1 defines immutable Tool Call/Result envelopes with exact schemas, version checks, bounded canonical JSON, opaque correlation IDs, unique Evidence refs and strict result-state semantics. Unknown outcomes are non-retryable and require reconciliation; a success envelope is not trusted execution evidence and cannot complete a Session.
- Source commits: `f726528b2f9977cbd1ef5aca50e9f3afa8717cfa`, `b95947514493009b6f03b5bc418dd981fbf25a99`; test commit: `7d76cfc63ad7ac4c8826420ea33b2aa759b8abe7`.
- Exact developer-confirmed local Mac checkout: `f6c558a2092c4a08150a5140b9c1e565a70112e3` on `main`; the developer supplied successful fetch, fast-forward merge and `git rev-parse HEAD` output before running the test.
- Focused command: `pytest -q backend/tests/test_provider_tool_contract.py`.
- Focused result: **11 passed, 30 subtests passed in 0.08s**; zero failures.
- Evidence provenance: developer-supplied local Mac terminal output and exact checkout SHA. The assistant did not execute the tests.
- **Provider Tool envelope primitive batch: PASS** for this focused regression suite only. The full Backend suite was not run for this batch. No registry, capability negotiation, Provider interaction persistence, dispatch, OS execution or Workspace access is added. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A active Task rejection transition (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- `RequestStateManager.ALLOWED_TRANSITIONS` permits explicit parent Task rejection from both `running` and `awaiting_computer_use`, and declares `rejected` terminal with no outgoing transitions. This allows the existing rejected-response classifier to persist the terminal Request state and invoke the terminal callback that reconciles approval cleanup and durable `SessionRejected`.
- Operation-level approval rejection remains scoped to the Operation and does not reject the parent Task Session. Executing or uncertain native Operations remain protected by the existing reconciliation fence.
- Regression test: `backend/tests/test_request_state_computer_use_completion.py::test_explicit_task_rejection_is_terminal_from_running_and_awaiting_states`.
- Source commit: `dfd59ea527c9f9956887f62f86bb77ab85fe5d03`; test commit: `b17ffb8ec6912d4af299192baa88893af45c5411`.
- Exact developer-confirmed local checkout: `c84f1c092ce86a9b303749e13bc3185a1c822e0a` on `main`. The developer supplied the successful `git fetch origin main`, fast-forward merge, and `git rev-parse HEAD` output before running tests.
- Focused command:
  ```bash
  pytest -q \
    backend/tests/test_request_state_computer_use_completion.py \
    backend/tests/test_computer_use_task_session_lifecycle.py \
    backend/tests/test_agent_container_computer_use_composition.py \
    backend/tests/test_computer_use_operation_store.py \
    backend/tests/test_computer_use_approval_api.py \
    backend/tests/test_computer_use_operation_terminal_verification.py
  ```
- Focused result: **131 passed, 9 subtests passed in 1.41s**; zero failures.
- Full Backend command: `pytest -q backend/tests`.
- Full Backend result: **3,027 passed, 11 skipped, 462 subtests passed in 16.36s**; zero failures.
- Evidence provenance: developer-supplied local Mac terminal output and checkout SHA. The assistant did not execute these tests.
- **Active Task rejection Backend batch: PASS** at the exact checkout above. This validates the focused regressions and complete Backend pytest suite only. It does not establish live macOS/TCC behavior, packaged-app responsible-process attribution, Desktop/macOS E2E, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A parent Request terminal approval invalidation (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- The terminal Request cleanup path invalidates unconsumed legacy approval proposals and Operations in `awaiting_user_approval` or `approved` before Session terminal reconciliation. Operations in `executing`, `unknown` or other dispatched/uncertain states remain fenced and are not cancelled or replayed.
- Approval cleanup failure defers Session terminal reconciliation for retry. Late approval-store registration replays terminal cleanup for Requests already terminal during startup recovery.
- Exact developer-confirmed local checkout: `c32b0aa6db33c50976b92c383e91ab380e0f60b4` on `main`. Immediately before validation, the developer confirmed `git rev-parse HEAD` and `git rev-parse origin/main` both returned this SHA.
- Focused command:
  ```bash
  pytest -q \
    backend/tests/test_computer_use_operation_store.py \
    backend/tests/test_agent_container_computer_use_composition.py \
    backend/tests/test_computer_use_task_session_lifecycle.py \
    backend/tests/test_computer_use_approval_api.py \
    backend/tests/test_computer_use_operation_terminal_verification.py
  ```
- Focused result: **122 passed, 7 subtests passed in 1.32s**.
- Full Backend command: `pytest -q backend/tests`.
- Full Backend result: **3,026 passed, 11 skipped, 460 subtests passed in 16.13s**; zero failures.
- Evidence provenance: developer-supplied local Mac terminal output. The assistant did not execute these tests. Local uncommitted Desktop edits and Backend/data runtime artifacts were present but were not included in the reported test commands; they were preserved.
- **Approval-invalidation Backend regression batch: PASS** at the exact checkout above. This does not establish live macOS/TCC behavior, packaged-app responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

- Wired the durable Computer Use approval store into AgentContainer terminal lifecycle. When a Computer Use parent Request becomes terminal, unconsumed legacy proposals and Operations in `awaiting_user_approval` or `approved` are invalidated before terminal Session reconciliation.
- The cleanup path deliberately leaves `executing`, `unknown` and other dispatched/uncertain Operation states untouched. Their native side-effect reconciliation fence remains authoritative; no cancellation path claims rollback or replays an Action.
- If durable approval cleanup fails, Session terminal reconciliation is deferred and the existing RequestStateManager terminal-cleanup retry path retries the callback. Registering the approval store also replays terminal callbacks after AgentContainer's earlier startup recovery, so already-terminal Requests cannot retain stale pending approvals.
- Regression coverage: approval-store cancellation affects only pending/approved Operations; AgentContainer invokes both legacy and Operation approval cleanup before Session reconciliation; cleanup failure prevents Session terminalization; late store registration retries durable terminal cleanup.
- Source/test commits: `8d6fe39d7bd8d1d1bf4005fa3b2bfd4ee8a1c87f`, `5fdf57fc466222fbac87c8641dff81148120b592`, `cd552153fc333c0b733a4c65b702f593f0d67110`, `d762fc5ee67e9461b61f58aa69a6862344d4b3c6`, `e7dbcedb6f4a220821d71ab43ad55eddf511d30f`, `60faebd357e167d965dceea0b207b174b7332577`.
- Focused local validation (repository root):
  ```bash
  pytest -q \
    backend/tests/test_computer_use_operation_store.py \
    backend/tests/test_agent_container_computer_use_composition.py \
    backend/tests/test_computer_use_task_session_lifecycle.py \
    backend/tests/test_computer_use_approval_api.py \
    backend/tests/test_computer_use_operation_terminal_verification.py
  ```
- If focused validation passes, run `pytest -q backend/tests`.
- **Validation:** not yet run on the developer Mac; no PASS is claimed. Live macOS/TCC and Desktop E2E remain separate gates. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-14 — ADR-080 distinct Request rejection terminal outcome (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-supplied local Mac output for the rejection-state batch:
  - Focused command:
    ```bash
    pytest -q \
      backend/tests/test_computer_use_task_session_lifecycle.py \
      backend/tests/test_computer_use_session_store.py \
      backend/tests/test_computer_use_operation_terminal_verification.py
    ```
  - Focused result: **49 passed in 0.55s**.
  - Full Backend command: `pytest -q backend/tests`.
  - Full Backend result: **3,022 passed, 11 skipped, 460 subtests passed in 16.63s**; zero failures.
- Exact developer-confirmed local checkout: `222bf328cef1487a983531319b0b55eb0aa9bdfa` on `main`; the developer supplied `git rev-parse HEAD` after the focused and full Backend test summaries. The test output and SHA are developer-reported from the local Mac; the assistant did not execute these tests.
- **Rejection-state batch: PASS** for the focused tests and full Backend pytest suite as reported. This does not establish live macOS/TCC behavior, packaged-app responsible-process attribution, Desktop/macOS E2E, or overall ADR-080 acceptance.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Live macOS/TCC and Desktop/macOS E2E remain separate acceptance gates.

---


## 2026-11-14 — ADR-080 macOS Focus identity and Request terminal-cleanup regression correction (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Exact developer-confirmed local checkout: `94c1a20d3ace853d06c24c667f494a683b0f5b31` on `main`; fast-forward from `d0aaa4048` completed successfully.
- Focused command:
  ```bash
  pytest -q \
    backend/tests/test_computer_use_macos_application_process_binding.py \
    backend/tests/test_macos_computer_use_verification.py \
    backend/tests/test_computer_use_request_terminal_cleanup.py
  ```
- Focused result: **32 passed, 4 subtests passed in 0.14s**.
- Full Backend command: `pytest -q backend/tests`.
- Full Backend result: **3,019 passed, 11 skipped, 460 subtests passed in 16.02s**; zero failures.
- Evidence provenance: exact checkout SHA, commands and terminal output were supplied by the developer from the local Mac. The assistant did not execute these tests.
- This validates the two reported regression corrections and the complete Backend pytest suite at this exact checkout. It does not establish live macOS/TCC behavior, packaged-app responsible-process attribution, Desktop/macOS E2E, or overall CU-A/CU-B acceptance.
- **Correction slice: PASS.** ADR-080 CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local runtime artifacts under `backend/data/` and `data/`.

---

## 2026-11-14 — ADR-080 macOS Focus identity and Request terminal-cleanup regression correction (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Corrected `MacOSComputerAdapter._focus_application_script` to explicitly use the existing application-process identity key `name`, matching the adapter's default process lookup and the Focus dispatch contract. This removes the undefined `identity_property` reference without changing process uniqueness checks, PID stability checks or frontmost-state verification.
- Corrected the Request terminal-cleanup unit fixture to provide the Backend completion-preparation and finalization callbacks required for a valid Computer Use completion transition. Added a separate regression asserting that a successful-looking response without the trusted Task finalizer still transitions to `failed` with `computer_use_task_completion_unverified` and invokes terminal cleanup. The fail-closed completion boundary is unchanged.
- Source commit: `c3190069580e79b4998f6fcac0a2fdb76163a60f`. Regression-test commit: `e53cc38bf1f27baf5fed78ccdd6ff793f1961598`.
- Developer-reported pre-correction checkout: `d0aaa40487b21cc869751876bef8f9b12e910a2b`. Focused ADR-080 suite: **88 passed, 14 subtests passed**. Full `pytest -q backend/tests`: **5 failed, 3,013 passed, 11 skipped, 460 subtests passed**. The five reported failures were the four macOS Focus NameErrors and the Request terminal-cleanup fixture expecting completion without a finalizer. These are developer-supplied local results, not tests executed by the assistant.
- **Required local validation on the updated main:** `pytest -q backend/tests/test_computer_use_macos_application_process_binding.py backend/tests/test_macos_computer_use_verification.py backend/tests/test_computer_use_request_terminal_cleanup.py`, followed by `pytest -q backend/tests` if the focused suite passes.
- **Validation status:** pending local execution; no PASS is claimed. The source/test commits are committed, but acceptance remains pending the developer's local macOS/backend test run.

---

## 2026-11-14 — ADR-080 native Task postcondition capture and preterminal Request finalization (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Source/test implementation baseline: `3e7a9b8f7d2199ccae51218dceff059dbd6258ab`, with the Task evidence capture, finalizer composition, active-Request completion guard and preterminal RequestStateManager integration committed in the preceding source commits.
- The trusted `MacOSComputerAdapter.capture_task_postcondition` path now reads one unique local application process state for each Manifest criterion. `TaskPostconditionEvidenceCapture` persists exact observations; the independent Task verifier checks exact Manifest coverage, observation schema, PID and freshness. The immutable attestation binds the exact Session revision used for verification; preparation and commit reject stale attestations if the Session changes before completion.
- RequestWorker offloads native observation capture and Task verification to a worker thread. RequestStateManager prepares outside the cancellation lock, then invokes the bounded commit callback under the Request cancellation/admission lock; SessionStore's `request_completion_guard` uses the same lock and rejects inactive Requests or in-flight Computer Use execution admission. Finalizer failure prevents the parent Request from becoming completed.
- Added/expanded regressions: `test_task_postcondition_evidence_capture.py`, `test_macos_task_postcondition_capture.py`, `test_task_completion_finalizer.py`, `test_request_completion_guard.py`, `test_request_state_computer_use_completion.py`, `test_request_worker_task_completion_preparation.py` and AgentContainer composition coverage.
- **Focused validation command (repository root; not yet run):**
  ```bash
  pytest -q \
    backend/tests/test_macos_task_postcondition_capture.py \
    backend/tests/test_task_postcondition_evidence_capture.py \
    backend/tests/test_task_completion_finalizer.py \
    backend/tests/test_request_completion_guard.py \
    backend/tests/test_request_state_computer_use_completion.py \
    backend/tests/test_request_worker_task_completion_preparation.py \
    backend/tests/test_task_completion_evidence_store.py \
    backend/tests/test_task_postcondition_verifier.py \
    backend/tests/test_computer_use_session_store.py \
    backend/tests/test_agent_container_computer_use_composition.py
  ```
- **Integrated ADR-080 validation command (repository root; not yet run):**
  ```bash
  pytest -q \
    backend/tests/test_task_completion_finalizer.py \
    backend/tests/test_task_postcondition_evidence_capture.py \
    backend/tests/test_macos_task_postcondition_capture.py \
    backend/tests/test_request_completion_guard.py \
    backend/tests/test_request_state_computer_use_completion.py \
    backend/tests/test_task_completion_evidence_store.py \
    backend/tests/test_task_postcondition_verifier.py \
    backend/tests/test_task_runner_computer_use_session_admission.py \
    backend/tests/test_computer_use_session_store.py \
    backend/tests/test_api_task_request_identity.py \
    backend/tests/test_request_state_persistence.py \
    backend/tests/test_computer_use_approval_api.py \
    backend/tests/test_computer_use_operation_terminal_verification.py \
    backend/tests/test_agent_container_computer_use_composition.py
  ```
- If both focused commands pass, run `pytest -q backend/tests`.
- **Validation status:** not run by the assistant; no local Mac output has been supplied for this source baseline. No PASS is claimed. Live macOS/TCC, packaged-app responsible-process attribution and Desktop/macOS E2E remain unvalidated; evidence source is not cryptographically signed.
- **ADR status:** CU-A remains PARTIAL; CU-B remains BLOCKED. SessionCompleted is only reachable through the dedicated Backend attestation/finalizer path; the client completion endpoint remains reject-only.

---

## 2026-11-14 — ADR-080 CU-A Task evidence primitives and AgentContainer composition (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Exact developer-confirmed checkout: `9e28f8a0329a0aa6f8d5736dfbd9e0f537ea7c1b` (`git rev-parse HEAD`).
- Composition regression command: `pytest -q backend/tests/test_agent_container_computer_use_composition.py` — **18 passed, 5 subtests passed in 0.21s**.
- Focused ADR-080 command:
  ```bash
  pytest -q \
    backend/tests/test_task_completion_evidence_store.py \
    backend/tests/test_task_postcondition_verifier.py \
    backend/tests/test_task_runner_computer_use_session_admission.py \
    backend/tests/test_computer_use_session_store.py \
    backend/tests/test_api_task_request_identity.py \
    backend/tests/test_request_state_persistence.py \
    backend/tests/test_computer_use_approval_api.py \
    backend/tests/test_computer_use_operation_terminal_verification.py
  ```
- Focused result: **135 passed, 34 subtests passed in 1.27s**.
- Full Backend command: `pytest -q backend/tests` — **2,982 passed, 11 skipped, 460 subtests passed in 16.19s**; zero failures.
- Evidence provenance: exact checkout SHA, commands and terminal summaries were supplied by the developer from the local Mac. The assistant did not execute these tests.
- This validates the evidence-store path composition correction, the focused evidence/verifier and ADR-080 regressions, and the complete Backend pytest suite at the exact checkout. It does not establish native macOS evidence capture, durable completion-attestation persistence/finalization, SessionCompleted authorization, cancellation/rejection/failure terminal transitions, or Desktop/macOS E2E.
- **Status remains CU-A PARTIAL; CU-B BLOCKED. SessionCompleted remains fail-closed.** Preserve local Desktop changes and runtime artifacts under `backend/data/` and `data/`. Documentation synchronization is not tested.

---

## 2026-11-14 — ADR-080 CU-A immutable Task Postcondition Manifest (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added a versioned Backend canonicalizer for Task postconditions. The manifest binds the normalized original Task text SHA-256 to a closed, bounded set of user-declared application state postconditions (application_running, application_focused). Backend—not the caller or Provider—assigns the verifier (macos.operation_state.v1) and evidence source (macos.accessibility).
- Task API accepts optional computer_use_postconditions; unsupported fields, condition kinds, duplicate entries and invalid targets fail closed before Request creation. Omitted criteria persist as verification_status=unverifiable; they cannot complete a Session.
- RequestState and durable Session snapshot/event ledger persist the manifest. Session validation recomputes its canonical digest, and Request-to-Session idempotent create/recovery rejects manifest drift. Local Desktop disclosure-created Sessions bind the Request's manifest (or a correctly Task-digested unverifiable manifest for legacy local registrations).
- Added regression coverage for canonical manifest persistence, unsupported condition rejection, absent criteria fail-closed status and immutable Request/Session binding. No Task-level verifier or completion attestation is claimed in this increment.
- Durable Session validation remains backward-compatible with pre-Manifest snapshots and event ledgers; legacy Sessions remain readable/recoverable but do not gain completion eligibility. New Request/Session idempotency rejects a changed Manifest.
- SessionCompleted now rejects evidence-reference-only payloads. The transition stays closed until a Backend-owned Task verifier/finalizer can provide and persist a trusted completion attestation.
- Follow-up source/test commits: af9423b4e8dc3e4c080d303f9e588f719aa03388, dd9c9257c3bccd532b1e96e8acbac83ac43be07d, d340de8eae4f03ef553a167e34b0afa032ed3e95, a13d3989f096497634ee0178a8a724e338c48a02, e910a1731fc36930d63644ba6e35a130c0938035, ba730fc369aa65c71b58fe97ebf43e6cc936e4ad.
- Source commits: 8a5ffb22e55be12f4d54d2624ab145611733a789, 55cba4ae63166367308e019ba849d6607838eda8, f3aa06763cd7a8b89d4d9629ad1bb9c60dda487a, 9827fdaf9b017a4ad193664077aa4200e75a84ab, b3bbc7260257be12f703feb29f6f221817133782, 3ffdbd506001ebfc152f3be2afcf7a2a68e8b6bb, 4b7018e9ed6c65edf7689a775ca82b6c80ea9537, 472db700a280bdc6852f8f8f65938cc6fa22c857, 14b7df786ab9fabf5e3f6419e40e72057d2077f9.
- **Validation:** pending local execution; no PASS is claimed. Required focused command: pytest -q backend/tests/test_task_runner_computer_use_session_admission.py backend/tests/test_computer_use_session_store.py backend/tests/test_computer_use_approval_api.py backend/tests/test_computer_use_operation_terminal_verification.py. If focused tests pass, run pytest -q backend/tests.
- **Status:** Manifest admission/persistence is source-implemented; CU-A remains PARTIAL and CU-B remains BLOCKED. Independent Task postcondition verification, durable completion attestation, dedicated non-success terminal transitions and Desktop/macOS E2E remain open. Preserve local Desktop changes and backend/data / data/ runtime artifacts.

---
## 2026-11-14 — ADR-080 Desktop trusted-completion boundary (BACKEND + DESKTOP VALIDATION PASS; DEVELOPER-REPORTED)

- Validated local checkout: `d832e2c143008c7e9e3406a1faa4994f5f2f61e9` on `main`; the developer supplied the successful fast-forward from `e212eec7f`, `git rev-parse HEAD`, and final `git status`.
- Backend focused command (repository root): `pytest -q backend/tests/test_computer_use_approval_api.py backend/tests/test_computer_use_operation_api.py`.
- Backend focused result supplied earlier by the developer: **71 passed, 8 subtests passed in 0.99s**; zero failures.
- Full Backend command: `pytest -q backend/tests`.
- Full Backend result supplied earlier by the developer: **2,959 passed, 11 skipped, 451 subtests passed in 16.27s**; zero failures.
- Desktop command (from `desktop/`): `flutter test test/native_inference_service_test.dart`.
- First Desktop run reported **45 passed, 1 failed**. The only failure was an existing prompt assertion expecting the literal `local-only` in `builds a local Operation target prompt with bounded AX metadata only`; the prompt's local-only boundary was implicit. Corrective wording commit: `d832e2c143008c7e9e3406a1faa4994f5f2f61e9`, explicitly constraining target resolution to fresh local AX evidence and excluding remote/inferred UI state.
- Desktop rerun on exact checkout `d832e2c143008c7e9e3406a1faa4994f5f2f61e9`: **46 tests passed; All tests passed**.
- Formatting command (from `desktop/`): `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart` — **Formatted 3 files (0 changed)**.
- Evidence provenance: all test and formatter outputs were supplied by the developer from the local Mac. The assistant did not execute local tests. Backend terminal outputs were supplied before the final wording-only Desktop commit; the exact Backend test checkout SHA was not included. Desktop test and formatter outputs were supplied with exact HEAD `d832e2c143008c7e9e3406a1faa4994f5f2f61e9`.
- Local modified `desktop/lib/main.dart` and `desktop/test/native_inference_service_test.dart` were preserved and are not part of the remote source commits. Generated/modified `backend/data/` and `data/` runtime artifacts were also preserved and not committed.
- Acceptance boundary: PASS for the two named Backend approval/Operation API modules, the full Backend pytest suite at the developer-reported checkout, and the Desktop native inference service test module at exact checkout `d832e2c143008c7e9e3406a1faa4994f5f2f61e9`. This does not establish live macOS UI effects, TCC attribution, Desktop E2E, Backend-owned Task completion attestation, independently verified Task postconditions or overall ADR-080 acceptance.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Trusted Backend completion attestation, independent Task postcondition verification, dedicated cancellation/rejection/failure terminal transitions, and full Desktop/macOS E2E remain open. Documentation synchronization is not covered by these tests.

---


## 2026-11-14 — ADR-080 CU-A immutable Request/Session recovery identity fence (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- Scope: enforce the complete immutable RequestState-to-Session admission binding before terminal Request reconciliation, terminal Operation-to-Session reconciliation, and read-only Operation recovery.
- The fence checks Request ID, Conversation ID, Provider ID in both canonical Request fields, Model ID, Provider fingerprint, and Computer Use opt-in. Operation recovery additionally checks the durable Session Request ID and current policy fingerprint. Identity drift fails closed before invoking the independent terminal verifier or mutating Session state.
- Regression coverage: Provider fingerprint drift, Provider ID drift, and policy fingerprint drift are rejected without verifier execution or Session mutation.
- Source/test commits: 2323f6ed258e3ca894f54feb3af16f47c12118e8, 30aa17edd8500518e1a2018175c5a2506eaf54c2, f2d81391ab2104cdb86d5fb2c2402b22a7f1d3f6, aad9cdd00c410cb634ac2a26202b5ba96d46cc03, 623c5bedcfcbfc0df4c04903954bce5cc5cc26bb, 43e0d6cf8374b4bc819451879121d2718c13d54d.
- Exact developer-validated checkout: `43e0d6cf8374b4bc819451879121d2718c13d54d` on `main`. Developer supplied `git status --short --branch`, `git pull --ff-only origin main` output (`Already up to date`), and `git rev-parse HEAD`; HEAD matched the expected SHA. Existing modified/untracked `backend/data/` and `data/` runtime artifacts were preserved and not included in source changes.
- Focused command (repository root):
  ```bash
pytest -q \
  backend/tests/test_computer_use_operation_terminal_verification.py \
  backend/tests/test_computer_use_task_session_lifecycle.py \
  backend/tests/test_computer_use_operation_action_execution.py \
  backend/tests/test_computer_use_operation_api.py \
  backend/tests/test_computer_use_operation_store.py \
  backend/tests/test_main_lifespan_recovery.py \
  backend/tests/test_agent_container_computer_use_composition.py \
  backend/tests/test_task_runner_computer_use_session_admission.py \
  backend/tests/test_request_state_persistence.py
  ```
- Focused result: **134 passed, 11 subtests passed in 1.20s**; zero failures.
- Full Backend command: `pytest -q backend/tests`.
- Full Backend result: **2,959 passed, 11 skipped, 451 subtests passed in 17.03s**; zero failures.
- Evidence provenance: complete command summaries and checkout synchronization output were supplied by the developer. The assistant did not execute local tests.
- Acceptance boundary: PASS for the nine named regression modules and complete `backend/tests` suite on the exact checkout above. This does not establish live macOS native UI effects, TCC attribution, Desktop E2E, Task completion Evidence, full closed-loop Provider feedback/replanning, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.
- Documentation synchronization below is a separate docs-only change and was not covered by these test results.

---

## 2026-11-14 — ADR-080 CU-A Operation terminal recovery and Session reconciliation (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- Scope: resume the existing independent Operation terminal verifier from a narrowly marked unknown/verifying state after successful Action reconciliation; bind recovery to the exact durable Session active Operation and immutable Request/Conversation/Provider/Model identity; reconcile Operation terminal outcome into Session with CAS/idempotent events.
- Native Action dispatch is not part of this recovery path. Operation deadline blocks new Action dispatch but does not block read-only terminal verification of an already-dispatched Operation.
- Regression tests added in backend/tests/test_computer_use_operation_terminal_verification.py; lifecycle transition helper is in backend/agent/computer_use/session_lifecycle.py.
- Developer-run focused command (repository root):
  ```bash
  pytest -q \
    backend/tests/test_computer_use_operation_terminal_verification.py \
    backend/tests/test_computer_use_task_session_lifecycle.py \
    backend/tests/test_computer_use_operation_action_execution.py \
    backend/tests/test_computer_use_operation_api.py \
    backend/tests/test_computer_use_operation_store.py \
    backend/tests/test_main_lifespan_recovery.py \
    backend/tests/test_agent_container_computer_use_composition.py \
    backend/tests/test_task_runner_computer_use_session_admission.py \
    backend/tests/test_request_state_persistence.py
  ```
- Developer-run full Backend command (repository root): `pytest -q backend/tests`.
- Developer-run focused result: **129 passed, 11 subtests passed in 1.20s**; full Backend result: **2,954 passed, 11 skipped, 451 subtests passed in 17.86s**; zero failures in both runs.
- Exact validated checkout: `0ff03dce9b5206be18b155bc399b255073fe5d68`.
- Developer-run focused command and full Backend suite both passed on exact checkout `0ff03dce9b5206be18b155bc399b255073fe5d68`; full commands, counts, provenance and acceptance boundary are recorded in the validation entry above.
- Regression cases additionally cover a released Request scope while the Request is still awaiting Computer Use, read-only verification after Operation deadline, terminal Request after Session feedback resumes, and startup recovery preserving verifier eligibility only for a fully verified Action ledger.
- Acceptance boundary: PASS for the focused Computer Use regression modules and complete `backend/tests` suite on the exact checkout above. This does not establish live macOS native UI effects, TCC attribution, Desktop E2E, Task completion Evidence, full closed-loop Provider feedback/replanning or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains blocked.
- Commits: d5f9df742f40f89f63648ca3ed87d2d8a97cbb73, dd7afc6fa8de7bcb71c301dcbb81c4189cc77eb2, c4c4337f500f14b7fa61c7f8685692319c5f8e22, b7936a2baf8178ae98e15215a0f1d1041f3d1253, 9e4d0612164d446282c37772fcce7e2ca1f84ccc, f7ea26873ce22fcebacf559891b9e368234c2b60, f6d5867cc8b63fa8a59024cc1fa2f781824271f7, 06270959b733ec4e5f2f3249e41fe418275e0438, 7cd78e3e441b82bb7275a927b4610cbc3a2f90ea, 339b5f06dc117b511b05c13f0aac332fe79f7681, 13e79e8ab44d4cbb3163779f1a262b4e076b7508, d3fc299e4c1ff5993cc7f17f56423661d76fe79d, 2c7a1efb249ddc2fa14f971d79b5d9f2b118bcd6, 091fcd143130e9d7d0f0f87d8638ae95f750ba17, aff3cdfe914a547bd4c63f512555634aa5ae94fd, cb21d2d1d3a9a5aac5d3b0eb5c0cd2f067a877d2, 750fdadc7e4d179f6ce8dcf145332d4b8ad0ac09, ac7807b8b52863ee4c2e4f595105f3023b386b70.

## 2026-11-13 — ADR-080 CU-A Action-level unknown outcome reconciliation (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- Developer-run focused command (repository root): `pytest -q backend/tests/test_computer_use_operation_action_execution.py backend/tests/test_computer_use_operation_api.py backend/tests/test_computer_use_operation_store.py backend/tests/test_main_lifespan_recovery.py`.
- Focused result: **68 passed, 6 subtests passed in 0.80s**; zero failures.
- Developer-run full Backend command: `pytest -q backend/tests`.
- Full Backend result: **2,945 passed, 11 skipped, 451 subtests passed in 16.65s**; zero failures.
- The first focused run exposed one incorrect regression expectation: a postcondition-miss Action had already been durably recorded as `failed`, while the test attempted to replay the same Evidence as `succeeded`. Production Store behavior correctly rejected the conflicting terminal outcome. Test correction commit: `97fb00e4a93fcfa672e6132bd88ffe0e7aa89762`; it now verifies conflicting-outcome rejection, same-outcome idempotency and replay of the persisted `FAILED` result.
- Evidence provenance: both complete command summaries were supplied by the developer from the local Mac after the test correction. The assistant did not execute local tests. The terminal report did not include `git rev-parse HEAD`; therefore the exact local checkout SHA is not asserted. The test correction is present on remote `main` at `97fb00e4a93fcfa672e6132bd88ffe0e7aa89762`.
- Acceptance boundary: **PASS** for the focused Action execution/API/Store/startup recovery modules and the complete `backend/tests` suite at the developer-reported checkout. This does not establish Desktop/macOS E2E, live native UI side effects, TCC attribution, whole-Operation goal verification, Session finalization or overall ADR-080 acceptance.
- CU-A remains PARTIAL. Next bounded slice: independently verify terminal Operation goal conditions after Action reconciliation, then reconcile the durable Session without replaying native side effects. CU-B remains blocked.

---

## 2026-11-13 — ADR-080 CU-A unknown Action reconciliation source batch (NOT RUN)

- Scope: durable single-use dispatch marker; read-only reconciliation for LAUNCH_APPLICATION / FOCUS_APPLICATION; authenticated local reconciliation API; Store CAS and durable Evidence.
- Regression tests authored in backend/tests/test_computer_use_operation_action_execution.py and backend/tests/test_computer_use_operation_api.py.
- Command: NOT RUN. Per project rules, source commits and authored tests are not local validation evidence.
- Result: NOT RUN; no PASS/FAIL claim.
- Status: source/test batch committed, local developer validation required. Operation-level verification, Session finalization, other Action target receipt recovery and E2E remain open.
- Source commits: 252cdfb135d3445bdc18bf1f6ff0e7ec8fdfa9be, 2a5b4ddc7d2d20c5d3c536deb889d7c789c8af45, 425f9d99f89204bdb0fe0272c5328247897279e8, b938d710130f8188c758192c412eb28ff0ea5d9b, 204310b72fcaf9d3a989e6e551d6d2e858840ee6, 4eb5dd19d0c3356db0320a3ca9a0b1ff67b630bc, 7ab658e685ad7a74b25dddeb76a3b56eab07b011.
- Test commits: 6c8f5627d6544d52f2f5d6b3861280152897e3d9, 762b4990efb13fc446519636d19b2849e03fbdf4, 49d3e51678d7ca12827db52977ae9bea4020361b, e62109ce8fc0febb7f4ce8845675a3a25bc64aca.

## 2026-11-13 — ADR-080 CU-A lifecycle regression correction validation PASS (DEVELOPER-REPORTED)

- Validated checkout: developer reports the updated local checkout after pulling the corrected `main`; a full local `git rev-parse HEAD` SHA was not included in the terminal report.
- Composition regression command: `pytest -q backend/tests/test_agent_container_computer_use_composition.py`.
- Result: **17 passed, 5 subtests passed in 0.22s**.
- Full Backend command: `pytest -q backend/tests`.
- Result: **2,936 passed, 11 skipped, 451 subtests passed in 18.92s**; zero failures.
- Evidence provenance: both complete command summaries were supplied by the developer from the local Mac. The assistant did not execute local tests. This validates the corrected composition callback plus the complete `backend/tests` suite at the developer's reported checkout; it does not establish Desktop/macOS, live TCC, native OS side-effect or end-to-end acceptance.
- The earlier 2,934 passed / 1 failed report is superseded by this post-fix run. The callback wrapper expectation and delegation regression are covered by commits `50c1093e039ca15d227a971e4079f8f409065b64` and `cae5bf9c75680c9e8485465a39b747adf95f6ba1`.
- Acceptance boundary: the Request/Session lifecycle regression batch is locally validated. CU-A remains PARTIAL because independent reconciliation of unknown native Operation outcomes and full end-to-end lifecycle acceptance remain open. CU-B remains blocked.

---

## 2026-11-13 — ADR-080 CU-A lifecycle batch developer validation (FOCUSED PASS; FULL SUITE 1 FAILURE REPORTED)

- Focused command: `pytest -q backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_computer_use_session_store.py backend/tests/test_task_runner_computer_use_session_admission.py backend/tests/test_api_task_request_identity.py backend/tests/test_request_state_persistence.py`
- Result reported by developer: **52 passed, 23 subtests passed in 0.59s**.
- Full Backend command: `pytest -q backend/tests`
- Result reported by developer: **2,934 passed, 1 failed, 11 skipped, 451 subtests passed in 16.95s**.
- The single failure was `AgentContainerComputerUseCompositionTests.test_request_manager_uses_container_terminal_payload_cleanup`. Its assertion still expected RequestStateManager's callback to be the cleanup method directly. The implementation intentionally registers `AgentContainer._on_request_terminal`, which first reconciles the durable Session and then delegates to payload cleanup.
- Corrected the stale composition assertion and added direct regression coverage that the wrapper delegates to payload cleanup. Test changes are committed in `50c1093e039ca15d227a971e4079f8f409065b64` and `cae5bf9c75680c9e8485465a39b747adf95f6ba1`.
- Re-run the composition test and full Backend suite on the updated `main` checkout. The latest full-suite result is **not PASS** until that rerun succeeds.

---

## 2026-11-13 — ADR-080 CU-A Task Session admission validation PASS (DEVELOPER-REPORTED; CHECKOUT SHA NOT PROVIDED)

- Focused command: `pytest -q backend/tests/test_task_runner_computer_use_session_admission.py backend/tests/test_computer_use_session_store.py backend/tests/test_api_task_request_identity.py backend/tests/test_request_state_persistence.py`
- Result reported by developer: **45 passed, 23 subtests passed in 0.50s**.
- Full Backend command: `pytest -q backend/tests`
- Result reported by developer: **2,928 passed, 11 skipped, 451 subtests passed in 16.20s**.
- These results validate the previously committed Task Session admission slice at the developer's then-current checkout. The exact checkout SHA was not included in the report. They do **not** validate the lifecycle/recovery commits listed below.

## 2026-11-13 — ADR-080 CU-A Request/Session lifecycle reconciliation (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Source commits: `ba940082bcd8ec545d59cec0218ca5897dc99e0f` (terminal Session reconciliation helper), `80dd4fdc684152ac534747e64e460b916082214f` (startup retry for terminal Request callbacks), `6abea6eb8c6cd8b6367f8994875deb92e4f9993b` (AgentContainer lifecycle wiring), `475e765b20b8fbb8fed128a46a557486205d604e` and `9327f967d3c9d03458cd85c92ff5cca50498941e` (deadline safety fence), `7e97ba7489167cdecf62298ea0db30b1932bbf09` (run terminal callback I/O outside admission lock).
- Regression test commits: `2da0870ffe3b94cf3f371fb840b6c0739c3669bc`, `a1b7cff61ca0c8b021c48bca37ec86816757ae7f`, `3de1380566ef67caefcf1505e8999ad6c9cb4223`.
- Focused command to run on developer machine: `pytest -q backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_computer_use_session_store.py backend/tests/test_request_state_persistence.py`.
- Full regression after focused PASS: `pytest -q backend/tests`.
- Validation status for this new batch: **NOT RUN by the assistant; developer run required**. No PASS is claimed. CU-A remains PARTIAL pending validation and independent reconciliation of unknown native outcomes.

---

## 2026-11-13 — ADR-080 CU-A durable Task Session admission (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- **Source commits:** `041926d78a13d998d247f50c3a8fc198c0fd5779` (TaskRunner durable Session admission), `6dbb68bf14aa591490091f9bb3440dde39037c4e` (Task API Store injection).
- **Regression test commit:** `c074afdbdcf902d8600d21c9c1bd48b75fc41259` adds successful binding and fail-closed Store-unavailable tests.
- **Focused command required on developer machine:** `pytest -q backend/tests/test_task_runner_computer_use_session_admission.py backend/tests/test_computer_use_session_store.py backend/tests/test_api_task_request_identity.py backend/tests/test_request_state_persistence.py`.
- **Broader regression command after focused PASS:** `pytest -q backend/tests`.
- **Validation status:** NOT RUN by the assistant. No PASS is claimed. Report exact command output and checkout SHA before acceptance.
- **Acceptance boundary:** This slice creates and durably correlates Session to Request during admission. Cancellation propagation, terminal reconciliation, startup recovery orchestration, CU-B Provider Tool Interface, Desktop/macOS and end-to-end acceptance remain open. Do not modify or delete `backend/data/` artifacts.

---

## 2026-11-13 — ADR-080 CU-A absolute Request deadline (SOURCE/TESTS COMMITTED; LOCAL VALIDATION PENDING)

- **Source commits:** `2aa4416a4fe2cb5b5e50292e2ea123dc607ac90b` adds durable admission-time Request deadline to RequestState; `d685c1227d6a06991b7b2ad0d44651430e209567`, `bf0828e245dc7f8800b7a5024b5d27600b75b956`, `36ae7b8c87be4bce39f047344084192ed9402010`, `770fc75421c301aa2bd869f09a20589059027c19` passes the configured RequestWorker timeout from TaskRunner; `387e48f2c03bb02877f8683651eec96e8b729d1d` makes RequestWorker enforce remaining budget across semaphore wait and Provider execution. Hardening commits `62b6459c619ad764483bce8ce9d664b361c3a83e` and `5926899376a0070e1def1e68e06e0e869d48f880` reject non-finite Request deadlines and RequestWorker timeout configuration.
- **Regression tests:** `3034dec8ee1c94f3db7a940db3f26677d6cc8438` covers expired-before-dispatch, queue-wait budget consumption, malformed-deadline fail-closed behavior and no cancellation tombstone for a request that never dispatched; `95ae703581e40ae7bd955aa855014b756ded30a5` verifies durable deadline persistence; `45fce5348269942e2208e6b3037396b595bfc1b6`, `0fd9e17fe1a4ebfb747052f39583952441cff640` verifies rejection of NaN/infinite RequestWorker timeouts.
- **Focused command** (repository root; NOT YET RUN):
  ```bash
  pytest -q \
    backend/tests/test_request_worker.py \
    backend/tests/test_request_state_persistence.py \
    backend/tests/test_api_task_request_identity.py
  ```
- **Validation status:** NOT RUN by the assistant. Developer must run the focused command first, then `pytest -q backend/tests` if focused tests pass. Do not infer PASS from source or test commits.
- **Contract:** `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` §11. Deadline is Backend-owned, UTC, absolute and persisted at Request creation; deferred work reuses it; queue wait and execution consume the same budget; invalid/expired deadline prevents new engine dispatch; non-Computer-Use behavior is unchanged.
- **Acceptance boundary:** this closes only the absolute Request deadline source slice. Durable Task-level Session creation, cancellation/terminal reconciliation, restart recovery, CU-B through CU-H, Desktop/macOS E2E and overall ADR-080 acceptance remain open. Preserve `backend/data/`.

---

## 2026-11-13 — ADR-080 CU-A Task admission identity binding (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- **Validated local checkout:** `3d23c9d72`, reached by the developer's fast-forward from `89edccb70` after the Task API regression correction.
- **Focused command** (repository root):
  ```bash
  pytest -q \
    backend/tests/test_api_task_request_identity.py \
    backend/tests/test_request_state_persistence.py
  ```
- **Focused result:** **28 passed, 23 subtests passed in 0.39s**.
- **Full Backend command** (repository root): `pytest -q backend/tests`.
- **Full Backend result:** **2,921 passed, 11 skipped, 448 subtests passed in 15.62s**.
- The preceding focused run at `89edccb70` exposed two regressions: unhashable Provider test doubles raised TypeError during eligibility checking, and non-Computer-Use requests received unexpected TaskRunner kwargs. Commit `09a4b58068f71d16cd46c29f89b944ff820a672e` fixed both without weakening the eligibility boundary or changing the non-Computer-Use runner contract.
- **Evidence provenance:** complete terminal output and fast-forward to `3d23c9d72` were supplied by the developer. The assistant did not execute tests, compile, lint or other local validation.
- **Validated scope:** focused Task API identity and RequestState persistence tests, plus the full Backend pytest suite at the reported checkout. This does not validate Desktop/macOS E2E or live native OS/TCC behavior.
- **Implementation status:** Task admission identity binding is locally validated. Durable Task-level Session creation/orchestration, absolute Request deadline including queue wait, cancellation/terminal reconciliation and restart recovery remain unimplemented; CU-A remains PARTIAL. Preserve `backend/data/`.

---

## 2026-11-13 — CU-A Task admission binding focused retest exposed two integration regressions (FIX COMMITTED; RETEST PENDING)

- Developer-reported local checkout: `89edccb70`, fast-forwarded from `10cca4032`.
- Focused command:
  ```bash
  pytest -q \
    backend/tests/test_api_task_request_identity.py \
    backend/tests/test_request_state_persistence.py
  ```
- Result: **2 failed, 26 passed, 23 subtests passed in 0.80s**.
- Failure A: the Provider type eligibility check used set membership; an unhashable test double raised `TypeError` instead of failing closed as an ineligible Provider.
- Failure B: Task API passed three new optional Computer Use kwargs to TaskRunner even when Computer Use was disabled, breaking the established non-Computer-Use runner call contract and its test double.
- Fix commit: `09a4b58068f71d16cd46c29f89b944ff820a672e`. The correction uses tuple membership for safe enum/type comparison and adds the three identity kwargs only when Computer Use is enabled. Production eligibility remains fail-closed; non-Computer-Use calls retain their previous signature.
- **Post-fix local validation is pending.** Rerun the focused command above, then `pytest -q backend/tests` if it passes. Do not infer a PASS from this correction. Preserve `backend/data/`.

---

## 2026-11-13 — ADR-080 CU-A Task admission identity binding (SOURCE/REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- **Source commits:** `594a14cfbe53e1a6af483640f376684cb9cd2d06` adds Task API admission checks for an existing Conversation and one enabled API/Local Provider with one unambiguous configured model; it computes the Provider fingerprint from trusted configuration and passes the binding to TaskRunner. `518e135779c20c7cbc47ca88877f9b1142b46644` persists the Conversation, Provider ID, exact Model ID and Provider fingerprint in RequestState. `fe6c1968b5d84cfb0b35e5dab70645c56a97a2b6` preserves and revalidates the binding across deferred Task execution. `8ac927a35b7a8d81e0c98f10dc77aa8dd3186cc0` moves the binding guard ahead of both initial and deferred TaskRunner branches so deferred execution cannot reuse an incomplete legacy Request binding.
- **Regression test commits:** `d2bdf6cdb3000f32ab6874a0196db94f5918a82a` covers missing Conversation rejection, WebView Provider rejection and trusted API Provider binding; `487f70e0a7a874ed5f03b6cb9a82455686df8238` verifies the binding survives RequestStateManager restart.
- **Security behavior:** WebView Providers are not admitted for Task-level Computer Use; Provider/Model identity comes from the Backend ProviderRegistry, not caller-supplied model/fingerprint fields. Ambiguous model configuration or invalid endpoint/protocol fingerprint fails closed. No Provider tool dispatch, OS action, Session creation or Action catalogue activation is added by this slice.
- **Validation status:** local tests have **not yet been run** for these commits. Do not infer PASS from source inspection. The developer should fast-forward to latest `main`, run `pytest -q backend/tests/test_api_task_request_identity.py backend/tests/test_request_state_persistence.py`, then the full Backend suite if focused tests pass.
- **Next CU-A slice:** attach the durable Session Store to Task admission using the persisted binding and a true absolute Request deadline; implement cancellation, terminal reconciliation and restart recovery before exposing Session as active.
- **Acceptance boundary:** CU-A remains PARTIAL. This increment persists Request/Conversation/Provider/Model binding only; it does not yet create/manage a Task-level durable Session. Preserve all `backend/data/` artifacts.

---

## 2026-11-13 — ADR-080 Computer Use regression fixes and full Backend suite PASS (DEVELOPER-REPORTED)

- **Validated local source checkout:** `10cca4032` (the developer supplied the fast-forward from `9c0494c87` to `10cca4032` before running tests). The terminal output did not include the full `git rev-parse HEAD` value; the abbreviated fast-forward target is recorded as shown.
- **Focused command** (repository root):
  ```bash
  pytest -q \
    backend/tests/test_computer_use_execution_use_case.py \
    backend/tests/test_computer_use_payload_import_action_integration.py
  ```
  **Result:** **26 passed in 2.20s**, zero failures.
- **Full Backend command** (repository root): `pytest -q backend/tests`.
  **Result:** **2,918 passed, 11 skipped, 448 subtests passed in 16.09s**, zero failures.
- **Fix commits included in the tested fast-forward:** `3b23aa3ed55b8badcaabd652217789b7d292274d` updates the canonical-executor regression to use the supported `launch_application` Chat path while retaining the `UNVERIFIED` assertion when independent outcome evidence is absent; `690e7bec23ebe4de5d289a674821bf5ac8e8e7ef` removes the obsolete process-wide `enabled` argument from the payload integration test; `038cc7190fe7fd9df25d539980cab8ef4e3076ff` clarifies the request-scoped execution gate in the use-case docstring.
- **Evidence provenance:** both commands, fast-forward output and complete pytest summaries were supplied by the developer from the local Mac. The assistant did not execute tests. No claim is made about tests outside `backend/tests`, Desktop/Flutter tests, live macOS/TCC behavior, or end-to-end acceptance.
- **Acceptance boundary:** full Backend suite PASS for this checkout. This does not by itself mean ADR-080 CU-A is accepted; Task API/TaskRunner durable Session lifecycle integration and the remaining ADR-080 batches remain open. Preserve all `backend/data/` artifacts.

---

## 2026-11-13 — ADR-080 Computer Use regression baseline (SUPERSEDED BY POST-FIX PASS BELOW)

- **Developer-run command** (repository root): `pytest -q backend/tests`.
- **Reported result before the test-alignment commits:** **2,916 passed, 11 skipped, 448 subtests passed, 2 failed in 16.07s**.
- **Failure analysis:**
  1. `test_use_case_dispatches_through_canonical_action_executor` used a legacy `click` Chat execution proposal. The current canonical Computer Use executor deliberately rejects native CLICK without a trusted durable Operation Action context and native-input adapter. The regression now exercises the supported Chat `launch_application` path and continues to assert `UNVERIFIED` when independent outcome evidence is absent; no native-input guard was weakened.
  2. `test_approved_payload_uses_canonical_action_path_and_remains_unverified` passed the retired process-wide `enabled` constructor argument. The global switch was intentionally removed; request-owned `computer_use_enabled`, proposal approval and atomic request admission remain authoritative. The obsolete test argument was removed without changing runtime behavior.
- **Source/test commits:** `3b23aa3ed55b8badcaabd652217789b7d292274d` updates the canonical-executor regression; `690e7bec23ebe4de5d289a674821bf5ac8e8e7ef` removes the obsolete test argument; `038cc7190fe7fd9df25d539980cab8ef4e3076ff` corrects the stale use-case docstring to describe the request-scoped gate.
- **Historical status:** this was the pre-fix failure baseline. It is superseded by the post-fix focused and full Backend PASS recorded above.
- **Evidence provenance:** command and full terminal output were supplied by the developer. The assistant did not execute local tests or validation. The transcript did not include `git rev-parse HEAD`; no local checkout SHA is inferred.
- **Acceptance boundary:** no claim of full Backend PASS or ADR-080 CU-A acceptance. Preserve all `backend/data/` artifacts.

---

## 2026-11-13 — ADR-080 CU-A Session Store fixture correction (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- **Source commit:** `fe05249394adadfa18cb824d217214772b6fec11` on `main`; changed `backend/tests/test_computer_use_session_store.py` only.
- **Change:** replaced invalid non-hex repeated opaque IDs in iteration/operation/tool-call fixtures with valid lowercase hexadecimal IDs; added a regression proving a non-hex `IterationStarted.iteration_id` is rejected without persisting an event or advancing Session revision. Production validation was not weakened.
- **Developer-run command** (repository root, after `git fetch origin` and `git merge --ff-only origin/main`):
  ```bash
  pytest -q backend/tests/test_computer_use_session_store.py
  ```
  **Result:** **14 passed in 0.12s**, zero failures.
- **Evidence provenance:** fast-forward output to abbreviated commit `fe0524939` and complete focused pytest output were supplied by the developer. A full local commit SHA from `git rev-parse HEAD` was not supplied; the remote source commit SHA above is the exact commit returned by GitHub.
- **Acceptance boundary:** focused Session Store module only. No full Backend suite, TaskRunner integration, Provider Tool Interface, Desktop/macOS, TCC or end-to-end validation is established. CU-A remains PARTIAL pending Task lifecycle integration and broader regression evidence.
- The assistant did not execute local tests. No `backend/data/` files were changed.

## 2026-11-13 — ADR-080 documentation consolidation (DOCUMENTATION REVIEW ONLY)

- **Base repository commit:** `9bc7fbd2a3d2b9e73c02aae65b1594ddce0f1d81` on remote `main`.
- **Working branch:** `docs/task-level-computer-use-adr-080`, created from that exact commit because no local repository checkout was available in this execution environment.
- **Scope:** ADR-080, canonical Task-level Session Contract, comprehensive Computer Use implementation inventory, authority/index references, archival status and removal of duplicate standalone Computer Use contracts.
- **Runtime code:** unchanged. No Action was enabled. No `backend/data/` path was accessed or modified.
- **Validation:** no local tests, formatter, analyzer, compile, build, macOS/TCC or E2E command was run. This is a documentation-only review; do not claim runtime validation PASS.
- **Review basis:** remote source files for Task API, TaskRunner, ProviderBridge, Operation model/catalogue, approval APIs, ingress/session bootstrap, Desktop Operation runner and visual capture ledger, Vision adapters, Request lifecycle and existing validation evidence.
- **Acceptance boundary:** the document distinguishes source implementation from live acceptance. Task-level durable Session orchestration, generic Provider Tool Interface, iteration persistence, feedback/replanning and full E2E remain NOT IMPLEMENTED.
- **Required next step:** developer fetches the branch, reviews the documentation diff and runs the repository's documentation/link checks locally before merge.



## 2026-11-13 — ADR-079 API Vision deadline and cancellation fences (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Source implementation commits: `3c2e38e780b528d776475879b71c8a941e3595ca` adds fail-closed Operation deadline validation, RequestState revalidation before evidence access and immediately before remote image disclosure, and durable Operation identity/status/deadline revalidation before the typed API Vision adapter. Test commit: `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1` adds expired-deadline, cancellation-race and exact-destination success regressions.
- The earlier active-RequestState guard remains in force: only `awaiting_computer_use` requests bound to the exact Operation/provider/model may proceed. Invalid or expired Operation deadlines are rejected before Provider lookup or evidence access. Cancellation or a changed/terminal Operation detected during preparation is rejected before image egress.
- Developer-run command from repository root: `pytest -q backend/tests/test_computer_use_operation_api.py`.
- Result supplied by the developer: **20 passed, 6 subtests passed in 0.49s**; zero failures.
- Evidence provenance: terminal output and `git status --short --branch` were supplied by the developer. The branch reported `main...origin/main` with no ahead/behind marker; the output did not include `git rev-parse HEAD`, so the exact local checkout SHA at test time is not independently proven. Remote `main` was verified at `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1`.
- Acceptance boundary: PASS for the named Backend API test module only. This does not establish full Backend/Desktop regression, live API image delivery/privacy, Local-model vision delivery, live Debug macOS/TCC attribution, native UI effects or end-to-end observe/act/verify acceptance. ADR-079 remains in progress; no production Action is enabled by this increment.
- No `backend/data/` files were changed. Preserve the developer's local runtime artifacts.
---

## 2026-11-12 — ProcessManager cancellation tombstone capacity and lifecycle integration (DEVELOPER-REPORTED FOCUSED LOCAL PASS)

- **Validated source checkout:** `f21e5fa6b4bd7bda56df5ee73baba8ff6a3b2fd1` on `main`; the developer supplied the successful fast-forward output from `493e934438ee731b53cd293dc2b2e90551ae143b` to this exact source commit before running the suites.
- **Command 1** (repository root):
  ```bash
  pytest -q backend/tests/test_process_manager.py
  ```
  **Result:** **19 passed in 1.28s**, zero failures.
- **Command 2** (repository root):
  ```bash
  pytest -q backend/tests/test_request_worker.py backend/tests/test_request_state_persistence.py
  ```
  **Result:** **28 passed in 1.54s**, zero failures.
- **Combined result:** **47 passed** across the three named Backend modules.
- **Covered boundary:** bounded ProcessManager cancellation tombstone admission; preservation of existing unexpired entries; idempotent re-latching; capacity reservation for active request IDs; request cancellation latching and fail-closed RequestStateManager transition; RequestWorker cancellation lifecycle and persistence regressions.
- **Source scope:** commit `f21e5fa6b4bd7bda56df5ee73baba8ff6a3b2fd1` changed `backend/agent/process_manager.py` and `backend/tests/test_process_manager.py`. The test suites in the second command exercised the existing RequestWorker and RequestState integration against that source checkout; no source edits were made in those files by this commit.
- **Evidence provenance:** exact commands, complete terminal output and preceding fast-forward sync output were supplied by the developer from the local Mac. The assistant did not execute tests or other validation commands.
- **Acceptance boundary:** PASS for these three focused Backend modules only. No claim is made for the full Backend suite, live Quartz/CGEvent delivery, actual UI effects, macOS TCC responsible-process attribution, live cancellation/deadline against real dispatch, packaged-app behavior, Desktop/macOS E2E or overall ADR-076 Batch 7 acceptance. Batch 7 remains open and the production default durable Action catalogue remains Launch/Focus only.
- No formatter, analyzer, compile, build, smoke test or full suite was run for this increment. The subsequent documentation synchronization is a separate docs-only commit and is not tested. Preserve all `backend/data/` artifacts.
- **Status:** focused validation PASS (47 tests); overall Batch 7 OPEN.

---

## 2026-11-12 — ADR-076 Batch 7 candidate Action descriptor contracts (DEVELOPER-REPORTED FOCUSED LOCAL PASS)

- **Validated source checkout:** `40d0b63d0cc4367bab2956f9ce30560b7d2bf753` on `main`. The developer confirmed this HEAD after fast-forward synchronization and before running the command.
- **Command** (from repository root):
  ```bash
  pytest -q \
    backend/tests/test_computer_use_action_descriptor_builder.py \
    backend/tests/test_computer_use_action_descriptor_catalogue.py \
    backend/tests/test_computer_use_operation_action_admission.py
  ```
- **Result:** **45 passed, 27 subtests passed in 0.22s**, zero failures.
- **Coverage represented:** Backend descriptor construction and catalogue metadata regressions; Operation Action admission regressions; candidate intent/target/effect contract behavior exercised by the three named suites.
- **Source scope:** commit `40d0b63d0cc4367bab2956f9ce30560b7d2bf753` changed `action_descriptor_builder.py`, `action_descriptor_catalogue.py`, `application_intent.py`, `operation_action_execution.py`, their three named Backend test modules, and Desktop Operation Runner effect/postcondition mapping with its regression tests.
- **Evidence provenance:** exact command and terminal output were supplied by the developer from the local Mac. The assistant did not execute tests.
- **Acceptance boundary:** focused Backend validation only. The production default durable Action catalogue remains closed to `CLICK`, `PRESS_KEY` and `TYPE_TEXT` (Launch/Focus remain the only enabled entries). Candidate metadata does not grant runtime capability or enable dispatch. This result does not establish live Quartz/CGEvent effects, actual macOS TCC responsible-process attribution, live cancellation/deadline, packaged-app behavior, Desktop/macOS E2E or full Batch 7 acceptance.
- No formatter, analyzer, compile, build, smoke test or full suite was run for this increment. Documentation synchronization is a separate docs-only commit; no tests are run for that documentation commit. Preserve all local `backend/data/` artifacts.
- **Status:** PASS for the three named Backend test suites only; Batch 7 overall remains OPEN.

---

## 2026-11-11 — ADR-076 Batch 7 macOS observation freshness regression validation (DEVELOPER-REPORTED PASS)

- **Tested checkout SHA:** `aed10774ec2d7b452f13fe397c06dba400b12d97`, confirmed by the developer with `git rev-parse HEAD` after a fast-forward from `859dce4d03f3fbafd92ea366c270269db54bc8a5`.
- **Command** (run from `backend/`):
  ```bash
  pytest -q \\
    tests/test_computer_use_adapter_hardening.py \\
    tests/test_macos_computer_use_adapter.py
  ```
- **Result:** **64 passed, 3 subtests passed in 0.11s**, zero failures.
- **Change under test:** the observation-freshness test fixture now uses a current UTC timestamp instead of a fixed timestamp from 2026-11-05. Production freshness enforcement was not weakened or changed by this fixture correction. The test module also exercises the adjacent adapter-hardening regressions included in the command.
- **Evidence provenance:** the developer supplied the complete command output and the immediately preceding checkout SHA. The assistant did not execute tests or other validation commands.
- **Acceptance boundary:** PASS for these two Backend test modules only. This is not validation of the entire Batch 7 integration, full Backend suite, live Quartz/CGEvent delivery, actual UI effects, responsible-process TCC attribution, live cancellation/deadline behavior, Desktop/macOS E2E or overall Batch 7 acceptance. The separate observation-snapshot registry suite was not included in this command.
- **Repository scope:** the only source-tree change in the preceding fixture commit was `backend/tests/test_macos_computer_use_adapter.py`; no Production source or `backend/data/` was changed by that commit. This validation run itself changed no files.
- **Status:** the fixture freshness regression is validated. Batch 7 remains incomplete; no Action catalogue expansion or new default-enabled Action is claimed.

---

## 2026-11-11 — ADR-076 Batch 7 semantic CLICK-checkbox / PRESS_KEY-Tab verifier focused validation (DEVELOPER-REPORTED PASS)

- **Tested checkout SHA:** not supplied in the terminal output; it is intentionally not inferred. The source baseline currently published before this documentation update is `f538373a8cd799a770d0915574e4e83d45016fee`, but that does not prove the developer's local checkout identity.
- **Commands** (each run from `backend/`):
  ```bash
  pytest -q \
    tests/test_computer_use_outcome_verification.py \
    tests/test_computer_use_operation_action_execution.py
  ```
  **Result:** 29 passed in 0.13s.
  ```bash
  pytest -q \
    tests/test_computer_use_observation_snapshot_registry.py \
    tests/test_computer_use_macos_native_input.py \
    tests/test_macos_accessibility_observer.py \
    tests/test_macos_computer_use_verification.py
  ```
  **Result:** 75 passed, 1 skipped, 7 subtests passed in 0.15s.
- **Combined focused result:** 104 passed, 1 skipped, 7 subtests passed across the six requested modules. The two commands and complete terminal outputs were supplied by the developer. The assistant did not execute these tests.
- **Covered boundary:** generic and semantic postcondition contracts; durable Operation execution/verifier handoff; observation snapshot ownership/freshness; native input adapter restrictions and receipts; macOS AX observer state normalization; independent checkbox-toggle and Tab-focus-movement verification.
- **Acceptance boundary:** PASS for these six focused Backend modules only. This is not full Backend validation, real Quartz/CGEvent delivery, actual UI side-effect acceptance, responsible-process TCC attribution, live cancellation/deadline behavior, Desktop E2E or overall Batch 7 acceptance. No live macOS/TCC scenario was reported.
- **Checkout identity follow-up:** capture `git rev-parse HEAD` alongside the next local validation output. No source SHA is inferred from the current remote branch.
- **Security/status:** semantic CLICK is restricted to an exact checkbox with independently verified state change; PRESS_KEY is restricted to Tab on a freshly revalidated focused semantic control with independently verified focus movement. Other click/key forms remain unavailable. The default durable Action catalogue remains closed; no new Action was enabled. Preserve `backend/data/`.

---

## 2026-11-12 — ADR-076 Batch 7 semantic CLICK/PRESS_KEY receipt target handoff (VALIDATION NOT RUN)

- **Source baseline:** `main` source commit `0de90668e1ae2bfaaa50788dfc096c020a40fd37`.
- **Changed source:** `backend/agent/computer_use/macos_native_input.py` now attaches an immutable semantic target locator to semantic CLICK and PRESS_KEY dispatch receipts. Locator fields are projected from the trusted `SemanticOperationTarget`: observation ref, application/window/element IDs, PID/process-instance ID, role, label and AX identifier.
- **Regression source:** `backend/tests/test_computer_use_macos_native_input.py` checks exact locator content and rejects mutation of the receipt locator.
- **Validation status:** NOT RUN. No pytest, formatter, analyzer, compile, build, smoke or macOS/TCC command was executed during implementation, in accordance with ADR-076 Amendment C. GitHub source commit is not validation evidence.
- **Acceptance boundary:** only the native adapter receipt metadata handoff is implemented. Durable Operation execution integration, independent CLICK/PRESS_KEY postcondition verification, real Quartz/UI effects, TCC attribution, cancellation/deadline and Desktop E2E remain open. The Action catalogue is unchanged and no new Action is enabled.
- **Safety:** no `backend/data/` files were changed.

---

## 2026-11-11 — ADR-076 Batch 4 Native Input source implemented; local validation pending

- Added the standalone Swift/Quartz CGEvent helper, typed Python adapter and 13 focused test cases; exact source paths and security boundary are specified in ADR-076.
- The adapter is not connected to product Action execution or the durable Action catalogue. It supports only semantic click, visual click and a restricted single-key allowlist. `TYPE_TEXT` remains excluded.
- **Validation NOT RUN:** Python tests, Swift type-check, formatter, analyzer, compile/build and native dispatch have not been run. Developer-machine validation is the next gate, one command at a time.
- Native macOS/TCC and real UI outcome acceptance remain Batch 7 gates. Preserve `backend/data/`.

---

## 2026-11-11 — ADR-076 Batch 3 Target Resolution focused local validation PASS (DEVELOPER-REPORTED)

- **Validated source checkout:** `3f3974625d018f0e18b3ee7151091d3e9f7ed4d9`; the developer's local HEAD was confirmed at this exact source commit before testing.
- **Developer-run commands from repository root:** `pytest -q backend/tests/test_computer_use_operation_target_resolution.py` — **5 passed**; `pytest -q backend/tests/test_computer_use_observation_snapshot_registry.py` — **19 passed**; `pytest -q backend/tests/test_computer_use_visual_evidence_store.py` — **7 passed**; `pytest -q backend/tests/test_computer_use_operation_action_execution.py` — **9 passed**; `pytest -q backend/tests/test_computer_use_operation_terminal_verification.py` — **8 passed**.
- **Combined focused result:** **48/48 tests PASS**, zero reported failures/errors. Each command was run separately and its complete terminal output was supplied by the developer.
- **Coverage represented:** Operation-bound semantic/visual target resolution; AX snapshot ownership and source-time freshness; exact-owner visual evidence metadata/PNG dimensions; pixel bounds and binding integrity; live callback revalidation; Action execution and terminal-verification regressions.
- **Evidence provenance:** developer-reported local Mac terminal output. The assistant did not execute these tests.
- **Acceptance boundary:** Batch 3 focused local test validation PASS only. No formatter, analyzer, compile/build, live macOS/TCC, Quartz dispatch, actual native pre-dispatch consumer integration or full E2E acceptance is evidenced. Batch 4 native input integration and Batch 5 catalogue consumption remain subsequent gates.
- **Safety:** no `backend/data/` files were changed, staged, cleaned, reset or committed. No global execution gate or Action catalogue expansion was introduced by Batch 3.

---

## 2026-11-11 — ADR-076 Batch 3 Target Resolution (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- **Repository baseline before edits:** main at 0b93332c82f1e09c7f1e40378158d40d8125785c.
- **Scope authority:** ADR-076 Batch 3, recorded in docs/03_ARCHITECTURE_DECISIONS.md: Operation-bound semantic AX and image-relative visual target binding, source freshness, exact ownership and live revalidation.
- **Source changes:** observation_snapshot_registry.py rejects AX source timestamps older than 30 seconds or more than 2 seconds in the future; visual_evidence_store.py exposes exact-owner, image-free metadata including PNG dimensions; new operation_target_resolution.py validates canonical Operation digest and request/Provider/model/conversation identity, application scope, semantic and visual binding, pixel bounds and revalidation.
- **Test source:** new backend/tests/test_computer_use_operation_target_resolution.py; existing AX snapshot registry and visual evidence store tests remain direct regressions.
- **Validation:** NOT RUN. No test, formatter, analyzer, compile, build, smoke or macOS/TCC command was executed during coding. No PASS is claimed. The developer must run only the essential local tests after Batch implementation, one command at a time, and return the complete output.
- **Limitations:** Batch 4 must implement native Quartz coordinate mapping and live native-window revalidation; Batch 5 must consume target refs only after catalogue/adapter/policy/verifier readiness. Native macOS/TCC and complete E2E acceptance remain open.
- **Safety:** no Action catalogue expansion, no native input dispatch, no Provider image disclosure, and no backend/data/ changes.

---

## 2026-11-12 — ADR-076 contract register and developer-driven Batch governance (DOCUMENTATION ONLY)

- **Repository baseline:** `main` at `0ca5eebbf09ca9ef25fac6cb751c4f539f7f58c1`.
- **Changes:** ADR-076 Amendment C establishes a strict no-validation-during-coding rule and a developer-driven, one-command-at-a-time, essential-local-test workflow. ADR-076 is declared the only open normative Computer Use contract; the obsolete Screen Observation contract and ADR-072 standalone contract authority are retired, and the earlier redesign proposal is closed as superseded.
- **Current implementation evidence:** Batch 2 source and direct/regression test-source changes were already committed before this documentation update; local tests/format/analyzer/build have not been run for that Batch. The existing validation record remains pending; this update does not claim a test result.
- **Current Phase:** stale “Batch 2 source not implemented” text was corrected to source implemented / local validation pending. Native macOS/TCC and end-to-end acceptance remain open.
- **Validation of this documentation-only change:** no local tests, formatter, analyzer, compile or build commands were run. GitHub commit/compare evidence is not a substitute for local validation.
- **Safety:** no runtime source, test source, dependencies, `backend/data/` or other user runtime data was modified.

## 2026-11-11 — Bundled GGUF runtime and Backend API model-backed smoke test (MACOS APPLE M4; DEVELOPER-REPORTED PASS)

- **Validated target:** macOS `darwin/arm64`, Apple M4, 16 GiB system RAM. Debug app bundle: `desktop/build/macos/Build/Products/Debug/desktop.app`. Backend was started with this exact `MYAGENT_APP_BUNDLE_PATH`; `GET /health` returned `status=ok`.
- **Bundled runtime identity:** `llama-cli` reported `0.7.0-dev (build 11669, commit 620d2225c)`, built for Darwin arm64. This matches the pinned llama.cpp revision prefix used by the bundle verifier.
- **Device discovery:** `llama-cli --list-devices` reported `MTL0: Apple M4 (12124 MiB total, 12123 MiB free)` and `BLAS: Accelerate`.
- **Standalone CLI generation:** the developer ran the bundled executable against `~/.myagent/models/dolphin3-ollama.gguf` with `--device MTL0 --n-gpu-layers 99 --ctx-size 2048 --batch-size 256 --predict 64 --threads 4`. The model loaded as `Q4_K - Medium`, text modality, and returned non-empty generated text. CLI reported prompt processing **109.9 tokens/s** and generation **20.5 tokens/s**.
- **Backend API generation:** the developer sent a direct HTTP request to `POST /api/v1/native-inference/gguf/generate` with `model_path=/Users/milad/.myagent/models/dolphin3-ollama.gguf`, the prompt `Explain what a local AI inference runtime does in three short sentences.`, `max_tokens=64`, `threads=4`, `gpu_layers=99`, and `context_size=2048`.
- **Observed API response:** HTTP **200 OK**; `status=completed`; `model_loaded=true`; `generation_enabled=true`; `runtime_id=llama.cpp-cli`; non-empty response; `model_size_bytes=4920749184`.
- **Post-generation status:** a subsequent `GET /api/v1/native-inference/status` in the same Backend process reported `reason_code=BUNDLED_RUNTIME_VERIFIED`, `signature_verified=true`, `artifact_digest_verified=true`, `verified_for_generation=true`, `ready_for_generation=true`, and top-level `generation_enabled=true`.
- **Commands / observed results:** `llama-cli --version` returned the version/revision above; `llama-cli --list-devices` returned the MTL0/Accelerate devices above. The model-backed CLI command and exact API request/response were supplied in the developer's terminal transcript in this conversation. The API response timestamp header was `Thu, 12 Nov 2026 00:46:09 GMT`.
- **Evidence provenance:** developer-provided macOS terminal output. The documentation agent did not execute the commands, inspect the live Mac, or independently reproduce the generation.
- **Automated tests:** NOT RUN as part of this smoke-test report. No Backend unit-suite, Flutter suite, formatter, analyzer, or Release build PASS is claimed.
- **Acceptance boundary:** PASS for the tested Debug app bundle's bundled-runtime verification, standalone Dolphin GGUF CLI generation, direct Backend GGUF generation endpoint, and post-generation readiness flags on this macOS Apple M4 host. The API request asked for `gpu_layers=99`; its response does not independently report the selected Metal device or measured API-path GPU utilization. Explicit `MTL0` selection and throughput evidence belong to the separate standalone CLI run.
- **Still open:** complete Desktop UI-to-Backend Chat E2E on this exact baseline; automated regression suites; Release packaging; Developer ID distribution signing/notarization; Windows; all-engine acceptance (ONNX Runtime, MLC LLM, whisper.cpp); other GGUF model families including the 27B Qwen files; cancellation/timeout/restart acceptance and benchmark memory measurements. This smoke test does not close Native Inference / Phase 25.7 overall.
- **Safety:** no runtime verifier/readiness bypass, model download, model replacement, engine installation, Computer Use execution, or `backend/data/` mutation was part of this validation. Preserve local `backend/data/` artifacts.

---

## 2026-11-11 — ADR-076 Batch 2 Dual Observation Runtime (SOURCE AND TESTS COMMITTED; LOCAL VALIDATION NOT RUN)

- **Source/test baseline before documentation sync:** `2e3ad3fa9cc50d526e50809625bbced830044644`; documentation updates are committed immediately after this source/test set.
- **Scope:** Backend consent/digest binding, dual observation API and lifecycle, bounded memory-only visual evidence, request cancellation/deadline cleanup, Desktop consent UI/transport/runner callback, native macOS Runner ScreenCaptureKit one-shot capture, and direct/regression tests.
- **Tests added/updated:** Backend `test_computer_use_operation_store.py`, `test_computer_use_operation_api.py`, `test_computer_use_visual_evidence_store.py`, `test_computer_use_dual_observation_runtime.py`, `test_task_api_cancellation.py`; Desktop `computer_use_operation_service_test.dart`, `services/computer_use_operation_runner_test.dart`, `widgets/conversation_timeline_test.dart`, `services/macos_visual_capture_service_test.dart`.
- **Execution status:** The repository agent did not run tests, formatting, static analysis, compile checks or native builds. This is intentional per the developer's instruction to run validation on their own system after the full code batch is complete. No PASS is claimed.
- **Backend commands** (run from `backend/` after pulling latest `main`):
  ```bash
  python -m unittest \
    tests.test_computer_use_operation_store \
    tests.test_computer_use_visual_evidence_store \
    tests.test_computer_use_dual_observation_runtime \
    tests.test_computer_use_operation_api \
    tests.test_task_api_cancellation -v
  python -m compileall -q agent api core tests main.py
  ```
- **Desktop commands** (run from `desktop/`):
  ```bash
  dart format lib/main.dart lib/services/computer_use_operation_service.dart \
    lib/services/computer_use_operation_runner.dart \
    lib/services/macos_visual_capture_service.dart \
    lib/widgets/conversation_timeline.dart \
    test/computer_use_operation_service_test.dart \
    test/services/computer_use_operation_runner_test.dart \
    test/services/macos_visual_capture_service_test.dart \
    test/widgets/conversation_timeline_test.dart
  flutter test test/computer_use_operation_service_test.dart
  flutter test test/services/computer_use_operation_runner_test.dart
  flutter test test/services/macos_visual_capture_service_test.dart
  flutter test test/widgets/conversation_timeline_test.dart
  flutter analyze
  ```
- **macOS acceptance:** Run the Debug app on macOS, independently verify Accessibility and Runner Screen Recording TCC, then exercise consent default-off, frontmost-app binding, exact `SCWindow.windowID`, one visible target window, multiple-window fail-closed behavior, independent modality failures, request cancellation, Operation deadline, and no-image-egress/no-disk persistence. The capture call requires Runner Screen Recording TCC and never requests it implicitly.
- **Acceptance boundary:** Source and test files are committed. All local tests/builds/TCC/E2E remain NOT RUN. Preserve `backend/data/`; do not report PASS until the developer supplies actual output and tested checkout SHA.

---

## 2026-11-11 — macOS application-process identity hardening (SEPARATE MAINTENANCE WORK; NOT ADR-076 BATCH 2 — FOCUSED BACKEND VALIDATION PASS, DEVELOPER-REPORTED)

- **Test scope:** four focused modules, run from `backend/`:
  ```bash
  python -m unittest \
    tests.test_computer_use_macos_application_process_binding \
    tests.test_macos_computer_use_verification \
    tests.test_computer_use_operation_terminal_verification \
    tests.test_computer_use_operation_action_execution -v
  ```
- **Result:** `Ran 34 tests in 0.129s` — **34/34 PASS**, zero failures/errors. The output lists all eight direct application-process binding tests and the relevant Action/Operation verification and execution regressions.
- **Static/whitespace checks:** `python -m compileall -q agent api core tests main.py` completed and returned to the shell without a reported error. `git diff --check` also completed without output/error.
- **Evidence provenance:** developer-provided macOS terminal transcript. The repository agent did not execute local tests. The transcript did not include `git rev-parse HEAD`, so the exact tested checkout SHA is **not recorded / not independently confirmed**. The validation is attributed to the Batch 2 source/test state, without asserting an unobserved SHA.
- **Acceptance boundary:** PASS for the separate process-identity hardening change's four focused Backend modules, compileall and whitespace check. This is NOT validation of ADR-076 Batch 2 Dual Observation Runtime. It does not establish full Backend-suite, live macOS/TCC Automation permission, actual native application-control or end-to-end acceptance. Those remain open.
- **Safety:** no evidence of `backend/data/` modifications was provided in this validation transcript; preserve all such local artifacts.

---

## 2026-11-10 — ADR-076 Desktop Operation runner focused local validation PASS (DEVELOPER-REPORTED)

- **Checkout:** `git rev-parse HEAD` returned `5ab37f64f3555e4203ba5ae2d026b1a17d58e754`, matching the then-current `main` head.
- **Formatting:** from `desktop/`, `dart format` was run over `lib/main.dart`, `lib/services/computer_use_operation_runner.dart`, `lib/widgets/conversation_timeline.dart`, `test/services/computer_use_operation_runner_test.dart`, and `test/widgets/conversation_timeline_test.dart`; the formatter reported five files formatted/changed. Tests below were run after formatting.
- **Focused Flutter tests** (from `desktop/`):
  - `flutter test test/services/computer_use_operation_runner_test.dart` — **7/7 PASS**.
  - `flutter test test/widgets/conversation_timeline_test.dart` — **12/12 PASS**.
  - `flutter test test/computer_use_operation_service_test.dart` — **8/8 PASS**.
  - `flutter test test/native_inference_service_test.dart` — **43/43 PASS**.
  - **Total: 70/70 PASS.** An initial attempt used the incorrect path `test/services/native_inference_service_test.dart` and did not execute a test; the corrected path above passed.
- **Analyzer:** targeted `flutter analyze` over the five Desktop files completed with **0 errors, 0 warnings and 27 info-level notices**. These info notices are recorded as non-failing lint output, not as a clean analyzer result.
- **Whitespace validation:** `git diff --check` completed without reported errors from the repository root.
- **Working-tree context:** local `git status --short` showed modifications to the five formatted Desktop files and numerous generated/modified `backend/data/` artifacts. These local files were not included in this documentation update; `backend/data/` must be preserved. The formatter had changed the Desktop files before tests, so this is evidence for the tested checkout plus local formatting output, not a claim that the working tree was pristine.
- **Evidence provenance:** all commands and outputs were run/reported by the developer on macOS; the repository agent did not run local tests.
- **Acceptance boundary:** PASS for the focused Desktop runner, timeline, Operation transport and native inference regression suites, targeted analyzer (with info notices), and whitespace check. This is not a full Flutter suite, full Backend suite, packaged macOS/TCC validation, native OS acceptance or end-to-end Computer Use acceptance.
- **Safety:** no Backend source or Action catalogue change is part of this validation update. No process-wide Execution Gate, native input or screenshot capability was introduced. Preserve all `backend/data/` artifacts.

---

## 2026-11-10 — ADR-076 Amendment A focused Backend validation PASS (DEVELOPER-REPORTED)

- **Tested checkout:** `4f7556ce670be8b5089a7445302b4c63eeee73d5`; terminal output showed `HEAD -> main, origin/main, origin/HEAD` at the same commit.
- **Focused modules:** `tests.test_computer_use_execution_use_case`, `tests.test_computer_use_operation_action_execution`, `tests.test_computer_use_operation_terminal_verification`, `tests.test_computer_use_operation_api`, `tests.test_computer_use_approval_api`, and `tests.test_agent_container_computer_use_composition` — **108 tests, all passed** (`Ran 108 tests ... OK`).
- **Static validation:** `python -m compileall -q agent api core tests main.py` completed without reported errors.
- **Repository check:** `git show --check --oneline HEAD` completed without reported whitespace errors.
- **Command context:** the shell was already in `backend/`; the attempted extra `cd backend` returned “no such file or directory”. The subsequent unittest and compileall commands nevertheless ran from `backend/` and succeeded; `cd ..` then returned to repository root for the Git check.
- **Evidence provenance:** developer-provided local terminal output. The repository agent did not execute these commands.
- **Acceptance boundary:** PASS for the six focused Backend modules, compileall and checked-commit whitespace validation. This is not a full Backend suite, Desktop runner, live macOS/TCC or end-to-end acceptance claim. No evidence of `backend/data/` modification was provided.
- **Safety:** process-wide Execution Gate remains removed; request-scoped approval, identity, durable admission, cancellation, deadline, TCC and evidence controls remain mandatory.

---

## 2026-11-10 — ADR-076 Amendment A enforcement (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- **Scope:** Removed process-wide `enabled` constructor arguments/properties and dispatch guards from `ComputerUseExecutionUseCase`, `OperationActionExecutionUseCase` and `OperationTerminalVerificationUseCase`; removed the corresponding AgentContainer configuration and API route gates.
- **Preserved controls:** request-owned `computer_use_enabled`, explicit Operation approval/digest, request/conversation/provider/model identity, durable Action admission, request fences, cancellation, Operation deadline, TCC, trusted evidence and independent terminal verification.
- **Compatibility:** API `execution_enabled` fields remain informational compatibility metadata only and are always true; they do not authorize or block a request. Desktop continues validating the response field shape.
- **Regression updates:** removed tests for process-level disable overrides; retained request-level disabled-session rejection and lifecycle/failure-path coverage.
- **Local validation:** NOT RUN by the repository agent. Run the focused Backend tests on the developer Mac; no PASS is claimed.
- **Safety:** no global Execution Gate, environment opt-in, default-off switch or replacement process-level toggle. Preserve `backend/data/`.

---

## 2026-11-10 — ADR-076 Desktop Action lifecycle orchestration (SOURCE IMPLEMENTED; LOCAL VALIDATION NOT RUN)

- **Source commit:** `ffaacc9a055292985c05818dbe8a02daf14e0b41` (local validation pending).
- **Scope:** Desktop-only orchestration for the existing Backend Operation Action admission, execution and terminal-finalization endpoints. No Backend source, Action catalogue, `backend/data/`, TCC, screenshot or native input code changed.
- **Implementation:** added `computer_use_operation_runner.dart`; wired the single Operation approval to sequential launch/focus Action admission and execution; added safe continuation only from a durable verified-success ledger prefix; exposed Action ledger state without per-Action approval controls.
- **Regression source added:** `computer_use_operation_runner_test.dart` and additional `conversation_timeline_test.dart` coverage for sequential launch/focus, fail-stop, ambiguous Action no-replay, verified-prefix continuation, idempotent replay, unsupported scope, and unresolved Action UI.
- **Local validation:** NOT RUN by the repository agent. No PASS/FAIL is claimed. The developer must validate the committed source on the local Mac.
- **Suggested commands** (from `desktop/`):
  ```bash
  dart format lib/main.dart lib/services/computer_use_operation_runner.dart lib/widgets/conversation_timeline.dart test/services/computer_use_operation_runner_test.dart test/widgets/conversation_timeline_test.dart

  flutter test test/services/computer_use_operation_runner_test.dart
  flutter test test/widgets/conversation_timeline_test.dart
  flutter test test/computer_use_operation_service_test.dart
  flutter test test/services/native_inference_service_test.dart

  flutter analyze lib/main.dart lib/services/computer_use_operation_runner.dart lib/widgets/conversation_timeline.dart test/services/computer_use_operation_runner_test.dart test/widgets/conversation_timeline_test.dart
  ```
  Then run `git diff --check` from the repository root.
- **Acceptance boundary:** focused Flutter validation for this new orchestration remains pending. The previously reported 62/62 parser/timeline/transport tests validate the earlier approval-surface baseline only; they do not validate this new runner. Native macOS/TCC and end-to-end acceptance remain open.
- **Safety:** Backend remains authoritative for descriptors, request fences, Action dispatch, evidence and terminal verification. No global Execution Gate, per-Action approval prompt, Action catalogue expansion or automatic replay of admitted/unknown Actions.

---

## 2026-11-10 — ADR-076 Batch 1 Operation deadline and restart recovery (SOURCE UPDATED; LOCAL VALIDATION PASS)

- Added durable no-dispatch expiry for an admitted Action whose immutable Operation deadline has elapsed before native dispatch.
- The execution use case checks the deadline before descriptor dispatch and again immediately before ActionExecutor; native timeout is clamped to the remaining whole-second Operation budget.
- Startup now recovers interrupted durable Operations before recovering persisted RequestStateManager lifecycles.
- Added regression tests for expired-deadline no-dispatch behavior, Computer Use request recovery and FastAPI lifespan recovery ordering.
- **Not run locally:** focused tests, compileall and diff-check. No PASS is claimed. `backend/data/` was not read or modified.
- Developer validation commands, from `backend/`:
  ```bash
  python -m unittest \
    tests.test_computer_use_operation_action_execution \
    tests.test_computer_use_operation_store \
    tests.test_computer_use_operation_api \
    tests.test_computer_use_operation_terminal_verification \
    tests.test_request_state_recovery \
    tests.test_main_lifespan_recovery -v

  python -m compileall -q agent api core tests main.py

  git diff --check
  ```

---

## 2026-11-11 — Post-removal execution-gate reference audit (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Audited the current `main` production composition, Computer Use Operation API routes, Action/terminal use cases, and remaining focused regression tests after the process-wide environment gate removal.
- No production reference to `computer_use_execution_enabled` or `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` was found in the inspected runtime composition/API/use-case paths. Runtime builders default to enabled; API capability projection reads the composed use-case state.
- Remaining `enabled=False` paths are explicit dependency-injection overrides on individual use-case instances. They are not an environment/process-wide gate and are retained as narrow unit-test seams. Request-scoped `computer_use_enabled`, approval, admission, cancellation, timeout, adapter, identity and evidence checks remain unchanged.
- Renamed the remaining gate-off test cases to describe explicit disabled dependency injection, removing the misleading implication that a default-off process gate still exists. No production runtime behavior changed.
- `backend/data/` was not read or modified.
- Local validation for this audit commit is pending developer execution; no new PASS is claimed.

## 2026-11-11 — Computer Use global execution gate removal (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source commit removes the process-level `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` check and composes all Computer Use execution use cases enabled by default.
- Updated API regression coverage to assert runtime composition is enabled without an environment opt-in. Existing unit tests for explicit disabled dependency injection remain test-only behavior, not a production global gate.
- Ordinary per-request enablement, approval, request identity, cancellation, timeout, platform adapter and evidence checks remain.
- **Not yet validated locally:** focused Backend suites, compileall and diff checks must be run by the developer on macOS. No PASS is claimed.

---

## 2026-11-11 — Product Chat inventory validation permit design proposal (DOCUMENTATION ONLY)

- **Scope:** source/architecture review of the existing `observe_running_applications` Chat Action and the safe path to live Product Chat validation while the global execution gate remains default-off.
- **Review findings:** canonical intent binding/canonicalization, proposal/approval, target-free adapter, public schema-v1 projection, request-bound TrustedCapabilityRegistry evidence validation, managed cancellation support, and gate-off non-execution regression coverage are present in the current source. The isolated Settings diagnostic remains a separate diagnostic path and is not Product Evidence.
- **Output:** proposed one-shot, in-memory, short-lived local Desktop permit design recorded in `docs/protocols/COMPUTER_USE_RUNNING_APPLICATIONS_VALIDATION_PERMIT_PROPOSAL.md` and linked from ADR-078 Amendment E.
- **Implementation:** none. No runtime files, endpoint, UI control, environment override, execution gate, TCC, Action/Operation catalogue, or `backend/data/` were changed.
- **Validation:** no tests were run for this documentation-only design batch. Existing test files were inspected; their presence is not a new test execution result.
- **Status:** PROPOSAL NOT ACCEPTED. Explicit security/architecture approval is required before implementation. Product Chat live inventory, TCC responsible-process attribution and ADR-073 E2E remain OPEN.
- **Safety:** `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset/default-off; no bypass is authorized; `RUN_PROCESS` remains disabled.

## 2026-11-11 — Product Chat running-app inventory gate-off safety hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- **Batch scope:** include target-free `observe_running_applications` in the existing managed proposal-cancellation allowlist and add API regression coverage for cancellation and gate-off non-execution. No independent execution route is introduced.
- **Source files:** `backend/api/computer_use_approvals.py`; `backend/tests/test_computer_use_approval_api.py`.
- **Documentation:** ADR-078 Amendment D in `docs/03_ARCHITECTURE_DECISIONS.md`; `docs/protocols/COMPUTER_USE_RUNNING_APPLICATIONS_DISCOVERY.md`; `docs/roadmap/CURRENT_PHASE.md`; `MYAGENT_PROJECT_CONTEXT_UPDATED.md`; `docs/history/CHANGELOG.md`.
- **Regression coverage added:** the inventory proposal is admitted only under explicit global User intent and can be approved, but when the process gate is disabled its execute endpoint returns `disabled / execution_disabled`, leaves the approval unclaimed, and does not invoke ActionExecutor. A second API regression confirms the action uses the existing managed cancellation boundary.
- **Local validation:** NOT RUN by the documentation agent. Developer must run the focused API test module, relevant Computer Use regression suites, compileall and diff-check. No PASS is claimed.
- **Acceptance boundary:** these are API lifecycle/security regressions only. They do not prove a live product-path AX read, request-bound Product Evidence from a real macOS invocation, or TCC responsible-process attribution. Do not use the isolated diagnostic result as Product Evidence.
- **Safety:** `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset/default-off; no new gate/override or bypass; `RUN_PROCESS` remains disabled; no changes to `backend/data/`.

## 2026-11-11 — Running Applications Diagnostic live macOS acceptance (DEVELOPER-REPORTED)

- **Batch scope:** record local validation and a fresh live macOS Running Applications Diagnostic after separating user-facing applications, background applications, and helper processes. No runtime source changes are made in this documentation batch.
- **Tested source baseline:** Backend implementation/test baseline `b3a48b5841b9b1e116421875e09bd3e50863adfe`. The developer also applied Dart formatting locally to the three diagnostic Desktop files before the final Flutter test/format checks; the formatted working-tree contents were not separately committed or SHA-identified by the supplied terminal output.
- **Backend tests:** from the developer's local Backend environment, the focused diagnostic / macOS observer / adapter command completed with **77 tests, OK** (77/77). The run included the corrected observer source assertion.
- **Backend static checks:** `python -m compileall -q agent api core tests`, `/usr/bin/swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`, and `git diff --check` completed without reported errors.
- **Desktop test:** `flutter test test/computer_use_running_application_diagnostic_service_test.dart` — **4 tests, all passed**.
- **Desktop formatting:** `dart format` applied formatting to `lib/services/computer_use_running_application_diagnostic_service.dart`, `lib/screens/running_applications_diagnostic_screen.dart`, and `test/computer_use_running_application_diagnostic_service_test.dart`. The follow-up `dart format --output=none --set-exit-if-changed` reported **3 files (0 changed)**.
- **Desktop analyzer:** `flutter analyze` completed and reported **17 info-level lint notices**, with no analyzer errors shown. The notices concern `native_inference_screen.dart`, `native_inference_service.dart`, `webview_bridge_service.dart`, and `webview_bridge_service_semantic_extraction_test.dart`; they are outside the three diagnostic files and are not counted as a clean analyzer run.
- **Live macOS diagnostic:** developer-reported output at `2026-11-11T03:13:17+00:00`: `Status: complete`; **34 primary applications, 24 background applications, 4 helper processes, 6 window titles**.
- **Evidence provenance:** developer-provided terminal output and live diagnostic summary. The documentation agent did not execute the tests or inspect the live macOS process inventory.
- **Acceptance interpretation:** the live run completed and returned distinct category counts. The supplied summary does not expose process-level classification, AX failure counts, truncation reasons, or repeat-run variance; therefore it does not independently prove zero helper AX failures or the absence of all truncation conditions.
- **Status:** **PASS for the reported focused Backend/Desktop tests, static checks, formatting, and one live diagnostic completion.** Flutter analyzer has 17 info notices. This is not overall Computer Use / ADR-073 / ADR-075 acceptance; product-action E2E and TCC responsible-process acceptance remain open.
- **Safety boundary:** `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset/default-off; `RUN_PROCESS` remains disabled. No changes to `backend/data/`, TCC, Action catalogue, Product Computer Use public schema, or Execution Gate.

## 2026-11-11 — Fix running-applications Swift observer compilation and regression assertion (SOURCE UPDATED / LOCAL RETEST PENDING)

- Developer-reported validation on the preceding main revision: 76/77 focused Backend tests passed; one source-inspection assertion expected serialized snake_case response keys inside the Swift discovery block, although those keys are emitted by the shared response encoder. Swift type-check also exposed a missing closing brace at the end of the discovery branch, an optional Bundle ID passed to a non-optional cleaner, and a resulting scope collision for the second `deadline`.
- Closed the discovery branch, made the already-validated Bundle ID unwrap explicit at the record-construction boundary, and aligned the regression test with the actual Swift local identifiers while asserting both non-user-facing categories branch before any AX application query.
- `backend/data/`, diagnostic/public schema, Product Computer Use projection, TCC, Action catalogue and Execution Gate are unchanged.
- Local Backend rerun and Swift type-check remain pending; no PASS is claimed.

## 2026-11-11 — Separate user-facing apps from background/helper processes (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Implementation commit: `27071d69946bc362991da3fc5f5fefebd6f50446`.

**Local validation for this source update:** NOT RUN by the assistant. Required commands from backend/: the focused three-module unittest command below, compileall, Swift typecheck and git diff --check. From desktop/: the diagnostic service Flutter test, Dart format check and flutter analyze. A live macOS diagnostic is also required. Do not treat source commit or CI as local validation.

- The diagnostic now classifies macOS processes into user-facing regular applications, accessory background applications and prohibited helper processes; WebKit subprocess bundle IDs and Dart .snapshot workers are explicitly treated as helpers.
- Internal helper/local response schema bumped to v3 with separate applications, background_applications, and helper_processes collections and category counts. Records are grouped by Bundle ID where available; no PID or executable path is returned.
- AX window enumeration is performed only for user-facing applications. Helper/background AX absence or failure does not truncate the main application inventory. The canonical Product Computer Use Action remains projected to public schema v1 and consumes only user-facing applications.
- Updated Backend validation, Desktop validation/UI, focused regression fixtures, ADR-078 Amendment C and diagnostic contract. No Execution Gate, TCC, Action catalogue, Product Evidence, Provider boundary or backend/data/ changes.
- Source has been committed; local Backend/Swift/Flutter validation and a fresh live macOS diagnostic remain pending. Product Chat E2E remains open.

---

## 2026-11-11 — Per-application Accessibility diagnostic status (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Developer-reported live diagnostic: 43 applications, 4 window titles, `status=truncated`; aggregate causes included inaccessible AX window metadata and incomplete application identity.
- Added internal helper / local diagnostic schema v2 with per-application `accessibility_status`: `available`, `no_windows`, `hidden`, `windows_unavailable`, or `identity_unavailable`. Identity-incomplete entries retain a safe app name and nullable bundle ID.
- Backend observer/service and Desktop client/UI validate and display the status; the diagnostic digest includes the new fields. The canonical Product Computer Use Action is explicitly projected to its existing public schema and excludes diagnostic statuses and process identifiers.
- No raw AX errors, retry, activation/input, screenshot/OCR/System Events/CoreGraphics fallback, Provider egress, persistence, Product Evidence expansion, Action catalogue, Execution Gate, TCC or `backend/data/` changes.
- Focused regression tests added; local execution, formatting, analysis and a fresh live diagnostic are pending. Product Chat E2E remains open.

---

**Required local validation (not run by the assistant):**

From `backend/`:
```bash
python -m unittest tests.test_computer_use_running_application_diagnostic tests.test_macos_accessibility_discovery tests.test_macos_computer_use_adapter -v
python -m compileall -q agent api core tests
/usr/bin/swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift
git diff --check
```

From `desktop/`:
```bash
flutter test test/computer_use_running_application_diagnostic_service_test.dart
dart format --output=none --set-exit-if-changed lib/services/computer_use_running_application_diagnostic_service.dart lib/screens/running_applications_diagnostic_screen.dart test/computer_use_running_application_diagnostic_service_test.dart
flutter analyze
```

After local validation, rerun Settings → Running Applications Diagnostic on macOS and report the per-application status list and aggregate reasons. Do not enable the Execution Gate; preserve `backend/data/`.

## 2026-11-10 — ADR-078 Amendment A diagnostic source implementation (NOT VALIDATED)

- **Source changes:** isolated Backend diagnostic service/router, FastAPI registration, Desktop HTTP client, explicit Settings screen and focused tests.
- **Backend tests added:** `python -m unittest tests.test_computer_use_running_application_diagnostic -v` (from `backend/`).
- **Flutter tests added:** `flutter test test/computer_use_running_application_diagnostic_service_test.dart` (from `desktop/`).
- **Expected additional checks:** `python -m compileall -q agent api core tests`; `flutter analyze`; `dart format --output=none --set-exit-if-changed lib/services/computer_use_running_application_diagnostic_service.dart lib/screens/running_applications_diagnostic_screen.dart lib/screens/settings_hub_screen.dart test/computer_use_running_application_diagnostic_service_test.dart`.
- **Execution evidence:** none supplied or executed by the developer in this step. All focused tests and local validation are **NOT RUN**; no PASS claim.
- **Security review recorded in source contract:** local Desktop auth, empty request, fixed scope, bounded observer timeout/result, one-active request, cooldown, generated request identity, no-store response, no Product Evidence/Provider/persistence path. Execution Gate and Action catalogues unchanged.
- **Live acceptance:** requires the developer's local macOS run through the new Settings UI and separate verification of the actual helper process TCC attribution. ADR-073 product E2E remains open.

---

## 2026-11-10 — ADR-078 Amendment A diagnostic architecture review (DESIGN ONLY)

- **Scope:** repository-grounded review and acceptance of a restricted local read-only inventory diagnostic contract.
- **Inspected:** `backend/agent/computer_use/macos_accessibility_observer.py` (observer API and 1–30 second timeout); `backend/agent/process_manager.py` (request ContextVar, managed subprocess, cancellation/capacity controls); `backend/api/local_client_auth.py` (per-launch local Desktop bearer); `backend/api/computer_use_approvals.py` (existing Chat approval router and gate composition); `backend/main.py` (router registration); `backend/agent/computer_use/macos_adapter.py` (product Action/evidence path); `ComputerUseExecutionUseCase` and ComputerUseEngine.
- **Decision:** a separate `POST /api/v1/computer-use/diagnostics/running-applications` route is accepted as a diagnostic-only local read. It must not invoke the Computer Use execution path or Product Evidence registry.
- **Contract:** empty request; Backend-owned maximum 10-second timeout; generated diagnostic request ID; one concurrent request; cooldown; bounded text-only response; local diagnostic SHA-256 checksum; no persistence, Provider egress or inventory-bearing logs.
- **Security:** Execution Gate remains default-off and unchanged; Chat Action allowlist, Durable Operation Action catalogue, TCC permissions and `backend/data/` remain unchanged.
- **Validation commands:** none. This was source/documentation inspection only; no tests, compile, analyzer or runtime command was executed.
- **Status:** ARCHITECTURE ACCEPTED; SOURCE IMPLEMENTATION / LOCAL VALIDATION PENDING. No PASS claim.

---

## 2026-11-10 — ADR-078 global AX inventory / macOS Debug TCC local validation (DEVELOPER-REPORTED)

- Tested Backend source checkout: `c7e4b847b7d36802cd16fd69146cc20b1f7458a5`.
- From `backend/`, developer-reported `python -m unittest tests.test_macos_computer_use_adapter -v`: **52 tests, OK**.
- From `backend/`, developer-reported `python -m unittest discover -s tests -v`: **2,666 tests in 13.503s; OK (skipped=11)**. This full-suite run includes the Backend regression coverage on that checkout.
- Developer-reported `python -m compileall -q .` completed without reported errors. `git show --check --oneline HEAD` displayed the tested HEAD commit and reported no whitespace/error output.
- Developer-reported macOS Swift checks: `/usr/bin/swiftc -typecheck` succeeded without reported errors for `macos_accessibility_observer.swift`, `macos_tcc_preflight.swift`, and `macos_unicode_input.swift` (**3/3 type-checks**).
- Developer-reported Desktop validation: `flutter test test/macos_accessibility_permission_service_test.dart` — **9/9 PASS**. `flutter analyze` reported **17 info-level lints**, with no errors or warnings in the supplied output; analyzer is not clean.
- Developer-reported `flutter run -d macos`: Debug app built and launched; Flutter reported “Failed to foreground app; open returned 1” but continued syncing, exposed the Dart VM Service and displayed the permissions screen. Treat the foreground warning as unresolved, not as a launch failure.
- In-app Computer Use Permissions screen, supplied by developer, reports **Accessibility: Granted**, **Screen Recording: Granted to MyAgent Runner**, and **Automation: “System Events responded”**. This is Runner/UI evidence and stronger than the standalone helper preflight. Screen Recording is not a prerequisite for the text-only inventory contract and must not be used to justify screenshot fallback.
- Validation classification: Backend unit suite, adapter module, Swift type-checks, Flutter focused test and the observed in-app TCC statuses are developer-reported PASS/evidence. These do **not** prove a successful live `observe_running_applications` result, request-bound inventory evidence, target enumeration correctness, or full ADR-073 E2E acceptance.
- Still OPEN: live global inventory execution/evidence validation, responsible-process attribution for any separate Backend helper process where applicable, and ADR-073 end-to-end lifecycle acceptance. Execution Gate remains default-off; do not set `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED`. Preserve `backend/data/`.

---

## 2026-11-10 — Backend global AX inventory batch (SOURCE IMPLEMENTED; VALIDATION PENDING)

- Base source: `main` / `84fde709333a843c586d9477186f6bd1f2c3aa76`.
- Added deterministic global-inventory intent tests, API proposal canonicalization/denial tests, adapter target-free validation/evidence tests, helper-wrapper bounds/TCC failure tests, and execution-result evidence validation tests.
- Focused local command set is recorded in `docs/protocols/COMPUTER_USE_RUNNING_APPLICATIONS_DISCOVERY.md`.
- **No local test, compileall, formatter, Swift compilation, diff-check, or live macOS action was run by the assistant. No PASS is claimed.**
- Actual Debug helper TCC attribution and ADR-073 E2E acceptance remain open. Execution Gate remains default-off; preserve `backend/data/`.

---

## 2026-11-10 — B1B full Backend suite PASS (developer-reported)

- Tested source: `main` at `dc76c1d4e08416ebb0a347aa81cc78b13adb597d`.
- Command: `python -m unittest discover -s tests -v` from `backend/`.
- Result: **2,649 tests; 0 failures/errors; 11 skipped; 12.605 seconds — PASS**.
- This run validates the test-only deterministic identity correction for `test_canonical_digest_is_stable_for_mapping_order`. Production Operation ID generation and digest binding are unchanged.
- Evidence: developer-provided terminal output in conversation. No separate focused rerun, formatter, Flutter validation or live macOS/TCC acceptance was reported by this run.
- **Next validation:** Batch 2H local Debug macOS acceptance, including actual TCC responsible-process attribution, explicit Automation probe, harmless approved app controls and ADR-073 lifecycle/fail-closed checks. See `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.
- Execution Gate remains default-off. Preserve local `backend/data/`.

**Status:** PASS — full Backend unit-test discovery. macOS/TCC and product acceptance OPEN.

---

## 2026-11-10 — Full Backend suite PASS after canonicalization test correction

- Tested source: `main` at `dc76c1d4e08416ebb0a347aa81cc78b13adb597d` (developer-reported checkout after syncing the test-only correction).
- Command: `python -m unittest discover -s tests -v` from `backend/`.
- Result: **2,649 tests; 0 failures/errors; 11 skipped; 12.605 seconds** — **PASS**.
- This supersedes the immediately preceding run on `832399e82baa24e2ce8a679fe539c52efdea1be0` (2,649 tests, one failure, 11 skipped). The sole failure was the mapping-order canonicalization test comparing two separately generated random Operation IDs. The test now fixes the generated ID within the test; production ID generation and digest binding are unchanged.
- Evidence classification: developer-reported local terminal output. Focused module rerun was not separately reported; the full discovery run is the validation evidence for the corrected test.
- This closes the full Backend-suite gate for the current source. Formatter, packaged macOS/TCC acceptance and live OS action acceptance remain open. Execution Gate remains default-off; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve local `backend/data/`.

**Status:** PASS — full Backend unit-test discovery. Platform/product acceptance remains open.

---

## 2026-11-10 — Full Backend suite initial run (ONE TEST FAILURE; TEST FIX COMMITTED / RERUN PENDING)

- Developer-reported command: `python -m unittest discover -s tests -v` from `backend/`, on source commit `832399e82baa24e2ce8a679fe539c52efdea1be0`.
- Result: **2,649 tests run; 1 failure; 11 skipped**. The only reported failure was `test_canonical_digest_is_stable_for_mapping_order`.
- Source review found that `ComputerUseOperation.from_proposal` generates a fresh Backend-owned random `operation_id` for every construction and correctly includes that ID in the canonical digest. The test compared two complete envelopes/digests created with different random identities, so it did not isolate mapping-order stability.
- A test-only correction fixes the generated ID within this test using a mock, retaining production ID generation and digest binding unchanged. The corrected test and full suite require developer rerun; no post-fix PASS is claimed.
- Execution Gate remains default-off; preserve local `backend/data/`.

---

## 2026-11-10 — B1B authenticated Operation Action lifecycle API (FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN)

- Tested source: `main` at `15cde220e7151eaacbdb51f9e2ef8fee6374fc50`; developer successfully fetched and fast-forward merged `origin/main` before the API test run.
- New API suite: `python -m unittest discover -s tests -p 'test_computer_use_operation_api.py' -v` from `backend/` — **7/7 PASS**. Coverage reported by the test names includes fixed Backend Action envelope construction, gate-off admission and execution, exact durable identity handoff, local Desktop authentication and terminal-finalization gate/handoff.
- Related regression batch was run before the final fast-forward, on the preceding checkout `f64467d28c27489d1c9567c7e805e63c624d434b`: Action admission **7/7**, Action execution **9/9**, terminal verification **9/9**, Operation store **16/16**, AgentContainer composition **15/15**, approval API **43/43** — **99/99 PASS**. The Operation API test command on that earlier checkout discovered 0 tests; it is superseded by the successful 7-test run on the current checkout.
- On current checkout `15cde220e7151eaacbdb51f9e2ef8fee6374fc50`, `python -m compileall -q agent core tests` completed with no reported errors and repository-root `git diff 965187bd3834cecb51b5f85fc914beffd1ddc2ed..HEAD --check` produced no output/errors.
- The earlier `git pull --ff-only origin main` attempt failed with “Cannot fast-forward to multiple branches”; this was resolved by `git fetch origin main` followed by `git merge --ff-only FETCH_HEAD`, which fast-forwarded successfully to the tested API source.
- Evidence classification: developer-reported local execution. The 99 related regression tests ran on the immediately preceding source commit; the 7 new API tests, compileall and diff-check ran after the successful fast-forward to the current source SHA.
- Full Backend suite, formatter, packaged macOS/TCC acceptance and live OS action acceptance were not run/reported. No end-to-end product acceptance is implied. Execution Gate remains default-off; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve all local `backend/data/` artifacts.

**Status:** PASS — focused authenticated Operation API tests and related regression selection. Broader B1B integration, full-suite and platform acceptance remain open.

---

## 2026-11-10 — Operation terminal verification focused validation PASS (DEVELOPER-REPORTED)

- Corrected checkout: `main` at `f64467d28c27489d1c9567c7e805e63c624d434b`, pulled by the developer before the final rerun.
- `python -m unittest discover -s tests -p 'test_computer_use_operation_store.py'` from `backend/` — **16/16 PASS** on the corrected checkout. This closes the one fixture-only failure from the preceding run; the successful Action fixture now includes its required durable `evidence_id`.
- On the preceding implementation checkout `9bbe087f8e4e0502b2e6ec0d914f60cf901f6ac3`, developer-reported focused results were: terminal verification **9/9 PASS**, Action admission **7/7 PASS**, AgentContainer composition **15/15 PASS**, and `python -m compileall -q agent core tests` completed without reported errors.
- `git diff 965187bd3834cecb51b5f85fc914beffd1ddc2ed..HEAD --check` — no output/errors on corrected checkout `f64467d28c27489d1c9567c7e805e63c624d434b`.
- Across the reported focused suites, **47 tests passed** (31 on `9bbe087`, 16 on `f64467d`). The intervening `f64467d` commit changes the test fixture and documentation whitespace only; it does not change production implementation.
- Full Backend suite, formatter, packaged macOS/TCC and live OS acceptance were not run/reported. This is focused Backend evidence only, not full B1B/product acceptance.
- Local `backend/data/` artifacts were intentionally preserved. Execution Gate remains default-off.

**Status:** PASS — Operation terminal-verification focused validation and related store/admission/composition regressions are complete. Broader B1B integration and live macOS/TCC acceptance remain separate gates.

---

## 2026-11-09 — B1B post-fix local regression results (DEVELOPER-REPORTED PASS)

**Tested source:** main commit 965187bd3834cecb51b5f85fc914beffd1ddc2ed.
**Subsequent implementation commit:** `5b326d5b8f94b4f4608145ea04bd18787af94a23` (terminal-verification tests are not yet validated).

- OperationEvidenceStore focused suite: **5/5 PASS**.
- Integration selection: **74/74 PASS**.
- Five Action execution/admission tests that had failed before the source fixes were rerun individually: **5/5 PASS**. These five tests are already included in the 74-test integration selection.
- Total: **79 distinct test cases**, **84 test executions** including the five individual reruns.
- Exact shell command strings were not included in the developer report.
- Full Backend suite, compileall, formatter, git diff-check, packaged macOS, TCC and live OS verification were not reported as run.

This supersedes the earlier B1B post-fix validation PENDING note for the focused evidence-store and integration selections only. It does not constitute full-suite or platform acceptance.

---

## 2026-11-09 — Operation terminal verification and atomic finalization (SOURCE UPDATED; VALIDATION PENDING)

**Base:** main / 965187bd3834cecb51b5f85fc914beffd1ddc2ed.

New tests added in backend/tests/test_computer_use_operation_terminal_verification.py and related Operation store, RequestStateManager and AgentContainer tests. They cover terminal success/failure/unknown, default-off behavior, cancellation during verification, durable Action evidence revalidation, exact condition coverage, terminal replay, atomic admission closure and the macOS read-only verifier boundary.

**Execution:** these new tests, the related regression suites, compileall, formatter and git diff-check have NOT been run locally by the assistant. No PASS/FAIL claim is made for this source batch. No OS action or live macOS/TCC validation was performed.

**Status:** SOURCE UPDATED — LOCAL VALIDATION PENDING. Developer must run the focused commands against the committed source SHA before this batch can be accepted.

---

## 2026-11-09 — B1B failure-path corrections (SOURCE UPDATED; LOCAL RETEST PENDING)

- Corrected the Operation Action executor's evidence-reader invocation to honor the trusted reader's keyword-only `request_id` and `content_ref` contract. Previously the positional call raised `TypeError`, which was caught as an evidence-persistence failure and incorrectly downgraded verified success/failure outcomes to `unknown`.
- Corrected Request Fence persistence-failure handling in the admission coordinator: unwrap the nested durable ledger `entry` returned by the RequestStateManager claim callback before reading `action_id` and `action_digest`; transition that exact durable Action claim to `unknown`.
- Existing focused tests already exercise both contracts: the execution fixture exposes a keyword-only `read_evidence`, and the admission failure test asserts Operation and Action ledger statuses become `unknown`. Test expectations were not weakened or changed.
- Developer-reported pre-fix local validation: Evidence Store 5/5 passed; integration selection 69/74 passed with five failures; all five failures reproduced individually. Source review identified the two implementation defects above.
- **Post-fix local validation: PENDING.** No local test, compile, formatter, runtime, diff-check or macOS/OS action was run by the assistant. Do not claim a post-fix PASS until the developer runs the focused and integration suites.
- Execution Gate remains default-off. No HTTP route, capability expansion, OS dispatch or `backend/data/` change.

---

## 2026-11-09 — B1B Durable Operation Evidence Store

 - Source commits: b86444541f7878b2891a6836a8f27d1ba0721180, f4b46cae4d7efca5fa61f8dad2998c40dbbc0e6b, 21e1690f681c70f5cd283576b8b2f924fb72aec7, 237f48dc6650bd9d5f70348a3af12a678ec59320, 840777627deb26d696b30e1718ed47a0ac5a591e, e938cdbefb48cb7e6846b77d938fe2483916eb24, 8c8f1bf35668d3cd1e95fd566618a0729c03ae83, 487862961674be989634f706922c7705c454f04c, 3b57bf9d4f77bb6dab9300c298d26cd4ee09a9cf, 12afc7885966c7e6d1c309685b2ccb8c956551c3, 58db53e6d04965c44d9472cbf57548efcfcb4b6c, 86680191f9f8c662fa49663737a62f280e79883f, 5d0cf3aa2f41b9b3310cafdc87bf9823baf7366a, 424ad1f51bff8035004ce7c80c5e4ab90da51e4b, 5ac4e8288d287dc8681c82553f88453187221b81, 0e7a16b930f891d8118d747580249b84455ee407, cdfb772b209bdea2e985e799bb465002ae24ae04, 1a10e4f429dba7a00e5664497247410e5a181c37, 6f354b467073a1c7b3758d928f946be8b3c493a4, ee3da443ea2a153549293286543a321588cb5237, d5459b529b861190718a0087281631469f8f8b68, 4e239293d97534bfb53cafb347ba3b776c3c8fb2.
- Added tests for durable restart reads, exact Action/Operation identity binding, success-condition binding and incomplete evidence rejection.
- Execution: local tests, compile, formatter, runtime, diff-check and OS commands NOT RUN under the standing user instruction. No PASS/FAIL evidence is asserted.
- No backend/data/ files were accessed or changed; no OS action was invoked; Execution Gate remains default-off.
- Status: SOURCE UPDATED — LOCAL VALIDATION PENDING.

**Follow-up commits:** `a5e005c7821c2ba5997d5b9a5f909ec9cb7e5b9f` moves terminal ledger replay ahead of active-fence validation so completed/failed/unknown Action retries are read-only and never redispatch; `254d26ad2f333cf7da5e555db9139e5a9424429c` adds its regression case. The Operation protocol and Backend execution lifecycle contracts now document this replay rule. Validation remains NOT RUN.

## 2026-11-09 — B1B trusted Operation Action executor and independent outcome verification

- Source commits: `1133cb87142ea830b6b9d6ef632bddfe5d29c031`, `3e174a50ab0a784e256d67bdd00deb2ed740d63a`, `22bf8df5df72d51d6bb7b5aa72214d3bc0b00894`, `794db213edec98ea302463d44ede7ceb08c26139`, `9006852fb6c8c11d3487eb785c7ae1cceac199e7`.
- Added internal Operation Action execution consumer, exact-fence/descriptor revalidation, canonical ActionExecutor dispatch, independent macOS app-state evidence and action-level outcome persistence/release.
- Added focused tests for execution gate, success/failure/unknown outcomes, exact fence, executor exception, macOS verifier evidence and AgentContainer composition.
- **Execution:** local tests, compile, formatter, runtime, diff-check and OS execution commands NOT RUN under the standing no-validation instruction. No PASS/FAIL evidence is asserted.
- No HTTP route exposed. AgentContainer factory defaults disabled; explicit local macOS process gate unchanged. Operation terminal attestation remains a separate open step.
- Status: SOURCE UPDATED — LOCAL VALIDATION PENDING; B1B PARTIAL.

---

## 2026-11-09 — B1B atomic Operation Action admission coordinator

- Source commits: `0138980a149e327a58e50b640c682e042625baa5`, `ed51f0254e86139838a54615dba3eb704febdd6c`, `9dd7ca6ec3eff29dcc2f1d1503ff8505d2300a23`.
- Added internal coordinator for strict ActionProtocol normalization, trusted descriptor derivation, durable ledger admission under the request cancellation fence, fail-closed unknown transition on fence persistence failure, and read-only terminal idempotent replay.
- Added `backend/tests/test_computer_use_operation_action_admission.py`; expanded builder and RequestStateManager regression tests.
- **Execution:** tests, compile, formatter, runtime and diff-check commands NOT RUN under the standing no-local-test instruction. No PASS/FAIL evidence is asserted.
- No HTTP endpoint or executor dispatch path was added; the fence intentionally remains owned until trusted outcome integration exists. Execution gate unchanged.
- Status: SOURCE UPDATED — LOCAL VALIDATION PENDING; B1B PARTIAL.

---

## 2026-11-09 — B1B trusted Action descriptor builder

- Source commits: `1ea70eb50c7f6d99ab4657f58aec5d13c6d34baf` (builder) and `ab8b007b5f82ad7114edb54071c7d2d68f5c997c` (tests).
- Added a fail-closed internal builder for the two catalogue Actions only, with Operation digest/approval, policy fingerprint, request identity/lifecycle, intent, action/effect/target scope and exact postcondition checks.
- Tests added: `backend/tests/test_computer_use_action_descriptor_builder.py`; **NOT RUN** under the standing user instruction.
- Compile, formatter, runtime and diff-check commands: **NOT RUN**. No PASS/FAIL evidence is asserted. Static source inspection only.
- Not integrated with HTTP admission, RequestStateManager admission fence, executor or outcome verifier. Execution gate and denied Actions unchanged.
- Status: SOURCE UPDATED — LOCAL VALIDATION PENDING; B1B PARTIAL.

---

## 2026-11-09 — B1B v1 Action descriptor catalogue (LIMITED METADATA SLICE)

**Batch / task:** B1B-DESCRIPTOR-CATALOGUE-01
**Scope:** introduce a closed, versioned Backend-owned semantic catalogue for only the two Action types with existing explicit latest-user-intent guards and a trusted local application-state post-action receipt. This is not the descriptor builder or Action admission endpoint.
**Dependencies:** Operation Contract v1; `ComputerUseAction`; `proposal_matches_launch_intent` / `proposal_matches_focus_intent`; existing `application_running` / `application_focused` postcondition identifiers and trusted macOS application-state receipt.
**Base:** `main` / `e38c7dd7f32a71b0a44f22b9ae31836940117a8a`; Project Rules SHA `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`.

**Files added:**
- `backend/agent/computer_use/action_descriptor_catalogue.py`
- `backend/tests/test_computer_use_action_descriptor_catalogue.py`

**Catalogue version:** `myagent.computer-use-action-descriptor.v1`.
**Supported metadata entries:**
- `LAUNCH_APPLICATION` → `application.launch`; exact `application` parameter; explicit launch-intent guard; `application_running`; trusted macOS application-state receipt.
- `FOCUS_APPLICATION` → `application.focus`; exact `application` parameter; explicit focus-intent guard; `application_focused`; trusted macOS application-state receipt.

**Fail-closed behavior:** unknown or unreviewed Actions return no catalogue entry. `RUN_PROCESS`, `CLOSE_APPLICATION` and legacy image-valued `READ_SCREEN` have explicit deny entries. The resolver accepts only exact parameter shape and a bounded normalized application target. Provider-supplied effect, target binding, preconditions, postconditions or verifier metadata are neither accepted nor copied.

**Security/semantic limitation:** this catalogue returns immutable metadata only. It does not validate the registered latest User turn, effective ComputerUsePolicy, adapter support, Operation digest/scope, target freshness, request admission fence or approval state; it does not create a trusted target binding and cannot be used to admit or dispatch an Action. It does not solve Operation success-condition matching. No HTTP/API route, executor behavior, policy, storage, approval or execution gate changed. All other Action types remain unmapped until their trusted target/content and independent verifier semantics are established.

**Acceptance criteria for this slice:** closed two-entry mapping; exact parameter-key and target validation; Provider metadata injection rejected; explicit deny and unknown Action fail-closed; immutable metadata. Focused regression tests added but NOT RUN under standing user instruction.
**Validation:** NOT RUN; source inspection only; no PASS claim.
**Status:** B1B PARTIAL — SOURCE UPDATED / VALIDATION PENDING. Descriptor builder, authenticated HTTP Action admission, Operation executor/verifier integration and request-scope terminal release remain open. Execution Gate default-off; `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied; `backend/data/` untouched.

## 2026-11-09 — B1B trusted Action descriptor readiness audit (DESIGN INPUT REQUIRED)

**Batch / task:** B1B-DESCRIPTOR-GATE-01
**Scope:** source-grounded readiness review for the shared Backend-owned Action descriptor builder; no runtime/API change.
**Dependencies:** B1A canonical Operation envelope/store; B1B effective ComputerUseEngine policy fingerprint, durable Action ledger, RequestStateManager admission fence and terminal-success attestation; Operation Contract v1; ActionProtocol; existing Computer Use proposal admission path.
**Base:** `main` / `41ec061435871f9fcea1d1d8706af3f52bb8e898`; Project Rules SHA `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`.

**Inspected implementation:**
- `backend/api/computer_use_approvals.py`: Operation creation derives request/conversation/provider/model identity from Backend state and bounds Action types by the effective engine allowlist. Legacy per-Action admission separately normalizes through `ActionProtocol.normalize_many_strict`, applies action-specific latest-user-intent checks, validates request-owned payload/AX bindings, and calls `ComputerUseEngine.validate_proposal_request`.
- `backend/agent/computer_use/models.py` and `engine.py`: `ComputerUsePolicy` validates action membership, timeout and destructive flags; engine adds trusted adapter support and proposal validation. No canonical effect/target/content/postcondition descriptor is emitted here.
- `backend/agent/computer_use/observation_snapshot_registry.py`: provides request-owned expiring observation and target bindings; CLICK/TYPE_TEXT have specific binding checks in the legacy API. These checks are not yet shared with Operation admission.
- `backend/agent/computer_use/approval_store.py`: `admit_operation_action` deliberately accepts a prevalidated descriptor with exact fields `action_type/effect/target_binding_ref/content_binding_ref/parameters/preconditions/postconditions`, then enforces approved scope, path/content constraints, count/deadline, sequencing and idempotency. It cannot establish that descriptor semantics are true.
- `backend/agent/computer_use/operation_models.py`: proposal scope currently accepts bounded strings for allowed effects and action types; it does not define a canonical Action-to-effect taxonomy or verifier mapping.

**Readiness finding:** the trusted primitives exist in separate modules, but there is no source-backed canonical mapping for (1) each supported Action to its effect label, (2) target identity/reference rules for targetless, application-targeted and AX-element-targeted Actions, (3) content binding resolution for exact versus constrained content, and (4) deterministic preconditions/postconditions plus the independent verifier that can establish them. Existing per-Action intent guards are action-specific and cannot be generalized by treating Provider-supplied effect/target/content/postcondition claims as trusted. Therefore the shared builder and authenticated Action-admission endpoint are intentionally NOT implemented in this task; accepting a guessed descriptor would make the ledger's scope checks syntactic rather than semantic.

**Required design inputs before implementation:**
1. Define a closed, versioned Action descriptor catalogue for the currently supported ComputerUseAction values, including explicit deny entries for `RUN_PROCESS`, `CLOSE_APPLICATION` and legacy image-valued `READ_SCREEN`.
2. For each catalogue entry, specify canonical effect, allowed parameter schema, authoritative target source/reference, whether a fresh AX binding is mandatory, content-binding resolution, preconditions, postconditions and the exact trusted verifier/evidence source.
3. Define how Operation envelope `allowed_effects`, `application_targets`, `allowed_paths`, `content_bindings` and `success_conditions` are compared against those canonical values; no Provider-authored descriptor field may satisfy the comparison by itself.
4. Define fail-closed behavior for Action types whose postconditions cannot currently be independently verified; do not admit them merely because the adapter supports dispatch.

**Acceptance criteria for the next implementation slice:** a single Backend service accepts only canonical ActionProtocol output plus trusted request/Operation context; resolves current policy fingerprint and adapter support; applies the existing explicit intent guards; resolves request-owned fresh target/content references; derives all descriptor fields from closed Backend mappings; proves the descriptor is inside the approved Operation envelope; and returns a typed internal descriptor only. Tests must cover Provider tampering, unsupported/unmapped Action, stale/foreign target, out-of-scope effect/path/content, policy drift and missing verifier mapping. Only after that service exists may an authenticated HTTP admission endpoint call it and persist the result through the existing admission fence.

**Validation:** no tests, compile, or runtime commands run (standing user instruction). Repository source/contract inspection only; no PASS claim.
**Files changed in this audit:** documentation only — implementation state, B1 runtime specification, changelog, validation log and root project context.
**Status:** B1B remains PARTIAL — SOURCE UPDATED / VALIDATION PENDING. Trusted descriptor builder and HTTP Action admission remain NOT IMPLEMENTED; no runtime behavior or execution capability changed. Execution Gate remains default-off; `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied; `backend/data/` untouched.

## 2026-11-09 — Permissions layout widget-test invariant correction (SOURCE UPDATED; RETEST PENDING)

**Scope:** Fix the regression test failure caused by leaving Flutter's global debugDefaultTargetPlatformOverride set when the test body returns.

**Dependencies:** MYAGENT_PROJECT_RULES.md SHA 23f9d741fa4f6e95f73d453cbd9e1359de7e1888; current main HEAD before this correction 43794cf2284fe73727dfb4b08b5f0608ae58f8dc; permissions layout widget test and screen implementation.

**Developer-reported validation evidence:** the new layout test failed at TestWidgetsFlutterBinding._verifyInvariants because a foundation debug variable was changed by the test. The separate macOS permission-service suite passed 9 tests. flutter analyze reported 17 info-level lint findings. The attempted nested cd desktop failed because the shell was already in desktop; Flutter commands ran from the existing directory.

**Cause:** debugDefaultTargetPlatformOverride was reset in the outer tearDown callback, which ran too late to satisfy the test binding's invariant check.

**Correction:** restore debugDefaultTargetPlatformOverride to null in a try/finally block inside the widget test body, before testWidgets performs its final invariant checks. No production UI, TCC behavior or execution gate is changed.

**File changed:** desktop/test/screens/computer_use_permissions_screen_layout_test.dart.

**Commit:** 93034d12cf656ca930db5cb092303fcfdf642786.

**Validation after correction:** not run in this environment. Rerun the layout widget test and focused permission-service test locally. No PASS is claimed.

**Status:** TEST SOURCE CORRECTED ON main; LOCAL RETEST PENDING. Batch 2A TCC attribution and Batch 2B remain open; Execution Gate remains default-off.

---

## 2026-11-09 — Computer Use Permissions short-window overflow correction (SOURCE UPDATED; LOCAL RETEST PENDING)

**Scope:** Correct the vertical RenderFlex overflow reported in the Computer Use Permissions screen when the macOS window height is constrained; add a widget regression test.

**Dependencies reviewed:** Current main source for the permissions screen, native permission service and focused tests; Batch 2A TCC acceptance runbook; project rules SHA 23f9d741fa4f6e95f73d453cbd9e1359de7e1888.

**Baseline:** branch main; Batch 2A source baseline 5f6d27eaac2fa021b484c59551a2a03dc675e4f9.

**Files changed:**
- desktop/lib/screens/computer_use_permissions_screen.dart
- desktop/test/screens/computer_use_permissions_screen_layout_test.dart
- docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md
- docs/00_PROJECT_CONTEXT.md
- MYAGENT_PROJECT_CONTEXT_UPDATED.md
- docs/history/CHANGELOG.md
- docs/history/VALIDATION_LOG.md

**Acceptance:** the permissions content is vertically scrollable instead of requiring all permission controls to fit in the viewport; a widget test exercises a 900×600 logical-pixel window and checks for layout exceptions and access to the bottom controls. No TCC behavior or execution capability is changed.

**Developer-reported pre-fix evidence (from the supplied terminal output):**
- flutter test test/macos_accessibility_permission_service_test.dart: 9 tests passed.
- flutter analyze: 17 info-level lint findings were printed; no error-level diagnostics were shown in the supplied output.
- flutter run -d macos: Debug app built and connected to the Dart VM service; foregrounding reported open returned 1; the permissions screen then reported a vertical RenderFlex overflow of 159 pixels at a 526×538 constraint.
- The attempted nested cd desktop failed because the shell was already in the Desktop directory; subsequent Flutter commands nevertheless ran from that existing directory.

**Implementation commits:** screen scroll behavior e013ae0ed9f6d1cf438f8435218b9716b25bcc71; formatting/alignment bc5e0b9e8687806b3bfeaef24d43dc85080abfb2 and c644a6742a6c2c3adb39bfe1e4348aae2e34bdce; layout regression test 2c388d13eeaa0917659237aa5594010bbfd1ff3c and cleanup edf3706e6fb43aeaa4a2f12426cb9d18f9ce2294.

**Validation after correction:** not run in this environment. The new widget test, focused permission-service test, analyzer and actual Debug window resize/scroll check must be run locally. No post-fix PASS is claimed.

**Status:** SOURCE UPDATED ON main; LOCAL RETEST PENDING. Batch 2A TCC responsible-client acceptance and Batch 2B remain open. Execution Gate remains default-off.

---

## 2026-11-09 — CU-REDESIGN-BATCH-2A: Screen Recording TCC bridge (SOURCE UPDATED; LOCAL VALIDATION PENDING)

**Scope:** Add passive Screen Recording TCC status and explicit user-triggered request through the actual MyAgent Runner process.

**Dependencies reviewed:** `MYAGENT_PROJECT_RULES.md` SHA `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`; Batch 1 ADR-076 and Observation/Target contract; existing AppDelegate Accessibility/Automation bridge; Computer Use Permissions UI; macOS Debug TCC runbook; Batch 2 architecture proposal.

**Baseline:** branch `main`; base HEAD `595a9e2c5b468b15ca22db3d7fdf7bdbd2df42ff`.

**Files changed:**
- `desktop/macos/Runner/AppDelegate.swift`
- `desktop/lib/services/macos_accessibility_permission_service.dart`
- `desktop/lib/screens/computer_use_permissions_screen.dart`
- `desktop/test/macos_accessibility_permission_service_test.dart`
- `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`
- `docs/computer-use/COMPUTER_USE_ARCHITECTURE_REDESIGN_PROPOSAL.md`
- `docs/00_PROJECT_CONTEXT.md`
- `MYAGENT_PROJECT_CONTEXT_UPDATED.md`
- `docs/history/CHANGELOG.md`
- `docs/history/VALIDATION_LOG.md`

**Acceptance:** status inspection is passive and executes in Runner; TCC request is exposed only through explicit Settings interaction; permission is distinct from Operation consent; no automatic prompt, screenshot capture or Provider media disclosure is introduced.

**Required local validation (not run here):**
```bash
cd desktop
flutter test test/macos_accessibility_permission_service_test.dart
flutter analyze
flutter run -d macos
```

With the actual Debug app running, verify denied/granted status and responsible-client attribution in macOS Privacy & Security. Refresh must not prompt. Keep the execution gate unset.

**Validation performed:** repository/source consistency review only. No Flutter test, analyzer, Swift type-check or live macOS TCC interaction was run in this environment. No PASS is claimed.

**Status:** SOURCE UPDATED ON `main`; LOCAL VALIDATION PENDING. Batch 2B ScreenCaptureKit capture, consent binding and request-owned local evidence are not started. Execution Gate remains default-off.

---

## 2026-11-09 — CU-REDESIGN-BATCH-1: Operation authorization and v1 contracts (DOCUMENTATION REVIEW PASS; RUNTIME VALIDATION NOT APPLICABLE)

**Scope:** Formally accept ADR-076 and define versioned Computer Use Operation, approval, Action admission, observation, target and visual-consent contracts.

**Dependencies reviewed:** `MYAGENT_PROJECT_RULES.md` (blob `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`), root Project Context, ADR-073/ADR-075, redesign proposal, current Action/observation/evidence/chat/outcome boundaries and Batch 0 execution-gate decision.

**Baseline:** branch `main`; base HEAD `6961a63222ec93c3b6453c805f71501bba4176ff` before the Batch 1 documentation commits.

**Files changed:**
- `docs/03_ARCHITECTURE_DECISIONS.md`
- `docs/protocols/COMPUTER_USE_OPERATION_CONTRACT.md` (new, v1.0)
- `docs/protocols/COMPUTER_USE_OBSERVATION_TARGET_CONTRACT.md` (new, v1.0)
- `docs/computer-use/COMPUTER_USE_ARCHITECTURE_REDESIGN_PROPOSAL.md`
- `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md`
- `docs/00_PROJECT_CONTEXT.md`
- `MYAGENT_PROJECT_CONTEXT_UPDATED.md`
- `docs/history/CHANGELOG.md`
- `docs/history/VALIDATION_LOG.md`

**Acceptance:** one approval per bounded Operation; in-scope constituent Actions do not request repeated approval; new independent goals/material scope changes require a new approval; Action-level validation and freshness checks remain mandatory; lifecycle, trust, failure/recovery, compatibility and TCC matrix are defined; remote Provider visual disclosure remains prohibited by ADR-073; no OS input or execution gate is enabled.

**Validation performed:** source/document review and cross-document consistency review only. No runtime schema code or tests were added in this design/contract batch; Python/Flutter/Swift tests are therefore not applicable to this batch. No local test, formatter, analyzer or build command was run.

**Status:** PASS for ADR/documentation/contract acceptance and consistency review. Runtime implementation and its schema/regression validation are NOT STARTED. Existing per-Action runtime approval remains active. Execution Gate remains default-off. macOS TCC and ADR-073 E2E remain open.

---

## 2026-11-09 — CU-REDESIGN-BATCH-0: execution-gate containment (FOCUSED LOCAL VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

**Scope:** Restore ADR-073 default-off Computer Use execution and reconcile the conflicting ADR-075 gate-removal amendment.

**Dependencies reviewed:** `MYAGENT_PROJECT_RULES.md`, root Project Context, ADR-073/ADR-075, `execution_config.py`, `execution_use_case.py`, API composition, focused tests, Computer Use redesign proposal and macOS TCC acceptance runbook.

**Baseline:**
- Branch: `main`
- Base HEAD: `319c9da3b1e5fd119a0193a3711ddd9175faae18`
- Batch 0 source checkout validated locally: `2c5c41d6f5badeda556d9d177ad4dc4c47e13e60`
- Rules blob SHA: `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`

**Files changed:**
- `backend/agent/computer_use/execution_config.py`
- `backend/agent/computer_use/execution_use_case.py`
- `backend/api/computer_use_approvals.py`
- `backend/tests/test_computer_use_execution_config.py`
- `backend/tests/test_computer_use_execution_use_case.py`
- `backend/tests/test_computer_use_approval_api.py`
- `docs/03_ARCHITECTURE_DECISIONS.md`
- `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`
- `docs/computer-use/COMPUTER_USE_ARCHITECTURE_REDESIGN_PROPOSAL.md`
- `MYAGENT_PROJECT_CONTEXT_UPDATED.md`
- `docs/00_PROJECT_CONTEXT.md`
- `docs/history/CHANGELOG.md`
- `docs/history/VALIDATION_LOG.md`

**Acceptance contract:** Gate disabled by default on every platform; exact local process opt-in `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED=true` accepted only on macOS; malformed values fail closed; Provider/API request input cannot alter the process gate; execution use-case constructor defaults disabled. TCC and ADR-073 E2E acceptance remain separate. `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied.

**Validation commands required locally from `backend/`:**
```bash
python -m unittest tests.test_computer_use_execution_config tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v
python -m compileall agent api tests
git diff --check
```

Also inspect the composed runtime gate with the environment variable unset and with the exact local opt-in set; do not perform a real UI action for this gate-only batch.

**Developer-reported local evidence (after fast-forward pull to main):**
- Checkout delivered by `git pull --ff-only origin main`: `2c5c41d6f5badeda556d9d177ad4dc4c47e13e60`.
- Environment: `unset MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` before running the suite.
- Focused command: `python -m unittest tests.test_computer_use_execution_config tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v` — **70 tests, OK, 0 failures/errors**.
- Static checks: `python -m compileall agent api tests` completed successfully; `git diff --check` completed with no reported errors.
- The test output includes default-disabled, strict exact opt-in, malformed/noncanonical opt-in fail-closed and composed runtime-gate assertions.

**Direct runtime-gate evidence (developer-reported, macOS):**
```text
PASS: unset -> disabled
PASS: exact true -> enabled
PASS: noncanonical values -> disabled
```
The probe imported `computer_use_execution_enabled`, verified unset/default-off, exact lowercase opt-in, and rejection of `TRUE`, `True`, `1`, `false` and empty string. It restored the original environment variable afterward and did not perform any UI action.

**Evidence boundary:** These are developer-supplied local terminal results, not independently re-executed in this documentation update. **Batch 0 execution-gate validation: PASS (70 focused tests + compileall + diff-check + direct macOS gate probe, all developer-reported).** macOS TCC attribution, real UI dispatch and ADR-073 E2E acceptance remain OPEN; full runtime/product acceptance is still PENDING.

---

## 2026-11-09 — CU-REDESIGN-APPROVAL-01: operation-level approval design clarification

**Batch scope:** Documentation-only refinement of the Computer Use redesign proposal to define the approval boundary as one bounded user-intended Operation containing multiple implementation-level Actions.

**Dependencies:** `MYAGENT_PROJECT_RULES.md`, current `main` HEAD, the existing redesign proposal, project context and history records.

**Baseline:**
- Branch: `main`
- Base HEAD before this batch: `a5ff71c3b4d821e5a4b66b193798b9798561b3f0`
- Rules blob SHA: `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`

**Files changed:**
- `docs/computer-use/COMPUTER_USE_ARCHITECTURE_REDESIGN_PROPOSAL.md`
- `MYAGENT_PROJECT_CONTEXT_UPDATED.md`
- `docs/00_PROJECT_CONTEXT.md`
- `docs/history/CHANGELOG.md`
- `docs/history/VALIDATION_LOG.md`

**Acceptance definition:** One approval admits all necessary Actions inside the immutable Operation envelope; constituent Actions retain validation and live target checks without repeated user approval. New independent goals or material scope/effect changes require a new approval. Clarification, cancellation, policy denial, unknown outcomes and OS TCC prompts remain distinct. No per-Action approval prompt is emitted for an in-scope continuation.

**Validation:** GitHub `main` branch, rules and current document contents were fetched before edits. Documentation changes were applied sequentially to `main` using each freshly fetched blob SHA. No source code or runtime behavior changed. No local tests, Swift build, Flutter tests, macOS TCC operation or E2E were run; none are claimed.


**Follow-up consistency correction:** The Action catalogue and final acceptance checklist were aligned with the Operation-level approval unit; individual Action rows now explicitly inherit the enclosing Operation approval rather than implying separate prompts. Proposal follow-up commit: `9d40ff91b7cd113628a73a96fd2f77f35b388b1d`.

**Status:** OPERATION-LEVEL APPROVAL DESIGN RECORDED; DESIGN NOT FORMALLY ACCEPTED; IMPLEMENTATION NOT STARTED; ADR-073 REMAINS AUTHORITATIVE.

---

## 2026-11-09 — CU-REDESIGN-DESIGN-01: Computer Use architecture redesign proposal

**Batch scope:** Repository-grounded design proposal and bounded implementation plan only. No source-code or runtime behavior change.

**Dependencies reviewed:** `MYAGENT_PROJECT_RULES.md`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, system architecture, ADR-073/ADR-075, Computer Use architecture, Action intent binding, evidence envelope, observation binding, outcome verification, Chat integration and macOS TCC acceptance runbook.

**Baseline:**
- Branch: `main`
- Base HEAD: `0fd37c6acb49d7b33666ff63b6fe4d68cdecc81a`
- Rules blob SHA: `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`
- Proposal commit: `666a91c2b9457c695babc2cbf542391d643a796f`

**Design output:** `docs/computer-use/COMPUTER_USE_ARCHITECTURE_REDESIGN_PROPOSAL.md`. The proposal defines dual-modality observation, visual consent/privacy/TCC boundaries, unified evidence metadata, ranked target resolution, CGEvent native input, capability-gated Action catalogue, bounded Human-in-the-Loop session orchestration and batches 0–7.

**Acceptance:** Proposal remains explicitly unaccepted. ADR-073 remains authoritative; no screenshot/image route, new Action, CGEvent helper, approval behavior or execution gate was changed. Batch 0 is defined to resolve the default-off ADR requirement versus current macOS default-on source behavior before any new execution capability.

**Validation:** GitHub source/document inspection and design consistency review only. No local runtime tests, Swift build, Flutter tests, macOS TCC operation or E2E were run; none are claimed.

**Status:** DESIGN PROPOSAL RECORDED; IMPLEMENTATION NOT STARTED; ADR-073 ACCEPTANCE / GATE RECONCILIATION OPEN.

---

## 2026-11-09 — OBSERVE_UI_TEXT approval-focus correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

**Batch scope:** Remove the contradictory system-frontmost precondition from read-only macOS Accessibility observation so an explicitly approved OBSERVE_UI_TEXT proposal can inspect the selected target while MyAgent owns foreground focus. No input dispatch behavior is changed.

**Dependencies / contracts reviewed:** MacOSAccessibilityObserver, native Swift AX helper, MacOSComputerAdapter, request-owned ObservationSnapshotRegistry, COMPUTER_USE_UI_OBSERVATION_BINDING.md, and COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md.

**Root cause:** The Swift observer required NSWorkspace.shared.frontmostApplication to equal the target process both before and after AX traversal. During proposal approval, MyAgent can be the foreground application; the helper then returned unavailable even though the target application was running and had a valid focused document window. The adapter surfaced the resulting observation failure as ui_observation_unavailable_or_invalid.

**Repository baseline / implementation evidence:**
- Rules fetched from `main`: `MYAGENT_PROJECT_RULES.md` blob SHA `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`.
- Base `main` HEAD before this batch: `a9ceed3ce1d36148966a5b2f7d62bae4b0f1c446`.
- Implementation commits: Swift observer `557c070ab43ee45f2c2dfa0b5be5b5bf08266dca`; Python observer contract description `307a7a3175a8ef96510fdc4385fe81ab02a9af46`; regression test `9a2b0cf49d7925215d902322fadbbe4ae82de6e7`.
- Documentation commits: acceptance runbook `702371cf2b6e7f0a8ffd402c377e220d7c748661`; UI observation contract `4aa2aa01b9099efad798170fe19b10eff3f75140`; changelog `3f9990ea7b48e1643e73f67973d9a4e44da1e5e3`; project context `9a57b00d300e4c30dbc51d23b91d4d0505fa7cdb`; root context `3599bf852240fc44161d3148ca2f230c19ee306f`.
- Acceptance criteria: a target may be observed while MyAgent is frontmost; observer must not activate target; process/window identity and post-traversal focus stability remain mandatory; all input/approval gates remain unchanged.

**Correction on main:** The read-only observer now selects the target application's own kAXFocusedWindowAttribute, verifies that it belongs to that process's AXWindows, requires a unique window identity, and confirms the same focused-window AX object after traversal. It does not activate or focus the target. The separate CLICK/TYPE_TEXT input helpers still require the target to be frontmost and preserve their immediate process/window/element revalidation. Per-action approval, request identity, ActionProtocol/Validator/Executor, media prohibition, RUN_PROCESS restrictions and execution gates are unchanged.

**Files in scope:**
- backend/agent/computer_use/macos_accessibility_observer.swift
- backend/agent/computer_use/macos_accessibility_observer.py
- backend/tests/test_macos_accessibility_observer.py
- docs/protocols/COMPUTER_USE_UI_OBSERVATION_BINDING.md
- docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md
- docs/00_PROJECT_CONTEXT.md
- MYAGENT_PROJECT_CONTEXT_UPDATED.md
- docs/history/CHANGELOG.md

**Acceptance / validation commands (run locally from backend/):**

```bash
python -m unittest tests.test_macos_accessibility_observer tests.test_macos_computer_use_adapter -v
python -m compileall agent api tests
/usr/bin/swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift
git diff --check
```

Then run the opt-in real macOS test with a background target (TextEdit open with a disposable document while another app, e.g. MyAgent, is frontmost):

```bash
MYAGENT_REAL_ACCESSIBILITY_OBSERVATION=1 python -m unittest tests.test_macos_accessibility_observer -v
```

**Evidence:** No local command or live macOS observation was executed by this GitHub-only edit. Automated tests, Swift type-check, git diff --check, and live TextEdit observation while MyAgent is frontmost are PENDING. Do not claim PASS until the developer supplies actual local output. Preserve backend/data/; no execution gate changes are authorized by this batch.

---

## 2026-11-09 — Remove global Computer Use execution opt-in (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Removed the `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` environment-variable requirement. Computer Use execution is now enabled by default on macOS; non-macOS platforms remain unsupported by this macOS execution composition.
- Changed `ComputerUseExecutionUseCase` to default to enabled when constructed without an explicit override. The API composition uses the platform capability result and no longer depends on an environment flag.
- This removes the global feature-off switch only. macOS TCC permissions, per-action approval, immutable proposal digest, request/provider/model identity, intent binding, ActionProtocol, ActionValidator, live UI target revalidation and outcome handling remain in force.
- Updated regression tests to assert macOS default-on behavior and that environment values cannot silently turn it off. Local tests, compileall and live macOS TextEdit E2E remain pending; no PASS is claimed.

---

## 2026-11-09 — macOS adapter focused-test fixture correction (SOURCE UPDATED; LOCAL RETEST PENDING)

**Batch scope:** Correct four legacy TYPE_TEXT adapter unit-test fixtures after the focused local run exposed that they stopped at the new request-owned observation-binding guard. Production validation and security behavior are unchanged.

**Dependencies / contracts reviewed:** MacOSComputerAdapter._expected_text_target_parameters(), ObservationSnapshotRegistry.bind_target(), COMPUTER_USE_UI_OBSERVATION_BINDING.md, and the macOS Unicode helper boundary.

**Observed developer-reported evidence before correction:** The focused command ran 143 tests with 4 failures and 1 opt-in real Accessibility smoke skipped. All four failures returned "UI text target is not uniquely bound to the request observation" before the tests reached their intended helper outcomes:
- test_non_frontmost_target_fails_closed
- test_missing_target_pid_fails_closed
- test_unicode_helper_rejects_unconfirmed_payload_length
- test_unicode_helper_cancellation_is_reported

**Root cause:** These four adapter tests supplied only legacy element/process fields and did not provide a request-owned Observation Registry binding. The adapter correctly rejected them before invoking the native helper. The production fail-closed check is intentional and was not weakened.

**Correction on main:** Updated only backend/tests/test_macos_computer_use_adapter.py. Test-fixture commit: `8ca261f56960c637c1667d5e4e0bc861cde2d870`. Documentation commits for this batch: `00a7ee7bdb22f4bb1f48c9222c063b060e9bff1a` (validation log), `72e4eb16b9151e6a9968e122b9e240074d854115` (changelog), `8990b12c50d88245981f78ee542c96c032d07901` (project context), and `716771344fbea119c23e5bb550c1667f72cfa6a8` (root project index). The four tests now inject trusted text-target metadata at the adapter-to-input boundary, while the existing test-class setup continues to isolate dispatch-time revalidation. This lets each test exercise its actual concern (frontmost rejection, missing helper PID confirmation, payload-length confirmation, and cancellation) without bypassing or modifying production checks. Separate registry and freshness tests continue to cover real request-owned binding and live revalidation.

**Acceptance / changed files:** backend/tests/test_macos_computer_use_adapter.py. No production source, API contract, action allowlist, approval flow, or execution gate changed.

**Local retest required from backend/:**
```bash
python -m unittest tests.test_macos_computer_use_adapter -v
python -m unittest tests.test_computer_use_observation_snapshot_registry tests.test_macos_accessibility_observer tests.test_macos_computer_use_adapter tests.test_computer_use_approval_store tests.test_computer_use_approval_api -v
python -m compileall agent api tests
git diff --check
```

**Status:** Source/test fixture correction committed; local retest is PENDING. The earlier four failures are not marked PASS. If focused tests pass, run the full Backend suite and the separately gated real macOS Debug TextEdit acceptance. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset and preserve local backend/data/.

---

## 2026-11-09 — Computer Use duplicate-launch suppression and focused text-target fallback (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Batch scope:** Backend launch proposal lifecycle and macOS Accessibility-to-Unicode `TYPE_TEXT` target identity. The batch does not enable Computer Use execution.

**Dependencies / contracts reviewed:** `ADR-073`, `ADR-075`, `backend/api/computer_use_approvals.py`, `ObservationSnapshotRegistry`, `MacOSAccessibilityObserver`, `MacOSComputerAdapter`, `PointerKeyboardBoundary`, `macos_unicode_input.swift`, and `docs/protocols/COMPUTER_USE_CHAT_INTEGRATION_CONTRACT.md`.

**Implementation commits on main:**
- `253fa5c495f37f970a023541b5be9b64716d31f2` — scoped path fallback in request-owned observation registry.
- `a3c02d65b0fe7faa056f53950bc1403fcb3ad3bd` — live observer revalidation for path-backed text targets.
- `b4f28981aa4098accf9c15a09153965f2c902708` — API admission permits path fallback only for TYPE_TEXT.
- `48b2fefbc273929736c0e2a6006091de347ea23a`, `e8e1ff4dd7f0a7a7d20dcd1f0b700781f2846931` — strict native text target contract and path validation.
- `f9c632e6163072591878bec3c3fc7c65233d6d2b` — trusted target metadata passed to macOS Unicode input.
- `a6d4836c66e0c5066a94749d95fd1007d819cec4`, `b08c25e258b43f3322559bc4638fb44b99de9cab` — Swift helper revalidates focused window/path/role/label; observer contract comment synchronized.
- `7c38539e0a2f69695b3f1da08d0fe0fd82cbc151`, `b39609c34341b78658bd8162f792b7ef15d34ef9` — atomic duplicate launch suppression in approval persistence and API.
- `bbb253703250337d2e9fb729b929465b9a882cba`, `71bf63e136b274604bc5e2bccda544a8bec05c28`, `58349860dfd5ba888113d56d7dc0ddb4b75c6c70`, `a54bf50beab8e51ee9ac74ebe3263c76b54cd335` — stricter fallback-path revalidation, expiry-aware duplicate suppression, robust adapter validation and bounded native AX traversal.
- `d9221eec3cdb447b235a5989d142b9c8126799b3` — keeps proposal-shape validation separate from the trusted locator metadata used at dispatch. Final store regression: `478fe37c27bf7944cabeabf74e249d9eeffd2c52`. Duplicate-launch API regression: `d0827a8201ec04fe1efabe8e17d6f3ee4ba1ee7c`. `b490524c613da173a598938c793419ff4629707e` hardens trusted role type validation; `d37c3918ff7e2573e921e06d6081e0dee837ec86` aligns native AX metadata normalization with the observer; `66d911197e07f43b520a1d18ccf4001daeb4101c` synchronizes the canonical UI observation-binding contract.
- Regression tests: `7a81a6601ee845ecd15c545e18b1ab5d65227596`, `09dc8b5463096a3feb75760e8c80f119be451c3d`, `3e7088fd41c23949a0893ad12c823820d459f374`, `8057e20dffd45064285643deed866951a6bf872d`, `52de04bd2075b9a92e8147f31f2fa14fb93ac432`, `34b530c6a725e508699487387d18dceab52531c3`, `212381ee4fc4e9a9842a4fa6eba87c082b931945`, `ab1f0f5a23c34fda644908de5841e6d9d50df7c3`.

**Changed source/test files:** `backend/agent/computer_use/observation_snapshot_registry.py`, `macos_accessibility_observer.py`, `input.py`, `macos_adapter.py`, `macos_unicode_input.swift`, `backend/agent/computer_use/approval_store.py`, `backend/api/computer_use_approvals.py`, and focused registry/observer/adapter/approval API/store tests. Protocol, UI observation-binding contract, ADR, Desktop acceptance, context, changelog and validation documentation were synchronized.

**Acceptance:** A request may persist at most one active/completed launch proposal. A TYPE_TEXT target without AXIdentifier is accepted only if its exact request-owned observation path identifies one focused/editable supported text control; the Backend and native helper revalidate the same process instance, window, path, role and label before input. CLICK remains stable-AXIdentifier-only. Approval remains per action.

**Local validation commands (run from `backend/`):**
```bash
python -m unittest tests.test_computer_use_observation_snapshot_registry tests.test_macos_accessibility_observer tests.test_macos_computer_use_adapter tests.test_computer_use_approval_store tests.test_computer_use_approval_api -v
python -m compileall agent api tests
git diff --check
```

**Evidence / status:** No local command was run in the GitHub editing environment. Local validation is **PENDING**; no PASS is claimed. After focused tests pass, run the full Backend suite and the real macOS Debug TextEdit acceptance from `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset until all ADR-073/ADR-075 acceptance criteria are complete.

---

## 2026-11-09 — Deterministic compound Chat continuation source revision

- Implementation source commits on main: 1c687b7a695688b4a4a93f2ee91a8e33844564b (direct launch-to-observation handoff), 9447d8d4bf4e5fe692bd68affc553482d8ed8dad (continuation prompt use), ce2a7533890de112c156382f286c144038fb1ad3, 0fb1cea64c83af058fd99bd2163a9ea351e6ea11, 37ab3c5897460702298a007e540bf0ff321b5f9f, f648777ac77c3beb0fff82add5cf3cadefd7831e and 9d9b389bf96414ce16fe8322df353f827d5112d2 (Backend-aligned app mapping, Persian normalization, truthful status messaging and launch-only session closure).
- Flutter regression test commits: e61141e0786a052291f9d27813b9f45cd314c577 and 68a66683059556ceb3268e50bbf8d9c8808abc18.
- Implementation source tip at this revision: 9d9b389bf96414ce16fe8322df353f827d5112d2. Documentation updates are recorded in the immediately preceding validation entry.
- No local Dart formatter, Flutter test, analyzer, diff-check or macOS runtime command was executable from the GitHub-only editing environment. Validation remains PENDING; no PASS is claimed.

---
## 2026-11-09 — Deterministic compound Chat continuation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Batch scope:** Desktop Chat continuation lifecycle for supported compound launch_application → observe_ui_text → independently approved interaction requests.

**Dependencies / contracts reviewed:**
- docs/protocols/COMPUTER_USE_CHAT_INTEGRATION_CONTRACT.md
- Backend proposal_matches_observation_intent and requested_compound_interaction_application
- Existing authenticated proposal API, request identity, ActionProtocol, immutable approval digest and one-Action-at-a-time execution fence.

**Changed files:**
- desktop/lib/main.dart
- desktop/lib/services/native_inference_service.dart
- desktop/test/native_inference_service_test.dart
- docs/protocols/COMPUTER_USE_CHAT_INTEGRATION_CONTRACT.md
- docs/history/CHANGELOG.md
- MYAGENT_PROJECT_CONTEXT_UPDATED.md

**Acceptance:**
- A supported compound request must not ask the model to repeat the launch Action after launch reaches a durable terminal result.
- A launch-only request must close after its single launch result; unsupported observation targets or proposal failures must close fail-closed without replay.
- The next observation must be a separate request-bound proposal and require independent user approval.
- Observation evidence must remain request-owned and untrusted; subsequent mutation must use exact observed bindings and existing Backend validation.
- Unknown/unverified mutations must never be replayed; the execution gate must remain default-off.

**Local validation required from desktop/:**
```sh
dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart
flutter test
flutter analyze
git diff --check
```

**Platform acceptance:** After automated tests pass, run the source Debug app with flutter run -d macos and repeat the harmless TextEdit flow. Confirm launch creates one observation proposal (not another launch proposal), approve observation separately, and verify the subsequent type_text proposal is bound to the observed focused editable element. Do not enable MYAGENT_COMPUTER_USE_EXECUTION_ENABLED for this acceptance unless all existing ADR-073/ADR-075 gates have separately passed.

**Validation result:** Not run in this environment. No formatter/test/analyzer/macOS PASS is claimed. Source commits are recorded in Git history; local validation remains pending.

---
## 2026-11-09 — Local Chat canonical Computer Use prompt contract (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source commits on main: 42901f65a2c58258b8c4dfc5ee8952c36f6a039f (canonical prompt contract), 3b2f2c5f31482ba406723b656d9ab112eea45e49 (Desktop integration), 27e8aaf5ce349c3e2806fc54bde1fbcafd5d3646 (initial Flutter regression test), 3476ef741d09b52ba6e3508a5cea4a2e2a379289 (complete click schema), 0b84ce6e2b3f8adc3fd74124f8261228530b3623 (click schema regression assertion).
- Changed files: desktop/lib/services/native_inference_service.dart, desktop/lib/main.dart, desktop/test/native_inference_service_test.dart.
- Prompt now enumerates canonical Backend-supported actions; specifies launch_application with application: TextEdit, observe_ui_text with trusted application_id, and exact observation-bound fields for type_text / click. It explicitly forbids open_application and other aliases.
- Regression test added for canonical vocabulary, parameter schema hints, and alias rejection.
- No Backend validator, ActionProtocol, approval lifecycle, adapter, TCC permission or execution-gate changes. MYAGENT_COMPUTER_USE_EXECUTION_ENABLED remains unset.
- Validation commands to run locally from desktop/:
  ```sh
  dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
  flutter test test/native_inference_service_test.dart
  flutter test
  flutter analyze
  ```
- No formatter, test, analyzer, compile or macOS runtime validation was run in the GitHub editing environment. Do not mark PASS until local output is provided. Preserve all local backend/data/ runtime artifacts and keep the execution gate unset.

---

## 2026-11-09 — Computer Use execution-status projection correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Developer-reported checkout before this correction: `a12f0bfc0c243566d4f3486c12d41ce39f1a797e`.
- Developer-reported focused command from `backend/`: `python -m unittest tests.test_computer_use_approval_execution_claim tests.test_computer_use_payload_import_action_integration -v` — **9 tests passed**.
- Developer-reported full Backend discovery: **2,548 tests, 1 error, 11 skipped**. The error was `test_execution_result_data_is_persisted_and_bound_to_execution`, whose assertions expected `execution_id` in the public projection, contrary to the established `get()` contract and `test_approved_proposal_can_be_claimed_only_once`.
- Developer-reported `python -m compileall agent api tests` completed successfully and `git diff --check` produced no errors.
- Corrected the contract without exposing claim identity in all proposal reads: added a narrow `get_execution_status()` projection, routed the authenticated execution-status endpoint through it, and changed regression coverage to assert that generic `get()` / `finish_execution()` omit `execution_id` while the dedicated status projection exposes it. Added API-level regression coverage.
- Source commits on `main`: `9240de7f48aa14bf8a530aceddf8532d9db9ca35`, `defd4fa9064a40467c7e9320f568dd74e996ca77`, `4389e54c70279e131bd4b0289a9f3439e3c2e8dd`, `5b7cc9caa938024ec67a4e1dc4ac547199635c3b`. Current source tip: `5b7cc9caa938024ec67a4e1dc4ac547199635c3b`.
- Local revalidation of the corrected source is pending. The above developer-reported test evidence applies only to the pre-correction checkout; no PASS is claimed for the current tip.
- Scope: approval-store execution-status projection, API status read path and focused tests. Execution admission, Action dispatch and security gates are unchanged. Preserve all local `backend/data/` artifacts; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---
## 2026-11-09 — Computer Use execution admission fixture correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Developer-reported Backend focused run: 145 tests, 5 failures in `test_computer_use_execution_use_case`. All five returned `CONFLICT` before claim because execution fixtures used Request status `created` (2 cases) or `running` (the shared RequestStateManager fixture), while the production admission contract intentionally accepts only `awaiting_computer_use`.
- Developer-reported `python -m compileall agent api tests` completed successfully.
- Developer-reported Flutter `flutter test test/native_inference_service_test.dart`: 39 tests passed. `flutter analyze` reported 17 info-level lints and no errors; these are not test failures.
- Corrected only `backend/tests/test_computer_use_execution_use_case.py` so direct Request fixtures and the shared manager reach `awaiting_computer_use` before attempting an Action claim. Production admission checks were not weakened.
- Source correction commit: `ddd41dc40a6cc743fdf2d9841e238d7a50633aef`. Local Backend re-run, full suite and diff-check are pending. Developer did not provide the tested checkout SHA; do not attribute the reported output to an inferred SHA.
- Scope: execution lifecycle test fixtures only. Runtime behavior, ActionExecutor, approvals, execution gate and TCC code unchanged. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.
## 2026-11-09 — ADR-075 Chat multi-step integration correction (SOURCE COMMITTED; VALIDATION PENDING)

- Source/test tip SHA: `fa36f0aa79fa5f42394b2f9777741a64001948cb` on `main`. No local checkout of the developer workspace was available in this execution environment; no tests, compileall, Dart formatter, Flutter analyzer, diff-check or macOS runtime tests were executed. **No PASS is claimed.**
- GitHub Actions observation for documentation HEAD `0a3b50715dfa0243d87e356fb4a832a48e6a5f98`: Backend CI run `42590719277` concluded `failure`; the job exposed no steps and its log artifact was unavailable (404). A rerun also failed with no recorded steps. Desktop CI run `42590719305` was cancelled before steps; its rerun was also cancelled before steps. Therefore neither workflow produced test output; root cause is not established and no CI pass/fail conclusion about source correctness can be drawn.
- Final documentation HEAD `83f60a25e10fd17586144db70177b9cc4140f6b0` also triggered Backend CI run `42590940311` (`failure`, no recorded steps) and Desktop CI run `42590940263` (`cancelled`, no recorded steps). Neither run produced test output.
- Changed implementation files: `backend/agent/core/request_state.py`, `backend/api/native_inference.py`, `backend/agent/computer_use/execution_use_case.py`, `backend/core/agent_container.py`, `backend/api/computer_use_approvals.py`, `backend/agent/computer_use/approval_store.py`, `desktop/lib/main.dart`, `desktop/lib/services/native_inference_service.dart`.
- Backend regression coverage added/updated:
  - `tests.test_request_state_persistence`
  - `tests.test_native_inference_api`
  - `tests.test_computer_use_approval_api`
  - `tests.test_computer_use_approval_store`
  - `tests.test_computer_use_execution_use_case`
  - `tests.test_agent_container_computer_use_composition`
- Run from `backend/`:
  ```bash
  python -m unittest tests.test_request_state_persistence tests.test_native_inference_api tests.test_computer_use_approval_api tests.test_computer_use_approval_store tests.test_computer_use_execution_use_case tests.test_agent_container_computer_use_composition -v
  python -m compileall agent api tests
  git diff --check
  ```
- Desktop regression coverage added/updated in `test/native_inference_service_test.dart`. Run from `desktop/`:
  ```bash
  dart format lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
  flutter test test/native_inference_service_test.dart
  flutter analyze
  ```
- After focused validation, run the full Backend and Flutter suites. Then validate a packaged, consistently signed MyAgent build with Accessibility and Automation consent and exercise the TextEdit scenario: launch → observe → independently approve type → fresh observe/read-back. Record exact HEAD, terminal output and responsible TCC process. Do not enable the execution gate before this acceptance passes.
- Preserve all developer-local `backend/data/` runtime files and unrelated Desktop permission/TCC changes. `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset.

---

## 2026-11-08 — Chat intent / observation binding correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Root cause found in the Chat integration: the model prompt previously instructed `type_text` with only `target_application` and `text`, while Backend admission requires a request-owned fresh UI observation binding (`observation_ref`, app/window/element identity and process identity). Such proposals were correctly denied as `ui_observation_binding_missing_expired_or_ambiguous`.
- The prompt now requires launch-first sequencing for compound launch-and-interact requests and forbids fabricated UI binding data. Backend intent binding now recognizes explicit Persian/English compound launch requests and permits `observe_ui_text` as a read-only prerequisite only for an explicitly named app in a supported direct/compound interaction request; the existing bundle allowlist and rejection of model-selected window IDs remain.
- Flutter now preserves Backend `reason` / `message` in proposal rejection errors instead of showing only the generic status. Regression tests were added for compound intent, observation prerequisite binding and surfaced denial reason.
- This is a targeted integration correction, not a rewrite of ADR-075 batches. It does not implement the complete Chat multi-step feedback loop, prove live macOS behavior, or enable OS execution. `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset. Local focused tests, Flutter tests, formatting, analyzer and macOS E2E validation are pending; no PASS is claimed.

## 2026-11-08 — MyAgent Debug TCC identity and in-app Accessibility request (VALIDATION NOT RUN)

- Changed the macOS app Bundle ID from `com.example.desktop` to `dev.miladshz.myagent`; aligned all RunnerTests bundle identifiers.
- Made the Runner signing identity configurable through `MYAGENT_MACOS_SIGNING_IDENTITY`; default remains ad-hoc (`-`) to support local Debug without Developer ID. Ad-hoc designated requirements can remain CDHash-specific, so this does not guarantee TCC continuity across rebuilt binaries. A persistent local code-signing identity must be installed and selected separately for stronger continuity.
- Added native Flutter bridge methods for Accessibility status and an explicit user-triggered `AXIsProcessTrustedWithOptions` prompt. Added a Settings screen to request access and refresh status. macOS retains final consent authority.
- Reviewed existing entitlements: App Sandbox remains enabled; Debug/Profile retain JIT, user-selected file read/write, network client/server and Apple Events; Release retains its existing smaller set. No broad filesystem, Screen Recording, or Accessibility entitlement was added. Accessibility authorization is TCC consent, not a code-signing entitlement.
- Added Flutter regression tests for bundle/signing manifest and the native permission service. Tests/analyzer/format/macOS build and live TCC behavior have **not** been run in this environment.
- Next local gate: run focused Flutter tests, `dart format`, `flutter analyze`, then launch `flutter run -d macos`, open Settings → Computer Use Permissions, explicitly request access, complete the macOS system prompt and refresh. Verify which process macOS attributes; the source Backend is external in Debug and may require separate TCC attribution.
- No Backend Action dispatch, approval, policy or execution-gate change. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; `RUN_PROCESS` / `CLOSE_APPLICATION` remain disabled and `READ_SCREEN` retired.

---

## 2026-11-07 — ADR-075 Batch 2F local validation PASS (DEVELOPER-REPORTED)

- Exact local checkout and reported `git rev-parse HEAD`: `ec9c3c7e106c7cdeb6e1f3d3f87aedd0a3c874fa` on `main`.
- Focused command covering the local application adapter, capability registry/contracts, evidence contract and AgentContainer composition: **49 tests in 0.004s — OK**.
- `python -m compileall agent api tests`: completed successfully.
- `git diff --check`: completed with no reported errors/output.
- Full Backend discovery: **2,510 tests in 12.868s — OK (skipped=11)**.
- The developer supplied the terminal output in conversation; these commands were not independently executed in this environment. **Status: LOCAL VALIDATION PASS (DEVELOPER-REPORTED)**.
- This validates the generic Backend facade and fake-bridge contract only. No concrete app-specific bridge, IPC transport, live application API or macOS/TCC acceptance was implemented or exercised. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset, `RUN_PROCESS` / `CLOSE_APPLICATION` denied, `READ_SCREEN` retired, and preserve all local `backend/data/` artifacts.

---

- Branch: `main`. Adapter, fake-bridge tests, AgentContainer registration, package exports and protocol are committed. Exact source commits are recorded in `MYAGENT_PROJECT_CONTEXT_UPDATED.md`.
- Not run in this environment: focused unittest suite, `python -m compileall agent api tests`, `git diff --check` and full Backend discovery. GitHub Actions is not treated as local validation evidence.
- Required commands from `backend/`:
  ```bash
  python -m unittest tests.test_computer_use_local_application_integration_adapter tests.test_computer_use_capability_registry tests.test_computer_use_capability_contracts tests.test_computer_use_evidence_contract tests.test_agent_container_computer_use_composition -v
  python -m compileall agent api tests
  git diff --check
  python -m unittest discover -s tests -v
  ```
- Record exact `git rev-parse HEAD`, command output, test counts, skipped tests and duration after local execution. **Status: SOURCE IMPLEMENTED / LOCAL VALIDATION PENDING; not PASS.**
- No concrete app-specific bridge, local IPC transport, live app API or macOS/TCC acceptance was implemented or exercised. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset, `RUN_PROCESS` / `CLOSE_APPLICATION` denied, `READ_SCREEN` retired, and preserve all local `backend/data/` artifacts.

---

## 2026-11-07 — ADR-075 Batch 2E local validation PASS (DEVELOPER-REPORTED)

- Exact local checkout: `c5cf202b2c97a965e40fe30daf38290c5ea9a2cb`.
- Focused command covering IDE adapter, capability registry/contracts, evidence contract and AgentContainer composition: **50 tests, OK**. Full Backend discovery: **2,500 tests, OK (11 skipped)**. `python -m compileall agent api tests` completed successfully; `git diff --check` was clean.
- Evidence was supplied by the developer; commands were not independently executed in this environment. No vendor IDE bridge or live IDE acceptance is implied.

---

### Batch 2E source hardening record

- Source follow-up commits: `235c6c2c1411cea5d72184fc75c9ae82d91df7bf` (bind evidence to discovered bridge identity), `d9d276eba3deadc00e86e149c9445c9ab1543144` (validate injected bridge methods), and `7b52342363a213829ef39b6fd83e62df9806731d` (malformed schema regression tests).
- These are source/test changes only. No local execution is evidenced; all Batch 2E test/compile/diff/full-suite checks remain **PENDING**.

---

## 2026-11-07 — ADR-075 Batch 2E validation (LOCAL VALIDATION PASS, DEVELOPER-REPORTED)

- Branch: `main`. Implementation and documentation commits are recorded in Git history; current source includes `IDEIntegrationAdapter`, generic Bridge schema-v1 validation, trusted composition registration, fake-bridge tests and the protocol/ADR updates.
- Developer-reported local evidence at exact checkout `c5cf202b2c97a965e40fe30daf38290c5ea9a2cb`: focused suite **50 tests, OK**; full Backend discovery **2,500 tests, OK (11 skipped)**; `python -m compileall agent api tests` completed successfully and `git diff --check` was clean. These commands were not independently executed in this environment.
- Recorded local commands from `backend/`:
  ```bash
  python -m unittest tests.test_computer_use_ide_integration_adapter tests.test_computer_use_capability_registry tests.test_computer_use_capability_contracts tests.test_computer_use_evidence_contract tests.test_agent_container_computer_use_composition -v
  python -m compileall agent api tests
  git diff --check
  python -m unittest discover -s tests -v
  ```
- Record exact `git rev-parse HEAD`, command output, test counts, skipped tests and duration after local execution. **Status: LOCAL VALIDATION PASS (DEVELOPER-REPORTED).**
- No vendor IDE extension or real IDE Bridge transport was installed or exercised. No live IDE/TCC or ADR-073 E2E acceptance is claimed. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset, `RUN_PROCESS` denied, and preserve all local `backend/data/` artifacts.

---

## 2026-11-05 — ADR-075 Batch 2D full-suite regression follow-up (SOURCE CORRECTED; REVALIDATION PENDING)

- Developer-reported checkout: `a3124433e967b732edcc36e3126260c7d70e437d`. Focused Batch 2D suite: **70 tests, OK**; `python -m compileall agent api tests` completed; `git diff --check` reported no issues.
- Developer-reported full Backend discovery: **2,487 tests, FAILED** with 8 failures, 3 errors and 11 skipped. Reported symptoms included ProcessAction E2E results missing `return_code`/`cancelled`, process cancellation/failure contracts, simulated `KeyboardInterrupt` not being raised, and revised-execution/replan tests ending blocked or lacking a durable PAUSED checkpoint.
- Source inspection identified a concrete compatibility regression: ProcessAction passed the new `capture_terminal_evidence=True` keyword to `ProcessManager.run()`; existing subclasses overriding the established four-positional-argument method rejected the keyword before their implementation ran. This explains the ProcessAction E2E and crash-injection symptoms and can cascade into replan/checkpoint assertions; it does not yet prove every reported failure has the same root cause.
- Corrected on `main`: `ProcessManager.run_with_terminal_evidence()` scopes explicit capture through a ContextVar and delegates using the original four-argument `run()` contract. ProcessAction uses this trusted wrapper; base ProcessManager consumes the scoped opt-in. Added a legacy-signature override regression. This does not add process-control or Computer Use RUN_PROCESS permission.
- Correction commits: `27e145fa1c2996dae85169df043d4fdcfc911619`, `b88edeb7b5eb45d2b01a8b70d1d24fcb954ccdea`, `94ec4d9c22081392c86cdcf5897f8a642042b252`.
- **Revalidation required on the resulting main HEAD:** rerun focused Batch 2D suites, compileall, diff-check, then full Backend discovery. No PASS is claimed for the correction or full suite. If any replan/checkpoint failures remain after the signature fix, diagnose them independently.
- Preserve all `backend/data/` artifacts. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and `RUN_PROCESS` denied.

---

## 2026-11-05 — ADR-075 Batch 2D Process / Terminal Evidence Adapter (LOCAL VALIDATION PENDING)

- Source implementation committed directly to `main`; local validation has not yet been supplied.
- Source commits: `37dedd3a539ddde3b8738d43ddb64c125c83ee28` (adapter/composition), `375eccf8faaf11389ce8963a75c0a4be5e0bfda2` (ProcessAction-only capture opt-in), and `36d7e10a299601862a10d46f2d29542ab9456856` (physical TTL purge integration). Latest implementation HEAD: `36d7e10a299601862a10d46f2d29542ab9456856`.
- Added request-scoped active-process metadata snapshots and short-lived bounded terminal-result excerpts, explicitly opted in only by the existing allowlisted ProcessAction; added the READ_ONLY ProcessEvidenceAdapter and exact AgentContainer registration.
- Focused command from `backend/`:
  `python -m unittest tests.test_computer_use_process_evidence_adapter tests.test_process_manager tests.test_process_action tests.test_process_integration tests.test_terminal_process_boundary tests.test_computer_use_capability_registry tests.test_computer_use_capability_contracts tests.test_computer_use_evidence_contract tests.test_agent_container_computer_use_composition -v`
- Additional commands:
  `python -m compileall agent api tests`
  `git diff --check`
  `python -m unittest discover -s tests -v`
- **STATUS: SOURCE IMPLEMENTED / LOCAL REVALIDATION PENDING.** No test PASS is claimed. Record exact checkout SHA and terminal output after developer execution.
- RUN_PROCESS remains denied by the effective Computer Use policy; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve local `backend/data/` artifacts.

---

## 2026-11-05 — ADR-075 Batch 2C workspace evidence adapter local Backend validation PASS (DEVELOPER-REPORTED)

- Exact local checkout reported by developer: `9ac5afae35b9c414b6ac35128b242af329f3dbde` (after fast-forward pull from `origin/main`).
- Focused command from `backend/`: `python -m unittest tests.test_computer_use_workspace_evidence_adapter tests.test_computer_use_capability_registry tests.test_computer_use_capability_contracts tests.test_computer_use_evidence_contract tests.test_agent_container_computer_use_composition -v` — **48 tests, OK, 0 failures/errors** (0.020s).
- Full Backend discovery: `python -m unittest discover -s tests -v` — **2,476 tests, OK, 11 skipped, 0 failures/errors** (13.588s).
- `python -m compileall agent api tests` completed successfully; `git diff --check` completed without reported errors.
- Evidence provenance: exact terminal output and `git rev-parse HEAD` were supplied by the developer in this conversation. Commands were not independently re-executed by the assistant. PASS applies to local Backend focused/full regression, compileall and diff validation at the reported checkout.
- Batch 2C's bounded read-only workspace evidence adapter, root `.myagent` metadata exclusion, exact AgentContainer registration, request-owned evidence and existing registry lifecycle are covered by the focused run. This does not establish live macOS/TCC or ADR-073 end-to-end acceptance, nor does it close ADR-075 overall.
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve all local `backend/data/` artifacts.

---

## 2026-11-05 — ADR-075 Batch 2C reserved workspace metadata listing correction (LOCAL REVALIDATION PENDING)

- Developer-reported focused run against `f720b7aae62f00b46c777e68546d9553160f77fd`: **48 tests, 1 failure**. The only failure was `test_lists_one_level_as_bounded_json_evidence`; the root listing included the Agent-owned `.myagent` metadata directory in addition to user workspace entries.
- Corrected `WorkspaceEvidenceAdapter.list_directory` on `main` to omit the reserved root-level `.myagent` entry. Added an explicit assertion that this metadata directory is not exposed in evidence.
- Correction commits: `cea1caa22d38db9b81f95841cf5c9eec3860074d` (adapter), `971da9018ee53afe9b905e2fb2a7cbad25f900f2` (regression test).
- The developer has not rerun tests against the corrected HEAD. No PASS is claimed; compileall, diff-check and full Backend discovery remain pending.
- Preserve all `backend/data/` artifacts and keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---

## 2026-11-05 — ADR-075 Batch 2C macOS workspace-root alias correction (LOCAL REVALIDATION PENDING)

- Developer-reported focused run from `backend/`: **47 tests, 4 errors** (43 passed, 4 errors, 0 failures). All four errors shared one root cause: the adapter rejected the trusted macOS `/var` ancestor alias (resolved by macOS to `/private/var`) while validating the WorkspaceManager-provided temporary workspace root. The failure occurred before file/listing behavior was exercised.
- Corrected `WorkspaceEvidenceAdapter` on `main`: canonicalize trusted ancestor aliases, reject a symlink at the workspace root itself, then pin the canonical path component-by-component with `O_NOFOLLOW`. Added a regression asserting that a workspace root which is itself a symlink is rejected.
- Source commits: `0614aa2dac7886e115e9f6b22022718a42c59779` (adapter correction), `1df0075791229a411b9b77b34b6f7c5ac9f57ebe` (root-symlink regression).
- The developer has not yet rerun the focused suite against the corrected `main` HEAD. Compileall, diff-check and full Backend discovery also remain pending. **No PASS is claimed.**
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; preserve all `backend/data/` artifacts.

---


## 2026-11-05 — ADR-075 Batch 2B local Backend validation PASS (DEVELOPER-REPORTED)

- Validated checkout: `62a0473a11f8a6d6d9fa663a87bb207afcc0d639` (developer supplied `git rev-parse HEAD`; exact match to the Batch 2B implementation commit).
- Developer-reported focused command from `backend/`: `python -m unittest tests.test_computer_use_capability_registry tests.test_computer_use_capability_contracts tests.test_computer_use_evidence_contract tests.test_macos_computer_use_adapter tests.test_agent_container_computer_use_composition -v` — **83 tests, OK, 0 failures/errors** (0.009s).
- Developer-reported `python -m compileall agent api tests`: completed successfully; `git diff --check`: completed without output/errors.
- Developer-reported full Backend discovery: `python -m unittest discover -s tests -v` — **2,464 tests, OK, 11 skipped, 0 failures/errors** (13.049s).
- Evidence provenance: terminal output and checkout SHA were supplied by the developer in this conversation; commands were not independently re-executed in this documentation update. PASS applies to local Backend regression/compile/diff validation only.
- Working-tree status showed modified and untracked runtime artifacts exclusively under `backend/data/` (projects, requests, conversations, providers and computer-use approvals). These were intentionally preserved and not staged or modified.
- `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` was reported as `unset`. Live macOS/TCC acceptance, packaged-app identity and ADR-073 end-to-end acceptance remain pending; ADR-075 and Batch 2B are not thereby fully closed. Keep all execution gates disabled.

---

## 2026-11-05 — ADR-075 Batch 2B trusted capability registration and evidence integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Source adds TrustedCapabilityRegistry for exact Backend-registered adapter object identity and immutable capability declarations; exact operation/target resolution; read-only evidence admission; bounded request-owned byte storage; SHA-256 computation and read-time verification; TTL expiry and request cleanup.
- The trusted macOS Accessibility adapter declares one read-only observation capability and attaches an EvidenceEnvelope to successful observations. Existing ObservationSnapshotRegistry remains separate.
- Added focused positive/negative tests for registration, duplicate declarations, Provider-like spoofing, read-only enforcement, digest identity, request isolation, expiry and cleanup.
- Required developer-local validation from backend/: focused registry/capability/evidence/macOS adapter/AgentContainer suites; python -m compileall agent api tests; git diff --check; then python -m unittest discover -s tests -v.
- NOT RUN BY THIS IMPLEMENTATION SESSION. No test count, compile PASS, diff-check PASS, live macOS/TCC acceptance or ADR-073 acceptance is claimed. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset and preserve local backend/data/ artifacts.

---

## 2026-11-05 — ADR-075 Batch 2A full Backend regression validation PASS (DEVELOPER-REPORTED)

- Developer-reported local full Backend discovery from `backend/`: `python -m unittest discover -s tests -v` completed with **2,457 tests, OK, 11 skipped, 0 failures/errors** in 14.933s.
- This full-suite result follows the previously reported Batch 2A focused validation (**126/126 OK**), `python -m compileall agent api tests` success and clean `git diff --check`; the later CLICK fixture correction was also locally validated by the developer (**59/59 focused macOS adapter/verification/input tests OK**). The full suite confirms the two previously failing CLICK fixture tests no longer fail in discovery.
- Acceptance review against current implementation/tests: PRESS_KEY binds one explicit allowlisted key and exact target from the latest User turn; shortcut/multi-target/ambiguous requests fail closed. Return/Enter/Delete/Backspace are denied before approval persistence with `press_key_requires_separate_confirmation`; ordinary accepted keys still use existing per-action approval. IMPORT_PAYLOAD binds explicit import intent, request-owned payload bytes, AGENT_TO_COMPUTER direction, exact destination/MIME/SHA-256 and trusted envelope source through the existing approval digest and transfer recheck. The target application's successful import remains unverified.
- Evidence provenance: terminal summary supplied by the developer in this conversation. The output did not include `git rev-parse HEAD`, so no exact local source SHA is asserted here. The 11 skipped tests are retained as skipped; their reasons were not included in the supplied summary.
- **Batch 2A: IMPLEMENTATION + LOCAL REGRESSION VALIDATION COMPLETE (DEVELOPER-REPORTED).** This does not close ADR-075 overall, does not establish real macOS/TCC or ADR-073 E2E acceptance, and does not verify an IMPORT_PAYLOAD postcondition. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and all Computer Use execution gates disabled; preserve local `backend/data/` artifacts.

---

## 2026-11-05 — ADR-075 macOS CLICK fixture follow-up validation PASS (DEVELOPER-REPORTED)

- Developer pulled `main` at `27d638557610e0d7135a574230970e94f933928d`.
- Both previously failing tests passed independently:
  - `test_pointer_action_reports_helper_completion_not_visual_verification`: **1/1 PASS**.
  - `test_click_uses_osascript_without_shell`: **1/1 PASS**.
- Developer then ran the focused macOS adapter/verification/input suites: **59 tests, OK**, 0 failures/errors (0.023s).
- This confirms the corrected test fixtures exercise the intended helper-completion and non-shell osascript paths with the required approved observation binding. It does not establish full Backend regression status or real UI action outcome verification.
- Full Backend discovery has not yet been rerun against this source tip. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and all Computer Use execution gates disabled; preserve local `backend/data/` artifacts.

---

## 2026-11-05 — ADR-075 macOS pointer regression fixture alignment (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Developer-reported full Backend discovery at source tip `44616cc6bdfa7a0c149081ce2bf585b1d95d8015`: **2,457 tests, 2 failures, 11 skipped**. Both failures were independently reproduced:
  - `test_pointer_action_reports_helper_completion_not_visual_verification`
  - `test_click_uses_osascript_without_shell`
- Source review of `macos_adapter.py` confirmed both tests used pre-Batch-1C CLICK fixtures. CLICK now fails closed before dispatch unless it carries an approved observation binding (observation reference, application/window/element identity and process identity) and dispatch-time observation revalidation succeeds. The fixtures omitted this binding; the first also lacked the managed request/process context. The tests therefore failed at the intended target-revalidation boundary, before reaching their asserted helper/osascript behavior.
- Updated only the two test fixtures to provide representative approved-binding metadata, a request identity, and a mocked successful freshness check. The tests continue to assert helper completion is not visual verification and that osascript is invoked without a shell. No production code, action policy, approval boundary or execution gate was weakened.
- Test commits: `6b422f37a842a865a9d7e570078b702e2e718e9b` and `55c2ed2ba46518426a0183eba7a3adbf29bb5a94`.
- **LOCAL REVALIDATION PENDING.** Rerun both tests independently, then the focused macOS adapter/verification/input suites and full Backend discovery. Do not mark the two failures resolved until developer-local output confirms the updated fixtures pass. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve local `backend/data/` artifacts.

---

## 2026-11-05 — ADR-075 Batch 2A PRESS_KEY ambiguous-target follow-up (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Developer-reported focused run at `eff62aa934ba66c40aed27ce407cc1f2dcf1a0c1`: **126 tests, 1 failure, 0 errors**. The only failure was `test_press_key_rejects_shortcuts_ambiguous_and_non_key_intent`: `press Tab in TextEdit and Calculator` was parsed as key `tab` with synthetic target `textedit and calculator`, instead of being rejected as ambiguous.
- The other 125 focused tests passed. The two `PermissionError: temporarily locked` traces in cleanup tests were expected mocked failure paths; those tests completed `ok`.
- Follow-up source change rejects PRESS_KEY target phrases containing English/Persian conjunctions (`and`, `or`, `و`), ampersands, commas and list separators before application normalization. Added regressions for English conjunction, disjunction, comma-separated and Persian multi-target prompts. Updated the action-intent contract.
- Follow-up commits: `1560e1c2069674275f4b41e774692958ccd0f3a0` (resolver), `318313dc75c15a8a4cb4c58c1acfa8c73124de04` (regressions), `fbe57f3c2a1d21e46a63b7bc21eccaf363a21dc6` (contract), `e4fa915eda37232741b966a9e8e6f9093f803e0d` (regex escaping correction after source review).
- **LOCAL REVALIDATION PENDING.** No PASS is claimed for the follow-up. Rerun the full focused Batch 2A command, compileall and diff-check; only then proceed to full Backend discovery. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---

## 2026-11-05 — ADR-075 Batch 2A (SOURCE IMPLEMENTED; LOCAL VALIDATION NOT RUN)

- Source changes: PRESS_KEY latest-User-turn binding; IMPORT_PAYLOAD request-owned envelope/bytes, direction, MIME, digest, source and target binding; source identity recheck at trusted macOS transfer boundary.
- Focused test coverage added/updated in test_computer_use_application_intent.py, test_computer_use_approval_api.py, test_computer_use_payload_import_action_integration.py and test_macos_payload_transfer.py.
- Required local commands from backend/:
  - python -m unittest tests.test_computer_use_application_intent tests.test_computer_use_approval_api tests.test_computer_use_payload_import_action_integration tests.test_macos_payload_transfer tests.test_macos_computer_use_adapter -v
  - python -m compileall agent api tests
  - git diff --check
  - Then: python -m unittest discover -s tests -v
- **NOT RUN BY IMPLEMENTATION SESSION.** No test count, compile PASS or diff-check PASS is claimed. Await developer-provided command output and exit codes before closing Batch 2A.
- No live macOS action or execution-gate change. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset.

---

## 2026-11-05 — ADR-075 Batch 1C CLOSED: focused validation and live TextEdit Accessibility smoke PASS (DEVELOPER-REPORTED)

- Scope accepted: request-scoped UI observation/target binding, canonical approval-digest binding, and dispatch-time freshness checks for `CLICK` / `TYPE_TEXT`. Implementation commits: `3491d0891b14d804872925bf84324c85481f7f7e` (macOS adapter validation ordering and fail-closed receipt error) and `33b8296117963e3bd259ff74a9758919830523b4` (canonical bounded TYPE_TEXT test fixture).
- Focused Backend validation from the developer's macOS checkout, working directory `backend/`: six focused unittest modules ran **150 tests, OK, 0 failures/errors, 1 opt-in real Accessibility smoke skipped**. The skipped smoke was subsequently run separately as recorded below.
- Reported successful commands: `python -m compileall agent api tests`; scoped and working-tree `git diff --check`; and `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`.
- Live read-only Accessibility smoke command: `MYAGENT_REAL_ACCESSIBILITY_OBSERVATION=1 python -m unittest tests.test_macos_accessibility_observer -v` — **14 tests ran, OK, 0 failures/errors (2.084s)**. This included `MacOSAccessibilityRealSmokeTests.test_textedit_accessibility_observation_returns_text_only_metadata`; TextEdit returned at least one text element and no image/screenshot payload.
- Evidence provenance: developer-provided terminal output in this conversation. These local commands were not re-executed by the documentation update. The smoke establishes live TextEdit Accessibility observation only; it did not dispatch click/type or any other UI action.
- Acceptance boundary: Batch 1C's bounded source, regression and live-observation criteria are complete. The residual Accessibility-to-OS-input TOCTOU interval and unverified TYPE_TEXT postcondition remain documented limitations, not claims of verified action outcome. Packaged-app TCC identity and ADR-073 end-to-end acceptance remain open. ADR-075 overall remains `PARTIAL / IN PROGRESS`.
- All Computer Use execution gates remain disabled. Preserve all local `backend/data/` artifacts; none were staged, reset or deleted.

---

## 2026-11-05 — ADR-075 Batch 1C initial regression validation (HISTORICAL; REAL MACOS SMOKE WAS SKIPPED IN THIS RUN)

- Implementation commit: `3491d0891b14d804872925bf84324c85481f7f7e`; focused test-fixture commit: `33b8296117963e3bd259ff74a9758919830523b4`; validated checkout was fast-forwarded to `d5226ca7e62645b751888c0a2467d5a0f6005fdf` on `main`.
- From the developer's macOS checkout, working directory `backend/`, the six focused unittest modules ran **150 tests, OK, 0 failures/errors, 1 skipped**. The skipped test is the opt-in real macOS Accessibility smoke test (`MYAGENT_REAL_ACCESSIBILITY_OBSERVATION=1` was not enabled).
- `python -m compileall agent api tests` completed successfully.
- Both `git diff --check 3491d0891b14d804872925bf84324c85481f7f7e^..33b8296117963e3bd259ff74a9758919830523b4` and `git diff --check` completed without reported errors.
- `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` completed successfully.
- Focused Batch 1C Python regression, Python compilation, whitespace/diff checks and Swift type-check are therefore developer-reported PASS. The real macOS Accessibility/TCC smoke test, live UI action and ADR-073 end-to-end acceptance remain unverified/open. No OS action was run. All Computer Use execution gates remain disabled.
- Evidence provenance: developer-provided terminal output in the conversation dated 2026-11-05. The initial `git status` also showed modified and untracked local `backend/data/` artifacts; these were not staged, reset or deleted.

---

## 2026-11-05 — ADR-075 Batch 1C validation regression correction (DEVELOPER-REPORTED FOCUSED LOCAL VALIDATION PASS; REAL MACOS SMOKE OPEN)

- Implementation commit: `3491d0891b14d804872925bf84324c85481f7f7e`; focused test-fixture commit: `33b8296117963e3bd259ff74a9758919830523b4`, both on `main`.
- Corrected proposal validation order so missing/extra fields are rejected by the schema boundary before target-application value validation. Normalized malformed/empty Unicode-helper receipt errors to the same fail-closed target-and-payload-length confirmation failure. Removed obsolete `expected_pid` / `expected_process_instance_id` fields from the bounded TYPE_TEXT proposal fixture; the canonical Batch 1C binding already carries process identity.
- Developer-reported validation from the macOS checkout: six focused modules ran **150 tests, OK, 0 failures/errors, 1 opt-in real Accessibility smoke skipped**; `python -m compileall agent api tests`, both scoped and working-tree `git diff --check` commands, and `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` completed successfully. The real macOS Accessibility/TCC smoke remains open; no live OS action was run and all execution gates remain disabled.

---

## 2026-11-05 — ADR-075 Batch 1C UI Observation Binding and Dispatch-time Freshness (FOCUSED LOCAL VALIDATION PASS; REAL MACOS/TCC ACCEPTANCE OPEN)

- Source/test tip: `509b1b1dc26db9424f4cdc3502cd642823b3accd` (source) and `1f6c2813a875b15e45bcf41b613da3a3910ee0d6` (tests) on `main`. Changes include process-aware observation metadata; complete-snapshot and unique-AXIdentifier-only actionable identity; frozen `ObservationTargetBinding`; request/app/window/element/process-scoped registry resolution; CLICK/TYPE_TEXT proposal admission and canonical approval-digest binding; pre-ActionExecutor freshness callback; repeated macOS adapter live revalidation.
- CLICK uses the rounded integer center derived from observed bounds and rechecks the same center against live bounds. Its AppleScript verifies the approved PID before clicking. TYPE_TEXT verifies the approved PID, launch-time process-instance discriminator and exact focused AXIdentifier inside the Unicode helper before posting events. Freshness matching also requires the same AX role and label.
- Focused regressions added/updated in `tests.test_computer_use_observation_snapshot_registry`, `tests.test_computer_use_text_contract`, `tests.test_macos_accessibility_observer`, `tests.test_macos_computer_use_adapter`, `tests.test_computer_use_execution_use_case` and `tests.test_computer_use_approval_api`.
- Developer-reported focused local validation on the macOS checkout: **150 tests ran, OK, 0 failures/errors, 1 opt-in real Accessibility smoke skipped**; compileall, scoped/current diff checks and Swift type-check all completed successfully. Evidence and exact commands are recorded in the Batch 1C validation entry above. This is focused local regression/type-check evidence, not live macOS/TCC or ADR-073 acceptance.
- Required developer-local command from `backend/`:
  `python -m unittest tests.test_computer_use_observation_snapshot_registry tests.test_computer_use_text_contract tests.test_macos_accessibility_observer tests.test_macos_computer_use_adapter tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v`
- Then run `python -m compileall agent api tests` and `git diff --check`. On macOS, additionally run `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` and perform only the separately approved Debug/TCC validation procedure; no live OS action or App Build is authorized by this batch.
- Residual limitation: Accessibility revalidation and OS input are not atomic; a narrow OS-level TOCTOU race remains. TYPE_TEXT has no verified postcondition until a separate approved read-back. All Computer Use execution gates remain disabled; ADR-073 acceptance remains open.

---

## 2026-11-05 — ADR-075 Batch 1B shared Evidence Envelope (DEVELOPER-REPORTED LOCAL VALIDATION PASS)

- Validated source/test tip: `743d9f6e51f9703365c7519ca7b28f9692ac3a5a` on `main` (Batch 1B source and focused regression suite).
- From the developer's macOS checkout, working directory `backend/`, the developer reported running the five focused unittest modules listed below: **93 tests passed, 0 failures/errors**.
- `python -m compileall agent api tests` completed without errors.
- `git diff --check` completed with no output/errors.
- Focused unittest command:
  `python -m unittest tests.test_computer_use_evidence_contract tests.test_computer_use_capability_contracts tests.test_computer_use_observation_snapshot_registry tests.test_computer_use_text_contract tests.test_macos_computer_use_adapter -v`
- This closes Batch 1B's requested focused local Python contract/regression validation. It does not establish live macOS UI/Accessibility/Automation behavior, TCC acceptance, Swift type-check, App Build, full Backend suite acceptance or ADR-073 end-to-end acceptance. No OS operation or App Build was reported. All Computer Use execution gates remain disabled.
- Evidence provenance: developer-provided terminal output in the conversation dated 2026-11-05.

---

---

## 2026-11-05 — ADR-075 Batch 1A capability/result contract validation (DEVELOPER-REPORTED PASS)

- Validated source tip: `0cacd36d885b89c091baf32296f497bc64535f7b` on `main` (the Capability Contracts, Result Taxonomy and contract-test source revision).
- From the developer's macOS checkout, working directory `backend/`, the developer reported running `python -m unittest tests.test_computer_use_capability_contracts tests.test_action_protocol tests.test_macos_computer_use_adapter -v`: **64 tests passed, 0 failures/errors**.
- Developer-reported `python -m compileall agent api tests`: completed without errors.
- Developer-reported `git diff --check`: completed with no output/errors.
- This closes the requested local Python contract/regression validation for Batch 1A. It does not establish live macOS UI/Accessibility/Automation behavior, Swift type-check, Debug TCC acceptance, full Backend suite acceptance or ADR-073 end-to-end acceptance. No OS operation or App Build was reported. Keep all Computer Use execution gates disabled.
- Evidence provenance: developer-provided terminal output in the conversation dated 2026-11-05.

---

## 2026-11-05 — ADR-075 slice B source update (LOCAL VALIDATION PENDING)

- Source tip after this slice: `039b21f9f040fec698c258fa1a37b5ec4f672140` (main).
- Added deterministic latest-User-turn intent resolution for `FOCUS_APPLICATION` and `OBSERVE_UI_TEXT`, with authenticated Backend admission guards before approval persistence.
- Added resolver tests for English/Persian positive cases, action-verb mismatch, target mismatch, ambiguity and untrusted observation window selectors; added API tests for matching admission, mismatch rejection and no approval persistence.
- Validation commands required from `backend/` on the developer's macOS checkout:
  - `python -m unittest tests.test_computer_use_application_intent tests.test_computer_use_approval_api tests.test_macos_computer_use_adapter -v`
  - `python -m compileall agent api tests`
- **Status: PENDING.** No local test/compile evidence has been supplied for this source tip. No macOS operation was executed. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; do not run a build or enable the execution gate.

---

## 2026-11-06 — ADR-074 focused launch-intent regression revalidation (DEVELOPER-REPORTED PASS)

- Validated source tip: `1b378b4bc1eb75af7754a984f0e0e784aa4152fd` on `main`, containing the proposal-parameter lookup correction from `4c3c111406302c4301bf5abdc45a4ec2c6497514`.
- From the repository's `backend/` directory, the developer reported running `python -m unittest tests.test_computer_use_application_intent tests.test_computer_use_approval_api -v`: **29 tests ran, OK, 0 failures/errors** (7 application-intent resolver tests and 22 approval API tests).
- The developer also reported `python -m compileall agent api tests`: completed without errors.
- The attempted `cd backend` returned `No such file or directory` because the shell prompt already showed the current directory as `backend`; both validation commands then ran successfully from that directory.
- This evidence validates the focused Backend resolver/admission regressions and Python compilation only. It does not establish full Backend suite acceptance, a live macOS action, Debug TCC readiness or ADR-073 end-to-end acceptance. Computer Use execution gates remain disabled; no OS action was executed.
- Evidence provenance: `docs/history/ADR-074_FOCUSED_VALIDATION_2026-11-06.md`.

---

## 2026-11-05 — ADR-073 focused-window observer hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Updated `backend/agent/computer_use/macos_accessibility_observer.swift` to require the target app to be frontmost, obtain only `kAXFocusedWindowAttribute`, verify that the focused AX element belongs to the app's window list, and reject ambiguous identifier/title matches.
- The helper rechecks frontmost application and focused-window identity after traversal; focus drift returns `unavailable` with no partial text. An explicit `window_id` must uniquely identify that same focused window; when omitted, the helper selects the focused window rather than traversing every window.
- Updated the Python observer to require a non-empty focused-window identity for successful `complete`/`truncated` results, while preserving legitimate `unsupported`/`unavailable` results that have no focused window. Corrected stale text-contract module/request documentation.
- Added mocked Python regressions for default focused-window selection, missing identity rejection, mismatched requested window rejection and preservation of `unavailable` without a focused window, plus Swift source assertions for frontmost/focus checks.
- Source commits: `ea8859e7ba98cf15a21ddc9674540ada3670d5cb`, `32fa34daeafb905d38e9e8761f0b330cf92d1e70`, `841713bdc663a913b5465300a83187adf1326411`, `0b084d069b680f980a27149e5a129b1966c204d6`, `ac20c12a673a3e5efaad082314e57744b7f6b799`, `2d2b0c1437cd40027aa81a63c294598bed4a0706`, `7afc0c49c92a7b77b8631b37d4118c1926d72d19`, `65e2e3edcd129fe96ab49bd332ccabbb5dfcc22b`.
- No local tests, Swift type-check or real macOS observation have been run for this change. Validation is pending; no real OS action was dispatched. Keep execution gates disabled and preserve the prior unknown-action no-retry rule.

---

## 2026-11-05 — ADR-073 macOS focused Backend and Swift type-check revalidation (DEVELOPER-REPORTED PASS; REAL OS ACCEPTANCE OPEN)

- Validated source tip: `15b379e6412d9b04178a12d61993a9ca6ac7cad5` on `main`.
- From `backend/`, developer-reported command `python -m unittest tests.test_macos_computer_use_adapter tests.test_macos_computer_use_verification tests.test_macos_unicode_input_real_smoke -v`: **50 tests ran, OK, 3 skipped, 0 failures**. The three opt-in real macOS smoke tests were not enabled.
- Developer-reported `python -m compileall agent tests`: completed without errors.
- Developer-reported `swiftc -typecheck agent/computer_use/macos_unicode_input.swift && echo "SWIFT_TYPECHECK_PASS"`: explicit **SWIFT_TYPECHECK_PASS** marker observed.
- This closes the focused Python regression and Swift source type-check rerun for the latest correction. It does not establish real TextEdit insertion/read-back, live Accessibility/Automation TCC, helper responsible-process identity, or full ADR-073 acceptance.
- No real smoke opt-in was enabled, no OS action was dispatched in this validation, and no prior unknown `type_text` action was retried. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and all Computer Use execution gates disabled.

---

## 2026-11-05 — ADR-073 macOS local validation failure and source correction (SOURCE UPDATED; REVALIDATION PENDING)

- Developer-reported macOS run at source tip `515c6b6b7cffb5affaaadd287d49149d88f391b5`: the focused Backend command ran 50 tests with 1 failure and 3 opt-in real-smoke skips. `python -m compileall agent tests` completed successfully.
- The failure was a stale assertion in `test_type_text_uses_managed_layout_independent_unicode_helper`: it still expected `helper_completed`, contradicting the intentional `dispatch_unverified` result. The regression now asserts the unverified status and its helper method instead.
- `swiftc -typecheck agent/computer_use/macos_unicode_input.swift` rejected a conditional cast to `AXUIElement` because the cast is always successful for this Core Foundation type. The helper now checks `CFGetTypeID` against `AXUIElementGetTypeID()` before the explicit `unsafeBitCast`.
- These are source corrections only; the updated Python tests and Swift helper have NOT yet been rerun. Real TextEdit insertion/read-back, TCC acceptance and ADR-073 remain open. Keep all Computer Use execution gates disabled and do not retry any prior unknown action.

---

## 2026-11-05 — ADR-073 macOS type_text focus preflight and truthful outcome (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source review found the Unicode helper validated only that TextEdit was the unique frontmost process. It did not require a focused editable control, so a frontmost app with no open/focused document could accept no visible text while the helper still returned a PID/UTF-16 receipt.
- The Swift helper now fails before posting events unless Accessibility permission is present and the target app exposes a focused, settable AXTextArea or AXTextField. This prevents sending text into an app with no confirmed editable insertion target.
- A helper receipt still cannot prove that the document contains the requested text. type_text therefore returns an unverified result, which the existing one-time execution lifecycle persists as unknown; it must not be shown as a successful insertion. Read-back requires a separate, explicitly proposed and approved OBSERVE_UI_TEXT action.
- Updated focused adapter regressions and the opt-in real macOS smoke expectation. No retry/replay behavior or execution gate was enabled. Local Python/Swift/macOS Debug validation is pending; ADR-073 remains NOT ACCEPTED.
- Validation required on macOS: cd backend && python -m unittest tests.test_macos_computer_use_adapter tests.test_macos_computer_use_verification tests.test_macos_unicode_input_real_smoke -v; python -m compileall agent tests; then a controlled Debug-only focused-document test with a separate approved OBSERVE_UI_TEXT proposal. Do not enable the execution gate until TCC and this acceptance pass.

---

## 2026-11-05 — GGUF Computer Use malformed action response and prompt correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Developer-reported live Debug response from `dolphin3-ollama.gguf` did not contain the typed `computer_use_action` JSON. The model emitted free-form prose and a pseudo-action, and incorrectly substituted system boundary instructions for the user's requested TextEdit content.
- Desktop correctly rejected the response: no structured proposal was created and no OS action was executed. This is a model-output/format adherence failure, not an OS dispatch failure.
- Updated `desktop/lib/main.dart` to provide a strict JSON-only action schema and exact examples for `type_text`, `launch_application`, and `observe_ui_text`; explicitly prohibits copying policy instructions into the requested text.
- Parser and Backend security boundaries remain unchanged. Flutter focused tests, formatting/analyzer and repeat live GGUF Debug validation are pending. This is not an end-to-end PASS.

---

## 2026-11-05 — ADR-073 Debug macOS entitlement manifest validation (DEVELOPER-REPORTED PASS)

- Command: `cd desktop && flutter test test/macos_permission_manifest_test.dart`.
- Result: **1 test passed, 0 failures** (developer-reported from the Debug development checkout).
- This proves the source Info.plist contains `NSAppleEventsUsageDescription` and both Debug/Release entitlement manifests declare App Sandbox and Apple Events automation without the temporary exception. It does not prove a TCC grant, live responsible-process identity, Accessibility/Automation prompt behavior, or OS Action execution.
- User clarified that the acceptance target is **Debug runtime only** via `cd desktop && flutter run -d macos`; Release/package build, distribution signing and codesign acceptance are out of scope.
- Debug launches the Backend as a separate source process. The responsible TCC identity for `/usr/bin/swift` and `osascript` helpers must be observed rather than assumed to be Runner. The Debug-only runbook now records this boundary.
- Execution gate remains disabled. Next validation is live Debug process/TCC identity and permission behavior, followed by a disposable-target action and independent post-action verification.

---

## 2026-11-05 — ADR-073 macOS TCC entitlement alignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Source change: Debug/Profile and Release entitlements now both declare `com.apple.security.automation.apple-events=true` while retaining App Sandbox. Removed the Debug-only `com.apple.security.temporary-exception.apple-events` entitlement.
- Added/updated `desktop/test/macos_permission_manifest_test.dart` to assert the exact sandbox and Apple Events entitlement values in both configurations and the existing `NSAppleEventsUsageDescription`.
- Updated `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md` with the actual source findings: bundle identifier remains placeholder `com.example.desktop`, project signing includes ad-hoc identity configuration, the Accessibility helper uses `AXIsProcessTrusted()`, and packaged TCC identity remains unverified.
- No macOS build, Flutter test, signed bundle inspection, TCC prompt, Accessibility/Automation grant, or real OS Action was executed in this environment. This entry is source-change tracking, **not a validation PASS**.
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset. Before TCC acceptance, select an owned production bundle identifier and Developer ID signing identity, then inspect effective signed entitlements and designated requirement for Debug/Release.
- Commands pending on macOS: `cd desktop && flutter test test/macos_permission_manifest_test.dart`; Debug/Release builds; `codesign -dv --verbose=4`, `codesign -dr -`, `codesign -d --entitlements :-`, `codesign --verify --deep --strict --verbose=2`; then the real TCC and disposable-app procedure in `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.

---

## 2026-11-05 — ADR-073 Chat Composer persistence and robust GGUF action extraction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Computer Use Composer mode now remains enabled after sending a turn and is cleared only by an explicit user toggle or conversation reset. The previous send handler forcibly set the mode to false, matching the user's report that the control switched itself off.
- Chat response handling now extracts a typed `computer_use_action` JSON object even when the model surrounds it with a Markdown fence or short explanatory text. Non-action responses in Computer Use mode are explicitly identified as having produced no proposal; Backend protocol validation and explicit approval remain mandatory.
- Added focused parser regressions for plain JSON, fenced JSON, explanatory wrappers and unrelated output. Local Flutter validation and macOS Chat E2E remain pending; no execution gate was enabled.

---

## 2026-11-05 — Native GGUF Computer Use service regression (DEVELOPER-REPORTED PASS; LIVE E2E OPEN)

- Developer ran from `desktop/`: `flutter test test/native_inference_service_test.dart` — **34/34 tests passed** (`All tests passed!`).
- This validates the focused Flutter service tests for native GGUF Computer Use routing, request identity/envelope validation and fail-closed GGUF text-file disclosure.
- It does **not** prove a real GGUF model produced a Computer Use proposal, Backend proposal admission, user approval, macOS Accessibility/Automation permissions, OS Action dispatch or post-action verification.
- Source tip tested by the developer: `88d7a2a0f223348b1ab31588b7107d7c301f81df` (fast-forward pull from `c2b28936`).
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset for the next proposal-only smoke test. Enable OS execution only after reviewing the exact macOS permission and disposable-target test procedure.

---

## 2026-11-05 — ADR-073 native GGUF Computer Use Chat wiring (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Removed the Desktop Chat preflight rejection for local providers configured with `model_kind=gguf`. GGUF Computer Use prompts now include the same text-only instruction boundary as other supported local inference.
- `generateForLocalChat` now routes GGUF Computer Use directly to the bundled `/api/v1/native-inference/gguf/generate` endpoint, forwarding the exact provider, conversation and request identities. The existing response envelope validator still requires `untrusted_model_output`, matching identities/model filename, `proposal_available=false` and `execution_enabled=false`.
- The existing Chat response parser continues to convert a typed textual action response into a Backend proposal; it does not execute model output. Backend validation, explicit per-proposal approval and the separate execution gate remain mandatory.
- GGUF text-file disclosure remains rejected before inference; this change does not broaden the text-ingress contract. Non-local Providers remain unsupported for Chat Computer Use.
- Added a positive native-GGUF routing/envelope regression and a separate fail-closed GGUF disclosure regression. Updated the Chat/service implementation and this contract. Local Flutter tests, formatter/analyzer, full suites and macOS live execution have not been run by the assistant.
- No execution gate was enabled. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset until local acceptance and macOS permission checks.

---

## 2026-11-05 — ADR-073 execution opt-in focused local validation (DEVELOPER-REPORTED PASS)

- `python -m unittest tests.test_computer_use_execution_config tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v`: **40 tests passed, 0 failures** (4 execution-config, 16 execution-use-case, 20 approval API).
- `python -m compileall agent api tests`: completed cleanly.
- Combined with the earlier developer-reported Flutter `flutter test test/native_inference_service_test.dart`: **33/33 PASS**.
- These results validate the default-off macOS opt-in helper and focused Backend execution/approval contracts. They do not validate packaged-app TCC permissions or live OS Action execution. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; do not claim end-to-end acceptance.

---

## 2026-11-05 — ADR-073 controlled execution opt-in and local validation

- Developer-reported Backend validation: **36/36** focused execution-use-case and approval API tests passed; `python -m compileall agent api tests` completed cleanly.
- Developer-reported Flutter validation after the synchronous GGUF negative-path test correction: `flutter test test/native_inference_service_test.dart` — **33/33 PASS**.
- Earlier Flutter analyzer result remains 16 info-level lints and no warnings/errors; `git diff --check` was clean before the final test correction.
- Added a strict macOS-only operator opt-in setting, `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED=true`, for the execution use-case composition. It defaults off, rejects non-macOS and truthy alternatives, and is not remotely mutable. This is source implementation only; local tests for the new config helper are pending.
- **NOT ACCEPTED / DO NOT ENABLE:** packaged signed app Accessibility/Automation TCC identity and permission-denied behavior, real Local Ollama → proposal → explicit per-Action approval → OS dispatch → text-only result/status verification, cancellation/timeout/restart scenarios and full regression suites remain outstanding. Leave the setting unset.

---

## 2026-11-05 — Developer local validation report for execution-gate contract slice

- Backend focused validation: `python -m unittest tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v` — **36 tests passed, 0 failures**.
- Backend syntax validation: `python -m compileall agent api tests` — completed without reported errors.
- Flutter focused validation: `flutter test test/native_inference_service_test.dart` — **32 passed, 1 failed**. The failing GGUF negative-path test exposed a test assertion mismatch: `generateForLocalChat` rejects unsupported GGUF Computer Use synchronously before returning a Future, while the test used `expectLater(Future, ...)`. Source implementation still rejects GGUF Computer Use and disclosures; test assertion is being corrected to assert the synchronous throw. Re-run required after correction.
- Flutter analysis: 16 info-level lints, no warning/error reported.
- `git diff --check`: clean.
- macOS packaged TCC and live Local Ollama → proposal → approval → execute → independent verification remain untested; execution gate remains disabled.

---

## 2026-11-05 — ADR-073 execution-gate reporting alignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Backend exposes the composed `ComputerUseExecutionUseCase.enabled` gate as a read-only property. Proposal, decision, list, execute and execution-status responses derive their `execution_enabled` field from that single runtime source rather than duplicated hard-coded values.
- Desktop Computer Use clients now validate that `execution_enabled` is a boolean, allowing a future explicitly enabled Backend to be represented without weakening authentication, response-shape checks, proposal digest binding or explicit execution.
- The API composition remains explicitly `enabled=False`; no OS Action execution was enabled or run. This is contract plumbing only, not end-to-end acceptance.
- Added Backend gate-property and Flutter enabled-response regression tests.
- **LOCAL VALIDATION PENDING:** run focused Backend approval/execution tests, focused Flutter native inference service tests, full Backend/Flutter suites as appropriate, `python -m compileall agent api tests`, Dart format/analyze and `git diff --check`. Packaged macOS TCC and live Local Ollama → proposal → explicit approval → execute → independent verification remain outstanding.

---

## 2026-11-05 — GGUF Desktop generation و readiness نهایی (DEVELOPER-REPORTED PASS)

- توسعه‌دهنده گزارش کرد Backend را با `bash backend/scripts/run_local_backend.sh` اجرا کرده و status پیش از inference شامل `BUNDLED_RUNTIME_VERIFIED`، `signature_verified=true`، `artifact_digest_verified=true` و `generation_enabled=true` بوده است.
- در Desktop، مدل `dolphin3.gguf` prompt «Hello. Reply with exactly: GGUF runtime is working.» را با پاسخ دقیق «GGUF runtime is working.» اجرا کرده است.
- پس از generation، status مجدداً گزارش شد: `verified_for_generation=true` و `ready_for_generation=true`. همچنین `runtime.supported=true`، `bundled_runtime_verified=true`، `setup_required=false`، target برابر `darwin/arm64` و Metal پشتیبانی‌شده بود.
- این شواهد developer-reported و حاصل اجرای محلی روی Apple M4 هستند؛ دستیار تست را در محیط مک اجرا نکرده است. این نتیجه end-to-end smoke test مسیر Backend launcher → bundle verification → Desktop GGUF Chat → non-empty generation → readiness ثبت‌شده را تأیید می‌کند.
- دامنهٔ این PASS فقط GGUF Chat با app bundle و مدل آزمایش‌شده است؛ full Backend/Flutter suites و Release packaging acceptance از این شاهد نتیجه نمی‌شوند. Computer Use همچنان مستقل و غیرفعال است؛ `enabled=false` و `execution_enabled=false` حفظ شوند.

---

## 2026-11-05 — اصلاح مسیر اجرای دستی Backend برای GGUF Runtime (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- بررسی status نشان داد `RUNTIME_NOT_INSTALLED` از نبودن قابلیت Metal یا کمبود storage ناشی نیست؛ `RuntimeRegistry` فقط executable صریح، pointer مدیریت‌شده یا executable داخل app bundle معرفی‌شده با `MYAGENT_APP_BUNDLE_PATH` را می‌پذیرد.
- در اجرای دستی `uvicorn main:app` از ترمینال، متغیر محیطی app bundle که `AppDelegate` هنگام اجرای Backend بسته‌بندی‌شده تنظیم می‌کند، به پردازش مستقل منتقل نمی‌شود. در نتیجه Runtime محلیِ موجود در app bundle برای registry نامرئی می‌ماند و status می‌تواند `RUNTIME_NOT_INSTALLED` گزارش کند.
- شواهد پروژه همچنین ثبت می‌کند که در 2026-11-02 candidate قفل‌شدهٔ llama.cpp روی Apple M4 مدل Dolphin GGUF را بارگذاری کرده و متن تولید کرده است؛ این شاهد candidate مستقیم است، نه اثبات packaged-app acceptance.
- اسکریپت `backend/scripts/run_local_backend.sh` اضافه شد: app bundle استاندارد Debug/Release را فقط در صورت وجود executable و هر دو metadata/inventory انتخاب می‌کند، یا مسیر absolute صریح را می‌پذیرد؛ سپس `MYAGENT_APP_BUNDLE_PATH` را برای Backend تنظیم می‌کند. هیچ دانلود/نصب یا bypass اعتبارسنجی انجام نمی‌دهد.
- **LOCAL VALIDATION NOT RUN:** اسکریپت، تست‌های Backend، build/staging/signing مک و generation واقعی پس از این تغییر باید روی مک توسعه‌دهنده اجرا شوند. تا دریافت این شواهد، Native Inference همچنان NOT ACCEPTED و readiness باید fail-closed بماند.

## 2026-11-04 — Local Chat GGUF inference routing defect (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Root cause: `_sendLocalPrompt` derived the correct GGUF filename for request identity but unconditionally called `generateWithLocalOllama` using `configuration.model_id`. A managed GGUF provider has `model_path`, not an Ollama `model_id`, so the Desktop client rejected the empty model before making an inference request.
- Correction: dispatch Local Chat by `configuration.model_kind`: GGUF uses the verified `/api/v1/native-inference/gguf/generate` client with `model_path`; Ollama continues through its existing endpoint. Added regression coverage for GGUF routing and fail-closed rejection of GGUF Computer Use/disclosure.
- GGUF Chat is text-inference-only. Computer Use and approved text disclosures remain Local Ollama-only; both Computer Use execution gates remain disabled.
- Local Flutter test, full suite, macOS build and real `dolphin3.gguf` generation have not been run in this environment. Await developer-reported local validation; do not claim acceptance.

## 2026-11-04 — Task admission diagnostics and macOS execution gate audit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Source inspection established that `TASK SEND` / `TASK QUEUED` messages originate in `desktop/lib/services/task_service.dart` and POST `/api/v1/task`. The ADR-073 Local Ollama Chat path instead uses `_sendLocalPrompt` and `/api/v1/native-inference/ollama/generate`; the Task queue log alone therefore does not prove a Local Ollama Computer Use request failed.
- The Task API already returned human-readable validation messages, but Desktop logs retained only the generic `invalid_request` status. Added stable `error_code` values for Task admission validation branches and included that code in Desktop queue/rejection diagnostics without logging prompt content or raw exception text.
- Added Backend regression assertion for `computer_use_requires_one_provider`. Source commits: `696acb705379d9f57107064cb3ef6e74a77b3220`, `23931f10a1899221e27df3e932a421a826550613`, `efc6d3ac00d6cfdce9c8e0184b461a9358240514`.
- Not locally run here: focused Task API tests, Flutter TaskService tests, full Backend/Flutter suites, macOS packaging/TCC and live Local Ollama/OS action E2E. No validation PASS is claimed for these source changes.
- Source audit confirms Local Ollama Computer Use registration now binds the request into `RequestStateManager` through `register_local_computer_use_request`; the older lifecycle document statement that this integration is absent is stale. However, the approval API still constructs `ComputerUseExecutionUseCase(enabled=False)`, and returns `execution_enabled: false`; no approved Action can currently dispatch.
- macOS Accessibility uses a Swift helper calling `AXIsProcessTrusted()`; it fails closed when untrusted. The observer does not itself prompt for Accessibility access. Debug entitlements contain a System Events Apple Events exception; Release entitlements currently do not. Actual responsible-process identity, signed bundle entitlements, Accessibility/Automation prompts and Release behavior require on-device inspection.
- Keep execution gates disabled. Real macOS acceptance cannot be completed from repository-only access: it requires a signed/local app build, System Settings TCC decisions, a running Ollama model and a disposable target application on the developer's Mac.

## 2026-11-04 — ADR-073 text-only Flutter regression revalidation (DEVELOPER-REPORTED PASS)

- After fast-forward pull to source tip `4fd25fcf17e7733dec93362e270e71b942d8d6e7`, developer reran `flutter test test/widgets/conversation_timeline_test.dart`: **9/9 PASS** (`All tests passed!`).
- Developer then reran the full `flutter test` suite: **455/455 PASS** (`All tests passed!`). The prior failure in the obsolete oversized image-observation widget test did not reproduce after the text-only regression replacement; the follow-on stream-channel shutdown error is therefore superseded by this successful rerun.
- Backend full suite: **2,355 tests; OK (11 skipped)**. `python -m compileall agent api tests` completed without error; `git diff --check` reported no issues.
- These are developer-reported local results; commands were not executed in this environment. The Flutter focused and full suites and Backend suite are validated for the reported source tip.
- The terminal also displayed `TASK SEND/QUEUE/QUEUED/REJECTED` with `status=invalid_request`; the source and request context for these runtime log lines have not yet been traced, so they remain an open diagnostic item and are not counted as test failures.
- Batch 6 / ADR-073 is still **PARTIAL / NOT ACCEPTED**: packaged macOS build, Accessibility/Automation TCC checks, live Local Ollama end-to-end proposal/approval/release/action verification, and execution safety acceptance remain outstanding. Keep `enabled=False` and `execution_enabled=False`.

## 2026-11-04 — ADR-073 Flutter text-only regression follow-up (SOURCE COMMITTED; REVALIDATION PENDING)

- Developer-reported Backend validation against the preceding source: **2,355 tests; OK (11 skipped)**. `python -m compileall agent api tests` completed without error and `git diff --check` reported no issues.
- Developer-reported Flutter suite failed in the obsolete widget test `does not decode screen observations above the encoded size limit`; it allocated a Base64 string larger than 12 MiB even though the UI no longer decodes image observations. Flutter reported a test-platform stream shutdown error while that test did not complete. This does not establish a separate Flutter framework defect.
- Follow-up source commits: `73b615caa8fce80e71cce3ca95b05bbeacba8949` suppresses legacy `image_base64` and associated `mime_type` from text details; `33bfbf075ebb5791549003f9f47459d712019edd` replaces the obsolete oversized-image test with a bounded regression asserting text rendering and no legacy image payload rendering.
- These latest Flutter changes have NOT yet been validated locally. Run the focused widget test and full Flutter suite after pulling current `main`. The previous full Flutter result is **failed**, not PASS.
- Backend remains developer-validated PASS for the preceding source revision; the latest changes are Flutter-only. Keep `enabled=False` and `execution_enabled=False` pending packaged macOS/TCC and live Local Ollama acceptance.

---

## 2026-11-04 — ADR-073 text-only Computer Use presentation/cancellation alignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Removed the legacy PNG/Base64 observation renderer from the Chat proposal card. Computer Use execution details are now rendered as text only, matching the ADR-073 result contract.
- The managed cancellation allowlist now uses `OBSERVE_UI_TEXT` instead of legacy `READ_SCREEN`. Added Backend regression coverage for cancellation of text observation and rejection of legacy screen-read cancellation; corrected the payload-import cancellation fixture to use `text/plain`.
- Source commits: `54cc1b0225ba2fe1f3f5ffea04d6da6a68dbdff8`, `69789bdca7fd8c6a4125fd754c013bf58d645353`, `9ae9bcc4c8965fd1c0a20be5f61afba635d50145`, `12f956c342681feca1defab5a0d733a314e2a0dd`.
- Local validation has NOT been run for these changes. Required: focused Backend approval API tests, full Backend suite, `python -m compileall agent api tests`, `git diff --check`, and full Flutter tests. Existing user-reported 2,354 Backend tests and 456 Flutter tests predate this source update and are not evidence for it.
- This batch removes stale image-era behavior; it does not enable OS execution. Keep `enabled=False` and `execution_enabled=False` pending packaged macOS/TCC and live Local Ollama acceptance.

---

## 2026-11-04 — ADR-073 full Backend suite first run (FAIL; TEST ALIGNMENT FIX COMMITTED; RERUN PENDING)

- Developer-reported local command from `backend/`: `python -m unittest discover -s tests -v`.
- Result: **2,354 tests run; 1 failure, 3 errors, 11 skipped**. This is a failed full-suite run; no Backend PASS is claimed.
- The four blocking test cases were stale relative to ADR-073 / Batch 5 retirement:
  - `test_action_executor_reaches_computer_use_engine` constructed an image-bearing `ComputerUseResult.data.image_base64`, correctly rejected by the text-only result validator.
  - `test_supported_capabilities_are_reported_deterministically` expected legacy `READ_SCREEN` rather than `OBSERVE_UI_TEXT`.
  - `test_macos_screen_observer` and `test_screen_observation` imported screenshot/image-observation modules intentionally retired by Batch 5.
- Test-only corrections committed on `main`: `dd3e9b6de938e829178f9b1806ec07f581809899`, `df513cb3a541440500a5215c58119df83f8e479e`, `09d99d90148ddeaa4f0bf34560da14dc2dc1fa50`, `a61d2b7829cbc28a47bcd677229f721ff4bf36c9`. The ActionExecutor fixture now uses `OBSERVE_UI_TEXT` with textual result data; the capability matrix treats `READ_SCREEN` as unsupported; the two retired-module test files assert that image-capture modules remain absent.
- No runtime implementation or feature gate changed. These test updates have **not yet been run locally**. Rerun the full Backend suite, then `python -m compileall agent api tests` and `git diff --check`. Keep `enabled=False` and `execution_enabled=False`; Batch 6 remains **PARTIAL / NOT ACCEPTED**.

---

## 2026-11-04 — ADR-073 full Backend suite first run (FAIL; TEST ALIGNMENT FIX COMMITTED; RERUN PENDING)

- Developer-reported local command from `backend/`: `python -m unittest discover -s tests -v`.
- Result: **2,354 tests run; 1 failure, 3 errors, 11 skipped**. This is a failed full-suite run; no Backend PASS is claimed.
- The four blocking test cases were stale relative to ADR-073 / Batch 5 retirement:
  - `test_action_executor_reaches_computer_use_engine` constructed an image-bearing `ComputerUseResult.data.image_base64`, which is correctly rejected by the text-only result validator.
  - `test_supported_capabilities_are_reported_deterministically` expected legacy `READ_SCREEN` rather than `OBSERVE_UI_TEXT`.
  - `test_macos_screen_observer` and `test_screen_observation` imported screenshot/image-observation modules intentionally retired by Batch 5.
- Test-only corrections committed on `main`: `dd3e9b6de938e829178f9b1806ec07f581809899`, `df513cb3a541440500a5215c58119df83f8e479e`, `09d99d90148ddeaa4f0bf34560da14dc2dc1fa50`, `a61d2b7829cbc28a47bcd677229f721ff4bf36c9`. The ActionExecutor fixture now exercises `OBSERVE_UI_TEXT` with textual result data; the capability matrix expects `OBSERVE_UI_TEXT` and explicitly treats `READ_SCREEN` as unsupported; the two retired-module test files now assert that image-capture modules remain absent.
- No runtime implementation or feature gate was changed. These test updates have **not yet been run locally**. Rerun the full Backend suite, then `python -m compileall agent api tests` and `git diff --check`. Keep `enabled=False` and `execution_enabled=False`; Batch 6 remains **PARTIAL / NOT ACCEPTED**.

---

## 2026-11-04 — ADR-073 Batch 6 full Flutter suite report (DEVELOPER-REPORTED PASS; FORMAT CHECK OPEN)

- Developer-reported local command from `desktop/`: `flutter test`.
- Result: **456 tests passed, 0 failures**; terminal output ended with `All tests passed!`.
- The earlier focused suites remain developer-reported PASS: `test/native_inference_service_test.dart` **30/30** and `test/computer_use_ingress_service_test.dart` **5/5**.
- Developer-reported `flutter analyze`: **16 info-level issues, 0 warnings, 0 errors**. Findings are style lints in `native_inference_screen.dart`, `native_inference_service.dart`, `webview_bridge_service.dart`, and `webview_bridge_service_semantic_extraction_test.dart`; analyzer is not clean.
- Developer-reported `dart format --output=none --set-exit-if-changed lib/main.dart` reported `Changed lib/main.dart`. Because `--output=none` is check-only, it did not modify the file; formatting remains unresolved.
- This evidence is developer-reported local output; this environment did not execute the commands. Full Backend suite, packaged macOS build/TCC and live Local Ollama E2E remain outstanding. Batch 6 remains **PARTIAL / NOT ACCEPTED**. Keep `enabled=False` and `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 6 disclosure destination clarity correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Updated the text-file sharing review dialog to identify the selected Provider and exact Local Ollama model separately; an empty model identifier is displayed as `Unknown` rather than leaving the destination ambiguous.
- This is a UI transparency correction only. It does not change request identity, upload, disclosure approval, payload release, inference, or feature-gate behavior.
- Source commits: `7814f01cd8bcc6756fc2ed4f20d8a1957225f573` (initial write) and `6d299227ce5b75a039bd591bed9f5a2b1be4c41d` (complete source restored and corrected). Treat only the latter as the final source state.
- Local Dart formatting, Flutter tests and analyzer have NOT been run against the final source. No PASS is claimed. Full suites, packaged macOS/TCC and live Local Ollama E2E remain outstanding. Keep `enabled=False` and `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 6 64 KiB ingress-boundary correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source changes on `main`: canonical `MAX_COMPUTER_USE_TEXT_FILE_BYTES = 64 * 1024`; authenticated ingress rejects larger bodies before staging; Flutter ingress client uses the same bound; Local Ollama checks disclosure metadata before consuming its one-time release claim.
- Added Backend regressions for the exact 64 KiB boundary and for oversized disclosure rejection without calling the release service; updated the Flutter ingress oversize fixture to the canonical bound.
- **Not run in this environment:** Backend tests/compileall, Dart formatter, focused Flutter tests/analyzer, full suites, packaged macOS build/TCC and live Local Ollama E2E. No PASS is claimed for this correction. Keep `enabled=False` and `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 6 file-picker correction (FOCUSED FLUTTER VALIDATION PASS; ANALYZER INFO LINTS REMAIN)

- Developer-reported local macOS commands after fast-forward pull to source tip `55a470989b9a250b7faf982e84ab2ed01073a867`:
  - `dart format lib/main.dart` — completed; formatter reported **1 file formatted**.
  - `flutter analyze` — completed with **25 info-level lints, 0 warnings, 0 errors**. No analyzer-clean claim is made. Findings are style/maintainability suggestions: 9 flow-control brace suggestions in `lib/main.dart`, one `prefer_final_fields`, two null-aware-element suggestions, four unnecessary string escapes, and nine string-interpolation suggestions in tests.
  - `flutter test test/native_inference_service_test.dart` — **30/30 PASS**.
  - `flutter test test/computer_use_ingress_service_test.dart` — **5/5 PASS**.
- The earlier blocking `file_picker` API errors (undefined `FilePicker.platform` and invalid result-wrapper access) are absent from this analyzer run. No analyzer warning/error remains.
- Evidence is developer-reported local output; this environment did not execute the commands. The formatter reported that it changed `lib/main.dart`; inspect local `git status` before pulling further changes to avoid losing or accidentally mixing that working-tree formatting change.
- Scope is the two focused Flutter suites and analyzer only. Full Flutter/Backend suites, packaged macOS build, TCC checks and live Local Ollama end-to-end validation remain outstanding. Batch 6 remains **PARTIAL / NOT ACCEPTED**. Keep Computer Use `enabled=False` and OS execution `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 6 file_picker v12 API correction (ANALYZER RERUN PENDING)

- Developer-reported rerun after commit `feb80fd10a1ca7dc3683a08e8e6577a127208728`: `flutter analyze` exposed that `file_picker ^12.1.2` returns `List<PlatformFile>` from `pickFiles()`, not a result wrapper; it also deprecates `allowMultiple` and `withData` for single-file selection.
- Corrected `desktop/lib/main.dart` on `main` to use `FilePicker.pickFile()`, check `PlatformFile.length()` against the 64-KiB bound before reading, then load bytes with `readAsBytes()` and verify the actual byte count. This avoids reading an oversized file into memory before rejecting it.
- Developer-reported focused Flutter tests still passed before this latest correction: native inference service **30/30**, computer-use ingress service **5/5**. The latest correction has not yet been re-tested or re-analyzed locally.
- Follow-up source commit: `7b413bf4cb48d1845b1d1d5b59506bc8f1764800`.
- Batch 6 remains **PARTIAL / VALIDATION PENDING**. Full suites, formatter, analyzer rerun, packaged macOS build, TCC checks and live Local Ollama end-to-end validation remain outstanding. Keep Computer Use `enabled=False` and OS execution `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 6 developer validation and analyzer follow-up

- Developer-reported local macOS Backend validation against the pulled Batch 6 source:
  - `python -m unittest tests.test_native_inference_api -v` — **40/40 PASS**.
  - `python -m compileall agent api tests` — completed successfully.
  - `git diff --check` — completed without reported errors.
- Developer-reported focused Flutter validation:
  - `flutter test test/native_inference_service_test.dart` — **30/30 PASS**.
  - `flutter test test/computer_use_ingress_service_test.dart` — **5/5 PASS**.
- Initial `flutter analyze` result: **1 error and 17 info-level lints**. The blocking error was use of the removed `FilePicker.platform` API in `desktop/lib/main.dart`; the same flow also had an async-gap BuildContext lint. Both source issues have been corrected on `main`: use `FilePicker.pickFiles()`, and reject/cancel the pending disclosure if the widget is unmounted before opening the review dialog.
- Analyzer has NOT yet been rerun against the correction. The 17 info-level findings include pre-existing style lints in unrelated files and null-aware-element suggestions in `native_inference_service.dart`; no clean analyzer result is claimed.
- Dart formatting, full Flutter/Backend suites, packaged macOS build, TCC checks and live Local Ollama end-to-end validation remain outstanding. Batch 6 remains **PARTIAL / LOCAL VALIDATION IN PROGRESS**, not accepted. Keep Computer Use `enabled=False` and OS execution `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 6 text-file Chat ingress and explicit disclosure (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

- Source tip: `51630ae807bc217b628f2a55336f115cd4983692` on `main` (Batch 6 source/test changes; documentation commits follow).
- Desktop Chat Composer now offers explicit selection of `.txt`, `.md`, `.markdown`, `.json` and `.csv` files for Computer Use with Local Ollama only. Desktop rejects empty, over-64-KiB, invalid-UTF-8 and NUL-containing selections before upload.
- After request-bound session registration, the selected file is uploaded through the authenticated text-only ingress service and a durable disclosure is created with exact request/conversation/provider/model identity, payload reference, digest and idempotency key.
- A non-dismissible review dialog shows filename, selected Local Ollama destination, MIME type, byte length and SHA-256. Reject/dismiss does not invoke inference with the file. Approval records the exact disclosure decision; the Ollama API accepts only the disclosure ID+digest alongside the matching Computer Use request.
- Backend performs one-time disclosure release under exact identity checks and injects the bounded UTF-8 file contents into the selected Local Ollama prompt as untrusted reference data. Media/image fields remain unsupported. GGUF, remote/WebView Providers and general attachment paths remain unsupported.
- Regression source added/updated: `backend/tests/test_native_inference_api.py` (approved disclosure release, exact identity and incomplete disclosure rejection) and `desktop/test/native_inference_service_test.dart` (approved disclosure request binding and malformed disclosure rejection). Existing ingress service tests cover upload and explicit create/decision APIs.
- **LOCAL VALIDATION NOT RUN:** Python focused test, compileall, `git diff --check`, Dart format, focused Flutter tests, `flutter analyze`, full Backend/Flutter suites, packaged macOS build, TCC checks and real Local Ollama end-to-end validation have not been executed in this environment. No PASS is claimed.
- Keep Computer Use `enabled=False` and OS execution `execution_enabled=False`. Batch 6 is SOURCE UPDATED / VALIDATION PENDING, not accepted.

---

## 2026-11-04 — ADR-073 Batch 5 text-only ingress retirement (TARGETED LOCAL BACKEND VALIDATION PASS)

- Validated source tip: `cad6f5d5d646b3a9f161a6ce6384a70196ad3775` on `main`. The developer pulled with `git pull --ff-only origin main`; the pull fast-forwarded from `b5b13c830ea8e7e177a7d7f2e63ea76f634a86ad`.
- Developer-reported local macOS Backend commands and results:
  - `python -m unittest discover -s tests -p 'test_computer_use_disclosure_api.py'` — **6/6 PASS**.
  - `python -m unittest discover -s tests -p 'test_computer_use_file_ingress_api.py'` — **8/8 PASS**.
  - `python -m unittest discover -s tests -p 'test_macos_computer_use_adapter.py'` — **40/40 PASS**.
  - `python -m unittest discover -s tests -p 'test_macos_computer_use_real_smoke.py'` — **0 PASS, 1 SKIP** (opt-in real smoke test not run in this invocation).
  - `python -m unittest discover -s tests -p 'test_agent_container_computer_use_composition.py'` — **9/9 PASS**.
  - `python -m unittest discover -s tests -p 'test_computer_use_text_contract.py'` — **20/20 PASS**.
  - `python -m unittest discover -s tests -p 'test_macos_accessibility_observer.py'` — **5 PASS, 1 SKIP** (opt-in case).
  - `python -m unittest discover -s tests -p 'test_ide_workflow_composition.py'` — **12/12 PASS**.
  - `python -m compileall agent api tests` — completed successfully.
  - `git diff --check` — completed without reported errors.
- Aggregate for these focused suites: **100 tests passed, 2 skipped, 0 failures, 0 errors**. This is developer-reported local evidence, not CI evidence.
- The initial post-pull AgentContainer composition run also passed **9/9**; it is included once in the aggregate above.
- Batch 5 retires screenshot/window capture ingress, removes the capture service and screen-observation implementation, removes the legacy screen action from the adapter/policy allowlist, and changes the Desktop ingress surface to bounded text-file upload/session registration. The legacy `READ_SCREEN` enum identifier remains only for wire compatibility and is rejected by policy/adapter. Disclosure review infrastructure remains for the retained text ingress contract.
- Commits on `main`: `28227e5cffe2679452234bb1ccce02086a34352b`, `43c18f4161c3d14ed1f1fc76f2a40567e6f8173d`, `43ea281654ff0e9794d6f8707b61e742151f51b4`, `b5b13c830ea8e7e177a7d7f2e63ea76f634a86ad`, and `cad6f5d5d646b3a9f161a6ce6384a70196ad3775`.
- Scope: targeted Backend regression validation only. This does not establish full Backend/Flutter validation, packaged macOS build/TCC acceptance, end-to-end Chat approval/execution/verification, or complete ADR-073 product acceptance. The text upload service is not yet wired to a main-chat file-picker UI. Keep `enabled=False` and `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 3 text-only payload boundary (INITIAL LOCAL RUN: FAIL; ASSERTION FIX COMMITTED; RERUN PENDING)

- Developer-reported local command: `python -m unittest tests.test_computer_use_payload_store tests.test_computer_use_disclosure_store tests.test_computer_use_disclosure_api tests.test_computer_use_capture_service tests.test_computer_use_file_ingress_api tests.test_macos_payload_transfer tests.test_computer_use_payload_import_action_integration -v`.
- Reported result before fix: 68 tests ran; 67 passed and 1 failed: `test_provider_read_is_bound_to_exact_request_provider_and_model`. The test staged `b"approved textual metadata"` but asserted `b"approved image metadata"`, inconsistent with ADR-073's text-only payload contract.
- Source correction committed on `main`: commit `48f0f67097d213a9159d043f0e2c895a58f7ed67`; changed only the expected bytes in that test to `b"approved textual metadata"`. Provider/model/request binding and security checks were not weakened.
- Developer-reported `python -m compileall agent api tests` completed without reported errors and `git diff --check` produced no reported errors on the pre-fix working tree. These checks have not yet been rerun against the fix commit.
- **Status: NOT YET VALIDATED AFTER FIX.** Rerun the focused test and the full command above locally. Formatter, broader Backend suite, Flutter validation, macOS permission checks and end-to-end acceptance remain outstanding. Keep `enabled=False` and `execution_enabled=False`.



## 2026-11-04 — ADR-073 Batch 4 Accessibility text observation (TARGETED LOCAL BACKEND VALIDATION PASS)

- Source implementation commits on `main`: `076379f880e279e7b29b369e16a84f8ae39e2b99` (macOS Accessibility observer and `OBSERVE_UI_TEXT` adapter action), `1cdfa89` (policy/workflow composition; abbreviated SHA retained from the implementation record), `769313df0192b9326503f84cf0419c827a135471` (execution-boundary parameter validation), `299848baa3c7488309723a1e4c52894110520d2f` (opt-in real macOS smoke coverage), and `8412ed6123179f089fc40056df8748861482e6e2` (fail-closed legacy `READ_SCREEN` rejection and test alignment).
- Developer-reported local macOS results against `main` at `8412ed6123179f089fc40056df8748861482e6e2`:
  - `python -m unittest discover -s tests -p 'test_computer_use_text_contract.py'` — **20/20 PASS**.
  - `python -m unittest discover -s tests -p 'test_macos_accessibility_observer.py'` — **5 PASS, 1 SKIP**. The skipped case is the opt-in real macOS smoke test; a separate earlier run with `MYAGENT_REAL_ACCESSIBILITY_OBSERVATION=1` was developer-reported as **6/6 PASS**.
  - `python -m unittest discover -s tests -p 'test_macos_computer_use_adapter.py'` — **41/41 PASS**.
  - `python -m unittest discover -s tests -p 'test_agent_container_computer_use_composition.py'` — **9/9 PASS**.
  - `python -m unittest discover -s tests -p 'test_ide_workflow_composition.py'` — **12/12 PASS**.
  - `python -m compileall agent tests` completed successfully; `git diff --check` returned no reported errors.
- The first Batch 4 adapter run exposed three test/contract expectation mismatches. They were corrected without weakening the text-only validator: media-shaped request fields and invalid Unicode are rejected at request construction; legacy image-valued `READ_SCREEN` now fails closed without invoking screen capture. The corrected adapter suite passed 41/41.
- Scope: this is targeted Backend validation for Batch 4, not full Backend/Flutter/product acceptance. The one skipped test in the normal observer run is opt-in; the separately reported real macOS smoke run is evidence only for the TextEdit Accessibility observation path.
- Remaining gates: full Backend suite, Flutter tests/analyzer/format, packaged macOS build and TCC review, end-to-end Chat proposal/approval/execution/verification, and broader ADR-073 migration/retirement of legacy capture/disclosure API and Flutter image-ingress surfaces. Keep `enabled=False` and `execution_enabled=False`.


## 2026-11-04 — ADR-073 Batch 6 full Backend regression validation PASS (DEVELOPER-REPORTED)

- Developer-reported local command from `backend/`: `python -m unittest discover -s tests -v` — **2,354 tests passed, 11 skipped, 0 failures, 0 errors** (12.370s).
- Developer-reported `python -m compileall agent api tests` completed successfully.
- Developer-reported `git diff --check` completed without reported errors.
- This rerun validates the test-alignment commits: `dd3e9b6de938e829178f9b1806ec07f581809899`, `df513cb3a541440500a5215c58119df83f8e479e`, `09d99d90148ddeaa4f0bf34560da14dc2dc1fa50`, and `a61d2b7829cbc28a47bcd677229f721ff4bf36c9`. The earlier run (2,354 tests, 1 failure, 3 errors, 11 skipped) exposed stale image-era test assumptions; the corrections retained the ADR-073 text-only boundary and retired screenshot modules.
- Evidence is supplied by the developer; the assistant did not execute these local commands. This is full Backend suite evidence only, not complete ADR-073/product acceptance. Flutter formatting/analyzer follow-up, packaged macOS build/TCC permissions, and live Local Ollama end-to-end validation remain separate gates. Keep `enabled=False` and `execution_enabled=False`.


## 2026-11-04 — Desktop Dart formatting follow-up

- Developer ran `dart format lib/main.dart` from the `desktop/` directory; formatter reported **Formatted 1 file (0 changed)**.
- The reported local diff contained only the Dart formatter's line-wrap adjustment for the fallback backend-startup error string in `desktop/lib/main.dart` (no behavior change).
- Applied that exact formatting-only adjustment to canonical `main` in commit `c7b676fcf4250c63238bc6347d37f03eb70114db`.
- Developer-reported worktree also contains modified and untracked files under `backend/data/` following local test activity. These are runtime/test data and must be preserved; do not clean, reset, or stage them wholesale.
- This closes the identified `main.dart` formatting discrepancy only. Flutter analyzer informational findings, packaged macOS/TCC validation, and live Local Ollama E2E remain separate validation items.

## 2026-11-05 — ADR-075 FOCUS_APPLICATION / OBSERVE_UI_TEXT test syntax correction (LOCAL VALIDATION PENDING)

- The first developer-reported local validation attempt against source tip `4c802053160dfe790312dde0a71a77dccf5bdff3` stopped before running the suites: `backend/tests/test_computer_use_application_intent.py:98` contained a literal `\\n\\n` token before the `__main__` guard, causing `SyntaxError: unexpected character after line continuation character`.
- Corrected the test-file line endings only; no production behavior, action policy, or feature gate changed. Fix commit: `3f17f39b30deed529192f7ab7d57ebf34fcc6f15`.
- The reported `python -m compileall agent api tests` also identified the same syntax error. The application-intent and approval API source modules compiled in that run; this does not constitute test-suite validation.
- Rerun the focused intent, approval API, and macOS adapter suites, then `python -m compileall agent api tests` and `git diff --check` from `backend/`. Results remain **PENDING** until developer-reported output is received. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and do not perform live OS actions.


## 2026-11-05 — ADR-075 FOCUS_APPLICATION / OBSERVE_UI_TEXT targeted validation PASS (DEVELOPER-REPORTED)

- Developer pulled `main` at `49ecab793077973d6dd3f0fb63b5e4318a1e1cf3`, including the application-intent test syntax correction (`3f17f39b30deed529192f7ab7d57ebf34fcc6f15`).
- From `backend/`, with `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset, the developer reported: `python -m unittest tests.test_computer_use_application_intent tests.test_computer_use_approval_api tests.test_macos_computer_use_adapter -v` — **82 tests PASS, 0 failures, 0 errors**; `python -m compileall agent api tests` completed without reported errors; `git diff --check` completed without reported errors.
- This closes targeted local Backend validation for the ADR-075 FOCUS_APPLICATION and OBSERVE_UI_TEXT intent guards, including macOS adapter regressions. Evidence is developer-supplied; the assistant did not execute these local commands.
- Scope limitation: CLICK, TYPE_TEXT, PRESS_KEY, IMPORT_PAYLOAD semantic binding, immutable approval binding/digest, dispatch-time revalidation, live macOS Accessibility/TCC behavior, and end-to-end action outcome verification remain unvalidated. ADR-075 remains PARTIAL / IN PROGRESS; ADR-073 acceptance is not established. Keep Computer Use execution gates disabled.


## 2026-11-05 — ADR-075 request-scoped observation snapshot registry (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `backend/agent/computer_use/observation_snapshot_registry.py` and `backend/tests/test_computer_use_observation_snapshot_registry.py`.
- The in-memory registry issues opaque random references for schema-v1 `complete`/`truncated` observations, binds each reference to its owning request and exact app/window identity, expires entries after the default 30-second TTL, bounds capacity, and supports owner-scoped revocation/request cleanup.
- Stored snapshots contain bounded element metadata only; the observation's full text is not retained. Invalid/unsupported status, schema, timestamp, duplicate element IDs and malformed metadata are rejected.
- Source commits: `9663727d1c353887977e3c658122ad66313d9bb8`, `e74ded5e87fed939e3c7246e5154f6171ea93840`, `37f4d83eb4cdf8fd6a138906c93d51555a3ff465`, `19cc3301df0cec8f5039f1ec7e8e0c96829d9612`.
- **NOT RUN:** local unit tests, `python -m compileall agent api tests`, and `git diff --check`. This registry is not yet integrated into the observer/API/request lifecycle; CLICK and TYPE_TEXT admission remain unchanged. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and all Computer Use execution gates disabled.


## 2026-11-05 — ADR-075 OBSERVE_UI_TEXT snapshot integration + AX geometry/editability (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Integrated the shared `ObservationSnapshotRegistry` into the real `MacOSComputerAdapter.execute(OBSERVE_UI_TEXT)` path. Complete/truncated observations require the active `ProcessManager.current_request_id()`; the adapter registers them and returns an opaque `observation_ref`. The registry is composed once in `AgentContainer` and shared with the adapter.
- Extended the schema-v1 Accessibility element contract with `editable` and optional `bounds={x,y,width,height}`. The Swift helper obtains bounds from AXPosition/AXSize only when both AXValues have valid types and finite, positive dimensions. Missing bounds remain null. Editable is true only for supported text-entry roles with settable AXValue; secure fields remain redacted/non-editable.
- Registry now validates and retains optional bounds/editability alongside bounded element metadata; it still does not retain the full observation text. It remains process-local, request-scoped, bounded (512 entries) and short-lived (30-second default TTL).
- Added/updated tests for enriched observer payload, Swift source contract, registry geometry/editability validation and adapter-to-registry handoff.
- Source commits: `37869b9c45bce3d24289c20ff3bd6add9f03218f`, `413880895a68de99bc6e4e028226a00d830e6b94`, `ec9b2170f4f8003f380e5b176029c5f73ff34fa9`, `8e5961a73ab134280e7c62b50a7a919e71ea5299`, `6a67620d3a8392aba672dea4cc5888783fb9e8b1`, `a78c1685a00d1d23bd1700a727cb467cae205ed6`, `b6e7bdf5ef810912935f33ff7ae0aec9894edcd7`, `4d67ba10e4913c8df302c7ee3f520f6d00873e8e`, `bd244df0b0f1271f6a237cb1ebc07e57c9e0b9fa`, `b10ebea8eb4ea8dc0f9a77f4a2212cc982622430`.
- **NOT RUN:** focused Python unittest suites, `python -m compileall agent api tests`, `git diff --check`, and Swift `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`. No real macOS Accessibility/TCC observation was performed. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and all Computer Use gates disabled.
- Architectural clarification at the time: `OBSERVE_UI_TEXT` is not a universal application evidence API. IDE/workspace/terminal sources require dedicated adapters. Any earlier browser-adapter direction is superseded by the 2026-11-05 ADR-075 decision: website content/control belongs to Web Search and is outside Computer Use.


### Follow-up hardening for the 2026-11-05 snapshot integration

- Added explicit request-cancellation cleanup for request-owned observation snapshots and regression coverage for missing request identity.
- Applied numeric bounds to AX geometry: finite values, bounded origin and bounded positive dimensions are required by both the text DTO and registry.
- Additional source commits: `10e2aaf7eae5bcf802e14a7f262de9d917588914`, `0e3b1bb7ff70665ca6408acaea17d5b3064a94ef`, `47c6848b8d60b02d9fba36d7508d84f8f7ff98a3`, `a5b236765a90e5ca993124266d59b58f2f1c7b50`, `545da45f2b43fa8b066a7f21ff5f17d5e1b7f40a`.
- Validation status remains **NOT RUN / PENDING** for all commands listed above.


## 2026-11-05 — ADR-075 local Computer Use architecture decision (DOCUMENTATION ONLY)

- Updated ADR-075 to define Computer Use as the local macOS operating-system and installed-application capability/evidence layer, with specialized macOS UI, workspace/filesystem, process/terminal, IDE and local-application adapters behind shared intent, policy, approval, lifecycle, provenance and verification boundaries.
- Explicitly excluded browser control, website interaction, website DOM/accessibility extraction and web research; these remain the responsibility of the separate Web Search subsystem. No Browser adapter is part of ADR-075.
- Synchronized the System Architecture, Backend bidirectional contract, Chat integration contract, project context, root project context and changelog.
- Documentation-only change. No Python/Flutter/Swift tests, compile checks, macOS runtime actions or builds were run or required for this design update. This is not implementation validation. Existing snapshot/observer source validation remains pending; ADR-073 Debug/TCC and live action acceptance remain open. All Computer Use execution gates remain disabled.


## 2026-11-05 — ADR-075 real macOS Accessibility / TextEdit smoke validation PASS (DEVELOPER-REPORTED)

- Developer ran from `backend/`: `MYAGENT_REAL_ACCESSIBILITY_OBSERVATION=1 python -m unittest tests.test_macos_accessibility_observer -v`.
- Result: **14/14 tests PASS**, 0 failures, 0 errors, elapsed **2.084s**. The opt-in `MacOSAccessibilityRealSmokeTests.test_textedit_accessibility_observation_returns_text_only_metadata` ran (not skipped): it opened TextEdit, performed a live Accessibility observation, received `complete` or `truncated` status with at least one element, and verified no image/screenshot payload was returned.
- This is evidence for live TextEdit Accessibility observation and the focused observer/freshness regressions only. It does not validate downstream proposal approval, CLICK/TYPE_TEXT/PRESS_KEY dispatch, action outcome verification, packaged-app TCC behavior, or ADR-073 end-to-end acceptance. No UI action was dispatched by this smoke test.
- The accompanying `git status --short --branch` reported `main...origin/main`; existing modified/untracked `backend/data/` artifacts remain local and must be preserved, not staged or cleaned.
- Only the unittest command is evidenced in this run; compileall and diff-check were not reported. Keep all Computer Use execution gates disabled. ADR-075 remains PARTIAL / IN PROGRESS and ADR-073 acceptance remains open.


## 2026-11-05 — ADR-075 Batch 2A validation report (DEVELOPER-REPORTED; BLOCKED)

- Developer ran focused Batch 2A unittest command: import failed because `application_intent.py` compiled an invalid `_CONTROL_OR_PATH` regular expression (`re.PatternError: unterminated character set`). Focused tests did not execute.
- Developer ran `python -m compileall agent api tests`; no compile errors were shown. This does not validate runtime regex compilation.
- Developer ran `git diff --check` against Batch base; it reported trailing whitespace in newly added ADR/action-intent contract lines.
- Developer ran full Backend discovery: 2398 tests, **FAILED** with 3 failures, 10 errors and 11 skipped. The invalid regex caused multiple import/startup errors. Additional failures were reported in `test_pointer_action_reports_helper_completion_not_visual_verification` and `test_click_uses_osascript_without_shell`; these require separate triage after the import blocker is fixed.
- Follow-up source fix: corrected the regex character class, added a regression for backslash-containing application paths, and normalized trailing whitespace in affected documentation. Local revalidation is pending; no PASS is claimed. Keep the execution gate unset.


## 2026-11-05 — ADR-075 Batch 2D developer validation report (BLOCKED; FIX COMMITTED, REVALIDATION PENDING)

- Developer pulled `main` and reported checkout `72daecb4958c278fb1b047dbb78b6ced530dc7d8`.
- The focused Batch 2D command ran 70 tests and failed with 4 errors. All four errors share one root cause: `ProcessManager._purge_terminal_results_locked()` calls `time.monotonic()`, but `backend/agent/process_manager.py` did not import `time`. The failing cases were physical TTL purge, request-scoped result retention/cleanup, per-stream truncation, and default no-retention behavior.
- Source correction: add the missing standard-library `time` import. This is a direct runtime fix; no process execution policy, allowlist, capture opt-in, retention limits, or evidence contract is changed.
- Focused tests, compileall, diff-check and full Backend discovery must be rerun on the corrected commit. No PASS is claimed. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.


## 2026-11-07 — ADR-075 Batch 2G local validation (DEVELOPER-REPORTED; DOCUMENTATION CHECK NEEDS RERUN)

- Developer-reported focused command from backend/: `python -m unittest tests.test_computer_use_outcome_verification tests.test_computer_use_execution_use_case tests.test_computer_use_execution_orchestration tests.test_computer_use_approval_store tests.test_computer_use_evidence_contract tests.test_computer_use_capability_registry -v` — **72 tests in 2.096s, OK**.
- Developer-reported `python -m compileall agent api tests` completed successfully.
- Developer-reported full Backend discovery: **2,525 tests in 13.565s — OK (skipped=11)**.
- The reported `git diff 5a657d80ac97e3b201cae127a59442e29f46a0ed..HEAD --check` identified trailing whitespace in lines 3–6 of `docs/protocols/COMPUTER_USE_ACTION_OUTCOME_VERIFICATION.md`. The whitespace was removed on main in follow-up commit `e32f02ebc844a680d716772fc62d9fc90dfabf63`; rerun the same diff-check locally after pulling that commit.
- The developer did not include `git rev-parse HEAD` with the original test run; the exact source SHA used for the focused/full suites and compileall is therefore unknown and is not inferred from the later documentation-only commits. The developer subsequently pulled `main` through `44ecb5dc1ec8a68d70542a8d266dd388d53dcfaf` and reported that `git diff 5a657d80ac97e3b201cae127a59442e29f46a0ed..HEAD --check` completed with no output. This closes the documentation whitespace check on that checkout. All local evidence is developer-reported and was not independently executed in this environment.
- **Status: BACKEND IMPLEMENTATION + FOCUSED/FULL BACKEND + COMPILE + DIFF-CHECK PASS (DEVELOPER-REPORTED).** This closes Batch 2G's Backend implementation/local validation scope only; it does not establish live macOS/TCC acceptance or ADR-073 E2E acceptance. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

## 2026-11-07 — ADR-075 Batch 2H TCC preflight implementation (LOCAL REPOSITORY VALIDATION PENDING)

- Added `backend/agent/computer_use/macos_tcc_preflight.swift`: reports Accessibility trust for the Swift helper process, PID/executable path, and parent process metadata. It does not inspect or modify TCC databases. Prompting is opt-in only through the explicit `--request-accessibility` argument.
- Added `backend/agent/computer_use/macos_tcc_preflight.py`: fixed Swift executable path, argument-vector execution with `shell=False`, 15-second timeout, 16 KiB output bound, exact schema/process identity validation, and explicit `automation_status=not_checked`.
- Added `backend/tests/test_macos_tcc_preflight.py` with coverage for default no-prompt behavior, explicit prompt binding, non-macOS rejection, schema and process identity validation, helper failure and timeout.
- Source commits: `4271cdb1b9f90ea10d0beac11c6c0274eb73e513` (Swift helper), `8435846404180ca4d9cf12d673b2e741d78ad648` and `54052b171baff94923d3bfb39fce2e74a99c07c7` (Python wrapper/strict schema), `4b3a4bb2ce88adc3764c2e0936baeba10b79bdaf` and `4b4829911cfb6f56cbe5c55203477f219b2df7ea` (tests), `a18f582b6efcc425435cd917d487ffa1d2dfcc38` (acceptance runbook), `93dbc7016b35528948f568e49fc19070da64676f` (contract), `16a5a5100a4c83783259bc34b180ba21fde656b1` (ADR status).
- Developer command still required from `backend/`: `python -m unittest tests.test_macos_tcc_preflight -v`; then `python -m compileall agent api tests`, `/usr/bin/swift -typecheck agent/computer_use/macos_tcc_preflight.swift`, and `git diff --check`.
- Tool-sandbox isolated check: `python -m py_compile` on copied Python module/test source succeeded; isolated copied harness ran **9 tests, OK** (including strict boolean schema-version rejection). This is not the repository test invocation, does not type-check Swift, and does not establish macOS/TCC or ADR-073 E2E acceptance.
- TCC interpretation: Accessibility status is for the helper process only; parent metadata is diagnostic, not proof of macOS responsible-code identity. Apple Events is intentionally not probed. Verify the actual prompt and responsible app in System Settings.
- No Action policy, execution path, bundle identifier, entitlement, TCC database, feature flag or execution gate was changed. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve `backend/data/`.
- **Status: Batch 2H PARTIAL / IN PROGRESS; local repository validation and live macOS/ADR-073 acceptance pending.**

## 2026-11-07 — ADR-075 Batch 2H Swift TCC helper compile failure and source correction (DEVELOPER-REPORTED FAILURE; RETEST PENDING)

- Developer-reported local commands at checkout `0fcd9ef10f4a9608954e52cf54df79f8c272e030`: `python -m unittest tests.test_macos_tcc_preflight -v` — **9 tests OK**; `python -m compileall agent api tests` — completed successfully; `git diff 248e0368847de5f712d85451dc0ddd9fd4298252..HEAD --check` — no output.
- Developer-reported `swiftc -typecheck` and direct `swift` execution both failed because `NSRunningApplication` was not in scope and `PROC_PIDPATHINFO_MAXSIZE` is an unavailable C macro in Swift.
- Corrected `backend/agent/computer_use/macos_tcc_preflight.swift`: imported AppKit for `NSRunningApplication`; replaced the unavailable macro with a fixed 4,096-byte buffer for `proc_pidpath`. Source fix commit: `9f0fb750dbb35922e1db66d66d91116a5f13549e`.
- Updated runbook/contract with direct Swift checks. Required developer retest on the updated main checkout: `/usr/bin/swiftc -typecheck agent/computer_use/macos_tcc_preflight.swift`, then `/usr/bin/swift agent/computer_use/macos_tcc_preflight.swift`, then `python -m agent.computer_use.macos_tcc_preflight`.
- **No PASS is claimed for the Swift fix yet.** Live Accessibility/Automation TCC and ADR-073 E2E acceptance remain open. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve `backend/data/`.

## 2026-11-07 — ADR-075 Batch 2H Swift preflight build and invocation PASS (DEVELOPER-REPORTED)

- Developer pulled main from 0fcd9ef10f4a9608954e52cf54df79f8c272e030 to 80f283fda75940afe8fc1c71d78dccf0f4a8e062 (fast-forward).
- /usr/bin/swiftc -typecheck agent/computer_use/macos_tcc_preflight.swift — exit 0; no diagnostics.
- /usr/bin/swift agent/computer_use/macos_tcc_preflight.swift — exit 0; valid schema-v1 JSON. Reported accessibility_trusted=false, prompt_requested=false, automation_status=not_checked; helper PID/path and parent metadata were present.
- python -m agent.computer_use.macos_tcc_preflight — exit 0; wrapper accepted the result and emitted expected validated JSON. It also reported accessibility_trusted=false, prompt_requested=false, automation_status=not_checked.
- Interpretation: Swift type-check, direct helper invocation, and Python wrapper invocation are PASS based on developer-reported local evidence. Accessibility is not currently trusted for the helper; this no-prompt diagnostic did not request permission. automation_status=not_checked is intentional and is not evidence of Automation permission.
- Next explicit opt-in diagnostic, only when the developer intends macOS to display the Accessibility prompt: python -m agent.computer_use.macos_tcc_preflight --request-accessibility. Review the responsible application shown by macOS; grant only if the identity is expected. Then rerun the default no-prompt command to record resulting trust state.
- Live responsible-process/TCC verification, actual Automation operation, real approved action/approval E2E, and ADR-073 acceptance remain OPEN. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset; preserve backend/data/.

## 2026-11-07 — ADR-075 Batch 2H Accessibility helper trust prompt PASS (DEVELOPER-REPORTED; RESPONSIBLE-APP ACCEPTANCE OPEN)

- Developer-reported first invocation of `python -m agent.computer_use.macos_tcc_preflight --request-accessibility` returned `accessibility_trusted=false`, `prompt_requested=true`, `automation_status=not_checked`.
- Developer-reported second explicit invocation returned `accessibility_trusted=true`, `prompt_requested=true`; a subsequent default no-prompt invocation returned `accessibility_trusted=true`, `prompt_requested=false`. All invocations emitted schema-valid wrapper JSON and exited without reported errors.
- This is evidence that the Swift helper process reports Accessibility trust after the interactive request. It does not establish which responsible application macOS attributed the permission to: the diagnostic reports parent process path as the Python 3.14 `Python.app`, `parent_bundle_identifier=null`, and helper path/process as `swift-frontend`. Parent metadata is diagnostic only, not responsible-code proof.
- `automation_status=not_checked` on every run. No Apple Events/Automation permission or actual target-specific System Events interaction has been tested.
- Next acceptance step: launch the actual MyAgent macOS Debug app and source Backend using the documented procedure; inspect its bundle identifier, TeamIdentifier, designated requirement and entitlements; perform a harmless explicitly approved launch/focus operation against a test application and observe the exact macOS TCC prompt/attributed responsible app. Do not infer packaged-app consent from this helper-only result.
- Batch 2H and ADR-073 E2E remain OPEN. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve `backend/data/`.

## 2026-11-08 — ADR-075 Batch 2H explicit Automation permission probe (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added a native MyAgent-only MethodChannel operation invoked exclusively by the Settings button. It executes one fixed, read-only Apple Event: ask System Events for its application name. No user/provider-supplied script, target, or event data is accepted; no shell/osascript process is spawned.
- Native results are constrained to authorized (exact System Events response), denied (Apple Event not permitted, -1743), unavailable (target resolution/launch errors -600/-10814), or error. Flutter validates the result schema and renders the status. It does not claim authorization based on entitlement or a passive check.
- Added Flutter service tests for authorized, denied, malformed responses. Source and docs are committed directly to main; repository-local Dart tests/analyzer, macOS Swift build, live Automation prompt/decision and TCC responsible-process attribution have not yet been run for this change.
- Batch scope: native Apple Events probe + Flutter permission UI/service + focused service tests + TCC runbook/context. Source commits: `87431b6df5209de24ad7599dd38185838d29ffe6`, `e6dfb20895a774b2fa559c9c8c37c681978c8434`, `294688b170f3fae522e72bc86d0aac7610d0d211`, `5a1d02031cc255c0a928d2a74b5d5dd7151fa49e`, `b7febc43e1c387194299ef42c1390e7c713873fa`, and `eb7278858451fcb5261b24de354b40b4ab93ac26`. Acceptance requires the developer to pull main, run focused Flutter tests/analyzer, launch cd desktop && flutter run -d macos, click Request Automation access, and report the exact native result and whether MyAgent appears under Privacy & Security → Automation.
- No change to Backend action dispatch, approvals, ActionExecutor, ActionValidator, or feature gates. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset; preserve backend/data/. Batch 2H and ADR-073 E2E remain OPEN.


## 2026-11-09 — Computer Use admitted-request restart recovery correction (LOCAL VALIDATION PENDING)

- Developer-reported post-pull focused Backend run: 145 tests, one failure in `test_restart_recovers_admitted_request_and_execution_as_non_replayable`; `recover_interrupted_requests()` returned 0 instead of 1. Developer-reported `python -m compileall agent api tests` completed successfully. No test PASS is inferred from this run.
- Root cause: the durable Computer Use admission fence is persisted while the parent request remains in `awaiting_computer_use`. Startup recovery previously considered only `queued` and `running`, so it left a request with `computer_use_execution_admitted=true` resumable even though the corresponding approval claim is recovered as `unknown` and must never be replayed.
- Updated `RequestStateManager.recover_interrupted_requests()` to fail closed only for `awaiting_computer_use` requests whose durable admission fence is exactly `true`. Idle awaiting sessions (missing/false fence) remain resumable. Added a persistence regression test covering both cases. The admitted request is marked failed; the approval store's independent recovery keeps the claimed action unknown/non-replayable.
- Source commits: `8016c42d6bcbd4296913c04ddf89e83ae4653295`; regression-test commit: `c244406314c742f4591dc87d99719c000a367d02`. Documentation is being synchronized on `main`.
- Required local retest from `backend/`: `python -m unittest tests.test_request_state_persistence tests.test_computer_use_execution_use_case -v`; then rerun the prior integrated 145-test command, `python -m compileall agent api tests`, and `git diff --check`. Exact post-fix local evidence is pending; no PASS is claimed. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve all local `backend/data/` artifacts.


## 2026-11-09 — Computer Use admitted-request recovery validation

- Evidence classification: **developer-reported local validation** (captured from the developer's terminal output; not executed by the assistant).
- Tested source checkout: `e9b0ac6e8e36965a84c7d7bcc9170e95be74c20c` (pulled from `origin/main` immediately before the run).
- Focused command: `python -m unittest tests.test_request_state_persistence tests.test_computer_use_execution_use_case -v` — **35 tests, OK**.
- Integrated command: `python -m unittest tests.test_request_state_persistence tests.test_native_inference_api tests.test_computer_use_approval_api tests.test_computer_use_approval_store tests.test_computer_use_execution_use_case tests.test_agent_container_computer_use_composition -v` — **146 tests, OK**.
- `python -m compileall agent api tests` — completed successfully (all listed packages compiled).
- `git diff --check` — completed with no output/errors.
- Regression specifically confirmed: `test_restart_recovers_admitted_request_and_execution_as_non_replayable` passed. The separate persistence regression `test_restart_recovers_only_admitted_computer_use_sessions` also passed.
- Scope: restart recovery for durably admitted Computer Use requests; idle `awaiting_computer_use` sessions remain resumable, while admitted interrupted sessions fail closed and are not replayed.
- Status: **PASS for the reported local Backend validation scope**. This does not constitute full Backend-suite or macOS end-to-end acceptance. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.


## 2026-11-09 — Full Backend regression follow-up: approval projection and payload fixture

- Evidence classification: **developer-reported local validation before correction**. At checkout `c58aaf5673a7807947402acf3b9d2baec74ec21e`, `python -m unittest discover -s tests -v` ran **2,548 tests, 2 failures, 11 skipped**. `python -m compileall agent api tests` completed successfully and `git diff --check` reported no errors.
- Failure 1, `test_approved_proposal_can_be_claimed_only_once`: the approval store's public projection exposed the internal `execution_id`. The claim result already returns this ID directly to the trusted execution caller; ordinary `get()`/conversation-list projections must not expose it. Updated `_public()` to omit both `idempotency_key` and `execution_id`, preserving the one-time claim result contract.
- Failure 2, `test_approved_payload_uses_canonical_action_path_and_remains_unverified`: its injected parent-request fixture reported `running`, but the current execution lifecycle requires `awaiting_computer_use` before admission. Updated the fixture to the active Computer Use session state; production admission checks remain unchanged.
- Source commit: `dbe94e98238dcada7d77c23833605931da9dded0`. Fixture commit: `d20b0c7141f772ba85f6b316cea7c7ab11505ad3`.
- Required retest: run the two focused modules first, then the full Backend discovery suite, compileall and diff-check on the corrected checkout. **Post-fix local validation is pending; no PASS is claimed for either corrected test or the full Backend suite.** Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve all local `backend/data/` artifacts.

## 2026-11-09 — Full Backend regression suite PASS after approval projection and fixture corrections

- **Batch scope:** ADR-075 Backend regression validation after the approval-store public projection correction and canonical payload parent-request fixture alignment. No production policy, action allowlist, execution gate, or runtime behavior was changed in this validation batch.
- **Dependencies / acceptance:** corrected source and regression fixtures already committed on `main`; local Backend virtual environment; acceptance requires full unittest discovery, successful bytecode compilation and clean Git whitespace validation.
- **Files under test:** Backend source and tests at the developer's local checkout. This documentation-only record changes no implementation files.
- **Developer-reported full suite:** from `backend/`, `python -m unittest discover -s tests -v` — **2,557 tests in 13.522s; OK (skipped=11)**; zero failures/errors.
- **Earlier focused evidence on the same correction sequence:** `python -m unittest tests.test_macos_computer_use_adapter -v` — 48 tests OK; integrated observation registry / Accessibility observer / macOS adapter / approval store / approval API command — 143 tests OK (skipped=1).
- **Static / repository checks:** from `backend/`, `python -m compileall -q .` completed without output/errors; after returning to repository root, `git diff --check` completed without output/errors.
- **Tested source SHA:** not included in the developer's full-suite terminal output; the exact checkout SHA used for the 2,557-test run is therefore **not independently established** and is not inferred. The documentation baseline immediately before this record was `2e5bf19180dc930b8e3174fb3916b8ddce210276`.
- **Evidence provenance:** developer-reported local terminal output; tests and commands were not executed by the documentation agent.
- **Status:** **PASS — full Backend regression suite and reported compile/diff checks.** This does not establish live macOS TCC acceptance, approved UI action E2E, or ADR-073/ADR-075 overall acceptance. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; keep `RUN_PROCESS` disabled; preserve all local `backend/data/` artifacts.



## 2026-11-09 — Approval API execution capability projection regression (USER-REPORTED FAIL; SOURCE CORRECTED; RETEST PENDING)

- **Batch scope:** align API regression expectations and contract wording with the macOS default-on platform execution gate. No action allowlist, approval, request lifecycle, identity, intent-binding or execution-admission behavior was changed.
- **Dependencies:** prior macOS default-on execution gate implementation on `main`; local Backend virtual environment.
- **Files changed:** `backend/api/computer_use_approvals.py`, `backend/tests/test_computer_use_approval_api.py`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, `docs/00_PROJECT_CONTEXT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, `docs/protocols/COMPUTER_USE_CHAT_INTEGRATION_CONTRACT.md`, `docs/history/CHANGELOG.md`, and this validation log.
- **Acceptance:** `execution_enabled` consistently denotes the composed platform/runtime gate; API tests distinguish this global capability from an individual request's cancelled/approved state and from the returned execution result.
- **Developer-reported pre-fix command:** `python -m unittest discover -s tests -p '*computer_use*.py' -v` — 406 tests, 3 failures, 1 skipped. All three failures asserted `execution_enabled=False` in API cases although the macOS composed gate is now true.
- **Corrections:** changed those three stale assertions to true, renamed the test cases to state the independent semantics, and corrected the execute endpoint docstring. Production behavior is unchanged by this batch.
- **Source commits:** API wording `51c1c14126ed4b7f411e2bf9a994e7ba3bfec220`; regression tests `45119e6e04f839a68c8c94bb27669f8cacc967ce`.
- **Validation:** corrected local focused API suite, integrated Computer Use discovery, compileall and diff-check are **NOT RUN / PENDING**. No PASS is claimed.
- **Status:** SOURCE UPDATED; LOCAL VALIDATION PENDING. Preserve all local `backend/data/` artifacts.


## 2026-11-09 — B1B trusted identity and Operation API foundation

- **Scope:** Backend Workspace identity persistence, effective ComputerUsePolicy fingerprint, Operation create/list/get/decision API foundation and pending Operation cancellation on idle session completion.
- **Source:** `backend/agent/workspace.py`, `backend/agent/computer_use/models.py`, `backend/agent/computer_use/engine.py`, `backend/agent/computer_use/approval_store.py`, `backend/api/computer_use_approvals.py`.
- **Tests added:** `backend/tests/test_workspace_manager_defaults.py` (Workspace identity restart/selection persistence); `backend/tests/test_computer_use_policy_fingerprint.py` (determinism and field sensitivity).
- **Execution:** tests and validation commands NOT RUN by standing user instruction. No PASS/FAIL evidence is asserted.
- **Unfinished:** Operation Action-ledger admission API and atomic Operation-level request/cancellation fence remain outside this source slice.
- **Status:** SOURCE UPDATED — LOCAL VALIDATION PENDING; B1B PARTIAL. Execution gate unchanged.


## 2026-11-09 — B1B durable Action ledger and Request admission fence

- **Source update:** added sequential durable Operation Action ledger admission, digest/idempotency/scope/count/deadline checks, trusted outcome recording, restart-to-unknown recovery, and RequestStateManager operation-bound cancellation fencing.
- **Tests added:** `backend/tests/test_computer_use_operation_store.py` and `backend/tests/test_request_state_persistence.py`.
- **Execution:** tests and validation commands NOT RUN under the standing instruction. No PASS/FAIL evidence is asserted.
- **Known incomplete integration:** no public HTTP Action-admission route until a shared Backend ActionProtocol/ComputerUsePolicy/fresh-target descriptor builder exists; executor outcome persistence and Operation terminal finalization remain open.
- **Status:** SOURCE UPDATED — LOCAL VALIDATION PENDING; B1B PARTIAL. Execution gate unchanged.


## 2026-11-09 — B1B Operation terminal-success attestation

- **Source update:** added internal terminal-success finalization with exact Operation success-condition attestation, verified Action-ledger prerequisite, durable evidence binding and immutable/idempotent terminal handling.
- **Tests added:** `backend/tests/test_computer_use_operation_store.py` covers incomplete conditions, absent/unverified Action outcomes, durable attestation, idempotent retry, conflicting attestation and post-terminal admission.
- **Execution:** tests and validation commands NOT RUN under the standing instruction. No PASS/FAIL evidence is asserted.
- **Known integration gap:** the method is deliberately not exposed over HTTP. A trusted local Operation-level verifier and executor integration must supply the evidence reference and complete condition attestation.
- **Status:** SOURCE UPDATED — LOCAL VALIDATION PENDING; B1B PARTIAL. Execution Gate unchanged.


## 2026-11-10 — Operation terminal verification focused validation report

- Developer-reported: terminal verification 9/9, Action admission 7/7 and container composition 15/15 passed; Operation store 15/16 passed with one fixture error because its successful Action outcome omitted the now-required durable `evidence_id`.
- Developer-reported: `python -m compileall -q agent core tests` completed without reported errors.
- `git diff ... --check` found trailing whitespace in three documentation files; corrected in this source update.
- The shell was already in `backend/`, so the extra `cd backend` failed; the test commands continued from the current directory. Local generated `backend/data/` artifacts were observed and intentionally not modified.
- Status: focused validation partial; rerun the Operation store suite and diff check after pulling the fixture/documentation correction. No full-suite or live macOS/TCC validation is claimed.

## 2026-11-11 — Running-application diagnostic truncation observability (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Live developer report: 36 applications, 3 window titles, `status=truncated`. The previous helper emitted only the status and did not identify the cause; the count ceilings (100 applications / 100 titles) were not reached by the returned payload.
- Source audit identified the helper's truncation branches: global deadline, application/window count ceilings, missing application identity, non-`noValue` AXWindows errors, and the 60 KiB JSON ceiling. The live result alone cannot distinguish which branch fired.
- Added a closed, bounded `truncation_reasons` vocabulary to the Swift helper, strict Python/Backend validation and diagnostic digest, and Desktop display labels. AX messaging timeouts now use the remaining global deadline before each relevant AX query.
- No screenshots, OCR, AppleScript/System Events, CoreGraphics fallback, app activation/input, provider egress, persistence, Product Evidence, Action catalogue, Execution Gate, or `backend/data/` changes.
- New focused tests are authored but not yet locally run. Live re-run is required to establish the actual cause on this Mac.

## 2026-11-10 — ADR-076 deadline regression fixture correction (SOURCE CORRECTED / LOCAL RETEST PENDING)

- Developer-reported focused run at source commit `47809725929533b26cb4034e755ba766dbcd80b9`: 49 tests, 1 error. The deadline regression fixture retrieved the Operation through the public `get_operation()` projection and then passed that projection to the internal `_write_operation()` persistence method.
- Root cause: `get_operation()` intentionally omits the internal `idempotency_key`; the persistence validator correctly rejects that incomplete public projection with `Operation record fields are invalid`. This was a test-fixture boundary error, not a deadline timestamp or runtime dispatch failure.
- Correction: the regression fixture now loads the complete durable record through the store's internal `_read_operation()` before changing its timestamp and persisting it. Production validation and public projection contracts are unchanged.
- Required local retest from `backend/`: rerun the same six-module unittest command recorded for ADR-076 Batch 1, then `python -m compileall -q agent api core tests main.py` and `git diff --check`. Validation after this correction is pending; no PASS is claimed. Preserve `backend/data/`.


## 2026-11-10 — ADR-076 Batch 1 focused local validation (DEVELOPER-REPORTED PASS)

- **Tested source checkout:** `0f5130ca9c56ea458b8fa69a20589849aadd5b48` (developer-confirmed exact `git rev-parse HEAD`; matches the then-current `main` commit).
- **Focused Backend tests:** from `backend/`, `python -m unittest tests.test_computer_use_operation_action_execution tests.test_computer_use_operation_store tests.test_computer_use_operation_api tests.test_computer_use_operation_terminal_verification tests.test_request_state_recovery tests.test_main_lifespan_recovery -v` — **49 tests, all passed** (`Ran 49 tests in 0.129s; OK`).
- **Static validation:** `python -m compileall -q agent api core tests main.py` completed without reported errors.
- **Repository whitespace validation:** `git diff --check` completed without reported errors.
- **Evidence provenance:** developer-provided terminal output and explicit confirmation that all commands ran on the exact source checkout above. The assistant did not execute these local macOS commands.
- **Status:** **PASS for the six focused Backend test modules, compileall and diff-check on the tested commit.** This is not a full Backend-suite or live macOS end-to-end acceptance claim. Other ADR-076 Batch 1 requirements and subsequent batches remain open.
- **Safety:** no changes to `backend/data/`; no process-wide Execution Gate was introduced.


## 2026-11-12 — ADR-076 Desktop Operation lifecycle API client (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Source commit: `389009d322b6c5f044faf0df7f8dc82b61190f69`; implementation commit: `389009d322b6c5f044faf0df7f8dc82b61190f69`.
- Added `desktop/lib/services/computer_use_operation_service.dart` with create, list, get, decide, admitAction, executeAction and finalize methods over the existing local-authenticated Backend API.
- Added `desktop/test/computer_use_operation_service_test.dart`: eight mocked HTTP tests cover all lifecycle endpoints, local bearer auth, conversation scoping, request bodies, invalid identities/digests/decisions, Backend-declared failures and malformed list responses.
- **Validation not run by assistant:** Flutter tests, Dart formatting and Flutter analyzer must be run locally by the developer. No PASS is claimed.
- **Scope:** Desktop transport layer only. Conversation UI orchestration is still pending; no native dispatch is implemented in Desktop. Backend remains authoritative for policy, canonicalization, durable Action admission and terminal verification.
- **Safety:** no process-wide Execution Gate, new Action type, TCC change, or `backend/data/` modification.


## 2026-11-10 — ADR-076 Desktop Operation lifecycle client local validation PASS

- **Evidence classification:** developer-reported local validation, supplied directly from the macOS terminal.
- **Validated source baseline:** `b2eb69e7199f56bf505dce32eb1f5b8a6d3572d4` (latest `main` at the time of validation, containing the Operation lifecycle service, test fixes and analyzer brace fixes).
- **Commands, run from `desktop/`:**
  ```bash
  flutter test test/computer_use_operation_service_test.dart

  flutter analyze \
    lib/services/computer_use_operation_service.dart \
    test/computer_use_operation_service_test.dart
  ```
- **Results:** Flutter tests — **8/8 PASS** (`All tests passed!`); Flutter analyzer — **No issues found!** for both targeted files.
- **Formatting:** `dart format` had previously been run locally on the two files; this entry does not claim an independent format-check command result.
- **Scope:** validates the Desktop Operation lifecycle transport and its eight mocked HTTP tests only. It does not validate conversation UI/orchestration, native dispatch, macOS/TCC behavior, or end-to-end Computer Use acceptance.
- **Provenance:** the commands and outputs above were reported by the developer; they were not executed by the documentation agent.
- **Safety:** no Backend runtime change; no process-wide Execution Gate; `backend/data/` untouched.



## 2026-11-10 — ADR-076 Desktop Operation card and approval UI (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source implementation commit: `8e2c15896a79fb908075c218e41f0652de0bc4ba`.
- Changed Desktop files: `desktop/lib/main.dart`, `desktop/lib/services/native_inference_service.dart`, `desktop/lib/widgets/conversation_timeline.dart`, `desktop/test/native_inference_service_test.dart`, `desktop/test/widgets/conversation_timeline_test.dart`.
- Added strict extraction for the `computer_use_operation` envelope and wired launch/focus-only Operation creation to the existing authenticated Backend client.
- Conversation Timeline now reloads and renders Backend Operations with one Approve/Reject surface per Operation; the exact Backend approval ID and Operation digest are forwarded unchanged.
- Widget tests cover one approval surface for an Operation containing multiple Action types and removal of decision controls after approval. Parser tests cover plain/fenced Operation JSON and malformed envelopes. Existing service tests cover Operation API create/list/get/decision contracts.
- **NOT RUN LOCALLY:** `dart format`, focused Flutter tests and `flutter analyze`. No PASS is claimed. Developer commands:
  ```bash
  dart format \
    lib/main.dart \
    lib/services/native_inference_service.dart \
    lib/widgets/conversation_timeline.dart \
    test/native_inference_service_test.dart \
    test/widgets/conversation_timeline_test.dart

  flutter test test/native_inference_service_test.dart
  flutter test test/widgets/conversation_timeline_test.dart
  flutter test test/computer_use_operation_service_test.dart

  flutter analyze \
    lib/main.dart \
    lib/services/native_inference_service.dart \
    lib/widgets/conversation_timeline.dart \
    test/native_inference_service_test.dart \
    test/widgets/conversation_timeline_test.dart
  ```
- Scope is Operation proposal/create/list/decision presentation only. It does not implement Operation Action admission/execution UI or prove native macOS/TCC/E2E acceptance.
- No process-wide Execution Gate, Backend runtime, Action catalogue, TCC or `backend/data/` change.



## 2026-11-10 — ADR-076 Desktop Operation Card and single approval surface (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- **Validated checkout:** `313b9ac7b9da62713bd3506cbf3361970e54ba3d`; the developer subsequently confirmed this exact value with `git rev-parse HEAD`.
- **Formatting:** from `desktop/`, `dart format` was run over `lib/main.dart`, `lib/services/native_inference_service.dart`, `lib/widgets/conversation_timeline.dart`, `test/native_inference_service_test.dart` and `test/widgets/conversation_timeline_test.dart`. The developer reported all five files formatted/changed.
- **Focused Flutter tests:** `native_inference_service_test.dart` — **43/43 PASS**; `widgets/conversation_timeline_test.dart` — **11/11 PASS** after adding `ensureVisible` + `pumpAndSettle` before tapping the approval control; `computer_use_operation_service_test.dart` — **8/8 PASS**. Total: **62/62 focused tests PASS**.
- **Analyzer:** `flutter analyze` over the five changed source/test files completed with **0 errors and 3 info-level lints**: two `use_null_aware_elements` findings at lines 232–233 and one `prefer_interpolation_to_compose_strings` finding at line 1157 in `native_inference_service.dart`. Comparison with the implementation baseline `8e2c15896a79fb908075c218e41f0652de0bc4ba` showed that this file is byte-identical to the current version; these three findings are pre-existing, not introduced by this batch.
- **Whitespace validation:** `git diff --check` completed with no reported output. The developer ran this from `desktop/` after confirming the checkout SHA above.
- **Evidence provenance:** all local commands and test results were run/reported by the developer on macOS. They were not executed by the assistant.
- **Acceptance scope:** PASS for the focused Desktop Operation lifecycle client, Operation proposal parsing, conversation approval-card widget and single-approval-surface regression tests. This is not full Flutter-suite, Backend-suite, native macOS/TCC, OS-dispatch or end-to-end Computer Use acceptance. Operation Action admission/execution UI and later lifecycle integration remain outside this batch.
- **Safety:** no process-wide Execution Gate was introduced. No claim is made that approving an Operation dispatches an OS Action.


## 2026-11-11 — ADR-076 Batch 2 Dual Observation Runtime (FOCUSED LOCAL TEST VALIDATION PASS; DEVELOPER-REPORTED)

- **Validated checkout:** `f4c46f7d3166ac2d9004d595fb61b41c7aa65926` (the developer confirmed this HEAD before running the focused suites; both test commands ran in that checkout).
- **Backend command** (from `backend/`):
  ```bash
  python -m unittest \
    tests.test_computer_use_visual_evidence_store \
    tests.test_computer_use_dual_observation_runtime \
    tests.test_computer_use_operation_store \
    tests.test_computer_use_operation_api \
    tests.test_task_api_cancellation \
    -v
  ```
  **40 tests PASS**, 0 failures/errors; reported runtime `0.090s`, final result `OK`.
- **Flutter command** (from `desktop/`):
  ```bash
  flutter test \
    test/computer_use_operation_service_test.dart \
    test/services/computer_use_operation_runner_test.dart \
    test/services/macos_visual_capture_service_test.dart \
    test/widgets/conversation_timeline_test.dart
  ```
  **35 tests PASS**; Flutter output: `+35: All tests passed!`.
- **Combined focused result:** **75/75 tests PASS** across the five Backend modules and four Flutter suites. The initial Backend invocation used `backend.tests.*` while already inside `backend/` and failed module import; the corrected `tests.*` invocation above ran the actual tests successfully.
- **Coverage represented:** bounded/in-memory Visual Evidence storage and PNG validation; independent AX/visual modality lifecycle, deadline and cancellation; Backend-bound explicit consent/digest checks; API result isolation and image-byte non-disclosure; cancellation cleanup; Desktop consent/runner/transport/native-channel contract and timeline regressions.
- **Evidence provenance:** commands and outputs were supplied by the developer from the local Mac terminal. The assistant did not execute these local tests.
- **Acceptance boundary:** focused local test validation PASS only. No full Backend/Flutter suite, formatter, analyzer, compile/build, live ScreenCaptureKit capture, actual responsible-client Screen Recording TCC attribution, or end-to-end Computer Use run is evidenced here. **Live macOS/TCC and E2E acceptance remain OPEN.**
- **Safety:** no `backend/data/` artifacts were cleaned, reset, staged or modified by this documentation update; no runtime source or test source was changed.


## 2026-11-11 — ADR-076 Batch 4 Native Input focused local validation PASS (DEVELOPER-REPORTED)

- **Validated source baseline:** `4b7cefb947d4bb8b02e634d4e7dc9bdfc3261e29` on `main`; the developer confirmed the local checkout HEAD and `origin/main` matched this commit before validation.
- **Swift command** (repository root):
  ```bash
  swiftc -typecheck backend/agent/computer_use/macos_native_input.swift
  ```
  **Result:** exited successfully with no diagnostics.
- **Python command** (repository root):
  ```bash
  pytest -q backend/tests/test_computer_use_macos_native_input.py
  ```
  **Result:** **14 passed in 0.06s**, zero failures/errors.
- The 14-test focused suite covers the fixed semantic/visual/key command contract, strict bounds and validation, target revalidation/no-dispatch rejection, helper response failures, ProcessManager cancellation/timeout and platform constraints. It includes the added regression that visual click dispatch passes the resolved process PID to the Swift `postClick` call.
- **Evidence provenance:** both commands and terminal outputs were supplied by the developer from the local Mac. The assistant did not execute local tests or compilation.
- **Acceptance boundary:** Batch 4 focused adapter validation PASS. This does not establish real CGEvent dispatch, Accessibility/Post Event TCC attribution, live window/AX behavior, UI side-effect verification, Action catalogue integration or full Computer Use E2E. Actual macOS/TCC and product E2E remain open for Batch 7. Batch 5 owns catalogue/policy/verifier integration; Batch 4 remains deliberately disconnected from production Operation/Chat execution.
- No formatter, analyzer, broader compile/build or live native dispatch was run. No `backend/data/` files were changed.


## 2026-11-11 — ADR-076 Batch 5 extensible durable Action runtime (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- **Validated source baseline:** `232a12d168c9ff83ed397018ef4f5ac5da211ba7`; the developer previously confirmed this exact local HEAD with `git rev-parse HEAD`. The working-tree report showed no diffs in the Batch 5 source/test files under investigation; unrelated modified and untracked `backend/data/` runtime artifacts were present and were preserved.
- **Focused command** (repository root):
  ```bash
  pytest -q backend/tests/test_computer_use_action_descriptor_catalogue.py backend/tests/test_computer_use_action_descriptor_builder.py backend/tests/test_computer_use_operation_action_runtime.py backend/tests/test_computer_use_operation_action_execution.py backend/tests/test_computer_use_outcome_verification.py
  ```
  **Final result:** **57 passed, 23 subtests passed in 0.18s**, zero failures/errors.
- The unavailable-verifier regression was also run independently with `pytest -vv -s backend/tests/test_computer_use_operation_action_execution.py::OperationActionExecutionTests::test_unavailable_independent_verifier_marks_unknown_without_retry` and passed (**1 passed in 0.06s**).
- **Triage history:** an earlier grouped run on the same reported HEAD produced 56 passed, 23 subtests passed and one failure in the unavailable-verifier regression. The isolated rerun passed, then the complete five-file command was rerun and passed 57 tests. The transient failure was not reproduced; no additional source edit was made after commit `232a12d` for this rerun.
- **Coverage represented:** descriptor catalogue and builder contracts, spec-driven runtime registration/resolution, durable Action execution, unknown outcome/no-retry behavior when the independent verifier is unavailable, and independent postcondition verification.
- **Evidence provenance:** commands and terminal outputs were supplied by the developer from the local Mac. The assistant did not execute these local tests.
- **Acceptance boundary:** Batch 5 focused Backend contract/runtime validation PASS. This does not establish live native input dispatch, real macOS TCC attribution, UI side-effect verification, full Computer Use E2E, or Batch 7 acceptance. The default production catalogue remains limited to the already-reviewed Launch/Focus Actions; no new Action, including CLICK/PRESS_KEY/TYPE_TEXT, was enabled. Native Input remains disconnected from durable Operation execution.
- **Safety:** no `backend/data/` files were changed, staged, cleaned, restored or committed. No formatter, analyzer, compile/build, full Backend suite or live macOS/TCC validation is claimed.


## 2026-11-11 — ADR-076 Batch 6 Session Orchestrator focused local validation PASS (DEVELOPER-REPORTED)

- **Validated source checkout:** `e636babb4d8192730db8a0b7403769b8ecd01abe` on `main`; the developer ran `git fetch origin` and confirmed local HEAD and `origin/main` matched this exact SHA before validation. The working tree contained unrelated modified/untracked `backend/data/` runtime artifacts; these were preserved.
- **Backend command** (repository root):
  ```bash
  pytest -q backend/tests/test_computer_use_action_descriptor_catalogue.py backend/tests/test_computer_use_application_intent.py backend/tests/test_computer_use_action_descriptor_builder.py backend/tests/test_computer_use_operation_action_admission.py backend/tests/test_computer_use_operation_store.py backend/tests/test_computer_use_operation_api.py backend/tests/test_computer_use_operation_action_runtime.py backend/tests/test_computer_use_operation_action_execution.py backend/tests/test_computer_use_outcome_verification.py backend/tests/test_computer_use_operation_terminal_verification.py
  ```
  **Result:** `131 passed, 48 subtests passed in 0.73s`; zero failures.
- **Flutter command** (from `desktop/`):
  ```bash
  flutter test test/services/computer_use_operation_runner_test.dart test/widgets/conversation_timeline_test.dart test/computer_use_operation_service_test.dart
  ```
  **Result:** **32 tests passed**, Flutter reported `All tests passed!`.
- **Coverage represented:** trusted catalogue dependency metadata validation; explicit compound application intent; atomic Focus-before-Launch rejection when Launch is in scope; verified Launch prerequisite/evidence before Focus; Focus-only compatibility; durable Operation store/API/runtime/execution/outcome regressions; Desktop sequential runner, timeline and Operation-service regressions.
- **Evidence provenance:** exact commands and terminal outputs were supplied by the developer from the local Mac. The assistant did not execute tests.
- **Acceptance boundary:** **PASS for focused Batch 6 Backend and Desktop orchestration validation only.** No full Backend or Flutter suite, formatter, analyzer, compile/build, real CGEvent/native dispatch, macOS TCC attribution, live UI side-effect verification or end-to-end Computer Use run is evidenced here. Those remain Batch 7 acceptance gates.
- **Safety:** no `backend/data/` artifacts were modified, staged, restored, cleaned or committed. Documentation-only update; no runtime source/test source changed in this commit.


## 2026-11-12 — ADR-076 Batch 7 scope approval (NO VALIDATION RUN)

- Product Owner explicitly approved Batch 7 scope for CLICK, PRESS_KEY and TYPE_TEXT. The scope, dependencies, mandatory sensitive-field restrictions, security invariants and acceptance criteria are recorded in ADR-076 Amendment D.
- This commit is documentation-only. No production source or test source changed; no tests, formatter, analyzer, compile, build, smoke check or live macOS/TCC validation was run. There is no validation PASS to report.
- Source implementation remains NOT STARTED. Preserve backend/data/.


## 2026-11-12 — Batch 7 native TYPE_TEXT primitive source (NO VALIDATION RUN)

- Source commits: `196c0e59449f8115e6c069b99aec5ae23f7d53ec` (Swift/Quartz semantic Unicode primitive, Python adapter and focused test source); `aca162bab52a9c55c111a91b2f2b317a1885104e` (fail-closed trusted approved-text resolver seam and regression source).
- No tests, formatter, analyzer, compile, build, smoke check or live macOS/TCC validation was run, in accordance with the project workflow during implementation. No PASS claim.
- The native text resolver has no production composition; native input is not connected to Durable Operation/ActionExecutor, no Action catalogue expansion or independent Action verifier exists. All Batch 7 acceptance remains open. Preserve `backend/data/`.


## 2026-11-11 — ADR-076 Batch 7 TYPE_TEXT Operation integration and independent verifier (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- **Developer-run command** (from `backend/`):
  ```bash
  pytest -q tests/test_computer_use_outcome_verification.py tests/test_macos_computer_use_verification.py tests/test_computer_use_action_integration.py tests/test_computer_use_operation_action_execution.py
  ```
  Result: **47 passed in 0.25s**, zero failures.
- **Evidence provenance:** the complete terminal output was supplied by the developer from the local Mac. The assistant did not execute the tests. The output did not include `git rev-parse HEAD`; therefore the exact tested checkout SHA is **not independently confirmed**. The source commit published immediately before this run was `03938a6250bba3aaeac5cead0d58f1a39aab6201`.
- **Covered boundary:** approved-text Operation resolver and content-preview flow regressions already in the focused modules; TYPE_TEXT native ActionExecutor routing and trusted-context receipt validation; Operation Action execution context propagation; independent TYPE_TEXT verifier request validation, baseline freshness/identity, changed-process/truncated-readback fail-closed behavior, exact fresh AX value hash/length comparison and hash-only evidence.
- **Regression corrections before this passing run:** `03938a6250bba3aaeac5cead0d58f1a39aab6201` imports `Mapping` for the strict native dispatch receipt contract and corrects the snapshot test token fixture to a valid 43-character opaque reference. The preceding developer run reported 44 passed / 3 failed; the corrected focused rerun reported 47 passed.
- **Acceptance boundary:** PASS for these four focused Backend modules only. This does not establish actual Quartz/CGEvent dispatch, real UI side effects, CLICK or PRESS_KEY independent verifiers, TCC responsible-process attribution, cancellation under live dispatch, Desktop E2E, or full Backend acceptance. The default durable Action catalogue remains unchanged; CLICK, PRESS_KEY and TYPE_TEXT are not enabled.
- **Security:** approved text is sourced from the trusted Operation context, reduced to SHA-256 and UTF-8 byte length for verification; baseline readback prevents claiming success when the exact value pre-existed; evidence contains hashes/lengths, not plaintext. No `backend/data/` change.
- **Checkout identity follow-up:** capture `git rev-parse HEAD` with the next developer validation output so the evidence can be tied to an exact source baseline.

---



## 2026-11-11 — ADR-076 Batch 7 Native Input adapter/receipt focused validation (DEVELOPER-REPORTED PASS)

- **Tested checkout:** `d59defd7b6acbd704cfd751e0676e1dcc3770c65`. The developer supplied `git rev-parse HEAD` and it exactly matched this commit.
- **Command** (from `backend/`):
  ```bash
  pytest -q tests/test_computer_use_macos_native_input.py
  ```
- **Result:** **23 passed, 7 subtests passed in 0.11s**, zero failures.
- **Evidence provenance:** terminal output and checkout SHA were supplied by the developer. The assistant did not execute tests or other validation commands.
- **Covered boundary:** focused Python Native Input adapter contract, semantic receipt target-locator handoff, and associated TYPE_TEXT safety/AX revalidation regression fixtures.
- **Acceptance boundary:** PASS for this focused Native Input test module only. This is not evidence of real Quartz/CGEvent delivery or UI side effects, TCC responsible-process attribution, durable CLICK/PRESS_KEY Action execution, independent CLICK/PRESS_KEY postcondition verifiers, live cancellation/deadline behavior, Desktop E2E, full Backend validation or overall Batch 7 acceptance.
- **Security/status:** no Action catalogue entry was enabled; CLICK, PRESS_KEY and TYPE_TEXT remain unavailable in the default durable catalogue. No `backend/data/` changes. Batch 7 remains open.

## 2026-11-12 — ADR-076 Batch 7 Desktop interaction orchestration (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Validated source checkout: `941af91b8e88fb0af905e3669a4f532befb06ace` on `main`. The developer fetched and fast-forward checked out this exact HEAD before running the focused Flutter tests.
- Developer-run command from `desktop/`: `flutter test test/native_inference_service_test.dart test/services/computer_use_operation_runner_test.dart`.
- Result: **60 tests passed**; Flutter reported `All tests passed!`.
- Covered Desktop scope: bounded semantic target-resolution prompt construction and strict response parsing; AX observation sanitization; Local-provider/model identity binding; Operation Runner support for semantic CLICK, Tab-only PRESS_KEY and sole-action TYPE_TEXT; target/action parameter binding against Backend admission receipts; fail-closed behavior for malformed, changed or mismatched target data.
- Evidence provenance: command and terminal output were supplied by the developer from the local Mac. The assistant did not execute tests. No test duration was included in the supplied output.
- Acceptance boundary: this is focused Desktop unit-test evidence only. The Backend durable Action catalogue remains closed to CLICK, PRESS_KEY and TYPE_TEXT (Launch/Focus remain the only enabled entries); therefore this Desktop integration seam does not itself make those Actions executable. Live Quartz/CGEvent effects, macOS TCC attribution, live cancellation/deadline, packaged-app behavior and full Desktop/macOS E2E remain unvalidated. Batch 7 remains incomplete.
- No formatter, analyzer, compile, build, smoke test or additional validation was run. This evidence does not imply full-suite acceptance. Preserve all local `backend/data/` artifacts.


## 2026-11-12 — ADR-076 Batch 7 native-input runtime composition and payload-resource restart regression (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Validated local checkout: 25a4b8e64eee90e52be59bc7e2c7a4963d13a59d. The developer supplied the exact local git rev-parse HEAD after fast-forward synchronization; the focused test run followed on that checkout without an intervening repository change.
- Command (from repository root):
  pytest -q backend/tests/test_computer_use_operation_action_runtime.py backend/tests/test_computer_use_operation_action_execution.py backend/tests/test_agent_container_computer_use_composition.py
- Result: 38 passed, 5 subtests passed in 0.25s, zero failures.
- Coverage: native-input capability/risk composition into the trusted Operation runtime; Engine policy remains independently authoritative; Operation Action execution integration; AgentContainer native-input dependency composition and payload-resource lifecycle/restart regression, including reuse of the trusted OperationTargetResolver.
- Regression correction: the restart test now asserts the adapter's actual private dependency slot, _resolver, matching MacOSNativeInputAdapter.__init__. This was a test assertion correction; production source was unchanged by the final fix commit 25a4b8e64eee90e52be59bc7e2c7a4963d13a59d.
- Evidence provenance: complete command output and checkout SHA were supplied by the developer. The assistant did not execute tests or other validation.
- Acceptance boundary: PASS for these three named Backend modules only. This does not validate live Quartz/CGEvent effects, actual UI side effects, macOS TCC responsible-process attribution, live cancellation/deadline behavior, packaged-app behavior, Desktop/macOS E2E, the full Backend suite or overall Batch 7 acceptance.
- Runtime/action status: the production default durable Action catalogue remains Launch/Focus only. CLICK, PRESS_KEY and TYPE_TEXT remain unavailable through the default catalogue; candidate capability composition does not override Engine policy or enable dispatch. No backend/data files were changed.
- No formatter, analyzer, compile, build, smoke test or additional validation was run. Documentation synchronization is a separate docs-only commit; no tests are run for that documentation commit.
- Status: focused runtime/composition regression validation PASS; ADR-076 Batch 7 remains OPEN.


## 2026-11-12 — ADR-076 Batch 7 durable native-input/verifier integration (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- **Validated checkout:** `01a94ce9c6f443e882db63b09b53f8400020fc80` was reported by the developer via `git rev-parse HEAD` immediately before the validation command. No separate post-run SHA was supplied.
- **Command** (from repository root):
  ```bash
  pytest -q \
    backend/tests/test_computer_use_action_descriptor_builder.py \
    backend/tests/test_computer_use_operation_action_admission.py \
    backend/tests/test_computer_use_operation_action_execution.py \
    backend/tests/test_computer_use_action_integration.py
  ```
- **Result:** `59 passed in 0.23s`; zero failures reported.
- **Coverage represented:** native-input capability/risk descriptor composition; durable Operation admission; Operation Action execution, dispatch-uncertainty recovery and request-fence behavior; Computer Use Action executor integration and related regressions.
- **Evidence provenance:** the command and complete terminal result were supplied by the developer from the local Mac. The assistant did not execute tests or other validation.
- **Acceptance boundary:** PASS for these four named Backend modules only. This is not full Backend/Flutter validation and does not prove live Quartz/CGEvent delivery or UI side effects, macOS TCC responsible-process attribution, live cancellation/deadline behavior, packaged-app behavior, Desktop/macOS E2E or overall Batch 7 acceptance.
- **Action/security status:** the production default durable Action catalogue remains Launch/Focus only. CLICK, PRESS_KEY and TYPE_TEXT remain disabled; runtime capability composition does not grant Engine policy authorization. No `backend/data/` changes.
- **Additional validation:** no formatter, analyzer, compile, build, smoke test or other validation command was run. The subsequent documentation-only synchronization was not tested.
- **Status:** focused four-module Backend regression validation PASS; ADR-076 Batch 7 remains OPEN.


## 2026-11-12 — ADR-076 Batch 7 successful-helper malformed-receipt regression (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- **Validated checkout:** `04baedb302526b30c40de0dc4c845350f13594b1`, confirmed by the developer after fast-forward synchronization and before the test run.
- **Command** (from repository root):
  ```bash
  pytest -q backend/tests/test_computer_use_macos_native_input.py
  ```
- **Result:** `30 passed, 7 subtests passed in 0.08s`; zero failures reported.
- **Coverage represented:** Native Input adapter contract/regressions, including the new case where the helper reports `success=True` but `stdout=None`. The adapter now raises `NativeInputDispatchUnknown` for this unusable receipt because successful helper completion does not establish that native dispatch did not occur. The malformed JSON receipt test also asserts the precise exception type.
- **Evidence provenance:** command output and exact checkout SHA were supplied by the developer from the local Mac. The assistant did not execute tests or other validation.
- **Acceptance boundary:** PASS for this one focused Backend module only. This does not validate live Quartz/CGEvent delivery or UI effects, macOS TCC responsible-process attribution, live cancellation/deadline behavior, packaged-app behavior, Desktop/macOS E2E, the full Backend suite or overall Batch 7 acceptance.
- **Action/security status:** default durable Action catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled. No `backend/data/` changes.
- **Additional validation:** no formatter, analyzer, compile, build, smoke test or other validation command was run. This subsequent documentation-only commit is not tested.
- **Status:** focused Native Input regression validation PASS; ADR-076 Batch 7 remains OPEN.


## 2026-11-12 — ADR-076 Batch 7 cancellation, helper-deadline and Operation-scope regression validation (FOCUSED BACKEND PASS; DEVELOPER-REPORTED)

- **Validated checkout:** `87093266442336c7de321c90e35d01cd0c3f80d3`. The developer confirmed this exact local HEAD after fast-forward synchronization immediately before running the command; no repository changes were reported between synchronization and validation.
- **Command** (from repository root):
  ```bash
  pytest -q \
    backend/tests/test_process_manager.py \
    backend/tests/test_request_worker.py \
    backend/tests/test_request_state_persistence.py \
    backend/tests/test_computer_use_macos_native_input.py \
    backend/tests/test_computer_use_operation_action_execution.py
  ```
- **Result:** **95 passed, 7 subtests passed in 2.94s**; zero failures.
- **Coverage represented:** request-scoped cancellation tombstone/process-spawn race and deadline-before-spawn behavior; RequestWorker synchronous cancellation latch idempotence; cancellation while a durable Operation Action is admitted without dropping its Action fence; refusal to release a cancelled Operation scope; native helper pre-start versus post-start cancellation classification; Operation deadline and cancellation rechecks after target revalidation and immediately before dispatch; Swift helper deadline guards before native event posting.
- **Regression history:** the preceding run on source commit `f837fa1196049880d31cdda0a8aa2a2ff098f094` reported 93 passed and two failures (duplicate cancellation latch and cancelled Operation scope release). Source/test correction commit `87093266442336c7de321c90e35d01cd0c3f80d3` addressed both; the complete five-module command above then passed.
- **Evidence provenance:** the developer supplied the full local Mac terminal output and the synchronized checkout SHA. The assistant did not execute tests or any other validation.
- **Acceptance boundary:** PASS for these five focused Backend modules only. This does **not** establish live Quartz/CGEvent delivery or UI side effects, real macOS TCC responsible-process attribution, live cancellation/deadline behavior against actual native dispatch, packaged-app behavior, Desktop/macOS E2E, full Backend suite health or overall Batch 7 acceptance.
- **Action/security status:** the production default durable Action catalogue remains Launch/Focus only. CLICK, PRESS_KEY and TYPE_TEXT remain disabled. No `backend/data/` files were changed.
- **Additional validation:** no formatter, analyzer, compile, build, smoke test, full-suite run or live macOS/TCC scenario was executed or evidenced. This subsequent documentation-only commit is not tested.
- **Status:** focused cancellation/deadline/native-input Backend regression validation PASS; ADR-076 Batch 7 remains OPEN.


## 2026-11-12 — ADR-076 Batch 7 candidate-only Visual CLICK AX binding regression validation (FOCUSED BACKEND PASS; DEVELOPER-REPORTED)

- **Source implementation commit:** `f69b7bd1308986b9de760019d989fa025dcb70b0`.
- **Test-only correction commit:** `a719858316eb0ae26cab535fc770d143f76a61c6`. The cancellation regression fixture now uses a trusted Launch request rather than an untrusted CLICK-shaped SimpleNamespace. Production source was unchanged by this correction.
- **Developer-run command** (repository root):
  ```bash
  pytest -q backend/tests/test_computer_use_operation_target_resolution.py backend/tests/test_computer_use_macos_native_input.py backend/tests/test_computer_use_action_descriptor_catalogue.py backend/tests/test_computer_use_action_descriptor_builder.py backend/tests/test_computer_use_action_integration.py backend/tests/test_computer_use_operation_action_runtime.py backend/tests/test_computer_use_operation_action_execution.py backend/tests/test_macos_computer_use_verification.py
  ```
- **Result:** **139 passed, 38 subtests passed in 0.33s**; zero failures.
- **Regression history:** the first run reported 138 passed and one failure in `test_action_executor_carries_exact_request_id_into_managed_os_process`. Traceback showed the fixture omitted `trusted_context`, so Executor rejected it before entering the Engine. The fixture was aligned with the trusted request boundary while retaining the test's request-ID propagation and managed-process cancellation assertion. The complete eight-module command was then rerun and passed.
- **Coverage represented:** visual evidence/AX target resolution and uniqueness; native visual dispatch and receipt classification; candidate descriptor/catalogue constraints; native capability requirements; Action routing/runtime binding; independent AX checkbox-toggle verification; request-id propagation into managed ProcessManager cancellation.
- **Evidence provenance:** the developer supplied the complete terminal output and confirmed successful fast-forward pull of the correction commit before rerunning. The assistant did not execute tests or other validation. The terminal output did not separately report `git rev-parse HEAD` after the test command; no post-run SHA is inferred.
- **Acceptance boundary:** PASS for the eight named focused Backend modules only. It does not prove live Quartz/CGEvent delivery/UI side effects, macOS TCC responsible-process attribution, live cancellation/deadline against real dispatch, packaged-app behavior, Desktop/macOS E2E, full Backend suite health or overall ADR-076 Batch 7 acceptance.
- **Known blocker:** visual pixel-to-screen mapping uses the current CGWindow frame at dispatch; capture-time frame geometry is not yet stored/bound. Window movement/resizing between capture and dispatch can shift the mapped pixel. Visual CLICK remains candidate-only and disabled pending geometry binding/revalidation and remaining acceptance evidence.
- **Action/security status:** default durable Action catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled. No process-wide gate or `backend/data/` changes.
- **Additional validation:** no formatter, analyzer, compile, build, smoke test, live macOS/TCC scenario or other validation was run. The following documentation-only commit is not tested.
- **Status:** focused Visual CLICK regression validation PASS; ADR-076 Batch 7 remains OPEN.

## 2026-11-13 — ADR-079 Batch 2 Local Ollama Vision final image-egress revalidation (FOCUSED BACKEND PASS; DEVELOPER-REPORTED)

- **Source checkout validated:** `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81` on `main`. The developer supplied the fast-forward from `08dfb483dc2b967d2f68e4d6922775a544041af2` to this exact HEAD immediately before the successful rerun. No non-runtime source changes were reported between synchronization and the tests.
- **Source implementation commit:** `08dfb483dc2b967d2f68e4d6922775a544041af2`. It adds Local Ollama Operation/request/deadline/consent/evidence scope validation before evidence access and a second authorization callback after the model capability probe, immediately before the image-bearing `/api/generate` POST. The Ollama adapter rejects image inference without this callback and invokes it after confirming the model's Vision capability. Regression coverage includes expired Operation rejection, cancellation at the final dispatch boundary, missing callback rejection and callback failure before image POST.
- **Test correction commit:** `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`. The first run on the source commit exposed an incorrect test expectation: when RequestState is already cancelled, final scope revalidation rejects before a second visual metadata read. The test now asserts exactly one metadata read; production code was not changed by this correction.
- **Developer-run commands** (repository root), executed separately:
  - `pytest -q backend/tests/test_native_inference_api.py` — **45 passed, 18 subtests passed in 1.31s**.
  - `pytest -q backend/tests/test_ollama_inference.py` — **7 passed, 3 subtests passed in 0.11s**.
- **Result:** both focused modules passed on the synchronized checkout; zero failures in the final runs.
- **Evidence provenance:** the developer supplied the fast-forward output, exact `git rev-parse HEAD`, branch status, and complete terminal outputs for both successful commands. The assistant did not execute tests.
- **Acceptance boundary:** PASS for these two named Backend regression modules only. This validates Local Ollama image-egress authorization callback wiring and focused lifecycle/cancellation regressions. It does not prove live Ollama transport or actual image delivery, macOS Screen Recording TCC attribution, capture UX, remote API image disclosure, Desktop/macOS E2E, full Backend suite health, or overall ADR-079 acceptance. ADR-079 remains implementation-in-progress; no production Action is enabled by this increment.
- **Runtime artifacts:** the developer's pre-existing modified/untracked `backend/data/` files remained present after fast-forward. They were not modified by this work and must be preserved.
- No formatter, analyzer, compile, build, smoke test, full-suite run or live macOS/TCC scenario was executed or evidenced. This documentation-only synchronization is not tested.


## 2026-11-13 — ADR-079 Batch 3 Desktop one-shot visual acquisition ledger (FOCUSED FLUTTER TEST PASS; DEVELOPER-REPORTED)

- **Source checkout validated:** `01be8d329ea62c0d97d9387b130f7c937a00d61a` on `main`. The developer supplied the fast-forward output, exact `git rev-parse HEAD`, and clean branch synchronization status immediately before the focused test. Existing modified/untracked `backend/data/` artifacts were separately listed and remain intentionally preserved.
- **Source commits:** `e88ab8faa454940c18c323848a8762d27273d8f2` adds `ComputerUseVisualCaptureLedger`; `408427f5d9db6de126ec2a90ad8b089810c58eac` adds direct tests; `7f6937b9d617beb22e155f91fea522f627394bcc` integrates the ledger into Desktop Operation observation and semantic-target resolution; `01be8d329ea62c0d97d9387b130f7c937a00d61a` corrects the test fixture's opaque Operation ID.
- **Developer-run command** (from `desktop/`):
  ```bash
  flutter test test/services/computer_use_visual_capture_ledger_test.dart
  ```
- **Result:** **5 tests passed**; zero failures reported.
- **Coverage represented:** one capture attempt per Operation, evidence-reference binding to an attempt, rejection of a second distinct reference, rejection of evidence without an attempt, terminal cleanup and malformed Operation ID rejection. Desktop integration now reuses the Operation-owned opaque evidence reference and does not initiate a second native capture in the final observation path. The semantic target-resolution path checks the Operation deadline before starting its capture attempt.
- **Evidence provenance:** the developer supplied the complete fast-forward/HEAD/status output and Flutter test result. The assistant did not execute tests or other validation.
- **Acceptance boundary:** PASS for the named Flutter unit-test module only. This does not validate live ScreenCaptureKit acquisition, actual macOS Screen Recording TCC attribution, capture cancellation during native work, packaged-app identity, end-to-end Desktop observe/act/verify, remote API visual disclosure, live Local Ollama image delivery or overall ADR-079 acceptance.
- **Security/action status:** the ledger stores only an opaque Backend evidence reference, not image bytes. No production Action catalogue entry was enabled or expanded. Preserve all `backend/data/` artifacts.
- No formatter, analyzer, full Flutter suite, Backend suite, build, smoke test or live macOS/TCC scenario was executed or evidenced. The following documentation-only synchronization is not tested.

## 2026-11-14 — ADR-080 CU-A client-asserted Session completion rejection (FOCUSED BACKEND PASS; DEVELOPER-REPORTED)

- **Source checkout:** 50ee7ea1ab15c7edb1ce053da0a627e3274efd1c on main. Source implementation commit: b7288ac232fac26a8de6b9ee80bd895765fbb7ab; regression test commit: 50ee7ea1ab15c7edb1ce053da0a627e3274efd1c.
- **Change:** POST /api/v1/computer-use/sessions/{request_id}/complete now rejects a Desktop/client completion assertion with trusted_completion_evidence_required after Request/Conversation correlation. It no longer terminalizes the Request or cancels approvals/Operations or clears request-scoped observation/visual Evidence.
- **Developer-run command:** pytest -q backend/tests/test_computer_use_operation_api.py — **23 passed, 6 subtests passed in 0.56s**.
- **Evidence provenance:** the developer supplied the complete terminal output. The assistant did not execute tests. No full Backend suite, formatter, type check, build, Flutter test or live Desktop/macOS validation is claimed.
- **Acceptance boundary:** PASS for the named API regression module only. This proves the unauthorised client-assertion path is fail-closed and non-mutating under the tested conditions. It does not implement Backend-owned Task completion attestation, prove successful Session completion, validate Desktop caller behavior after the rejection, or establish overall CU-A/ADR-080 acceptance. Completion attestation and distinct cancellation/rejection lifecycle handling remain open.
- **Documentation-only synchronization:** this follow-up documentation commit is not tested. Preserve all local backend/data/ and data/ runtime artifacts.

## 2026-11-14 — ADR-080 CU-A Desktop-triggered Backend Task completion (SOURCE + REGRESSION TEST COMMITTED; BACKEND VALIDATION PENDING)

- Replaced the reject-only Session completion route with a local-authenticated verification trigger. The route now validates the awaiting_computer_use parent Request and exact Request/Conversation/Session binding, runs TaskCompletionFinalizer.prepare in a worker thread, and only after a prepared immutable attestation calls RequestStateManager.set_response(..., completion_prepared=True) so the existing cancellation-serialized commit performs SessionCompleted and Request completion.
- Unverified/missing postconditions or failed capture/verification return task_completion_unverified without terminalizing the Request. A non-awaiting Request or mismatched Session is rejected before evidence capture. No client Evidence reference is accepted.
- Source commits: 70dcf98d2cb347244a02005cc4717a3828884151, 294c93e047f8c4a386390d739ccbe04647aad97c; regression test commits: aa348239c702c11eca36690f80619ee96f9d8142, a0fbd3df52f2169f29099a4dede0861f2e928790.
- Added API regressions for successful Backend-prepared handoff, unverified Evidence preserving the open Request, rejection of non-awaiting parent Requests, and Request/Session Conversation mismatch before capture.
- Validation pending: run the focused Backend command listed in the current handoff. No Backend PASS, compileall, formatter, or full-suite result is claimed for this source batch.
- Acceptance boundary: this implements the Backend trigger-to-finalizer handoff only. It does not prove a live macOS Accessibility capture, actual postcondition success, TCC responsible-process attribution, Desktop/macOS E2E, or overall CU-A acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.
- Separate Desktop evidence: on the last locally synchronized checkout 33809152decc010d46632a1c0d1e2abe6635c140, developer-reported flutter test test/native_inference_service_test.dart returned 47 passed and dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart reported 3 files, 0 changed. The shell was already in desktop/; the attempted cd desktop failed harmlessly before both commands ran. This validates the Desktop lifecycle call-site test module and formatting only, not the new Backend endpoint.
- Evidence provenance: the developer supplied the terminal output; the assistant did not execute local tests. Preserve all local backend/data/ and data/ artifacts.

- Completion response hardening: Backend now re-reads the persisted RequestState after the serialized setter and returns success only when the durable status is completed; this prevents a failed Session commit that terminalizes the Request as failed from being reported as success. Source commit: 7a0190f83432722489a123607a24e9853a89dfb3; regression commit: a44901990c0b091159a19f14c48dc2b4fe0ee9fb. Validation remains pending.

## 2026-11-14 — ADR-080 CU-A Desktop-triggered Backend Task completion verification (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Exact developer-confirmed local checkout: `b36ec43bafe97c3ba8d7023c80c7c5f42a69f69a` on `main`. Developer-reported focused Backend validation: **95 passed, 15 subtests passed in 1.11s** across the nine completion API/finalizer/evidence/lifecycle modules. Command: `pytest -q backend/tests/test_computer_use_operation_api.py backend/tests/test_task_completion_finalizer.py backend/tests/test_task_postcondition_evidence_capture.py backend/tests/test_task_postcondition_verifier.py backend/tests/test_task_completion_evidence_store.py backend/tests/test_task_completion_attestation_store.py backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_computer_use_session_store.py backend/tests/test_request_worker_task_completion_preparation.py`. Also, `python -m compileall -q backend/agent/computer_use backend/api backend/core backend/tests` completed without reported errors. Evidence provenance: local Mac terminal output supplied by the developer; the assistant did not execute these checks. Full Backend suite, live macOS/TCC and Desktop/macOS E2E were not run. CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local runtime artifacts.
- Focused result has zero reported failures. This validates only the named focused regression modules and Python bytecode compilation; it does not establish live Accessibility capture, actual postcondition success, TCC responsible-process attribution, packaged-app behavior or overall ADR-080 acceptance.
- This documentation-only synchronization is not tested.

---



## 2026-11-15 — ADR-080 macOS capture registry termination build failure and correction

- **Developer-reported command:** `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS'` (run from `desktop/`).
- **Result:** FAIL during Swift compilation of `AppDelegate.swift`: `OperationVisualCaptureTaskRegistry` had no member `values` and no member `removeAll`. Xcode reported testing cancelled because the build failed. The XCTest suite did not execute; this is not a test assertion failure.
- **Cause:** AppDelegate termination cleanup retained dictionary-specific access after the task dictionary was encapsulated by `OperationVisualCaptureTaskRegistry`.
- **Correction:** source commit `b649978059b775598888f6f8a0d8521de7ddd9ac` adds `cancelAll()`, which cancels registered Tasks while retaining reservations until each Task's `defer` calls `finish`.
- **Evidence provenance:** complete compiler diagnostics supplied by the developer. The assistant did not run Xcode or XCTest.
- **Status:** macOS build/XCTest retest PENDING. No native PASS. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 macOS Runner XCTest validation PASS (DEVELOPER-REPORTED)

- **Developer-run validation:** the macOS Runner Xcode test target completed successfully. The supplied output shows the `RunnerTests` suite started and all **10 reported test cases passed**, including `testCancelledVisualCaptureRemainsReservedUntilTaskFinishes()`.
- **Result:** Xcode reported `** TEST SUCCEEDED **`; no compile failure or cancelled test session occurred in this run.
- **Command previously provided for this retest** (from `desktop/`):
  ```bash
  xcodebuild test \
    -project macos/Runner.xcodeproj \
    -scheme Runner \
    -destination 'platform=macOS'
  ```
- **Evidence provenance:** complete terminal result supplied by the developer. The output did not include `git rev-parse HEAD`; therefore this entry does not claim an independently confirmed local checkout SHA. The assistant did not run Xcode or XCTest.
- **Validated boundary:** macOS Runner build and the 10 reported XCTest cases PASS for the developer's local run. This does not establish Debug Runner launch, live ScreenCaptureKit capture, macOS TCC responsible-process attribution, packaged-app behavior, Desktop/macOS E2E or overall ADR-080 acceptance.
- **Status:** the previous Runner test-target compile blocker is no longer present in this successful run. CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve all local runtime artifacts. This documentation-only synchronization was not tested.


## 2026-11-15 — ADR-080 Debug Runner launch failure and lifecycle correction (LOCAL RETEST PENDING)

- Developer supplied a Debug Runner launch log. The Runner reached Flutter VM startup, then raised NSInvalidArgumentException: -[desktop.AppDelegate applicationDidFinishLaunching:]: unrecognized selector sent to instance. The Swift stack entered the AppDelegate override; the override's only behavior was calling super.applicationDidFinishLaunching(notification).
- The same launch reported local_client_auth_unavailable. Current Debug contract requires a 64-character lowercase-hex MYAGENT_LOCAL_CLIENT_TOKEN in both the separately launched Backend and the Xcode-launched Runner process.
- Source correction: removed the redundant applicationDidFinishLaunching override from desktop/macos/Runner/AppDelegate.swift; no startup behavior depended on its body. Documented the shared Debug token setup in docs/desktop/BACKEND_SUPERVISOR.md.
- The repeated com.apple.linkd.autoShortcut Code 4097 diagnostics are not identified as the fatal exception in the supplied log. The primary crash was the AppDelegate selector exception.
- Validation: source/docs committed only. No Xcode build, Runner launch, Backend launch or ScreenCaptureKit/TCC test was run by the assistant. Await developer retest; do not claim runtime PASS. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 macOS Debug Runner startup smoke test (DEVELOPER-REPORTED)

- The developer confirmed that, after starting the source-checkout Backend with a locally generated `MYAGENT_LOCAL_CLIENT_TOKEN` and configuring the same value in the Xcode Runner Run environment, the Debug application launched successfully.
- The developer confirmed that the application displayed its main screen and that the UI was interactive.
- The Backend terminal reported successful application startup and Uvicorn listening on `http://127.0.0.1:8765`.
- **Validated boundary:** initial local Backend startup plus Debug Runner launch/main-screen/interactivity smoke test. This does not validate authenticated Computer Use requests, live ScreenCaptureKit capture, TCC responsible-process attribution, native Action execution, packaged-app behavior, or Desktop/macOS E2E acceptance.
- **Evidence provenance:** developer-reported terminal output and direct confirmation in conversation. The assistant did not execute the application or tests; no exact local checkout SHA was supplied with this smoke-test result.
- The token value was exposed in conversation. Do not reuse it; rotate it before continued testing and keep replacement values out of source control, logs, and chat.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve all local runtime artifacts. This documentation-only synchronization was not tested.

## 2026-11-14 — ADR-080 global application inventory terminal Action (LOCAL FLUTTER PASS; DEVELOPER-REPORTED)

- **Exact local checkout:** `53f826e6c266cab62a37b6fa524ed8e305877a02` on `main` (developer supplied `git rev-parse --short HEAD` as `53f826e6c`).
- **Command:** from `desktop/`, `flutter test test/native_inference_service_test.dart`.
- **Result:** **49 tests passed** (`00:00 +49: All tests passed!`).
- **Formatter command:** `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`.
- **Formatter result:** first run formatted two files; developer reran the Flutter test and formatter. Clean rerun reported `Formatted 3 files (0 changed)`. The formatter's local changes to `desktop/lib/main.dart` and `desktop/test/native_inference_service_test.dart` are retained locally and were not included in these documentation commits.
- **macOS execution evidence (developer-supplied screenshot):** `observe_running_applications` returned status `complete`, result code `running_application_inventory_captured_untrusted`, source adapter `macos_accessibility`, completeness `complete`. This establishes that the inventory Action captured a result; its payload remains untrusted local content.
- **Regression addressed:** after a completed global inventory, Desktop previously requested another model continuation, which proposed a `LAUNCH_APPLICATION` Operation for TextEdit and was rejected as `invalid_operation`. Desktop now terminates the flow after this global inventory Action and does not request that follow-up proposal.
- **Scope / status:** focused Desktop regression validation PASS only. This does not establish trusted inventory content, live TCC attribution, full Desktop/macOS E2E, or Backend-owned Task completion acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. Evidence supplied by the developer; the assistant did not execute local tests.

## 2026-11-15 — Named-app UI observation routing (LOCAL FLUTTER PASS; DEVELOPER-REPORTED)

- **Exact local checkout:** `1fb7a330aa6785d0ea93d633fb7208f12926ad48` on `main` (developer supplied full `git rev-parse HEAD`).
- **Command:** from `desktop/`, `flutter test test/native_inference_service_test.dart`.
- **Result:** **49 tests passed** (`00:00 +49: All tests passed!`).
- **Formatter command:** `dart format --set-exit-if-changed lib/services/native_inference_service.dart test/native_inference_service_test.dart`.
- **Result:** first formatter invocation changed the test file; developer reran both test and formatter, with clean result `Formatted 2 files (0 changed)`. Local formatter change to `desktop/test/native_inference_service_test.dart` is retained and is not part of documentation commits.
- **Behavioral attempt:** VS Code read-only UI text request returned raw model-authored `computer_use_complete` JSON claiming completion and repetitive IntelliSense text, but Desktop reported no valid Computer Use proposal/completion and no action. This is a rejected model response, not Backend observation evidence; no UI text result is validated.
- **Scope:** prompt-routing regression validation PASS only. No claim of macOS no-focus UI capture or end-to-end Computer Use acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. Evidence supplied by developer; assistant did not run local tests.


## 2026-11-15 — VS Code observation intent binding (LOCAL BACKEND PASS; DEVELOPER-REPORTED)

- **Failure reproduced by developer:** observe_ui_text proposal targeting com.microsoft.VSCode was rejected with observation_target_does_not_match_explicit_user_intent. No action executed.
- **Correction:** observation intent parsing now recognizes “currently visible UI text”, maps the explicit VS Code bundle ID, and extracts the leading observation directive separately from later safety constraints.
- **Regression coverage:** complete multi-paragraph request parsing, exact bundle acceptance, wrong-bundle rejection, and proposal API admission.
- **Command:** pytest -q backend/tests/test_computer_use_application_intent.py backend/tests/test_computer_use_approval_api.py.
- **Developer-supplied result:** **79 passed, 27 subtests passed in 0.85s**.
- **Evidence scope:** Backend parser and API proposal admission only. No live macOS Observer result, UI text capture, or no-focus capability has been demonstrated. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Live VS Code read-only observation (DEVELOPER-REPORTED)

- **Action:** `observe_ui_text` with `application_id=com.microsoft.VSCode`.
- **Result:** execution succeeded; result code `ui_observation_captured_untrusted`; Backend status `complete`; evidence source `macos.accessibility`; evidence completeness `complete`.
- **Target binding:** evidence target kind `application`, target ID `com.microsoft.VSCode`; a process ID and process-instance ID were returned. Selected window ID/title: `myagent`.
- **Observed content:** text was only `myagent` repeated twice. The returned AX elements were the window, nested groups and three unlabeled buttons; no editor/document text was captured. Traversal completion must not be conflated with complete/meaningful visible-text coverage.
- **Read-only check:** source inspection of `backend/agent/computer_use/macos_accessibility_observer.swift` shows process lookup by exact bundle ID and retrieval of that process's `AXFocusedWindow`; no activation/focus API is used. Returned AX flags are `focused=false`. This is source-level confirmation of the intended no-activation implementation, not a complete OS event audit.
- **Evidence provenance:** developer supplied the live execution output. Observation ref `G9dgaLkOUy7IKtQ_em8nYuk9b9KZU1NItNi9jMVHbOI`; content SHA-256 `f014d7e704c38bccc29fe22182453272a47f9aaa598d0656addf8a0b89a9c37f`. The content is explicitly untrusted; no test command was run for this live observation.
- **Status:** live target-bound observer execution PASS; meaningful/full VS Code UI text extraction NOT ESTABLISHED. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — VS Code AX child traversal failure visibility (DEVELOPER-REPORTED FOCUSED PASS)

- Source commit: a1ac289f1ac857ef3c88f2d51d93b99761947e3e.
- Regression test commit: 31c72a5d59ed3d962958eb10e5e934206384c365.
- Developer-run command from backend/: pytest -q tests/test_macos_accessibility_observer.py.
- Result: 15 passed, 1 skipped in 0.07s.
- Developer-run Swift check from backend/: swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift; command returned to the shell without reported errors.
- Change under test: AXError .noValue is treated as an ordinary leaf; other AXChildren query failures and malformed child values set the observer's truncated flag rather than being silently accepted as leaves.
- Investigation status: the old behavior could silently omit a subtree while reporting complete, but the earlier VS Code observation did not retain per-node AX error codes. Therefore this is a plausible defect addressed in the observer, not proof that it caused the specific sparse VS Code output.
- Safety boundary: no app focus/activation/click/typing or setting mutation was performed. AXEnhancedUserInterface was not enabled.
- Validation scope: focused Python observer tests and Swift type-check only. No live observation rerun, full Backend suite, packaged macOS/TCC, or Desktop/macOS E2E validation is claimed. Next step is the same read-only VS Code observation, checking status and captured content. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 strict read-only observation terminal-action regression (DEVELOPER-REPORTED)

- **Source commits:** `fff12a0b589ec7fbfd33cc0c7ed232170b5dcbf7` (strict read-only prompt classification), `5c970c2acc0690401baedb92ae0991fd3f89b3fb` (Desktop terminal handling), `1b6606651520f10bddb848ba3346322ca773dc28` (regression test).
- **Command (from `desktop/`):** `flutter test test/native_inference_service_test.dart`.
- **Developer-supplied result:** `00:01 +49: All tests passed!`
- **Formatter command:** `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`.
- **Formatter output:** `Formatted lib/main.dart`, `Formatted lib/services/native_inference_service.dart`, `Formatted test/native_inference_service_test.dart`; `Formatted 3 files (3 changed)`.
- **Important sequencing/limitation:** the Flutter tests ran before the formatter modified those files. The test suite has not yet been rerun against the post-format working tree. The formatter output is not a clean no-change check. No exact local checkout SHA was included in the supplied terminal output. Preserve the three local formatter changes; do not overwrite or stage them as part of this docs-only update.
- **Behavioral cause/fix:** Desktop previously resumed model inference after a successful strict read-only `observe_ui_text`; the model re-proposed the same Action, creating a second approval and a second actual observation. The terminal rule now applies only when the original prompt is explicitly strict read-only visible-UI-text observation. Compound launch-and-interact workflows and generic observation continuation remain enabled.
- **Scope:** focused Flutter regression suite PASS at the pre-format state. Post-format test rerun pending. This does not establish full Desktop/macOS E2E, live TCC, complete VS Code editor-text extraction, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Post-format Flutter regression rerun (DEVELOPER-REPORTED PASS)

- After the formatter changed the three specified Desktop files, the developer reran `flutter test test/native_inference_service_test.dart` from `desktop/`.
- Supplied terminal result: `00:00 +49: All tests passed!`
- This closes the previously noted post-format focused Flutter-test rerun. The formatter's three local file changes are preserved. No exact checkout SHA was supplied, and this remains focused unit/regression evidence rather than Desktop/macOS E2E or live VS Code AX-content acceptance.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — macOS Accessibility title-only regression retest (FOCUSED LOCAL PASS; DEVELOPER-REPORTED)

- The developer reran validation after syncing the fixture correction on `main`.
- From `backend/`, `pytest -q tests/test_macos_accessibility_observer.py` — **17 passed, 1 skipped in 0.05s**.
- From `backend/`, `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` returned to the shell without reported errors.
- This confirms the corrected title-only regression fixture and the Swift observer's static type-check at the developer's local checkout. The exact local checkout SHA was not included in the supplied output.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local commands.
- Scope boundary: focused observer tests and Swift type-check only. No live VS Code observation was repeated, so useful editor-text extraction remains unproven. No full Backend suite, packaged macOS/TCC attribution, or Desktop/macOS E2E acceptance is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — VS Code strict read-only observation attempt failed before content capture (DEVELOPER-REPORTED)

- The developer submitted the exact strict read-only request for `com.microsoft.VSCode`. Desktop displayed a Computer Use proposal for `observe_ui_text`, followed by **Execution failed** and **Execution cannot be automatically repeated**.
- No captured UI text, Backend result code, observer status, AX tree, or execution log was included in the supplied output. This is a failed/undetermined execution attempt, not an observation result and not evidence that the app was activated or focused.
- Source inspection: `MacOSComputerAdapter.execute` converts caught Accessibility observer exceptions into an unsuccessful adapter result; `ComputerUseExecutionUseCase` maps an unsuccessful or invalid observation result to `ui_observation_unavailable_or_invalid`. The supplied Desktop card does not expose the underlying exception or this result code, so the specific failure cause cannot be diagnosed from this evidence.
- Do not automatically replay the proposal: the UI explicitly marks execution as non-repeatable, and the durable execution outcome must be treated conservatively. Do not launch, activate, focus, switch windows, or otherwise interact with VS Code to recover.
- Next diagnostic gate: inspect the correlated Backend log/result for the original request and proposal, including the safe failure/result code and observer helper stderr/timeout classification if present. Only after the failure is classified should a new, separately approved read-only observation be considered.
- Scope: no captured content; no claim of observer regression, TCC failure, process identity failure, or VS Code Accessibility failure. CU-A remains PARTIAL; CU-B remains BLOCKED.



## 2026-11-15 — ADR-080 CU-A Desktop completion trigger guard (SOURCE COMMITTED; VALIDATION PENDING)

- Source commits: 32cbca36a2828802c5ce3f91c8eb27fc7f60cc01, c06002213e7d8dbdea9c18551cbef323fd612a08, 6e8dc55c351d8e5999dda0ac7c22bcafae5f0357.
- Regression added: non-completion triggers must return false without issuing any HTTP request. Existing model-completion path test supplies the explicit trigger and verifies Backend's trusted_completion_evidence_required response remains non-completion.
- Command (run from desktop/): flutter test test/native_inference_service_test.dart.
- Command (run from desktop/): dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart.
- Result: NOT RUN BY ASSISTANT; developer local validation required. Status: PENDING. No PASS is claimed.


## 2026-11-15 — ADR-080 CU-A Desktop completion-trigger guard (FOCUSED FLUTTER PASS; FORMAT CLEAN CHECK PENDING)

- Developer ran from `desktop/`: `flutter test test/native_inference_service_test.dart`.
- Supplied result: **50 tests passed** (`00:01 +50: All tests passed!`). This covers the completion Service trigger boundary, including rejection of Operation decision/outcome, Action failure and parent Request terminal triggers without HTTP dispatch.
- The subsequent `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart` reported all three files formatted and **3 changed**. Therefore the formatter modified the local working tree; a clean no-change formatter check has not yet been demonstrated. The test was run before this formatter invocation, so a post-format Flutter rerun is also pending.
- Preserve the three local formatting changes. Do not overwrite them or assume they have been committed to `main`; no local checkout SHA or diff was supplied.
- **Status:** focused pre-format Flutter regression PASS (developer-reported); formatter clean check and post-format test PENDING. This is one CU-A hardening slice only; CU-A remains PARTIAL, CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A Desktop completion-trigger guard (POST-FORMAT VALIDATION PASS; DEVELOPER-REPORTED)

- Developer reran the formatter from `desktop/`: `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart` — **3 files, 0 changed**.
- Developer then reran `flutter test test/native_inference_service_test.dart` against that formatted working tree — **50 tests passed** (`00:00 +50: All tests passed!`).
- Together with the earlier 50-test run, this confirms the focused completion-trigger Service-boundary regression after formatting. Evidence was supplied directly by the developer; no local checkout SHA was included and the assistant did not execute these commands.
- **Status:** focused post-format Flutter regression PASS; formatter clean check PASS. This remains one focused CU-A hardening slice, not full CU-A acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A Provider-interaction recovery deferral (DEVELOPER-REPORTED LOCAL PASS)

- Developer ran from `backend/`: `pytest -q tests/test_session_provider_interaction_correlation.py tests/test_computer_use_session_store.py tests/test_computer_use_task_session_lifecycle.py` — **37 passed** in 0.34s.
- Developer then ran `python -m compileall -q agent/computer_use/session_store.py` — completed without reported error.
- This validates the regression that preserves a Session with a durable Operation proposal and an unfinished Provider interaction across recovery, plus the three named focused Backend suites. It is developer-reported evidence; no local checkout SHA was supplied.
- The compileall command is a syntax/bytecode compilation check, not a runtime or end-to-end validation. No macOS/TCC/live Desktop acceptance is implied.
- **Status:** this recovery hardening slice is locally validated. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 CU-A active Request reconciliation after Operation-scope release (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Production change: `backend/agent/core/request_state.py` now permits an active Request with a released (`None`) Request-side Operation binding to enter the cancellation-serialized reconciliation callback. A different non-empty binding and active Action admission remain rejected.
- Safety boundary: reconciliation remains inside `_computer_use_admission_lock`; the callback is not a generic authorization bypass. `reconcile_terminal_operation_session` validates immutable Request/Session bindings and the exact durable `active_operation_id` before writing `Reconciled` / `OperationVerified`.
- Regression coverage: released-scope active Request recovery; conflicting Operation binding rejection; existing terminal-verification integration test expects Session `feedback` and cleared active Operation.
- Command (run from `backend/`):
  `pytest -q tests/test_computer_use_operation_action_admission.py tests/test_computer_use_operation_terminal_verification.py tests/test_computer_use_task_session_lifecycle.py tests/test_computer_use_session_store.py`
- Result: NOT RUN BY ASSISTANT; developer local validation required. Status: PENDING. `compileall` is supplementary and does not replace pytest.


## 2026-11-15 — ADR-080 CU-A active Request reconciliation after Operation-scope release (FOCUSED LOCAL PASS; DEVELOPER-REPORTED)

- The developer ran the four focused Backend suites from `backend/`:
  `pytest -q tests/test_computer_use_operation_action_admission.py tests/test_computer_use_operation_terminal_verification.py tests/test_computer_use_task_session_lifecycle.py tests/test_computer_use_session_store.py`
- Supplied terminal result: **63 passed in 0.66s**.
- The developer then ran targeted `python -m compileall -q agent/core/request_state.py agent/computer_use/operation_terminal_verification.py agent/computer_use/session_lifecycle.py core/agent_container.py`; it returned to the shell without reported errors.
- Evidence provenance: commands and output were supplied directly by the developer from the local macOS checkout. No exact local checkout SHA was supplied; the assistant did not execute these commands.
- This closes the focused regression validation for released Request-side Operation-scope reconciliation, conflicting-binding rejection, terminal verification and the named lifecycle/store suites. The compileall result is supplementary syntax/bytecode compilation evidence, not runtime or end-to-end validation.
- Scope boundary: this is focused Backend validation only. It does not establish full Backend-suite, live macOS/TCC, Desktop/macOS E2E or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.
- **Status: FOCUSED LOCAL PASS (developer-reported); no broader acceptance is implied.**

## 2026-11-15 — ADR-080 CU-A Task postcondition AX provenance and process-instance binding (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Replaced Task completion postcondition capture through osascript / System Events with the dedicated task_postcondition scope in macos_accessibility_observer.swift, invoked through MacOSAccessibilityObserver and the Backend ProcessManager.
- The helper checks Accessibility trust in its own process context, resolves the exact bundle ID, validates the AX application role, and for application_focused reports false when the target is not frontmost, while requiring a readable AX focused window when it is frontmost. It re-resolves the application after capture and requires unchanged PID and launchDate-derived process-instance identity. No target activation/focus is performed.
- Versioned Task observation evidence (schema_version=1) now carries process_instance_id; Task capture and independent verification reject missing, malformed, wrong-version or PID-mismatched process-instance identity. The evidence source/capability remain macos.accessibility / ui.accessibility, now matching the actual AX helper path.
- Source commits: a6da902751c849a812267c8c412552dc6436ec1e, 3a80209b97a8d287f6da51c607f61b519980c6bf, f7f4e24a4cef4354b15cf37956c71c1fd4b44812, d1bb727f36f0b23781d1d313e69396a176504890, 1c233de5fd6ff2a5196072292c117e7c89e5def1, 5e019bcb1f4d73b73ca5a7e0f73960c1e90d209a, 33811711d41c38a632caf140776eabdeca54c1de, 06ca3f5585cb8ee752bd030cf6adb14b4a088f0b, b2d60900a40b6ce7af9f40ce9de9e32a2fb94f80, 492ade97d377dee8e1ef691e5ae53b3a7b521456, 17d504c4ea7ee65be6d66fbb57aedb5297831799, 8752caca9d0b7cd205dae0005a45bdf10a1c2d46.
- Regression commits: 81316ab9b783644695a5561ed46562b4f1d24a16, 1d382523fe16fae93cd1a6784731e9dcb8db5896, 5329c37b7f2730876b081916d3cde607d0325cae, e8f890a01429a463e07179d8c182155a9838ce4e, c09fda6d403c5991d33e99ed52c49a7748c040b9, 9f4fd144bee2db8782c19f69cda841ee099144fd, 61dc3af37c00e3bd2c3ed0df5c15b9aabaa2b84e, 71fc2ca56678c30b12fd95fed483f6d2b77778a3, 1382764681f25959048acb76e167172e4cba4bc9, 2a647ba8235f03062b026d08a2ff8bfdcbf227cb, 5699089e6f433008a5c29d116c71e71a2e27d2a6, 29b1756eb26b63fcab55ce7ed48be393959e2147 and b7ceaf70dc1762a0967355b41d00c3bbf3514153.
- Required local validation from backend/:
  pytest -q tests/test_macos_accessibility_observer.py tests/test_macos_task_postcondition_capture.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_evidence_store.py tests/test_task_completion_attestation_store.py tests/test_task_completion_finalizer.py tests/test_agent_container_computer_use_composition.py
  swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift
  python -m compileall -q agent/computer_use/macos_accessibility_observer.py agent/computer_use/macos_adapter.py agent/computer_use/task_postcondition_evidence_capture.py agent/computer_use/task_postcondition_verifier.py
  git diff --check
- No tests, Swift type-check, compileall or diff check were run by the assistant. Status: SOURCE + REGRESSION COMMITTED / LOCAL VALIDATION PENDING. Live Debug helper TCC attribution and Desktop/macOS E2E remain separate open gates. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 CU-A Task postcondition evidence provenance and process-instance binding (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Exact developer-synchronized checkout: `77e18d4413eb35c0b87bede4036c16131e81565e` on `main`; the developer supplied `git pull origin main` output showing a fast-forward from `0c8aedd24` to `77e18d441` before running validation.
- From `backend/`, focused command covering Accessibility observer, macOS Task postcondition capture, Task evidence capture/verifier, evidence/attestation stores, finalizer and AgentContainer composition:
  `pytest -q tests/test_macos_accessibility_observer.py tests/test_macos_task_postcondition_capture.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_evidence_store.py tests/test_task_completion_attestation_store.py tests/test_task_completion_finalizer.py tests/test_agent_container_computer_use_composition.py`
- Result: **88 passed, 1 skipped, 19 subtests passed in 0.54s**.
- `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` completed without reported errors.
- Targeted `python -m compileall -q agent/computer_use/macos_accessibility_observer.py agent/computer_use/macos_adapter.py agent/computer_use/task_postcondition_evidence_capture.py agent/computer_use/task_postcondition_verifier.py` completed without reported errors.
- `git diff --check` completed without reported errors.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute these local commands. No full Backend suite, live Debug helper TCC responsible-process attribution, Desktop/macOS E2E or overall CU-A acceptance is claimed.
- Status: this focused Task postcondition evidence/capture/verifier regression slice is locally validated. CU-A remains PARTIAL; CU-B remains BLOCKED. Next acceptance gate is live Debug macOS TCC attribution plus Desktop/macOS end-to-end completion-path validation.


## 2026-11-15 — ADR-080 E2E sequencing rule confirmed

- Product-owner direction: **defer every ADR-080 E2E test until the complete ADR-080 contract implementation is finished**. Do not run end-to-end workflows as intermediate implementation gates.
- Intermediate validation remains focused unit/regression testing, static checks, type-checking, compilation and contract checks. Bounded platform/TCC diagnostics, if needed, are technical investigations only and must not be reported as E2E acceptance.
- The complete E2E matrix is a final acceptance activity and must be recorded here with exact environment, commands, outcomes and failures. Overall ADR-080 acceptance must not be claimed before that final gate passes.
- This is a sequencing decision; it does not assert that any new E2E test was run or that implementation is complete. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A durable evidence batch crash-recovery validation

- Developer-reported focused Backend command from `backend/`:
  `pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py`
- Result: **45 passed, 14 subtests passed in 0.22s**.
- Developer-reported targeted `python -m compileall -q agent/computer_use/task_completion_evidence_store.py agent/computer_use/task_postcondition_evidence_capture.py` completed without reported errors.
- This validation includes the durable batch journal startup-recovery and fail-closed corrupt-journal regression tests, along with batch persistence, capture, verification and finalizer regressions. Evidence is the terminal output supplied by the developer; the assistant did not execute the local commands.
- Scope boundary: focused Backend tests and compilation only. No full Backend suite, live macOS/TCC diagnostics, Desktop/macOS E2E or overall ADR-080 acceptance is claimed. Per product-owner sequencing, all ADR-080 E2E remains deferred until the complete contract implementation is finished.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.**

## 2026-11-15 — ADR-080 CU-A preserve recovery journal after incomplete rollback (LOCAL VALIDATION PENDING)

- Hardened the evidence batch exception path: the durable transaction marker is retained whenever rollback cannot remove every record published by the failed call. Store startup can then retry cleanup from the marker.
- Added a regression that injects both a mid-publication failure and a rollback unlink failure, then verifies a newly initialized Store recovers the remaining record using the retained journal.
- Source commit: `3e09db30062cc2c783a929d576e990ebe73ed287`; regression commit: `d1775c21ca672ef2dc235f140b3d280b9624067c`.
- **Local validation pending.** The prior developer-reported 45-test PASS predates this additional rollback-journal-retention change and does not validate it. Run the focused four-suite Backend command recorded in the immediately preceding validation entry, then targeted `compileall` for `task_completion_evidence_store.py` and `task_postcondition_evidence_capture.py`.
- CU-A remains PARTIAL; CU-B remains BLOCKED. No E2E was run or is authorized at this intermediate stage.
