# MYAGENT — Provider Secret Store Architecture

## هدف

Credential و secret متعلق به Provider نباید در `ProviderStore`، manifest، API response، execution history یا log ذخیره شوند. Provider definition فقط می‌تواند به credential با یک reference غیرحساس اشاره کند.

## Boundary

```text
Provider Definition
    |
    | secret_refs: {credential_name: reference}
    v
SecretStore
    |
    +--> macOS Keychain adapter
    |
    +--> Windows Credential Manager adapter
    |
    +--> InMemorySecretStore (tests/development only)
```

`SecretStore` تنها boundary مجاز برای مقدار credential است. `references()` فقط شناسه‌ها را برمی‌گرداند و هیچ secret valueای را افشا نمی‌کند.

## Provider Metadata

`ProviderDefinition.secret_refs` یک mapping از نام منطقی credential به reference است؛ برای مثال:

```json
{
  "secret_refs": {
    "api_key": "provider:p1:api_key"
  }
}
```

مقدار واقعی `api_key` هرگز در این JSON قرار نمی‌گیرد.

## Persistence

`ProviderStore` از schema version 2 استفاده می‌کند. نسخه 1 بدون `secret_refs` نیز قابل load است و به `secret_refs={}` تبدیل می‌شود. نسخه‌های ناشناخته fail-closed هستند.

Atomic JSON persistence همچنان فقط metadata و reference را ذخیره می‌کند.

## Security Rules

- secret value در `providers.json` ممنوع است.
- secret value در request/response مدیریتی Provider نباید serialize شود.
- `configuration` همچنان محل credential نیست و کلیدهای حساس در آن رد می‌شوند.
- reference باید non-empty و string باشد.
- حذف Provider از Registry به‌تنهایی execution history را حذف نمی‌کند.
- lifecycle حذف credential از OS-native store باید در مرحله‌ای مستقل با policy مشخص پیاده‌سازی شود.

## Runtime Resolution

Runtime adapter در مرحله بعد می‌تواند با دریافت ProviderDefinition، reference را به SecretStore بدهد و credential را فقط در حافظه همان operation مصرف کند. مقدار secret نباید به Provider metadata، audit event یا persisted execution result وارد شود.

## Platform Adapters

قرارداد فعلی platform-neutral است. پیاده‌سازی production برای macOS باید از Keychain و برای Windows از Credential Manager استفاده کند. `InMemorySecretStore` فقط برای test/development است و نباید به‌عنوان durable production backend استفاده شود.

## Failure Behavior

- reference نامعتبر: reject
- credential موجود نیست: fail-closed و بدون fallback به metadata
- SecretStore unavailable: operation وابسته به credential نباید با credential ناقص ادامه پیدا کند
- serialization/logging: فقط reference یا metadata مجاز است
