# Phase 12 Slice 12.4 — Bounded Mission / Task / Provider Memory Interfaces

## Scope

این slice یک memory boundary کوچک و deterministic برای سه scope اصلی Phase 12 تعریف می‌کند:

- Mission memory
- Task memory
- Provider memory

قرارداد اصلی شامل MemoryEntry، MemoryQuery، MemoryScope و BoundedMemoryStore است. Store فعلی in-memory است و به‌عنوان implementation مرجع برای contract tests استفاده می‌شود.

## Data Boundary

Memory فقط identifier، summary، timestamp و tags محدود را نگهداری می‌کند. Credential، token، cookie، password، secret value و raw provider session data جزو contract نیستند.

subject_id باید دقیقاً با scope متناظر یکی باشد:
- MISSION → mission_id
- TASK → task_id
- PROVIDER → provider_id

## Bounds

- کل memory حداکثر 256 entry دارد.
- برای هر subject حداکثر 32 entry نگهداری می‌شود.
- query حداکثر 64 entry برمی‌گرداند.
- summary حداکثر 4000 کاراکتر است.
- tags حداکثر 16 مورد و هر tag حداکثر 64 کاراکتر است.
- eviction بر اساس قدیمی‌ترین (created_at, id) به‌صورت deterministic انجام می‌شود.
- query بر اساس جدیدترین (created_at, id) به‌صورت deterministic مرتب می‌شود.

## Interface Boundaries

Memory store:
- provider را اجرا نمی‌کند.
- task را retry نمی‌کند.
- health/quota را mutate نمی‌کند.
- credential یا session را inspect نمی‌کند.
- Workspace را mutate نمی‌کند.
- ExecutionEngine را دور نمی‌زند.
- Planner/Recovery را فعال نمی‌کند.

این slice persistence durable یا semantic retrieval را تعریف نمی‌کند؛ persistence آینده باید contract همین boundary را حفظ کند و سقف منابع را صریح نگه دارد.

## API

append(entry) برای ثبت یک memory entry محدود.
query(MemoryQuery(...)) برای خواندن memory یک scope/subject با limit و tag filter.
clear_subject(scope, subject_id) برای پاک‌سازی memory همان subject.

MemoryEntry immutable است و timestamp باید timezone-aware باشد.
