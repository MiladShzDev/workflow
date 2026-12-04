## 2026-12-03 — T4 active-request outbound probe correlation correction (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The request-scoped Fetch/XHR observer previously installed a wrapper whose inspection closure retained the first turn's expectedPrompt, Request ID and generation. If a WebView document survived a subsequent turn, the wrapper could compare a later outbound request against stale correlation values and leave the new turn unverified even when the Provider had received it.

The observer now reads the expected prompt, Request ID, fresh-thread generation and Provider host from the currently active window.__myagentOutboundPromptProbe state at inspection time. Exact body comparison remains mandatory; same-origin POST and active-state identity are rechecked after asynchronous body reading. A null/undefined Fetch init body now correctly falls back to cloning the Request input. No proof source, route allowance, timeout, response gate or fail-closed behavior was relaxed.

Added a regression test that verifies a later turn's proof cannot authorize an earlier request and vice versa.

**Validation:** source and regression test committed directly to main. Developer-local Flutter format/test/analyzer and authenticated ChatGPT WebView retest have not been run on this revision. T4 live acceptance remains OPEN; this source correction is not a runtime PASS.

---
## 2026-12-03 — T4 outbound verification fallback for Provider user-turn evidence

The outbound gate retains exact request-body matching as its primary proof. For Provider transports whose Fetch/XHR body is not readable to the page observer, it can also accept a bounded DOM-backed proof: at least one same-origin POST must be observed and a visible Provider user-turn node on the still-current fresh-thread route must match the exact request prompt. The proof remains bound to Request ID and fresh-thread generation; arbitrary POSTs, approximate text matches, stale turns, hidden nodes and unknown verification sources are rejected. Prompt text is compared in-page only and is never logged or returned. This addresses the observed case where ChatGPT displayed the submitted prompt and response while MyAgent timed out waiting for readable request-body evidence.

**Source/test status:** implementation and regression source committed for developer-local validation. No Flutter test, formatter, analyzer or live Provider acceptance was run in this repository-only change. T4 live acceptance remains OPEN until the focused local suite and controlled ChatGPT retest pass.

---

## 2026-12-03 — T4 focused Flutter validation PASS; live WebView acceptance pending

The developer-local focused Flutter command completed successfully with **63 tests passed** across `provider_fresh_thread_adapter_test.dart`, `webview_bridge_service_test.dart` and `ai_webview_manager_test.dart`. The two Dart compile errors from the preceding attempt are resolved. The test output included expected rejection-path diagnostic logging; Flutter's final result was `All tests passed!`.

The subsequent `flutter analyze` run reported **141 info-level diagnostics** and no warning/error severity diagnostics in the supplied output. The process exit code was not supplied, so analyzer is not recorded as a clean PASS. Findings span existing desktop source and test files; no unrelated lint cleanup is included in this T4 batch.

Focused Flutter regression validation is PASS. Authenticated live macOS WebView acceptance for ChatGPT, Claude, Gemini, Copilot and Perplexity remains PENDING; overall T4/COC-001 acceptance remains OPEN. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — T4 first developer-local compile attempt FAILED; source correction committed

The developer ran the focused Flutter test command on macOS. Test loading failed before any test body ran because two Dart compile errors were found: (1) `waitForOutboundPromptVerification` interpolated a Provider profile without receiving/defining it; (2) a JavaScript end-of-string `$` inside the Dart interpolated triple-quoted bridge script was parsed as Dart interpolation. Corrected the method to accept the Provider and resolve its explicit profile, passed the Provider at the bridge call site, and escaped the JavaScript regex anchor for Dart. No Flutter test PASS is claimed; rerun the focused test command and `flutter analyze` after pulling the fix.

---
# COC-001 / T4 — WebView Provider Isolation

**Date:** 2026-12-03  
**Branch:** main  
**Contract:** COC-001 — Context Ownership and Provider Isolation  
**Decision:** ADR-131  
**Source status:** IMPLEMENTED  
**Focused Flutter regression validation:** PASS (63 tests)  \n**Flutter analyzer:** 141 info-level diagnostics; process exit code not supplied    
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

If the Provider's internal transport does not expose a readable Fetch/XHR body, the bounded fallback requires both an observed same-origin POST and a visible user-turn node on the still-current fresh thread whose text exactly equals the expected prompt. Both proof paths are bound to Request ID and fresh-thread generation; no arbitrary POST, approximate text match or stale turn is accepted. Prompt text is compared in-page only and is never logged or returned.

The bridge does not start response observation until one of these exact proofs succeeds. If neither proof is established, the request fails closed as provider_outbound_prompt_unverified.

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

The focused developer-local Flutter regression suite passed (63 tests) after the compile-failure correction. `flutter analyze` reported 141 info-level diagnostics; the supplied output showed no warning/error severity diagnostics, but did not include the process exit code, so a clean analyzer PASS is not claimed. See the latest entry in `docs/history/VALIDATION_LOG.md`.

