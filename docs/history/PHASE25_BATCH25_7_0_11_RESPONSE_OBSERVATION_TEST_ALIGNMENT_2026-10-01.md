# Phase 25.7.0.11 — Response Observation Test Alignment

Date: 2026-10-01

## Objective

Correct the Desktop response-observation test so it validates the same layer as the 25.7.0.10 production fallback.

## Root Cause

The existing test called `claudeResponseScriptForTesting()`, which returns only the provider-specific Claude JavaScript extractor. The generic fallback is implemented one layer above in `_readProviderResponse()`.

The test therefore asserted Dart-level fallback behavior against a JavaScript-only helper and failed without disproving the production change.

## Change

- Extract the Claude response usability predicate into a small deterministic helper.
- Keep the existing Claude-specific extraction as the first path.
- Keep the existing generic page observation fallback unchanged.
- Expose only the predicate through `@visibleForTesting`.
- Replace the incorrect cross-layer assertions with direct coverage for usable, blank and null provider-specific responses.
- No submit-discovery behavior changes.

## Acceptance

1. Claude-specific response script assertions remain valid.
2. Non-empty provider-specific response does not require fallback.
3. Blank provider-specific response requires fallback.
4. Null provider-specific response requires fallback.
5. No provider-specific submit logic is introduced.
6. Existing full Desktop validation remains required before Batch 25.7.0.10/25.7 closure.

## Local Validation

- Focused Desktop response-observation test: **4/4 PASS**.
- Full Flutter Desktop suite: **189/189 PASS**.
- `flutter analyze`: **PASS — No issues found**.
- `git diff --check`: **PASS**.

## Status

IMPLEMENTED — LOCALLY VALIDATED; REAL E2E/PERSISTENCE VERIFICATION PENDING
