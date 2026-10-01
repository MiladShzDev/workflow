# Phase 25.7.0.17 — Handoff وضعیت validation — 2026-10-01

## هدف

Batch 25.7.0.17 برای حذف hardcodeهای vendor-specific از Web Provider runtime و تبدیل interaction به قرارداد declarative کاربرمحور تعریف و در PR #288 پیاده‌سازی شده است.

## Branch / PR

- Branch: `phase25-batch25-7-0-17-true-dynamic-provider-adapters-2026-10-01`
- PR: #288
- Base: `phase25-batch25-7-0-12-baseline-delta-response-observation-2026-10-01`
- Issue: #287
- PR status: **DRAFT / OPEN**
- وضعیت Batch: **IMPLEMENTED — developer-machine validation FAILED/PENDING**

## معماری نهایی مورد انتظار

منبع حقیقت Web interaction باید فقط:

`ProviderDefinition.configuration.web_interaction`

باشد.

این قرارداد شامل:
- `input_selectors`
- `submit_selectors`
- `submit_action` = `click` | `enter`
- `response_selectors`
- `response_mode` = `last_visible_text`

است.

Provider ID، endpoint host/domain، display name و vendor identity نباید در انتخاب interaction adapter نقش داشته باشند.

## تغییرات اعمال‌شده

Backend:
- اضافه‌شدن `agent/providers/web_interaction.py`
- validation bounded برای `web_interaction`
- اتصال validation به `ProviderDefinition`
- regression coverage برای arbitrary Provider ID و round-trip configuration
- حذف runtime/capability mapهای vendor-specific قدیمی

Desktop:
- انتقال `web_interaction` از Provider definition به `AIWebViewManager` و `WebViewBridgeService`
- submit runtime در صورت وجود قرارداد، فقط selector/action تعریف‌شده توسط همان Provider را اجرا می‌کند.
- response runtime در صورت وجود قرارداد، فقط `response_selectors` همان Provider را مشاهده می‌کند.
- UI ساخت/ویرایش Provider فیلدهای interaction configuration را ذخیره می‌کند.
- تست‌های vendor-specific قبلی به تست‌های arbitrary-provider تغییر داده شده‌اند.

## Validation واقعی developer machine

کاربر روی branch PR #288 این دستورات را اجرا کرد:

`python -m unittest tests.test_dynamic_provider_runtime tests.test_provider_definition_api tests.test_provider_capability_discovery`

نتیجه:
- **31 تست اجرا شد**
- **30 PASS / 1 FAIL**
- failure:
  `test_invalid_web_interaction_configuration_fails_closed`
- expected: HTTP **422**
- actual: HTTP **409**

بنابراین semantic failure درست تشخیص داده شده ولی mapping خطای API باید بررسی شود؛ هنوز نباید Batch را validated اعلام کرد.

`python -m compileall agent tests`
- **PASS**

`git diff --check`
- اجرا شد و در خروجی خطایی گزارش نشد.

`git diff phase25-batch25-7-0-12-baseline-delta-response-observation-2026-10-01...HEAD --check`
- باید پس از اتمام اصلاحات دوباره اجرا شود.

دستور `cd backend` در این اجرای validation اضافه و ناموفق بود، چون shell از قبل داخل `backend` بود؛ این خطا ارتباطی با محصول ندارد.

Flutter Analyze:
- **5 issue**
1. `_FakeAIWebViewManager.buildView` در `test/screens/provider_panel_lifecycle_test.dart` امضای قدیمی دارد و با پارامتر `interactionConfiguration` override معتبر نیست.
2. `claudeResponseScriptForTesting` حذف شده ولی `test/services/webview_bridge_service_submit_strategy_test.dart` هنوز آن را صدا می‌زند.
3. `claudeResponseFallbackNeededForTesting` حذف شده ولی همان test آن را در سه نقطه صدا می‌زند.

## قدم بعدی دقیق

1. علت 409/422 در `backend/api/provider_definitions.py` و validation exception mapping را بررسی و test را با قرارداد واقعی API همگام یا mapping را اصلاح کن؛ نباید صرفاً assertion را بدون بررسی قرارداد تغییر داد.
2. `_FakeAIWebViewManager.buildView` را با `interactionConfiguration` همگام کن.
3. testهای `webview_bridge_service_submit_strategy_test.dart` را از helperهای vendor-specific به helperهای generic تغییر بده و هیچ vendor-specific selector/behavior را دوباره به runtime برنگردان.
4. `flutter analyze` و focused Flutter tests را دوباره اجرا کن.
5. Backend، compileall و diff checks را تکرار کن.
6. سپس real smoke با یک Provider کاملاً arbitrary انجام بده؛ مثلاً ID و domain غیر vendor-named، با `web_interaction` واقعی.
7. فقط بعد از سبز شدن همه این موارد، PR #288 را از DRAFT خارج و Batch را validated اعلام کن.

## خط قرمز معماری

برای رفع validation **نباید** به runtime branchهایی مانند:
- `provider == "claude"`
- `provider == "chatgpt_web"`
- تشخیص `claude.ai`
- تشخیص `chatgpt.com`
- adapterهای vendor-specific

برگردیم.

هر اصلاح باید همچنان از `ProviderDefinition` و `web_interaction` همان Provider ناشی شود.

## اسناد canonical

- `docs/providers/WEB_PROVIDER_INTERACTION_CONTRACT.md`
- `docs/providers/DYNAMIC_PROVIDER_ARCHITECTURE.md`
- `docs/providers/RUNTIME_PROVIDER_INTEGRATION.md`
- این handoff: `docs/history/PHASE25_BATCH25_7_0_17_VALIDATION_HANDOFF_2026-10-01.md`
