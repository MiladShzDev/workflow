

## 2026-11-15 — CU-A fail-closed exception boundaries validated

- Adapter observation and evidence persistence now convert unexpected ordinary exceptions into explicit unverified outcomes rather than allowing exceptions to escape the completion-evidence path.
- Added regression coverage for unexpected adapter and persistence exceptions.
- Developer-reported focused Backend validation: **49 passed, 14 subtests passed** across the evidence store, postcondition capture, verifier and finalizer suites; targeted `compileall` for the three affected modules completed without reported errors.
- This closes the focused local validation gate for this exception-boundary slice only. Live macOS/TCC diagnostics and final ADR-080 E2E remain outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED.
