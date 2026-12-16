# Phase 23.7.1 — Durable Operation Intent & Identity Contract

## 1. Operation identity

Crash-sensitive execution یک identity پایدار دارد که به این tuple متصل است:

`project_id, workspace_id, task_id, plan_id, plan_revision_id, execution_lineage_id, operation_id, action_name, parameters_fingerprint, attempt`

تمام فیلدهای identity باید bounded و non-empty باشند؛ مگر فیلدی که contract صراحتاً optional اعلام کند.

## 2. Canonicalization

Action name باید از `ActionProtocol.canonical_name()` عبور کند. Parameters باید canonical و immutable snapshot شوند. Fingerprint باید deterministic باشد و تغییر در parameters را قابل تشخیص کند.

## 3. Durable intent

Intent record حداقل باید وضعیت `INTENDED` را نگه دارد و پیش از side effect persist شود.

Intent persistence با lifecycle checkpoint یکی نیست و حذف checkpoint نباید intent را حذف کند.

## 4. Conflict rules

- همان identity + همان canonical payload → همان operation intent.
- همان identity + payload متفاوت → conflict و fail-closed.
- همان operation_id با binding متفاوت → conflict و fail-closed.
- stale/mismatched project/workspace/task/revision/lineage → fail-closed.

## 5. Restart

Rehydration باید identity و immutable payload را بدون reset یا regeneration برگرداند.

## 6. Authority

Operation intent store execution authority نیست. اجرای واقعی فقط از مسیر:

`ActionProtocol → ActionValidator → ActionExecutor`

و orchestration فقط از مسیر `ProjectExecutionLoop` باقی می‌ماند.

## 7. Scope boundary

این قرارداد هنوز تعیین نمی‌کند که operation اجرا شده، موفق، ناموفق یا UNKNOWN است. outcome و recovery در Batch 23.7.3 قرار دارند.

## 8. Validation

Focused tests، regression tests، compileall، diff-check و local validation evidence الزامی است. GitHub Actions معیار acceptance نیست.
