# Dynamic Provider Architecture

## هدف

MYAGENT باید پس از نصب بدون Provider پیش‌فرض قابل اجرا باشد و کاربر بتواند هر تعداد Provider داده‌ایِ مجاز را از داخل برنامه اضافه، ویرایش، فعال، غیرفعال، مرتب و حذف کند.

## اصول

- Providerها نباید به‌صورت ثابت در UI یا Agent Core ثبت شوند.
- تعریف Provider از پیاده‌سازی Adapter جدا است.
- `ProviderRegistry` تنها منبع حقیقت برای Providerهای کاربر است.
- `ProviderManager` فقط registry runtime است و نباید منبع ایجاد Providerهای vendor-specific باشد.
- runtime adapter باید بر اساس `ProviderDefinition` و قرارداد declarative ساخته شود.
- افزودن Provider نباید کد دلخواه کاربر را اجرا یا generate کند.
- حذف یا ویرایش Provider نباید execution evidence غیرقابل‌تغییر را حذف یا تغییر دهد.
- اطلاعات حساس مانند رمز، cookie و token در manifest یا log ذخیره نمی‌شوند.

## انواع Provider

- `web`: نمایش Provider در WebView با interaction discovery رفتاری. MYAGENT login را اجباری نمی‌کند.
- `api`: اتصال از طریق runtime HTTP declarative.
- `local`: اتصال به endpoint/runtime محلی از طریق همان قرارداد HTTP declarative.
- `custom`: فقط در صورت انتخاب یک adapter manifest معتبر و مورد اعتماد؛ در غیر این صورت fail-closed.

## مدل مفهومی

```text
Provider Definition
      ↓
Provider Registry
      ↓
Runtime Adapter Factory
      ↓
Provider Manager
      ↓
Provider Bridge
      ↓
Provider Runtime
```

هیچ vendor ID یا endpoint مشخصی در composition root لازم نیست. Provider ID تعریف‌شده توسط کاربر، runtime identity است.

## Runtime Adapter Factory

Factory تنها از قراردادهای runtime پشتیبانی‌شده استفاده می‌کند:

| Provider Type | Runtime |
|---|---|
| web | `DynamicWebProvider` |
| api | `DynamicHTTPProvider` |
| local | `DynamicHTTPProvider` |
| custom | فقط adapter manifest پشتیبانی‌شده مانند `http_json` |

Providerهای custom که manifest پشتیبانی‌شده ندارند هرگز به runtime executable تبدیل نمی‌شوند.

## Lifecycle

پس از create/update/enable، Registry بلافاصله با `ProviderManager` synchronize می‌شود و adapter مناسب همان لحظه ساخته یا بازسازی می‌شود. پس از disable/delete، runtime instance حذف می‌شود.

برای Web Provider:

```text
idle → loading → ready
             ↓
      behavioral calibration
             ↓
      interaction-ready
```

`ready` فقط به معنی آماده بودن controller و Provider bridge است. اجرای خودکار request تا زمانی که یک behavioral interaction profile معتبر ساخته نشده باشد مجاز نیست.

کاربر بعد از باز شدن WebView یک پیام واقعی را داخل Provider ارسال می‌کند. runtime با input/click/Enter و DOM mutation profile interaction را تولید می‌کند. Login بخشی از lifecycle MYAGENT نیست.

برای API/Local runtime، readiness بر اساس endpoint و adapter contract است و وابسته به WebView نیست.


## امنیت

- secretها در macOS Keychain یا Windows Credential Manager نگهداری می‌شوند.
- Provider configuration محل credential نیست.
- credential resolver تنها مرز دسترسی به secretهاست.
- افزودن Provider به معنای اجرای کد دلخواه نیست.
- custom executable/plugin آینده فقط با manifest معتبر، trust verification و sandbox مجاز خواهد بود.
- همه Provider outputها untrusted هستند و از Semantic Layer و ActionValidator عبور می‌کنند.

## Persistence و API

تعریف‌های Provider در store نسخه‌دار JSON نگهداری می‌شوند. نبودن فایل store معادل نصب تازه و بدون Provider است. API مدیریتی `/api/v1/provider-definitions` عملیات list/create/update/enable/disable/reorder/delete را ارائه می‌کند.

## Compatibility

کلاس‌های vendor-specific قدیمی می‌توانند برای compatibility یا test fixtures باقی بمانند، اما composition root آن‌ها را seed نمی‌کند و `GET /api/v1/providers` نباید آن‌ها را به‌عنوان Provider کاربر نمایش دهد.

## تعامل Declarative Web

Web Provider علاوه بر endpoint و metadata می‌تواند `configuration.web_interaction` داشته باشد. این قرارداد selectorهای composer، selectorهای submit، action ارسال و selectorهای response را تعریف می‌کند و Desktop یک interaction runtime عمومی را بر اساس آن اجرا می‌کند.

برای جزئیات: `docs/providers/WEB_PROVIDER_INTERACTION_CONTRACT.md`.

## محدوده

Dynamic Provider platform definition-driven است و runtime adapterهای generic برای Web و HTTP API/Local را ایجاد می‌کند. custom runtime بدون manifest معتبر fail-closed است. هیچ vendor ID، domain یا adapter class مشخصی منبع runtime interaction نیست.


## Web Interaction Extractor — dependency boundary

The supplied Web Interaction prototype was audited before adoption. Its `extractor.js` is self-contained browser JavaScript and does not import or fetch external runtime packages. The prototype's Python wrapper is **not** adopted by Desktop runtime because it requires external packages including Playwright and Anthropic.

MYAGENT therefore runs the extractor directly inside the already-authenticated Provider WebView and keeps classification/calibration logic in the Desktop process. No second browser, localhost analysis service, Playwright process, or vendor-specific SDK is introduced by this integration.

The calibration path is:

```text
Live Provider WebView
      ↓
bundled extractor.js
      ↓
semantic DOM facts + stable locators
      ↓
behavioral input / submit / response observation
      ↓
Desktop classifier
      ↓
Interaction Profile v2
```
