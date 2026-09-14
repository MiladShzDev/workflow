# Phase 10 — Request Recovery Policy

## هدف
تعیین و اعتبارسنجی رفتار `RequestStateManager` برای requestهایی که پس از process restart در وضعیت غیرterminal باقی مانده‌اند.

## یافته
`RequestStateManager` stateهای persisted را از `RequestStore` بارگذاری می‌کند، اما recovery باید بخشی صریح از startup lifecycle باشد؛ ساختن یک manager به‌تنهایی نباید side effect recovery داشته باشد.

## Policy
- `queued` و `running` پس از restart orphaned/interrupted محسوب می‌شوند.
- این requestها resume نمی‌شوند.
- هر دو به `failed` transition می‌شوند.
- response:
  - `success=false`
  - `status=failed`
  - `reason=Execution interrupted by process restart`
- requestهای terminal بدون تغییر باقی می‌مانند.
- `created` صرفاً به دلیل restart تغییر نمی‌کند.
- recovery idempotent است.
- این policy هیچ guarantee برای retry، rollback، resume یا exactly-once ایجاد نمی‌کند.

## Implementation
- `backend/agent/core/request_state.py`
- `recover_interrupted_requests()` یک operation صریح برای recovery است.
- `RequestStateManager.__init__()` recovery را خودکار اجرا نمی‌کند.
- `backend/core/agent_container.py` پس از ساخت `RequestStateManager`، recovery را در startup اجرا می‌کند و سپس `RequestWorker` را می‌سازد.
- recovery فقط stateهای `queued` و `running` را پردازش می‌کند.

## Regression Tests
- `backend/tests/test_request_state_recovery.py`
  1. running request پس از reload تا قبل از recovery حفظ می‌شود و سپس به failed تبدیل می‌شود.
  2. queued request پس از reload تا قبل از recovery حفظ می‌شود و سپس به failed تبدیل می‌شود.
  3. terminal request بدون تغییر باقی می‌ماند.
  4. recovery دوم هیچ تغییر اضافی ایجاد نمی‌کند.
- `backend/tests/test_request_worker_recovery_boundary.py`
  - requestهای recovered دوباره توسط `RequestWorker` submit نمی‌شوند.
- `backend/tests/test_request_recovery_late_response.py`
  - response قدیمی بعد از recovery نمی‌تواند request را از `failed` به `completed` برگرداند.
- `backend/tests/test_api_task_recovery.py`
  - API وضعیت recovered request را terminal نمایش می‌دهد.
  - cancel مجدد recovered request به worker ارسال نمی‌شود.

## Validation
Backend CI روی head نهایی branch:
- Commit: `9165397fe7b2fae924675ba17f4ab3a9f3062120`
- Workflow: `Backend CI`
- Run: `34826075726` (#500)
- Job: `103918436023` (`backend (3.12)`)
- Compile backend Python sources: PASS
- Backend unit tests: PASS

## Result
Recovery policy در لایه persistence، worker boundary و API validation شده است. رفتار production fail-closed است و Recovery فقط در startup lifecycle صریح AgentContainer اجرا می‌شود.

این PR هنوز merge نشده است.
