# Phase 25.7.0.9 — Capability Probe Timeout Alignment

Date: 2026-10-01

## Objective

Prevent capability discovery from persisting an empty profile before the desktop provider request has exhausted its real observation budget.

## Root Cause

The backend `CapabilityDiscoveryPolicy` defaulted to a 15-second probe timeout, while the desktop WebView response observer permits a 60-second response window. A discovery call could therefore stop waiting before `ProviderBridge.execute()` returned the provider response, causing `_run_probe()` to return no evidence and persist a profile with `evidence_count=0`.

The real E2E trace matched this failure mode: the observer started for `capability-discovery:claude:probe`, but no provider response/completion was observed in the supplied trace, while the discovery endpoint returned an empty profile.

## Scope

- Increase the default capability probe timeout to 65 seconds.
- Keep a five-second margin over the current 60-second desktop response budget.
- Add regression coverage for the timeout contract.
- Do not change submit discovery logic or provider-specific selectors.

## Acceptance Criteria

1. Capability discovery no longer has a shorter default timeout than the current desktop observation budget.
2. Existing discovery/persistence tests remain green.
3. Real Claude capability discovery reaches provider response completion and persists non-empty evidence.
4. Capability profile reload returns the persisted non-empty profile after discovery.
5. No provider-specific submit logic is introduced.
6. Local backend tests, compile checks, and diff checks pass.

## Status

IMPLEMENTED — LOCAL VALIDATION PENDING; REAL E2E/PERSISTENCE VERIFICATION PENDING
