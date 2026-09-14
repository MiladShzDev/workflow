# Phase 10 — TaskService Submission Lifecycle Unification — 2026-09-14

## Status

**Complete and validated**

## Concrete repository gap

`desktop/lib/services/task_service.dart` contained two independent Task API submission implementations: `createTask()` and `queueTask()`. Both implemented submission parsing, rejection handling, and request-ID validation independently, creating a drift risk at the Desktop Task API submission boundary.

## Implementation

Commit:
- `226b13818606410100390ca3ac09eebe701bb225` — `refactor: unify TaskService submission lifecycle`

The implementation makes `queueTask()` the canonical submission path. `createTask()` now delegates submission to `queueTask()` and retains its legacy completion-wait behavior only after a valid accepted request has been returned.

Preserved invariants:
- application-level rejection remains `success: false` and does not enter polling;
- malformed submission responses fail closed;
- accepted submissions require a non-empty `String` request ID;
- valid accepted `createTask()` requests continue through `waitForCompletion()`;
- no backend API, Task API contract, lifecycle state, or execution protocol changed.

## Developer validation

Commands executed locally:

```text
flutter test test/services/task_service_test.dart
flutter test test/services/task_service_cancel_contract_test.dart
flutter test test/services/task_service_identity_contract_test.dart
flutter analyze
git diff --check
```

Focused validation:
- `task_service_test.dart` — **13/13 passed**
- `task_service_cancel_contract_test.dart` — **6/6 passed**
- `task_service_identity_contract_test.dart` — **6/6 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed**

Full Desktop regression subsequently executed locally:

```text
flutter test
flutter analyze
git diff --check
```

Results:
- Full Desktop suite — **99/99 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

## Result

The Desktop TaskService submission boundary now has one canonical queue/submission implementation while preserving the existing `createTask()` completion-wait compatibility behavior. No protocol or backend lifecycle change was introduced.

**Validation status: PASS**
