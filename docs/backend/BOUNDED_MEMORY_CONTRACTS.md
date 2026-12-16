# Phase 12 Slice 12.4 — Bounded Mission / Task / Provider Memory Contracts

## Scope

این slice فقط memory boundary قراردادی برای autonomous orchestration را اضافه می‌کند:

- `MemoryEntry`
- `MemoryQuery`
- `MemoryStore`
- `BoundedMemoryStore`
- `MissionMemory`
- `TaskMemory`
- `ProviderMemory`

Memory در این مرحله فقط برای نگهداری fact/summaryهای کوچک، immutable و non-secret است. این slice هنوز persistence دائمی، semantic retrieval، vector search، planner، scheduler، retry/recovery یا execution orchestration را اضافه نمی‌کند.

## Memory scopes

هر entry دقیقاً به یکی از scopeهای زیر تعلق دارد:

- `mission` — facts مربوط به mission
- `task` — facts مربوط به یک task
- `provider` — observations/history مربوط به یک provider

Wrapperهای typed (`MissionMemory`، `TaskMemory` و `ProviderMemory`) مانع ثبت entry در scope یا ID اشتباه می‌شوند.

## Contract

`MemoryEntry` شامل:

- immutable `entry_id`
- `scope` و `scope_id`
- bounded `summary`
- provenance در `source`
- timezone-aware `created_at`
- bounded unique tags
- confidence بین 0 و 1

این مدل عمداً فیلدی برای credential، token، cookie، provider session یا execution authority ندارد. تولیدکننده memory همچنان مسئول ارسال نکردن secret value است.

## Bounds and determinism

- summary حداکثر 4000 کاراکتر است.
- حداکثر 16 tag برای هر entry مجاز است و هر tag حداکثر 64 کاراکتر است.
- query limit حداکثر 64 است.
- `BoundedMemoryStore` به‌صورت پیش‌فرض حداکثر 256 entry در هر scope و 4096 entry در کل نگه می‌دارد.
- هنگام عبور از bound، قدیمی‌ترین entry با ترتیب deterministic `(created_at, entry_id)` حذف می‌شود.
- query بر اساس `(created_at, entry_id)` به‌صورت deterministic از جدیدترین به قدیمی‌ترین مرتب می‌شود.
- duplicate `entry_id` رد می‌شود.
- query فقط همان scope و scope ID را می‌بیند.

## Architecture boundaries

Memory store:

- Provider را اجرا نمی‌کند.
- Task را retry یا recover نمی‌کند.
- Workspace را mutate نمی‌کند.
- credential یا secret store را inspect نمی‌کند.
- ExecutionEngine را bypass نمی‌کند.
- TaskGraph یا Mission lifecycle را mutate نمی‌کند.
- autonomous loop یا unbounded retention ایجاد نمی‌کند.

این contract می‌تواند در sliceهای بعدی به عنوان evidence/history input برای Planner، Verification و bounded recovery استفاده شود؛ اما تصمیم اجرایی یا mutation authority در memory قرار نمی‌گیرد.

## Validation

Focused tests در `backend/tests/test_memory_contracts.py`:

- immutability و field bounds
- query bound
- scope isolation
- typed memory wrappers
- per-scope eviction
- global eviction
- duplicate ID rejection
- deterministic ordering/tag filtering
- timezone-aware timestamp helper

Acceptance نهایی این slice ثبت شده است. Validation روی main با compileall، focused memory contracts 8/8، full backend 487/487 با 2 skipped و git diff --check همگی PASS شد. Merge/fix commit نهایی: 1cafcc1e52969f69f9dd354aacff7351108fa1b2.
