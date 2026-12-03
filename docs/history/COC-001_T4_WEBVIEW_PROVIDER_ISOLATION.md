## 2026-12-03 — T4 first developer-local compile attempt FAILED; source correction committed

The developer ran the focused Flutter test command on macOS. Test loading failed before any test body ran because two Dart compile errors were found: (1) `waitForOutboundPromptVerification` interpolated a Provider profile without receiving/defining it; (2) a JavaScript end-of-string `$` inside the Dart interpolated triple-quoted bridge script was parsed as Dart interpolation. Corrected the method to accept the Provider and resolve its explicit profile, passed the Provider at the bridge call site, and escaped the JavaScript regex anchor for Dart. No Flutter test PASS is claimed; rerun the focused test command and `flutter analyze` after pulling the fix.

---
# COC-001 / T4 — WebView Provider Isolation

**Date:** 2026-12-03  
**Branch:** main  
**Contract:** COC-001 — Context Ownership and Provider Isolation  
**Decision:** ADR-131  
**Source status:** IMPLEMENTED  
**Local validation:** PENDING  
**Live macOS WebView acceptance:** PENDING  
**Acceptance:** OPEN

## 1. Objective

Every independent cloud WebView Provider dispatch must start from a Provider-owned fresh conversation surface. A prior remote Provider thread must not become implicit context for the next Backend Request. The authenticated WebKit profile remains persistent; only the remote conversation surface is renewed.

## 2. Provider adapters

desktop/lib/services/provider_fresh_thread_adapter.dart defines code-owned HTTPS new-thread routes and DOM proof profiles for the five supported cloud WebView Provider integrations:

| Provider | Canonical route |
|---|---|
| ChatGPT | https://chatgpt.com/ |
| Claude | https://claude.ai/new |
| Gemini | https://gemini.google.com/app |
| Copilot | https://copilot.microsoft.com/ |
| Perplexity | https://www.perplexity.ai/ |

The adapter navigates the existing WebView to the canonical route before each request. It does not clear cookies, delete account state, or create a new WebKit data store.

A fresh-thread proof is accepted only after the previous document's request marker disappears on a full WebView navigation, and when:
- the page uses HTTPS and the actual host belongs to the exact Provider host;
- the active route matches the Provider's canonical new-thread path;
- Provider-specific visible assistant and user turn selectors both return zero;
- an enabled composer exists and its text is empty;
- the proof contains the exact Backend Request ID and the next in-runtime Provider generation.

A populated conversation, missing composer, unknown Provider, changed/unavailable route, navigation error or timeout fails closed. There is no fallback to the previous route or thread.

## 3. Outbound prompt verification

Before the bridge fills/submits the composer, a request-scoped Fetch/XHR observer is armed. It inspects only same-origin POST requests to the Provider host. Request bodies are read without changing the request sent to the Provider; JSON bodies are traversed for a string exactly equal to the expected projected prompt. The observer retains only bounded verification metadata and never logs or returns prompt text, response text, credentials, cookies or raw payloads.

The bridge does not start response observation until the observer proves the exact prompt for the active Request ID and fresh-thread generation. If no supported POST body can be read or the exact prompt cannot be found, the request fails closed as provider_outbound_prompt_unverified.

## 4. Response and media correlation

The fresh-thread generation is stored alongside the existing request-scoped network capture generation and DOM completion probe. The observer checks the current HTTPS route and fresh-thread proof during response polling and again before accepting the response. ChatGPT SSE capture is rejected unless its network probe has the same Request ID and fresh-thread generation. DOM fallback and generated-media extraction require the same request/generation pair; generated-media metadata, chunk reads and final provenance checks also validate that pair.

AIWebView reports controller readiness once for the persistent controller. Subsequent new-thread route navigations do not re-register the Provider runtime or replace the controller.

## 5. Regression coverage

- desktop/test/services/provider_fresh_thread_adapter_test.dart
  - supported Provider routes and aliases;
  - unsupported Provider fail-closed policy;
  - exact Request ID, generation, HTTPS host/path and empty-surface proof;
  - exact outbound prompt verification metadata.
- desktop/test/services/webview_bridge_service_test.dart
  - generated-media metadata must carry the matching fresh-thread generation and valid fresh-thread proof.

These tests validate the adapter policy and metadata gates; they do not simulate authenticated Provider DOM behavior.

## 6. Local validation and acceptance boundary

Not run in this environment. The developer must run on macOS from desktop/:

    flutter test test/services/provider_fresh_thread_adapter_test.dart test/services/webview_bridge_service_test.dart test/webviews/ai_webview_manager_test.dart
    flutter analyze

Then perform authenticated live checks for all five Provider routes:
1. submit Request A and wait for its response;
2. submit independent Request B;
3. verify the WebView navigates to a new canonical thread before B is submitted;
4. verify B's outbound body contains only B's expected projected prompt and B's response is correlated to B's Request ID/generation;
5. verify a route/selector/body mismatch fails closed and never submits into A's old thread;
6. verify Provider login remains active across the route navigation.

No Flutter test, analyzer, route DOM or live macOS result is claimed here. T4 source implementation is complete; T4 validation and COC-001 acceptance remain OPEN.