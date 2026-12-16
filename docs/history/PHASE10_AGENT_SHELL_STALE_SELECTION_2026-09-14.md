# Phase 10 — AgentShell Stale Recent-Task Selection Response Validation

## Status

**PASS — validated on 2026-09-14**

## Concrete Repository Gap

`AgentShell.openRecentTask()` performed an asynchronous historical task-detail request. If the user selected another Recent Task before the older request completed, the older response could overwrite the newer selection.

## Implementation

The selection lifecycle now uses a monotonically increasing generation token. Each new relevant selection change invalidates older asynchronous detail requests. A completed response is applied only when its captured generation still matches the current selection generation and the widget remains mounted.

Implementation commit:
- `05abcd22fd849a63159c35bdaf35002e4a1168c1` — guard stale recent-task detail responses.

## Regression Coverage

Test commit:
- `9369def2df332ba990f48035140ef97c5a0e545d` — add stale recent-task selection response regression coverage.
- `b0fba3976c5ef795246114a3a834177abc423338` — harden the regression test with a deterministic viewport and scoped execution-detail assertions.

Regression scenario:
1. Start loading the first recent task.
2. Select a second recent task before the first detail response completes.
3. Complete the stale first response.
4. Verify the second task remains the authoritative execution detail.

## Local Validation Evidence

Commands executed by the developer on 2026-09-14:

```text
flutter test test/screens/agent_shell_navigation_test.dart
```

Result: **6/6 passed**.

```text
flutter analyze
```

Result: **PASS** — `No issues found!`.

```text
flutter test
```

Result: **94/94 passed**.

```text
git diff --check
```

Result: **PASS** — no errors reported.

The diagnostic lines printed by negative-path tests (`SEND FAILED`, `TASK REJECTED`, etc.) were expected test output; the complete suite finished with `All tests passed!`.

## Scope / Architecture Impact

- No backend API changed.
- No Task API contract changed.
- No new request lifecycle state was introduced.
- No Provider protocol changed.
- No Workspace boundary changed.
- This is Desktop UI asynchronous-selection lifecycle hardening only.

## Final Status

The stale Recent Task response race is implemented, regression-covered, and locally validated. No PASS claim is based solely on prior conversation evidence; the validation above is the concrete developer-run evidence for this slice.
