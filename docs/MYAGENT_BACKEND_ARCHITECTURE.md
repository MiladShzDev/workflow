# MYAGENT — Backend Architecture & Implementation Guide

## 1. Scope

مرجع فنی Backend برای FastAPI، Agent Core، Local Agent، Request lifecycle، Provider execution، Semantic/Action pipeline، persistence، observability و security.

## 2. لایه‌ها

```text
FastAPI API
   ↓
Request / Application Services
   ↓
Agent Core
   ├─ Intake / Classification / Planning
   ├─ Provider Routing
   ├─ Provider Execution
   ├─ Response Parsing
   ├─ Semantic Analysis
   └─ Decision/Aggregation
   ↓
Local Agent
   ├─ ActionPlanner
   ├─ ActionProtocol
   ├─ ActionValidator
   ├─ ActionExecutor
   ├─ ActionRegistry
   └─ FileSystemManager
   ↓
Workspace
```

## 3. Request lifecycle

`RequestStateManager` منبع مرکزی state است و `RequestStore` persistence را نگه می‌دارد. Request دارای UUID است.

```text
created → queued → running → completed
                     ├→ failed
                     └→ cancelled
```

`RequestWorker`:

- execution concurrency را با `asyncio.Semaphore` محدود می‌کند.
- مقدار پیش‌فرض concurrency برابر 2 است.
- `MYAGENT_MAX_CONCURRENT_REQUESTS` قابل تنظیم است.
- انتظار semaphore در `queued` می‌ماند.
- cancellation در queued و running پشتیبانی می‌شود.
- timeout execution با `MYAGENT_REQUEST_TIMEOUT_SECONDS` کنترل می‌شود.
- semaphore در همه مسیرهای terminal آزاد می‌شود.

## 4. Provider execution

Providerها فقط generation/reasoning انجام می‌دهند.

`MultiProviderExecutor`:

- Providerها را deduplicate می‌کند.
- fan-out را با concurrency محدود اجرا می‌کند.
- exception هر Provider را به failed result تبدیل می‌کند.
- action اجرا نمی‌کند.
- cancellation را swallow نمی‌کند.

## 5. Decision/Aggregation

`DecisionAggregator` قرارداد canonical برای انتخاب نتیجه دارد.

ویژگی‌های contract:

- `contract_version = 1`
- `consensus` و `no_consensus`
- `support`
- `successful_provider_count`
- `failed_provider_count`
- `partial_failure`
- `providers` و `failed_providers`
- `candidate_results`
- `selection.strategy = majority_support_then_input_order`

Winner با بیشترین support انتخاب می‌شود؛ tie بر اساس input order حل می‌شود. Actionها merge نمی‌شوند و فقط actionهای winner downstream می‌روند.

اگر هیچ Provider موفق نباشد، aggregation fail-closed است.

## 6. Semantic → Action pipeline

```text
Provider Response
 ↓
Response Contract Validation
 ↓
SemanticAnalyzer / IntentConverter / ActionMapper
 ↓
Canonical ActionProtocol
 ↓
ActionValidator
 ↓
ActionExecutor
 ↓
Workspace
```

`ActionProtocol` مرز canonicalization است؛ membership/authorization نهایی Action در downstream validation/execution تعیین می‌شود.

Explanation-only response باید بدون Action باقی بماند.

## 7. Security boundary

- Provider output trusted نیست.
- ActionRegistry تنها منبع Actionهای مجاز است.
- pathها باید داخل Workspace canonical شوند.
- absolute path، parent traversal و symlink escape باید reject شوند.
- command execution با argument list و `shell=False` انجام شود.
- destructive commandهای ممنوع reject شوند.
- secrets در log و source قرار نگیرند.
- هیچ filesystem mutation خارج از Local Agent مجاز نیست.

## 8. Persistence & observability

- Request persistence در `data/requests` است.
- History از `RequestStateManager.list_requests()` ارائه می‌شود.
- Metrics collector مشترک process-level و thread-safe است.
- `GET /api/v1/metrics/requests` read-only است.
- `GET /api/v1/task` برای History استفاده می‌شود.

Metrics باید بر اساس lifecycle واقعی محاسبه شوند؛ queued/cancelled قبل از execution duration مصنوعی ندارند.

## 9. تست و validation

برای تغییرات Backend، ابتدا validation مستقیم و محدود اجرا شود؛ سپس integration/E2E فقط در صورت نیاز.

Regression فعلی Multi-Provider:

```bash
cd /Users/milad/Documents/Develop/myagent/backend
source .venv/bin/activate
python -m unittest \
  tests/test_decision_aggregator.py \
  tests/test_multi_provider_executor.py \
  tests/test_execution_engine_multi_provider.py
```

آخرین validation ثبت‌شده:

```text
Ran 14 tests in 0.056s
OK
```

## 10. فایل‌های کلیدی فعلی

```text
backend/agent/core/decision_aggregator.py
backend/agent/execution/multi_provider_executor.py
backend/agent/execution/execution_engine.py
backend/agent/execution/request_worker.py
backend/agent/core/request_metrics.py
backend/api/metrics.py
backend/tests/test_decision_aggregator.py
backend/tests/test_multi_provider_executor.py
backend/tests/test_execution_engine_multi_provider.py
```

## 11. قواعد توسعه Backend

- قبل از تغییر، فایل واقعی Repository خوانده شود.
- API/contract موجود بدون دلیل شکسته نشود.
- concurrency، timeout و cancellation همزمان بررسی شوند.
- duplicate execution و orphan task ممنوع است.
- هر تغییر باید test evidence داشته باشد.
- commitها کوچک و موضوعی باشند.
