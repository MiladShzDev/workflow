## 2026-12-05 — CU-I.7 focused route-screen validation PASS (developer-reported)

The deterministic tall-viewport route-screen widget fixture has now been locally exercised together with the route-policy tests: **8 tests passed**. Targeted analyzer reported no issues and `git diff --check` was clean. The formatter check was not included. This is focused Desktop UI/policy evidence; Backend Request-bound active-route diagnostics and integrated/live acceptance remain separate outstanding work.

---

## 2026-12-05 — CU-I.7 widget viewport fixture correction (LOCAL REVALIDATION PENDING)

The Computer Use route screen widget tests now configure a deterministic tall logical viewport so lazy `ListView` children below the fold are built during assertions. Test view metrics are reset after each test. Test-only commit: `4cfb8269844ba5f1f3d7fcbaf6d97512669a37d2`. No production UI behavior changed; local Flutter revalidation is pending.

---

## 2026-12-05 — Computer Use route screen test seams (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`ComputerUseToolRouteScreen` accepts optional Provider loader/updater callbacks so widget tests can control the loading and save lifecycle without changing the process-global HTTP client. The production defaults remain the existing `ProviderDefinitionService.list(includeDisabled: false)` and `ProviderDefinitionService.update` calls. The focused widget test uses deterministic in-memory Provider definitions and verifies the exact mediator binding written to the primary Provider configuration. Local Flutter test/format/analyzer validation is pending. This seam does not establish active route state; that still requires Backend-confirmed Request-bound diagnostics.

---

## 2026-12-04 — Active Provider response path carries presentation HTML separately (SOURCE COMMITTED; VALIDATION PENDING)

The output-only response route is now handled explicitly: Desktop identifies the request-correlated response marker pair inside the output-only prompt, captures a bounded stable assistant-turn HTML snapshot when visible HTTPS image nodes exist, and returns it in optional `presentation_html` while leaving `response` unchanged. Backend validates the plain response and its output contract first, then uses only bounded passive presentation HTML for text-format display. ChatGPT's full assistant message is selected before nested markdown elements; image layout is measured on connected original nodes and URLs are copied into corresponding clones. The existing RichResponseRenderer sanitizes HTML and renders images in order. Desktop: `c3dc29ba0dc5ae3e6535738f3b86e314bf84da09`; Backend: `e28bd0b70f25f7cd963080c498538c402cd073d9`. Tests and live E2E remain pending.

---

## 2026-12-04 — Correct ChatGPT DOM image visibility measurement (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Follow-up to the initial DOM-image bridge change: image geometry must be measured on the connected Provider DOM node, not on its detached clone. The previous clone-based rectangle check returned zero-sized boxes and could discard every image. The bridge now pairs original and cloned image nodes by DOM order, validates visibility and geometry on the original node, copies the resolved HTTPS currentSrc to the clone, and retains the clone's original inline position. The ChatGPT assistant-message selector is preferred over inner markdown-only selectors so sibling media inside the assistant turn is included. The bounded presentation HTML limit is 256 KiB. Source commit: 47d6e1c771b965cf1c020a80c68c6dc9218c8967; diagnostic follow-up: 8a4cc2f4f5347aa2c73dc5f9fe6b71256505a9c5. Local validation and live Provider smoke test remain pending.

---

## 2026-12-04 — Preserve image-bearing ChatGPT response DOM in Desktop Chat (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

For response-only ChatGPT interactions, the request-bound stable DOM completion probe now produces a bounded presentation HTML snapshot in addition to its text snapshot. The bridge clones the correlated assistant node, removes interactive/hidden elements, retains only successfully loaded HTTPS images within dimension/pixel limits, normalizes each retained image to its resolved current source, and preserves its original DOM position and surrounding content. Flutter receives this HTML only when it contains an image; otherwise the existing SSE/text response path remains unchanged. This is a presentation-only fallback and does not change Provider request correlation, Request Lifecycle, execution completion, or generated-image asset handling. Source commit: 2f34739d2d7148701458c3cc247855a834b113c6; focused bridge test commit: fef57ca3e561ab23ba8e3a3c4de3b61bc25d7f71. Local Flutter tests, analyzer/formatter, and live ChatGPT smoke validation are pending; no PASS is claimed.

---

## 2026-10-21 — Verify ChatGPT conversation reset before semantic admission (VALIDATION PENDING)

A click on a New Chat control plus composer presence is insufficient proof that the active conversation changed. The bridge now snapshots the current conversation ID and visible turn count, clicks New Chat, then polls for an empty conversation state with a visible composer. It fails closed if the prior conversation remains active. Metadata-only reset diagnostics are emitted; no prompt or response text is logged. Implementation: 2b6ef0f7ef3e7b4ee81b496a4d92d6a958cf1ae6; regression test: 8baeea3008ad96af9ccb99f65180832b067267d1. User-reported focused suites pass, but live semantic_admission still fails with no semantic contract. This change addresses reset verification, not the confirmed absence of semantic payload. Local rerun and live macOS E2E are required. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Reconstruct unpathed ChatGPT CHAT/QUESTION deltas (VALIDATION PENDING)

A completed ChatGPT SSE stream can contain assistant response fragments as records with a string-valued v but no operation/path fields. For CHAT/QUESTION only, the extractor appends these fragments in stream order after an assistant content patch establishes the active response. The generic extraction path remains strict to avoid accepting unrelated protocol strings. Regression coverage is committed; local Flutter validation and live macOS E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Fresh ChatGPT conversation for semantic admission

