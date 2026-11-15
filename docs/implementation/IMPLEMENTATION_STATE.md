

## 2026-11-15 — CU-A fail-closed exception boundaries (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Adapter observation and evidence persistence boundaries now catch unexpected ordinary exceptions and fail closed with an explicit unverified result; regression tests cover both cases.
- Developer-reported focused Backend validation: **49 passed, 14 subtests passed in 0.32s** across evidence store, postcondition capture, verifier and finalizer suites.
- Targeted Python `compileall` for the evidence store, capture and macOS adapter modules completed without reported errors.
- This validates only the focused exception-boundary regression slice. The assistant did not execute the developer's local commands. Live macOS/TCC responsible-process attribution and complete ADR-080 E2E remain outstanding.
- CU-A remains PARTIAL; CU-B remains BLOCKED. All ADR-080 E2E remains deferred until complete contract implementation.


## 2026-11-15 — CU-A AX element process-identity binding (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Native Task postcondition observation verifies the AX application element's PID and, when applicable, the focused AX window element's PID against the exact target `NSRunningApplication` process.
- AX PID query errors or identity mismatches return an unavailable observation. Existing bundle-ID uniqueness, launch-date process-instance revalidation and no-activation behavior remain in force.
- A source-level regression assertion was added. Focused pytest, Swift type-check and compileall remain pending local execution. Live TCC responsible-process attribution remains open. CU-A PARTIAL; CU-B BLOCKED.

## 2026-11-15 — CU-A AX element process-identity binding (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported focused Backend tests: **24 passed, 1 skipped in 0.07s** across `test_macos_accessibility_observer.py` and `test_macos_task_postcondition_capture.py`.
- Developer-reported `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` completed without reported errors.
- Developer-reported targeted `compileall` for `macos_accessibility_observer.py` and `macos_adapter.py` completed without reported errors.
- This validates the focused regression, native Swift type-check and Python compilation for the AX process-identity binding change. It does not validate live TCC responsible-process attribution or full ADR-080 acceptance. The assistant did not execute the commands; no local checkout SHA was supplied.
- CU-A remains PARTIAL; CU-B remains BLOCKED. E2E remains deferred until the complete CU-A through CU-H contract implementation and required dependencies are finished.

## 2026-11-15 — CU-A Desktop parent-Request cancellation reconciliation (SOURCE + TEST COMMITTED; VALIDATION PENDING)

- Added TaskCancellationResolution and TaskService.cancelTaskAndResolve: a failed cancel call is resolved as alreadyTerminal only by a validated status response for the same Request ID with a terminal state; all other cases remain unresolved.
- Integrated the shared result into normal Desktop parent-Task cancellation and existing Computer Use setup-failure cleanup. Exact prompt release and polling shutdown occur only for confirmed cancellation or exact-Request terminal state.
- Added five focused tests covering confirmed cancellation, cancellation/terminal race, live Request, mismatched Request identity and blank Request ID.
- Commits: a4561681d1dbc36e5fbd4e5df94e5f5ddbf37737, 172a15f61d3cd71aaf8bc3b40e404bc6575e8f88, test 871949513472223e29e7526e5a8cfa9f37fe8296.
- Flutter tests and formatter are pending developer-local execution. This closes no Backend Session transition and no macOS/TCC requirement. CU-A remains PARTIAL; CU-B remains BLOCKED; E2E remains deferred.


## 2026-11-15 — CU-A Desktop parent-Request cancellation reconciliation (FOCUSED TEST PASS; DEVELOPER-REPORTED)

- Developer-reported focused Desktop Flutter command for `task_service_computer_use_cancellation_test.dart` and `native_inference_service_test.dart`: **58 tests passed**.
- Coverage includes confirmed cancellation, exact-Request terminal-state resolution after cancellation conflict, preservation of unresolved state for live or unverifiable/mismatched Request status, and blank Request ID handling.
- Expected mocked HTTP 409 logs were emitted in conflict scenarios; the Flutter test process reported `All tests passed!`.
- Dart formatter check remains pending; no formatting result is inferred. The assistant did not execute the local command and the local checkout SHA was not supplied.
- This is focused Desktop regression evidence only. CU-A remains PARTIAL; CU-B remains BLOCKED. No E2E or overall ADR-080 acceptance is claimed.

## 2026-11-15 — CU-A terminal cleanup fail-closed inventory (FOCUSED TEST PASS; DEVELOPER-REPORTED)

- Developer-reported backend test command covering Approval Store, Operation Store, Agent Container composition, Session lifecycle and Request terminal cleanup: **82 passed, 5 subtests passed in 0.55s**.
- Includes the new regressions asserting corrupt persisted approval/operation records block terminal cleanup before mutating otherwise valid pending records.
- Evidence was supplied as local terminal output by the developer; no local checkout SHA was supplied and the assistant did not execute the command.
- Focused test evidence only. CU-A remains PARTIAL; CU-B remains BLOCKED. No E2E or overall ADR-080 acceptance is claimed.


## 2026-11-15 — CU-A durable Session file read hardening (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced check-then-read access for Session event ledgers and snapshots with a bounded regular-file reader using `O_NOFOLLOW`, `fstat` regular-file validation and a bounded read loop. This closes the symlink time-of-check/time-of-use gap and rejects oversized records before reading their contents.
- Added focused regressions for symlinked event ledgers, symlinked snapshots and oversized regular files.
- Source commits: `c730183f9610fa52c986bb9d828a2526bfd8d184`, `7f5f3bdd91502090c32653cde53c97554ee543ce`; test commit: `f83aaeb718a4b5fcf7f1d981f9e67991c8fdb882`.
- Local validation is pending. No PASS is claimed. Run the focused Session Store and lifecycle regression modules before treating this hardening as validated. This is not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — CU-A durable Session bounded no-follow reads (FOCUSED TEST PASS; DEVELOPER-REPORTED)

- Developer-reported backend test command covering Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission: **44 passed in 0.41s**.
- Includes regression coverage for symlinked Session event ledgers, symlinked snapshots and oversized regular files.
- Evidence was supplied as local terminal output by the developer; the assistant did not execute the command and no local checkout SHA was supplied.
- Focused backend validation only. CU-A remains PARTIAL; CU-B remains BLOCKED. No E2E or overall ADR-080 acceptance is claimed.


## 2026-11-15 — Session Store special-file and append-bound hardening (SOURCE + TESTS COMMITTED; VALIDATION PENDING)

- Session lock, snapshot and event-ledger operations now reject symlinks and non-regular files before blocking I/O; event appends enforce the aggregate ledger-size bound before mutation.
- Regression tests cover FIFO lock/read/append paths and aggregate append overflow.
- Local tests have not yet been run for this latest change. CU-A remains PARTIAL; CU-B remains BLOCKED. No E2E or ADR-080 acceptance is claimed.


## 2026-11-15 — Session Store special-file and append-bound hardening (FOCUSED TEST PASS; DEVELOPER-REPORTED)

- Focused Backend suites for Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission: **48 passed in 0.52s**.
- The FIFO lock test setup was made independent of whether the store had already created its lock file; test fix commit: `0e2a8704d143d8b40e707a711fc906e6533e7046`.
- No-follow/nonblocking regular-file checks and aggregate append-bound enforcement now have focused local regression evidence. CU-A remains PARTIAL; CU-B remains BLOCKED. This is not E2E or full ADR-080 acceptance.
