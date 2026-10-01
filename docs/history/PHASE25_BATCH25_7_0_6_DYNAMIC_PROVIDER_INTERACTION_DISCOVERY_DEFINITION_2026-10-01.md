# Phase 25.7.0.6 — Dynamic Provider UI Interaction Discovery & Safe Activation

**Date:** 2026-10-01
**Parent batch:** Phase 25.7 — Real Desktop E2E & Product Acceptance
**Branch:** `phase25-reconciliation-2026-09-29`
**Status:** IMPLEMENTED — LOCAL RUNTIME VALIDATION PENDING; REAL E2E PENDING

## 1. Problem

The first real Desktop capability-discovery run proved that the previous generic submit resolver was not safe enough.

Observed behavior:

- the capability prompt was injected into Claude's composer;
- the resolver selected `near-input-control`;
- the selected control was not proven to be the send action;
- Claude remained in the composer with the text unsent;
- the response observer nevertheless accepted page text as a Provider response.

This is both an action-discovery correctness gap and an observation false-positive gap.

## 2. Boundary

```
Provider WebView
      ↓
Input/Composer Discovery
      ↓
Interactive Control Evidence Discovery
      ↓
Evidence-ranked Safe Activation
      ↓
Provider Response Observation
      ↓
CapabilityEvidence / normal Provider response
```

The boundary is provider-neutral and does not grant Provider access to Workspace mutation.

## 3. Rules

### 3.1 Composer discovery

The runtime may discover:

- `textarea`;
- text inputs;
- contenteditable composers.

The largest visible usable composer is preferred when multiple candidates exist.

### 3.2 Submit-action evidence

Activation may use:

- native submit semantics;
- explicit send/submit metadata;
- disabled → enabled transition after input;
- safe form semantics;
- keyboard Enter fallback.

Spatial proximity alone is insufficient.

### 3.3 Safety

A control without sufficient evidence MUST NOT be clicked.

The previous unconditional `near-input-control` strategy is removed.

### 3.4 Dynamic UI

The resolver MUST inspect the DOM after input because Provider UIs may replace or change the send control when text is present.

### 3.5 Observation

A pre-interaction response baseline is persisted before activation.

Generic page observation removes:

- composer inputs;
- interactive buttons;
- navigation/header/footer chrome.

The observer MUST NOT treat the injected composer text itself as a Provider response.

## 4. Scope

- harden generic composer discovery;
- add evidence-ranked submit activation;
- persist response baseline before activation;
- harden generic page response extraction;
- preserve sessionStorage acknowledgement persistence;
- preserve provider-neutral behavior;
- add regression tests for the strategy contract.

## 5. Non-goals

This slice does not yet claim complete discovery of every Provider UI action.

The next bounded interaction-discovery work may expose a read-only inventory of navigation, project, conversation, attachment, model, settings and other interactive controls. That inventory must remain evidence-based and must not automatically activate arbitrary controls.

## 6. Acceptance Criteria

- **AC-1:** no arbitrary nearby control is activated solely by geometry;
- **AC-2:** native submit controls remain supported;
- **AC-3:** semantic send controls remain supported for text or icon-only presentations;
- **AC-4:** enabled-after-input controls can be identified without provider-specific branches;
- **AC-5:** Enter/form fallbacks remain available;
- **AC-6:** pre-interaction response baseline is persisted before activation;
- **AC-7:** composer and generic interactive chrome are excluded from generic response observation;
- **AC-8:** provider-specific hard-coded submit logic is not introduced;
- **AC-9:** existing response parsing and submit acknowledgement behavior remain compatible;
- **AC-10:** real Desktop E2E proves the corrected behavior before this slice is marked closed.

## 7. Validation

Required developer-machine validation:

- dedicated Desktop submit-strategy tests;
- full Flutter test suite;
- `flutter analyze`;
- `git diff --check`;
- real Claude Desktop capability discovery;
- API response with non-empty capabilities/evidence after a genuinely submitted probe;
- no accidental mode/settings/privacy control activation.

**Previous local validation evidence predates the latest behavioral-discovery rework; the latest implementation has not yet been rerun locally.**

**Real Claude Desktop E2E remains pending for AC-10.**

## 8. Completion

This slice closes only after the implementation passes local validation and the real Claude E2E demonstrates:

`composer populated → correct submit action activated → Provider response observed → capability evidence persisted`.

