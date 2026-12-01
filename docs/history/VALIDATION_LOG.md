## 2026-12-01 — ADR-080 CU-E atomic feedback terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN) — Commit `5353683636a1d8246c7bd1d35edb49de36cf2115`

Deadline/session-expiry and iteration-budget exhaustion now use one RequestStateManager admission-lock transition. The exact Session revision/lifecycle is re-read under that lock, then the failed Request response and Operation-scope release are persisted in one Request-store save. Regression source covers atomic scope release and stale Session-guard rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

- Source: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`.
- Regression source: `backend/tests/test_request_state_response_contract.py`, `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: deadline/session-expiry and iteration-budget terminal outcomes now revalidate the exact Session under the Request admission lock and persist the failed Request response plus Operation-scope release in one Request-store save.
- Regression cases: successful atomic terminalization clears both Operation binding fields; a stale/false Session guard leaves the Request and Operation binding unchanged; TaskRunner no longer calls release_operation_scope and set_response separately for these branches.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---

