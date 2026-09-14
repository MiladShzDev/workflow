# Phase 10 — TaskHistoryViewer Stale Selection Race Validation

**Date:** 2026-09-14

## Scope

Harden the Desktop `TaskHistoryViewer` against an asynchronous selection race in which an older task-detail response could overwrite a newer user selection.

## Concrete Repository Gap

`TaskHistoryViewer._openTask()` loaded historical task detail asynchronously and applied the result after `await` without associating the response with the latest selection operation. Two rapid task selections could therefore allow an older response to replace the newer selection.

## Implementation

Production fix:
- `37fb5f4553bbc7573cba2fe89849a7bec6047dbd` — add a selection-generation guard to `TaskHistoryViewer` detail loading.
- Each selection increments the generation before the asynchronous detail request.
- A detail response is applied only when its generation is still current and the returned task identity matches the requested task.
- The existing fail-closed detail behavior is preserved.
- No backend API, Task API contract, lifecycle state, or execution protocol changed.

Regression coverage:
- `2b38d8b3d5b1128057522868718543fe31e62671` — cover stale Task History detail selection race.
- The test holds two detail responses, completes the newer selection first, then releases the stale older response and verifies that the newer selection remains active.

## Local Validation Evidence

Developer execution on 2026-09-14:

- `flutter test test/screens/task_history_viewer_selection_race_test.dart` — **1/1 passed**
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **95/95 passed**
- `git diff --check` — **passed** (no output)

The diagnostic lines printed by existing negative-path tests (`SEND FAILED`, `TASK REJECTED`, and related messages) occurred while the suite still completed successfully and are expected test output, not failures.

## Result

**Complete and validated.** The Desktop Task History selection path now ignores stale asynchronous detail responses and preserves the most recent user selection.
