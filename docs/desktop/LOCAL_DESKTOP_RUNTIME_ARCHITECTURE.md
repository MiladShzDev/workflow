# معماری اجرای محلی MYAGENT و چرخهٔ Runtime

**وضعیت:** تصمیم معماری ثبت‌شده؛ پیاده‌سازی انتشار تولیدی و پذیرش End-to-End هنوز باز است.  
**تاریخ:** 2026-10-26

## تصمیم

MYAGENT یک برنامهٔ دسکتاپ نصب‌شونده برای Windows و macOS است. Flutter رابط دسکتاپ را ارائه می‌کند و FastAPI به‌صورت محلی روی همان کامپیوتر اجرا می‌شود. Runtime استنتاج (از جمله llama.cpp)، مدل‌های GGUF، تنظیمات و وضعیت نصب نیز روی دستگاه کاربر ذخیره می‌شوند. اجرای inference به سرویس مدل ابری وابسته نیست.

این تصمیم به معنی offline بودن همهٔ مراحل نیست: دریافت اولیه یا به‌روزرسانی Runtime و دانلود مدل می‌تواند به اینترنت نیاز داشته باشد. منبع انتشار فقط artifact و metadata امضاشده را میزبانی می‌کند؛ مدل روی سرور انتشار اجرا نمی‌شود.

## نمای معماری

```text
نصب‌کنندهٔ MYAGENT (Windows / macOS)
  ├─ Flutter Desktop UI
  └─ FastAPI محلی
       ├─ System Profile / Runtime Target Detection
       ├─ Runtime Acquisition + Signature/Hash Verification
       ├─ Managed Runtime (llama.cpp)
       ├─ Managed GGUF Models
       └─ Local App State / Logs / Install Operations

منبع انتشار HTTPS
  ├─ Signed Runtime Manifest / Catalog
  └─ Platform-specific Runtime Artifacts
```

## مرزهای محل ذخیره‌سازی

- فایل‌های ثابت برنامه و اجزای بسته‌بندی‌شده: در محل نصب برنامه یا bundle مربوط به سیستم‌عامل.
- Runtimeهای دریافت‌شده، مدل‌ها، وضعیت نصب، cache و داده‌های قابل تغییر: در فضای دادهٔ اختصاصی کاربر، نه در پوشهٔ نصب read-only.
- محل دقیق باید از قراردادهای موجود `ManagedInferenceStorage`، `MYAGENT_APP_STATE_ROOT` و launcher/supervisor هر سیستم‌عامل گرفته شود؛ مسیرهای قراردادی جدید نباید بدون بررسی کد معرفی شوند.
- نصب/به‌روزرسانی Runtime باید نسخه‌دار، قابل اعتبارسنجی و اتمیک باشد و نسخهٔ فعال قبلی را تا موفقیت health check حفظ کند.

## قرارداد انتشار

- هر ترکیب OS، معماری، ABI و backend باید artifact سازگار و مستقلاً بررسی‌شده داشته باشد؛ برای مثال macOS arm64/Metal و Windows x64 با backendی که واقعاً در artifact ساخته و آزموده شده است.
- Manifest باید به artifact واقعی، hash و اندازهٔ اندازه‌گیری‌شده، نسخه، ABI، محدودیت‌ها، provenance و metadata لازم اشاره کند.
- Manifest با Ed25519 امضا و در برنامه با public key مورد تأیید و allowlist میزبان‌ها بررسی شود.
- کلید خصوصی انتشار خارج از Repository و بستهٔ برنامه نگهداری می‌شود.
- میزبانی انتشار آنلاین است، اما اجرای Runtime و مدل محلی است.
- URL، hash، key ID، public key، trust domain یا نسخهٔ تولیدی نباید حدس زده یا ساختگی ثبت شوند.

## راه‌اندازی و وضعیت fail-closed

فایل `desktop/macos/Runner/runtime-acquisition-config.json` در حال حاضر عمداً `{}` است. تا وقتی میزبان واقعی انتشار، artifactهای بررسی‌شده، endpoint کاتالوگ، public key/key ID/trust domain و allowlist میزبان‌ها در مسیر release review تأیید نشده‌اند، دریافت تولیدی باید غیرفعال بماند. این سند به‌تنهایی acquisition را فعال نمی‌کند.

## ترتیب اجرایی بعدی

1. تعیین ماتریس رسمی سیستم‌عامل/معماری/backend و حداقل نسخه‌های پشتیبانی‌شده.
2. انتخاب میزبان HTTPS انتشار و endpoint پایدار Manifest.
3. ساخت و بازبینی artifact واقعی برای هر target؛ ثبت source revision و toolchain.
4. تولید و امضای Manifest واقعی با کلید محافظت‌شدهٔ انتشار.
5. واردکردن trust root و allowlist تأییدشده در resourceهای نسخهٔ برنامه؛ پیکربندی مسیر state از launcher بسته‌بندی‌شده.
6. اجرای تست‌های fail-closed و آزمون بسته‌بندی‌شده از دانلود تا فعال‌سازی و inference واقعی روی دستگاه تمیز.

## شواهد و وضعیت پذیرش

در Repository ابزارهای build/audit، آماده‌سازی و امضای Manifest و بخش‌هایی از installer وجود دارند. این موضوع معادل انتشار فعال یا پذیرش واقعی نیست. چک‌لیست `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md` مرجع وضعیت جزئیات و شواهد باقی می‌ماند؛ آزمون واحد به‌تنهایی اثبات‌کنندهٔ دانلود، نصب، فعال‌سازی و inference واقعی نیست.
