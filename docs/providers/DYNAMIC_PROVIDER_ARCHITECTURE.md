# Dynamic Provider Architecture

## هدف

MYAGENT باید پس از نصب بدون Provider پیش‌فرض قابل اجرا باشد و کاربر بتواند هر تعداد Provider داده‌ایِ مجاز را از داخل برنامه اضافه، ویرایش، فعال، غیرفعال، مرتب و حذف کند.

## اصول

- Providerها نباید به‌صورت ثابت در UI یا Agent Core ثبت شوند.
- تعریف Provider از پیاده‌سازی Adapter جدا است.
- حذف یا ویرایش Provider نباید execution evidence غیرقابل‌تغییر را حذف یا تغییر دهد.
- اطلاعات حساس مانند رمز، cookie و token در manifest یا log ذخیره نمی‌شوند.
- افزودن Provider داده‌ای به معنای اجرای کد دلخواه نیست.
- Providerهای اجرایی آینده فقط با manifest، مجوزهای صریح، اعتمادسنجی و sandbox مجاز خواهند بود.

## انواع Provider

- `web`: نمایش Provider در WebView با login تعاملی کاربر.
- `api`: اتصال از طریق Adapter معتبر API.
- `local`: اتصال به runtime مدل محلی.
- `custom`: تعریف داده‌ای یا Adapter نصب‌شده و مورد اعتماد.

## مدل مفهومی

```text
Provider Definition → Provider Registry → Provider Adapter → Runtime
                                      └→ Dynamic Desktop UI
```

هر نمونه Provider دارای شناسه مستقل است؛ بنابراین چند حساب یا چند پیکربندی از یک سرویس قابل پشتیبانی است.

## Persistence و API

تعریف‌های Provider در یک store نسخه‌دار JSON نگهداری می‌شوند. نبودن فایل store معادل نصب تازه و بدون Provider است. نوشتن store به‌صورت atomic انجام می‌شود تا قطع فرآیند در میانه write فایل قبلی را خراب نکند.

API مدیریتی در `/api/v1/provider-definitions` عملیات زیر را ارائه می‌کند:

- list با امکان حذف Providerهای disabled از نتیجه
- create
- update
- enable / disable
- reorder
- delete

فیلدهای metadata و configuration از secretها جدا هستند و `ProviderDefinition` کلیدهای secret-like را رد می‌کند. این store محل نگهداری credential نیست؛ credentialها از طریق abstraction مربوط به Secret Store مدیریت می‌شوند.

## چرخه‌حیات Web Provider

برای Web Provider در Desktop:

```text
idle
  ↓
loading
  ↓
authRequired
  ↓
ready
```

مسیرهای failure/disconnect نیز وجود دارند:

```text
loading → error
ready/authRequired → disconnected
```

پس از ثبت موفق runtime، Provider در وضعیت `authRequired` قرار می‌گیرد. کاربر login را مستقیماً داخل WebView انجام می‌دهد و MYAGENT credential را مشاهده یا استخراج نمی‌کند. سپس کاربر صریحاً وضعیت login را تأیید می‌کند و runtime به `ready` می‌رود. ارسال prompt از UI فقط در `ready` مجاز است.

`markAuthenticated` بدون runtime registration اجازه transition به `ready` نمی‌دهد. این guard مانع از آن می‌شود که صرفاً با کلیک UI، یک runtime ثبت‌نشده usable فرض شود.

تشخیص خودکار login از DOM/cookie و login automation provider-specific در این slice وجود ندارد. Session persistence به قابلیت WebView و سیستم‌عامل واگذار می‌شود.

## امنیت و پلتفرم

- secretها باید در macOS Keychain یا Windows Credential Manager نگهداری شوند.
- WebView login باید user-driven باشد و MYAGENT نباید credential را استخراج کند.
- همه Provider outputها untrusted هستند و از Semantic Layer و ActionValidator عبور می‌کنند.
- طراحی باید مستقل از macOS و Windows باشد.
- Provider status یک presentation/runtime boundary است و نباید credential یا execution evidence را تغییر دهد.

## محدوده فعلی

تعریف‌های dynamic، persistence، API، runtime Web adapter و Desktop lifecycle management پیاده‌سازی شده‌اند. این slice authentication state را به‌صورت صریح به Desktop runtime اضافه می‌کند: `authRequired` پس از registration و `ready` فقط پس از تأیید صریح کاربر.

موارد خارج از این slice:

- تشخیص خودکار login بر اساس محتوای Provider.
- استخراج credential/cookie/token.
- login automation provider-specific.
- runtime adapter کامل برای `api`، `local` و `custom`.
- executable provider plugins.
