# Phase 24.5.3.2 — Revision Admission and Transactional Application

تاریخ: 2026-09-28

## Scope

این batch مرز بین revision preview و admission/transaction را کامل می‌کند.

مسیر canonical:

```
ProjectChangeRequest
  ↓
Target Resolution
  ↓
Impact Analysis
  ↓
Revision Plan
  ↓
Revision Preview
  ↓
Conflict Detection
  ↓
Version Admission
  ↓
STAGED
  ↓
APPLIED
  ↓
VERIFIED
  ↓
COMMITTED
```

## Contract

- فقط `ProjectRevisionPlanningResult` معتبر می‌تواند وارد admission شود.
- target، project identity و conflict fingerprints باید دقیقاً به همان target resolved متصل باشند.
- conflict بدون تصمیم deterministic، fail-closed است.
- stale base/current version باید قبل از staging رد شود.
- idempotency key تکراری باید قبل از staging رد شود.
- resulting version باید همان نسخه‌ای باشد که preview اعلام کرده است.
- transaction فقط از طریق `ProjectRevisionTransactionBoundary` حرکت می‌کند.
- هر stage transition پس از آن از طریق `ProjectRevisionStore` durable می‌شود.
- commit دوباره current project version را بررسی می‌کند.
- commit صرفاً version snapshot و active revision pointer را تغییر می‌دهد؛ workspace mutation در این batch انجام نمی‌شود.
- هیچ authority دوم برای filesystem/workspace mutation ایجاد نمی‌شود.

## Failure Semantics

موارد زیر fail-closed هستند:

- invalid planning result
- target identity mismatch
- unresolved conflict
- stale current version
- duplicate idempotency key
- invalid transaction transition
- commit against a stale current version

در failure پیش از commit، active project version نباید تغییر کند.

## Tests

`backend/tests/test_project_revision_admission.py` موارد زیر را پوشش می‌دهد:

- preview → STAGED
- STAGED → APPLIED → VERIFIED → COMMITTED
- unresolved conflict
- stale current version
- idempotency collision
- commit-time stale-version recheck

## Out of Scope

- filesystem/workspace mutation
- regeneration واقعی artifact/file
- اجرای task graph
- اجرای verification engine
- automatic conflict merge
- arbitrary revision execution orchestration

این موارد در sliceهای بعدی بررسی می‌شوند.
