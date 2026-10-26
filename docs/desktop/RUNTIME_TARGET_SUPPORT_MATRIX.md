# ماتریس هدف‌های Runtime دسکتاپ MYAGENT

**وضعیت:** پیش‌نویس اجرایی برای بازبینی؛ هیچ targetی با این سند به‌تنهایی به‌عنوان پشتیبانی تولیدی اعلام نمی‌شود.  
**تاریخ:** 2026-10-26  
**مرجع معماری:** [LOCAL_DESKTOP_RUNTIME_ARCHITECTURE.md](./LOCAL_DESKTOP_RUNTIME_ARCHITECTURE.md)  
**مرجع انتشار:** [RUNTIME_RELEASE_RUNBOOK.md](../protocols/RUNTIME_RELEASE_RUNBOOK.md)  
**مرجع پذیرش:** [NATIVE_INFERENCE_RUNTIME_CHECKLIST.md](../roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md)

## هدف

قبل از ساخت و انتشار Runtime، هر ترکیب سیستم‌عامل، معماری، backend و ABI باید به‌صورت مستقل تعریف و بررسی شود. توانایی parser برای قبول یک مقدار یا وجود یک ردیف در این جدول، به‌تنهایی به معنی وجود artifact یا پشتیبانی آن در محصول نیست.

## ماتریس پیشنهادی

| سیستم‌عامل | معماری | Backend پیشنهادی برای ارزیابی | ABI پیشنهادی | وضعیت | شرط لازم برای تأیید |
|---|---|---|---|---|---|
| macOS | arm64 (Apple Silicon) | Metal | `macos-arm64-metal` | هدف اولیهٔ پیشنهادی؛ هنوز تأیید تولیدی نشده | build روی runner واقعی arm64، audit، بررسی مجوز/provenance، manifest امضاشده و نصب تا inference روی دستگاه پاک |
| Windows | x86_64 | CPU | `windows-x86_64-cpu` | هدف اولیهٔ پیشنهادی؛ هنوز تأیید تولیدی نشده | build روی runner Windows x64، تعیین toolchain و بسته‌بندی DLLها، audit، manifest امضاشده و نصب تا inference روی دستگاه پاک |
| macOS | x86_64 | CPU | باید پس از بررسی تعیین شود | خارج از دامنهٔ اولیه | تصمیم صریح درباره حداقل نسخهٔ macOS، runner، سازگاری binary و آزمون end-to-end |
| Windows | arm64 | CPU | باید پس از بررسی تعیین شود | خارج از دامنهٔ اولیه | تصمیم صریح درباره پشتیبانی Windows ARM64، toolchain/artifact بومی و آزمون end-to-end |
| Windows | x86_64 | CUDA یا Vulkan | باید پس از بررسی تعیین شود | پشتیبانی نشده تا زمان بررسی مستقل | الزامات driver/runtime، ساخت واقعی backend، تشخیص قابلیت، fallback و آزمون سخت‌افزاری |
| macOS | arm64 | CPU | باید پس از بررسی تعیین شود | نیازمند تصمیم مستقل | build مجزا و آزمون مستقل؛ نباید با target Metal یکی فرض شود |

## قواعد ماتریس

1. `backend/agent/inference/runtime_packages.py` فقط نام سیستم‌عامل‌های `windows` و `darwin` و معماری‌های `x86_64` و `arm64` را در مدل هدف خود می‌پذیرد. این محدودیت parser به‌معنی وجود بستهٔ سازگار نیست.
2. همان کد Metal را فقط برای macOS و CUDA را فقط برای Windows مجاز می‌داند؛ این بررسی نحوی/سیاستی جایگزین build و آزمون واقعی backend نیست.
3. Runbook فعلی مسیر build نمونهٔ macOS arm64/Metal را توضیح می‌دهد و تصریح می‌کند که اسکریپت فعلی cross-compilation را نمی‌پذیرد. برای هر target باید runner متناسب فراهم شود.
4. هیچ minimum OS version، مقدار RAM، toolchain version، artifact URL، SHA-256، release ID یا key ID در این سند حدس زده نمی‌شود؛ هر مقدار باید در review مربوط به artifact واقعی ثبت شود.
5. تا پیش از تکمیل ورودی‌های اعتماد واقعی، manifest امضاشده و تنظیمات بسته‌بندی‌شده، فایل `desktop/macos/Runner/runtime-acquisition-config.json` باید خالی و مسیر acquisition باید fail-closed بماند.
6. برای هر target تأییدشده باید evidence قابل پیگیری شامل source revision، toolchain، تنظیمات build، گزارش audit، hash/اندازهٔ artifact، review مجوز/provenance، تأیید امضا با trust root برنامه و نتیجهٔ نصب/health/inference ثبت شود.

## معیار خروج از مرحلهٔ ماتریس

- [ ] مالک محصول/انتشار دامنهٔ اولیهٔ Windows/macOS و targetهای پشتیبانی‌شده را تأیید کند.
- [ ] حداقل نسخه‌های سیستم‌عامل و سیاست معماری برای هر target مشخص و بازبینی شود.
- [ ] backend و ABI هر target بر مبنای artifact واقعی و قابلیت‌های build تأیید شوند.
- [ ] runner و toolchain مجاز برای هر target تعیین شوند.
- [ ] تصمیم‌های تأییدشده در manifest schema/metadata، packaging و آزمون‌های acceptance منعکس شوند.
- [ ] تنها پس از آماده‌شدن trust inputs و artifactهای واقعی، پیکربندی تولیدی فعال شود.

## وضعیت کنونی

این تغییر فقط مستندات است. هیچ artifactی ساخته یا منتشر نشده، هیچ میزبان/کلید/URL تولیدی انتخاب نشده و هیچ آزمون نصب یا inference واقعی اجرا نشده است. هدف‌های macOS arm64/Metal و Windows x86_64/CPU صرفاً پیشنهاد برای شروع review هستند، نه ادعای پشتیبانی منتشرشده.
