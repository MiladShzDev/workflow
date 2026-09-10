# Backend Security

## Trust Model
Provider output trusted نیست. هیچ response یا action خامی executable نیست.

## Filesystem
- تمام pathها داخل Workspace canonical می‌شوند.
- parent traversal و symlink escape reject می‌شوند.
- mutation فقط توسط Local Agent انجام می‌شود.
- writes تا حد امکان atomic و failure-aware هستند.

## Command Execution
- argument list ترجیح دارد.
- `shell=True` بدون ضرورت ممنوع.
- command/action whitelist و validate می‌شود.
- destructive operations باید کنترل و reject شوند اگر خارج از policy باشند.

## Runtime Safety
Timeout، cancellation، bounded concurrency و جلوگیری از duplicate/orphan execution بخشی از security/reliability boundary هستند.

## Secrets
Secrets در source یا logs قرار نمی‌گیرند.