Authenticated live checks on macOS are still required for all five Provider routes:
1. submit Request A and wait for its response;
2. submit independent Request B;
3. verify the WebView navigates to a new canonical thread before B is submitted;
4. verify B's outbound body contains only B's expected projected prompt and B's response is correlated to B's Request ID/generation;
5. verify a route/selector/body mismatch fails closed and never submits into A's old thread;
6. verify Provider login remains active across the route navigation.

Focused Flutter regression validation is PASS (63 tests). Analyzer findings are recorded above; no clean analyzer PASS is claimed. No authenticated route DOM/live macOS result is claimed. T4 source implementation and focused Flutter validation are complete; live acceptance and overall COC-001 acceptance remain OPEN.

## 2026-12-03 — ChatGPT post-send conversation-route binding (SOURCE UPDATE; LOCAL VALIDATION PENDING)

The live ChatGPT retest reached the terminal fresh-thread generation gate and failed with `provider_fresh_thread_generation_mismatch`. Source review found that freshness is established on `https://chatgpt.com/`, but response-time verification incorrectly required the browser URL to remain on `/` after submission. ChatGPT may transition the newly-created conversation to `/c/{conversation-id}` after the first outbound message.

The bridge now permits only the ChatGPT-specific `/c/{bounded-id}` route shape after exact outbound prompt verification, and binds the one-way root-to-conversation transition to the active Request ID and fresh-thread generation. Once a conversation path is bound, any different conversation path or return to an unexpected route remains rejected. Other Providers retain their exact canonical route requirement. No generation check, Request ID check, exact prompt proof, or fail-closed boundary is removed.

Regression source covers the allowed ChatGPT route shape and rejects malformed paths and cross-Provider use. Developer-local Flutter validation and authenticated ChatGPT retest are pending; no PASS is claimed.

## Live ChatGPT rejection diagnostics — implementation committed; local retest pending

The first authenticated ChatGPT live attempt was rejected at the fresh-thread proof boundary with the existing fail-closed reason `provider_fresh_thread_contaminated`. No evidence showed that the request reached outbound prompt submission; the attempt did not establish whether the page contained prior turns or a selector false positive.

Added bounded `FRESH_THREAD_REJECT` diagnostics for sanitized Provider/request identifiers, allow-listed host/path, visible assistant/user counts, and composer availability/emptiness. The proof script now includes composer metadata in the early populated-turn rejection as well as the composer-text rejection. Missing metadata is reported as `unknown`; route values containing query/fragment or unsafe characters are not logged. Prompt, composer contents, response bodies, cookies, tokens and credentials are excluded. The external failure reason and fail-closed behavior are unchanged.

The new diagnostic regression tests are committed but have not been run locally. Re-run the first ChatGPT live acceptance prompt after pulling this commit; keep the second-request test blocked until the first rejection is understood. No live acceptance PASS is claimed.

## 2026-12-03 — T4 ChatGPT conversation-route proof correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Correction to the preceding route-binding implementation: the prior commit contained a malformed Dart regular-expression insertion that prevented compilation. The adapter source has been restored from its last compiling parent and the route change reapplied as a bounded edit. Initial fresh-thread proof remains restricted to the canonical new-thread route. After exact outbound prompt verification against a same-origin POST, ChatGPT's active `/c/{conversation-id}` route is accepted for subsequent request/generation proof checks; the conversation ID syntax is strictly bounded. Other Providers retain their canonical-route requirement. Added route-shape regression tests.

The developer-reported test attempt on the malformed revision failed during Dart compilation; no tests ran. This correction has not been executed locally. Run the focused Flutter test command before any live Provider request. T4 live acceptance remains OPEN.


## 2026-12-03 — T4 source-integrity repair and bounded active-route proof (LOCAL VALIDATION PENDING)

The developer's focused Flutter run on the route-binding revision failed during Dart compilation before any test body ran. Inspection of current main found the adapter had been corrupted by a malformed source splice: the route matcher was truncated and the adapter/profile implementations were duplicated. This invalidates the earlier source-integrity note and means the historical 63-test PASS does not apply to the current revision.

Restored the adapter implementation from the last known compiling source revision, preserving the exact outbound request-body proof and the bounded exact visible-user-turn fallback. Reapplied ChatGPT route handling as a narrow change: only / or /c/{id} with a 1–128 character [A-Za-z0-9_-] ID is allowed; other Providers remain restricted to their canonical route. The active conversation route is bound only after the exact outbound prompt proof and an observed same-origin POST, and a single root-to-conversation transition is permitted for the matching Request ID/generation. A changed conversation ID or return to the root after binding is rejected.

Added route-shape regression coverage for the 128-character boundary and malformed/cross-Provider paths. Source inspection confirms one adapter class, one profile class and one definition of each affected method. Developer-local Flutter tests, formatting and analyzer have not been run; validation is PENDING. No local or live acceptance PASS is claimed. Keep live Provider requests blocked until the focused suite passes.
