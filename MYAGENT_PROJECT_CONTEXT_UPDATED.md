

### CU-A fail-closed exception-boundary validation — 2026-11-15

- Unexpected ordinary exceptions at the macOS adapter observation and evidence persistence boundaries now produce explicit unverified outcomes; focused regression tests cover both boundaries.
- Developer-reported local Backend validation: **49 passed, 14 subtests passed in 0.32s** across evidence store, postcondition capture, verifier and finalizer suites. Targeted `compileall` for the three affected modules completed without reported errors.
- This is focused local validation only, not full CU-A acceptance. Live macOS/TCC responsible-process attribution and final ADR-080 E2E remain outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED.
- All ADR-080 E2E tests remain deferred until the complete contract implementation is finished. See `docs/history/VALIDATION_LOG.md` for exact commands and scope.
