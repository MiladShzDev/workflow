# Phase 25.7.x — Real Desktop Capability Discovery Validation

Date: 2026-10-01  
Branch: `phase25-batch25-7-0-12-baseline-delta-response-observation-2026-10-01`  
Validated implementation head at acceptance: `9d7b62be894792c915a8cbf6aff716824d595277`

## Scope

This validation closes the bounded Desktop capability-discovery acceptance for the Phase 25.7.x prerequisite path:

`Provider WebView → generic composer discovery → evidence-based submit activation → Provider response observation → CapabilityDiscovery → persisted CapabilityProfile`

It does not close the separate Issue #277 full Project E2E acceptance.

## Local developer-machine validation

- `flutter test`: **192/192 PASS**
- `flutter analyze`: **PASS — No issues found**
- `git diff --check`: **PASS**
- `git diff main...HEAD --check`: **PASS**
- Real Desktop macOS E2E: **PASS**

## Real Desktop E2E evidence

The real Claude WebView run demonstrated:

- composer discovery succeeded;
- a nearby arbitrary button remained rejected at score 25;
- a semantic send control received `semanticScore=35` and total score **60**;
- the generic resolver selected **`discovered-submit-control`**;
- Claude-specific response extraction initially had no usable payload and generic observation was used;
- response observation converged through **3/3 stable samples**;
- the observed provider payload was the requested machine-readable capability JSON;
- `EXECUTION COMPLETED EVENT SENT` was emitted.

Observed provider response shape:

`{"capabilities":[...],"modality":"text","context_capacity":null}`

## Persistence evidence

Real API discovery:

`POST /api/v1/provider-definitions/claude/discover`

returned a persisted profile with:

- `evidence_count: 14`
- non-empty capabilities: **14**
- modality: **text**
- reliability: **1.0**
- measured latency: **6140.016 ms**

Subsequent:

`GET /api/v1/provider-definitions/claude/capability-profile`

returned the same non-empty persisted capability profile.

## Root cause resolved

The decisive production gap was not a Claude-specific selector. Provider WebViews had been mounted with a **1×1 Flutter viewport**, allowing responsive Provider UIs to collapse or omit the usable composer. The runtime was corrected to keep the WebView off-canvas while preserving a desktop-sized **1280×900** viewport. Generic DOM discovery then reached the real composer and semantic submit control without vendor-specific selectors.

## Acceptance status

**CLOSED — Phase 25.7.x Real Desktop Capability Discovery acceptance.**

The separate full Project E2E acceptance tracked by Issue #277 remains open until its own unprefixed PROJECT scenario is validated.
