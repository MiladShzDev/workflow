# Phase 10 — TaskService History Input Boundary Hardening — Validation Record

## Scope

این slice مرز ورودی `TaskService.getTaskHistory()` را با contract فعلی Task API هم‌تراز می‌کند.

## Repository evidence

Backend `GET /api/v1/task` قرارداد `limit` و `offset` را به `TaskRunner` منتقل می‌کند و ورودی نامعتبر را در backend به `invalid_request` تبدیل می‌کند. Desktop اکنون قبل از ایجاد HTTP request همان invariantهای پایه را enforce می‌کند:

- `limit` باید حداقل `1` باشد.
- `offset` باید بزرگ‌تر یا مساوی `0` باشد.
- برای ورودی نامعتبر هیچ HTTP request ارسال نمی‌شود.

## Implementation

Implementation commit:
- `ae71cd302a33be51fc6ec85f4a69437306b34c55` — harden TaskService history input boundary.

Test commit:
- `77c64187908acde094cbf10ce1135c64d6ae72f4` — add regression coverage for invalid history pagination input.

## Validated behavior

- `getTaskHistory(limit: 0)` fails closed locally.
- `getTaskHistory(limit: -1)` fails closed locally.
- `getTaskHistory(offset: -1)` fails closed locally.
- Invalid pagination input does not enter the HTTP lifecycle.
- Existing valid history response parsing and pagination behavior remain covered by the existing TaskService test suite.

## Local validation

Validation performed on 2026-09-14:

- `flutter test test/services/task_service_test.dart` — **17/17 tests passed**
- `flutter test` — **103/103 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

## Status

**PASS**

No backend API contract, request lifecycle state, provider protocol, execution protocol, or workspace boundary was changed.
