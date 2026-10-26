# قرارداد الزام‌آور Native Inference خودکفا و بدون وابستگی به برنامه جانبی

**وضعیت:** قرارداد هدف؛ پیاده‌سازی کامل هنوز اثبات نشده است.  
**مرتبط با:** `docs/roadmap/MYAGENT_ARCHITECTURE_IMPLEMENTATION_PHASES.md` و `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md`

## 1. الزام محصول

کاربر نهایی نباید خارج از MYAGENT هیچ Runtime، موتور استنتاج، کتابخانه اجرایی، سرویس محلی، package manager، ابزار build یا برنامه جانبی را نصب، اجرا، به‌روزرسانی یا پیکربندی کند. MYAGENT مسئول انتخاب اجزای مجاز، دریافت، اعتبارسنجی، نصب، اجرای ایمن، به‌روزرسانی، rollback و پاک‌سازی اجزای مدیریت‌شده خود است.

این قرارداد به معنای امکان حذف پیش‌نیازهای خود سیستم‌عامل نیست. برنامه نمی‌تواند CPU instruction، سیستم‌عامل، مجوزهای سیستم یا driverهایی را که توزیع و نصب آن‌ها قانوناً/فنی مجاز نیست تضمین کند؛ چنین محدودیتی باید پیش از نصب روشن نمایش داده شود و نباید با ادعای پشتیبانی پنهان شود. هدف، عدم تحمیل نصب دستی dependency یا برنامه همراه توسط کاربر است.

## 2. ممنوعیت‌های پذیرش

قابلیت Native Inference پذیرفته نمی‌شود اگر برای مسیر اصلی نیاز باشد کاربر:

- Ollama یا هر daemon/برنامه مشابه را جداگانه نصب و اجرا کند؛
- executable را در PATH قرار دهد یا مسیر آن را دستی وارد کند؛
- متغیرهای محیطی، فایل config یا مسیر ذخیره‌سازی داخلی را دستی تنظیم کند؛
- ترمینال، CMake، Ninja، compiler، Python، Docker یا package manager را برای نصب/اجرای Runtime باز کند؛
- کتابخانه یا مدل را از وب‌سایت ثالث به‌صورت دستی دانلود و جابه‌جا کند؛
- برای استنتاج محلی پس از دریافت موفق، به سرویس شبکه‌ای یا برنامه جانبی متکی باشد.

وجود integration توسعه‌ای با Ollama یا یک executable محلی در source، اثبات انطباق نیست. این مسیرها باید از تجربه نهایی حذف شوند یا فقط در صورتی باقی بمانند که تمام runtime و lifecycle مربوطه داخل خود برنامه و بدون dependency خارجی مدیریت شوند.

## 3. مرزبندی dependencyها

برای هر dependency باید نوع آن مشخص شود:

1. **Build-time:** compiler، SDK، CMake/Ninja و ابزارهای تولید artifact؛ فقط در محیط ساخت/release، نه پیش‌نیاز دستگاه کاربر.
2. **Runtime executable/library:** بسته‌های بومی موتور استنتاج و کتابخانه‌های لازم؛ باید در artifact مدیریت‌شده برنامه بسته‌بندی یا با trust validation از مسیر رسمی دریافت شوند.
3. **Model artifact:** وزن‌ها، tokenizer و فایل‌های همراه؛ از Model Manager و با کنترل مجوز، منبع، revision، اندازه و digest مدیریت شوند.
4. **OS-provided capability:** API/کتابخانه/driver سیستم‌عامل که نمی‌توان یا نباید همراه برنامه توزیع کرد؛ به‌صورت دقیق در ماتریس سازگاری اعلام شود. هر مورد ضروری که در نصب پاک موجود نباشد، مانع اعلام پشتیبانی است مگر نصب خودکار و مجاز درون‌برنامه‌ای راهکار تأییدشده‌ای داشته باشد.
5. **Optional online provider:** سرویس آنلاین انتخابی کاربر؛ نباید dependency اجرای محلی باشد و نباید بدون اطلاع/سیاست صریح prompt به آن ارسال شود.

## 4. Lifecycle الزامی

`profile → compatibility decision → explain size/license/network needs → explicit consent → trusted manifest verification → bounded download → size/digest verification → safe extraction → dependency closure check → health check → atomic activation → model acquisition/verification → model load test → real local generation`

تمام مراحل باید وضعیت قابل مشاهده، error code پایدار، timeout، cancellation، cleanup و retry امن داشته باشند. نصب یا به‌روزرسانی ناموفق نباید Runtime فعال سالم را خراب کند. عملیات destructive فقط روی فایل‌های تحت مالکیت برنامه مجاز است.

## 5. امنیت انتشار

- trust root و endpoint فقط از تنظیمات انتشار بازبینی‌شده بیایند؛ از environment یا تنظیم قابل ویرایش کاربر برای اعتماد استفاده نشود.
- manifest امضاشده، کلید عمومی معتبر، key ID، freshness/replay policy، allowlist HTTPS و dependency closure بررسی شوند.
- digest و اندازه از artifact واقعی اندازه‌گیری و در انتشار تأیید شوند؛ هیچ مقدار فرضی پذیرفته نیست.
- کلید خصوصی امضا فقط در محیط امن release نگهداری شود و هرگز در source، برنامه یا مستند عمومی قرار نگیرد.
- در نبود trust configuration یا artifact معتبر، نصب غیرفعال و خطای روشن گزارش شود؛ هیچ fallback ناامن مجاز نیست.

## 6. آزمون پذیرش

حداقل سناریوهای لازم برای هر OS/architecture اعلام‌شده:

- نصب تمیز روی دستگاهی که هیچ Runtime یا برنامه جانبی مرتبطی نصب ندارد؛
- دریافت و نصب همه dependencyهای مورد نیاز از خود برنامه؛
- دانلود و تأیید مدل، بارگذاری و تولید پاسخ واقعی؛
- استنتاج محلی پس از دریافت در حالت offline؛
- restart و بازیابی inventory؛
- قطع شبکه، timeout، لغو، disk full، RAM ناکافی، archive مخرب، digest/signature نامعتبر و health-check failure؛
- rollback به نسخه فعال قبلی و اطمینان از عدم حذف داده کاربر؛
- اثبات اینکه processها و فایل‌های اجرایی از دایرکتوری مدیریت‌شده برنامه اجرا می‌شوند، نه از PATH یا نصب جانبی.

PASS فقط با اجرای محلی واقعی و ثبت command، نتیجه، محیط و هدف پلتفرم پذیرفته می‌شود. تست mock شده به‌تنهایی نصب پاک یا اجرای واقعی را اثبات نمی‌کند.

## 7. وضعیت فعلی شناخته‌شده

مستندات جاری Repository گزارش می‌کنند که Runtime Manifest v2، trust/signature/replay primitives، dependency closure، installer coordinator و بخشی از API/UI/operation tracking از قبل وجود دارند و نباید دوباره ساخته شوند. در عین حال، پیکربندی `desktop/macos/Runner/runtime-acquisition-config.json` خالی گزارش شده و runtime acquisition باید fail-closed بماند؛ clean-machine install-to-inference E2E و پوشش همه پلتفرم‌ها هنوز اثبات نشده‌اند. همچنین اتصال به Ollama daemon موجود با این قرارداد نهایی سازگار نیست مگر آنکه runtime/service به‌طور کامل توسط خود برنامه مدیریت شود.

این وضعیت باید پیش از هر پیاده‌سازی با source و آخرین validation دوباره بررسی شود. این سند قرارداد پذیرش است، نه ادعای تکمیل.
