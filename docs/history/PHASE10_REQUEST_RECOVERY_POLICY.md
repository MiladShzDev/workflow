# Phase 10 — Request Recovery Policy

## هدف
تعیین و اعتبارسنجی رفتار `RequestStateManager` برای requestهایی که پس از process restart در وضعیت غیرterminal باقی مانده‌اند.

## یافته
`RequestStateManager` stateهای persisted را هنگام startup از `RequestStore` بارگذاری می‌کند، اما قبل از این تغییر recovery policy برای `queued`/`running` وجود نداشت. در نتیجه چنین requestهایی می‌توانستند بعد از restart در وضعیت non-terminal باقی بمانند بدون اینکه worker متناظر وجود داشته باشد.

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
- `recover_interrupted_requests()` در initialization اجرا می‌شود.
- recovery فقط stateهای `queued` و `running` را پردازش می‌کند.

## Regression Tests
`backend/tests/test_request_state_recovery.py`:
1. running request پس از reload به failed تبدیل می‌شود.
2. queued request پس از reload به failed تبدیل می‌شود.
3. terminal request بدون تغییر باقی می‌ماند.
4. recovery دوم هیچ تغییر اضافی ایجاد نمی‌کند.

## Validation
CI نهایی باید compile و کل backend unit tests را روی head این branch اجرا کند.

## Result
Production behavior اکنون fail-closed است؛ validation نهایی منوط به CI است.
