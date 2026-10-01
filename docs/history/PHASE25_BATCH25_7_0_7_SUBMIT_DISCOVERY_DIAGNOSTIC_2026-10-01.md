# Phase 25.7.0.7 — Submit Discovery Diagnostic & Capability Persistence Trace

Date: 2026-10-01

## Objective

Diagnose the real Desktop provider interaction path without introducing provider-specific submit selectors, and make the existing capability-persistence path observable during the next real E2E.

## Scope

- Record provider-neutral submit candidate evidence:
  - actionable shape
  - same-form relationship
  - spatial proximity
  - disabled-to-enabled transition
  - semantic score
  - aggregate score
  - rejection reason
- Record summary evidence for discovered-submit and enabled-after-input stages.
- Preserve diagnostics in the existing sessionStorage submit result.
- Keep response baseline and generic observation behavior unchanged.
- Verify the existing backend capability persistence path separately through the provider capability-profile API and persisted store after a real provider-definition discovery lifecycle.

## Non-goals

- No Claude/OpenAI/ChatGPT-specific submit selector.
- No geometry-only activation.
- No redesign of capability discovery or persistence.
- No automatic discovery/activation of unrelated provider UI actions.

## Acceptance Criteria

1. Diagnostic output is provider-neutral and contains no raw prompt/value payload.
2. Every eligible/rejected submit candidate can be explained by evidence and score.
3. Real Desktop E2E reports the actual selected strategy and candidate diagnostics.
4. Existing Claude E2E still completes with a stable provider response.
5. Capability discovery persistence is verified by reloading the provider capability profile after discovery.
6. Local Flutter tests, analyzer, compile checks, and git diff --check pass.
7. Only after the above, update validation log/context and close the batch.

## Status

IMPLEMENTED — LOCAL VALIDATION PENDING; REAL E2E DIAGNOSTIC/PERSISTENCE TRACE PENDING