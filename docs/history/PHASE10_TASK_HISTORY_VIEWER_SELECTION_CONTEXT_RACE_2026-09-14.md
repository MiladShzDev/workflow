# Phase 10 — TaskHistoryViewer Selection Context Race

**Date:** 2026-09-14

## Concrete repository gap

`TaskHistoryViewer._openTask()` loaded task detail asynchronously. A pending detail response could complete after the user changed the History context (for example by changing the status filter, which resets the History view), and the stale response could still invoke the task-selection callback or route navigation.

This was a Desktop UI lifecycle/selection issue. No backend lifecycle state or Task API protocol change was required.

## Implementation

- `desktop/lib/screens/task_history_viewer.dart`
- Commit: `97618801ebbbb7c184dc8127c138d141f3d07130`
- A History reset now advances `_selectionGeneration`, invalidating all pending task-detail selections associated with the previous History context.
- Existing `_openTask()` generation and request-identity checks remain in force.
- Disposed widgets remain protected by the existing `mounted` check.
- Existing fail-closed detail behavior is unchanged.

## Regression coverage

- `desktop/test/screens/task_history_viewer_selection_context_race_test.dart`
- Commit: `78c3c273cdff6ab41282bcab8a94ab3995c44609`
- The test holds a task-detail response open, changes the History status filter, then releases the stale response and verifies that no Execution Detail navigation occurs.

## Developer validation evidence

Executed locally on 2026-09-14:

```text
flutter test test/screens/task_history_viewer_selection_context_race_test.dart
00:01 +1: All tests passed!

flutter test test/screens/task_history_viewer_selection_race_test.dart
00:01 +1: All tests passed!

flutter test test/screens/task_history_viewer_test.dart
00:01 +12: All tests passed!

flutter analyze
Analyzing desktop...
No issues found! (ran in 1.1s)

flutter test
00:04 +96: All tests passed!

git diff --check
PASS (no output)
```

## Validation result

**Complete and validated.**

The full Desktop suite is now **96/96 passed**. The expected negative-path diagnostic output from bridge/task-service tests (`SEND FAILED`, `TASK REJECTED`) was observed during the successful suite and did not represent test failures.

## Contract impact

- No backend API change.
- No Task API status/lifecycle change.
- No provider protocol change.
- No canonical execution-boundary change.
- No new lifecycle state introduced.
