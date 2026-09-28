# Phase 24.5.3.3 — Durable Revision Commit + Persistent Audit History

تاریخ: 2026-09-28

## Scope

این batch نقطه‌ی `VERIFIED → COMMITTED` را به تاریخچه‌ی persistent revision متصل می‌کند.

مسیر canonical:

    Revision Preview
      ↓
    Conflict / Version Admission
      ↓
    STAGED
      ↓
    APPLIED
      ↓
    VERIFIED
      ↓
    COMMITTED
      ├── immutable version snapshot
      ├── active version pointer
      └── append-only revision history

## Contract

- commit فقط برای transaction در وضعیت `VERIFIED` مجاز است.
- `RevisionHistoryEntry` باید دقیقاً با revision، change request، project، workspace و versionهای transaction منطبق باشد.
- history entry قبل از تغییر active pointer به‌صورت durable append می‌شود.
- history append-only است و update/delete ندارد.
- retry یک commit با همان history entry مجاز است و duplicate دقیق را idempotently می‌پذیرد.
- duplicate متناقض history fail-closed است.
- stale current version پیش از هر تغییر active pointer رد می‌شود.
- snapshot نسخه overwrite نمی‌شود مگر اینکه payload دقیقاً یکسان باشد.
- workspace/filesystem mutation همچنان خارج از این store است.

## Recovery Ordering

ترتیب durable commit:

1. version snapshot
2. revision history append
3. active version pointer
4. حذف staged record

اگر append history شکست بخورد، active pointer هنوز تغییر نکرده است و commit قابل retry است.

## Tests

`backend/tests/test_project_revision_admission.py` اکنون علاوه بر مسیر commit، وجود history persistent را نیز بررسی می‌کند.

## Out of Scope

- mutation واقعی workspace
- اجرای artifact/file regeneration
- اجرای task graph
- اجرای verification engine
- arbitrary-point execution orchestration
- rollback خودکار
