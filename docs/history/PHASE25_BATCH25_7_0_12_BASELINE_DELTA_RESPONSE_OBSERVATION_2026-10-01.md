# Phase 25.7.0.12 — Baseline-relative Response Observation

Date: 2026-10-01

## Objective

Prevent generic Claude response observation from accepting stable provider-page content as the provider response.

## Evidence

The 25.7.0.11 Real Desktop E2E reached:

- prompt injection succeeded;
- generic submit resolver correctly selected `enter-key`;
- four nearby controls were rejected at score 25;
- Claude-specific selectors produced no usable response;
- generic page observation returned a stable **29,626-character** page payload;
- that page payload reached stability 3/3 and was incorrectly emitted as `PROVIDER RESPONSE`;
- capability persistence remained `evidence_count=0`.

The observed payload contained Claude localization/welcome-page content rather than the requested capability probe JSON.

## Change

- Keep Claude-specific response extraction first.
- When generic page observation is used, compare each candidate to the pre-interaction baseline.
- If the candidate is the baseline with one newly inserted response segment, extract only that baseline-relative delta before stability sampling.
- Treat a large high-overlap baseline echo without a clean delta as invalid rather than accepting it as a response.
- Preserve existing transient-state checks, stability sampling and machine-readable normalization.
- Emit only delta length diagnostics; do not log page or response contents.


### Latest Real Desktop E2E finding

The first E2E run after the baseline-delta change showed that Claude exposed a nearby semantic send control, but the generic resolver assigned `semanticScore=25`, producing a total score of 50 and rejecting it below the existing 60-point activation threshold. The probe therefore fell through to the synthetic Enter fallback and no provider response was observed before timeout.

The bounded correction strengthens provider-neutral semantic evidence to 35 points for explicit send/submit metadata and exact send/submit text. This preserves the 60-point activation threshold while allowing a semantic control plus its already-required composer relationship (same form or nearby) to qualify without provider-specific selectors.

### Latest Real Desktop E2E finding — composer readiness

The next E2E run reached the Claude page but the submit script returned `NO_INPUT` before any activation attempt. This indicates that the generic composer discovery boundary can race the Provider UI's composer readiness. The bounded correction adds a provider-neutral discovery retry window (6 attempts / 500 ms) and recognizes any non-false `contenteditable` mode, including variants such as `plaintext-only`. No provider-specific selector was introduced.

### Latest Real Desktop E2E finding — JavaScript evaluation failure

The next E2E run failed before `SEND RESULT` with a WebKit JavaScript evaluation error. Repository inspection showed that the generic `contenteditable` selector had been inserted inside a double-quoted JavaScript selector string without escaping its inner double quotes. This made the injected script syntactically invalid.

The bounded correction moves the selector to a compatible JavaScript string form in both baseline/page observation paths and adds a regression assertion for the exact selector form. No provider-specific behavior was introduced.


### Latest Real Desktop E2E finding — provider WebView viewport

`NO_INPUT` persisted after bounded composer retries. Repository inspection identified the ProviderRuntime mount itself as the next boundary: hidden provider WebViews were constrained to a 1×1 Flutter viewport. A responsive Provider UI can legitimately omit or collapse its composer at that viewport, so DOM-based interaction discovery was being asked to discover controls from an invalid rendering geometry.

The correction keeps the WebView mounted and non-interactive but gives it a desktop-sized 1280×900 viewport, positioned entirely off-canvas. This preserves normal provider responsive layout without exposing the Provider WebView to the user or introducing provider-specific selectors.
## Acceptance Criteria

1. Stable baseline page content cannot satisfy response stability by itself.
2. A response appended to the baseline is reduced to the new response segment.
3. Existing Claude-specific extraction remains preferred.
4. Submit discovery behavior remains unchanged.
5. Provider response content is not emitted by diagnostic logging.
6. Desktop focused tests, full Flutter tests, analyzer and diff checks pass.
7. Real capability discovery reaches the actual probe response, not page content.
8. Capability profile reload returns non-empty persisted evidence.

## Final Real Desktop Acceptance

The validated 2026-10-01 macOS run reached the intended generic interaction boundary and persisted capability evidence:

- generic composer discovery succeeded on the real Provider WebView;
- nearby non-semantic controls were rejected;
- a semantic send control reached score **60** and was selected as `discovered-submit-control`;
- response observation converged at **3/3 stable samples**;
- the provider returned valid machine-readable capability JSON;
- `POST /api/v1/provider-definitions/claude/discover` persisted **14** capability evidence records;
- the subsequent capability-profile read returned the same non-empty profile.

The separate full Project E2E acceptance tracked by Issue #277 is not closed by this evidence.

## Status

**CLOSED — Phase 25.7.x capability discovery / real Desktop interaction acceptance validated.**
