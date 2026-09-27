# Crash-Safe & Side-Effect-Aware Execution Recovery Contract

## Purpose
این قرارداد مرز durable recovery برای operationهایی را تعریف می‌کند که ممکن است پیش از crash یک side effect خارجی ایجاد کرده باشند.

## Core model
هر operation حساس به crash باید durable record با identity صریح داشته باشد: project_id، workspace_id، task_id، plan_id، plan_revision_id، execution_lineage_id، operation_id و bounded attempt.

Lifecycle outcome: `NOT_STARTED | IN_PROGRESS | SUCCEEDED | FAILED | UNKNOWN`.

Intent باید قبل از شروع side effect persist شود و restart نباید identity یا attempt را reset کند.

## Authority
Mutation فقط از مسیر `ActionProtocol → ActionValidator → ActionExecutor` مجاز است. Operation recovery record فقط state/evidence را نگهداری و classification می‌کند؛ خود record execution authority نیست. `ProjectExecutionLoop` تنها orchestration authority باقی می‌ماند.

## Recovery rules
- `SUCCEEDED`: operation دوباره اجرا نمی‌شود.
- `FAILED`: existing bounded recovery policy تعیین‌کننده است.
- `NOT_STARTED`: فقط با evidence معتبر می‌تواند اجرا شود.
- `UNKNOWN`: retry خودکار ممنوع؛ reconciliation یا fail-closed لازم است.
- malformed/stale/mismatched identity: fail-closed.

## Side-effect classes
Supported operations باید evidence-based در یکی از این کلاس‌ها قرار گیرند: `IDEMPOTENT`, `RETRY_SAFE`, `RECONCILIATION_REQUIRED`, `CONFIRMATION_REQUIRED`.

Classification ناشناخته یا بدون evidence قابل قبول، retry-safe فرض نمی‌شود.

## Reconciliation
Reconciliation فقط بر اساس evidence قابل مشاهده انجام می‌شود و باید بتواند effect absent، effect present و effect unknown را تفکیک کند. Filesystem rollback، transactional filesystem و exactly-once arbitrary external systems خارج از قرارداد هستند.

## Invariants
1. durable intent قبل از side effect.
2. identity در restart ثابت.
3. known success بدون duplicate.
4. UNKNOWN بدون retry ضمنی.
5. stale revision/task/workspace fail-closed.
6. existing verification/recovery/replan budgets حفظ می‌شوند.
7. completed+verified evidence بی‌دلیل invalid نمی‌شود.
8. هیچ authority اجرایی جدید ایجاد نمی‌شود.

## Validation
هر Batch باید focused tests، regression suite، compileall، diff-check و validation log واقعی داشته باشد. Local developer-machine validation authoritative است و GitHub Actions acceptance evidence نیست.