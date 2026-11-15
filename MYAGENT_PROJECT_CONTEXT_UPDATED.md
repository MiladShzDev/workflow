

### CU-A fail-closed exception-boundary validation — 2026-11-15

- Unexpected ordinary exceptions at the macOS adapter observation and evidence persistence boundaries now produce explicit unverified outcomes; focused regression tests cover both boundaries.
- Developer-reported local Backend validation: **49 passed, 14 subtests passed in 0.32s** across evidence store, postcondition capture, verifier and finalizer suites. Targeted `compileall` for the three affected modules completed without reported errors.
- This is focused local validation only, not full CU-A acceptance. Live macOS/TCC responsible-process attribution and final ADR-080 E2E remain outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED.
- All ADR-080 E2E tests remain deferred until the complete contract implementation is finished. See `docs/history/VALIDATION_LOG.md` for exact commands and scope.


### CU-A native AX process-identity binding — 2026-11-15 (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Task postcondition capture now validates the AX application element PID and, for a frontmost target, the AX focused-window element PID against the exact resolved target process. Failures/mismatches return unavailable.
- Added a focused regression assertion. Local pytest, Swift type-check and compileall are pending; no PASS is claimed.
- This does not prove TCC responsible-process attribution, which still requires live Debug-build macOS diagnostics. CU-A remains PARTIAL; CU-B remains BLOCKED. E2E remains deferred to the final ADR-080 gate.

### CU-A native AX process-identity binding — focused validation completed (2026-11-15; DEVELOPER-REPORTED)

- Focused Backend regression suites: **24 passed, 1 skipped in 0.07s**.
- Swift native helper type-check completed without reported errors.
- Targeted Python compileall for the observer and adapter completed without reported errors.
- This closes only the focused local validation gate for AX application/focused-window PID binding. It does not prove live TCC responsible-process attribution or full ADR-080 acceptance. The terminal output was supplied by the developer; no local checkout SHA was supplied.
- CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies. See `docs/history/VALIDATION_LOG.md`.
