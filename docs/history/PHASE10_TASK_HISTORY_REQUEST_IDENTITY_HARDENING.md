# Phase 10 — Task History Request Identity Hardening

**Status:** Complete and locally validated

## Concrete gap

`TaskService.getTaskHistory()` previously validated that each history entry was a map, but it did not require the persisted task identity (`id`) to be a non-empty `String`.

That allowed malformed history entries to cross the service boundary and reach Desktop history UI code without a trustworthy request identity. Because historical selection and detail loading depend on the exact persisted request ID, this boundary must fail closed rather than allow an invalid entry to become selectable or be coerced into another identity representation.

## Implementation

`TaskService.getTaskHistory()` now rejects the complete history payload when any task entry:

- is not a `Map<String, dynamic>`;
- has a non-`String` `id`; or
- has a blank/whitespace-only `id`.

The service returns the existing `TaskHistoryResult(success: false, ...)` failure shape with `Invalid history tasks payload` and an empty task list.

No backend Task API endpoint, lifecycle state, request identity format, or execution protocol was changed.

## Implementation commit

- `5c89bb04237ebd119e5e4c32c4068dceb5da7bf1` — `Harden Task History request identity payloads`

## Regression coverage

Task History widget coverage was aligned with the new service-boundary contract. The malformed history case now verifies that an entry without an ID is rejected before it can be rendered or trigger a detail request.

- `5d472f722f0abecace45e45837649d7ce33437c5` — `test: align task history identity regression`

## Validation evidence

Local Desktop validation after the hardening:

- `flutter test test/services/task_service_identity_contract_test.dart` — **6/6 passed**
- `flutter test test/services/task_service_test.dart` — **13/13 passed**
- `flutter test test/screens/task_history_viewer_test.dart` — **12/12 passed**
- `flutter test test/services/bridge_server_test.dart` — **10/10 passed**
- `flutter analyze` — **passed** (`No issues found!`)

The full Desktop suite was also exercised during the same validation pass; the only failure was the pre-existing history-viewer regression that expected an invalid history item without an ID to remain visible. That test was updated to match the new fail-closed service contract, after which the focused Task History and BridgeServer suites passed.

## Architectural impact

This is a Desktop service-boundary hardening only.

Canonical flow remains unchanged:

`Task History API → TaskService.getTaskHistory() → validated history model → TaskHistoryViewer → exact request identity → TaskExecutionViewer`

The change strengthens the existing request-identity contract without introducing a new backend protocol or changing execution semantics.

## Canonical references

- `desktop/lib/services/task_service.dart`
- `desktop/test/services/task_service_identity_contract_test.dart`
- `desktop/test/services/task_service_test.dart`
- `desktop/test/screens/task_history_viewer_test.dart`
- `docs/protocols/`
- `docs/roadmap/CURRENT_PHASE.md`
