

## 2026-11-15 — ADR-080 CU-A fail-closed exception boundaries (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported focused Backend command from `backend/`:
  `pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py`
- Result: **49 passed, 14 subtests passed in 0.32s**.
- Developer-reported targeted `python -m compileall -q agent/computer_use/task_completion_evidence_store.py agent/computer_use/task_postcondition_evidence_capture.py agent/computer_use/macos_adapter.py` completed without reported errors.
- This validates the focused evidence-store, capture, verifier and finalizer regression slice, including fail-closed handling of unexpected ordinary exceptions at adapter observation and evidence persistence boundaries. Evidence is the terminal output supplied by the developer; the assistant did not execute the local commands.
- Scope boundary: focused Backend tests and compilation only. No full Backend suite, live macOS/TCC responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance is claimed. Per product-owner sequencing, all ADR-080 E2E remains deferred until the complete contract implementation is finished.
- **Status: FOCUSED LOCAL PASS (developer-reported). CU-A remains PARTIAL; CU-B remains BLOCKED.**
