# Multi-Provider Contract

## Execution
MultiProviderExecutor providerها را deduplicate و bounded fan-out می‌کند، resultها را جمع می‌کند و action اجرا نمی‌کند.

## Aggregation Contract v1
DecisionAggregator:
- successful/failed provider counts را ثبت می‌کند.
- `consensus` و `no_consensus` را explicit می‌کند.
- `partial_failure` را explicit می‌کند.
- `candidate_results` و selection metadata تولید می‌کند.
- strategy: `majority_support_then_input_order`.
- tie را deterministic و input-order based حل می‌کند.
- در نبود Provider موفق fail-closed است.

## Execution Boundary
فقط winner وارد downstream Action execution می‌شود؛ actionهای سایر Providerها merge نمی‌شوند.

## Reliability
Concurrency bounded، cancellation-safe و timeout-aware باید باشد. اجرای duplicate یا orphan task مجاز نیست.
