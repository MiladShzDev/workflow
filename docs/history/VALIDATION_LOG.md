

## 2026-11-15 — ADR-080 CU-A fail-closed exception boundaries (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported focused Backend command from `backend/`:
  `pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py`
- Result: **49 passed, 14 subtests passed in 0.32s**.
- Developer-reported targeted `python -m compileall -q agent/computer_use/task_completion_evidence_store.py agent/computer_use/task_postcondition_evidence_capture.py agent/computer_use/macos_adapter.py` completed without reported errors.
- This validates the focused evidence-store, capture, verifier and finalizer regression slice, including fail-closed handling of unexpected ordinary exceptions at adapter observation and evidence persistence boundaries. Evidence is the terminal output supplied by the developer; the assistant did not execute the local commands.
- Scope boundary: focused Backend tests and compilation only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed. Per product-owner sequencing, all ADR-080 E2E remains deferred until the complete contract implementation is finished.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.**


## 2026-11-15 — ADR-080 CU-A AX process-identity binding (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Changed `backend/agent/computer_use/macos_accessibility_observer.swift` to verify `AXUIElementGetPid` for the target AX application element against the exact `NSRunningApplication` PID. When the target is frontmost, the focused AX window element PID is also checked against that same PID.
- Added regression assertions in `backend/tests/test_macos_accessibility_observer.py` for both process identity checks.
- Source commits: `1f233ffc48f4fcee2c5f7c91f9ffc97061765516`, `651d5d7732072bd11477b1db6fdc1714eb383c8f`; test commit: `52ff31f0d93c11310d0fc2fab852b3e7872d0213`.
- Developer-reported local validation from `backend/`: `pytest -q tests/test_macos_accessibility_observer.py tests/test_macos_task_postcondition_capture.py` — **24 passed, 1 skipped in 0.07s**; `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` completed without reported errors; and `python -m compileall -q agent/computer_use/macos_accessibility_observer.py agent/computer_use/macos_adapter.py` completed without reported errors.
- Evidence was supplied as terminal output by the developer; the assistant did not execute the local commands and the exact local checkout SHA was not supplied.
- This closes the focused local validation gate for this source change only. It does not prove TCC responsible-process attribution; that still requires bounded live Debug-build diagnostics and remains separate from final ADR-080 E2E. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A AX process-identity binding (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- From `backend/`, developer-reported command:
  `pytest -q tests/test_macos_accessibility_observer.py tests/test_macos_task_postcondition_capture.py`
- Result: **24 passed, 1 skipped in 0.07s**.
- From `backend/`, `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` returned to the shell without reported errors.
- From `backend/`, `python -m compileall -q agent/computer_use/macos_accessibility_observer.py agent/computer_use/macos_adapter.py` completed without reported errors.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute these local commands. The exact local checkout SHA was not supplied.
- This closes the focused local pytest, Swift type-check and Python compilation gate for the AX process-identity binding change. It does not prove live TCC responsible-process attribution, packaged Debug-build behavior, full CU-A acceptance, or overall ADR-080 acceptance.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.** All ADR-080 E2E remains deferred until the complete CU-A through CU-H contract implementation and required dependencies are finished.
