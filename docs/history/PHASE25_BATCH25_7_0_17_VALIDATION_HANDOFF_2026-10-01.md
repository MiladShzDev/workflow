### Runtime stale-response guard added

The response observer now rejects a configured response candidate of at least 12 normalized characters if that text already exists in the pre-submit page baseline. A focused regression test covers the observed stale response `You said: Say hello`. This prevents false success but does not guarantee submit itself worked. Local Flutter validation and repeat real smoke remain pending.


## 2026-10-02 — Real smoke exposed stale submit selector and stale response acceptance

The latest real smoke is **not accepted**. One provider received the capability probe in its composer but response observation selected the old UI text `You said: Say hello`. A second provider failed because its generated selector `[id="_r_6k_"]` had disappeared after a rerender.

Code changes on the current branch:
- stable semantic attributes are preferred over element IDs;
- common generated React IDs are rejected;
- calibration snapshots eligible response text before the observed submit;
- calibration only accepts a new response node or changed text in an existing node;
- attribute-only mutations do not establish response transition.

The focused test file has assertions for these safeguards. Developer-machine validation has not yet been rerun on this head. Next: `flutter analyze`, focused Desktop tests, then repeat real smoke and inspect actual capability response plus persisted profile.

PR #288 stays DRAFT.

## 2026-10-02 — Phase 25.7.0.17 — Desktop validation PASS after WebKit hardening

Latest developer-machine evidence:
- `flutter analyze`: **PASS — No issues found**.
- Focused Desktop tests: **26/26 PASS**.
- Current branch head validated: `2367e0a21fb7696f0ec52777f17e331c936a6133`.

The previous real-smoke calibration bootstrap failure remains a historical failure and is not accepted. The next real smoke must be run against this current validated head.

Required proof:
1. WebView calibration starts successfully.
2. One real user message produces behavioral evidence.
3. A version-2 `configuration.web_interaction` profile is persisted.
4. A second automated MYAGENT request succeeds using that generated profile.

PR #288 remains **DRAFT** until all four are proven.

## 2026-10-02 — Phase 25.7.0.17 — First real Desktop smoke blocked at calibration bootstrap

The first developer-machine real Desktop smoke reached the WebView and completed navigation, but calibration never started successfully. `WebInteractionDiscoveryService.start()` raised:

`PlatformException(FWFEvaluateJavaScriptError, Failed evaluating JavaScript., Instance of 'NSError', null)`.

Observed against the current WebView path before the hardening commit. No profile or second automated request was accepted.

Hardening applied in the calibration script:
- conservative JavaScript/DOM surface for macOS WebKit;
- `document.body || document.documentElement` as observer root;
- guarded listener/observer installation;
- runtime error capture in calibration state;
- no vendor-specific behavior introduced.

Internal generated-script checks after the fix:
- JavaScript syntax parse: **PASS**;
- initial execution against a mock DOM: **PASS**.

Next acceptance step: developer-machine `flutter analyze` + focused Desktop tests on the new head, then repeat the real arbitrary-provider smoke.

## 2026-10-01 — Phase 25.7.0.17 — Revised Desktop validation PASS

Developer-machine evidence now includes:
- Backend focused suite: **33/33 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS**.
- Baseline-to-HEAD diff check: **PASS**.
- `flutter analyze`: **PASS — No issues found**.
- Focused Desktop suite: **26/26 PASS**.
- Validation ran after `git pull --ff-only` against the corrected branch head following commit `7610d3ceb77f9534bc4390555a3ebd5763f50125`.
- The prior Desktop lint and calibration-session-key test failures are resolved.

Remaining acceptance gate:
- real Desktop smoke with a completely arbitrary, non-vendor-named Provider ID/domain;
- one real user calibration message inside the WebView;
- generated and persisted `configuration.web_interaction` version 2 behavioral profile;
- second automated request succeeding through that generated profile.

PR #288 remains **DRAFT / OPEN**. Do not mark Batch validated, exit DRAFT, or merge until the real smoke passes.

## 2026-10-01 — Phase 25.7.0.17 — Behavioral calibration architecture revision

The Batch scope was expanded within the same Web interaction boundary after the manual-selector design was reviewed.

Current architecture:

`Add Provider → WebView → behavioral calibration → generated interaction profile → persisted ProviderDefinition → automatic runtime`

Key decisions:
- Remove manual Web Interaction fields from Add/Edit Provider.
- Require one real user message during initial calibration for every new Web Provider.
- Observe input events, actual click/Enter submission and response DOM mutation inside the live WebView.
- Persist the generated interaction as `configuration.web_interaction` version 2 with bounded selectors, action, response contract, confidence and evidence.
- Fail closed before calibration and re-calibrate when a profile becomes stale.
- Remove MYAGENT's internal login confirmation/readiness gate.

The previously recorded 31/31 backend and 22/22 Desktop focused PASS results belong to the superseded manual-selector implementation and must be rerun.


## 2026-10-01 — Backend focused validation resolved

The backend validation blockers are resolved.

Developer-machine evidence:
- Focused backend suite: **31/31 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS**.
- Baseline-to-HEAD `git diff ... --check`: **PASS**.
- Non-failing `datetime.utcnow()` deprecation warning observed in `provider_connection.py`.

Current status:
- PR #288: **DRAFT / OPEN**.
- Batch 25.7.0.17: **implementation + focused local validation complete**.
- Remaining acceptance gate: **real Desktop smoke with a completely arbitrary non-vendor Provider ID/domain using only the declarative `web_interaction` contract**.


## 2026-10-01 — Desktop focused validation resolved

The previous Desktop validation failures are resolved.

Developer-machine evidence:
- `flutter analyze`: **PASS — No issues found**.
- Focused Desktop suite: **22/22 PASS**.
- `git pull --ff-only` advanced the branch to `ffe65cb40ee2e81f140dcf5d037a5bb975ddc270`.

The two test regressions were corrected at the test-contract layer:
- generic submit strategy ordering assertions are anchored to the generic fallback section;
- declarative interaction assertions validate the JSON-encoded `web_interaction` configuration embedded into the script.

No vendor-specific production runtime behavior was restored.

Remaining steps are backend validation and the required real arbitrary-provider Desktop smoke before Batch validation / PR readiness.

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
