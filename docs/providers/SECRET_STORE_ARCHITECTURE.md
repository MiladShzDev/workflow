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
- credential OS-native مستقل از Provider metadata lifecycle نگهداری می‌شود؛ حذف Provider به‌طور ضمنی execution history یا credential را پاک نمی‌کند.

## Runtime Resolution

Runtime adapter در مرحله بعد می‌تواند با دریافت ProviderDefinition، reference را به SecretStore بدهد و credential را فقط در حافظه همان operation مصرف کند. مقدار secret نباید به Provider metadata، audit event یا persisted execution result وارد شود.

## Platform Adapters

پیاده‌سازی production فعلی از native OS APIs استفاده می‌کند:

- macOS: Security framework / Keychain Generic Password items، با service ثابت `com.myagent.provider` و reference به‌عنوان account.
- Windows: Windows Credential Manager Generic Credentials، با target namespace `myagent:provider:` و UTF-8 credential blob.
- هیچ adapterای از shell command، plaintext file یا environment variable به‌عنوان fallback استفاده نمی‌کند.
- `InMemorySecretStore` فقط برای test/development است و نباید به‌عنوان durable production backend استفاده شود.

`create_platform_secret_store()` فقط روی macOS یا Windows adapter بومی را انتخاب می‌کند و روی پلتفرم پشتیبانی‌نشده fail-closed می‌شود.

Enumeration فعلاً intentionally محدود است و adapterهای native فهرست credential reference را از یک index plaintext بازسازی نمی‌کنند؛ `get/has/set/delete` عملیات اصلی runtime هستند. Enumeration کامل OS-native در صورت نیاز به management UI باید با native search APIs و validation مستقل اضافه شود.

## Failure Behavior

- reference نامعتبر: reject
- credential موجود نیست: `get()` مقدار `None` برمی‌گرداند و operation وابسته باید fail-closed شود.
- SecretStore unavailable: factory خطای صریح می‌دهد و به storage ناامن fallback نمی‌کند.
- native API failure: `NativeSecretStoreError` بدون افشای مقدار credential ایجاد می‌شود.
- serialization/logging: فقط reference یا metadata مجاز است.
