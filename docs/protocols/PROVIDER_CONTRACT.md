# Provider Contract

## Provider Responsibility
Reasoning، planning، coding، research، analysis و response generation.

## Provider Non-Responsibilities
Filesystem mutation، command execution و اجرای Action خارج از Local Agent.

## Result Requirements
Provider result باید قابل parse و canonicalize باشد و failure/metadata/semantic intent را بدون اعتماد ضمنی منتقل کند.

Application-level provider rejection نیز failure واقعی است و نباید به‌عنوان request پذیرفته‌شده تفسیر شود.

## Interaction Lifecycle

Provider calls carry an explicit interaction kind across the ProviderSession → WebView bridge boundary:

- `semantic_admission`: non-executing NLU interpretation. Its response is semantic admission evidence only and must not emit `execution_completed`.
- `execution`: user-facing provider response generation. Its stable response is eligible to emit the single task execution completion event.

The same task `request_id` may correlate both interactions, but interaction kind is the lifecycle discriminator. String inspection of provider prompts is not the authority for this distinction.

## Routing
Provider selection باید policy-driven باشد و fan-out ناخواسته ایجاد نکند.

## Desktop ProviderService Boundary
`ProviderService.sendPrompt()` باید پاسخ queue را fail-closed اعتبارسنجی کند: `success` باید دقیقاً `true` باشد و `request_id` باید `String` غیرخالی باشد. پاسخ HTTP 200 با `success: false`، نبود `request_id` یا `request_id` با type نادرست نباید به caller به‌عنوان queue موفق تحویل داده شود.

`ProviderService.sendPromptAndWait()` از همین queue contract استفاده می‌کند و فقط پس از دریافت queue معتبر وارد polling می‌شود. پاسخ rejected نباید باعث polling شود.

`ProviderService.getRequestStatus(request_id)` نیز باید شناسه request بازگشتی را به‌صورت type-safe بررسی کند: `request.request_id` باید `String` باشد و دقیقاً با `request_id` درخواستی برابر باشد. پاسخ status متعلق به request دیگری نباید وارد polling lifecycle یا terminal-state handling شود.

### Request Identity Wire Shape

در پاسخ `GET /api/v1/providers/request/{request_id}`، شناسه canonical داخل `request.request_id` قرار دارد. Desktop باید همین field را به‌صورت type-safe اعتبارسنجی کند و نباید `request.id` را به‌عنوان alias فرض کند.
