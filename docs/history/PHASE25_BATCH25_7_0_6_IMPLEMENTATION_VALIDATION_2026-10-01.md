# Phase 25.7.0.6 — Behavioral Submit Discovery Implementation Validation

## Scope

Provider-neutral Desktop WebView submit discovery for user-managed providers whose submit control may be text, icon-only, differently named, or structurally different.

## Implementation

- desktop/lib/services/webview_bridge_service.dart
  - Native form submit remains first.
  - Generic actionable controls are scored using form association, spatial proximity to the active composer, disabled→enabled transition after input, submit type and generic semantic metadata.
  - No provider name, vendor name, icon identity or provider-specific selector is required.
  - Existing submit-result verification and response observation remain part of the same send() lifecycle.

- desktop/test/services/webview_bridge_service_submit_strategy_test.dart
  - Regression coverage verifies behavioral discovery markers.
  - Provider-specific identifiers remain explicitly rejected.

## Validation

### Repository structural validation

Status: PASS

Evidence: resolver contains discovered-submit-control, transitionedToEnabled and generic hasActionableShape gating; tests assert those markers and reject provider-specific identifiers.

### Local Flutter validation

Status: PENDING

The developer-machine Flutter test command could not be executed from this environment.

### Real Desktop E2E

Status: PENDING

The real Desktop WebView/provider interaction cannot be executed through the repository connector. It must be run on the developer machine with a real user-managed provider whose submit control is not represented by a provider-specific selector/icon contract.

## Acceptance Status

IMPLEMENTED — NOT YET CLOSED.

The remaining closure gate is developer-machine local validation followed by the real Desktop E2E evidence required by Batch 25.7.