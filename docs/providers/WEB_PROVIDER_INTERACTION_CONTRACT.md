## Automated response freshness guard

At runtime, a response candidate of at least 12 normalized characters that already appears in the pre-submit full-page baseline is rejected as stale. This prevents an existing response node from being accepted as the answer to the current request. It is a fail-closed guard: if no new response arrives, the request must fail/timeout rather than report the prior response as success.


## 2026-10-02 — Calibration reliability corrections

Real Desktop smoke exposed two false-positive modes: generated SPA IDs can become stale after a rerender, and a pre-existing response node can be mistaken for the response to the calibration message.

The discovery implementation now:
- prefers unique semantic attributes (`data-testid`, `data-test`, `name`, `aria-label`) before IDs;
- rejects common generated React IDs such as `_r_6k_` rather than persisting them as stable selectors;
- snapshots eligible response-node text before the observed submit action;
- requires the selected response node to be new or its text to differ from the pre-submit baseline;
- observes child/text mutations instead of treating unrelated attribute mutations as response evidence.

These safeguards reduce stale-profile and stale-response acceptance. They do not yet constitute real-smoke acceptance; developer-machine validation and a fresh real Desktop run are required.

# Behavioral Web Provider Interaction Discovery Contract

## هدف

هر Web Provider که کاربر تعریف می‌کند باید بدون شناخت vendor، domain یا Provider ID خاص توسط runtime اجرا شود.

در این قرارداد کاربر selector یا submit control را وارد نمی‌کند. MYAGENT پس از ایجاد Provider، WebView را باز می‌کند و از کاربر می‌خواهد یک پیام واقعی را داخل Provider ارسال کند. runtime از input، اقدام ارسال و تغییر واقعی DOM شواهد interaction را استخراج می‌کند.

`ProviderDefinition.configuration.web_interaction` اکنون یک **system-generated behavioral interaction profile** است، نه یک فرم configuration دستی. برای profileهای نسخهٔ ۲، مقدار `discovery` می‌تواند `behavioral` (پروفایل‌های ذخیره‌شدهٔ قبلی) یا `extractor_behavioral` (پروفایل‌های تولیدشده توسط extractor جدید) باشد؛ هر دو در create، PATCH و read-back حفظ می‌شوند.

## جریان Lifecycle

```text
Add Provider
    ↓
Open WebView
    ↓
Start behavioral calibration
    ↓
User sends one real message inside Provider
    ↓
Observe input + click/Enter + response DOM transition
    ↓
Build bounded interaction profile
    ↓
Persist profile in ProviderDefinition.configuration
    ↓
Provider runtime becomes send-capable
```

برای Provider جدید، calibration باید با یک پیام واقعی کامل شود. تا زمانی که profile معتبر تولید نشده است، MYAGENT request خودکار به آن Web Provider ارسال نمی‌کند و fail-closed باقی می‌ماند.

## Profile تولیدشده

```json
{
  "web_interaction": {
    "version": 2,
    "discovery": "extractor_behavioral",
    "input_selectors": ["..."],
    "submit_selectors": ["..."],
    "submit_action": "click",
    "response_selectors": ["..."],
    "response_mode": "last_visible_text",
    "confidence": 1.0,
    "evidence": {
      "user_action_observed": true,
      "response_transition_observed": true
    }
  }
}
```

`submit_action` می‌تواند `click` یا `enter` باشد. برای `enter` الزام `submit_selectors` وجود ندارد.

Selectorها توسط runtime تولید و bounded می‌شوند. evidence شامل fingerprintهای محدود برای diagnostics و آینده‌نگری discovery است.

## Behavioral Discovery

Discovery از DOM داخل WebView و interaction واقعی کاربر استفاده می‌کند:

- input event برای شناسایی composer؛
- click capture برای شناسایی control واقعی ارسال، حتی وقتی target داخلی مثل SVG باشد؛
- keydown برای تشخیص ارسال با Enter؛
- MutationObserver برای مشاهده response transition؛
- visibility، element shape، semantics و stable selector generation برای ساخت profile.

هیچ Provider identity، vendor name یا endpoint host در تصمیم Discovery دخالت ندارد.

## اجرای بعد از Calibration

وقتی profile معتبر وجود دارد:

- input فقط از selector تولیدشده استفاده می‌شود؛
- submit فقط با action مشاهده‌شده اجرا می‌شود؛
- response فقط از response selector تولیدشده مشاهده می‌شود.

اگر profile دیگر معتبر نباشد یا selectorهای آن پیدا نشوند، execution fail-closed می‌شود و Provider باید دوباره calibration شود.

## Login

MYAGENT هیچ login requirement داخلی برای Web Provider ندارد.

- WebView می‌تواند یک سایت login‌شده یا anonymous را باز کند.
- MYAGENT credential را نمی‌خواند یا ذخیره نمی‌کند.
- آماده‌شدن runtime به تأیید کاربر برای «I am signed in» وابسته نیست.
- اگر خود Provider برای ارسال پیام login بخواهد، این یک شرط خود Provider است و بخشی از runtime readiness MYAGENT نیست.

## Compatibility

Profileهای declarative نسخه 1 برای compatibility داخلی قابل خواندن هستند، اما UI جدید آن‌ها را تولید نمی‌کند. Providerهای جدید فقط با behavioral calibration profile نسخه 2 فعال می‌شوند.

## Failure / Rediscovery

اگر interaction profile stale شود:

```text
interaction_not_found / response_not_found
        ↓
invalidate profile
        ↓
start calibration again
```

هیچ vendor-specific fallback برای جبران شکست calibration مجاز نیست.

## Security

- اجرای JavaScript فقط توسط runtime داخلی و bounded scriptهای MYAGENT انجام می‌شود.
- arbitrary JavaScript از configuration کاربر اجرا نمی‌شود.
- selectorها bounded و validate می‌شوند.
- credential در configuration ذخیره نمی‌شود.
- DOM و response داده untrusted هستند.
- calibration صرفاً شواهد interaction جمع می‌کند و هیچ Workspace mutation authority ایجاد نمی‌کند.