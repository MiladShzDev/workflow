# Provider Contract

## Provider Responsibility
Reasoning، planning، coding، research، analysis و response generation.

## Provider Non-Responsibilities
Filesystem mutation، command execution و اجرای Action خارج از Local Agent.

## Result Requirements
Provider result باید قابل parse و canonicalize باشد و failure/metadata/semantic intent را بدون اعتماد ضمنی منتقل کند.

Application-level provider rejection نیز failure واقعی است و نباید به‌عنوان request پذیرفته‌شده تفسیر شود.

## Routing
Provider selection باید policy-driven باشد و fan-out ناخواسته ایجاد نکند.

## Desktop ProviderService Boundary
`ProviderService.sendPromptAndWait()` باید پیش از استخراج `request_id` و آغاز polling، `success: true` را در پاسخ queue بررسی کند. پاسخ HTTP 200 با `success: false` باید fail-closed رد شود و نباید polling برای request rejected آغاز شود.

`ProviderService.getRequestStatus(request_id)` نیز باید شناسه request بازگشتی را به‌صورت type-safe بررسی کند: `request.id` باید `String` باشد و دقیقاً با `request_id` درخواستی برابر باشد. پاسخ status متعلق به request دیگری نباید وارد polling lifecycle یا terminal-state handling شود.
