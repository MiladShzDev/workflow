# Phase 16 — Artifact Contract

## Scope

این قرارداد مرز artifactهای تولیدشده یا ثبت‌شده در Workspace را برای lifecycle پروژه تعریف می‌کند. این batch فقط مدیریت bounded metadata و دسترسی امن به artifactهای موجود در Workspace را اضافه می‌کند.

Artifact content هرگز در lifecycle state، checkpoint، log یا metadata ذخیره نمی‌شود.

## Identity

هر artifact دارای هویت project_id، workspace_id، artifact_id، operation_id و relative_path است. هویت پروژه و workspace باید با ProjectLifecycleIdentity جاری منطبق باشد.

## Artifact kinds

source، binary، test-report، log و other.

نوع artifact فقط metadata است و مجوز اجرا، انتشار یا trust ایجاد نمی‌کند.

## Metadata

ProjectArtifact فقط identity، operation_id، kind، relative workspace path، byte size و SHA-256 digest را نگه می‌دارد. محتوای فایل، credential، token، cookie، raw provider output و secret در metadata مجاز نیست.

## Workspace boundary

Artifact path فقط relative به Workspace است. absolute path، `..` traversal و symlink path رد می‌شوند. تمام دسترسی filesystem از FileSystemManager عبور می‌کند؛ ArtifactManager مالک دوم filesystem نیست.

## Bounds

- حداکثر artifact ثبت‌شده در یک manager: 256
- حداکثر artifact id: 128 کاراکتر
- حداکثر path: 512 کاراکتر
- حداکثر operation id: 128 کاراکتر
- SHA-256 دقیقاً 64 کاراکتر hex است.

## Lifecycle relationship

ArtifactManager فقط artifact را به یک operation_id نسبت می‌دهد. تغییر lifecycle state، execution، verification، retry، scheduling و durable persistence در این batch انجام نمی‌شود.

## Security

path traversal، symlink و directory به‌عنوان artifact رد می‌شوند. metadata حاوی file content نیست. hash برای evidence است، نه execution authorization.
