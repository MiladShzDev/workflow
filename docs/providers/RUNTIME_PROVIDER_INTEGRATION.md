# Dynamic Provider Runtime Integration

## Boundary

`ProviderDefinition → ProviderRegistry → ProviderRuntimeAdapterFactory → ProviderManager → ProviderBridge`

`ProviderRegistry` منبع حقیقت Providerهای کاربر است. `ProviderManager` فقط registry runtime است.

## Startup

Composition root هیچ vendor Provider را ثبت نمی‌کند. اگر store خالی یا فاقد فایل باشد، runtime نیز خالی است.

بنابراین نصب تازه:

```text
Provider Registry = {}
Provider Manager = {}
```

است.

## Synchronization

پس از Provider-definition CRUD:

1. Definition در Registry به‌صورت durable ثبت می‌شود.
2. `ProviderManager.sync_dynamic()` اجرا می‌شود.
3. Factory بر اساس ProviderDefinition adapter مناسب را می‌سازد.
4. runtime identity برابر Provider ID کاربر است.
5. disabled/deleted definition از runtime حذف می‌شود.
6. update همان Provider ID adapter را با definition جدید جایگزین می‌کند.

## Adapter mapping

- `web` → `DynamicWebProvider`
- `api` → `DynamicHTTPProvider`
- `local` → `DynamicHTTPProvider`
- `custom` → فقط `configuration.adapter == "http_json"` در این slice

این mapping vendor-neutral است. هیچ Provider ID خاصی در factory وجود ندارد.

## Declarative HTTP runtime

API/Local runtime با یک قرارداد bounded HTTP کار می‌کند:

- endpoint از Definition می‌آید.
- method برای این slice POST است.
- body شامل prompt و request identity است.
- `prompt_field` و `request_id_field` قابل تنظیم‌اند.
- `configuration.body` فقط metadata غیرحساس را برای body پایه می‌دهد.
- secret_refs از credential resolver خوانده و به‌صورت ephemeral به request header تبدیل می‌شوند.
- timeout محدود و validate می‌شود.
- JSON response بدون اعتماد به schema vendor-specific به ResponsePipeline سپرده می‌شود.

برای providerهای API متفاوت، declarative configuration باید قرارداد endpoint را صریح کند؛ MYAGENT نباید vendor-specific parser را حدس بزند.

## Web interaction

Web Provider interaction در Desktop از یک profile behavioral تولیدشده توسط calibration استفاده می‌کند.

Provider جدید:
1. WebView باز می‌شود.
2. MYAGENT listenerهای bounded برای input، click/Enter و DOM mutation فعال می‌کند.
3. کاربر یک پیام واقعی را داخل Provider ارسال می‌کند.
4. runtime composer، submit action/control و response transition را مشاهده می‌کند.
5. profile نسخه 2 در `configuration.web_interaction` ذخیره می‌شود.
6. ارسال خودکار قبل از وجود profile معتبر fail-closed است.

این discovery کاملاً provider-neutral است. Provider ID، display name، endpoint domain و vendor name هیچ نقشی در adapter یا interaction selection ندارند.

Login بخشی از runtime readiness نیست. Provider می‌تواند anonymous یا login-based باشد؛ MYAGENT در هر دو حالت login را اجباری یا credentialها را ذخیره نمی‌کند.

Profile قدیمی نسخه 1 فقط برای compatibility داخلی قابل مصرف است و UI جدید آن را تولید نمی‌کند.

برای قرارداد: `docs/providers/WEB_PROVIDER_INTERACTION_CONTRACT.md`.

## Custom

Custom provider فقط وقتی runtime می‌گیرد که یک adapter manifest پشتیبانی‌شده انتخاب شده باشد. اجرای arbitrary code یا نصب plugin از طریق Provider CRUD مجاز نیست.

## Credential boundary

`ProviderCredentialResolver` تنها مرز runtime credential lookup است. مقدار credential هرگز در ProviderDefinition، log، event یا execution evidence ذخیره نمی‌شود.

## Bridge

`ProviderBridge` برای Definitionهای کاربر فقط وجود یک runtime adapter dynamic را بررسی می‌کند و دیگر ProviderType را به `web` محدود نمی‌کند.

## Compatibility

runtime production به کلاس‌های vendor-specific وابسته نیست. Provider routing همچنان بر اساس Provider ID، capability profile، health و quota انجام می‌شود.
