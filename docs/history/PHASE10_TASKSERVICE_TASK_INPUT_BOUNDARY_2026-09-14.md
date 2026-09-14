# Phase 10 — TaskService Task Input Boundary Hardening — 2026-09-14

## Status

**Implementation complete; local validation pending.**

## Concrete Repository Gap

The backend Task API rejects a missing, non-string, or blank `task` value at its input boundary. Desktop `TaskService.queueTask()` previously forwarded blank task strings to that API instead of failing closed locally.

## Implementation

`desktop/lib/services/task_service.dart` now rejects `task` values whose trimmed content is empty before issuing an HTTP request.

Implementation commit:

- `c0a1167452e652a6def001ecd6fcdeb4fa552fc6`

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

## Validation

Pending developer execution:

- focused TaskService input-contract test;
- full Desktop test suite;
- `flutter analyze`;
- `git diff --check`.
