# Phase 10 — TaskService Status Response Contract Hardening

**Status:** Complete and validated

## Validation target

سخت‌گیری در `TaskService.getTaskStatus()` تا response موفق Task API فقط زمانی وارد lifecycle polling شود که `request.id` یک `String` غیرتهی و دقیقاً برابر `requestId` باشد و `request.status` نیز یکی از lifecycle statusهای canonical پروژه باشد.

## Implementation

- `a8bd2a22680343d066db960b958c67b07c929c90` — harden `TaskService.getTaskStatus()` response contract.
- Canonical accepted statuses remain the existing `_historyStatuses` set: `created`, `queued`, `running`, `completed`, `failed`, `cancelled`.
- Unknown, blank, or non-string returned statuses fail closed.
- No backend Task API endpoint, lifecycle state, request identity model, or execution protocol was changed.

## Regression coverage

- `6dc63c34f95dc59513b3eeb5cbf2e64e91910a9c` — add `task_service_status_contract_test.dart`.
- Covered cases:
  - canonical `running` status is accepted;
  - unknown `unknown` status is rejected;
  - blank whitespace status is rejected;
  - non-string numeric status is rejected.

## Local Desktop validation — 2026-09-14

Commands executed by developer:

```bash
cd /Users/milad/Documents/Develop/myagent/desktop

flutter test test/services/task_service_test.dart \
  test/services/task_service_status_contract_test.dart

flutter test

flutter analyze

git diff --check
```

Results:

- Focused TaskService + status-contract suite — **26/26 passed**.
- Full Desktop suite — **112/112 passed**.
- `flutter analyze` — **passed** (`No issues found!`).
- `git diff --check` — **passed** (no output).

## Contract conclusion

The Desktop TaskService status boundary is now fail-closed for unknown, blank, and non-string task lifecycle statuses while preserving the existing canonical lifecycle set and request identity checks.

**Status: PASS**
