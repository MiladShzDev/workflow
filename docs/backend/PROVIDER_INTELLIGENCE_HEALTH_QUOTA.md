# Phase 12 Slice 12.2 — Dynamic Provider Intelligence and Health/Quota Contracts

## Scope

این slice زیرساخت قراردادی لازم برای ADR-017 و ADR-018 را اضافه می‌کند:

- `CapabilityEvidence` برای ثبت evidence provenance-aware و بدون secret.
- `CapabilityProfile` برای نمایش specialization، modality، context capacity، reliability و latency.
- `CapabilityProfileBuilder` برای ساخت deterministic profile از evidence.
- `ProviderCapabilityRegistry` با سقف evidence برای جلوگیری از رشد نامحدود memory.
- `ProviderHealthTracker` با lifecycleهای ACTIVE، DEGRADED، RATE_LIMITED، COOLDOWN، AUTH_REQUIRED، UNAVAILABLE و DISABLED.
- `ProviderQuotaTracker` برای remaining/limit/reset و exclusion هنگام quota exhaustion.

## Design Boundaries

این slice هنوز Task Router یا execution retry را پیاده نمی‌کند.

Provider Metadata / Probe / Task Outcome / Verification / History → CapabilityEvidence → CapabilityProfileBuilder → CapabilityProfile

Health و quota نیز از execution boundary مستقل هستند و فقط eligibility برای routing آینده را توصیف می‌کنند.

Provider credential، cookie، token و secret value در هیچ‌یک از مدل‌های این slice ذخیره نمی‌شود.

## Determinism and Bounds

- profile capability ordering deterministic است.
- evidence برای هر provider bounded است.
- duplicate `evidence_id` رد می‌شود.
- زمان lifecycle از APIهای قابل تزریق دریافت می‌شود تا تست deterministic باشد.
- RATE_LIMITED/COOLDOWN تا probe موفق از routing خارج می‌مانند.
- authentication recovery صریح است و implicit success آن را باز نمی‌کند.
- quota exhausted تا reset از routing خارج می‌ماند.

## Explicit Non-Goals

- provider-specific permanent specialization
- task-level provider scoring/routing
- autonomous retry/recovery
- workspace mutation
- credential inspection
- persistence of health/quota secrets
- provider execution changes

این موارد در sliceهای بعدی و با contractهای مستقل اضافه می‌شوند.