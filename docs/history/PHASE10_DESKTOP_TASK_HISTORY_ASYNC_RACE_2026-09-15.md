# Phase 10 — Desktop Task History Async Race

## Scope

Hardened the Desktop `AgentShell.loadTasks()` history refresh lifecycle against stale asynchronous responses.

## Gap

Multiple overlapping `loadTasks()` calls could complete out of order. Without a generation guard, an older history response could overwrite a newer task-history state.

## Implementation

- Added a task-history generation counter in `AgentShell`.
- Each `loadTasks()` call captures its generation before awaiting `TaskService.getTasks()`.
- A response updates widget state only when its generation is still current and the widget remains mounted.

Implementation commit:

- `25302caddd3c79c5836db123aa87bd42d7b69748`

## Regression coverage

Added `desktop/test/screens/agent_shell_task_history_race_test.dart`.

The test deliberately completes the newer history request before the older request and verifies that the stale response cannot replace the newer history state.

Regression test commit:

- `77968fe6ed6e7d479fa4f0267904c0de65da631e`

The test initially exposed a test-environment-only `RenderFlex` overflow at the default viewport. The test was hardened by using an adequate test viewport without changing production UI code.

Test-environment correction commit:

- `9327c288c7e19e86daabd658dea57e4569db61fe`

## Validation evidence

Local Desktop validation performed by the project developer:

```text
flutter test test/screens/agent_shell_task_history_race_test.dart
00:01 +1: All tests passed!

flutter test
00:04 +141: All tests passed!

flutter analyze
No issues found! (ran in 0.9s)

git diff --check
No errors reported.
```

## Status

**PASS — local validation complete.**

- Focused regression: 1/1 passed.
- Desktop full suite: 141/141 passed.
- Flutter analyze: passed.
- Git diff check: passed.
- CI: not claimed; no workflow runs or status checks are exposed for commit `9327c288c7e19e86daabd658dea57e4569db61fe`.

## Architectural effect

No API or lifecycle protocol was changed. This is a Desktop UI state-concurrency hardening within the existing history refresh contract.
