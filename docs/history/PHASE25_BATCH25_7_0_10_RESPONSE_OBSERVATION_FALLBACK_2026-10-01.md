# Phase 25.7.0.10 — Provider Response Observation Fallback

Date: 2026-10-01

## Objective

Close the observed Real Desktop E2E gap where Claude prompt submission succeeds but the provider response cannot be read through the provider-specific assistant-message selectors.

## Evidence

The 25.7.0.9 Real Desktop trace showed:

- capability probe prompt injection succeeded;
- submit strategy was `enter-key`;
- four nearby controls were rejected at score 25 without activation;
- response observation started for `capability-discovery:claude:probe`;
- no Claude response was observed for the full 60-second observation window;
- provider execution returned HTTP 200 with an empty capability profile;
- persisted capability profile remained `evidence_count=0`.

No `CLAUDE RESPONSE FOUND` trace was emitted, so the failure occurs before machine-readable response normalization.

## Change

- Keep the existing Claude-specific response extraction first.
- When it yields no usable text, fall back to the existing provider-neutral page observation path.
- Preserve existing baseline comparison, transient-state rejection, stability sampling and machine-readable normalization.
- Emit an explicit fallback trace without logging provider response contents.
- Do not change submit discovery or add provider-specific submit selectors.

## Acceptance Criteria

1. Claude response observation can succeed when assistant-specific selectors are absent or incomplete, provided the generic visible-page response is distinguishable from the pre-interaction baseline.
2. Existing Claude-specific extraction remains preferred.
3. Response baseline/chrome/composer exclusion remains unchanged.
4. No raw provider response is emitted by the fallback trace.
5. Existing submit-discovery behavior remains unchanged.
6. Desktop focused tests, full Flutter tests, analyzer and diff checks pass.
7. Real capability discovery reaches `PROVIDER RESPONSE` and `EXECUTION COMPLETED EVENT SENT`.
8. Capability profile reload returns non-empty persisted evidence.

## Status

IMPLEMENTED — LOCAL VALIDATION PENDING; REAL E2E/PERSISTENCE VERIFICATION PENDING
