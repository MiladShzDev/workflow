# Phase 10 — ProviderBridge Cancellation Request Identity Hardening

## Scope

Harden the backend `ProviderBridge.cancel()` input boundary so cancellation cannot send malformed request identities to the Desktop Bridge.

## Concrete gap

`ProviderBridge.execute()` already required a non-empty string `request_id`, but `ProviderBridge.cancel()` accepted arbitrary values and forwarded them to `POST /cancel`.

The Desktop Bridge contract requires cancellation to be addressed by a valid `request_id`, and the backend cancellation path is part of the same request-identity lifecycle.

## Implementation

`ProviderBridge.cancel()` now:

- requires `request_id` to be a string;
- requires the string to be non-empty after whitespace trimming;
- returns `False` immediately for malformed identities;
- does not perform an HTTP request for malformed cancellation identities;
- preserves the existing fail-closed behavior for HTTP, timeout, JSON, and application-level cancellation failures.

No backend lifecycle state, Provider API endpoint, or Desktop Bridge protocol was changed.

## Regression coverage

Added focused tests for:

- missing/non-string cancellation request ID;
- whitespace-only cancellation request ID.

The existing ProviderBridge status, execution, identity, multi-provider, and failure-lifecycle coverage remains unchanged.

## Commits

Implementation:
`9476346ac68335891287c6dde4071a73076bbe5e`

Tests:
`a1ca05864fd641ca466723c35d196c00f3da9dbd`

## Validation

Awaiting local validation evidence.
