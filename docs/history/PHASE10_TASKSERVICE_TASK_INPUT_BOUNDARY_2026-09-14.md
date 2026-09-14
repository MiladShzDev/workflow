# Phase 10 — TaskService Task Input Boundary Hardening — 2026-09-14

## Status

**Complete and validated.**

## Concrete Repository Gap

The backend Task API rejects a missing, non-string, or blank `task` value at its input boundary. Desktop `TaskService.queueTask()` previously forwarded blank task strings to that API instead of failing closed locally.

## Implementation

`desktop/lib/services/task_service.dart` now rejects `task` values whose trimmed content is empty before issuing an HTTP request.

Implementation commit:

- `c0a1167452e652a6def001ecd6fcdeb4fa552fc6`

A follow-up compatibility correction restored the existing history error-message contracts without changing the input-boundary behavior:

- `a92ca6652ad307956ebae83f01971d1b1e85abf6` — restore TaskService history error compatibility.
- `2776f0aa6658ac97dd397c943ec846e76ec2d85c` — preserve the distinct history pagination error contract.

## Regression Coverage

Added:

- `desktop/test/services/task_service_input_contract_test.dart`

Test commit:

- `f4194e76a9e169083afea902098f238d5bd6c18f`

Coverage:

1. blank task is rejected without an HTTP request;
2. empty task is rejected without an HTTP request;
3. valid task input is still submitted unchanged.

## Contract / Architecture Impact

No backend API, lifecycle state, execution protocol, or architecture boundary changed. This is a Desktop input-boundary hardening change aligned with the existing Task API contract.

The history compatibility corrections also did not change the backend API or lifecycle contract; they preserve established Desktop-facing error semantics and keep malformed history/pagination responses fail-closed.

## Validation

Developer validation on 2026-09-14:

- `flutter test test/services/task_service_test.dart test/services/task_service_status_contract_test.dart test/services/task_service_input_contract_test.dart` — **29/29 tests passed**
- `flutter test` — **115/115 tests passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

Status: **PASS**.
