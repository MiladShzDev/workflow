# Phase 10 — TaskService Request Identity / History Hardening

**Status:** Complete and validated

## Concrete gap

`TaskService.getTaskHistory()` validated the history envelope and task entry shape, but task identity could still be absent, blank, or non-string. Because Task History is the source of `request_id` used for historical detail navigation, accepting such entries weakened the request-identity boundary.

## Implementation

`TaskService.getTaskHistory()` now fails closed when a task entry has an invalid identity. Each task must contain a non-empty `String` `id`.

Implementation commit:
- `5c89bb04237ebd119e5e4c32c4068dceb5da7bf1`

## Regression coverage

Added focused coverage for missing, non-string, and blank task IDs. The Task History viewer regression was aligned with the strengthened service contract: malformed history is rejected before an invalid task can reach the UI selection path.

Test commits:
- `835da25e162e82523f76e372494943d946f9e7dc7`
- `5d472f722f0abecace45e45837649d7ce33437c5`

## Validation evidence

- `flutter test test/services/task_service_identity_contract_test.dart` — **6/6 passed**
- `flutter test test/services/task_service_test.dart` — **13/13 passed**
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**
- `flutter test test/services/bridge_server_test.dart` — **10/10 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

## Contract impact

- No backend Task API endpoint changed.
- No request lifecycle state changed.
- No execution protocol changed.
- Desktop now enforces the persisted request-identity boundary before historical task selection.

## Canonical references

- `desktop/lib/services/task_service.dart`
- `desktop/lib/screens/task_history_viewer.dart`
- `desktop/test/services/task_service_identity_contract_test.dart`
- `desktop/test/screens/task_history_viewer_test.dart`
- `docs/roadmap/CURRENT_PHASE.md`