ChatGPT semantic admission now starts by requesting a fresh conversation, then Stage B still starts a separate fresh conversation. This mitigation targets a user-reported terminal stream containing `model_editable_context` and assistant `code` events without a semantic contract. If the New Chat control/composer cannot be confirmed, the request fails closed. Live macOS validation is pending; this does not prove root cause. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## ChatGPT response lifecycle boundary (2026-10-21)

For `CHAT` and `QUESTION`, Flutter Bridge must not publish a response from a merely stable DOM/body sample. It waits for a request-correlated ChatGPT SSE capture that is both available and terminal, then evaluates the extracted network response and only then permits the existing DOM fallback. This prevents thinking/tool deltas and intermediate media prompts from being accepted as final answers. Terminal gating and content reconstruction are separate concerns: the mixed-delta regression test covers patch/string-delta reconstruction, while local test execution and real macOS E2E remain required. See ADR-051 and `docs/history/VALIDATION_LOG.md`.

---

# Desktop Architecture

## Flow
Flutter Desktop UI → WebView Provider UI → Flutter Bridge → FastAPI.

Desktop مسئول presentation، provider lifecycle و bridge transport است؛ Workspace mutation در Backend/Local Agent انجام می‌شود.

## UI Surfaces
- Task submission/status/cancellation
- Provider WebView
- Request history
- Metrics
- Workspace explorer

## Reliability
WebView/Bridge باید request identity و lifecycle را حفظ کنند. UI نباید فرض کند operation موفق شده مگر backend state آن را تأیید کند.

## Compatibility
تغییرات UI نباید API یا request lifecycle contract را بدون تصمیم معماری بشکنند.


## Provider response presentation

Task result text is passed to `RichResponseRenderer` instead of being unconditionally shown as a plain string. The renderer supports GitHub-flavored Markdown and a sanitized static-HTML subset; it allowlists tags and safe URL schemes, drops scripts/active embedded content and unsafe CSS, permits a narrow inline-style subset, opens approved links externally, and loads public HTTP(S) images. For ordinary provider-owned CHAT/QUESTION responses, URL-backed `<AsyncImage src="..."/>`, Markdown image syntax and safe HTML `<img>` nodes are rendered in their original transcript order; every URL-backed image is handled without a fixed image-count cap. Safe numeric `width`/`height` attributes are retained and applied to the image widget, while `BoxFit.contain` preserves the source aspect ratio. Flutter's network image provider fetches the image bytes at display time; these bytes are not persisted as Chat Asset records and no URL/byte field is added to the Request Lifecycle contract. The WebView bridge, Backend ingress, Request IDs and assistant message payload remain unchanged. Typography, headings, lists, blockquotes, inline code and Markdown tables receive dedicated presentation styles. Fenced code blocks are rendered as dedicated Flutter widgets with a language label, selectable horizontally scrollable source, and a copy-to-clipboard action. Images use bounded sizing, a loading indicator and a readable failure fallback. File entities render metadata cards and only expose a link when a safe URL is explicitly supplied. Plain text remains selectable. Provider-specific tags without source metadata must use readable fallbacks rather than leak raw component syntax or invent image/citation URLs. Implementation: `desktop/lib/widgets/rich_response_renderer.dart`; local Flutter validation and real macOS E2E remain pending.

## 2026-10-31 — Settings hub navigation

- The sidebar Settings action now opens a dedicated Settings hub rather than opening Providers directly. The hub presents a centered, portrait-oriented card with three destinations: Providers, Local AI Setup, and Workspace Location.
- Each destination has its own icon and pushes the existing Providers / Local AI screen or a dedicated Workspace Location screen. Workspace Location reads and updates the existing default-workspace configuration through WorkspaceService; changing the configured location does not move existing files.
- ProviderPanel no longer exposes Local AI Setup and Workspace Location as unrelated AppBar shortcuts; it remains focused on provider management.
- Local Flutter formatting, tests, analyzer, and desktop visual QA are pending.


## 2026-12-04 — ADR-080 CU-I.7 Computer Use Tool Calling settings

Settings now exposes a dedicated Computer Use Tool Calling screen for selecting an exact primary Provider and explicitly opting into a distinct mediator Provider/Model. The screen filters enabled Providers using the reviewed API Chat Completions / Anthropic Messages / Gemini GenerateContent and Local Ollama protocol families, requires text-generation capability and one unambiguous configured model, and writes the exact mediator identity plus a new configuration revision into the primary Provider's existing `computer_use_mediator` configuration. The default remains disabled. Backend remains authoritative for credential, runtime, fingerprint and Session validation.

The UI discloses route precedence and the mediator's proposal-only role. It intentionally does not infer an active route from configuration: no Request-bound Backend route diagnostic is currently exposed to Desktop. Active-route display and per-interaction unavailable-reason diagnostics remain open CU-I.7 work. Local Dart formatting, Flutter tests and analyzer are pending.


## 2026-12-05 — CU-I.7 first Widget-test feedback

The first local Widget test identified a Flutter painting assertion for the mediator `SwitchListTile` inside the decorated route-settings panel. The switch now has its own transparent Material surface. Both Provider dropdowns now use `initialValue` instead of the deprecated `value` property. The Widget fixture asserts the Provider Definitions request path and `include_disabled=false`. Post-fix local Flutter validation is still pending.
