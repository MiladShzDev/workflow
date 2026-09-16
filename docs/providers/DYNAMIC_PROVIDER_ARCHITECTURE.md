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

فیلدهای metadata و configuration از secretها جدا هستند و `ProviderDefinition` کلیدهای secret-like را رد می‌کند. این store محل نگهداری credential نیست؛ secret-store بومی macOS/Windows در slice بعدی اضافه می‌شود.

## چرخه‌حیات

`configured → enabled/disabled → connecting → ready | login_required | error | disconnected`

Provider Manager مسئول registry، اعتبارسنجی، persistence، lifecycle و محدودیت منابع است. Provider Adapter مسئول اتصال همان نوع Provider است و حق mutation مستقیم Workspace را ندارد.

## امنیت و پلتفرم

- secretها باید در macOS Keychain یا Windows Credential Manager نگهداری شوند.
- WebView login باید user-driven باشد و MYAGENT نباید credential را استخراج کند.
- همه Provider outputها untrusted هستند و از Semantic Layer و ActionValidator عبور می‌کنند.
- طراحی باید مستقل از macOS و Windows باشد.

## محدوده فعلی

این slice قرارداد registry را به persistence نسخه‌دار و API مدیریتی متصل می‌کند، اما هنوز runtime adapterهای dynamic، secret-store بومی، UI مدیریت Provider و pluginهای اجرایی را پیاده‌سازی نمی‌کند.
