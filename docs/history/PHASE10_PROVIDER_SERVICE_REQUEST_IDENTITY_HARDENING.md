# Phase 10 — ProviderService Request Identity Hardening

**Status:** Complete and validated

## Concrete gap

`ProviderService.getRequestStatus(requestId)` validated the response shape but did not verify that the returned `request.id` belonged to the request currently being polled. A valid response for a different request could therefore enter the polling lifecycle.

## Implementation

`getRequestStatus()` now requires the returned request ID to be a `String` and to exactly equal the requested `requestId`; otherwise it fails closed with a request identity mismatch error.

Implementation commit:
- `acd95f64f6c8a432354dbd61882eb2e5cdf48cd1`

## Regression coverage

Successful polling fixtures were updated to carry the expected request ID and dedicated coverage was added for a mismatched returned identity.

Test commit:
- `47c3c2be455ea56992a084dcac756eacbea56a49`

## Contract synchronization

The Desktop Provider contract explicitly documents this identity boundary.

Contract commit:
- `f781d47570cea8bfcc2fb9a7b2ac091c5eaba630`

## Validation evidence

- `flutter test test/services/provider_service_test.dart` — **15/15 passed**
- `flutter test` — **85/85 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

## Contract impact

- No backend Provider API endpoint changed.
- No provider lifecycle state changed.
- No execution protocol changed.
- The hardening is limited to Desktop request-identity validation during Provider polling.

## Canonical references

- `desktop/lib/services/provider_service.dart`
- `desktop/test/services/provider_service_test.dart`
- `docs/protocols/PROVIDER_CONTRACT.md`
- `docs/roadmap/CURRENT_PHASE.md`
